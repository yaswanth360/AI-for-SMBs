"""Shared helpers for calculators. Calculators are plain code: no model, no network."""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

import yaml


class ToolError(ValueError):
    """Raised when inputs are missing or malformed. The message is shown to the owner."""


def read_csv(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def read_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def num(value, default: float | None = 0.0) -> float:
    if value in (None, ""):
        if default is None:
            raise ToolError("a required number is empty")
        return default
    text = str(value).replace(",", "").replace("$", "").strip()
    if text.endswith("%"):
        return float(text[:-1]) / 100
    return float(text)


def day(value) -> dt.date:
    if isinstance(value, dt.date):
        return value
    text = str(value).strip()[:10]
    try:
        return dt.date.fromisoformat(text)
    except ValueError as err:
        raise ToolError(f"dates must look like 2026-01-31, got {value!r}") from err


def today(params) -> dt.date:
    return day(params["today"]) if params.get("today") else dt.date.today()


def truthy(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "x"}


def need(inputs: dict, *names):
    missing = [n for n in names if n not in inputs]
    if missing:
        raise ToolError(f"missing input file(s): {', '.join(missing)}")


def int_list(value, default):
    if value in (None, ""):
        return list(default)
    if isinstance(value, (list, tuple)):
        return [int(v) for v in value]
    return [int(v) for v in str(value).split(",") if v.strip()]


def r2(x: float) -> float:
    return round(x + 0.0, 2)
