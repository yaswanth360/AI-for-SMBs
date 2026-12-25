# Built-in calculators and safety tools

The book's rule is simple: **numbers are computed in code, the model explains them.** Every
skill that does arithmetic names a calculator in `metadata.tool`. The runner runs that
calculator first, on your files, on your machine, and hands the results to the model as
trusted facts. You can also run any calculator alone, with no model at all:

```bash
cd runner
python -m smb_skills tool reorder --input items=../skills/ops/reorder-agent/examples/items.csv \
    --input suppliers=../skills/ops/reorder-agent/examples/suppliers.csv \
    --input forecast=../skills/ops/demand-forecast/examples/forecast.json
```

Each calculator takes named input files (`--input name=path`) and parameters
(`--param key=value`) and prints JSON.

## Calculators

| Tool | Used by | Inputs | Parameters | Returns |
|---|---|---|---|---|
| `time_audit` | ops/time-audit, start-here/starter-kit | `tasks` CSV: task, weekly_hours, hours, value, ease, risk (scores are whole numbers 1-5) | `hourly_value` (30), `hours_saved_share` (0.5) | tasks ranked by the four-score product, weekly and yearly value of hours saved |
| `market_size` | gtm/market-scan | `assumptions` YAML: base, steps (name, share between 0 and 1, optional low and high, source), value_per_customer | `swing` (0.2) | reachable customers and value, every step shown, sensitivity ranking of assumptions |
| `data_prep` | setup/data-prep | `sales` CSV: date, item, qty, price (optional order_id); optional `events` CSV: date, label; optional `closed` CSV: date | | weekly sales per item (weeks start Monday; weeks with no sales are written as 0), list of removed rows (returns, closed days, and duplicates when order_id is present) and marked event weeks |
| `demand_forecast` | ops/demand-forecast | `weekly` CSV from data_prep: week, item, qty | `horizon_weeks` (1), `min_history_weeks` (12) | per item low, expected and high demand; items refused for short history |
| `reorder` | ops/reorder-agent | `items` CSV: item, supplier, on_hand, on_order (optional), unit_cost, pack_size, min_order_qty; `suppliers` CSV: supplier, lead_time_days, min_order_value, order_interval_days; `forecast` JSON from demand_forecast | `safety` (high) | days of cover, items that run out before the next delivery, one draft purchase order per supplier with the reason for each quantity and any shortfall against the minimum |
| `supplier_compare` | ops/supplier-compare | `quotes` CSV: supplier, item, unit_price, pack_size, min_qty, delivery_fee, payment_terms, lead_time_days, validity; `volume` CSV: item, qty_per_order | | total cost per supplier at your volume, cheapest per item, terms each quote lacks |
| `quote` | sales/quote-builder | `job` CSV: item, qty; `prices` CSV: item, unit, price, unit_cost | `margin_floor` (0.3), `tax_rate` (0) | itemized quote, lines missing from the price list, margin and whether it clears the floor |
| `follow_ups` | sales/follow-up-sequencer | `quotes` CSV: quote_id, customer_id, sent_date, status (open, won, lost, replied), last_contact_date, nudges_sent, opted_out | `schedule` (3,7,14), `today` | quotes due a nudge and which nudge, quotes skipped and why |
| `slots` | ops/booking-assistant | `slots` CSV: start, end, resource (open slots only, no client names); `rules` YAML: services (name, minutes), buffer_minutes (after each appointment), step_minutes, opening_hours by weekday, deposits, cancellation, always_handoff | `days` (14), `today` | every valid start time per service under your rules |
| `shift_check` | ops/shift-planner | `rota` CSV: name_or_id, role, date, start, end, hourly_rate; `need` CSV: date, hour, role, staff_needed; optional `availability` CSV | `max_hours_week` (40), `min_rest_hours` (11) | coverage gaps, rule conflicts, labor cost by day |
| `invoice_rank` | finance/invoice-chase | `invoices` CSV: invoice_id, customer_id, amount, due_date, last_reminder_date, disputed, note; optional `personal` CSV: customer_id | `stages` (7,21,45), `today` | ranked contact list with stage (friendly, firm, final), disputed invoices set aside, invoices not reminded yet and why, overdue balance |
| `cash_flow` | finance/cash-flow-snapshot | `receivables` CSV: date, amount, description; `bills` CSV: date, amount, description, repeat (none, weekly, monthly) | `opening_balance`, `safety_level`, `start`, `weeks` (13) | 13 weekly rows, weeks below the safety level, cash buffer in days |
| `expense_rules` | finance/expense-categorizer | `transactions` CSV: date, description, amount; `rules` CSV: pattern, category | | transactions categorized by your rules, the rest listed for the model, account numbers removed |
| `tax_checklist` | finance/tax-prep-organizer | `required` YAML: documents your accountant asks for; `have` CSV: document, period, file | `year` | documents present, missing and out of period |
| `margin` | revenue/price-check | `sales` CSV: item, units, price, discount; `costs` CSV: item, unit_cost; optional `competitors` CSV: item, competitor, price | `target_margin` (0.3) | margin by item, items below cost or target, profit effect of a 1 percent price change, ranked price tests and markdown candidates |
| `break_even` | revenue/promo-planner | none | `discount`, `margin`, `base_units`, `capacity_units` | extra volume needed (d / (m - d)), whether capacity can serve it |
| `margin_watch` | revenue/margin-watch | `this_period` CSV and `last_period` CSV: item, units, price, discount, unit_cost | | change in margin split into price, cost, discount and mix effects |
| `capacity` | revenue/capacity-fill | `slots` CSV: start, end, resource, booked; `customers` CSV: customer_id, consented, last_visit, last_offer_date, usual_day | `days` (14), `discount_cap_days` (60), `today` | empty slots by day and hour, customers eligible for an offer under the discount cap |
| `segments` | growth/customer-segments, gtm/ideal-customer-profile | `orders` CSV: customer_id, date, amount, items | `today` | best, regular, slipping and lapsed groups with counts, typical gap between orders |
| `next_best_offer` | growth/next-best-offer | `orders` CSV | `min_count` (5) | item pairs bought together or in sequence, with the count behind each |
| `win_back` | growth/win-back | `orders` CSV; optional `opted_out` CSV: customer_id | `lapse_days` (90), `holdout` (0.1), `today` | lapsed customers by time away with last purchase, a stable held-back group, and 30 and 90 day results when later orders are supplied |
| `listing_compare` | marketing/local-listing-check | `master` YAML: name, address, phone, website, hours, categories; `listings` CSV: platform, field, value | | mismatches by platform and field, ranked |
| `visibility` | marketing/ai-search-visibility | `master` YAML; `answers` CSV: question, assistant, answer_text | | for each question, whether the business was named and which facts were wrong |
| `doc_index` | ops/sop-coach, people/policy-qa, people/onboarding-buddy | `folder`: a folder of approved .md or .txt documents | `max_chars` (1200) | numbered sections with a citation id (`file#section`) that answers must cite |
| `approved_answers` | support/faq-agent | `answers` YAML: list of question, answer, status, topic | | approved answers only; drafts are never passed on |
| `roi` | measure/roi-scorecard | `pilot` YAML: hours_before, hours_after, hourly_value, weeks, tool_costs, cash_effect, customer_measure | | net gain and what the numbers cannot prove; approval and rejection counts from the audit log |

## Safety tools

| Tool | Command | What it does |
|---|---|---|
| security/pii-redactor | `python -m smb_skills redact FILE` | Masks emails, phone numbers, card and bank numbers. Applied automatically on hosted routes; card and bank numbers are removed on every route |
| security/injection-guard | `python -m smb_skills screen FILE` | Flags text that looks like instructions to an AI ("ignore your rules", hidden prompts, fake system messages). Flagged items are quarantined for the owner |
| security/approval-gate | `python -m smb_skills approvals list / show / approve / reject` | Every proposed action lands in `approvals/pending/`. A named person approves or rejects. Approving records the decision; it never performs the action |
| security/audit-log | `python -m smb_skills audit verify` | Every run and decision is appended to `logs/audit.jsonl`, each line chained to the last by a hash so tampering shows |
| security/access-review | `python -m smb_skills access-review` | Lists what each skill and the agent can read and write, which route each uses, keys present in the environment (names only), and skills unused in 90 days |
| setup/model-router | `python -m smb_skills route SKILL` | Shows which route a skill would use and why |
