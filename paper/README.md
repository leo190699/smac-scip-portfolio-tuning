# Paper Build

`main.tex` is the canonical research manuscript. It uses XeLaTeX, Libertinus
Serif for body text, Libertinus Sans for headings, and vector PDF figures.
Build it with:

```bash
latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex
```

The GitHub Actions paper workflow runs this command in a TeX environment and uploads `main.pdf` as an artifact.

The development machine does not contain a local TeX distribution, so the
authoritative PDF is the `main.pdf` artifact produced by the workflow. Check
that artifact before publishing a formal release.
