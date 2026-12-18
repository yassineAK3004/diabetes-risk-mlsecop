"""Strict CDC UCI 891 schema contract shared by every data stage."""
from __future__ import annotations

import re
import numpy as np
import pandas as pd

FEATURES = (
    "HighBP", "HighChol", "CholCheck", "BMI", "Smoker", "Stroke",
    "HeartDiseaseorAttack", "PhysActivity", "Fruits", "Veggies",
    "HvyAlcoholConsump", "AnyHealthcare", "NoDocbcCost", "GenHlth",
    "MentHlth", "PhysHlth", "DiffWalk", "Sex", "Age", "Education",
    "Income",
)
TARGET = "Diabetes_binary"
COLUMNS = (*FEATURES, TARGET)


def _key(name: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())


def validate_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Return canonical-column data or raise ValueError (fail closed)."""
    if not isinstance(frame, pd.DataFrame):
        raise ValueError("Expected a pandas DataFrame")
    expected = {_key(name): name for name in COLUMNS}
    renamed: dict[object, str] = {}
    for column in frame.columns:
        key = _key(column)
        if key not in expected:
            raise ValueError(f"Unexpected column: {column}")
        name = expected[key]
        if name in renamed.values():
            raise ValueError(f"Duplicate normalized column: {name}")
        renamed[column] = name
    absent = sorted(set(COLUMNS) - set(renamed.values()))
    if absent:
        raise ValueError(f"Missing required columns: {', '.join(absent)}")
    clean = frame.rename(columns=renamed).loc[:, list(COLUMNS)].copy()
    if clean.empty:
        raise ValueError("Dataset cannot be empty")
    for column in COLUMNS:
        try:
            clean[column] = pd.to_numeric(clean[column], errors="raise")
        except (TypeError, ValueError) as error:
            raise ValueError(f"Non-numeric data in {column}") from error
    if clean.isna().any().any():
        bad = clean.columns[clean.isna().any()].tolist()
        raise ValueError(f"Missing values in columns: {bad}")
    if not np.isfinite(clean.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite numeric values found")
    if not clean[TARGET].isin((0, 1)).all():
        raise ValueError("Diabetes_binary must only contain 0 or 1")
    clean[TARGET] = clean[TARGET].astype(int)
    return clean.reset_index(drop=True)
