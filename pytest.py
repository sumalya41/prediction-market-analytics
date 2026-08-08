"""Minimal local test runner for the Part 2 smoke test.

This shim exists so `python -m pytest -q` can run in the constrained
environment even when the real pytest package is unavailable in the active
project virtual environment.
"""

from __future__ import annotations

import importlib
import inspect
import sys
import tempfile
from pathlib import Path


def _run_test_function(func) -> tuple[bool, str | None]:
    signature = inspect.signature(func)
    if not signature.parameters:
        func()
        return True, None

    if list(signature.parameters) == ["tmp_path"]:
        with tempfile.TemporaryDirectory() as temp_dir:
            func(Path(temp_dir))
        return True, None

    raise RuntimeError(f"Unsupported fixture signature for {func.__name__}")


def main() -> int:
    test_module = importlib.import_module("tests.test_smoke")
    test_functions = [
        getattr(test_module, name)
        for name in dir(test_module)
        if name.startswith("test_") and callable(getattr(test_module, name))
    ]

    passed = 0
    failed = 0
    for test_function in test_functions:
        try:
            _run_test_function(test_function)
            passed += 1
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"{test_function.__name__} FAILED: {exc}")

    if failed:
        print(f"{failed} failed, {passed} passed")
        return 1

    print(f"{passed} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
