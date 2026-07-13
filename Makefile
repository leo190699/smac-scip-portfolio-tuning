.PHONY: results test notebook paper clean

results:
	python scripts/build_results.py

test:
	python scripts/verify_publication.py
	pytest

notebook:
	python scripts/build_notebook.py

paper:
	cd paper && latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex

clean:
	cd paper && latexmk -C || true
