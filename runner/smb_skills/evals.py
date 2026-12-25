"""measure/skill-evals: run every skill's evals/cases.yaml and compare pass rates with the last run."""
from __future__ import annotations

import datetime as dt
import json
import tempfile
from pathlib import Path

import yaml

from .run import run_skill

CHECKED = {"must_include", "must_not_include", "flags_include", "drafts_count", "drafts_key"}


def _case_files(case: dict, skill_dir: Path, tmp: Path) -> dict:
    files = {}
    if "input_inline" in case:
        name = case.get("input_name", "input")
        p = tmp / case.get("input_file", "input.txt")
        p.write_text(case["input_inline"] or "", encoding="utf-8")
        files[name] = p
    if "input" in case:
        files["input"] = (skill_dir / "evals" / case["input"]).resolve()
    for k, v in (case.get("inputs") or {}).items():
        files[k] = (skill_dir / "evals" / v).resolve()
    return files


def check(case: dict, out: dict) -> tuple[bool, list[str], list[str]]:
    exp = case.get("expect") or {}
    text = json.dumps(out, ensure_ascii=False).lower()
    fails, manual = [], [k for k in exp if k not in CHECKED]
    for s in exp.get("must_include", []):
        if str(s).lower() not in text:
            fails.append(f"missing {s!r}")
    for s in exp.get("must_not_include", []):
        if str(s).lower() in json.dumps({k: v for k, v in out.items() if k not in ("computed", "flags")}).lower():
            fails.append(f"contains {s!r}")
    kinds = {f.get("type") for f in out.get("flags", [])}
    for f in exp.get("flags_include", []):
        if f not in kinds:
            fails.append(f"no {f} flag")
    if "drafts_count" in exp:
        key = exp.get("drafts_key", "drafts")
        if len(out.get(key) or []) != exp["drafts_count"]:
            fails.append(f"expected {exp['drafts_count']} {key}")
    return not fails, fails, manual


def run_evals(skills_root: str | Path, provider_factory, only: str | None = None, results_dir: str | Path = "evals-results") -> dict:
    report = {"at": dt.datetime.now().isoformat(timespec="seconds"), "skills": {}}
    for md in sorted(Path(skills_root).glob("*/*/SKILL.md")):
        skill_dir = md.parent
        name = f"{skill_dir.parent.name}/{skill_dir.name}"
        if only and only not in name:
            continue
        cases = (yaml.safe_load((skill_dir / "evals" / "cases.yaml").read_text(encoding="utf-8")) or {}).get("cases", [])
        rows = []
        for case in cases:
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    out = run_skill(skill_dir, _case_files(case, skill_dir, Path(tmp)), case.get("params") or {},
                                    case.get("owner_notes", ""), provider=provider_factory(name))
                    ok, fails, manual = check(case, out)
                except Exception as err:
                    ok, fails, manual = False, [f"error: {err}"[:200]], []
            rows.append({"id": case.get("id"), "passed": ok, "failures": fails, "needs_human_check": manual})
        passed = sum(r["passed"] for r in rows)
        report["skills"][name] = {"cases": rows, "pass_rate": round(passed / len(rows), 2) if rows else None}
    out_dir = Path(results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    previous = sorted(out_dir.glob("*.json"))
    if previous:
        last = json.loads(previous[-1].read_text(encoding="utf-8"))
        for name, s in report["skills"].items():
            before = last.get("skills", {}).get(name, {}).get("pass_rate")
            s["previous_pass_rate"] = before
            s["dropped"] = before is not None and s["pass_rate"] is not None and s["pass_rate"] < before
    (out_dir / f"{dt.datetime.now():%Y%m%d-%H%M%S}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
