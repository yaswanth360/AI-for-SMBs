# Skill format

A skill is a folder with a `SKILL.md`. The file starts with YAML frontmatter and continues
with plain-language instructions. The frontmatter keeps the two fields every Agent Skills
loader reads (`name`, `description`) and puts everything specific to this repository under
`metadata`, so the folder still works if you drop it into any agent that supports skills.

```yaml
---
name: invoice-chase
description: Drafts polite, escalating reminders for overdue invoices. Use when a business owner shares an aging report or a list of unpaid invoices.
metadata:
  function: finance                 # the folder: gtm, marketing, sales, support, growth, ops, finance, revenue, people, ...
  book_chapter: "13. Finance and the back office"  # the chapter whose Try this box points here
  risk_level: R1                    # R0 analyze | R1 draft | R2 approved write (see SECURITY.md)
  data_classes: [business, customer_pii]
  tools:                            # the only tools the runner will allow
    - {name: read_invoices, access: read}
  tool: invoice_rank                # optional calculator from docs/tools.md; it runs before the model
  proposals: [drafts]               # output keys that go to the approval queue (required for R1 and R2)
  model_inputs: [message]           # optional: which raw inputs the model sees when there is a calculator
  industries: [all]                 # or a list of industry profile names
  model_profile:
    needs_tool_calling: false
    context: small                  # small (<8k tokens) | medium (<32k) | large
    local_ok: true                  # a 7-14B open model gives usable results
    route_when_pii: local           # local | hosted_redacted
  version: 0.2.0
---
```

Every skill folder also has a `config.yaml` that says where its model runs:

```yaml
route: local          # local or hosted
local:  {provider: openai_compatible, base_url: http://localhost:11434/v1, model: llama3.1:8b}
hosted: {provider: anthropic, model: ""}
budget: {max_input_chars: 60000, max_model_calls: 2}
```

`SMB_ROUTE`, `SMB_MODEL`, `SMB_BASE_URL` and `SMB_PROVIDER` override it for every skill at once.

When a skill has a calculator, the model sees the calculator's output (wrapped as data, with
exact numbers) and only the free-text inputs, such as messages, notes and saved pages. Tables
and folders are read by code. Set `model_inputs` to choose the inputs yourself.

## Body sections (in this order)

1. **What it does** - two sentences an owner can read.
2. **What to hand it** - the inputs, with the column names or fields expected (they must match docs/tools.md).
3. **Steps** - numbered, short, one action each. Small models follow numbered steps far better than prose.
4. **Output** - what comes back, matching `output.schema.json`.
5. **Guardrails** - what the skill must never do. Always includes the untrusted-input rule.
6. **Industry notes** - how the answer changes for different businesses.
7. **How to run it** - paste into a chat app, the calculator alone, and the full run.
8. **How to know it's working** - one baseline number to record before and after.
9. **Try this** - the first exercise, following the book's Try this box where there is one.

## Writing for both hosted and open models
- Keep the instructions under about 800 words. If a step needs more, split the skill.
- Ask for structured output and ship a schema. The runner retries once with the
  validation error if the model's answer doesn't match.
- Put definitions and thresholds in the skill (for example "overdue means more than 7 days past the due date"), not in the model's head.
- Don't rely on a vendor-specific feature. If a skill benefits from tool calling, say so in `model_profile` and give a fallback that works without it.

## Evals
`evals/cases.yaml` holds at least: two normal cases, one edge case and two prompt injection
cases. Each case lists `must_include`, `must_not_include` and the expected flags.
