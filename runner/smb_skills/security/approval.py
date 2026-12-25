"""security/approval-gate: every proposed action waits in approvals/pending for a named person.

Approving records the decision and moves the file. It never sends, pays, books or deletes:
a person carries out the action in their own tools.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import secrets
from pathlib import Path

from . import audit


def root() -> Path:
    return Path(os.environ.get("SMB_APPROVALS_DIR", "approvals"))


def propose(skill: str, kind: str, payload, *, summary: str = "") -> str:
    pid = f"{dt.date.today():%Y%m%d}-{skill}-{secrets.token_hex(3)}"
    folder = root() / "pending"
    folder.mkdir(parents=True, exist_ok=True)
    item = {"id": pid, "skill": skill, "kind": kind, "summary": summary, "payload": payload,
            "proposed_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "status": "pending"}
    (folder / f"{pid}.json").write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
    audit.append("proposed", skill=skill, kind=kind, approval_id=pid)
    return pid


def list_pending() -> list[dict]:
    folder = root() / "pending"
    if not folder.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def show(pid: str) -> dict:
    for state in ("pending", "approved", "rejected"):
        p = root() / state / f"{pid}.json"
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    raise FileNotFoundError(pid)


def decide(pid: str, *, approve: bool, name: str, reason: str = "") -> dict:
    if not name.strip():
        raise ValueError("a decision needs the approver's name")
    if not approve and not reason.strip():
        raise ValueError("a rejection needs a reason, so the instructions can be improved")
    src = root() / "pending" / f"{pid}.json"
    if not src.exists():
        raise FileNotFoundError(f"{pid} is not pending")
    item = json.loads(src.read_text(encoding="utf-8"))
    state = "approved" if approve else "rejected"
    item.update(status=state, decided_by=name.strip(), reason=reason,
                decided_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    dest = root() / state
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{pid}.json").write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
    src.unlink()
    audit.append(state, skill=item["skill"], approval_id=pid, by=name.strip(), reason=reason)
    return item
