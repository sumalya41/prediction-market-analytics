"""Project-wide compatibility shims for third-party libraries.

Some packages do not expose a ``__version__`` attribute even though they are
installed and import cleanly. This file adds the missing attribute at runtime by
reading the distribution metadata, which keeps version checks working across the
project without modifying vendor code.
"""

from __future__ import annotations

from importlib import import_module
from importlib.metadata import PackageNotFoundError, version


def _ensure_version_attr(module_name: str, distribution_name: str | None = None) -> None:
    """Attach __version__ to an imported module if the package omits it."""

    try:
        module = import_module(module_name)
    except ImportError:
        return

    if hasattr(module, "__version__"):
        return

    package_name = distribution_name or module_name
    try:
        module.__version__ = version(package_name)
    except PackageNotFoundError:
        pass


_ensure_version_attr("dotenv", "python-dotenv")
_ensure_version_attr("pytrends", "pytrends")
_ensure_version_attr("yaml", "PyYAML")
