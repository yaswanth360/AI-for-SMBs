"""Time audit, market sizing and ROI scorecard."""
from __future__ import annotations

from ._common import ToolError, need, num, r2, read_csv, read_yaml


def time_audit(inputs, params):
    """Chapter 4's four-score method: hours x value x ease x risk (5 = low risk), highest first."""
    need(inputs, "tasks")
    hourly = num(params.get("hourly_value"), 30)
    share = num(params.get("hours_saved_share"), 0.5)
    rows, no_hours = [], []
    for t in read_csv(inputs["tasks"]):
        raw = {k: num(t.get(k), None) for k in ("hours", "value", "ease", "risk")}
        bad = [k for k, v in raw.items() if not 1 <= v <= 5 or v != int(v)]
        scores = {k: int(v) for k, v in raw.items()}
        if bad:
            raise ToolError(f"task {t.get('task')!r}: scores must be whole numbers from 1 to 5 ({', '.join(bad)})")
        if not t.get("weekly_hours"):
            no_hours.append(t.get("task"))
        weekly_hours = num(t.get("weekly_hours"), 0)
        saved = weekly_hours * share
        rows.append({
            "task": t.get("task"),
            **scores,
            "product": scores["hours"] * scores["value"] * scores["ease"] * scores["risk"],
            "weekly_hours": weekly_hours,
            "hours_saved_per_week_if_pilot_works": r2(saved),
            "value_per_week": r2(saved * hourly),
            "value_per_year": r2(saved * hourly * 52),
        })
    rows.sort(key=lambda r: r["product"], reverse=True)
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return {
        "tasks": rows,
        "pilots": [r["task"] for r in rows if r["risk"] >= 3][:3],
        "missing_weekly_hours": no_hours,
        "note": f"Hours saved assume the skill removes {int(share * 100)} percent of the task with review. "
        f"Valued at {hourly} per hour. Do not count hours you will not use for something else.",
    }


def market_size(inputs, params):
    """Chapter 5: size a market by a chain of shown assumptions, then rank which assumption matters most."""
    need(inputs, "assumptions")
    a = read_yaml(inputs["assumptions"])
    base = num(a.get("base"), None)
    steps = a.get("steps") or []
    value = num(a.get("value_per_customer"), None)
    swing = num(params.get("swing"), 0.2)
    if not steps:
        raise ToolError("assumptions need at least one step with a name and a share")

    def chain(shares):
        n = base
        for s in shares:
            n *= s
        return n

    shares = [num(s["share"], None) for s in steps]
    bad = [s["name"] for s, v in zip(steps, shares) if not 0 < v <= 1]
    if bad:
        raise ToolError(f"shares must be between 0 and 1 (write 0.15, not 15): {', '.join(bad)}")
    rows, n = [], base
    for s, share in zip(steps, shares):
        n *= share
        rows.append({"step": s["name"], "share": share, "people_after": round(n), "source": s.get("source", "assumption")})
    customers = chain(shares)
    sens = []
    for i, s in enumerate(steps):
        # Each step can give its own plausible low and high; without them every step moves by the same swing.
        lo_s, hi_s = s.get("low"), s.get("high")
        lo, hi = shares.copy(), shares.copy()
        lo[i] = num(lo_s) if lo_s is not None else shares[i] * (1 - swing)
        hi[i] = min(1.0, num(hi_s) if hi_s is not None else shares[i] * (1 + swing))
        sens.append({"assumption": s["name"], "value_if_low": r2(chain(lo) * value), "value_if_high": r2(chain(hi) * value),
                     "range": r2((chain(hi) - chain(lo)) * value), "own_range_given": lo_s is not None or hi_s is not None})
    sens.sort(key=lambda x: x["range"], reverse=True)
    return {
        "base": a.get("base_label", "base population"),
        "base_value": base,
        "steps": rows,
        "reachable_customers": round(customers),
        "reachable_value_per_year": r2(customers * value),
        "sensitivity": sens,
        "test_first": sens[0]["assumption"] if any(x["own_range_given"] for x in sens) else
        "give each step a low and high value to find the assumption that matters most",
        "note": "Each share is an assumption unless a source is given. Test the one at the top of the sensitivity list first.",
    }


def roi(inputs, params):
    """Chapter 17's scorecard: hours, money, and one customer measure, with what the numbers cannot prove."""
    need(inputs, "pilot")
    p = read_yaml(inputs["pilot"])
    if p.get("hours_before") in (None, "") or p.get("hours_after") in (None, ""):
        raise ToolError("the pilot file needs both hours_before and hours_after (weekly hours, with review time)")
    before, after = num(p.get("hours_before")), num(p.get("hours_after"))
    hourly, weeks = num(p.get("hourly_value"), 30), num(p.get("weeks"), 4)
    costs = num(p.get("tool_costs"), 0)
    saved_hours = (before - after) * weeks
    gross = saved_hours * hourly
    out = {
        "pilot": p.get("name", "pilot"),
        "hours_saved": r2(saved_hours),
        "value_of_hours": r2(gross),
        "costs": costs,
        "net_gain": r2(gross - costs),
        "verdict": "expand" if gross - costs > 0 else "stop or fix",
        "cash_effect": p.get("cash_effect"),
        "customer_measure": p.get("customer_measure"),
        "cannot_prove": [
            "A season, a large one-off payment or a new customer can explain a change in cash.",
            "Hours are only saved if you use them for something else.",
        ],
    }
    if "audit" in inputs:
        from ..security.audit import summary

        out["approvals"] = summary(inputs["audit"])
    return out
