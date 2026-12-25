"""Command line: python -m smb_skills <command>. Run with no arguments for help."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _files(pairs: list[str]) -> dict[str, Path]:
    out = {}
    for p in pairs:
        name, _, path = p.partition("=")
        if not path:
            name, path = Path(p).stem, p
        out[name] = Path(path)
    return out


def _params(pairs: list[str]) -> dict[str, str]:
    return dict(p.split("=", 1) for p in pairs)


def _print(obj):
    json.dump(obj, sys.stdout, indent=2, ensure_ascii=False, default=str)
    print()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="smb_skills", description="Run AI for SMBs skills safely.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run a skill: calculator, then model, then approval queue")
    r.add_argument("skill_dir")
    r.add_argument("--input", action="append", default=[], help="name=path (outside data, treated as untrusted)")
    r.add_argument("--param", action="append", default=[], help="key=value for the calculator")
    r.add_argument("--owner-notes", help="file with your own instructions (trusted)")
    r.add_argument("--no-model", action="store_true", help="run the calculator only")

    t = sub.add_parser("tool", help="run a calculator alone, with no model")
    t.add_argument("name")
    t.add_argument("--input", action="append", default=[])
    t.add_argument("--param", action="append", default=[])

    v = sub.add_parser("validate", help="check every skill")
    v.add_argument("root", nargs="?", default="../skills")

    rd = sub.add_parser("redact", help="security/pii-redactor: print a file with personal data masked")
    rd.add_argument("file")
    rd.add_argument("--name", action="append", default=[], help="a name to mask")

    sc = sub.add_parser("screen", help="security/injection-guard: flag instructions hidden in a file")
    sc.add_argument("file")

    ap_ = sub.add_parser("approvals", help="security/approval-gate")
    ap_.add_argument("action", choices=["list", "show", "approve", "reject"])
    ap_.add_argument("id", nargs="?")
    ap_.add_argument("--name", default="")
    ap_.add_argument("--reason", default="")

    au = sub.add_parser("audit", help="security/audit-log")
    au.add_argument("action", choices=["verify", "summary"])
    au.add_argument("--log")

    ar = sub.add_parser("access-review", help="security/access-review")
    ar.add_argument("--skills", default="../skills")
    ar.add_argument("--log", default="logs/audit.jsonl")
    ar.add_argument("--routine")

    ro = sub.add_parser("route", help="setup/model-router: which route a skill uses and why")
    ro.add_argument("skill_dir")

    ag = sub.add_parser("agent", help="agents/weekly-ops-agent: run a routine file")
    ag.add_argument("routine")
    ag.add_argument("--skills", default="../skills")
    ag.add_argument("--today")

    ev = sub.add_parser("evals", help="measure/skill-evals: run every skill's test cases")
    ev.add_argument("--skills", default="../skills")
    ev.add_argument("--only")

    a = ap.parse_args(argv)
    try:
        return _dispatch(a)
    except (ValueError, FileNotFoundError, RuntimeError) as err:  # plain message, no traceback, for owners
        print(f"Error: {err}", file=sys.stderr)
        return 2


def _dispatch(a) -> int:

    if a.cmd == "validate":
        from .lint import lint_tree

        problems = lint_tree(Path(a.root))
        for p in problems:
            print(p)
        print(f"{'OK' if not problems else 'FAILED'}: {len(list(Path(a.root).glob('*/*/SKILL.md')))} skills checked")
        return 1 if problems else 0
    if a.cmd == "tool":
        from .tools import TOOLS

        if a.name not in TOOLS:
            print(f"unknown tool {a.name!r}. Tools: {', '.join(sorted(TOOLS))}")
            return 2
        try:
            _print(TOOLS[a.name](_files(a.input), _params(a.param)))
        except KeyError as err:
            raise ValueError(f"an input file is missing the column {err}; see docs/tools.md for the columns each tool needs") from err
        return 0
    if a.cmd == "run":
        from .run import run_skill

        notes = Path(a.owner_notes).read_text(encoding="utf-8") if a.owner_notes else ""
        _print(run_skill(a.skill_dir, _files(a.input), _params(a.param), notes, no_model=a.no_model))
        return 0
    if a.cmd == "redact":
        from .security.redact import redact

        text, counts = redact(Path(a.file).read_text(encoding="utf-8"), names=a.name)
        print(text)
        print(json.dumps(counts), file=sys.stderr)
        return 0
    if a.cmd == "screen":
        from .security.injection import screen

        hits = screen(Path(a.file).read_text(encoding="utf-8"))
        _print({"quarantine": bool(hits), "hits": hits})
        return 1 if hits else 0
    if a.cmd == "approvals":
        from .security import approval

        if a.action == "list":
            _print([{k: i[k] for k in ("id", "skill", "kind", "summary")} for i in approval.list_pending()])
        elif a.action == "show":
            _print(approval.show(a.id))
        else:
            _print(approval.decide(a.id, approve=a.action == "approve", name=a.name, reason=a.reason))
        return 0
    if a.cmd == "audit":
        from .security import audit

        if a.action == "verify":
            ok, msg = audit.verify(Path(a.log) if a.log else None)
            print(("OK: " if ok else "TAMPERED: ") + msg)
            return 0 if ok else 1
        _print(audit.summary(Path(a.log) if a.log else audit.log_path()))
        return 0
    if a.cmd == "access-review":
        from .security.access import review

        _print(review(Path(a.skills), Path(a.log), Path(a.routine) if a.routine else None))
        return 0
    if a.cmd == "route":
        from .config import load_config
        from .router import choose_route
        from .skill import load

        import os

        route, why = choose_route(load(a.skill_dir), load_config(a.skill_dir))
        if os.environ.get("SMB_ROUTE"):
            why = why.replace("config.yaml chose", "SMB_ROUTE chose")
        _print({"route": route, "why": why})
        return 0
    if a.cmd == "agent":
        from .agent import run_routine

        out = run_routine(a.routine, a.skills, today=a.today)
        print(out["briefing"]["text"])
        return 1 if out["failures"] else 0
    if a.cmd == "evals":
        from .config import load_config
        from .evals import run_evals
        from .router import choose_route, provider_for
        from .skill import load

        def factory(name):
            d = Path(a.skills) / name
            cfg = load_config(d)
            return provider_for(choose_route(load(d), cfg)[0], cfg)

        rep = run_evals(a.skills, factory, a.only)
        _print({k: v["pass_rate"] for k, v in rep["skills"].items()})
        return 0
    return 2
