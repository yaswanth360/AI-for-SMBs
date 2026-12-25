"""Invoice ranking, cash flow, expense rules and tax document checklist (chapter 13)."""
from __future__ import annotations

import datetime as dt
import re
from collections import defaultdict

from ..guard import strip_payment_data
from ._common import ToolError, day, int_list, need, num, r2, read_csv, read_yaml, today, truthy


def invoice_rank(inputs, params):
    """Overdue invoices ranked by amount x days overdue, with a proposed stage. Disputes set aside."""
    need(inputs, "invoices")
    stages = int_list(params.get("stages"), (7, 21, 45))
    names = ["friendly", "firm", "final"]
    now = today(params)
    personal = {p["customer_id"] for p in read_csv(inputs["personal"])} if "personal" in inputs else set()
    ranked, disputed, personal_list, not_due, waiting = [], [], [], 0, []
    late_counts = defaultdict(int)
    rows = read_csv(inputs["invoices"])
    for inv in rows:
        if (now - day(inv["due_date"])).days > 30:
            late_counts[inv["customer_id"]] += 1
    overdue_total = 0.0
    for inv in rows:
        days = (now - day(inv["due_date"])).days
        amount = num(inv["amount"])
        if days <= 0:
            not_due += 1
            continue
        overdue_total += amount
        if truthy(inv.get("disputed")):
            disputed.append({"invoice_id": inv["invoice_id"], "customer_id": inv["customer_id"], "amount": amount,
                             "days_overdue": days, "note": inv.get("note", "")})
            continue
        stage = None
        for limit, name in zip(stages, names):
            if days >= limit:
                stage = name
        if stage is None:
            waiting.append({"invoice_id": inv["invoice_id"], "reason": f"overdue {days} days, first reminder at day {stages[0]}"})
            continue
        if inv.get("last_reminder_date") and (now - day(inv["last_reminder_date"])).days < 7:
            waiting.append({"invoice_id": inv["invoice_id"], "reason": "reminded in the last 7 days"})
            continue
        row = {"invoice_id": inv["invoice_id"], "customer_id": inv["customer_id"], "amount": amount,
               "days_overdue": days, "stage": stage, "priority": r2(amount * days),
               "usually_late": late_counts[inv["customer_id"]] >= 2}
        (personal_list if inv["customer_id"] in personal else ranked).append(row)
    ranked.sort(key=lambda r: r["priority"], reverse=True)
    return {"contact_list": ranked, "handle_personally": personal_list, "disputed": disputed, "not_reminded_yet": waiting,
            "overdue_balance": r2(overdue_total), "not_yet_due": not_due, "stage_days": stages,
            "note": "Drafts use the placeholder [PAYMENT_INSTRUCTIONS]; the runner fills it from your saved payment instructions."}


def _expand(rows, start, end):
    out = []
    for r in rows:
        d, amount, repeat = day(r["date"]), num(r["amount"]), (r.get("repeat") or "none").lower()
        while d < end:
            if d >= start:
                out.append((d, amount, r.get("description", "")))
            if repeat == "weekly":
                d += dt.timedelta(days=7)
            elif repeat == "monthly":
                m = d.month % 12 + 1
                y = d.year + (d.month == 12)
                d = d.replace(year=y, month=m, day=min(d.day, 28))
            else:
                break
    return out


def cash_flow(inputs, params):
    """Thirteen weekly rows: opening, in, out, closing; weeks under your safety level; buffer days."""
    need(inputs, "receivables", "bills")
    opening = num(params.get("opening_balance"), None)
    safety = num(params.get("safety_level"), 0)
    start = day(params["start"]) if params.get("start") else today(params)
    start -= dt.timedelta(days=start.weekday())
    weeks = int(num(params.get("weeks"), 13))
    end = start + dt.timedelta(weeks=weeks)
    ins = _expand(read_csv(inputs["receivables"]), start, end)
    outs = _expand(read_csv(inputs["bills"]), start, end)
    rows, bal = [], opening
    for w in range(weeks):
        a, b = start + dt.timedelta(weeks=w), start + dt.timedelta(weeks=w + 1)
        i = sum(x for d, x, _ in ins if a <= d < b)
        o = sum(abs(x) for d, x, _ in outs if a <= d < b)
        rows.append({"week": w + 1, "week_start": a.isoformat(), "opening": r2(bal), "in": r2(i), "out": r2(o),
                     "closing": r2(bal + i - o), "below_safety": bal + i - o < safety})
        bal += i - o
    total_out = sum(abs(x) for _, x, _ in outs)
    daily_out = total_out / (weeks * 7) if total_out else 0
    return {"weeks": rows, "short_weeks": [r["week"] for r in rows if r["below_safety"]], "safety_level": safety,
            "cash_buffer_days": r2(opening / daily_out) if daily_out else None,
            "levers": ["invoice sooner", "chase the largest overdue invoices first", "delay a planned purchase",
                       "ask a supplier for longer terms"],
            "note": "Totals are computed in code. Dates are when you expect money to move, not invoice dates."}


def expense_rules(inputs, params):
    """Apply your vendor rules first; anything unmatched goes to the model with account numbers removed."""
    need(inputs, "transactions", "rules")
    rules = [(re.compile(re.escape(r["pattern"]), re.I), r["category"]) for r in read_csv(inputs["rules"])]
    matched, unmatched = [], []
    for t in read_csv(inputs["transactions"]):
        desc, _ = strip_payment_data(t.get("description", ""))
        cat = next((c for p, c in rules if p.search(desc)), None)
        row = {"date": t["date"], "description": desc, "amount": num(t["amount"])}
        if cat:
            matched.append({**row, "category": cat, "by": "rule"})
        else:
            unmatched.append(row)
    totals = defaultdict(float)
    for m in matched:
        totals[m["category"]] += m["amount"]
    return {"categorized": matched, "needs_model_or_review": unmatched,
            "totals_by_category": {k: r2(v) for k, v in sorted(totals.items())}}


def tax_checklist(inputs, params):
    """Which documents your accountant asks for are present, missing or for the wrong period."""
    need(inputs, "required", "have")
    req = read_yaml(inputs["required"])
    docs = req.get("documents", req if isinstance(req, list) else [])
    if not docs:
        raise ToolError("required file needs a documents list")
    year = str(params.get("year") or (req.get("year", "") if isinstance(req, dict) else ""))
    have = defaultdict(list)
    for h in read_csv(inputs["have"]):
        have[h["document"].lower()].append(h)
    present, missing, wrong_period = [], [], []
    for d in docs:
        name = d["name"] if isinstance(d, dict) else str(d)
        found = have.get(name.lower(), [])
        period = str(d.get("period", year)) if isinstance(d, dict) else year  # a document can name its own period
        if not found:
            missing.append(name)
        elif period and not any(period in (f.get("period") or "") for f in found):
            wrong_period.append({"document": name, "periods_found": [f.get("period") for f in found]})
        else:
            present.append(name)
    return {"present": present, "missing": missing, "wrong_period": wrong_period, "year": year,
            "note": "This is a list for your accountant. It does not compute tax or advise on filing."}
