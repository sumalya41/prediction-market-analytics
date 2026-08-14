install:
	python -m venv .venv
	.venv/Scripts/python -m pip install --upgrade pip
	.venv/Scripts/python -m pip install -r requirements.txt

init:
	.venv/Scripts/python scripts/init_db.py

demo:
	.venv/Scripts/python scripts/demo_pipeline.py

test:
	.venv/Scripts/python -m pytest -q

trends-collect:
	.venv/Scripts/python scripts/collect_google_trends.py

trends-load:
	.venv/Scripts/python scripts/load_google_trends_to_duckdb.py

trends-e2e: trends-collect trends-load

social-signals-collect:
	.venv/Scripts/python scripts/collect_social_signals.py
