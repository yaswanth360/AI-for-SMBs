"""Quotes, follow-ups, booking slots and rota checks (chapters 7 and 9)."""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from ._common import ToolError, day, int_list, need, num, r2, read_csv, read_yaml, today, truthy


def quote(inputs, params):
    """Itemized quote from your own price list; flags missing items and margin under the floor."""
    need(inputs, "job", "prices")
    prices = {p["item"].lower(): p for p in read_csv(inputs["prices"])}
    floor = num(params.get("margin_floor"), 0.3)
    tax_rate = num(params.get("tax_rate"), 0)
    lines, missing, cost_unknown, revenue, cost = [], [], [], 0.0, 0.0
    for j in read_csv(inputs["job"]):
        p = prices.get(j["item"].lower())
        qty = num(j.get("qty"), 1)
        if p is None:
            missing.append({"item": j["item"], "qty": qty})
            continue
        price = num(p["price"])
        if not p.get("unit_cost"):
            cost_unknown.append(p["item"])
        unit_cost = num(p.get("unit_cost"))
        lines.append({"item": p["item"], "unit": p.get("unit", ""), "qty": qty, "unit_price": price, "line_total": r2(qty * price)})
        revenue += qty * price
        cost += qty * unit_cost
    margin = (revenue - cost) / revenue if revenue else 0.0
    return {"lines": lines, "subtotal": r2(revenue), "tax": r2(revenue * tax_rate), "total": r2(revenue * (1 + tax_rate)),
            "missing_from_price_list": missing, "margin": r2(margin), "margin_floor": floor,
            "below_floor": bool(revenue) and margin < floor, "cost_unknown": cost_unknown,
            "margin_note": "margin leaves out items with no unit cost" if cost_unknown else "",
            "status": "draft, needs approval" + (" (price the missing items before sending)" if missing else "")}


def follow_ups(inputs, params):
    """Quotes that waited too long, and which nudge each is due. Skips replies, wins, losses and opt-outs."""
    need(inputs, "quotes")
    schedule = int_list(params.get("schedule"), (3, 7, 14))
    now = today(params)
    due, skipped = [], []
    for q in read_csv(inputs["quotes"]):
        status = q.get("status", "open").lower()
        if truthy(q.get("opted_out")):
            skipped.append({"quote_id": q["quote_id"], "reason": "opted out"})
            continue
        if status != "open":
            skipped.append({"quote_id": q["quote_id"], "reason": f"status is {status}"})
            continue
        sent = day(q["sent_date"])
        last = day(q["last_contact_date"]) if q.get("last_contact_date") else sent
        waited = (now - sent).days
        nudges_sent = int(num(q.get("nudges_sent"), 0))
        if nudges_sent >= len(schedule):
            skipped.append({"quote_id": q["quote_id"], "reason": "all nudges sent; call or close it"})
            continue
        if waited >= schedule[nudges_sent] and (now - last).days >= 2:
            due.append({"quote_id": q["quote_id"], "customer_id": q.get("customer_id"), "days_waiting": waited,
                        "nudge": nudges_sent + 1, "of": len(schedule)})
    due.sort(key=lambda d: d["days_waiting"], reverse=True)
    return {"due": due, "skipped": skipped, "schedule_days": schedule}


def _hm(text) -> dt.time:
    h, m = str(text).split(":")[:2]
    return dt.time(int(h), int(m))


def _dt(text) -> dt.datetime:
    return dt.datetime.fromisoformat(str(text).strip().replace(" ", "T"))


def slots(inputs, params):
    """Every valid start time per service inside open slots, under your durations, buffers and hours."""
    need(inputs, "slots", "rules")
    rules = read_yaml(inputs["rules"])
    services = {s["name"]: int(s["minutes"]) for s in rules.get("services", [])}
    if not services:
        raise ToolError("rules need a services list with name and minutes")
    buffer = dt.timedelta(minutes=int(rules.get("buffer_minutes", 0)))
    hours = rules.get("opening_hours", {})
    step = dt.timedelta(minutes=int(rules.get("step_minutes", 15)))
    start_day = today(params)
    end_day = start_day + dt.timedelta(days=int(num(params.get("days"), 14)))
    found = defaultdict(list)
    for s in read_csv(inputs["slots"]):
        a, b = _dt(s["start"]), _dt(s["end"])
        if not (start_day <= a.date() < end_day):
            continue
        wd = a.strftime("%a").lower()
        if hours and wd in hours and hours[wd]:
            open_t, close_t = (_hm(x) for x in str(hours[wd]).split("-"))
            a = max(a, dt.datetime.combine(a.date(), open_t))
            b = min(b, dt.datetime.combine(a.date(), close_t))
        elif hours and wd in hours:
            continue  # closed that day
        for name, mins in services.items():
            length = dt.timedelta(minutes=mins)
            t = a
            while t + length + buffer <= b:  # the buffer follows each appointment
                found[name].append({"start": t.isoformat(timespec="minutes"), "resource": s.get("resource", "")})
                t += step
    return {"options": {k: v[:60] for k, v in found.items()}, "services": services,
            "always_handoff": rules.get("always_handoff", []), "deposit_rules": rules.get("deposits", ""),
            "cancellation_rules": rules.get("cancellation", ""),
            "note": "These are open times only. A person confirms every booking until you allow direct booking."}


def shift_check(inputs, params):
    """Coverage gaps, rule conflicts and labor cost for a draft rota."""
    need(inputs, "rota", "need")
    max_week = num(params.get("max_hours_week"), 40)
    min_rest = dt.timedelta(hours=num(params.get("min_rest_hours"), 11))
    shifts = []
    for r in read_csv(inputs["rota"]):
        d = day(r["date"])
        a = dt.datetime.combine(d, _hm(r["start"]))
        b = dt.datetime.combine(d, _hm(r["end"]))
        if b <= a:
            b += dt.timedelta(days=1)
        shifts.append({"who": r.get("name_or_id") or r.get("name"), "role": r["role"], "start": a, "end": b,
                       "rate": num(r.get("hourly_rate"))})
    avail = defaultdict(list)
    if "availability" in inputs:
        for a in read_csv(inputs["availability"]):
            avail[a["name_or_id"]].append((day(a["date"]), _hm(a["start"]), _hm(a["end"])))
    conflicts, hours_by_person, cost_by_day = [], defaultdict(float), defaultdict(float)
    by_person = defaultdict(list)
    for s in shifts:
        h = (s["end"] - s["start"]).total_seconds() / 3600
        hours_by_person[s["who"]] += h
        cost_by_day[s["start"].date().isoformat()] += h * s["rate"]
        by_person[s["who"]].append(s)
        if avail:
            ok = any(d == s["start"].date() and dt.datetime.combine(d, a) <= s["start"]
                     and s["end"] <= dt.datetime.combine(d, b) + (dt.timedelta(days=1) if b <= a else dt.timedelta())
                     for d, a, b in avail.get(s["who"], []))
            if not ok:
                conflicts.append({"who": s["who"], "issue": f"outside stated availability on {s['start'].date()}"})
    weekly_hours = defaultdict(float)
    for s in shifts:
        y, w, _ = s["start"].isocalendar()
        weekly_hours[(s["who"], f"{y}-W{w:02d}")] += (s["end"] - s["start"]).total_seconds() / 3600
    for (who, wk), hrs in weekly_hours.items():
        if hrs > max_week:
            conflicts.append({"who": who, "issue": f"{r2(hrs)} hours in week {wk} is over the {max_week} hour limit"})
    for who, lst in by_person.items():
        lst.sort(key=lambda s: s["start"])
        for x, y in zip(lst, lst[1:]):
            if y["start"] - x["end"] < min_rest:
                conflicts.append({"who": who, "issue": f"less than {min_rest.total_seconds() / 3600:g} hours rest after the shift ending {x['end']:%Y-%m-%d %H:%M}"})
    gaps = []
    for n in read_csv(inputs["need"]):
        d, hour, role, want = day(n["date"]), int(n["hour"]), n["role"], int(num(n["staff_needed"]))
        t = dt.datetime.combine(d, dt.time(hour))
        have = sum(1 for s in shifts if s["role"] == role and s["start"] <= t < s["end"])
        if have < want:
            gaps.append({"date": d.isoformat(), "hour": hour, "role": role, "needed": want, "scheduled": have})
    return {"gaps": gaps, "conflicts": conflicts, "labor_cost_by_day": {k: r2(v) for k, v in sorted(cost_by_day.items())},
            "labor_cost_total": r2(sum(cost_by_day.values())), "hours_by_person": {k: r2(v) for k, v in hours_by_person.items()},
            "note": "Rules checked are the ones you set. Labor law differs by place and contract; check yours."}
