"""Review Lab: Step-by-step run guide (max 5 pages). Rebuild: python3 build_run_guide.py"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", FD + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVM", FD + "DejaVuSansMono.ttf"))
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

INK = colors.HexColor("#1f2933"); ACC = colors.HexColor("#2f5d8a"); LIGHT = colors.HexColor("#eef3f8")
GRID = colors.HexColor("#c5d0db"); BOX = colors.HexColor("#f4f8fc"); WARN = colors.HexColor("#fff6e5")
WARNB = colors.HexColor("#d9a441"); PH = colors.HexColor("#dde8f3")

base = ParagraphStyle("b", fontName="DV", fontSize=8.6, leading=11.4, textColor=INK)
small = ParagraphStyle("s", parent=base, fontSize=7.8, leading=10)
tiny = ParagraphStyle("t", parent=base, fontSize=6.9, leading=8.8, textColor=colors.HexColor("#52606d"))
title = ParagraphStyle("ti", parent=base, fontName="DVB", fontSize=16, leading=20, textColor=ACC)
sub = ParagraphStyle("su", parent=base, fontSize=8.4, textColor=colors.HexColor("#52606d"))
h2 = ParagraphStyle("h2", parent=base, fontName="DVB", fontSize=11.5, leading=15, textColor=ACC, spaceBefore=7, spaceAfter=3)
h3 = ParagraphStyle("h3", parent=base, fontName="DVB", fontSize=9.2, leading=12, spaceBefore=5, spaceAfter=2)
cell = ParagraphStyle("c", parent=small); cellb = ParagraphStyle("cb", parent=small, fontName="DVB")
M = lambda t: f"<font face='DVM'>{t}</font>"


def P(t, s=base): return Paragraph(t, s)


def table(rows, widths, header=True, band=(), zebra=False):
    data = [[P(c, cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    ts = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3.2), ("RIGHTPADDING", (0, 0), (-1, -1), 3.2),
          ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header: ts.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    for r in band:
        ts += [("SPAN", (0, r), (-1, r)), ("BACKGROUND", (0, r), (-1, r), PH)]
    t.setStyle(TableStyle(ts)); return t


def box(text, warn=False):
    t = Table([[P(text, base)]], colWidths=[174 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), WARN if warn else BOX),
                           ("BOX", (0, 0), (-1, -1), 0.7, WARNB if warn else ACC),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def numbered(items, style=small):
    rows = [[P(f"<b>{i}</b>", style), P(t, style)] for i, t in enumerate(items, 1)]
    t = Table(rows, colWidths=[6 * mm, 168 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 1),
                           ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    return t


S = []
# ---------------------------------------------------------------- PAGE 1: overview
S.append(P("Review Lab: step-by-step run guide", title))
S.append(P("How AI booking agents read review volume, rating and consistency (hotel rooms) · Akshay &amp; Siddhant · "
           "Prof. Abhishek Jha · SPJIMR · December 2026 · repo github.com/akshaykanani9500/Agentic_Commerce_Review_Project", sub))
S.append(Spacer(1, 5))
S.append(P("The plan in one table: four rounds", h2))
S.append(P("Do the rounds in order. Move to the next round only when every exit check of the current round is true. "
           "Trials and time are <b>per model</b>; time assumes a MacBook Pro (qwen 12 s, llama 13.5 s, gemma 20 s per "
           "answer). Your own laptop's speed is measured in Round 2.", small))
S.append(table([
    ["Round", "What you do", "Models", "Trials / model", "Time", "Move on when"],
    ["<b>0 · Setup + no-AI check</b>", "Install, connect the Sheet, run the test agent that has planted preferences",
     "no-ai-test", "8,160 (not AI)", "≈1 h setup + 1 min", "Summary: \"gate PASSED for 1 of 1\", planted effects found"],
    ["<b>1 · Smoke test</b> (V1)", "Every primary hypothesis once, 5 trials per condition: is everything connected?",
     "qwen2.5 3B only", "170", "≈35 min", "0 (or almost 0) not usable; all 11 primary tests appear as Pilot"],
    ["<b>2 · Pilot</b> (V2)", "A-A pilot (also the timing pilot), then all primary hypotheses with 20 per condition",
     "each model, one run at a time", "20 + 660 = 680", "≈2.3–4 h per model", "Under 5% not usable; no option above 60%; speed known; laptops decided"],
    ["<b>Lock</b>", "Agree the plan with Prof. Jha and pre-register it (page 3)", "–", "–", "–", "Filed; nobody edits the Sheet after this"],
    ["<b>3 · Main run</b> (V3)", "A-A gate in full, then all primary hypotheses P1–P5 (lean plan)",
     "each model, one at a time or one per laptop", "384 + 2,976 = 3,360", "≈44 h for 3 models on 1 laptop", "AA PASS for each model; under 5% not usable; no red warning"],
    ["<b>4 · Secondary</b> (optional)", "S1–S9 and robustness checks", "same as Round 3", "+4,800", "≈62 h for 3 models", "Same checks as Round 3"],
], [26, 52, 25, 20, 23, 28]))
S.append(Spacer(1, 6))
S.append(box(
    "<b>Six rules that apply to every step</b><br/>"
    "<b>1. One model per run.</b> On the Models tab tick only the model the step names and untick every other, including "
    "<i>no-ai-test</i>. Check the chips under \"Models in this run\" before pressing Run.<br/>"
    "<b>2. Leave Interface and Reasoning alone</b> (Run tab): always <i>Text / JSON (main)</i> and <i>Low: answer directly (main)</i>.<br/>"
    "<b>3. Pilot size goes in the Run tab box</b> \"Trials per condition\", never in the Sheet. The box remembers the last "
    "value, so type it each time.<br/>"
    "<b>4. In the Sheet's Settings tab you change only experiment_name</b>, and only in Round 0. Never touch global_seed, "
    "prompt_ids, interface, reasoning_depth, parse_retries, lean_repeats, pilot_per_cell, push_results, sesoi_*, api_token. "
    "Leave every row of the Blocks tab enabled.<br/>"
    "<b>5. After every run:</b> Results tab → <i>Pilot data</i> (Rounds 1–2) or <i>Main run</i> (Rounds 3–4) → "
    "<b>Analyse all results</b>. Read the Summary first.<br/>"
    "<b>6. If a run stops</b> (Stop button, crash, laptop slept, model crashed): open the Studio, tick the same model, "
    "choose the same <i>What to run</i> and <i>How much</i> again (they reset when the Studio reopens) and press <b>Run</b>. The Run tab says \"X of Y trials already done: press Run to continue where it stopped\". Finished "
    "trials are skipped and nothing is sent to the Sheet twice."))
S.append(Spacer(1, 4))
S.append(P("<b>Why this order:</b> no AI before AI (the test agent checks the code for free), small model before big "
           "(qwen 7B shows problems in minutes), pilot before main (pilots are saved in their own folder "
           f"{M('runs/study_v1_pilot')} and never count as results), primary before secondary (P1–P5 are the paper's "
           "claims).", small))

# ---------------------------------------------------------------- PAGE 2: Round 0
S.append(PageBreak())
S.append(P("Round 0 · Setup and the no-AI check (main laptop, once)", h2))
S.append(P("Use a Mac (M-series) or a laptop with an NVIDIA graphics card, 16 GB RAM or more, plugged in. A Windows laptop "
           "without a graphics card is too slow (weeks). Keep the project folder outside OneDrive or iCloud.", small))
S.append(P("Step 0.1 · Install and get the code (≈20 min)", h3))
S.append(numbered([
    "Install <b>Python 3.12 or newer</b> (Windows: tick \"Add python.exe to PATH\"), <b>Git</b>, <b>VS Code</b> and "
    "<b>Ollama</b> (ollama.com/download). Windows: if " + M("python") + " opens the Microsoft Store, type " + M("py") + " instead.",
    "Open a terminal in your code folder (Windows " + M("C:\\code") + ", Mac " + M("~/code") + ") and run:<br/>" +
    M("git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git") + "<br/>" +
    M("cd Agentic_Commerce_Review_Project") + "<br/>" +
    M("python -m venv .venv") + "<br/>" +
    M(".venv\\Scripts\\Activate.ps1") + " &nbsp;(Mac: " + M("source .venv/bin/activate") + ") → the prompt shows " + M("(.venv)") + "<br/>" +
    M("pip install -r review_lab/requirements.txt") + "<br/>" +
    M("python -m pytest review_lab -q") + " &nbsp;→ <b>all tests pass</b> (152 passed).",
    "Download the models (≈18 GB, keep the Ollama app open): " + M("ollama pull qwen2.5:3b") + ", " +
    M("ollama pull llama3.2:3b") + ", " + M("ollama pull gemma3:4b") + ". Run " + M("ollama list") +
    " and save the ID column for the pre-registration.",
]))
S.append(P("Step 0.2 · Connect the Google Sheet (≈15 min, only the owner, only once)", h3))
S.append(numbered([
    "Open the Sheet <b>Hotel Review - Agentic Commerce</b> → <b>Extensions → Apps Script</b>. Delete everything in Code.gs, "
    "paste the repo file " + M("review_lab/apps_script/Code.gs") + ", press <b>Save</b>.",
    "In the function menu choose <b>setup</b> → <b>Run</b> → allow access (Advanced → Go to … → Allow). The Sheet gets "
    "13 tabs and an <b>api_token</b> in the Settings tab.",
    "<b>Deploy → New deployment → Web app</b>: Execute as <b>Me</b>, Who has access <b>Anyone</b> → Deploy → copy the link "
    "ending in " + M("/exec") + ". Keep the link and token private.",
    "Start the Studio: " + M("python -m review_lab studio") + " → the browser opens http://127.0.0.1:8800. Click the left "
    "pill (Data) → paste link and token → <b>Save and test</b> (green \"Apps Script version 5 (current)\") → <b>Push "
    "starter data to Sheet</b> → <b>Sync from Sheet</b>. The pill turns green: \"Google Sheet · snapshot ……\".",
    "<b>Models</b> tab → press <b>Test</b> on each model → green \"Works\". The first test loads the model (up to a "
    "minute); if it fails once, press Test again.",
]))
S.append(P("Step 0.3 · No-AI pipeline check (≈1 minute)", h3))
S.append(table([
    ["Setting", "What to do"],
    ["Sheet → Settings", f"{M('experiment_name')} = {M('trial_run')} → Studio: Data pill → <b>Sync from Sheet</b> (header shows \"experiment: trial_run\")"],
    ["Models", "tick <b>no-ai-test only</b>; untick qwen, llama, gemma"],
    ["Run tab", "What to run: <b>Everything enabled</b> · How much: <b>Full plan</b> (press OK on the pop-up) → <b>Run</b>"],
    ["Expect", "\"This run: 8,160 trials × 1 model(s)\" → job line \"finished · all enabled blocks · model no-ai-test · 8160 of 8160 trials\""],
    ["Results", "<b>Main run</b> → <b>Analyse all results</b> → Summary"],
    ["Pass if", "Top line \"Overall: gate PASSED for 1 of 1 model(s); primary: 9 supported …\" (P1b, P4b may say Inconclusive). "
     "Every hypothesis line after AA ends \"Warning: test agent, not a real model\": that is correct."],
    ["Then (do not skip)", f"Settings: {M('experiment_name')} back to <b>{M('study_v1')}</b> → <b>Sync from Sheet</b> → header shows \"experiment: study_v1\". "
     "Otherwise every later run goes to the wrong folder."],
], [30, 144]))
S.append(Spacer(1, 4))
S.append(box("<b>If anything in Round 0 fails</b>, stop there. Take a screenshot of the message and the Run log; do not "
             "start Round 1 until the no-AI check passes.", warn=True))

# ---------------------------------------------------------------- PAGE 3: Rounds 1, 2, lock
S.append(PageBreak())
S.append(P("Rounds 1 and 2 · Smoke test and pilot (checks, never conclusions)", h2))
S.append(P("All pilot results say <b>Pilot (descriptive only)</b>. They prove the plumbing works; they never support or "
           "reject a hypothesis. In the Results tab always choose <b>Pilot data</b> before <b>Analyse all results</b>.", small))
S.append(table([
    ["Step", "Models ticked", "Sidebar", "What to run", "How much", "Expect · pass if"],
    ["Round 1 · Smoke test (V1)", "", "", "", "", ""],
    ["1.1 All primary, tiny", "<b>qwen2.5 3B only</b>", "any", "All primary blocks", "Pilot · <b>5</b>",
     "\"170 trials × 1 model(s) … study_v1_pilot\", ≈35 min. Pass: almost 0 not usable; Pilot Summary lists AA and all 11 "
     "primary tests (none \"Not run yet\")"],
    ["Round 2 · Pilot (V2) · one model per run, on the laptop that will run it", "", "", "", "", ""],
    ["2.1 A-A pilot = timing pilot", "qwen only, then llama only, then gemma only", "<b>AA</b>", "This hypothesis",
     "Pilot · <b>20</b> (type it again)", "qwen: \"15 of 15 trials (+5 already done earlier, skipped)\"; llama, gemma: \"20 of 20\". "
     "Write down the <b>s per call</b> at the end of each job line. Pass: no option above 60%; the model does not always "
     "pick the same one"],
    ["2.2 Primary pilot", "one model per run", "any", "All primary blocks", "Pilot · <b>20</b>",
     "qwen: \"495 of 495 trials (+185 already done earlier, skipped)\"; llama, gemma: \"660 of 660 trials (+20 …)\". "
     f"Pass: under 5% not usable in every cell ({M('1_failure_rates.csv')} in {M('runs/study_v1_pilot/analysis')}); "
     "Figures show 8 charts"],
], [27, 26, 16, 23, 22, 60], band=(1, 3)))
S.append(Spacer(1, 3))
S.append(P("<b>Want to see each hypothesis on its own in Round 1?</b> Instead of 1.1, run <i>This hypothesis + Pilot 5</i> "
           "for P1a, P2a, P3c, P3a, P4a, P5a in that order (each also covers its partner P1b, P2b, P3b, P4b, P5b). It "
           "is the same 170 trials, just six clicks.", small))
S.append(P("Do you need a second laptop? (decide after step 2.1)", h3))
S.append(P("For the main run, <b>hours per model ≈ the s per call</b> you wrote down (3,360 trials × 1.03 ÷ 3,600 ≈ 0.96). "
           "Add the three numbers. If the total is more than the time the laptop can run before your deadline "
           "(about 40–48 h, i.e. two nights and a day), add a laptop and give <b>gemma3 4B</b> (the slowest) its own. "
           "Example: 12 + 13.5 + 20 s → about 44 h on one laptop, or 25 h + 19 h on two. Setup for laptop B: page 5.", small))
S.append(P("Lock · decide with Prof. Jha, then pre-register (before Round 3)", h2))
S.append(table([
    ["Decide", "Our default", "Note"],
    ["Plan size", "Lean: 3,360 trials per model (A-A kept at 384)", "Full size is 6,336 (≈2× the time)"],
    ["Models", "qwen2.5 3B, llama3.2 3B, gemma3 4B", "The PDF said 6; reviewers may ask for one bigger model"],
    ["Smallest effect that matters", "±5 pp pooled / ±10 per model; P1a ±2.5 pp; P1b ±0.13; P3a ±0.06 logit",
     "Must be settled before Round 3: changing them later blocks the main run"],
    ["Rule \"ICC &gt; 0.02 → 300 per cell\"", "In the docs, but not computed by the code", "<b>Your decision:</b> drop it, or define it with Prof. Jha"],
    ["num_ctx (model files)", "16384", "8192 only if the pilot's largest first-attempt input_tokens is under about 7,500"],
], [38, 70, 66]))
S.append(Spacer(1, 3))
S.append(P("<b>Write down and never change after the lock:</b> the snapshot code (top bar), the git commit "
           f"({M('git rev-parse --short HEAD')}), the {M('ollama list')} IDs, the Settings tab, and which laptop runs which "
           "model. No Sheet edits, no " + M("git pull") + " and no " + M("ollama pull") + " until the main run is merged.", small))

# ---------------------------------------------------------------- PAGE 4: Round 3, 4, times, reading
S.append(PageBreak())
S.append(P("Round 3 · Main run (V3) · and Round 4 · Secondary", h2))
S.append(table([
    ["Step", "Models ticked", "Sidebar", "What to run", "How much", "Expect · pass if"],
    ["3.1 A-A gate", "<b>one model</b> (qwen first)", "<b>AA</b>", "This hypothesis", "<b>Full plan</b> (OK)",
     "\"384 trials … study_v1\". Results → <b>Main run</b> → Analyse → AA must read <b>PASS</b> for this model. FAIL: stop and tell us"],
    ["3.2 All primary", "the same model", "any", "All primary blocks", "<b>Full plan</b> (OK)",
     "\"384 of 3,360 trials already done\" → job line \"2976 of 2976 trials (+384 already done earlier, skipped)\". "
     "≈10 h for qwen at 12 s (the Rough time, 12 h, also counts the 384 done)"],
    ["3.3 Next models", "llama, then gemma (or each on its own laptop)", "", "", "", "Repeat 3.1 and 3.2 for each model"],
    ["3.4 Final analysis", "–", "", "", "",
     "Main laptop: copy laptop B's raw file in (page 5) → Results → Main run → Analyse. Pass: Summary counts 3 models; "
     "AA PASS each; under 5% not usable; no red \"Check before trusting these results\""],
    ["4.1 Secondary (optional)", "one model per run", "any", "Everything enabled", "Full plan",
     "\"3,360 of 8,160 trials already done\" → 4,800 new trials. Primary results do not change; S1–S9 and R1–R3 get verdicts"],
], [23, 28, 16, 23, 21, 63]))
S.append(P("How long each hypothesis takes (trials and hours per model)", h3))
S.append(P("Running one hypothesis with <i>This hypothesis</i> also runs the A-A control (5, 20 or 384 trials; skipped if "
           "already done). Partners come free: P1a gives P1b, P2a gives P2b, and so on. Hours = trials × s per call × 1.03.", small))
S.append(table([
    ["Sidebar item", "Smoke (5)", "Pilot (20)", "Main lean, alone", "New if run in this order", "qwen<br/>12 s", "llama<br/>13.5 s", "gemma<br/>20 s", "3 models"],
    ["AA gate", "5", "20", "384", "384", "1.3 h", "1.5 h", "2.2 h", "5.0 h"],
    ["P1a + P1b volume", "20", "80", "672", "288", "1.0 h", "1.1 h", "1.6 h", "3.7 h"],
    ["P2a + P2b valence", "25", "100", "768", "384", "1.3 h", "1.5 h", "2.2 h", "5.0 h"],
    ["P3c 5★ from 10 reviews", "25", "100", "768", "384", "1.3 h", "1.5 h", "2.2 h", "5.0 h"],
    ["P3a + P3b together", "100", "400", "2,016", "1,344", "4.6 h", "5.2 h", "7.7 h", "17.5 h"],
    ["P4a + P4b composite", "20", "80", "672", "288", "1.0 h", "1.1 h", "1.6 h", "3.7 h"],
    ["P5a + P5b consistency", "20", "80", "672", "288", "1.0 h", "1.1 h", "1.6 h", "3.7 h"],
    ["<b>All primary blocks</b>", "<b>170</b>", "<b>680</b>", "<b>3,360</b>", "<b>3,360</b>", "<b>11.5 h</b>", "<b>13 h</b>", "<b>19 h</b>", "<b>44 h</b>"],
    ["Each S1–S9 (secondary; S8 is bigger)", "15–35 (S8: 110)", "60–140 (S8: 440)", "576–960 (S8: 2,496)", "192–576 (S8: 1,152)", "0.7–2 h", "0.7–2.2 h", "1.1–3.3 h", "2.5–7.5 h"],
    ["<b>Everything enabled</b>", "415", "1,660", "8,160", "+4,800", "16.5 h", "18.5 h", "27.5 h", "62 h"],
], [34, 15, 15, 18, 26, 16, 17, 16, 17]))
S.append(P("\"New if run in this order\" counts only trials not already done; the hour columns use it. Full size (not lean): "
           "about 1.8× these hours. A base laptop at 30 s per answer: about 2.5× the qwen column per model.", tiny))
S.append(P("How to read the results (Results tab, then the Sheet or the Excel file)", h3))
S.append(table([
    ["Where", "What it tells you"],
    ["<b>Summary</b> (start here)", "Top line: gate passed for how many models, how many primary hypotheses are supported / "
     "not supported / inconclusive. One row per hypothesis; <b>last column Conclusion</b> = the answer in one sentence"],
    ["<b>Verdicts</b>", "Exact numbers per hypothesis and model: estimate, 95% interval, q value, verdict, conclusion"],
    ["<b>Results</b> · <b>Runs</b>", "One row per trial in plain words (condition, chosen hotel, the model's reason) · one row per run"],
    ["<b>Download results (.xlsx)</b>", "One Excel file with README, Summary, Verdicts, Results, Runs. Figures: Results → Figures"],
    ["Verdict words", "<b>Effect</b> = supported (if the direction matches) · <b>No meaningful effect</b> = a real null · "
     "<b>Inconclusive</b> = need more trials · <b>Real but negligible</b> = tiny effect · <b>Pilot</b> = too few trials"],
], [36, 138]))

# ---------------------------------------------------------------- PAGE 5: second laptop + troubleshooting
S.append(PageBreak())
S.append(P("Setting up a second laptop (laptop B)", h2))
S.append(P("Laptop B runs <b>one model</b> (best: gemma3 4B) in the same experiment. Laptop A keeps the Sheet and does the "
           "final analysis. Tested: two laptops merged give exactly the same tables and figures as one laptop.", small))
S.append(numbered([
    "<b>Install</b> Python 3.12+, Git, VS Code and Ollama, as in step 0.1.",
    "<b>Clone and use the same code as laptop A:</b> " + M("git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git") +
    ", " + M("cd Agentic_Commerce_Review_Project") + ". On A run " + M("git rev-parse --short HEAD") + "; on B run " +
    M("git checkout &lt;that code&gt;") + ". Both must show the same code.",
    "<b>venv and packages:</b> " + M("python -m venv .venv") + " → activate (" + M(".venv\\Scripts\\Activate.ps1") + " or " +
    M("source .venv/bin/activate") + ") → " + M("pip install -r review_lab/requirements.txt") + " → " +
    M("python -m pytest review_lab -q") + " (all pass).",
    "<b>Pull only B's model:</b> " + M("ollama pull gemma3:4b") + " → " + M("ollama list") + " (save the ID).",
    "<b>Connect to the same Sheet:</b> " + M("python -m review_lab studio") + " → Data pill → paste <b>the same link and api_token</b> "
    "as laptop A → <b>Save and test</b> (green version 5) → <b>Sync from Sheet</b>. <b>The snapshot code in the top bar must "
    "be identical to laptop A's.</b> Never run setup(), never deploy again, never press Push starter data on B.",
    "<b>Sleep off, charger in</b> (see below). <b>Models</b> tab: Test gemma, tick <b>only gemma</b>.",
    "<b>Round 2 on B:</b> step 2.1 (A-A pilot, 20) and 2.2 (primary pilot, 20) for gemma (laptop A skips gemma in Round 2). <b>Round 3 on B:</b> steps 3.1 and 3.2.",
    "<b>Copy back when B has finished:</b> the file " + M("runs/study_v1/raw/ollama-gemma3-4b__text__low.jsonl") +
    " (zip it; about 5 MB) by USB or Google Drive.",
    "<b>On laptop A:</b> unzip it into A's " + M("runs/study_v1/raw/") + " folder, next to A's own files → Results → "
    "<b>Main run</b> → <b>Analyse all results</b>. No red warning should appear.",
]))
S.append(Spacer(1, 3))
S.append(box(
    "<b>Never</b> run the same model on two laptops (same file name, duplicate trials). <b>Never</b> mix routes: every laptop "
    "Syncs from the same Google Sheet (an Excel-file upload gives a different snapshot code). Pilots stay on each laptop; only "
    f"{M('runs/study_v1/raw/')} goes back to A. Copy a raw file only after that laptop has stopped or finished.", warn=True))
S.append(P("Keep the laptop awake during long runs", h3))
S.append(P("<b>Windows:</b> Settings → System → Power &amp; battery → Screen and sleep → when plugged in: <i>Never</i>; Control "
           "Panel → Power Options → \"Choose what closing the lid does\" → <i>Do nothing</i> (plugged in); Settings → Windows "
           "Update → <i>Pause updates</i> for a week. <b>Mac:</b> keep the lid open; System Settings → Battery → Options → "
           "\"Prevent automatic sleeping on power adapter when the display is off\" (or run " + M("caffeinate -dims") +
           " in a second Terminal window).", small))
S.append(P("Troubleshooting", h3))
S.append(table([
    ["You see", "Do this"],
    ["Run stopped, crashed, laptop slept", "Open the Studio, same model, same <i>What to run</i> and <i>How much</i>, press <b>Run</b>: it continues where it stopped"],
    ["\"Stopped after 5 failed calls in a row … Ollama stopped answering\"", "Open the Ollama app (or restart it), press Test on the model, then Run again. Nothing is lost"],
    ["Model Test says \"Not working\"", "Press Test again (first load can time out); check " + M("ollama list") + " shows the model"],
    ["Red \"Apps Script version 4, but this repo expects version 5\"", "Paste the new Code.gs → Deploy → Manage deployments → Edit → New version"],
    ["Run refused: \"… settings changed since 'study_v1' started …\"", "Someone edited the Sheet (Settings, Blocks or data) after results exist. Undo the edit and Sync (the snapshot code returns), or ask before using a new experiment_name"],
    ["Rows missing in the Sheet", "Results tab → <b>Send pending rows to the Sheet</b> (results are always safe on the laptop)"],
    ["Red \"Check before trusting these results\"", "Laptops used different code, data or model versions: compare snapshot codes and commits"],
    ["Many \"not usable\" answers", "Note which model; if over 5% after the pilot, tell us before the main run"],
], [52, 122]))
S.append(Spacer(1, 4))
S.append(P("Checked on 5 Dec 2026 on fresh copies of the repo: 152 automated tests pass; every Studio button clicked at "
           "1366×768; Sheet recording tested end to end (every trial reaches the Results tab exactly once, also after the "
           "Sheet goes offline); resume tested after Stop, a Studio crash and a model crash; two-laptop merge tested (laptop B's rows reach the Sheet once). Real model "
           "speed can only be measured on your laptop (Round 2). Details: docs/STEP_SETTINGS.md, docs/RUN_TIMES.md, "
           "docs/SEQUENCE_AND_SECOND_LAPTOP.md.", tiny))


def footer(c, d):
    c.saveState(); c.setFont("DV", 7); c.setFillColor(colors.HexColor("#7b8794"))
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page} of 5")
    c.drawString(18 * mm, 10 * mm, "Review Lab · step-by-step run guide")
    c.restoreState()


here = os.path.dirname(os.path.abspath(__file__))
out = os.environ.get("RUN_GUIDE_OUT", "/home/claude/agentic_commerce_review_project/docs/Review_Lab_Run_Guide.pdf")
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=13 * mm, bottomMargin=15 * mm,
                        title="Review Lab: step-by-step run guide", author="Akshay & Siddhant")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
