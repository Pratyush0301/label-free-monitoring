"""Load the project config; paths are resolved relative to the project root."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

# Project root: the source checkout, or LFM_ROOT when installed elsewhere (e.g. Docker)
ROOT = Path(os.environ.get("LFM_ROOT", Path(__file__).resolve().parents[2]))


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else ROOT / "config" / "config.yaml"
    with open(cfg_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve(rel: str | Path) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else ROOT / p
