"""Document index with citations, and approved answers only (chapters 8, 11 and 15)."""
from __future__ import annotations

import re
from pathlib import Path

from ._common import ToolError, need, num, read_yaml

SKIP = re.compile(r"(?i)(salary|payroll|medical|disciplin|personnel file|ssn|passport)")


def doc_index(inputs, params):
    """Split every approved document into sections with a citation id. Answers must cite these ids."""
    need(inputs, "folder")
    folder = Path(inputs["folder"])
    if not folder.is_dir():
        raise ToolError("folder must be a directory of approved documents")
    max_chars = int(num(params.get("max_chars"), 1200))
    sections, skipped = [], []
    for f in sorted(folder.rglob("*")):
        if f.suffix.lower() not in {".md", ".txt"} or not f.is_file():
            continue
        if SKIP.search(f.name):
            skipped.append({"file": f.name, "reason": "looks like a personal record; personal files are never indexed"})
            continue
        text = f.read_text(encoding="utf-8")
        parts = re.split(r"(?m)^#{1,3} +", text)
        heads = re.findall(r"(?m)^#{1,3} +(.*)$", text)
        if len(parts) == 1:
            parts, heads = [text], [f.stem]
        else:
            if parts[0].strip():
                heads = ["intro"] + heads
            else:
                parts = parts[1:]
        for i, (h, body) in enumerate(zip(heads, parts), 1):
            body = body.split("\n", 1)[1] if body.startswith(h) and "\n" in body else body
            slug = re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-") or f"s{i}"
            sections.append({"cite": f"{f.relative_to(folder)}#{slug}", "title": h.strip(), "text": body.strip()[:max_chars]})
    return {"sections": sections, "skipped": skipped,
            "rule": "Answer only from these sections and cite the id. If none covers the question, say so and route it to the manager."}


def approved_answers(inputs, params):
    """Load the answers file and keep approved answers only. Drafts are never used."""
    need(inputs, "answers")
    data = read_yaml(inputs["answers"])
    items = data.get("answers", data if isinstance(data, list) else [])
    approved = [a for a in items if str(a.get("status", "")).lower() == "approved"]
    return {"approved": [{"id": a.get("id", f"a{i}"), "topic": a.get("topic", ""), "question": a["question"], "answer": a["answer"],
                          "auto_send": bool(a.get("auto_send", False))} for i, a in enumerate(approved, 1)],
            "drafts_ignored": len(items) - len(approved)}
