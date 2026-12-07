PY ?= .venv/bin/python

.PHONY: setup data tables eda model forecast excel charts site deck test all clean

setup:            ## create the virtual env and install pinned packages
	uv venv --python 3.12 .venv && uv pip install --python $(PY) -r requirements.txt

data:             ## download PhonePe Pulse (pinned commit)
	bash scripts/get_data.sh

tables:           ## Pulse JSON -> tidy CSVs + totals check
	$(PY) scripts/build_tables.py

eda: tables       ## city metrics and scorecard
	$(PY) scripts/run_eda_scorecard.py

model: eda        ## sizing, unit economics, city P&L, scenarios, sensitivity
	$(PY) scripts/run_model.py

forecast: eda     ## Holt-Winters backtest and next 4 quarters
	$(PY) scripts/run_forecast.py

excel: model forecast  ## build the Excel model and recalculate it with LibreOffice
	$(PY) scripts/build_excel.py
	$(PY) scripts/recalc_excel.py --keep-values

charts: model forecast ## PNG charts in reports/images
	$(PY) scripts/make_charts.py

site: charts      ## reports/index.html (GitHub Pages)
	$(PY) scripts/build_site.py

deck: model       ## PowerPoint deck and outline
	$(PY) scripts/build_deck.py

test:
	$(PY) -m pytest -q

all: tables eda model forecast excel charts site deck test

clean:
	rm -rf model/recalculated .pytest_cache src/__pycache__ tests/__pycache__
