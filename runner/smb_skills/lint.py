"""Validate every skill folder: frontmatter, risk rules, sections and evals."""
from __future__ import annotations

from pathlib import Path

from .skill import SkillError, load


def lint_tree(root: Path) -> list[str]:
    problems: list[str] = []
    names: set[str] = set()
    for skill_md in sorted(root.glob("*/*/SKILL.md")):
        folder = skill_md.parent
        try:
            skill = load(folder)
        except SkillError as err:
            problems.append(str(err))
            continue
        if skill.name != folder.name:
            problems.append(f"{folder}: name '{skill.name}' must match folder name")
        if skill.name in names:
            problems.append(f"{folder}: duplicate skill name '{skill.name}'")
        names.add(skill.name)
        if skill.meta.get("function") != folder.parent.name:
            problems.append(f"{folder}: metadata.function must match parent folder '{folder.parent.name}'")
        if not (folder / "config.yaml").exists():
            problems.append(f"{folder}: missing config.yaml (where the model runs)")
        evals = folder / "evals" / "cases.yaml"
        if not evals.exists():
            problems.append(f"{folder}: missing evals/cases.yaml")
        elif "injection" not in evals.read_text(encoding="utf-8"):
            problems.append(f"{folder}: evals must include at least one prompt injection case")
    return problems
