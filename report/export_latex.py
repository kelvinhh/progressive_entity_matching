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


def table(block):
    rows = block["rows"]
    num_cols = len(rows[0])
    width = sum(block["widths"])
    columns = "".join(
        rf">{{\raggedright\arraybackslash}}p{{{amount / width:.7f}\ReportTableWidth}}"
        for amount in block["widths"]
    )

    def row(values, header=False):
        cells = [rf"\textbf{{{tex(value)}}}" if header else tex(value) for value in values]
        return " & ".join(cells) + r" \\"

    header = row(rows[0], header=True)
    body = [row(values) for values in rows[1:]]
    if len(rows) <= 5:
        body[:-1] = [line + "*" for line in body[:-1]]
    return "\n".join([
        r"\begingroup\small",
        rf"\setlength{{\ReportTableWidth}}{{\dimexpr\linewidth-{2 * (num_cols - 1)}\tabcolsep\relax}}",
        rf"\begin{{longtable}}{{@{{}}{columns}@{{}}}}",
        r"\toprule", header, r"\midrule", r"\endfirsthead",
        r"\toprule", header, r"\midrule", r"\endhead",
        r"\bottomrule", r"\endlastfoot",
        *body,
        r"\end{longtable}", r"\endgroup",
    ])


def render(block):
    kind = block["type"]
    text = block.get("text", "")
    if kind == "title":
        lines = r"\\".join(tex(line) for line in text.splitlines())
        return rf"{{\centering\bfseries\LARGE {lines}\par}}"
    if kind == "subtitle":
        return rf"{{\centering {tex(text)}\par}}\medskip"
    if kind in ("heading", "subheading"):
        numbered = re.fullmatch(r"(\d+\.(?:\d+\s|\s))(.+)", text)
        command = "section" if kind == "heading" else "subsection"
        if numbered:
            return rf"\{command}{{{tex(numbered.group(2))}}}"
        return rf"\{command}*{{{tex(text)}}}"
    if kind == "paragraph":
        if block.get("url"):
            url = block["url"]
            destination = tex(url)
            reference = re.fullmatch(r"(\[\d+\]) (.+)", text)
            if reference:
                marker, entry = reference.groups()
                text_parts = re.split(r"([0-9a-f]{40})", entry)
                formatted = "".join(
                    r"\allowbreak{}".join(part[i:i+10] for i in range(0, len(part), 10))
                    if index % 2 else tex(part) for index, part in enumerate(text_parts)
                )
                return rf"\href{{{destination}}}{{{tex(marker)}}} {formatted}"
            if text.endswith(url):
                return tex(text.removesuffix(url)) + rf"\url{{{url}}}"
            return rf"\href{{{destination}}}{{{tex(text)}}}"
        return tex(text)
    if kind == "note":
        return rf"\ReportNote{{{tex(text)}}}"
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
            rf"\includegraphics[width=0.94\linewidth,height=0.73\textheight,keepaspectratio]{{figures/{name}}}",
            r"\par\medskip",
            rf"\parbox{{0.94\linewidth}}{{\small {tex(block['caption'])}}}",
            r"\end{center}",
        ])
    raise ValueError(f"Unsupported report block: {kind}")


def main():
    report = json.loads((HERE / "report.json").read_text(encoding="utf-8"))
    (PROJECT / "figures").mkdir(parents=True, exist_ok=True)
    blocks = report["blocks"]
    rendered = []
    for index, block in enumerate(blocks):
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
