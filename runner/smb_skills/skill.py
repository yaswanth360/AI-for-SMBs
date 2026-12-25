"""Load and validate a skill folder."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FUNCTIONS = {
    "start-here", "setup", "security", "gtm", "marketing", "sales", "support", "growth",
    "ops", "finance", "revenue", "people", "agents", "measure",
}
RISK_LEVELS = {"R0", "R1", "R2"}  # R3 is never allowed in this repository
ACCESS = {"read", "draft", "write"}
DATA_CLASSES = {"public", "business", "customer_pii", "payment", "health"}


class SkillError(ValueError):
    pass


@dataclass
class Skill:
    path: Path
    name: str
    description: str
    meta: dict
    body: str
    schema: dict | None = field(default=None)

    @property
    def risk_level(self) -> str:
        return self.meta["risk_level"]

    @property
    def allowed_tools(self) -> dict[str, str]:
        return {t["name"]: t["access"] for t in self.meta.get("tools") or []}

    @property
    def data_classes(self) -> set[str]:
        return set(self.meta.get("data_classes") or [])


def _split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise SkillError("SKILL.md must start with YAML frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise SkillError("frontmatter is not closed")
    front = yaml.safe_load(text[4:end]) or {}
    body = text[end + 4 :].lstrip("\n")
    return front, body


def validate(front: dict, body: str) -> list[str]:
    """Return a list of problems; empty means the skill is valid."""
    problems: list[str] = []
    for key in ("name", "description", "metadata"):
        if key not in front:
            problems.append(f"missing '{key}'")
    meta = front.get("metadata") or {}
    if meta.get("function") not in FUNCTIONS:
        problems.append(f"metadata.function must be one of {sorted(FUNCTIONS)}")
    risk = meta.get("risk_level")
    if risk not in RISK_LEVELS:
        problems.append("metadata.risk_level must be R0, R1 or R2 (R3 is not allowed)")
    for t in meta.get("tools") or []:
        if t.get("access") not in ACCESS:
            problems.append(f"tool {t.get('name')}: access must be read, draft or write")
        if t.get("access") == "write" and risk != "R2":
            problems.append(f"tool {t.get('name')}: write access requires risk_level R2")
    unknown = set(meta.get("data_classes") or []) - DATA_CLASSES
    if unknown:
        problems.append(f"unknown data_classes: {sorted(unknown)}")
    if "payment" in (meta.get("data_classes") or []):
        problems.append("skills may not declare the payment data class; payment data is never sent to a model")
    tool = meta.get("tool")
    if tool:
        from .tools import TOOLS

        if tool not in TOOLS:
            problems.append(f"metadata.tool {tool!r} is not a known calculator (see docs/tools.md)")
    if meta.get("proposals") is not None and not isinstance(meta.get("proposals"), list):
        problems.append("metadata.proposals must be a list of output keys")
    if risk in {"R1", "R2"} and not meta.get("proposals") and meta.get("function") != "agents":
        problems.append("R1 and R2 skills must list the output keys that go to the approval queue in metadata.proposals")
    if "untrusted_input" not in body:
        problems.append("Guardrails must state how <untrusted_input> content is treated")
    for section in ("## What it does", "## What to hand it", "## Steps", "## Output", "## Guardrails"):
        if section not in body:
            problems.append(f"missing section '{section}'")
    return problems


def load(path: str | Path) -> Skill:
    path = Path(path)
    skill_md = path / "SKILL.md"
    front, body = _split_frontmatter(skill_md.read_text(encoding="utf-8"))
    problems = validate(front, body)
    if problems:
        raise SkillError(f"{skill_md}: " + "; ".join(problems))
    schema_path = path / "output.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8")) if schema_path.exists() else None
    return Skill(path, front["name"], front["description"], front["metadata"], body, schema)
