# Paper Build

`main.tex` is the canonical research manuscript. Build it with:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

The GitHub Actions paper workflow runs this command in a TeX environment and uploads `main.pdf` as an artifact.

`research_report.pdf` is a visually verified local preview generated from the same processed results because the development machine did not contain a TeX distribution. Rebuild it from the repository root with:

```bash
python scripts/build_report_preview.py
```

The preview is not a substitute for checking the CI-compiled LaTeX PDF before a formal release.
