"""Turn raw BAF rows into model inputs.

The categories of each text column are fixed at training time, so a category
never seen in training becomes missing at scoring time instead of an error.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class FeatureSpec:
    columns: list[str]
    categories: dict[str, list[str]] = field(default_factory=dict)

    @classmethod
    def fit(cls, df: pd.DataFrame, exclude: list[str]) -> FeatureSpec:
        cols = [c for c in df.columns if c not in exclude]
        cats = {
            c: sorted(df[c].dropna().unique().tolist())
            for c in cols
            if not pd.api.types.is_numeric_dtype(df[c])
        }
        return cls(cols, cats)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        x = df[self.columns].copy()
        for c, levels in self.categories.items():
            x[c] = pd.Categorical(x[c].where(x[c].isin(levels)), categories=levels)
        return x


def add_missing_indicators(x: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """For linear models: a 0/1 flag per missing-coded column (negative = missing)."""
    x = x.copy()
    for c in cols:
        if c in x:
            x[f"{c}_missing"] = (x[c] < 0).astype(float)
    return x
