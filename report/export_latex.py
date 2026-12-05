"""Export editable LaTeX sources and vector figures from the structured report."""
from pathlib import Path
import json
import re
import shutil

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "latex"
ESCAPES = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "∩": r"\ensuremath{\cap}", "×": r"\ensuremath{\times}",
}


def tex(text):
    return "".join(ESCAPES.get(char, char) for char in text)


def table(block, *, compact=False, widths=None):
    rows = block["rows"]
    num_cols = len(rows[0])
    widths = widths if widths is not None else block["widths"]
    width = sum(widths)
    columns = "".join(
        rf">{{\raggedright\arraybackslash}}p{{{amount / width:.7f}\ReportTableWidth}}"
        for amount in widths
    )

    def row(values, header=False):
        cells = [rf"\textbf{{{tex(value)}}}" if header else tex(value) for value in values]
        return " & ".join(cells) + r" \\"

    header = row(rows[0], header=True)
    body = [row(values) for values in rows[1:]]
    setup = [
        r"\begingroup\small",
        rf"\setlength{{\ReportTableWidth}}{{\dimexpr\linewidth-{2 * (num_cols - 1)}\tabcolsep\relax}}",
    ]
    if compact:
        return "\n".join([
            *setup, rf"\noindent\begin{{tabular}}{{@{{}}{columns}@{{}}}}",
            r"\toprule", header, r"\midrule", *body, r"\bottomrule",
            r"\end{tabular}\par", r"\endgroup",
        ])
    if len(rows) <= 5:
        body[:-1] = [line + "*" for line in body[:-1]]
    return "\n".join([
        *setup,
        rf"\begin{{longtable}}{{@{{}}{columns}@{{}}}}",
        r"\toprule", header, r"\midrule", r"\endfirsthead",
        r"\toprule", header, r"\midrule", r"\endhead",
        r"\bottomrule", r"\endlastfoot",
        *body,
        r"\end{longtable}", r"\endgroup",
    ])


def caption(text):
    label, separator, description = text.partition(". ")
    if separator and re.fullmatch(r"(?:Figure|Table) \d+", label):
        return rf"\textbf{{{tex(label)}.}} {tex(description)}"
    return tex(text)


def render(block):
    kind = block["type"]
    text = block.get("text", "")
    if kind == "title":
        title, _, subtitle = text.partition("\n")
        return rf"\ReportTitle{{{tex(title)}}}{{{tex(subtitle)}}}"
    if kind == "subtitle":
        return rf"\ReportSubtitle{{{tex(text)}}}"
    if kind in ("heading", "subheading"):
        numbered = re.fullmatch(r"(\d+\.(?:\d+\s|\s))(.+)", text)
        command = "section" if kind == "heading" else "subsection"
        if numbered:
            return rf"\{command}{{{tex(numbered.group(2))}}}"
        title = tex(text)
        return "\n".join([
            rf"\{command}*{{{title}}}",
            rf"\addcontentsline{{toc}}{{{command}}}{{{title}}}",
        ])
    if kind == "paragraph":
        if block.get("role") == "artifact_links":
            rows = [
                rf"\textbf{{{tex(label)}}}\enspace\url{{{url}}}"
                for label, url in block["links"]
            ]
            text = r"\par ".join(rows)
            return rf"\ReportArtifactFootnote{{{text}}}"
        if reference := block.get("reference"):
            parts = [tex(part) for part in reference.split("*")]
            entry = "".join(rf"\textit{{{part}}}" if i % 2 else part for i, part in enumerate(parts))
            if url := block.get("url"):
                entry += rf" \url{{{url}}}"
            return rf"\ReportReference{{{entry}}}"
        if block.get("url"):
            url = block["url"]
            if text.endswith(url):
                return tex(text.removesuffix(url)) + rf"\url{{{url}}}"
            return rf"\href{{{tex(url)}}}{{{tex(text)}}}"
        return tex(text)
    if kind == "note":
        return rf"\ReportNote{{{caption(text)}}}"
    if kind == "code":
        return "\n".join([r"\begingroup\small", r"\begin{verbatim}", text, r"\end{verbatim}", r"\endgroup"])
    if kind == "table":
        return table(block)
    if kind == "pagebreak":
        return r"\clearpage"
    if kind == "figure":
        name = Path(block["source"]).with_suffix(".pdf").name
        original = HERE / "figures" / name
        asset = PROJECT / "figures" / name
        shutil.copyfile(original, asset)
        return "\n".join([
            r"\begin{center}",
            rf"\includegraphics[width=0.98\linewidth,height=0.77\textheight,keepaspectratio]{{figures/{name}}}",
            r"\par\medskip",
            rf"\parbox{{0.96\linewidth}}{{\small\raggedright {caption(block['caption'])}}}",
            r"\end{center}",
        ])
    raise ValueError(f"Unsupported report block: {kind}")


def render_front_matter(blocks):
    abstract = next(i for i, block in enumerate(blocks) if block["type"] == "heading")
    for block in blocks[:abstract]:
        if block.get("role") == "byline":
            names = r"\quad ".join(rf"\mbox{{{tex(name)}}}" for name in block["text"].split(" · "))
            yield rf"\ReportAuthors{{{names}}}"
        else:
            yield render(block)
    yield rf"\begin{{ReportAbstract}}{{{tex(blocks[abstract]['text'])}}}"
    links = None
    for block in blocks[abstract + 1:]:
        if block["type"] == "table":
            yield r"\medskip" + "\n" + table(block, compact=True, widths=(1, 2))
        elif block.get("role") == "artifact_links":
            links = block
        else:
            yield render(block)
    yield r"\end{ReportAbstract}"
    if links:
        yield render(links)


def main():
    report = json.loads((HERE / "report.json").read_text(encoding="utf-8"))
    (PROJECT / "figures").mkdir(parents=True, exist_ok=True)
    blocks = report["blocks"]
    first_break = next(i for i, block in enumerate(blocks) if block["type"] == "pagebreak")
    rendered = list(render_front_matter(blocks[:first_break]))
    for index in range(first_break, len(blocks)):
        block = blocks[index]
        next_block = blocks[index + 1] if index + 1 < len(blocks) else {}
        if (block["type"] in ("heading", "subheading")
                and next_block.get("type") == "table" and len(next_block["rows"]) <= 5):
            rendered.append(r"\ReportKeepTableWithHeading")
        rendered.append(render(block))
    header = "% Editable LaTeX. Regenerate from report.json with python3 report/export_latex.py."
    (PROJECT / "content.tex").write_text(
        header + "\n\n" + "\n\n".join(rendered) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
