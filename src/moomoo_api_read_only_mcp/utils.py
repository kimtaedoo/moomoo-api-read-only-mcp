from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

import pandas as pd


class MoomooReadOnlyError(RuntimeError):
    """Raised when the moomoo API returns an error or malformed response."""


def ensure_range(name: str, value: int, minimum: int, maximum: int) -> int:
    if value < minimum or value > maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}: {value}")
    return value


def normalize_scalar(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return getattr(value, "name", str(value))
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return str(value)


def dataframe_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        records.append({key: normalize_scalar(val) for key, val in row.items()})
    return records


def first_row(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        raise MoomooReadOnlyError("moomoo returned an empty dataframe")
    row = df.iloc[0].to_dict()
    return {key: normalize_scalar(val) for key, val in row.items()}


def as_float(value: Any) -> float | None:
    normalized = normalize_scalar(value)
    if normalized is None:
        return None
    try:
        return float(normalized)
    except (TypeError, ValueError):
        return None
