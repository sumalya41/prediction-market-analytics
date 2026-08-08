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
