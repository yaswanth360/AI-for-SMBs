"""agents/weekly-ops-agent: run a fixed list of skills, queue every proposal, write one briefing.

The agent reads only the dated exports folder named in the routine file, writes only to the
approval queue, the briefings folder and the audit log, and sends, pays and deletes nothing.
A failed skill is reported and the rest continue.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import yaml

from .run import run_skill
from .security import audit


class RoutineError(ValueError):
    pass


def _safe_path(folder: Path, name: str) -> Path:
    p = (folder / name).resolve()
    if folder.resolve() not in p.parents and p != folder.resolve():
        raise RoutineError(f"{name!r} is outside the inputs folder; the agent reads only that folder")
    return p


def run_routine(routine_file: str | Path, skills_root: str | Path, provider_factory=None, today: str | None = None) -> dict:
    r = yaml.safe_load(Path(routine_file).read_text(encoding="utf-8")) or {}
    approver = r.get("approver") or ""
    if not approver:
        raise RoutineError("the routine needs an approver's name")
    folder = Path(r.get("inputs_folder", "exports")).expanduser()
    steps = r.get("steps") or []
    allowed = {s["skill"] for s in steps}
    max_calls = int((r.get("budget") or {}).get("max_model_calls_total", 20))
    no_model = bool(r.get("no_model", False))
    results, failures, calls = [], [], 0
    audit.append("agent_started", skill="weekly-ops-agent", routine=r.get("name", ""), steps=sorted(allowed))
    for step in steps:
        name = step["skill"]
        skill_dir = Path(skills_root) / name
        if not (skill_dir / "SKILL.md").exists():
            failures.append({"skill": name, "error": "not found"})
            continue
        if calls >= max_calls and not no_model:
            failures.append({"skill": name, "error": "run budget used up; skipped"})
            continue
        try:
            files = {k: _safe_path(folder, v) for k, v in (step.get("inputs") or {}).items()}
            params = dict(step.get("params") or {})
            if today:
                params.setdefault("today", today)
            provider = provider_factory(name) if provider_factory else None
            out = run_skill(skill_dir, files, params, step.get("owner_notes", ""), provider=provider,
                            no_model=no_model or step.get("no_model", False))
            calls += 0 if (no_model or step.get("no_model")) else 1
            results.append({"skill": name, "result": out})
        except Exception as err:  # one failure does not stop the run
            failures.append({"skill": name, "error": str(err)[:300]})
    briefing = write_briefing(r, results, failures, approver, today)
    audit.append("agent_finished", skill="weekly-ops-agent", ran=len(results), failed=len(failures), briefing=briefing["path"])
    return {"results": results, "failures": failures, "briefing": briefing}


def _risks(name: str, out: dict) -> list[str]:
    c = out.get("computed") or {}
    lines = []
    for a in c.get("at_risk", []):
        lines.append(f"{a['item']}: {a['message']}")
    for w in c.get("short_weeks", []):
        lines.append(f"cash below your safety level in week {w}")
    if c.get("disputed"):
        lines.append(f"{len(c['disputed'])} disputed invoice(s) need you, not a reminder")
    for f in out.get("flags", []):
        if f.get("type") in {"instruction_in_input", "possible_payment_fraud", "possible_listing_hijack"}:
            lines.append(f"{f['type'].replace('_', ' ')} in {f.get('source', name)}, quarantined for you to read")
    return lines


SETTINGS_KEYS = {"stage_days", "levers", "schedule_days", "services", "always_handoff", "items", "cannot_prove", "event_weeks"}


def write_briefing(r: dict, results: list, failures: list, approver: str, today: str | None = None) -> dict:
    stamp = today or dt.datetime.now().strftime("%Y-%m-%d")
    folder = Path(r.get("briefings_folder", "briefings"))
    folder.mkdir(parents=True, exist_ok=True)
    pending = [pid for x in results for pid in x["result"].get("_run", {}).get("approvals_pending", [])]
    lines = [f"# {r.get('name', 'Weekly briefing')}, {stamp}", "", f"For {approver}. Nothing has been sent, paid or deleted.", "",
             "## What happened"]
    for x in results:
        c = x["result"].get("computed") or {}
        counts = ", ".join(f"{len(v)} {k.replace('_', ' ')}" for k, v in c.items()
                           if isinstance(v, list) and v and k not in SETTINGS_KEYS)
        lines.append(f"- {x['skill']}: {counts or 'ran'}")
    lines += ["", "## Needs a decision"]
    lines += [f"- {pid}" for pid in pending] or ["- nothing in the approval queue"]
    calc_only = [x["skill"] for x in results if x["result"].get("_run", {}).get("route", "").startswith("none")]
    if calc_only:
        lines.append(f"- calculator-only runs ({', '.join(calc_only)}) produce figures, not drafts; set a model in each "
                     "skill's config.yaml and no_model: false to get drafts in the queue")
    lines.append("")
    lines.append("Approve or reject each with: python -m smb_skills approvals approve ID --name \"%s\"" % approver)
    lines += ["", "## At risk"]
    risks = list(dict.fromkeys(f"- {x['skill']}: {line}" for x in results for line in _risks(x["skill"], x["result"])))
    lines += risks or ["- nothing flagged"]
    if failures:
        lines += ["", "## Skills that failed (the rest still ran)"] + [f"- {f['skill']}: {f['error']}" for f in failures]
    path = folder / f"{stamp}-briefing.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (folder / f"{stamp}-run.json").write_text(json.dumps({"failures": failures, "pending": pending}, indent=2), encoding="utf-8")
    return {"path": str(path), "pending": pending, "text": "\n".join(lines)}
