"""security/audit-log: append-only JSONL, each line chained to the last by a SHA-256 hash.

The log records what ran, on which route, and what was decided. It never stores the
customer data a skill saw: inputs are recorded by hash and size only.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path

GENESIS = "0" * 64


def log_path() -> Path:
    return Path(os.environ.get("SMB_AUDIT_LOG", "logs/audit.jsonl"))


def _hash(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()


def last_hash(path: Path) -> str:
    if not path.exists() or path.stat().st_size == 0:
        return GENESIS
    with path.open("rb") as f:
        lines = f.read().splitlines()
    return json.loads(lines[-1])["hash"] if lines else GENESIS


def append(event: str, **fields) -> dict:
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    prev = last_hash(path)
    body = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "event": event, **fields, "prev": prev}
    body["hash"] = _hash(prev, {k: v for k, v in body.items() if k != "hash"})
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(body, ensure_ascii=False) + "\n")
    return body


def verify(path: Path | None = None) -> tuple[bool, str]:
    path = Path(path) if path else log_path()
    if not path.exists():
        return True, "no log yet"
    prev = GENESIS
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        rec = json.loads(line)
        if rec.get("prev") != prev:
            return False, f"line {n}: chain broken (a line was removed or reordered)"
        expect = _hash(prev, {k: v for k, v in rec.items() if k != "hash"})
        if rec.get("hash") != expect:
            return False, f"line {n}: contents changed after it was written"
        prev = rec["hash"]
    return True, f"{n} lines, chain intact"


def summary(path) -> dict:
    path = Path(path)
    out = {"runs": 0, "approved": 0, "rejected": 0, "failed": 0, "by_skill": {}}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        ev, skill = rec.get("event"), rec.get("skill", "?")
        s = out["by_skill"].setdefault(skill, {"runs": 0, "approved": 0, "rejected": 0, "failed": 0})
        key = {"run": "runs", "approved": "approved", "rejected": "rejected", "run_failed": "failed"}.get(ev)
        if key:
            out[key] += 1
            s[key] += 1
    return out


def input_fingerprint(text: str) -> dict:
    return {"sha256": hashlib.sha256(text.encode()).hexdigest()[:16], "chars": len(text)}
