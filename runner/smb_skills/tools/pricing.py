"""Margins, break-even on discounts, margin watch and capacity fill (chapter 14)."""
from __future__ import annotations

import datetime as dt
import hashlib
from collections import defaultdict

from ._common import ToolError, day, need, num, r2, read_csv, today, truthy


def margin(inputs, params):
    need(inputs, "sales", "costs")
    costs = {c["item"]: num(c["unit_cost"]) for c in read_csv(inputs["costs"])}
    target = num(params.get("target_margin"), 0.3)
    comp = defaultdict(list)
    if "competitors" in inputs:
        for c in read_csv(inputs["competitors"]):
            comp[c["item"]].append(num(c["price"]))
    items, no_cost = [], []
    for s in read_csv(inputs["sales"]):
        item = s["item"]
        if item not in costs:
            no_cost.append(item)
            continue
        units, price, disc = num(s["units"]), num(s["price"]), num(s.get("discount"), 0)
        net = price - disc
        m = net - costs[item]
        row = {"item": item, "units": units, "price": price, "avg_discount": disc, "unit_cost": costs[item],
               "unit_margin": r2(m), "margin_pct": r2(m / net) if net else None,
               "profit": r2(m * units), "profit_from_1pct_price_rise": r2(net * 0.01 * units),
               "below_cost": m < 0, "below_target": bool(net) and m / net < target}
        if comp[item]:
            row["competitor_low"], row["competitor_high"] = min(comp[item]), max(comp[item])
            row["cheapest_in_market"] = price <= min(comp[item])
        items.append(row)
    items.sort(key=lambda r: r["profit_from_1pct_price_rise"], reverse=True)
    tests = [r["item"] for r in items if not r["below_cost"] and (r.get("cheapest_in_market") or r["below_target"])][:5]
    if len(tests) < 5:
        tests += [r["item"] for r in items if r["item"] not in tests and not r["below_cost"]][: 5 - len(tests)]
    slow = sorted((r for r in items if not r["below_cost"]), key=lambda r: r["units"])[:5]
    return {"items": items, "below_cost": [r["item"] for r in items if r["below_cost"]],
            "price_tests": tests, "markdown_candidates": [r["item"] for r in slow], "missing_cost": no_cost,
            "note": "A 1 percent price rise is shown with volume held constant. Test one item at a time against a control."}


def break_even(inputs, params):
    d, m = num(params.get("discount"), None), num(params.get("margin"), None)
    if not 0 < d < m:
        raise ToolError("discount must be greater than 0 and smaller than the margin (both as shares of price)")
    extra = d / (m - d)
    out = {"discount": d, "margin": m, "extra_volume_needed": r2(extra),
           "explanation": f"{d:.0%} off at a {m:.0%} margin needs {extra:.0%} more units just to earn the same profit."}
    if params.get("base_units"):
        base = num(params["base_units"])
        out["units_needed"] = r2(base * (1 + extra))
        if params.get("capacity_units"):
            cap = num(params["capacity_units"])
            out["capacity_units"] = cap
            out["fits_capacity"] = base * (1 + extra) <= cap
    return out


def _effects(cur, prev):
    """Split change in total margin into price, discount, cost and mix effects."""
    keys = set(cur) | set(prev)
    tu_c = sum(v["units"] for v in cur.values()) or 1
    tu_p = sum(v["units"] for v in prev.values()) or 1
    price = disc = cost = mix = volume = 0.0
    for k in keys:
        c, p = cur.get(k), prev.get(k)
        if c and p:
            price += (c["price"] - p["price"]) * c["units"]
            disc -= (c["discount"] - p["discount"]) * c["units"]
            cost -= (c["unit_cost"] - p["unit_cost"]) * c["units"]
        pm = (p["price"] - p["discount"] - p["unit_cost"]) if p else (c["price"] - c["discount"] - c["unit_cost"])
        share_c = (c["units"] if c else 0) / tu_c
        share_p = (p["units"] if p else 0) / tu_p
        mix += (share_c - share_p) * tu_c * pm
    total_c = sum((v["price"] - v["discount"] - v["unit_cost"]) * v["units"] for v in cur.values())
    total_p = sum((v["price"] - v["discount"] - v["unit_cost"]) * v["units"] for v in prev.values())
    volume = (total_c - total_p) - (price + disc + cost + mix)
    return {"price": r2(price), "discount": r2(disc), "cost": r2(cost), "mix": r2(mix), "volume_and_rounding": r2(volume),
            "margin_this": r2(total_c), "margin_last": r2(total_p), "change": r2(total_c - total_p)}


def margin_watch(inputs, params):
    need(inputs, "this_period", "last_period")

    def load(path):
        out = {}
        for r in read_csv(path):
            out[r["item"]] = {"units": num(r["units"]), "price": num(r["price"]), "discount": num(r.get("discount"), 0),
                              "unit_cost": num(r["unit_cost"])}
        return out

    e = _effects(load(inputs["this_period"]), load(inputs["last_period"]))
    drivers = sorted(((k, v) for k, v in e.items() if k in ("price", "discount", "cost", "mix", "volume_and_rounding")), key=lambda kv: kv[1])
    e["fell"] = e["change"] < 0
    e["biggest_drag"] = (drivers[0][0].replace("volume_and_rounding", "volume") if drivers[0][1] < 0 else None)
    return e


def capacity(inputs, params):
    need(inputs, "slots")
    now = today(params)
    end = now + dt.timedelta(days=int(num(params.get("days"), 14)))
    cap_days = int(num(params.get("discount_cap_days"), 60))
    empty = defaultdict(int)
    total = defaultdict(int)
    for s in read_csv(inputs["slots"]):
        t = dt.datetime.fromisoformat(s["start"].replace(" ", "T"))
        if not (now <= t.date() < end):
            continue
        key = f"{t:%a} {t:%H}:00"
        total[key] += 1
        if not truthy(s.get("booked")):
            empty[key] += 1
    windows = sorted(({"window": k, "empty": v, "of": total[k], "empty_share": r2(v / total[k])} for k, v in empty.items()),
                     key=lambda w: w["empty"], reverse=True)
    eligible, excluded = [], defaultdict(int)
    if "customers" in inputs:
        for c in read_csv(inputs["customers"]):
            if not truthy(c.get("consented")):
                excluded["no consent"] += 1
                continue
            if c.get("last_offer_date") and (now - day(c["last_offer_date"])).days < cap_days:
                excluded[f"had an offer in the last {cap_days} days"] += 1
                continue
            eligible.append({"customer_id": c["customer_id"], "usual_day": c.get("usual_day", "")})
    return {"empty_windows": windows[:10], "eligible_customers": eligible, "excluded": dict(excluded),
            "discount_cap_days": cap_days,
            "note": "Offer only the emptiest windows, cap how often anyone sees a discount, and set an end date."}
