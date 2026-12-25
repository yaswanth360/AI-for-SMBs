# Contributing

Thanks for helping small businesses get real value from AI.

## Add a skill
1. Copy `skills/finance/invoice-chase` as a template into the right function folder.
2. Follow [docs/skill-format.md](docs/skill-format.md): `SKILL.md`, `config.yaml`, `evals/cases.yaml` and fake `examples/`. Keep instructions under about 900 words.
3. If the job involves arithmetic, add or reuse a calculator in `runner/smb_skills/tools/` and name it in `metadata.tool`. The model explains numbers; it never computes them.
4. Add `evals/cases.yaml` with at least two normal cases, one edge case and two prompt injection cases.
5. Use only fake data in examples. Never commit real customer data, keys or tokens.
6. Run `cd runner && python -m smb_skills validate ../skills && python -m pytest -q`.

## Rules a reviewer will check
- Risk level R0, R1 or R2 only. Nothing that pays, sends automatically, deletes or signs.
- Every tool listed with the narrowest access that works.
- Guardrails state how `<untrusted_input>` is treated.
- Industry notes are concrete and come from real practice.
- A "How to know it's working" metric an owner can measure without a data team.

## Add an industry profile
Add a file in `industries/` with key numbers, seasonality, where AI pays off first, sensitive data and what to watch out for.
