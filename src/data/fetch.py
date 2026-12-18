"""Download UCI dataset 891 on demand; never run network IO during tests."""
from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd
from .schema import TARGET, validate_frame


def fetch_dataset(output: str | Path = "data/raw/cdc_uci891.csv") -> Path:
    from ucimlrepo import fetch_ucirepo

    dataset = fetch_ucirepo(id=891)
    features = dataset.data.features
    target = dataset.data.targets
    if features is None or target is None:
        raise ValueError("UCI 891 did not return both features and targets")
    if isinstance(target, pd.Series):
        target = target.to_frame(name=TARGET)
    frame = pd.concat([features.reset_index(drop=True), target.reset_index(drop=True)], axis=1)
    frame = validate_frame(frame)
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(destination, index=False, encoding="utf-8", lineterminator="\n")
    print(f"Fetched UCI 891: {len(frame)} rows; {len(frame.columns) - 1} features -> {destination}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/raw/cdc_uci891.csv")
    args = parser.parse_args()
    fetch_dataset(args.output)
