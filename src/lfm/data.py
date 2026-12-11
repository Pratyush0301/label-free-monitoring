"""Find, load and verify the BAF files.

Verification only reads the label to report fraud rates per month and variant.
It is part of milestone 1 (data checks), not of the monitor, which must never
read labels before their release.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd

_VARIANT_RE = re.compile(r"variant[\s_-]*([ivx]+)", re.IGNORECASE)


def variant_name(path: Path) -> str:
    """Map a file name to 'base' or 'variant_i' .. 'variant_v'."""
    stem = path.stem
    if stem.lower().startswith("base"):
        return "base"
    m = _VARIANT_RE.search(stem)
    if m:
        return f"variant_{m.group(1).lower()}"
    raise ValueError(f"Unrecognised BAF file name: {path.name}")


def find_files(raw_dir: Path, patterns: list[str]) -> dict[str, Path]:
    """Return {variant: path}; Parquet wins over CSV when both exist."""
    found: dict[str, Path] = {}
    for pattern in patterns:
        for p in sorted(raw_dir.glob(pattern)):
            name = variant_name(p)
            if name not in found or p.suffix == ".parquet":
                found[name] = p
    return dict(sorted(found.items()))


def sha256(path: Path, block: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(block):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path, columns: list[str] | None = None) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path, columns=columns)
    return pd.read_csv(path, usecols=columns)


def summarise(df: pd.DataFrame, label: str, month: str) -> dict:
    """Row count, column count, month range and fraud rate per month."""
    per_month = (
        df.groupby(month)[label].agg(rows="size", frauds="sum", fraud_rate="mean").reset_index()
    )
    return {
        "rows": len(df),
        "n_columns": df.shape[1],
        "months": sorted(int(m) for m in df[month].unique()),
        "fraud_rate": float(df[label].mean()),
        "per_month": per_month,
    }
