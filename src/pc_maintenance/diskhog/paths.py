"""Per-user storage locations (XDG base directories on Linux)."""

import os
import sys
from pathlib import Path


def _base(variable: str, default: str) -> Path:
    value = os.environ.get(variable, "")
    if sys.platform.startswith("linux") and os.path.isabs(value):
        return Path(value)
    return Path.home() / default


def cache_home() -> Path:
    return _base("XDG_CACHE_HOME", ".cache")


def data_home() -> Path:
    return _base("XDG_DATA_HOME", ".local/share")
