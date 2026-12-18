"""Offline tests: only synthetic data, no UCI service required."""
from __future__ import annotations

import json
import subprocess
import sys
import pandas as pd
import pytest
from src.data.prepare import prepare_dataset
from src.data.report import write_report
from src.data.schema import COLUMNS, TARGET, validate_frame


def synthetic(n: int = 200) -> pd.DataFrame:
    data = {column: [i % 5 for i in range(n)] for column in COLUMNS}
    data[TARGET] = [i % 2 for i in range(n)]
    return pd.DataFrame(data)


def test_schema_has_exactly_21_features_and_target():
    df = synthetic()
    assert list(validate_frame(df).columns) == list(COLUMNS)
    assert len(COLUMNS) == 22


def test_normalized_column_name_is_accepted():
    df = synthetic().rename(columns={"HighBP": " high_bp "})
    assert "HighBP" in validate_frame(df).columns


def test_missing_column_is_rejected():
    with pytest.raises(ValueError, match="Missing required columns: HighBP"):
        validate_frame(synthetic().drop(columns="HighBP"))


def test_unexpected_column_and_bad_target_rejected():
    with pytest.raises(ValueError, match="Unexpected column"):
        validate_frame(synthetic().assign(Extra=0))
    invalid = synthetic()
    invalid.loc[0, TARGET] = 2
    with pytest.raises(ValueError, match="only contain 0 or 1"):
        validate_frame(invalid)


def test_reproducible_splits_and_report(tmp_path):
    raw = tmp_path / "raw.csv"
    synthetic().to_csv(raw, index=False)
    a, b = tmp_path / "a", tmp_path / "b"
    first, second = prepare_dataset(raw, a), prepare_dataset(raw, b)
    assert first == second
    assert first["counts"] == {"train": 160, "validation": 20, "test": 20}
    for name in ("train.csv", "validation.csv", "test.csv", "manifest.json"):
        assert (a / name).read_bytes() == (b / name).read_bytes()
    output = write_report(a, tmp_path / "reports", "a" * 40, "test-1")
    report = json.loads(output.read_text())
    assert report == {"sha": "a" * 40, "run": "test-1", "data_hash": first["data_hash"], "data_validation": True}


def test_missing_column_cli_exits_nonzero(tmp_path):
    raw = tmp_path / "broken.csv"
    synthetic().drop(columns="BMI").to_csv(raw, index=False)
    result = subprocess.run(
        [sys.executable, "-m", "src.data.prepare", "--input", str(raw), "--output-dir", str(tmp_path / "processed")],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Missing required columns: BMI" in result.stderr
    assert not (tmp_path / "processed" / "train.csv").exists()


def test_modified_partition_is_rejected_by_report(tmp_path):
    raw = tmp_path / "raw.csv"
    synthetic().to_csv(raw, index=False)
    out = tmp_path / "processed"
    prepare_dataset(raw, out)
    with (out / "test.csv").open("a") as handle:
        handle.write("0\n")
    with pytest.raises(ValueError):
        write_report(out, tmp_path / "report", "a" * 40, "run-1")
