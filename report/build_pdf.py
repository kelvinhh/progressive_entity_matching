"""Compile the standalone LaTeX project and replace the course report PDF."""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only-cached", action="store_true",
                        help="Build without downloading missing TeX components")
    args = parser.parse_args()
    project = HERE / "latex"
    version = subprocess.check_output(["tectonic", "--version"], text=True).strip()
    with TemporaryDirectory(prefix="pem-tex-") as work:
        output = Path(work)
        command = ["tectonic", "--keep-logs", "--outdir", str(output)]
        if args.only_cached:
            command.append("--only-cached")
        subprocess.run([*command, "main.tex"], cwd=project, check=True)
        log = (output / "main.log").read_text(encoding="utf-8", errors="replace")
        warnings = re.findall(
            r"^(?:Overfull \\[hv]box|Missing character:|LaTeX Warning: There were undefined references).*",
            log, re.MULTILINE)
        if warnings:
            raise RuntimeError("Inspect LaTeX layout before replacing the PDF:\n" + "\n".join(warnings))
        pdf = output / "main.pdf"
        pages = len(PdfReader(pdf).pages)
        shutil.copyfile(pdf, HERE / "DSC5003-report.pdf")
    validation = {"overflow_warnings": warnings, "page_size": "A4", "pages": pages,
                  "renderer": f"LaTeX / {version}"}
    (HERE / "layout_validation.json").write_text(
        json.dumps(validation, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Compiled the LaTeX report: {pages} pages")


if __name__ == "__main__":
    main()
