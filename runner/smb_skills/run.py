"""Run a skill: python -m smb_skills run <skill_dir> --input FILE [--input FILE] [--owner-notes FILE]"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import guard
from .providers import Provider, from_env
from .skill import Skill, load


class RouteRefused(RuntimeError):
    pass


def _validate_schema(data: dict, schema: dict | None) -> str | None:
    if schema is None:
        return None
    try:
        import jsonschema  # optional dependency
    except ImportError:
        missing = [k for k in schema.get("required", []) if k not in data]
        return f"missing keys: {missing}" if missing else None
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as err:
        return err.message
    return None


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start : end + 1])


def build_prompts(skill: Skill, inputs: dict[str, str], owner_notes: str, provider: Provider) -> tuple[str, str, int]:
    classes = skill.data_classes
    if "health" in classes and not provider.is_local and os.environ.get("SMB_HOSTED_HEALTH_AGREEMENT") != "yes":
        raise RouteRefused(
            f"{skill.name} handles health data. Use a local model, or set SMB_HOSTED_HEALTH_AGREEMENT=yes "
            "only if your provider has signed a BAA or equivalent."
        )
    redact = "customer_pii" in classes and not provider.is_local and skill.meta.get("model_profile", {}).get(
        "route_when_pii"
    ) != "hosted"

    removed = 0
    blocks = []
    for label, content in inputs.items():
        content, n = guard.strip_payment_data(content)
        removed += n
        if redact:
            content = guard.redact_pii(content)
        blocks.append(guard.wrap_untrusted(label, content))

    system = "\n\n".join(
        part
        for part in (
            guard.SYSTEM_PREAMBLE,
            f"# Skill: {skill.name}\n\n{skill.body}",
            f"# Owner's instructions (trusted)\n\n{owner_notes}" if owner_notes else "",
            f"# Output schema\n\n{json.dumps(skill.schema)}" if skill.schema else "",
        )
        if part
    )
    user = "Run the skill on these inputs.\n\n" + "\n\n".join(blocks)
    return system, user, removed


def run(skill: Skill, inputs: dict[str, str], owner_notes: str, provider: Provider) -> dict:
    system, user, removed = build_prompts(skill, inputs, owner_notes, provider)
    raw = provider.complete(system, user)
    try:
        data = _parse_json(raw)
        problem = _validate_schema(data, skill.schema)
    except (ValueError, json.JSONDecodeError) as err:
        data, problem = {}, f"not valid JSON: {err}"
    if problem:  # one retry with the validation error, which keeps small open models on track
        raw = provider.complete(system, user + f"\n\nYour last answer was rejected: {problem}. Reply with valid JSON only.")
        data = _parse_json(raw)
        problem = _validate_schema(data, skill.schema)
        if problem:
            raise ValueError(f"model output failed validation twice: {problem}")

    if not isinstance(data.get("flags"), list):
        data["flags"] = []
    flags = data["flags"]
    flags.extend(guard.check_output(json.dumps(data), owner_notes))
    if removed:
        flags.append({"type": "payment_data_removed", "detail": f"{removed} payment detail(s) removed before the model saw the input"})
    data["_run"] = {"skill": skill.name, "risk_level": skill.risk_level, "sent": False}
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="smb_skills")
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run a skill")
    r.add_argument("skill_dir")
    r.add_argument("--input", action="append", default=[], help="input file (outside data, treated as untrusted)")
    r.add_argument("--owner-notes", help="file with the owner's own instructions (trusted)")
    v = sub.add_parser("validate", help="check every skill under a folder")
    v.add_argument("root", nargs="?", default="skills")
    args = parser.parse_args(argv)

    if args.cmd == "validate":
        from .lint import lint_tree

        problems = lint_tree(Path(args.root))
        for p in problems:
            print(p)
        return 1 if problems else 0

    skill = load(args.skill_dir)
    inputs = {Path(p).name: Path(p).read_text(encoding="utf-8") for p in args.input}
    notes = Path(args.owner_notes).read_text(encoding="utf-8") if args.owner_notes else ""
    result = run(skill, inputs, notes, from_env())
    json.dump(result, sys.stdout, indent=2)
    print()
    return 0
