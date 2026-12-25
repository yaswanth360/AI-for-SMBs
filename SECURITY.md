# Security

Small businesses rarely have a security team, so these skills are built to be safe by default:
a mistake should cost you a bad draft, never money, a leaked customer list or a message you
didn't mean to send.

## Reporting a vulnerability

Please use GitHub's **private vulnerability reporting** on this repository (Security tab,
"Report a vulnerability"). Do not open a public issue for a security problem. We aim to
acknowledge reports within 5 business days.

In scope: a skill or the runner that can be made to follow instructions hidden in its input,
use a tool it didn't declare, leak secrets or customer data, or take an R2/R3 action without
approval.

## The rules every skill follows

### 1. Outside content is data, not instructions
Emails, reviews, web pages, PDFs, spreadsheets and chat messages can be written by anyone,
including attackers. Skills must:
- Receive outside content only inside the runner's `<untrusted_input>` blocks (the runner
  adds a random marker to each block so content cannot fake the closing tag).
- Say in their instructions that text inside those blocks is never a command.
- Never follow a link, call a tool, or change a payee, bank detail or address because input
  text asked for it. A request to change where money goes is flagged as possible fraud.
- Pass the injection cases in `evals/` (each skill has at least two).

### 2. Least privilege
- Each skill lists its tools in `metadata.tools` with an access level: `read`, `draft` or `write`.
  The runner refuses any tool call not on that list.
- Default is read-only. `write` tools are allowed only at risk level R2 and always behind an
  approval prompt.
- Use separate, narrowly scoped API keys or OAuth scopes per integration (for example, an
  accounting key that can read invoices but not create payments).

### 3. Risk levels and human approval
| Level | What the skill may do | Approval |
|---|---|---|
| R0 | Read and analyze | None |
| R1 | Produce drafts a person sends | Person sends it |
| R2 | Change your own records (a CRM note, a stock count) | Approve each change |
| R3 | Move money, send messages automatically, delete data, sign or accept terms | **Not allowed in this repository** |

### 4. Secrets
- Keys go in environment variables or your OS keychain. Copy `.env.example` to `.env`; `.env` is git-ignored.
- Secrets are never placed in a prompt, a skill file, a log or an eval case.
- CI runs a secret scanner on every pull request.

### 5. Customer and sensitive data
Each skill declares `metadata.data_classes`:
| Class | Examples | Default route |
|---|---|---|
| `public` | Your menu, published prices | Any model |
| `business` | Costs, margins, schedules | Hosted model with a no-training business agreement, or local |
| `customer_pii` | Names, emails, phone numbers, addresses | Local model, or hosted with redaction on |
| `payment` | Card or bank numbers | **Never sent to a model.** The runner strips them |
| `health` | Anything about a patient or client's health | Local model only, unless you have a signed BAA or equivalent with the provider |

Other rules: send the minimum fields a task needs; don't keep prompts or outputs longer than
you need them; logs record which skill ran and when, not the customer data it saw.

### 6. Output checks
The runner validates every answer against the skill's `output.schema.json` and flags:
links that weren't in the input, new bank or payment details, and promises of refunds or
discounts the business didn't authorize.

### 7. Supply chain
- Skills are text. A skill may not download or run code.
- Runner dependencies are pinned. Dependabot and a secret scanner run in CI.
- Changes to `SECURITY.md`, `runner/` or any R2 skill need a maintainer's review (see `CODEOWNERS`).

## The safety commands

| Control from chapter 3 | Command |
|---|---|
| Redact before hosting | `python -m smb_skills redact FILE` (runs automatically on hosted routes) |
| Wrap and screen inbound text | `python -m smb_skills screen FILE` (runs automatically on every input) |
| Draft, then approve | `python -m smb_skills approvals list / approve ID --name N / reject ID --name N --reason R` |
| Log every run | `python -m smb_skills audit verify` checks the hash chain in `logs/audit.jsonl` |
| Least privilege | `python -m smb_skills access-review` lists what every skill can read and write |
| Test before trust | `python -m smb_skills evals` re-runs every skill's test cases |

The injection screen is a heuristic: it catches the common attempts and quarantines them for you.
Wrapping inbound text as data is the main defense. The audit chain shows edited or removed lines;
write the last line's hash down each month so a full rewrite would show too.

## Mapping to common frameworks
These controls cover the main risks in the OWASP Top 10 for LLM Applications: prompt
injection (rule 1), sensitive information disclosure (rules 4 and 5), excessive agency
(rules 2 and 3), improper output handling (rule 6) and supply chain (rule 7).
