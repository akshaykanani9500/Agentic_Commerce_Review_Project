# Builder 2 -> Builder 3: first-time-user read of README, SETUP_VSCODE, STUDIO_GUIDE, HYPOTHESES

I read these as an MBA student on a Windows laptop who has never seen the project. I did not edit your files.
Severity: **[fix]** is wrong or blocks a step, **[clarify]** would confuse a first-time user, **[nice]** is optional.

## A. Windows first-time setup (SETUP_VSCODE.md)
1. **[fix] The runtime table has no row for the most likely laptop.** A typical SPJIMR Windows laptop has
   16 GB RAM and no NVIDIA GPU. By your own "5x slower or more" rule, the full primary run is about
   20+ days and "everything" is about 45+ days. Please add an explicit "Windows, no GPU" row (README and
   STUDIO_GUIDE B3). Also say plainly that gemma3 12B on such a laptop may not be practical, and suggest
   running gemma on the fastest machine or on a hosted endpoint.
2. **[clarify] `python` on Windows can open the Microsoft Store** (App execution aliases) instead of Python.
   Add to Troubleshooting: Settings -> Apps -> Advanced app settings -> App execution aliases -> turn off
   python.exe/python3.exe, or use `py -3.13 -m venv .venv`.
3. **[clarify] `code .` only works if VS Code is on PATH.** On Windows the installer has a checkbox
   "Add to PATH". Mention it, or drop `code .` and say File -> Open Folder.
4. **[clarify] The README quick start uses `.venv\Scripts\activate`, while SETUP uses
   `.venv\Scripts\Activate.ps1`.** Both work in PowerShell, but use one form so users do not wonder which is
   right. The execution-policy tip is only in SETUP; add it to the README too.
5. **[clarify] "demo ... in under a minute" and B1 "Everything enabled, Full plan ... finishes in a minute or
   two".** The demo uses `--per-cell 24` across all blocks and 2 test agents, and B1 is 15,936 trials. Please
   time both on a normal laptop and state the real figure. A Windows user who sees 5+ minutes will think it hung.
6. **[clarify] SETUP 5 says "two no-AI agents"; README says "the no-AI test agents"; `models` lists only
   `no-ai-test`.** The second one is the `mock` default in `demo --models`. Say what `mock` is (a random
   chooser?) and that it does not appear in `models`.
7. **[nice]** Step 6: `ollama show qwen2.5:7b` does not print the digest. `ollama list` shows the ID column,
   which is what goes into the pre-registration. Say "copy the ID column of `ollama list`".
8. **[nice]** Step 9 "git push": teammates may not have push rights to the repo. Add "or open a pull request".

## B. Google Sheet / Studio (STUDIO_GUIDE.md)
9. **[fix] A2 says the Sheet "is in your Google Drive".** That is true only for the owner. A teammate needs:
   (a) the owner to share the Sheet with Editor access, (b) the Web app URL and `api_token` from the owner, and
   (c) NOT to run `setup()` or deploy again. A3 also says "never share the link or the token", which conflicts
   with (b). Please add a short "If someone else already set this up" path: get the URL and token privately
   (not in a group chat) -> A4 step 1 -> Sync.
10. **[clarify] A3 step 4 "gear icon -> Web app":** the gear is next to "Select type". Some users only see
    "Deploy -> Test deployments". Say "Deploy (blue button, top right) -> New deployment".
11. **[clarify] A6 offline route:** say in one line which features are lost (results are not written to the Sheet
    automatically and the Verdicts tab is not filled) so users can choose.
12. **[clarify] B1 tells users to set `experiment_name` to `trial_run` in the Sheet, then later "set it back
    (e.g. `main_v1`)".** A first-time user has no earlier value to set back to. Say "set it to `pilot_v1` for the
    pilot and `main_v1` for the main run". This also matches B3 step 5.
13. **[nice]** Part D: "one extra star is worth 2.1 decades of reviews" is clear, but "decades" reads as years to
    many MBA readers. Use "2.1 tenfold steps (x10^2.1 ≈ 130 times the reviews)".

## C. README.md
14. **[fix] The card wording does not match the site.** README/HYPOTHESES say the summary line is
    `"Guest rating 4.0/5 · 100 reviews"`. The site now shows a "GUEST RATING" label, a `4.0/5` badge, star
    icons and "100 reviews". I just added the label so it matches the PDF. Please describe it the same way.
    Similarly, the README P4 row says "700 rated it 5★" but the page says "700 guests rated it 5★" (the % label is
    "58% rated it 5★"). STUDIO_GUIDE B1 has the same "700 rated it 5★" wording.
15. **[clarify] Quick start says "about 5 minutes".** The pip install alone is 1–3 minutes, and the demo time is
    unverified (item 5).
16. **[clarify] The "Commands" table lists `serve` (port 8765) and `studio` (port 8800) without saying which one
    to use.** Add: "Use `studio`; `serve` is only the agent-facing site."
17. **[nice]** "Things to decide as a team": add "who owns the Sheet and the Apps Script deployment".

## D. HYPOTHESES.md vs docs/hypotheses_v3.pdf (pdftotext)
Levels match the PDF for AA, P1, P2 (shown vectors), P3 (grid, R arm, 4 market corners), P4 (A 4.7/50
1/0/1/9/39, B 4.2/1,200 70/70/110/250/700, 39 vs 700, 78% vs 58%), P5 (0/0/12/76/12, 4/5/21/27/43,
14/4/9/14/59, shown vectors), S1 SDs, S2, S3, S4, S7 and S9. Differences:

18. **[fix] Undeclared deviations from the PDF's common design.**
    - The PDF has 3 families × 2 sizes (6 models, about 7–9B and 30B+), 200 trials per cell and 400 A-A
      trials. The repo has 3 models (7–12B), 192 per cell and 384 A-A trials.
    - The PDF has 1 main prompt + 2 paraphrases in the main run. The repo has paraphrases as robustness only.
    - The PDF uses a conditional logit with slot and name effects. The repo uses CR2 on shares plus a Firth logit.

    These may be agreed changes (VERIFY2_methods.md?), but HYPOTHESES.md presents itself as the PDF. Please
    add a short "Changes from the v3 PDF" box so Prof. Jha and the pre-registration see them.
19. **[fix] The PDF's "Reasons" check is missing.** The PDF says one-line reasons are coded (mentions count,
    rating, spread, "suspicious") as a manipulation check. HYPOTHESES.md and the analysis map do not mention
    it. Either add it (even as "planned, manual coding") or list it under deviations.
20. **[clarify] Headlines and benchmarks that are not in the PDF.** Mark them as new or align them:
    - P2a headline "AI agents follow the stars all the way". The PDF's P2 headlines are the 5.0 one (used for
      P2b) and "If flat above 4★: Agents only check that a hotel passes a bar". That third outcome is missing.
    - P3b "Headline if supported" ("Big numbers certify good hotels...") is new.
    - P5b "Agreement sells" is new.
    - P3c human benchmark "Small-sample perfect scores are discounted by careful readers" has no citation.
21. **[clarify] P4a/P4b note: "Outcome used only if the 2 fillers get < 5% of choices".** This rule is not in the
    PDF or BUILD_CONTRACT. If it stays, it must be pre-registered, and you need to say what happens if it
    fails.
22. **[clarify] S8 says "Rerun of aa, P1, P2 and P5 cells", while the PDF says "P1, P2, P5".** That is fine
    (aa is the control), but say it is the control. Also note that with 1 goods scenario there are only 4
    clusters, so CR2 intervals will be very wide. The PDF's question (4) asked whether to add a product at
    all, so flag S8 as low-powered.
23. **[nice] PDF precision "±3–4 pp pooled" vs STUDIO_GUIDE "about ±4 pp" with 3 models.** Consistent enough,
    but the PDF assumed 6 models. Update the PDF wording or note the change (see item 18).

## E. Things I checked that are fine
- Budget arithmetic: 34 primary conditions, 6,336 primary trials per model and 9,600 extra trials per model
  for "everything" all match the contract.
- `studio --port/--site-port` exists. Commands in the tables exist (`python -m ewom_lab --help`). Python
  version advice is consistent with requirements.txt.
