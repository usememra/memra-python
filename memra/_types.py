from __future__ import annotations

from typing import Any


def _filter_none(d: dict[str, Any]) -> dict[str, Any]:
    """Remove keys with None values from a dictionary."""
    return {k: v for k, v in d.items() if v is not None}
