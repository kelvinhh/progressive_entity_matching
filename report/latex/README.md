# Standalone LaTeX report

Open `main.tex` as the main document. It uses `content.tex` and four vector PDFs in `figures/`. The folder can be copied and compiled on its own with Tectonic.

```sh
tectonic main.tex
```

The output is `main.pdf`. The first run may need to download standard TeX packages. `tectonic --only-cached main.tex` uses an existing package cache.

Both TeX files are editable. In this repository, the structured report also produces the Markdown and HTML versions. Use the [report rebuild instructions](../README.md) to refresh `content.tex`, its figures, and the submitted PDF from the shared report content.
