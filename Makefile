PYTHON ?= python
.PHONY: results test notebook paper clean

results:
	$(PYTHON) -m pytest -q tests/test_results.py

test:
	$(PYTHON) -m pytest

notebook:
	$(PYTHON) -m jupyter lab notebooks/scip_smac_portfolio_tuning.ipynb

paper:
	cd paper && latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex

clean:
	cd paper && latexmk -C
