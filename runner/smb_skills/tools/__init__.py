"""Calculator registry. Every tool is plain code: run(inputs, params) -> dict."""
from __future__ import annotations

from . import customers, finance, knowledge, planning, presence, pricing, sales, stock
from ._common import ToolError

TOOLS = {
    "time_audit": planning.time_audit,
    "market_size": planning.market_size,
    "roi": planning.roi,
    "data_prep": stock.data_prep,
    "demand_forecast": stock.demand_forecast,
    "reorder": stock.reorder,
    "supplier_compare": stock.supplier_compare,
    "quote": sales.quote,
    "follow_ups": sales.follow_ups,
    "slots": sales.slots,
    "shift_check": sales.shift_check,
    "invoice_rank": finance.invoice_rank,
    "cash_flow": finance.cash_flow,
    "expense_rules": finance.expense_rules,
    "tax_checklist": finance.tax_checklist,
    "margin": pricing.margin,
    "break_even": pricing.break_even,
    "margin_watch": pricing.margin_watch,
    "capacity": pricing.capacity,
    "segments": customers.segments,
    "next_best_offer": customers.next_best_offer,
    "win_back": customers.win_back,
    "listing_compare": presence.listing_compare,
    "visibility": presence.visibility,
    "doc_index": knowledge.doc_index,
    "approved_answers": knowledge.approved_answers,
}

__all__ = ["TOOLS", "ToolError"]
