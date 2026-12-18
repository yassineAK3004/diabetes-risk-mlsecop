"""Validated, deterministic stratified train/validation/test split."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split
from .schema import COLUMNS, TARGET, validate_frame

SEED = 42
OUTPUT_FILES = ("train.csv", "validation.csv", "test.csv")


def compute_hash(directory: str | Path) -> str:
    """SHA-256 of bytes(train.csv || validation.csv || test.csv)."""
    digest = hashlib.sha256()
    for filename in OUTPUT_FILES:
        with (Path(directory) / filename).open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def prepare_dataset(input_file: str | Path, output_dir: str | Path) -> dict:
    frame = validate_frame(pd.read_csv(input_file))
    if frame[TARGET].nunique() != 2 or min(frame[TARGET].value_counts()) < 10:
        raise ValueError("Insufficient samples per class for stratified splitting")
    train, remainder = train_test_split(frame, test_size=0.20, stratify=frame[TARGET], random_state=SEED)
    validation, test = train_test_split(
        remainder, test_size=0.50, stratify=remainder[TARGET], random_state=SEED
    )
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    partitions = (train, validation, test)
    for filename, partition in zip(OUTPUT_FILES, partitions):
        partition = partition.loc[:, list(COLUMNS)].reset_index(drop=True)
        partition.to_csv(directory / filename, index=False, encoding="utf-8", lineterminator="\n")
    manifest = {
        "source": "UCI Machine Learning Repository dataset 891",
        "seed": SEED,
        "columns": list(COLUMNS),
        "counts": {name.removesuffix(".csv"): int(len(part)) for name, part in zip(OUTPUT_FILES, partitions)},
        "data_hash": compute_hash(directory),
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"Validated 21 features and target; partitions={manifest['counts']}; sha256={manifest['data_hash']}")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/raw/cdc_uci891.csv")
    parser.add_argument("--output-dir", default="data/processed")
    args = parser.parse_args()
    prepare_dataset(args.input, args.output_dir)
