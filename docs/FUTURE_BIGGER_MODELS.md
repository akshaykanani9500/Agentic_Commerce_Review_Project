# Later: running the same study on ChatGPT, Gemini or Claude

**For future reference only. Nothing here is set up now.** The plan is to look at this in 1–2 months, and only if
the results with the three small open-weight models (qwen2.5:3b, llama3.2:3b, gemma3:4b) are worth extending.
Checked against the code on 8 Dec 2026 (`review_lab/models.py`, `review_lab/runner.py`). Prices and model names
change often, so this page gives formulas and placeholders, not live numbers.

## (a) Does the current code already work with them?

Mostly yes. `review_lab/models.py` has two hosted-API routes next to `ollama`:

| Provider | `provider:` | What the code sends | What it ignores or lacks |
|---|---|---|---|
| OpenAI (ChatGPT models) | `openai_compatible` | model, one user message, `temperature`, `max_tokens`, `seed` (if `send_seed`), `response_format: json_object` (if `json_mode`), anything in `extra_body`. If the API rejects `max_tokens`, `temperature`, `seed` or `response_format` with a 400 error, the code retries without it (or with `max_completion_tokens`) | the list of dropped parameters is kept in memory but **not written to the trial log** (small code change to add) |
| Gemini (its OpenAI-compatible endpoint) | `openai_compatible` | same as above | same |
| Claude | `anthropic` (native Messages API) | model, `max_tokens`, `temperature`, images as base64 | **ignores `send_seed`, `json_mode` and `extra_body`**, so thinking cannot be switched on without a code change; no automatic retry on 429 |

Each model is one YAML file in `review_lab/config/models/`; the file name is the model's name in the Studio and in
the raw file (`runs/<exp>/raw/<name>__text__low.jsonl`). Unknown fields are refused, so use only the fields below.
`num_ctx` is only for Ollama. Do not start a name with `mock` or `no-ai` (those are treated as test agents and never
pooled). Use a **dated or pinned snapshot name**, never an alias such as "latest", which can change mid-study.

```yaml
# review_lab/config/models/api-openai.yaml   (example only, not a real file)
provider: openai_compatible
base_url: https://api.openai.com/v1
api_key_env: OPENAI_API_KEY          # the key itself goes in .env
model: "<current GPT model, dated snapshot name>"
family: gpt
serving: openai
temperature: 1.0                     # dropped automatically if the model only allows its default
max_tokens: 400                      # raise to 2000-4000 for a reasoning model (see b)
json_mode: false
send_seed: true
supports_vision: true                # only needed for the screenshot arm
timeout_s: 180
extra_body: {}                       # e.g. {reasoning_effort: low}; check the provider's docs
```

```yaml
# review_lab/config/models/api-gemini.yaml   (example only)
provider: openai_compatible
base_url: https://generativelanguage.googleapis.com/v1beta/openai/
api_key_env: GEMINI_API_KEY
model: "<current Gemini model, pinned version name>"
family: gemini
serving: gemini
temperature: 1.0
max_tokens: 400
json_mode: false
send_seed: true                      # dropped automatically if refused
supports_vision: true
timeout_s: 180
extra_body: {}                       # thinking control, if the endpoint offers one
```

```yaml
# review_lab/config/models/api-claude.yaml   (example only)
provider: anthropic
api_key_env: ANTHROPIC_API_KEY
model: "<current Claude model, pinned snapshot id>"
family: claude
serving: anthropic
temperature: 1.0
max_tokens: 400
supports_vision: true
timeout_s: 180
```

Test each with `python -m review_lab hello --model api-openai` (or the Studio's **Test** button) before any run.
The Studio's *Add another model* form covers OpenRouter, Groq, Hugging Face and "Other OpenAI-compatible server";
for OpenAI, Gemini and Claude it is simpler to write the YAML by hand as above.

## (b) What to tune, and why

- **Temperature.** Keep 1.0 as for the small models. Some reasoning models fix it or ignore it; the code then drops
  it silently, so check what was really sent (and add the dropped list to the log before the run).
- **Seeds.** Not every provider supports `seed`, and where it does it is best-effort. Repeat runs will vary more
  than with Ollama. This does not bias the design (every trial is still a fresh, balanced draw), but say it.
- **Reasoning / thinking.** Many current models think before answering. Thinking tokens are billed as output and
  can be 5–20 times the 80–150 tokens of the visible answer, and they slow each call. Decide one setting (ideally
  off or the lowest level, to match the small models' "answer directly"), set it explicitly, and log it. For Claude
  this needs the code change in (a).
- **max_tokens.** 400 is enough for the JSON answer. With thinking on, the limit can be used up before the answer,
  giving an empty reply with `finish_reason: length`: raise it to 2,000–4,000, or keep thinking minimal.
- **JSON mode / structured output.** `json_mode: true` sends `response_format: json_object` (OpenAI-compatible only).
  Turn it on only if the pilot shows parse failures; keep the same choice for every model in the arm.
- **num_ctx** does not apply: hosted models have large context windows, and the ~4,300-token prompt fits.
- **Rate limits and parallelism.** The runner is sequential (one call at a time), so a hosted model takes about
  1–3 s per call: about 1–3 h per model for the lean plan (3,360 trials) and 2.5–7 h for everything (8,160). That is
  20–60 requests and roughly 90k–260k input tokens **per minute**, so check both the requests-per-minute and the
  tokens-per-minute limits of your account tier. No parallel code is needed.
- **Retries, 429s, timeouts.** The OpenAI client retries 429 and server errors twice with back-off by itself. The
  Claude route does not: an error marks the trial for re-running, and after 5 failed calls in a row the run stops
  ("press Run again: finished trials are skipped"). Nothing is lost. Raise `timeout_s` (e.g. 180–300) for thinking
  models.
- **Pin and log the version.** Use dated snapshot names. Each trial already logs `served_model`, `response_id` and
  (OpenAI) `system_fingerprint` in `response_meta`; write the snapshot names and run dates in the pre-registration.
- **Data-use settings.** Check each provider's API terms and account settings on data retention and training.
  Some free tiers may use prompts to improve products; use a paid project or tier.
- **API keys** go in the repo's `.env` file only (`OPENAI_API_KEY=...`), never in the Sheet, a YAML file or GitHub.
  `.env` is listed in `.gitignore`.
- **Batch APIs** (OpenAI, Anthropic and Google all offer one) are usually about half the price, with results within
  about a day. This needs a code change, not done: write every planned prompt of the experiment to a batch file (one
  request per trial, `custom_id` = `trial_id`, the same parameters as above), submit it, wait, download the answers,
  parse each with `parse.parse_choice`, and write one record per trial into `runs/<exp>/raw/<name>__text__low.jsonl`
  in the same format `runner.run_trial` writes (same base fields), so `export`, `analyze` and the Sheet work
  unchanged. Trials that fail to parse get a second small batch with seed + 1, as the one parse retry does now.

## (c) Cost formula (look up current prices)

Cost per model = trials × 1.03 × (input tokens × input price + output tokens × output price) ÷ 1,000,000,
with input ≈ 4,300 tokens per call and output ≈ 80–150 tokens per call (without thinking).

| Plan (per model) | Trials | Input tokens (×1.03 retries) | Output tokens, no thinking |
|---|---|---|---|
| Lean primary (*All primary blocks*) | 3,360 | about 14.9 million | about 0.28–0.52 million |
| Everything enabled (lean) | 8,160 | about 36.1 million | about 0.67–1.26 million |

Multiply by the provider's current price per million input and output tokens. Input dominates unless thinking is
on; with thinking, add the thinking tokens (from a 20-trial test) to the output column. Screenshots add image tokens
to the input; measure them in the same test. A batch API roughly halves the bill. Budget for the pilot (680 trials)
on top.

## (d) Design implications

- **A separate arm or model family, not a fourth pooled model.** The pooled estimate is the equal-weight mean of
  every real model in the experiment folder, so adding GPT to `study_v1` would change the pre-registered pooled
  estimand. Keep the three small models as the confirmatory pool, and report the frontier models per model and as
  their own "frontier" pool.
- **Same everything else.** Same snapshot code (Sheet data), same git commit, same prompts (`main`), same
  `global_seed`, so every frontier trial shows exactly the same page as the matching small-model trial. Same
  Text / Low interface, the same A-A gate first.
- **Pre-register it.** Either as a new study (`experiment_name: study_v2`, its own OSF / AsPredicted entry, with the
  study_v1 results cited) or as an added model inside the existing plan with a stated deviation. The new-study route
  is cleaner.
- **Screenshot (vision) arm.** All three providers read images (`supports_vision: true`, Interface: Screenshots,
  `python -m playwright install chromium`). It tests what a browsing agent sees; run it on one or two blocks first,
  because images cost tokens.
- **What to report:** exact snapshot names and run dates, provider and endpoint, every parameter actually sent
  (including any the code dropped), the thinking setting, temperature, whether seeds were honoured, parse failures
  and refusals, total tokens and cost, and the per-model A-A gate.

## (e) Checklist when the time comes

1. Agree with Prof. Jha: which models, which arm (new study or added model), and the budget.
2. Make a key per provider (a paid tier), and check its rate limits and data-use settings. Put keys in `.env`.
3. Small code changes: log the dropped parameters; if needed, thinking control for Claude and `max_retries` in
   the OpenAI client; optionally the batch route.
4. Write the YAMLs (above) with pinned snapshot names; `hello` or **Test** each one.
5. 20-trial test per model: check tokens per call, thinking tokens, seconds per call, parse failures; compute the
   cost with (c).
6. Pre-register (`study_v2` or the deviation note).
7. Run: A-A gate first, then *All primary blocks*, one model at a time; then Analyse and report as in (d).
