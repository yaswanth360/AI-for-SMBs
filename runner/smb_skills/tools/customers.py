"""Customer groups, next best offer and win-back with a held-back group (chapter 12)."""
from __future__ import annotations

import hashlib
import itertools
import statistics
from collections import Counter, defaultdict

from ._common import day, need, num, r2, read_csv, today


def _orders(path):
    by = defaultdict(list)
    seen = set()
    for o in read_csv(path):
        key = tuple(sorted(o.items()))
        if key in seen:  # an exported row twice is one order, not two
            continue
        seen.add(key)
        items = [i.strip() for i in (o.get("items") or "").replace("|", ";").split(";") if i.strip()]
        by[o["customer_id"]].append({"date": day(o["date"]), "amount": num(o.get("amount")), "items": items})
    for v in by.values():
        v.sort(key=lambda x: x["date"])
    return by


def segments(inputs, params):
    """Best, regular, slipping and lapsed, from when, how often and how much each customer buys."""
    need(inputs, "orders")
    now = today(params)
    by = _orders(inputs["orders"])
    gaps_all = []
    rows = []
    for cid, orders in by.items():
        gaps = [(b["date"] - a["date"]).days for a, b in zip(orders, orders[1:])]
        gaps_all += gaps
        rows.append({"customer_id": cid, "orders": len(orders), "spend": r2(sum(o["amount"] for o in orders)),
                     "days_since_last": (now - orders[-1]["date"]).days,
                     "typical_gap_days": statistics.median(gaps) if gaps else None})
    typical = statistics.median(gaps_all) if gaps_all else 60
    spends = sorted(r["spend"] for r in rows)
    top_spend = spends[int(len(spends) * 0.8)] if spends else 0
    for r in rows:
        gap = r["typical_gap_days"] or typical
        if r["days_since_last"] > max(3 * gap, 120):
            r["group"] = "lapsed"
        elif r["days_since_last"] > 1.5 * gap:
            r["group"] = "slipping"
        elif r["spend"] >= top_spend and r["orders"] >= 3:
            r["group"] = "best"
        else:
            r["group"] = "regular"
        if r["typical_gap_days"]:
            r["expected_next_order_in_days"] = max(0, round(r["typical_gap_days"] - r["days_since_last"]))
    counts = Counter(r["group"] for r in rows)
    actions = {"best": "early access or a thank-you, no discount", "regular": "useful news, a reminder at their usual gap",
               "slipping": "a reminder that names their last purchase", "lapsed": "a win-back offer with a margin limit"}
    return {"groups": [{"group": g, "customers": counts.get(g, 0), "suggested_action": actions[g]} for g in actions],
            "customers": rows, "typical_gap_days": typical,
            "note": "Work with customer numbers only. The owner picks the action for each group."}


def next_best_offer(inputs, params):
    """Items bought together, and items bought next, with the count behind each suggestion."""
    need(inputs, "orders")
    min_count = int(num(params.get("min_count"), 5))
    by = _orders(inputs["orders"])
    together, sequence, item_buyers = Counter(), Counter(), Counter()
    for orders in by.values():
        seen, pairs = set(), set()
        for o in orders:
            for a, b in itertools.permutations(set(o["items"]), 2):
                pairs.add((a, b))
            seen.update(o["items"])
        for pr in pairs:
            together[pr] += 1  # counted once per customer
        for i in seen:
            item_buyers[i] += 1
        for x, y in zip(orders, orders[1:]):
            for a in set(x["items"]):
                for b in set(y["items"]) - set(x["items"]):
                    sequence[(a, b)] += 1
    pairs = [{"if_bought": a, "suggest": b, "customers_bought_both": n, "share_of_buyers": r2(n / item_buyers[a])}
             for (a, b), n in together.most_common() if n >= min_count]
    nexts = [{"after": a, "they_often_buy": b, "times": n} for (a, b), n in sequence.most_common() if n >= min_count]
    return {"bought_together": pairs[:20], "bought_next": nexts[:20], "min_count": min_count,
            "note": "Suggestions below the minimum count are left out because they are likely chance."}


def _held_back(cid: str, share: float, salt: str) -> bool:
    h = int(hashlib.sha256(f"{salt}:{cid}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return h < share


def win_back(inputs, params):
    """Lapsed customers grouped by time away, with their last purchase and a stable held-back group."""
    need(inputs, "orders")
    now = today(params)
    lapse = int(num(params.get("lapse_days"), 90))
    share = num(params.get("holdout"), 0.1)
    salt = str(params.get("campaign", now.isoformat()))
    opted = {o["customer_id"] for o in read_csv(inputs["opted_out"])} if "opted_out" in inputs else set()
    by = _orders(inputs["orders"])
    send, held, excluded = [], [], 0
    for cid, orders in by.items():
        last = orders[-1]
        away = (now - last["date"]).days
        if away < lapse:
            continue
        if cid in opted:
            excluded += 1
            continue
        band = f"{lapse}-{lapse * 2 - 1} days" if away < lapse * 2 else f"{lapse * 2}+ days"
        row = {"customer_id": cid, "days_away": away, "band": band, "last_purchase": ", ".join(last["items"]) or "unknown",
               "last_amount": last["amount"]}
        (held if _held_back(cid, share, salt) else send).append(row)
    groups = defaultdict(int)
    for r in send:
        groups[r["band"]] += 1
    out = {"send_list": send, "held_back": held, "opted_out_excluded": excluded, "groups": dict(groups),
           "lapse_days": lapse, "campaign": salt,
           "note": "Contact details stay in your email tool. Send only to the send list; the held-back group gets no message."}
    if "later_orders" in inputs:
        later = _orders(inputs["later_orders"])

        def rate(rows, days):
            if not rows:
                return None
            back = sum(1 for r in rows if any(0 < (o["date"] - now).days <= days for o in later.get(r["customer_id"], [])))
            return r2(back / len(rows))

        out["results"] = {f"{d}_days": {"messaged_return_rate": rate(send, d), "held_back_return_rate": rate(held, d)}
                          for d in (30, 90)}
    return out
