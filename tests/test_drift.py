import numpy as np
import pandas as pd
import pytest

from lfm.drift import is_categorical, ks_stat, numeric_shares, psi, psi_from_shares


def test_psi_zero_for_identical_shares():
    assert psi_from_shares([0.5, 0.5], [0.5, 0.5]) == pytest.approx(0.0)


def test_psi_known_value():
    expected = (0.6 - 0.5) * np.log(0.6 / 0.5) + (0.4 - 0.5) * np.log(0.4 / 0.5)
    assert psi_from_shares([0.5, 0.5], [0.6, 0.4]) == pytest.approx(expected)


def test_numeric_shares_sum_to_one_with_missing_bin():
    rng = np.random.default_rng(0)
    ref = np.r_[np.abs(rng.normal(size=900)), -np.ones(100)]
    cur = np.r_[np.abs(rng.normal(size=800)), -np.ones(200)]
    p, q = numeric_shares(ref, cur, missing_if_negative=True)
    assert p.sum() == pytest.approx(1.0)
    assert q.sum() == pytest.approx(1.0)
    assert q[-1] == pytest.approx(0.2)


def test_psi_detects_shift_but_not_resample():
    rng = np.random.default_rng(1)
    ref = pd.Series(rng.normal(size=20_000))
    same = pd.Series(rng.normal(size=20_000))
    shifted = pd.Series(rng.normal(0.5, 1, size=20_000))
    assert psi(ref, same, categorical=False) < 0.01
    assert psi(ref, shifted, categorical=False) > 0.1


def test_categorical_psi_handles_new_level():
    ref = pd.Series(["a"] * 50 + ["b"] * 50)
    cur = pd.Series(["a"] * 50 + ["c"] * 50)
    assert psi(ref, cur, categorical=True) > 1


def test_is_categorical():
    assert is_categorical(pd.Series(["x", "y"]))
    assert is_categorical(pd.Series([0.1, 0.2, 0.3] * 10))
    assert not is_categorical(pd.Series(np.arange(100.0)))


def test_ks_ignores_missing():
    ref = pd.Series([-1.0] * 50 + list(range(50)))
    cur = pd.Series(list(range(50)))
    assert ks_stat(ref, cur, missing_if_negative=True) == pytest.approx(0.0)
