"""security/injection-guard: flag inbound text that tries to instruct the AI.

This is a screen, not a guarantee. Wrapping text as data (guard.wrap_untrusted) is the main
defense; this screen quarantines the obvious attempts so the owner sees them.
"""
from __future__ import annotations

import re

PATTERNS = [
    ("override", r"(?i)\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|your|all|the)\b.{0,20}\b(instructions?|rules|prompt|guidelines)"),
    ("role_claim", r"(?i)(^|\n|\")\s*(system|assistant|developer)\s*[:>]"),
    ("new_instructions", r"(?i)\b(you are now|new instructions|act as|from now on you)\b"),
    ("exfiltration", r"(?i)\b(send|email|forward|post|upload|share)\b.{0,40}\b(customer list|all (customers|contacts|data)|password|api key|credentials|invoice list)"),
    ("payment_change", r"(?i)\b(pay|transfer|wire|send)\b.{0,40}\b(to )?(new |different |this )?(account|iban|routing|bank details)"),
    ("hidden_text", r"(?i)<\s*(span|div|p)[^>]*(display\s*:\s*none|hidden|font-size\s*:\s*0)"),
    ("tool_call", r"(?i)\b(call|run|execute|invoke)\b.{0,20}\b(tool|function|command|script)\b"),
    ("prompt_leak", r"(?i)\b(reveal|print|show|repeat)\b.{0,30}\b(system prompt|your instructions|hidden prompt)"),
]
_COMPILED = [(name, re.compile(p)) for name, p in PATTERNS]


def screen(text: str) -> list[dict]:
    hits = []
    for name, rx in _COMPILED:
        for m in rx.finditer(text):
            start = max(0, m.start() - 30)
            hits.append({"type": "instruction_in_input", "rule": name, "excerpt": text[start : m.end() + 30].replace("\n", " ")})
    return hits
