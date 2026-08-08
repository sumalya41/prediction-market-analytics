install:
	python -m venv .venv
	.venv/Scripts/python -m pip install --upgrade pip
	.venv/Scripts/python -m pip install -r requirements.txt

init:
	@echo "TODO: init script not added in Part 1 scaffold"

demo:
	@echo "TODO: demo pipeline not added in Part 1 scaffold"

test:
	.venv/Scripts/python -m pytest -q
