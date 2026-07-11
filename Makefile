.PHONY: install generate build validate evidence test verify clean-generated clean

install:
	python -m pip install -r requirements.txt

generate:
	python data/generate_synthetic_data.py

build:
	python python/run_growth_pipeline.py

validate:
	python validation/validate_growth_metrics.py

evidence:
	python python/render_growth_evidence.py

test:
	python -m pytest -q

verify: clean-generated generate build validate evidence test

clean-generated:
	rm -f growth_analytics.duckdb
	rm -f data/raw/*.csv outputs/*.csv screenshots/*.png
	rm -f validation/VALIDATION_SUMMARY.md
	rm -rf .pytest_cache

clean: clean-generated
