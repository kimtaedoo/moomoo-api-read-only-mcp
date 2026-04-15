from __future__ import annotations

from datetime import datetime
from enum import Enum

from moomoo_api_read_only_mcp.utils import normalize_scalar


class SampleEnum(Enum):
    VALUE = 1


def test_normalize_scalar_handles_basic_types() -> None:
    assert normalize_scalar("abc") == "abc"
    assert normalize_scalar(123) == 123
    assert normalize_scalar(1.5) == 1.5
    assert normalize_scalar(True) is True


def test_normalize_scalar_handles_enum_and_datetime() -> None:
    assert normalize_scalar(SampleEnum.VALUE) == "VALUE"
    assert normalize_scalar(datetime(2026, 4, 15, 10, 30, 0)) == "2026-04-15T10:30:00"
