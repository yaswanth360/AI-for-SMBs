# AI for SMBs: the toolbox for the book

Every skill the book *AI for SMBs* asks you to use is here as a working skill: written
instructions, a calculator in plain code where the job involves numbers, test cases, and the
safety layer from chapter 3. Each skill works with a hosted model through its API or an
open-weight model on your own machine (for example a Llama or Mistral model through Ollama or
vLLM). Nothing here sends, pays, books, deletes or changes a price by itself.

---

## Start here (15 minutes)

1. **Find your chapter** in the index below. ⭐ marks the skills from the book's *Try this* boxes.
2. **Open the skill folder** and read `SKILL.md`. *What to hand it* lists the files and columns.
3. **Run it one of three ways:**
   | Way | Good for | How |
   |---|---|---|
   | Chat app | Trying it today | Paste `SKILL.md` into any chat assistant, then paste your data with names removed |
   | Calculator only | The numbers, with no model at all | `cd runner && python -m smb_skills tool <calculator> --input name=file.csv` |
   | Full run | Drafts in an approval queue, every run logged | `cd runner && python -m smb_skills run ../skills/<folder>/<skill> --input name=file.csv` |
4. **Approve or reject** each draft: `python -m smb_skills approvals list`, then
   `approvals approve ID --name "Your name"`. Approving records your decision; you still send it yourself.
5. **Measure it.** Each skill has *How to know it's working*: one number to write down before you start.

Setup once: `cd runner && pip install -r requirements.txt`, copy `.env.example` to `.env`, and
choose a model in each skill's `config.yaml` (the default route is local).

## Chapter index

| Ch. | Skill | The job it does | Risk | Calculator |
|---|---|---|---|---|
| 1 Small business, big possibilities | [`start-here/starter-kit`](skills/start-here/starter-kit) | Your first 15 minutes: check the setup, label your data, pick a first pilot | R0 | `time_audit` |
| 2 AI in plain words | [`setup/model-router`](skills/setup/model-router) | Decides hosted or local model per skill from how sensitive the data is | R0 |  |
| 3 Safe by default | [`security/access-review`](skills/security/access-review) | Lists what each skill can read and write, and what is unused | R0 |  |
|  | [`security/approval-gate`](skills/security/approval-gate) | Every proposed action waits for a named person | R0 |  |
|  | [`security/audit-log`](skills/security/audit-log) | Tamper-evident log of every run and decision | R0 |  |
|  | [`security/injection-guard`](skills/security/injection-guard) | Flags hidden instructions in emails, reviews and pages | R0 |  |
|  | [`security/pii-redactor`](skills/security/pii-redactor) | Masks names, emails, phones, addresses, card and bank numbers | R0 |  |
| 4 Find your first wins | [`ops/time-audit`](skills/ops/time-audit) | Scores your repeated tasks four ways and turns hours into money | R0 | `time_audit` |
| 5 Know your market | [`gtm/competitor-watch`](skills/gtm/competitor-watch) | Reports what changed on competitor pages since last week | R0 |  |
|  | [`gtm/ideal-customer-profile`](skills/gtm/ideal-customer-profile) | Describes your best customers from your own records | R0 | `segments` |
|  | [`gtm/market-scan`](skills/gtm/market-scan) | Sizes your market with every assumption shown | R0 | `market_size` |
|  | [`gtm/offer-builder`](skills/gtm/offer-builder) | Turns your best-customer profile into offers you can test | R1 |  |
| 6 Be found and be remembered | [`marketing/ai-search-visibility`](skills/marketing/ai-search-visibility) | Checks whether AI assistants name and describe you correctly | R0 | `visibility` |
|  | [`marketing/content-calendar`](skills/marketing/content-calendar) | A month of posts around real dates, with end dates on offers | R1 |  |
|  | [`marketing/local-listing-check`](skills/marketing/local-listing-check) | Compares every listing with your master record | R0 | `listing_compare` |
|  | [`marketing/review-responder`](skills/marketing/review-responder) | Review replies that thank, own the problem and promise nothing new | R1 |  |
|  | [`marketing/social-post-studio`](skills/marketing/social-post-studio) | Posts in your voice with unsupported claims removed | R1 |  |
| 7 Turn inquiries into sales | [`sales/lead-triage`](skills/sales/lead-triage) ⭐ | Answers new inquiries in minutes, scores them, offers a slot | R1 | `slots` |
|  | [`sales/follow-up-sequencer`](skills/sales/follow-up-sequencer) | Polite nudges on quotes that waited too long | R1 | `follow_ups` |
|  | [`sales/proposal-writer`](skills/sales/proposal-writer) | Scope, timeline and price from discovery notes | R1 |  |
|  | [`sales/quote-builder`](skills/sales/quote-builder) | Itemized quotes from your price list, checked against your margin floor | R1 | `quote` |
| 8 Answer customers faster | [`support/faq-agent`](skills/support/faq-agent) ⭐ | Answers only from your approved answers file, hands off the rest | R1 | `approved_answers` |
|  | [`support/call-summary`](skills/support/call-summary) | Five-line call summaries with action items and a follow-up | R1 |  |
|  | [`support/escalation-router`](skills/support/escalation-router) | Sends money, safety, legal and repeat cases to a named person | R1 |  |
|  | [`support/inbox-triage`](skills/support/inbox-triage) | Sorts the inbox into urgent, today, routine and ignore | R1 |  |
|  | [`support/knowledge-base-builder`](skills/support/knowledge-base-builder) | Builds the answers file from past replies, each a draft until approved | R1 |  |
| 9 Bookings, shifts and staff time | [`ops/booking-assistant`](skills/ops/booking-assistant) ⭐ | Offers up to three open slots under your booking rules | R1 | `slots` |
|  | [`ops/shift-planner`](skills/ops/shift-planner) | Drafts the rota and checks gaps, conflicts and labor cost | R1 | `shift_check` |
| 10 Stock, forecasts and suppliers | [`ops/reorder-agent`](skills/ops/reorder-agent) ⭐ | Days of cover, stockout warnings, one draft order per supplier | R1 | `reorder` |
|  | [`ops/demand-forecast`](skills/ops/demand-forecast) | Low, expected and high demand; refuses short history | R0 | `demand_forecast` |
|  | [`ops/supplier-compare`](skills/ops/supplier-compare) | Supplier quotes side by side on total cost at your volume | R0 | `supplier_compare` |
|  | [`setup/data-prep`](skills/setup/data-prep) | Cleans a sales export: returns, duplicates, closed days, events | R0 | `data_prep` |
| 11 Procedures and know-how | [`ops/sop-coach`](skills/ops/sop-coach) ⭐ | Drafts procedures from recordings, answers staff with citations | R1 | `doc_index` |
| 12 Know your customers | [`growth/win-back`](skills/growth/win-back) ⭐ | Messages for lapsed customers, with a held-back group to prove it worked | R1 | `win_back` |
|  | [`growth/customer-segments`](skills/growth/customer-segments) | Best, regular, slipping and lapsed customers, with one action each | R0 | `segments` |
|  | [`growth/next-best-offer`](skills/growth/next-best-offer) | Items bought together, with the count behind each suggestion | R1 | `next_best_offer` |
|  | [`marketing/email-campaign`](skills/marketing/email-campaign) | Email and SMS drafts that exclude anyone who opted out | R1 |  |
| 13 Get paid and watch cash | [`finance/invoice-chase`](skills/finance/invoice-chase) ⭐ | Ranks overdue invoices and drafts friendly, firm or final reminders | R1 | `invoice_rank` |
|  | [`finance/cash-flow-snapshot`](skills/finance/cash-flow-snapshot) | 13-week cash table with weeks below your safety level flagged | R0 | `cash_flow` |
|  | [`finance/expense-categorizer`](skills/finance/expense-categorizer) | Your vendor rules first, the model only for the rest | R0 | `expense_rules` |
|  | [`finance/tax-prep-organizer`](skills/finance/tax-prep-organizer) | What your accountant will ask for and what is missing | R0 | `tax_checklist` |
| 14 Price and promote with margin in mind | [`revenue/capacity-fill`](skills/revenue/capacity-fill) ⭐ | Offers for empty slots in the next 14 days, with a discount cap | R1 | `capacity` |
|  | [`revenue/price-check`](skills/revenue/price-check) ⭐ | Margin by item, below-cost items, ranked price tests | R0 | `margin` |
|  | [`revenue/margin-watch`](skills/revenue/margin-watch) | Weekly margin change split into price, cost, discount and mix | R0 | `margin_watch` |
|  | [`revenue/promo-planner`](skills/revenue/promo-planner) | Break-even volume for a discount, checked against capacity | R1 | `break_even` |
| 15 Hire and onboard | [`people/job-post-writer`](skills/people/job-post-writer) ⭐ | Inclusive job posts and an interview scoring sheet; never ranks candidates | R1 |  |
|  | [`people/onboarding-buddy`](skills/people/onboarding-buddy) ⭐ | A first-week checklist linked to your own documents | R1 | `doc_index` |
|  | [`people/policy-qa`](skills/people/policy-qa) | Answers staff policy questions from the handbook, with the section cited | R0 | `doc_index` |
| 16 Agents that run the week | [`agents/weekly-ops-agent`](skills/agents/weekly-ops-agent) ⭐ | Runs a fixed list of skills on a schedule and writes one briefing | R1 |  |
| 17 Measure what AI does | [`measure/roi-scorecard`](skills/measure/roi-scorecard) | Hours, money and one customer measure per pilot | R0 | `roi` |
|  | [`measure/skill-evals`](skills/measure/skill-evals) | Re-runs every skill's test cases when a model or instruction changes | R0 |  |
| 18 Your 90-day plan | [`start-here/90-day-plan`](skills/start-here/90-day-plan) | A 13-week plan with reviews at day 30, 60 and 90 | R1 |  |


Several skills appear in more than one chapter. Each is listed under its main chapter.
**Risk:** R0 reads and analyzes. R1 writes drafts that a person approves and sends. R2 (changes
your own records after approval) is allowed but no skill needs it yet. Paying, sending
automatically, deleting and signing are never done by a skill.

## How the pieces fit

```
 your exports --> injection screen --> redaction --> calculator (code) --> model (drafts)
                                                                               |
              audit log  <--  approval queue (a named person decides)  <-------+
```

- **Numbers in code, words by the model.** The book's rule from chapter 2. See [docs/tools.md](docs/tools.md) for all 26 calculators.
- **Hosted or local per skill.** Each skill's `config.yaml` sets the route; health data never goes to a hosted model without a signed agreement. See [docs/models.md](docs/models.md).
- **Weekly agent.** `agents/weekly-ops-agent` chains a fixed list of skills from a routine file and writes one briefing.
- **Tests.** Every skill has prompt injection cases. `python -m smb_skills evals` re-runs them when you change a model.

## Tailor it to your industry

[retail shops](industries/retail-shops.md), [restaurants and cafes](industries/restaurant-and-cafe.md),
[home services](industries/home-services.md), [professional services](industries/professional-services.md),
[clinics and wellness](industries/clinics-and-wellness.md), [salons and personal care](industries/salons-and-personal-care.md),
[e-commerce brands](industries/ecommerce-brands.md), [light manufacturing and wholesale](industries/light-manufacturing-and-wholesale.md).

## How a skill is built

```
skills/<folder>/<skill>/
  SKILL.md            instructions + metadata (risk, data, calculator, what goes to approval)
  config.yaml         where the model runs and the budget per run
  evals/cases.yaml    test cases, including prompt injection attempts
  examples/           fake data to try it on
  output.schema.json  the exact shape of the answer (most R1 skills)
```

Read [docs/skill-format.md](docs/skill-format.md) before writing a new one.

## Security in one paragraph

Everything a skill reads from outside (emails, reviews, web pages, spreadsheets, documents) is
treated as data, never as instructions, and screened for hidden instructions. Card and bank
numbers are stripped before any model sees them; names, emails and phones are masked on hosted
routes. Skills get read-only access by default. Every proposed action waits for a named person,
and every run is written to a hash-chained log. Details in [SECURITY.md](SECURITY.md).

## Contributing

New skills, industry profiles and eval cases are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
