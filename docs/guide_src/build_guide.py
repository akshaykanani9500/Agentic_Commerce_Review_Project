from reportlab.lib.pagesizes import A4
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
                                PageBreak, Image)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVM", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_REPO = _os.path.dirname(_os.path.dirname(_HERE))
SHOTS = _os.path.join(_REPO, "docs", "guide_shots") + "/"
INK = colors.HexColor("#1f2933"); ACC = colors.HexColor("#2f5d8a"); LIGHT = colors.HexColor("#eef3f8")
GRID = colors.HexColor("#c5d0db"); BOX = colors.HexColor("#f4f8fc"); PH = colors.HexColor("#dde8f3")

base = ParagraphStyle("b", fontName="DV", fontSize=8.8, leading=11.9, textColor=INK)
small = ParagraphStyle("s", parent=base, fontSize=7.9, leading=10.3)
tiny = ParagraphStyle("t", parent=base, fontSize=7, leading=9)
title = ParagraphStyle("ti", parent=base, fontName="DVB", fontSize=16, leading=20, textColor=ACC)
sub = ParagraphStyle("su", parent=base, fontSize=8.8, textColor=colors.HexColor("#52606d"))
h2 = ParagraphStyle("h2", parent=base, fontName="DVB", fontSize=11.5, leading=15, textColor=ACC, spaceBefore=8, spaceAfter=3)
h3 = ParagraphStyle("h3", parent=base, fontName="DVB", fontSize=9.4, leading=12, spaceBefore=5, spaceAfter=2)
cell = ParagraphStyle("c", parent=small); cellb = ParagraphStyle("cb", parent=small, fontName="DVB")
cap = ParagraphStyle("cap", parent=tiny, textColor=colors.HexColor("#52606d"), alignment=1)
code = ParagraphStyle("code", parent=small, fontName="DVM", fontSize=7.6, leading=10, backColor=colors.HexColor("#f2f4f7"),
                      borderPadding=4, leftIndent=4, rightIndent=4, spaceBefore=3, spaceAfter=5)


def P(t, s=base): return Paragraph(t, s)


def table(rows, widths, header=True, phase_rows=()):
    data = [[P(c, cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    ts = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3.5), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5),
          ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2)]
    if header: ts.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    for r in phase_rows:
        ts += [("SPAN", (0, r), (-1, r)), ("BACKGROUND", (0, r), (-1, r), PH)]
    t.setStyle(TableStyle(ts)); return t


def boxed(text):
    t = Table([[P(text, base)]], colWidths=[174 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BOX), ("BOX", (0, 0), (-1, -1), 0.6, ACC),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return t


def step(name, tag, rows):
    head = Table([[P(f"<b>{name}</b>", ParagraphStyle("sh", parent=base, textColor=colors.white)),
                   P(tag, ParagraphStyle("st", parent=small, textColor=colors.white, alignment=2))]],
                 colWidths=[124 * mm, 50 * mm])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ACC), ("TOPPADDING", (0, 0), (-1, -1), 3),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 5)]))
    body = Table([[P(f"<b>{a}</b>", cell), P(b, cell)] for a, b in rows], colWidths=[27 * mm, 147 * mm])
    body.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("BACKGROUND", (0, 0), (0, -1), LIGHT), ("LEFTPADDING", (0, 0), (-1, -1), 4),
                              ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2)]))
    return KeepTogether([Spacer(1, 4), head, body])


def shot(fname, caption, w=150):
    img = Image(fname if fname.startswith("/") else SHOTS + fname, width=w * mm, height=w * mm * 768 / 1366)
    t = Table([[img], [P(caption, cap)]], colWidths=[174 * mm])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 2)]))
    return KeepTogether([t])


S = []
S.append(P("Review Lab: where to start, and in what order", title))
S.append(P("Step-by-step run guide for the AI booking-agent study: review volume, rating and consistency (hotel rooms). "
           "Akshay &amp; Siddhant · Prof. Abhishek Jha · SPJIMR · November 2026 · repo: github.com/akshaykanani9500/"
           "Agentic_Commerce_Review_Project", sub))
S.append(Spacer(1, 6))
S.append(boxed(
    "<b>Short answer.</b> Check the instrument before you measure anything. (1) Set up once: code, Sheet, Ollama. "
    "(2) Run the <b>no-AI test agent</b> (about 1 minute): it has planted preferences, so the analysis must find them. "
    "(3) Pilot the <b>A-A gate</b> with the <b>smallest model first</b> (qwen2.5 3B, then llama3.2 3B, then gemma3 4B). "
    "(4) Do a <b>timing pilot</b> and a <b>primary pilot</b> to learn how long the real run takes and that replies parse. "
    "(5) <b>Lock the plan</b> with Prof. Jha (pre-registration). (6) Run <b>All primary blocks</b> (lean plan, 3,360 trials "
    "per model), one model at a time or one model per laptop. (7) Read the <b>Summary</b> tab first: its last column, "
    "<b>Conclusion</b>, gives each hypothesis's answer in one sentence."))

S.append(P("The full running order", h2))
S.append(table([
    ["#", "Step", "Question in one line", "Trials per model", "Time*"],
    ["Phase 0 · One-time setup", "", "", "", ""],
    ["0", "Install and connect", "Code, venv, Google Sheet (Apps Script), Ollama + 3 models", "–", "≈1 h"],
    ["Phase A · Is the instrument working? (pilots, not conclusions)", "", "", "", ""],
    ["1", "No-AI test agent", "Does the pipeline find effects we planted on purpose?", "8,160 (no AI)", "≈1 min"],
    ["2", "A-A pilot: qwen2.5 3B", "Smallest model first: do 4 identical rooms get about 25% each? Do replies parse?", "20", "minutes"],
    ["3", "A-A pilot: llama3.2 3B, then gemma3 4B", "Same check for the bigger models", "20 each", "minutes"],
    ["4", "Timing pilot", "How many seconds per answer on THIS laptop?", "20", "minutes"],
    ["5", "Primary pilot", "All primary blocks run, parse failures under 5% in every cell", "680", "hours"],
    ["Phase B · Lock the plan (pre-registration)", "", "", "", ""],
    ["6", "Agree with Prof. Jha", "Margins, model list, plan size, tuning (page 7); file on OSF / AsPredicted", "–", "–"],
    ["Phase C · The main run (confirmatory)", "", "", "", ""],
    ["7", "A-A gate + P1–P5", "All primary blocks, Full plan, lean (default)", "3,360", "≈44 h for 3 models on a MacBook Pro"],
    ["Phase D · Extra detail (only if time allows)", "", "", "", ""],
    ["8", "S1–S9 + robustness", "Secondary hypotheses and checks (exploratory)", "+4,800", "≈+60 h"],
    ["Phase E · Read and report", "", "", "", ""],
    ["9", "Analyse, read, download", "Summary → Verdicts → Results → Excel workbook → figures", "–", "minutes"],
], [8 * mm, 37 * mm, 82 * mm, 22 * mm, 25 * mm], phase_rows=(1, 3, 9, 11, 13, 15)))
S.append(P("* Times for a MacBook Pro (M2–M4 Pro). A base M1/M2 takes about twice as long; a laptop with an NVIDIA GPU is "
           "faster; a Windows laptop without a GPU is not practical (weeks). Step 4 gives your real numbers.", tiny))

S.append(P("Why this order", h2))
S.append(P(
    "The \"instrument\" is each AI model plus our website, prompt and analysis. If the analysis cannot find an effect we "
    "planted, or if a model cannot even split 4 identical rooms evenly, then a result like \"10,000 reviews beat 10\" means "
    "nothing. So the order follows four rules: <b>no AI before AI</b> (the test agent checks the code for free); "
    "<b>small model before big</b> (qwen2.5 3B is fastest, so problems show up in minutes, not hours); <b>pilot before "
    "full</b> (pilots are saved apart, in <font face='DVM'>study_v1_pilot</font>, and never count as results); "
    "<b>primary before secondary</b> (P1–P5 are the paper's claims; S1–S9 add detail)."))

S.append(PageBreak())
S.append(P("Phase 0 · One-time setup (about 1 hour)", h2))
S.append(P("Full detail: <b>SETUP_VSCODE.md</b> and <b>STUDIO_GUIDE.md</b> Part A in the repo. Use a Mac (M-series) or a "
           "laptop with an NVIDIA GPU, at least 16 GB RAM, plugged in, with sleep switched off during runs.", small))
S.append(step("Step 0a · Get the code", "10 minutes", [
    ("Install", "Python 3.12+, Git, VS Code. On Windows, if <font face='DVM'>python</font> opens the Microsoft Store, use <font face='DVM'>py</font>."),
    ("Commands", "<font face='DVM'>git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git<br/>"
     "cd Agentic_Commerce_Review_Project<br/>python -m venv .venv<br/>"
     ".venv\\Scripts\\Activate.ps1 &nbsp;&nbsp;(Mac: source .venv/bin/activate)<br/>"
     "pip install -r review_lab/requirements.txt<br/>python -m pytest review_lab -q &nbsp;&nbsp;&nbsp;→ 142 passed</font>"),
    ("Pass if", "All tests pass. Then <font face='DVM'>python -m review_lab demo</font> finishes in about a minute."),
]))
S.append(step("Step 0b · Connect the Google Sheet (database)", "15 minutes, once", [
    ("Where", "Sheet <b>\"Hotel Review - Agentic Commerce\"</b> → <b>Extensions → Apps Script</b>."),
    ("How", "1. Delete what is in Code.gs; paste the repo file <font face='DVM'>review_lab/apps_script/Code.gs</font>; Save. "
     "2. Choose <b>setup</b> in the function menu → <b>Run</b> → allow access (Advanced → Go to … → Allow). The Sheet gets "
     "13 tabs and an <b>api_token</b> in Settings. 3. <b>Deploy → New deployment → Web app</b>, Execute as <b>Me</b>, "
     "access <b>Anyone</b>; copy the link ending in <font face='DVM'>/exec</font>."),
    ("In the Studio", "<font face='DVM'>python -m review_lab studio</font> → http://127.0.0.1:8800 → click the left pill → paste "
     "link and token → <b>Save and test</b> (green: \"Apps Script version 5 (current)\") → <b>Push starter data to Sheet</b> "
     "→ <b>Sync from Sheet</b>. The pill turns green: \"Google Sheet · snapshot …\"."),
    ("Keep safe", "The link + token give access to the whole Sheet: never post them in a group chat or on GitHub."),
]))
S.append(shot(_os.path.join(_HERE, "02_blur.png"), "The data-source dialog after Save and test (token hidden). "
              "Next: Push starter data, then Sync.", 128))
S.append(step("Step 0c · Install the models", "20–40 minutes (downloads)", [
    ("Ollama", "Install from ollama.com and keep the app open while running. Then in a terminal: "
     "<font face='DVM'>ollama pull qwen2.5:3b</font> (4.7 GB), <font face='DVM'>ollama pull llama3.2:3b</font> (4.9 GB), "
     "<font face='DVM'>ollama pull gemma3:4b</font> (8 GB, needs 16 GB RAM)."),
    ("Check", "Studio → <b>Models</b> tab → <b>Test</b> on each. Green \"Works\" = it returned a valid answer. The first test "
     "loads the model and can take a minute; if it fails once, press Test again."),
]))

S.append(PageBreak())
S.append(P("Phase A · Is the instrument working?", h2))
S.append(P("Run each step, then go to <b>Results</b> and press <b>Analyse all results</b>. Pilots are always marked "
           "<b>Pilot (descriptive only)</b>: they check the plumbing, they never decide a hypothesis.", small))
S.append(step("Step 1 · Pipeline check with the no-AI test agent", "about 1 minute · do this first", [
    ("Why first", "<b>no-ai-test</b> is not an AI. We built it with known preferences: it likes higher ratings, more "
     "reviews, more reviews at higher ratings, dislikes spread, likes \"700 guests rated it 5★\", dislikes \"58% rated it "
     "5★\". If the analysis cannot find these planted effects, nothing else can be trusted."),
    ("How", "Sheet → Settings → <font face='DVM'>experiment_name</font> = <font face='DVM'>trial_run</font> → Studio "
     "<b>Sync</b>. Models: tick only <b>no-ai-test</b>. Run: <b>Everything enabled</b>, <b>Full plan</b> → <b>Run</b> "
     "(8,160 trials, about 25 s). Results: <b>Main run</b> → <b>Analyse all results</b>."),
    ("Pass if", "Summary top line: <i>\"Overall: gate PASSED for 1 of 1 model(s); primary: 9 supported, 0 not supported, "
     "2 inconclusive\"</i>. AA = PASS; P1a, P2a, P2b, P3a, P3b, P3c, P4a, P5a, P5b = <b>Effect</b> (P5a negative); P1b and "
     "P4b may be Inconclusive. Every hypothesis line after AA ends \"Warning: test agent, not a real model\" — that is correct."),
    ("Then", "Set <font face='DVM'>experiment_name</font> back to <font face='DVM'>study_v1</font> and Sync."),
    ("If it fails", "Stop. Send Claude a screenshot of the Summary and the Run log."),
]))
S.append(shot("09_results_summary_pipeline_check.png", "What a passed pipeline check looks like: Overall line on top, "
              "verdict chips, and the Conclusion column.", 138))
S.append(step("Step 2 · A-A gate pilot with the smallest model (qwen2.5 3B)", "minutes", [
    ("Why", "4 identical rooms (4.0★, 100 reviews). A healthy model picks each about 25% of the time and returns valid "
     "JSON. A model that always picks option 1 has a position bias that would swamp everything."),
    ("How", "Models: untick no-ai-test, tick <b>ollama-qwen2.5-3b</b>. Sidebar <b>AA</b>. Run: <b>This hypothesis</b>, "
     "<b>Pilot</b>, Trials per condition <b>20</b> → Run. Results: <b>Pilot data</b> → Analyse."),
    ("Pass if", "Job line \"20 of 20 trials · 0 not usable\" (or very few); share roughly 10–40%; no position far above "
     "40%. The pilot line may say \"it would currently read FAIL\" with only 20 trials: that is expected. The gate is "
     "decided only on the full run (384 trials)."),
    ("If it fails", "Many \"not usable\": raise <font face='DVM'>parse_retries</font> (Settings) or check Ollama is open. "
     "One position over 60%: tell Claude before going on."),
]))
S.append(step("Step 3 · Same A-A pilot for llama3.2 3B, then gemma3 4B", "minutes each", [
    ("How", "Tick the next model and repeat Step 2 (finished trials of earlier models are skipped automatically). "
     "gemma3 4B is the slowest and the most memory-hungry: close other apps."),
    ("Keep", "Only models that pass go on. If gemma3 is far too slow on this laptop, run it on a faster laptop (Phase C)."),
]))
S.append(shot("10_run_tab_aa_pilot.png", "Run tab set for the A-A pilot: This hypothesis · Pilot · 20 per condition. "
              "The line above Run shows trials, calls and the rough time.", 128))
S.append(step("Step 4 · Timing pilot (decides your real schedule)", "minutes per model", [
    ("How", "Tick <b>one</b> model. Sidebar <b>P1a</b>, <b>This hypothesis</b>, <b>Pilot</b>, Trials per condition "
     "<b>5</b> → Run. Read <b>\"… s per call\"</b> in the job line. Repeat per model. Put the box back to 20."),
    ("Use it", "Hours = 3,360 × seconds per call ÷ 3,600, per model. Example: 12 s → about 11 h. If the three models "
     "together exceed about 2 days on one laptop, give each model its own laptop (Phase C)."),
]))
S.append(step("Step 5 · Primary pilot (all P1–P5 conditions once)", "a few hours", [
    ("How", "Tick the models you keep, <b>All primary blocks</b>, <b>Pilot</b>, <b>20</b> → Run (680 trials per model). "
     "Then Results → <b>Pilot data</b> → Analyse. Look at <b>Figures</b> (8 charts)."),
    ("Pass if", "Every verdict says \"Pilot (descriptive only)\"; <font face='DVM'>runs/study_v1_pilot/analysis/"
     "1_failure_rates.csv</font> shows under 5% not-usable in every cell; the charts look sensible (no model stuck on "
     "one option)."),
    ("Note", "Do NOT read the pilot as results or tell anyone \"P2 is supported\": 20 trials cannot decide anything."),
]))

S.append(PageBreak())
S.append(P("Phase B · Lock the plan with Prof. Jha (pre-registration)", h2))
S.append(P("Write the plan down before the main run and do not change it afterwards. Send Prof. Jha the hypotheses PDF "
           "(docs/hypotheses_v3.pdf), docs/HYPOTHESES.md and the decisions below; then file it on OSF or AsPredicted.", small))
S.append(table([
    ["Decision", "Our default (Settings tab)", "Why / what to ask"],
    ["Plan size", "<b>Lean</b>: primary only, <font face='DVM'>lean_repeats = 2</font> → 3,360 trials per model (A-A kept at 384)",
     "Full size is 6,336 per model (≈2× time). If time allows, top up P4 and P5 to full size first: they are the weakest tests."],
    ["Models", "qwen2.5 3B, llama3.2 3B, gemma3 4B (3 open-weight families)",
     "The PDF said 6 models. Reviewers will ask about bigger models: consider adding one 27–32B model (see page 7)."],
    ["\"Smallest effect that matters\"", "±5 pp pooled / ±10 pp per model; P1a ±2.5 pp per tenfold; P1b ±0.13; P3a ±0.06 logit",
     "Ask Prof. Jha to confirm. These decide when a null reads \"No meaningful effect\" vs \"Inconclusive\"."],
    ["Experiment name", "<font face='DVM'>study_v1</font>", "Change it only if you edit reviews or settings after results exist."],
    ["Record", "Snapshot code (top bar), <font face='DVM'>ollama list</font> IDs, git commit", "Write these in the pre-registration."],
], [32 * mm, 66 * mm, 76 * mm]))

S.append(P("Phase C · The main run", h2))
S.append(step("Step 7 · All primary blocks, Full plan", "≈44 h on one MacBook Pro · ≈1.5 days on 3 laptops", [
    ("How", "Models: tick ONE model at a time (or one model per laptop). Run: <b>All primary blocks</b>, <b>Full plan</b> → Run. "
     "Order on one laptop: <b>qwen2.5 3B → llama3.2 3B → gemma3 4B</b> (smallest first, so you have a complete model early). "
     "If you tick several at once, the Studio runs them in list order (gemma3 first)."),
    ("While it runs", "Laptop plugged in and awake. The right pill shows progress; <b>Stop</b> any time and press Run again "
     "later: finished trials are skipped and every run is spread over all conditions, so a stopped run stays balanced."),
    ("Several laptops", "Same repo, same Sheet snapshot, one model each. At the end copy every laptop's "
     "<font face='DVM'>runs/study_v1/raw/*.jsonl</font> into one <font face='DVM'>runs/study_v1/raw/</font> folder, then "
     "Analyse. (File names differ per model, so nothing is overwritten.)"),
    ("Gate first", "After each model: Results → <b>Main run</b> → Analyse. Its <b>AA</b> must read <b>PASS</b> before its "
     "other verdicts count. FAIL means 4 identical rooms were not chosen about equally: its results become descriptive only."),
]))
S.append(P("Read the primary hypotheses in this order", h3))
S.append(table([
    ["Order", "Hypothesis", "What it asks", "What to expect / why this order"],
    ["1", "<b>P2a, P2b</b> valence alone", "Does the room get chosen more as rating rises 1→5★ (100 reviews)? Does a perfect 5.0 still win?",
     "Biggest effect in earlier agent studies; a sanity check that the agent reads ratings at all"],
    ["2", "<b>P1a, P1b</b> volume alone", "Does 10 → 100 → 1,000 → 10,000 reviews raise choice at 4.0★? Does the gain flatten?",
     "Earlier agent work found small volume effects (+2 to +8 pp): likely smaller than P2"],
    ["3", "<b>P3a, P3b, P3c</b> together", "Do more reviews help a 4–5★ room more than a 1–2★ room? Does 5★ from 10 reviews beat the market?",
     "Read after P1 and P2: only meaningful once you know each signal alone. Check P3b_low too"],
    ["4", "<b>P5a, P5b</b> consistency", "Same 4.0★: is a polarised room chosen less, a consensus room more?",
     "New: no agent study has shown a rating histogram. A null is publishable (humans in hotels showed none)"],
    ["5", "<b>P4a, P4b</b> composite", "Same numbers: does \"700 guests rated it 5★\" vs \"58%\" change the pick?",
     "Lowest power in the lean plan: \"Inconclusive\" is likely unless topped up"],
], [12 * mm, 33 * mm, 69 * mm, 60 * mm]))

S.append(P("Phase D · Secondary hypotheses (only if time allows)", h2))
S.append(P("Run <b>Everything enabled</b>, Full plan (adds about 4,800 trials per model). They are exploratory: report "
           "them as such. Suggested priority: <b>S2</b> complaints among the 8 shown · <b>S3</b> one 1★ vs one 5★ · "
           "<b>S1</b> rating × spread · <b>S7</b> stars vs reviews head-to-head · <b>S4</b> half-star rounding · <b>S6</b> "
           "verified badge · <b>S5</b> reviewer similarity · <b>S8</b> hotel vs kettle (only 4 clusters now: see page 7) · "
           "<b>S9</b> fresh vs old complaints (likely inconclusive). Robustness afterwards: prompt paraphrases "
           "(<font face='DVM'>prompt_ids = main, para1, para2</font>), temperature 0, screenshots with gemma3.", small))

S.append(PageBreak())
S.append(P("Phase E · How to read the results", h2))
S.append(P("Results tab → <b>Main run</b> → <b>Analyse all results</b>. The same tables are written to the Sheet and can be "
           "downloaded as one Excel file (<b>Download results (.xlsx)</b>, or <font face='DVM'>python -m review_lab report</font>).", small))
S.append(table([
    ["Where", "What it holds", "Read it for"],
    ["<b>Summary</b> (start here)", "Overall line (the OVERALL row in the Sheet and Excel: gate, how many primary hypotheses supported / not / inconclusive, trials); one row per hypothesis, pooled over models, one column per model; <b>Conclusion</b> last",
     "The answer to each hypothesis in one sentence"],
    ["<b>Verdicts</b>", "One row per hypothesis × test × model: estimate, 95% CI, p, q (corrected), equivalence test, verdict, headline; <b>conclusion</b> last",
     "Exact numbers for the paper"],
    ["<b>Results</b>", "One row per trial: the condition in plain words (e.g. \"Focal: 4.0★ from 10,000 reviews vs 3 baseline rooms\"), the chosen hotel, its rating and count, whether it was the focal room, the model's one-line reason",
     "Checking single trials; quotes of reasons"],
    ["<b>Runs</b>", "One row per run: models, blocks, trials done, failures, snapshot code, git commit", "Your lab notebook"],
    ["<b>Figures</b>", "8 charts: A-A positions, P1 volume curve, P2 valence curve, P3 grid, P4 labels, P5 spread, forest plots (Studio only, and PNGs in runs/study_v1/analysis; the Excel file has README, Summary, Verdicts, Results, Runs)", "Slides and the paper"],
], [27 * mm, 103 * mm, 44 * mm]))
S.append(P("The four verdicts", h3))
S.append(table([
    ["", "90% CI inside the \"smallest effect that matters\"", "90% CI NOT inside it"],
    ["<b>Significant</b> (q &lt; .05)", "<b>Real but negligible</b>: there is an effect, too small to matter", "<b>Effect</b>: reject H0 → \"SUPPORTED\" if in the predicted direction"],
    ["<b>Not significant</b>", "<b>No meaningful effect</b>: an informative null → \"NOT SUPPORTED (equivalent)\"", "<b>Inconclusive</b>: need more trials"],
], [32 * mm, 71 * mm, 71 * mm]))
S.append(P("Also: <b>Pilot (descriptive only)</b> = too few trials (under 40 in a condition or 12 clusters), never a "
           "conclusion. <b>PASS / FAIL</b> = the A-A gate. <b>\"Models differ? p = …\"</b> tests whether models disagree: "
           "never judge that by counting which model was significant. <b>RR</b> = the same tests on 3–5★ rooms only "
           "(realistic range). <b>XR</b> = exchange rate: \"one star is worth 2.1 tenfold steps of reviews\" means one star "
           "moves the agent as much as about 130× more reviews.", small))
S.append(shot("14_results_summary_pilot.png", "Results → Summary after the primary pilot: every row says Pilot "
              "(descriptive only), as it should. After the main run the same table shows the real verdicts.", 132))
S.append(P("What to send Prof. Jha after the main run", h3))
S.append(P("(1) The downloaded Excel workbook (Summary first). (2) The 8 figures. (3) Per model: the A-A gate result and the "
           "failure rate. (4) One paragraph per primary hypothesis: the Summary's Conclusion sentence, the pooled estimate "
           "with its 95% CI, and whether the models differ. (5) A list of anything you changed from the pre-registration, "
           "with dates.", small))

S.append(PageBreak())
S.append(P("Is this work useful? Check against Kaiser &amp; Schulze (2026, Marketing Science)", h2))
S.append(P(
    "<b>Their study (broad, descriptive).</b> Twelve months of Google Analytics data from 973 shops (about $20B revenue): "
    "traffic that people bring from ChatGPT answers converts better than paid social but below search, email and "
    "affiliate; it is under 0.2% of traffic; it works best for <b>complex</b> categories that need much information to "
    "be combined; and conversion is rising as people get better at using LLMs. They cannot see inside the model, and "
    "they ask for \"more granular, in-depth insights\" (p. 713) and for work on what drives LLM recommendations "
    "(Appendix F). On travel sites only 0.10% of sessions came from LLMs (App. Table A.1), so the hotel case is forward-looking.", small))
S.append(P(
    "<b>Our study (deep, causal).</b> They measure what happens <i>after</i> a human clicks an AI link. We test, in a "
    "controlled experiment, <i>which review signals make the AI choose</i>: volume, valence, the count of 5★ reviews and "
    "consistency, one at a time and together, with a known 25% null, 48 clusters and pre-registration. That is the "
    "mechanism their data cannot show, and the next stage (agents that book on their own) which they say began after "
    "their data window. Fair claim: <i>\"we answer their call for granular, experimental evidence on what drives LLM "
    "recommendations, for one input: review signals\"</i>. Not fair: that they asked for our study by name.", small))
S.append(table([
    ["Who", "Why our results matter"],
    ["Hotels and OTAs", "Which review signal to manage when an AI, not a person, compares rooms: chasing more reviews, "
     "a higher average, or fewer split opinions. Whether page design (counts vs %) steers agents."],
    ["Platforms and regulators", "If agents over-reward a perfect 5.0 or big counts, fake reviews pay more in an agentic "
     "world. Relevant to India's IS 19000:2022 online-review standard (BIS), the CCPA guidelines on misleading ads and "
     "endorsements (2022), the EU Omnibus Directive and DSA, and the US FTC fake-review rule (2024)."],
    ["Consumers and society", "People are starting to delegate choices to agents; whether agents read reviews like a "
     "careful human or can be gamed by a displayed number is a consumer-protection question."],
], [36 * mm, 138 * mm]))
S.append(P("Suggested tuning (decide with Prof. Jha before pre-registering)", h3))
S.append(table([
    ["Suggestion", "Why", "Cost"],
    ["<b>S8: 4 goods scenarios instead of 1</b> (same trials)", "Gives 16 clusters instead of 4, so services-vs-goods can "
     "reach a verdict. Call it \"services vs goods\", not \"complexity\" (their ranking puts electronics above travel).", "No extra trials; new review banks"],
    ["<b>Add one 27–32B model</b> (and ideally one frontier API model)", "The biggest reviewer objection: small open "
     "models are not what people use (ChatGPT sends 90%+ of LLM traffic).", "+3,360 trials per model"],
    ["<b>Top up P4 and P5</b> to 192 per cell", "Their power is only about 21–46% in the lean plan.", "+576 trials per model"],
    ["<b>Price tier</b> as an exploratory moderator", "The 12 scenarios already split into budget / mid / premium (4 each).", "Free"],
    ["Keep unchanged", "The P1–P3 grid, the baseline, the A-A gate, the 11 primary tests and the margins.", "–"],
], [48 * mm, 92 * mm, 34 * mm]))
S.append(P("<b>Publication fit.</b> Realistic first targets: <i>Tourism Management</i>, <i>IJHM</i> or <i>Journal of "
           "Travel Research</i>; present at EMAC, ISMS, AMA or ENTER first. <i>IJRM</i> is a stretch (needs a bigger model and "
           "a small human sample); <i>JMR</i> or <i>Marketing Science Frontiers</i> need frontier models plus a human study "
           "on the same cards. Biggest reviewer risks: small models; identical cards make the tested cue obvious; no human "
           "benchmark. Full notes: docs/RESEARCH_POSITIONING.md.", small))

S.append(P("Troubleshooting", h2))
S.append(table([
    ["You see", "Do this"],
    ["Model Test: \"Not working\"", "Open the Ollama app; press Test again (the first load can time out); check the model was pulled (<font face='DVM'>ollama list</font>)."],
    ["Red \"Apps Script version … expected 5\"", "Paste the new Code.gs, then Deploy → Manage deployments → Edit → New version."],
    ["\"Settings changed\" refusal", "You edited reviews or settings after results exist: use a new experiment_name (e.g. study_v2)."],
    ["Many \"not usable\" replies", "Raise parse_retries in Settings; if one model keeps failing, drop it and note it."],
    ["Laptop slept mid-run", "Press Run again: finished trials are skipped."],
    ["Anything else", "Screenshot the Run log and the Summary and send it to Claude."],
], [50 * mm, 124 * mm]))
S.append(Spacer(1, 3))
S.append(P("Checked on a fresh clone: 142 automated tests pass; every Studio button tested in Chromium at 1366×768 and "
           "1920×1080; Sheet route tested with the real Code.gs; models tested via a stand-in Ollama server (real model "
           "speed must be measured on your laptop, Step 4). Reports: docs/archive/QA_REPORT.md, docs/archive/FINAL_CONFIRMATION.md, "
           "docs/archive/VERIFY_A_stats.md, docs/archive/VERIFY_B_e2e.md.", tiny))


def footer(c, d):
    c.saveState(); c.setFont("DV", 7); c.setFillColor(colors.HexColor("#7b8794"))
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
    c.drawString(18 * mm, 10 * mm, "Review Lab · where to start · run guide")
    c.restoreState()


out = _os.path.join(_REPO, "docs", "Review_Lab_Where_To_Start.pdf")
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
                        title="Review Lab: where to start, and in what order", author="Akshay & Siddhant")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("ok")
