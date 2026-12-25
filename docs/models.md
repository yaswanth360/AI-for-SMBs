# Choosing a model

Every skill runs on a hosted model or an open model on your own hardware. Pick by the data the
skill touches, then by cost.

| Situation | Route | Why |
|---|---|---|
| Public or business data, best quality | Hosted frontier model (Anthropic, OpenAI or similar) under a business plan that doesn't train on your data | Highest accuracy on messy inputs |
| Customer names, emails, addresses | Local open model, or hosted with the runner's redaction on | Keeps personal data on your machine |
| Health information | Local open model only, unless your provider signs a BAA or equivalent | Legal exposure |
| Card or bank numbers | No model. The runner strips them | Nothing to gain, a lot to lose |
| High volume, simple jobs (tagging tickets) | Small local model (7-14B parameters) | Near-zero running cost |

## Where you choose
Each skill folder has a `config.yaml` with `route: local` or `route: hosted` and the model for each. The defaults are local. Environment variables override every skill at once.

## Running locally
Any server that speaks the OpenAI-compatible chat API works: Ollama, llama.cpp's server,
LM Studio or vLLM. Point the runner at it:

```bash
export SMB_PROVIDER=openai_compatible
export SMB_BASE_URL=http://localhost:11434/v1
export SMB_MODEL=<the model you pulled>
cd runner && python -m smb_skills run ../skills/finance/invoice-chase --input invoices=../skills/finance/invoice-chase/examples/aging.csv
```

Skills marked `local_ok: true` have been written to work with small instruction-tuned models.
Skills marked `local_ok: false` need a larger model (roughly 30B parameters and up) for usable results.

## Running hosted
```bash
export SMB_PROVIDER=anthropic        # or openai_compatible with a hosted base URL
export SMB_MODEL=<model id from your provider>
export ANTHROPIC_API_KEY=...         # from your keychain or .env, never committed
```

We don't pin model names in skills because they change every few months. Test with the
model you plan to use; the evals in each skill folder make that a five-minute job.
