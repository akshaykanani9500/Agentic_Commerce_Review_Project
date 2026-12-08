# Final confirmation: fresh-laptop run-through (2026-11-21)

An independent final check. I cloned the repo fresh (`git clone … /tmp/fresh`, branch main, commit `db4820f`), and
followed README.md, then SETUP_VSCODE.md, then STUDIO_GUIDE.md exactly as written. I used a new venv
(Python 3.13.18, Linux, 2 cores). All timings are wall-clock on that machine.

**Verdict: GO.** It works for a first-time user. The only conditions are the manual steps listed at the end
(Apps Script deploy, Ollama with the real models, and a timing pilot on the real laptop).

## 1. Setup and CLI commands (README + SETUP_VSCODE)

| Step / command | Result | Time |
|---|---|---|
| `python -m venv .venv` | PASS | 2.6 s |
| `pip install -r ewom_lab/requirements.txt` | PASS ("Successfully installed …") | 15.3 s (wheels cached) |
| `validate` | PASS ("Validation passed.") | 0.4 s |
| `checks` | PASS | 6.7 s |
| `plan` (full) | PASS: 15,936 per model, matches the README | 4.4 s |
| `plan --primary-only --repeats 2` | PASS: 3,360 per model, A-A kept at 384, matches the README | 1.9 s |
| `plan --per-cell 20` | PASS: 1,660 per model (all blocks; 680 when only the primary blocks are used) | 2.3 s |
| `models` | PASS (4 configs; `mock` correctly not listed) | 0.1 s |
| `demo` | PASS ("Demo finished") | 14.6 s |
| `export` / `analyze` / `verdicts` / `report` before any run | Exit 1 with a clear "Run trials first" message (expected) | ~1 s each |
| `run --models no-ai-test --per-cell 20` | PASS (1,660 trials, 0 failures) | 3.2 s |
| `export` / `analyze` / `verdicts` | PASS | 0.6 / 2.8 / 2.0 s |
| `report` and `python -m ewom_lab.studio.report` | PASS (`results_workbook.xlsx`) | 5.1 s each |
| `make-db` | PASS (`runs/_db/ewom_lab_database.xlsx`) | 1.6 s |
| `sync --xlsx runs/_db/ewom_lab_database.xlsx` | PASS (`"ok": true`, no errors) | 1.1 s |
| `serve` + `/preview?scenario=goa_couple_getaway&block=p1_volume&cell=n10000` | PASS (200, page shows "10,000 reviews") | <0.1 s per page |
| `studio` | PASS (http://127.0.0.1:8800 answers 200) | ~3 s to start |
| SETUP §8 commands (after fix F1), literally, in a second fresh clone | PASS (6 of 6) | 1.6–3.6 s each |
| `python -m pytest ewom_lab -q` | PASS: **135 passed** (before and after the fixes) | 43 s / 40 s |

## 2. Model integration (Ollama path)

The network blocks `ollama.com/install.sh`, `registry.ollama.ai`, Hugging Face and the Ollama release
assets (403 from the proxy), so **I could not install a real Ollama or pull a model**. Instead I wrote a fake
Ollama server (`/tmp/fc/fake_ollama.py`, port 11434). It serves `/api/tags`, `/api/show`, `/api/chat`,
`/api/generate` and `/v1/chat/completions` in Ollama's format. About 15% of its replies are malformed (free text,
or option 9), and about 10% are wrapped in code fences. I used the **real, unchanged** `ollama-qwen2.5-7b.yaml`.

| Check | Result | Time |
|---|---|---|
| `hello --model ollama-qwen2.5-7b` | PASS (`parse_ok: true`, digest, quantisation and parameter size reported) | 0.3 s |
| Pilot `run --per-cell 2 --blocks aa_control p1_volume` | PASS (8 of 8 usable) | 4.5 s + 6.5 s |
| Interrupt (SIGINT = Ctrl+C) after 3 trials, then the same command again | PASS: "5 trials to run (3 already done)"; the JSONL stays valid; 8 unique trial ids. (Ctrl+C prints a Python traceback, which is cosmetic.) | – |
| Logs hold the model, digest, tokens and latency | PASS: `model`, `model_version.digest`, `quantisation`, `input_tokens`, `output_tokens`, `latency_s`, `num_ctx`, `attempt_log`, `raw_outputs_all`, `possible_truncation` | – |
| `num_ctx` is sent | PASS: all 88 `/api/chat` requests carried `options.num_ctx = 16384` (plus temperature, num_predict and seed) | – |
| Parse failures handled | PASS: a malformed first reply leads to a retry, and `first_attempt_ok = false` is kept. When every reply is malformed, each trial is marked not usable with `parse_note`, the run says "Every trial failed…", and `1_failure_rates.csv` shows 100% flagged. **`analyze` crashed in that case; fixed (F2).** | – |
| `export` / `analyze` / `verdicts` / `report` on the pilot | PASS (Pilot (descriptive only) verdicts) | 0.9 / 4.7 / 1.9 / 4.9 s |
| OpenAI-compatible path (`provider: openai_compatible`, `base_url …/v1`): `hello`, then `run --per-cell 3` | PASS (no `num_ctx` is sent on /v1, as `models.py` documents) | 1.3 s / 1.1 s |

## 3. Studio end to end (Playwright Chromium, 1366×768; screenshots in `/tmp/final_shots/`)

| Step | Result | Time (since start) |
|---|---|---|
| Data → "No web-app link?" → Download starter workbook | PASS (83 KB) | 6 s |
| Upload it (sync from file) | PASS ("Loaded snapshot ae7e375d…") | 11 s |
| What the agent sees → Show another trial | PASS (scenario changes) | 17 s |
| Behind the scenes / Exact prompt | PASS (17,307-character prompt) | 20 s |
| Models → Test `no-ai-test` | PASS "Works" | 24 s |
| Models → Test `ollama-qwen2.5-7b` (fake) | PASS. It showed "Not working: option 9 out of range" when the fake server sent a deliberately bad reply, then "Works" on the next try | 27 s |
| Run → This hypothesis (P1a) → Pilot (4 per condition) → Run | PASS (32 of 32, saved in `ewom_v3_pilot`) | 33 s |
| Results → Pilot data → Analyse all results → Summary / This hypothesis / All hypotheses / Figures | PASS (all 4 load; 3 figures render) | 37–43 s |
| Download results (.xlsx), pilot and main | PASS (30 KB / 298 KB) | 44 / 49 s |
| openpyxl check | PASS. Tabs: README, Summary (14 cols), Verdicts (33 cols), Results (34 cols, plain-words `condition`, `reason`), Runs (13 cols). The last column of Summary and of Verdicts is `conclusion`. No number has more than 3 decimals. | – |

No control is off-screen at 1366×768, and there were no page errors. One stray 404 appeared in the console during
the first pass and did not happen again (harmless).

## 4. Sheet connection (real `ewom_lab/apps_script/Code.gs` in node, behind a local web-app stand-in)

| Step | Result | Time |
|---|---|---|
| `setup()` | PASS: "setup done (script version 5)", 13 tabs, token written | <1 s |
| Data → URL + token → Save and test | PASS: "Apps Script version 5 (current)", "The Sheet is empty: press 'Push starter data…'" | 4 s |
| Push starter data | PASS (Hypotheses 26, Blocks 19, Scenarios 13, Hotels 52, ReviewBank 389, Reviewers 82 rows) | 1 s |
| Sync from Sheet | PASS (pill: "Google Sheet · snapshot ff650a4b…") | 1 s |
| Pilot (P2a) | PASS. It also sent the 32 rows left in the outbox by the earlier offline pilot ("64 rows sent") | 4 s |
| Analyse (main) + Send pending rows | PASS (`{"pushed":0,"pending":0}`, so nothing was left behind) | 15 s |
| Tabs received rows with the expected headers | PASS: **Results** 64 rows (`experiment, hypothesis_ids, block, cell, condition, … snapshot_sha`); **Verdicts** 92 rows (last column `conclusion`); **Summary** 27 rows (OVERALL row first, last column `conclusion`); **Runs** 1 row (with `git_commit`) | – |

Limit of this check: the real Google web app answers through a 302 redirect, and the stand-in answers directly. The
Google-side deploy itself can only be checked in Google.

## Fixes I made (in this working copy only; not committed)

- **F1 (docs, SETUP_VSCODE.md §8):** The terminal pilot commands had no `--experiment`, so CLI pilot trials
  were saved in the main `ewom_v3` folder. They would then count as already done in the confirmatory run, because
  trial ids are the same. I added `--experiment ewom_v3_pilot` to all six commands (the same folder the Studio
  uses) and one line saying why. I re-ran all six in a second fresh clone: PASS.
- **F2 (code, `ewom_lab/analysis.py`, `_finish_family`):** `analyze` crashed with `KeyError: 'scope'` when
  every trial was unusable (for example, a model that never returns JSON). I now add empty `scope`/`family`
  columns, so the analysis finishes and `1_failure_rates.csv` shows the 100% failure. pytest: 135 passed.
- **F3 (docs, README.md + STUDIO_GUIDE.md):** In the "check `input_tokens` before lowering `num_ctx`" advice, I
  noted that `input_tokens` adds up all attempts, so a retried trial shows about twice the prompt size. Look at
  trials with `attempts` = 1.
- **F4 (docs, STUDIO_GUIDE.md):** Removed the out-of-date phrase "until that command exists" (the `report`
  command exists and works).

## Small things noticed, not fixed (not blocking)

- The runtime table row "Lean `--repeats 2` (3,168)" sits next to "Recommended (3,360)". 3,168 is the lean
  plan *without* the full-size A-A gate, so the hours in that row are about 6% low for the recommended plan.
- Runs started while no Sheet is linked send their Results rows later (through the outbox), but their **Runs**
  row never reaches the Sheet. CLI runs never write Runs or Results rows to the Sheet; only Studio runs do.
- The run line says "32 of 40 trials" when some trials were already done (they were skipped correctly; the
  log explains it).
- After an upload, the data pill says "uploaded upload.xlsx" instead of the real file name.
- On the Results → Pilot data view, the sidebar trial counts show main-run counts.
- Ctrl+C during a CLI run prints a KeyboardInterrupt traceback. Resuming works.

## What the user must do by hand

1. **Google Apps Script:** paste `Code.gs`, run `setup()`, then Deploy → Web app (Execute as Me, access Anyone)
   and copy the `/exec` URL and the token (STUDIO_GUIDE A3). On an SPJIMR Workspace account, "Anyone" may be
   blocked; use a personal-Gmail copy or the .xlsx route (A6).
2. **Ollama:** install it and run `ollama pull qwen2.5:7b`, `llama3.1:8b` and `gemma3:12b`. Then run `hello` for
   each, and write down the ID column of `ollama list` for the pre-registration. Real models were **not** tested
   here (network blocked); only the wire format was, using a fake server.
3. **Timing pilot on the real laptop:** a Studio pilot of the primary blocks (680 trials per model). Read the
   seconds per call and the largest single-attempt `input_tokens`, and rescale the runtime tables before choosing
   the plan. A CPU-only Windows laptop is not practical.
4. Confirm the SESOI margins with Prof. Jha, then pre-register.

## GO / NO-GO

**GO.** Every documented command, the Studio flow (offline and Sheet), the Apps Script round trip, the Ollama
wire protocol (num_ctx, digest, tokens, latency, retries, resume) and the test suite (135 passed) work from a fresh
clone. The two items that are not proven here are the real Google deployment and real model speed and quality.
Both are by-hand steps 1–3 above.
