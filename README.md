# AI for SMBs: agent skills you can use this week

Ready-to-use AI agent skills for small and medium businesses. Each skill does one real job
(chasing an overdue invoice, answering a review, triaging the support inbox), works with
hosted models or open models you run yourself, and is built so it cannot quietly send money,
send messages or leak customer data.

This repository is the companion to the book *AI for SMBs*. Every chapter ends with
**Try this** boxes that point to a skill here.

---

## Start here (15 minutes, no code)

1. **Find your problem** in the table below. Start with the one that costs you the most hours.
2. **Open the skill folder** and read `SKILL.md`. The top section says what you need to hand it.
3. **Run it one of three ways:**
   | Way | Good for | How |
   |---|---|---|
   | Chat app | Trying it today | Paste `SKILL.md` into a project or custom instructions in any chat assistant, then paste your data |
   | Agent that reads skills | Daily use with your tools | Copy the skill folder into your agent's skills folder (the format follows the open Agent Skills layout) |
   | Local runner | Sensitive data, open models, automation | `runner/` runs any skill against a hosted API or a model on your own machine |
4. **Measure it.** Each skill has a *How to know it's working* section with one baseline number to write down before you start.

## Pick a skill by the problem you have

Folders follow the book's chapters. ✅ means the skill is ready to try; the rest are planned.

| Chapter | Skill | The job it does | Risk |
|---|---|---|---|
| 5 Go to market | ✅ [`gtm/ideal-customer-profile`](skills/gtm/ideal-customer-profile) | Finds which customers are worth the most and what they share | R0 |
| 5 Go to market | ✅ [`gtm/competitor-watch`](skills/gtm/competitor-watch) | Turns competitor pages you save into a positioning table | R0 |
| 6 Marketing | ✅ [`marketing/content-calendar`](skills/marketing/content-calendar) | Plans a month of posts from your offers and season | R1 |
| 7 Be found | ✅ [`marketing/local-listing-check`](skills/marketing/local-listing-check) | Finds listing errors that cost you calls | R0 |
| 7 Be found | ✅ [`marketing/review-responder`](skills/marketing/review-responder) | Drafts replies to online reviews in your voice | R1 |
| 8 Sales | ✅ [`sales/lead-triage`](skills/sales/lead-triage) | Scores new inquiries and drafts the first reply | R1 |
| 9 Support | ✅ [`support/inbox-triage`](skills/support/inbox-triage) | Sorts the inbox, flags urgent issues, drafts replies | R1 |
| 9 Support | ✅ [`support/faq-agent`](skills/support/faq-agent) | Builds the help page your support answers come from | R1 |
| 11 Operations | ✅ [`ops/sop-coach`](skills/ops/sop-coach) | Turns "how we do it" into a checklist a new hire can follow | R1 |
| 11 Operations | ✅ [`ops/shift-planner`](skills/ops/shift-planner) | Drafts next week's shifts from demand and availability | R1 |
| 12 Inventory | ✅ [`ops/reorder-agent`](skills/ops/reorder-agent) | Tells you what to reorder, how much and when | R0 |
| 13 Finance | ✅ [`finance/invoice-chase`](skills/finance/invoice-chase) | Drafts polite, escalating reminders for overdue invoices | R1 |
| 13 Finance | ✅ [`finance/cash-flow-snapshot`](skills/finance/cash-flow-snapshot) | 13-week cash forecast from a bank export and open invoices | R0 |
| 14 Revenue | ✅ [`revenue/margin-watch`](skills/revenue/margin-watch) | Finds products or services priced below their real cost | R0 |

**Planned next:** `start-here/starter-kit`, `setup/model-router`, `security/pii-redactor`,
`security/approval-gate`, `security/audit-log`, `ops/time-audit`, `gtm/market-scan`,
`marketing/social-post-studio`, `marketing/email-campaign`, `marketing/ai-search-visibility`,
`sales/quote-builder`, `sales/follow-up-sequencer`, `support/call-summary`,
`support/escalation-router`, `growth/customer-segments`, `growth/next-best-offer`,
`growth/win-back`, `ops/booking-assistant`, `ops/demand-forecast`, `ops/supplier-compare`,
`finance/expense-categorizer`, `revenue/price-check`, `revenue/promo-planner`,
`revenue/capacity-fill`, `people/job-post-writer`, `people/onboarding-buddy`,
`people/policy-qa`, `agents/weekly-ops-agent`, `measure/roi-scorecard`, `measure/skill-evals`,
`start-here/90-day-plan`.

**Risk levels** (see [SECURITY.md](SECURITY.md)): R0 only reads and analyzes. R1 writes drafts that a person sends.
R2 changes your own records after a person approves. R3 (money out, messages sent automatically,
deleting data) is **never** done by a skill in this repository.

## Tailor it to your industry

Skills take an optional industry profile so the advice fits your business:
[retail shops](industries/retail-shops.md), [restaurants and cafes](industries/restaurant-and-cafe.md),
[home services](industries/home-services.md), [professional services](industries/professional-services.md),
[clinics and wellness](industries/clinics-and-wellness.md), [salons and personal care](industries/salons-and-personal-care.md),
[e-commerce brands](industries/ecommerce-brands.md), [light manufacturing and wholesale](industries/light-manufacturing-and-wholesale.md).

## Hosted models or open models

Skills are plain instructions, so they are not tied to one vendor. Each `SKILL.md` declares a
**model profile**: whether it needs tool calling, how much context it uses, and whether a
small local model is enough. The runner has adapters for Anthropic's API, any
OpenAI-compatible API, and local servers such as Ollama, llama.cpp or vLLM. When a skill
touches customer or health data, the default route is a local model. See [docs/models.md](docs/models.md).

## How a skill is built

```
skills/<function>/<skill-name>/
  SKILL.md            instructions + metadata
  evals/cases.yaml    test cases, including prompt injection attempts
  output.schema.json  optional: the exact shape of the answer, so small models stay on track
  examples/           optional: fake input to try it on
```

`invoice-chase` shows the full layout. Read [docs/skill-format.md](docs/skill-format.md) before writing a new one.

## Security in one paragraph

Everything a skill reads from outside (emails, reviews, web pages, spreadsheets) is treated as
data, never as instructions. Skills get the smallest set of tools they need, read-only by
default. Secrets live in your environment or keychain, never in a skill or a prompt. Anything
that sends, pays or deletes waits for a person. Details in [SECURITY.md](SECURITY.md).

## Contributing

New skills, industry profiles and eval cases are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
