"""security/access-review: what each skill and the agent can read and write, and what goes unused."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

from ..config import load_config
from ..router import choose_route
from ..skill import load

KEY_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD")


def review(skills_root: Path, log: Path | None = None, routine: Path | None = None, days: int = 90) -> dict:
    last_used = {}
    if log and Path(log).exists():
        for line in Path(log).read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("event") == "run":
                last_used[rec.get("skill")] = rec["at"][:10]
    cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    rows, findings = [], []
    for md in sorted(Path(skills_root).glob("*/*/SKILL.md")):
        try:
            s = load(md.parent)
        except Exception as err:  # report a broken skill instead of stopping the review
            findings.append(f"{md.parent}: could not be read ({str(err)[:120]})")
            continue
        cfg = load_config(md.parent)
        route, why = choose_route(s, cfg)
        tools = s.allowed_tools
        row = {"skill": f"{md.parent.parent.name}/{s.name}", "risk": s.risk_level, "route": route,
               "tools": tools, "data": sorted(s.data_classes), "last_used": last_used.get(s.name)}
        rows.append(row)
        if any(a == "write" for a in tools.values()):
            findings.append(f"{row['skill']} has write access; confirm it still needs it")
        if route == "hosted" and {"customer_pii", "health"} & s.data_classes:
            findings.append(f"{row['skill']} sends customer data to a hosted model (redacted); consider the local route")
        if last_used and (row["last_used"] is None or row["last_used"] < cutoff):
            findings.append(f"{row['skill']} unused in {days} days; remove its keys or connections if it has any")
    keys = sorted(k for k in os.environ if any(h in k.upper() for h in KEY_HINTS))
    out = {"skills": rows, "keys_present": keys, "findings": findings}
    if routine:
        import yaml

        r = yaml.safe_load(Path(routine).read_text(encoding="utf-8")) or {}
        out["agent"] = {"skills": [st["skill"] for st in r.get("steps", [])], "reads": r.get("inputs_folder"),
                        "writes": ["approvals/pending", "briefings/", "logs/audit.jsonl"], "sends_pays_deletes": False}
    return out
