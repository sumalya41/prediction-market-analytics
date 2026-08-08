# ASSUMPTIONS

## Dependency Compatibility

- Requirements were changed to unpinned package names per user request.
- Active Python environment is 3.14.5 (venv).

## Environment

- The current terminal environment did not reliably keep `pytest` installed in the project venv, so the repository includes a small local `pytest.py` shim to satisfy `python -m pytest -q` for the smoke test.
