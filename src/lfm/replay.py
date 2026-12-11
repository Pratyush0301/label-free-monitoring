"""Production replay: months arrive as chunks; labels arrive later.

Labels are split off before the monitor sees any data and held in a
LabelStore that releases a month's labels only `delay` months after that
month. The monitor gets feature chunks (no label column) plus the store.

Timeline assumption: the model was built when month 3's labels had matured,
and deployment starts at month 4. The delay applies to the replay months.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import pandas as pd


class LabelNotReleasedError(RuntimeError):
    pass


class LabelStore:
    """Holds labels and releases them only after the delay."""

    def __init__(self, labels: pd.DataFrame, delay: int, month_col: str = "month"):
        # labels: row_id (index), month, label
        self.__labels = labels.copy()
        self.delay = delay
        self.month_col = month_col

    def released_months(self, as_of_month: int) -> list[int]:
        months = self.__labels[self.month_col].unique()
        return sorted(int(m) for m in months if m + self.delay <= as_of_month)

    def get(self, as_of_month: int, months: list[int] | None = None) -> pd.DataFrame:
        """Labels for the requested months; raises if any is not yet released."""
        allowed = set(self.released_months(as_of_month))
        wanted = set(months) if months is not None else allowed
        early = wanted - allowed
        if early:
            raise LabelNotReleasedError(
                f"Labels for months {sorted(early)} not released at month {as_of_month} "
                f"(delay {self.delay})"
            )
        return self.__labels[self.__labels[self.month_col].isin(wanted)].copy()


@dataclass(frozen=True)
class Chunk:
    chunk_id: int
    month: int
    data: pd.DataFrame  # features + month, indexed by row_id; no label column


@dataclass
class Stream:
    features: pd.DataFrame  # row_id index, features, month, chunk_id
    labels: LabelStore
    scenario: str

    def chunks(self) -> Iterator[Chunk]:
        for cid, part in self.features.groupby("chunk_id", sort=True):
            yield Chunk(int(cid), int(part["month"].iloc[0]), part.drop(columns="chunk_id"))


def assign_chunks(
    df: pd.DataFrame, chunk_size: int, rng: np.random.Generator, month_col: str = "month"
) -> pd.Series:
    """Shuffle rows within each month and cut into near-equal chunks of about chunk_size.

    Rows inside a BAF month have no time order, so chunks are random samples of the month.
    """
    ids = pd.Series(-1, index=df.index, dtype=int)
    next_id = 0
    for _, idx in df.groupby(month_col, sort=True).groups.items():
        idx = np.asarray(idx)
        rng.shuffle(idx)
        n_chunks = max(1, round(len(idx) / chunk_size))
        for part in np.array_split(idx, n_chunks):
            ids.loc[part] = next_id
            next_id += 1
    return ids


def build_stream(
    df: pd.DataFrame,
    label: str,
    chunk_size: int,
    delay: int,
    rng: np.random.Generator,
    scenario: str,
    month_col: str = "month",
) -> Stream:
    """df: already-scenario-applied rows of the replay months, indexed by row_id."""
    chunk_id = assign_chunks(df, chunk_size, rng, month_col)
    feats = df.drop(columns=[label]).assign(chunk_id=chunk_id)
    feats = feats.sort_values(["chunk_id"], kind="stable")
    labels = df[[month_col, label]].rename(columns={label: "label"})
    return Stream(feats, LabelStore(labels, delay, month_col), scenario)
