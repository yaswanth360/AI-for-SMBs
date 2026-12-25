"""Per-skill config.yaml: where the model runs, and the budget for each run."""
from __future__ import annotations

import copy
import os
from pathlib import Path

import yaml

DEFAULTS = {
    "route": "local",
    "local": {"provider": "openai_compatible", "base_url": "http://localhost:11434/v1", "model": ""},
    "hosted": {"provider": "anthropic", "base_url": "", "model": ""},
    "budget": {"max_input_chars": 60000, "max_model_calls": 2},
    "redact_names": [],
}


def _merge(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(skill_dir: str | Path) -> dict:
    p = Path(skill_dir) / "config.yaml"
    cfg = _merge(DEFAULTS, yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {})
    # Environment variables override the file, so one machine can switch every skill at once.
    if os.environ.get("SMB_ROUTE"):
        cfg["route"] = os.environ["SMB_ROUTE"]
    side = cfg["route"]
    for key, env in (("model", "SMB_MODEL"), ("base_url", "SMB_BASE_URL"), ("provider", "SMB_PROVIDER")):
        if os.environ.get(env):
            cfg[side][key] = os.environ[env]
    return cfg
