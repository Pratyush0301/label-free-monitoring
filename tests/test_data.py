from pathlib import Path

import pandas as pd
import pytest

from lfm.data import find_files, sha256, summarise, variant_name


@pytest.mark.parametrize(
    "name,expected",
    [
        ("Base.csv", "base"),
        ("Variant I.csv", "variant_i"),
        ("Variant IV.parquet", "variant_iv"),
        ("variant_v.csv", "variant_v"),
    ],
)
def test_variant_name(name, expected):
    assert variant_name(Path(name)) == expected


def test_variant_name_rejects_unknown():
    with pytest.raises(ValueError):
        variant_name(Path("other.csv"))


def test_find_files_prefers_parquet(tmp_path):
    (tmp_path / "Base.csv").write_text("x")
    (tmp_path / "Base.parquet").write_text("x")
    (tmp_path / "Variant II.csv").write_text("x")
    found = find_files(tmp_path, ["*.csv", "*.parquet"])
    assert found["base"].suffix == ".parquet"
    assert set(found) == {"base", "variant_ii"}


def test_sha256_known_value(tmp_path):
    p = tmp_path / "f.txt"
    p.write_bytes(b"abc")
    assert sha256(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_summarise():
    df = pd.DataFrame({"month": [0, 0, 1, 1], "fraud_bool": [0, 1, 0, 0]})
    s = summarise(df, "fraud_bool", "month")
    assert s["rows"] == 4
    assert s["months"] == [0, 1]
    assert s["fraud_rate"] == pytest.approx(0.25)
    assert s["per_month"].set_index("month").loc[0, "fraud_rate"] == pytest.approx(0.5)
