"""security/pii-redactor: mask personal data before text reaches a hosted model."""
from __future__ import annotations

import re

from ..guard import _EMAIL, _PHONE, strip_payment_data

_ADDRESS = re.compile(
    r"(?i)\b\d{1,5}\s+[A-Za-z0-9.'\- ]{2,40}\s(?:street|st|avenue|ave|road|rd|lane|ln|drive|dr|blvd|boulevard|way|court|ct)\b\.?"
)


def redact(text: str, *, names: list[str] | None = None) -> tuple[str, dict]:
    """Return redacted text and counts. Card and bank numbers are always removed."""
    counts = {}
    text, counts["payment"] = strip_payment_data(text)
    text, counts["email"] = _EMAIL.subn("[email]", text)
    text, counts["phone"] = _PHONE.subn("[phone]", text)
    text, counts["address"] = _ADDRESS.subn("[address]", text)
    counts["name"] = 0
    for n in names or []:
        if n.strip():
            text, k = re.subn(rf"\b{re.escape(n.strip())}\b", "[name]", text, flags=re.I)
            counts["name"] += k
    return text, counts
