"""Data prep, demand forecast, reorder and supplier comparison (chapter 10)."""
from __future__ import annotations

import datetime as dt
import math
import statistics
from collections import defaultdict

from ._common import ToolError, day, need, num, r2, read_csv, read_json


def _week(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=d.weekday())


def data_prep(inputs, params):
    """Remove returns, duplicate lines and closed days; mark event weeks; total sales per item per week."""
    need(inputs, "sales")
    rows = read_csv(inputs["sales"])
    closed = {day(r["date"]) for r in read_csv(inputs["closed"])} if "closed" in inputs else set()
    events = defaultdict(list)
    if "events" in inputs:
        for e in read_csv(inputs["events"]):
            events[_week(day(e["date"]))].append(e.get("label", "event"))
    seen, removed, weekly = set(), [], defaultdict(float)
    has_order_id = bool(rows) and "order_id" in rows[0]
    for i, r in enumerate(rows, 2):
        key = tuple(sorted(r.items()))
        d = day(r["date"])
        qty = num(r.get("qty"))
        if has_order_id and key in seen:  # without order ids, two identical sales on one day are both real
            removed.append({"line": i, "reason": "duplicate"})
            continue
        seen.add(key)
        if qty < 0:
            removed.append({"line": i, "reason": "return"})
            continue
        if d in closed:
            removed.append({"line": i, "reason": "closed day"})
            continue
        weekly[(_week(d), r["item"])] += qty
    # Weeks with no sales are written as zero, so slow sellers are not overstated.
    weeks_all = sorted({w for w, _ in weekly})
    if weeks_all:
        w = weeks_all[0]
        while w <= weeks_all[-1]:
            for item in {i for _, i in weekly}:
                weekly.setdefault((w, item), 0.0)
            w += dt.timedelta(days=7)
    short = {_week(d) for d in closed}
    out = [{"week": w.isoformat(), "item": item, "qty": r2(q),
            "event": "; ".join(events.get(w, []) + (["closed day"] if w in short else []))}
           for (w, item), q in sorted(weekly.items())]
    return {"weekly": out, "removed": removed, "event_weeks": sorted(w.isoformat() for w in events),
            "items": sorted({o["item"] for o in out}), "weeks_covered": len({o["week"] for o in out})}


def demand_forecast(inputs, params):
    """Low, expected and high weekly demand per item. Refuses items with too little history."""
    need(inputs, "weekly")
    min_weeks = int(num(params.get("min_history_weeks"), 12))
    by_item = defaultdict(dict)
    src = inputs["weekly"]
    rows = read_json(src)["weekly"] if str(src).endswith(".json") else read_csv(src)
    for r in rows:
        if r.get("event"):
            continue  # event weeks are excluded from the baseline and reported separately
        by_item[r["item"]][day(r["week"])] = num(r["qty"])
    forecasts, refused = [], []
    for item, series in sorted(by_item.items()):
        weeks = sorted(series)
        if len(weeks) < min_weeks:
            refused.append({"item": item, "weeks": len(weeks), "reason": f"fewer than {min_weeks} weeks of history"})
            continue
        recent = [series[w] for w in weeks[-8:]]
        expected = statistics.mean(recent)
        last = weeks[-1] + dt.timedelta(days=7)
        same_week_last_year = [series[w] for w in weeks if abs((w - (last - dt.timedelta(days=364))).days) <= 3]
        if same_week_last_year:
            expected = 0.7 * expected + 0.3 * same_week_last_year[0]
        sd = statistics.pstdev([series[w] for w in weeks[-12:]])
        h = max(1, int(num(params.get("horizon_weeks"), 1)))
        forecasts.append({"item": item, "week_of": last.isoformat(), "weeks": h,
                          "low": r2(max(0.0, expected - 1.28 * sd) * h), "expected": r2(expected * h),
                          "high": r2((expected + 1.28 * sd) * h), "history_weeks": len(weeks),
                          "used_last_year": bool(same_week_last_year)})
    return {"forecasts": forecasts, "refused": refused,
            "method": "mean of the last 8 normal weeks, blended 70/30 with the same week last year when present; "
                      "range is about the 10th to 90th percentile of the last 12 weeks. Event weeks are excluded: "
                      "add your own uplift for planned promotions and holidays."}


def reorder(inputs, params):
    """Days of cover, items at risk before the next delivery, one draft purchase order per supplier."""
    need(inputs, "items", "suppliers", "forecast")
    fc = {f["item"]: f for f in read_json(inputs["forecast"])["forecasts"]}
    sup = {s["supplier"]: s for s in read_csv(inputs["suppliers"])}
    level = params.get("safety", "high")
    items, orders, at_risk, no_forecast = [], defaultdict(list), [], []
    for it in read_csv(inputs["items"]):
        name, s = it["item"], sup.get(it["supplier"])
        if s is None:
            raise ToolError(f"item {name!r}: supplier {it['supplier']!r} is not in the suppliers file")
        if name not in fc:
            no_forecast.append(name)
            continue
        days_in_forecast = 7 * fc[name].get("weeks", 1)
        daily = fc[name]["expected"] / days_in_forecast
        daily_cover_level = fc[name][level] / days_in_forecast if level in fc[name] else daily
        on_hand = num(it["on_hand"]) + num(it.get("on_order"), 0)
        lead = num(s["lead_time_days"])
        interval = num(s.get("order_interval_days"), 7)
        cover = on_hand / daily if daily else math.inf
        need_units = daily_cover_level * (lead + interval) - on_hand
        pack = max(1.0, num(it.get("pack_size"), 1))
        qty = 0.0
        if need_units > 0:
            want = max(need_units, num(it.get("min_order_qty"), 0))
            qty = math.ceil(want / pack) * pack
        row = {"item": name, "supplier": it["supplier"], "on_hand": on_hand, "daily_demand": r2(daily),
               "days_of_cover": r2(cover) if cover != math.inf else None, "lead_time_days": lead,
               "order_qty": qty, "line_cost": r2(qty * num(it.get("unit_cost"))),
               "reason": f"covers {int(lead + interval)} days at the {level} forecast" if qty else "enough stock"}
        if cover < lead:
            row["at_risk"] = True
            row["days_late"] = r2(lead - cover)
            at_risk.append({"item": name, "days_of_cover": r2(cover), "lead_time_days": lead,
                            "message": f"runs out about {r2(lead - cover)} days before the next delivery could arrive"})
        items.append(row)
        if qty:
            orders[it["supplier"]].append(row)
    pos = []
    for supplier, lines in sorted(orders.items()):
        total = sum(l["line_cost"] for l in lines)
        minimum = num(sup[supplier].get("min_order_value"), 0)
        pos.append({"supplier": supplier, "lines": [{k: l[k] for k in ("item", "order_qty", "line_cost", "reason")} for l in lines],
                    "total": r2(total), "min_order_value": minimum,
                    "below_minimum_by": r2(minimum - total) if total < minimum else 0,
                    "status": "draft, needs approval"})
    return {"items": items, "at_risk": at_risk, "purchase_orders": pos, "no_forecast": no_forecast}


def supplier_compare(inputs, params):
    """Total cost per supplier at your volume, and the terms each quote leaves out."""
    need(inputs, "quotes", "volume")
    vol = {v["item"]: num(v["qty_per_order"]) for v in read_csv(inputs["volume"])}
    terms = ("payment_terms", "lead_time_days", "validity", "delivery_fee")
    by_sup, best = defaultdict(lambda: {"lines": [], "missing_terms": set()}), {}
    for q in read_csv(inputs["quotes"]):
        item, s = q["item"], q["supplier"]
        if item not in vol:
            continue
        if not q.get("unit_price"):
            by_sup[s]["missing_terms"].add(f"unit_price for {item}")
            continue
        want = vol[item]
        buy = max(want, num(q.get("min_qty"), 0))
        pack = max(1.0, num(q.get("pack_size"), 1))
        buy = math.ceil(buy / pack) * pack
        cost = buy * num(q["unit_price"])
        entry = by_sup[s]
        entry["lines"].append({"item": item, "units_bought": buy, "extra_units_from_minimum": buy - want, "cost": r2(cost)})
        entry["delivery_fee"] = max(entry.get("delivery_fee", 0.0), num(q.get("delivery_fee"), 0))
        entry["missing_terms"].update(t for t in terms if not q.get(t))
        per_unit = cost / want if want else math.inf
        if item not in best or per_unit < best[item]["cost_per_needed_unit"]:
            best[item] = {"supplier": s, "cost_per_needed_unit": r2(per_unit)}
    out = []
    for s, e in sorted(by_sup.items()):
        covered = {l["item"] for l in e["lines"]}
        out.append({"supplier": s, "total": r2(sum(l["cost"] for l in e["lines"]) + e.get("delivery_fee", 0)),
                    "lines": e["lines"], "items_not_quoted": sorted(set(vol) - covered),
                    "missing_terms": sorted(e["missing_terms"])})
    out.sort(key=lambda x: (len(x["items_not_quoted"]), x["total"]))
    return {"suppliers": out, "cheapest_per_item": best,
            "note": "Totals include extra units forced by minimums and pack sizes. Ask each supplier for the terms they left out before choosing."}
