"""setup/model-router: choose local or hosted for a skill from its data and its config."""
from __future__ import annotations

import os

from .skill import Skill

def choose_route(skill: Skill, cfg: dict) -> tuple[str, str]:
    wanted = cfg.get("route", "local")
    classes = skill.data_classes
    if wanted not in {"local", "hosted"}:
        raise ValueError("route must be local or hosted")
    if wanted == "hosted" and "health" in classes and os.environ.get("SMB_HOSTED_HEALTH_AGREEMENT") != "yes":
        return "local", "health data stays local unless SMB_HOSTED_HEALTH_AGREEMENT=yes (a signed BAA or equivalent)"
    if wanted == "hosted":
        return "hosted", "config.yaml chose hosted; personal data is redacted first"
    return "local", "config.yaml chose local; data stays on this machine"


def provider_for(route: str, cfg: dict):
    from .providers import AnthropicProvider, OpenAICompatibleProvider

    side = cfg[route]
    if not side.get("model"):
        raise ValueError(f"set {route}.model in the skill's config.yaml or the SMB_MODEL environment variable")
    if side.get("provider") == "anthropic":
        return AnthropicProvider(side["model"], base_url=side.get("base_url") or "https://api.anthropic.com")
    p = OpenAICompatibleProvider(side["model"], side.get("base_url") or "http://localhost:11434/v1")
    if route == "hosted":
        p.is_local = False
    return p
