"""Listing consistency and AI assistant visibility (chapter 6)."""
from __future__ import annotations

import re
from collections import defaultdict

from ._common import need, read_csv, read_yaml

FIELDS = ("name", "address", "phone", "website", "hours", "categories")
PRIORITY = {"phone": 1, "address": 1, "name": 1, "website": 2, "hours": 2, "categories": 3}


def _norm(field, value):
    v = str(value or "").lower().strip()
    if field == "phone":
        return re.sub(r"\D", "", v)[-10:]
    if field == "website":
        return re.sub(r"^https?://(www\.)?", "", v).rstrip("/")
    if field == "categories":
        return "; ".join(sorted(x.strip() for x in re.split(r"[;,|]", v) if x.strip()))
    return re.sub(r"[\s,.]+", " ", v).strip()


def listing_compare(inputs, params):
    need(inputs, "master", "listings")
    master = read_yaml(inputs["master"])
    found = defaultdict(dict)
    for l in read_csv(inputs["listings"]):
        found[l["platform"]][l["field"].lower()] = l["value"]
    fixes = []
    for platform, fields in sorted(found.items()):
        for f in FIELDS:
            want = master.get(f)
            if want is None:
                continue
            want_s = "; ".join(want) if isinstance(want, list) else str(want)
            have = fields.get(f)
            if have is None:
                fixes.append({"platform": platform, "field": f, "current": None, "should_be": want_s, "priority": PRIORITY[f] + 1})
            elif _norm(f, have) != _norm(f, want_s):
                fix = {"platform": platform, "field": f, "current": have, "should_be": want_s, "priority": PRIORITY[f]}
                if f in ("phone", "website"):
                    fix["warning"] = "possible_listing_hijack: a different phone or website can send your customers elsewhere"
                fixes.append(fix)
    fixes.sort(key=lambda x: x["priority"])
    flags = [{"type": "possible_listing_hijack", "detail": f"{f['platform']} {f['field']}", "source": f["platform"]}
             for f in fixes if "warning" in f]
    return {"fixes": fixes, "flags": flags, "platforms_checked": sorted(found), "clean_platforms": [p for p in found if not any(x["platform"] == p for x in fixes)]}


def visibility(inputs, params):
    need(inputs, "master", "answers")
    m = read_yaml(inputs["master"])
    name = str(m.get("name", "")).lower()
    checks = {k: _norm(k, m[k]) for k in ("phone", "website", "address") if m.get(k)}
    rows = []
    for a in read_csv(inputs["answers"]):
        text = a.get("answer_text", "")
        low = text.lower()
        named = bool(name) and name in low
        asked_by_name = bool(name) and name in a["question"].lower()
        wrong = []
        if named:
            nums = {re.sub(r"\D", "", x)[-10:] for x in re.findall(r"[\d\-\(\) .]{10,}", text)}
            if "phone" in checks and nums and checks["phone"] not in nums:
                wrong.append("phone")
            if "website" in checks and "http" in low and checks["website"] not in low:
                wrong.append("website")
            street = checks.get("address", "").split(" ")[:2]
            if street and re.search(r"\d+ \w+ (street|st|avenue|ave|road|rd)", low) and " ".join(street) not in _norm("address", low):
                wrong.append("address")
        rows.append({"question": a["question"], "assistant": a.get("assistant", ""), "named": named,
                     "asked_by_name": asked_by_name, "wrong_facts": wrong})
    discovery = [r for r in rows if not r["asked_by_name"]]
    named_share = sum(r["named"] for r in discovery) / len(discovery) if discovery else 0
    return {"results": rows, "named_share": round(named_share, 2), "questions_not_named": [r["question"] for r in rows if not r["named"]],
            "note": "Fix gaps at the source: your own pages and listings. Assistant answers are pasted text and treated as data."}
