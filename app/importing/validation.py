from datetime import datetime
from math import isfinite
from typing import Any

import pandas as pd


class RowValidationError(ValueError):
    pass


def parse_timestamp(value: Any, row_number: int) -> datetime:
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        raise RowValidationError(f"row {row_number}: invalid timestamp {value!r}")
    return parsed.to_pydatetime()


def require_label(value: Any, row_number: int) -> str:
    if value is None:
        raise RowValidationError(f"row {row_number}: missing label")
    label = str(value).strip()
    if not label:
        raise RowValidationError(f"row {row_number}: blank label")
    return label


def as_finite_float(value: Any, field_name: str, row_number: int) -> float:
    if value is None or pd.isna(value):
        raise RowValidationError(f"row {row_number}: missing numeric field {field_name}")
    numeric = float(value)
    if not isfinite(numeric):
        raise RowValidationError(f"row {row_number}: non-finite numeric field {field_name}")
    return numeric


def as_safe_int(value: Any, field_name: str, row_number: int) -> int:
    numeric = as_finite_float(value, field_name, row_number)
    if numeric % 1 != 0:
        raise RowValidationError(f"row {row_number}: non-integer field {field_name}={value!r}")
    return int(numeric)
