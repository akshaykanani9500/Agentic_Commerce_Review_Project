"""Lab run guide for 'How AI Shopping Agents Read Product Reviews'.  Rebuild: python docs/guide_src/build_lab_run_guide.py"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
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

TITLE = "How AI Shopping Agents Read Product Reviews"
INK = colors.HexColor("#1f2933"); ACC = colors.HexColor("#2f5d8a"); LIGHT = colors.HexColor("#eef3f8")
GRID = colors.HexColor("#c5d0db"); BOX = colors.HexColor("#f4f8fc"); WARN = colors.HexColor("#fff6e5")
WARNB = colors.HexColor("#d9a441"); PH = colors.HexColor("#dde8f3"); GREY = colors.HexColor("#52606d")

base = ParagraphStyle("b", fontName="DV", fontSize=8.5, leading=11.3, textColor=INK)
small = ParagraphStyle("s", parent=base, fontSize=7.8, leading=10)
tiny = ParagraphStyle("t", parent=base, fontSize=6.9, leading=8.8, textColor=GREY)
title = ParagraphStyle("ti", parent=base, fontName="DVB", fontSize=16, leading=20, textColor=ACC)
sub = ParagraphStyle("su", parent=base, fontSize=8.4, textColor=GREY)
h2 = ParagraphStyle("h2", parent=base, fontName="DVB", fontSize=11.5, leading=15, textColor=ACC, spaceBefore=6, spaceAfter=3)
h3 = ParagraphStyle("h3", parent=base, fontName="DVB", fontSize=9.2, leading=12, spaceBefore=5, spaceAfter=2)
cell = ParagraphStyle("c", parent=small); cellb = ParagraphStyle("cb", parent=small, fontName="DVB")
M = lambda t: f"<font face='DVM'>{t}</font>"


def P(t, s=base): return Paragraph(t, s)


def table(rows, widths, header=True, band=()):
    data = [[P(c, cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    ts = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3.2), ("RIGHTPADDING", (0, 0), (-1, -1), 3.2),
          ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header: ts.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    for r in band: ts += [("SPAN", (0, r), (-1, r)), ("BACKGROUND", (0, r), (-1, r), PH)]
    t.setStyle(TableStyle(ts)); return t


def box(text, warn=False):
    t = Table([[P(text, base)]], colWidths=[174 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), WARN if warn else BOX),
                           ("BOX", (0, 0), (-1, -1), 0.7, WARNB if warn else ACC),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def numbered(items, start=1):
    rows = [[P(f"<b>{i}</b>", small), P(t, small)] for i, t in enumerate(items, start)]
    t = Table(rows, colWidths=[7 * mm, 167 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 1),
                           ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6)]))
    return t


S = []
# ============================================================== PAGE 1 · the plan
S.append(P(f"{TITLE}: lab run guide", title))
S.append(P("Akshay &amp; Siddhant · Prof. Abhishek Jha · SPJIMR · December 2026 · repo "
           "github.com/akshaykanani9500/Agentic_Commerce_Review_Project · package " + M("review_lab") +
           " · experiment " + M("study_v1"), sub))
S.append(Spacer(1, 5))
S.append(P("What this guide covers", h2))
S.append(P("Everything from an empty laptop to the final results: <b>Part A</b> set up a laptop (page 2) · <b>Part B</b> run "
           "the study in rounds (pages 3–4) · <b>Part C</b> where results are stored, what to back up, what to do when "
           "something stops, and a second laptop (page 5) · <b>Part D</b> later only: bigger models such as ChatGPT, "
           "Gemini or Claude (page 6).", small))
S.append(P("The study in four rounds", h2))
S.append(P("Do the rounds in order and move on only when every check of the round is true. Trials are <b>per model</b>. "
           "The three AI models are small open-weight models run by Ollama on the laptop: <b>qwen2.5 3B</b> (Alibaba), "
           "<b>llama3.2 3B</b> (Meta) and <b>gemma3 4B</b> (Google). Times assume a MacBook Pro (about 5, 5 and 7 seconds "
           "per answer); Round 2 measures your laptop's real speed.", small))
S.append(table([
    ["Round", "What you do", "Models", "Trials / model", "Time (MacBook Pro)", "Move on when"],
    ["<b>0 · Setup + no-AI check</b>", "Install everything, connect the Sheet, run the test agent that has planted "
     "preferences", "no-ai-test", "8,160 (not AI)", "≈1–1.5 h setup, 1 min run", "Summary: \"gate PASSED for 1 of 1\"; planted effects found"],
    ["<b>1 · Smoke test</b> (V1)", "Every primary hypothesis once, 5 trials per condition: is everything connected?",
     "qwen2.5 3B only", "170", "≈15 min", "Almost 0 not usable; all 11 primary tests appear as Pilot"],
    ["<b>2 · Pilot</b> (V2)", "A-A pilot (= timing pilot), then all primary hypotheses with 20 per condition",
     "each model, one run at a time", "20 + 660", "≈1–1.5 h per model", "Under 5% not usable; no option above 60%; speed written down"],
    ["<b>Lock</b>", "Agree the plan with Prof. Jha and pre-register it", "–", "–", "–", "Filed; nobody edits the Sheet after this"],
    ["<b>3 · Main run</b> (V3)", "A-A gate in full, then all primary hypotheses P1–P5", "each model, one at a time",
     "384 + 2,976 = 3,360", "≈16 h for all 3 models", "AA PASS for each model; under 5% not usable; no red warning"],
    ["<b>4 · Secondary</b> (optional)", "S1–S9 and robustness checks", "same as Round 3", "+4,800", "≈23 h for all 3", "Same checks as Round 3"],
], [27, 50, 24, 21, 24, 28]))
S.append(Spacer(1, 5))
S.append(box(
    "<b>Six rules for every step</b><br/>"
    "<b>1. One model per run.</b> Models tab: tick only the model the step names, untick all others (also <i>no-ai-test</i>). "
    "Check the chips under \"Models in this run\" before Run.<br/>"
    "<b>2. Never change Interface or Reasoning</b> (Run tab): always <i>Text / JSON (main)</i> and <i>Low: answer directly (main)</i>.<br/>"
    "<b>3. Pilot size goes in the Run tab box</b> \"Trials per condition\", never in the Sheet. Type it every time.<br/>"
    "<b>4. In the Sheet's Settings tab change only experiment_name</b>, and only in Round 0. Never touch global_seed, prompt_ids, "
    "interface, reasoning_depth, parse_retries, lean_repeats, pilot_per_cell, push_results, sesoi_*, api_token. Leave every "
    "Blocks row enabled.<br/>"
    "<b>5. After every run:</b> Results tab → <i>Pilot data</i> (Rounds 1–2) or <i>Main run</i> (Rounds 3–4) → "
    "<b>Analyse all results</b> → read the Summary first.<br/>"
    "<b>6. If a run stops</b> (Stop button, crash, laptop slept, model crashed): open the Studio, choose the same options again "
    "(<i>What to run</i> and <i>How much</i> go back to <i>This hypothesis</i> and <i>Pilot</i> when the Studio restarts; the ticked model and the sidebar item are kept, so check them) and press <b>Run</b>. The Run tab says "
    "\"X of Y trials already done: press Run to continue where it stopped\". Nothing is lost or sent twice."))
S.append(Spacer(1, 3))
S.append(P("<b>Why this order:</b> no AI before AI (the test agent checks the code in a minute), small before big "
           "(problems show in minutes), pilot before main (pilots are saved apart and never count as results), primary "
           "before secondary (P1–P5 are the paper's claims).", small))

# ============================================================== PAGE 2 · Part A setup
S.append(PageBreak())
S.append(P("Part A · Set up a laptop from zero (about 1–1.5 hours, once per laptop)", h2))
S.append(P("Best: an Apple M-series Mac or a laptop with an NVIDIA graphics card, 8 GB RAM or more (16 GB is comfortable), "
           "about 15 GB free disk, charger in. A Windows laptop without a graphics card works but is slow (about 2 days per "
           "model). Keep the project folder <b>outside OneDrive or iCloud</b>.", small))
S.append(P("A1 · Install four programs", h3))
S.append(table([
    ["Program", "Where", "Check it worked (in a terminal)"],
    ["<b>VS Code</b>", "code.visualstudio.com → Download → install with default options. Windows: tick \"Add to PATH\"",
     "Open VS Code → Terminal → New Terminal"],
    ["<b>Python 3.12 or newer</b>", "python.org/downloads. Windows: tick <b>\"Add python.exe to PATH\"</b> on the first screen",
     M("python --version") + " (Windows: if it opens the Microsoft Store, use " + M("py --version") + "; Mac: " + M("python3 --version") + ")"],
    ["<b>Git</b>", "git-scm.com/downloads (Mac: run " + M("git --version") + " and accept the install offer)", M("git --version")],
    ["<b>Ollama</b>", "ollama.com/download → install → open the Ollama app and leave it running", M("ollama --version")],
], [30, 82, 62]))
S.append(P("A2 · Get the code and install it (in the VS Code terminal)", h3))
S.append(numbered([
    "Go to a folder for code: Windows " + M("mkdir C:\\code; cd C:\\code") + " · Mac " + M("mkdir -p ~/code &amp;&amp; cd ~/code"),
    M("git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git") + " then " +
    M("cd Agentic_Commerce_Review_Project") + ". In VS Code: File → Open Folder → choose this folder.",
    "Make a private Python environment: " + M("python -m venv .venv") + " (Mac: " + M("python3 -m venv .venv") + "), then "
    "activate it: Windows " + M(".venv\\Scripts\\Activate.ps1") + " · Mac " + M("source .venv/bin/activate") +
    ". The prompt now starts with " + M("(.venv)") + ". Windows, if activation is blocked: " +
    M("Set-ExecutionPolicy -Scope CurrentUser RemoteSigned") + " once, then activate again.",
    M("pip install -r review_lab/requirements.txt") + " (2–5 min).",
    M("python -m pytest review_lab -q") + " → <b>all tests pass</b> (about 1 minute). If not, stop and send the last lines.",
    "Download the models (about 7 GB in all; Ollama app open): " + M("ollama pull qwen2.5:3b") + " · " +
    M("ollama pull llama3.2:3b") + " · " + M("ollama pull gemma3:4b") + ". Then " + M("ollama list") +
    ": write the ID column into your lab notebook.",
    "Start the Studio: " + M("python -m review_lab studio") + ". The browser opens http://127.0.0.1:8800 with the title "
    "\"" + TITLE + " · Studio\". Keep this terminal open while you work; Ctrl+C stops it.",
]))
S.append(P("A3 · Connect the Google Sheet (the owner does this once; other laptops only do step 4)", h3))
S.append(numbered([
    "Open the Sheet <b>Hotel Review - Agentic Commerce</b> → <b>Extensions → Apps Script</b>. Delete all of Code.gs, paste "
    "the repo file " + M("review_lab/apps_script/Code.gs") + ", press <b>Save</b>.",
    "Function menu → <b>setup</b> → <b>Run</b> → allow access (Advanced → Go to … → Allow). The Sheet now has 13 tabs and an "
    "<b>api_token</b> in Settings.",
    "<b>Deploy → New deployment → Web app</b>: Execute as <b>Me</b>, access <b>Anyone</b> → Deploy → copy the link ending in "
    + M("/exec") + ". Keep link and token private (only your teammate, never in a group or on GitHub).",
    "Studio → left pill (Data) → paste link and token → <b>Save and test</b> (green \"Apps Script version 6 (current)\") → "
    "owner only: <b>Push starter data to Sheet</b> → <b>Sync from Sheet</b>. The pill turns green: \"Google Sheet · snapshot "
    "……\". Write the snapshot code down.",
    "Models tab → <b>Test</b> on each model → green \"Works\". The first test loads the model (up to a minute); if it fails "
    "once, press Test again.",
]))
S.append(box("<b>Already set up and coming back another day?</b> Open VS Code in the project folder → terminal → activate "
             "the environment (A2 step 3) → open the Ollama app → " + M("python -m review_lab studio") + ". Nothing else."))

# ============================================================== PAGE 3 · Rounds 0–2
S.append(PageBreak())
S.append(P("Part B · Run the study", h2))
S.append(P("In every table: <b>Models</b> = what is ticked on the Models tab; <b>Sidebar</b> = the item clicked on the left; "
           "<b>What to run</b> and <b>How much</b> = the two choices on the Run tab. Interface and Reasoning stay as they are.", small))
S.append(table([
    ["Step", "Models", "Sidebar", "What to run", "How much", "What you should see · pass if"],
    ["Round 0 · No-AI check", "", "", "", "", ""],
    ["0.1 Use a test folder", "–", "–", "–", "–", "Sheet → Settings: " + M("experiment_name") + " = " + M("trial_run") +
     " → Studio: Data pill → <b>Sync from Sheet</b> → header \"experiment: trial_run\""],
    ["0.2 No-AI check", "<b>no-ai-test only</b>", "any", "Everything enabled", "Full plan (OK)",
     "\"8,160 trials × 1 model(s)\", about 1 min. Results → <b>Main run</b> → Analyse. Pass: \"Overall: gate PASSED for 1 of 1 "
     "model(s); primary: 9 supported …\" (P1b, P4b may be Inconclusive). \"Warning: test agent\" lines are correct"],
    ["0.3 Back to the real folder", "–", "–", "–", "–", "Settings: " + M("experiment_name") + " = <b>" + M("study_v1") +
     "</b> → <b>Sync from Sheet</b> → header \"experiment: study_v1\". <b>Do not skip</b>"],
    ["Round 1 · Smoke test (V1)", "", "", "", "", ""],
    ["1.1 All primary, tiny", "<b>qwen2.5 3B only</b>", "any", "All primary blocks", "Pilot · <b>5</b>",
     "\"170 trials × 1 model(s) … study_v1_pilot\", ≈15 min. Results → <b>Pilot data</b> → Analyse. Pass: almost 0 not usable; "
     "AA and all 11 primary tests listed as \"Pilot (descriptive only)\", none \"Not run yet\""],
    ["Round 2 · Pilot (V2) · one model per run", "", "", "", "", ""],
    ["2.1 A-A pilot = timing pilot", "qwen only, then llama only, then gemma only", "<b>AA</b>", "This hypothesis", "Pilot · <b>20</b>",
     "qwen: \"15 of 15 trials (+5 already done earlier, skipped)\"; llama, gemma: \"20 of 20\". <b>Write down the s per call</b> "
     "at the end of each job line. Pass: no option above 60%; not always the same pick"],
    ["2.2 Primary pilot", "one model per run", "any", "All primary blocks", "Pilot · <b>20</b>",
     "qwen: \"495 of 495 (+185 skipped)\"; llama, gemma: \"660 of 660 (+20 skipped)\". Pass: under 5% not usable in every "
     "cell (" + M("1_failure_rates.csv") + " in " + M("runs/study_v1_pilot/analysis/") + "); Figures shows 8 charts"],
], [26, 25, 17, 22, 20, 64], band=(1, 5, 7)))
S.append(Spacer(1, 3))
S.append(P("<b>All pilot results read \"Pilot (descriptive only)\":</b> they prove the plumbing works and never support or reject "
           "a hypothesis. Want each hypothesis on its own in Round 1? Run <i>This hypothesis + Pilot 5</i> for P1a, P2a, P3c, "
           "P3a, P4a, P5a in that order: the same 170 trials, six clicks.", small))
S.append(P("Lock · decide with Prof. Jha, then pre-register (before Round 3)", h3))
S.append(table([
    ["Decide", "Default", "Note"],
    ["Plan size", "Lean: 3,360 trials per model (A-A kept at 384)", "Full size is 6,336 (≈2× the time)"],
    ["Models", "qwen2.5 3B, llama3.2 3B, gemma3 4B", "qwen and llama are the same small models Baig et al. (2026) used; reviewers may ask for bigger ones (Part D)"],
    ["Smallest effect that matters", "±5 pp pooled / ±10 per model; P1a ±2.5 pp; P1b ±0.13; P3a ±0.06 logit", "Settle before Round 3: a later change blocks the main run"],
    ["\"ICC &gt; 0.02 → 300 per cell\" rule", "In the docs, not computed by the code", "<b>Your call:</b> drop it, or define it with Prof. Jha"],
], [38, 70, 66]))
S.append(P("<b>Write down and never change after the lock:</b> snapshot code (top bar), git commit (" +
           M("git rev-parse --short HEAD") + "), " + M("ollama list") + " IDs, the Settings tab, which laptop runs which model. "
           "No Sheet edits, no " + M("git pull") + ", no " + M("ollama pull") + " until the main run is analysed.", small))

# ============================================================== PAGE 4 · Rounds 3–4 + times
S.append(PageBreak())
S.append(P("Round 3 · Main run (V3) and Round 4 · Secondary", h2))
S.append(table([
    ["Step", "Models", "Sidebar", "What to run", "How much", "What you should see · pass if"],
    ["3.1 A-A gate", "<b>one model</b> (qwen first)", "<b>AA</b>", "This hypothesis", "<b>Full plan</b> (OK)",
     "\"384 trials … study_v1\" (≈33 min). Results → <b>Main run</b> → Analyse → AA must read <b>PASS</b> for this model. "
     "FAIL: stop and look at the position shares"],
    ["3.2 All primary", "the same model", "any", "All primary blocks", "<b>Full plan</b> (OK)",
     "\"384 of 3,360 trials already done\" → job line \"2976 of 2976 trials (+384 already done earlier, skipped)\" "
     "(≈4.3 h for qwen; the Rough time shows 4.8 h because it also counts the 384 done trials)"],
    ["3.3 Next models", "llama, then gemma", "", "", "", "Repeat 3.1 and 3.2 for each model (or run them on other laptops, page 5)"],
    ["3.4 Final analysis", "–", "", "", "",
     "Results → <b>Main run</b> → Analyse → <b>Download results (.xlsx)</b>. Pass: Summary counts 3 models; AA PASS for each; "
     "under 5% not usable; no red \"Check before trusting these results\""],
    ["4.1 Secondary (optional)", "one model per run", "any", "Everything enabled", "Full plan",
     "\"3,360 of 8,160 already done\" → 4,800 new trials. Primary results stay the same; S1–S9 and R1–R3 get verdicts"],
], [24, 25, 17, 22, 20, 66]))
S.append(P("How long each hypothesis takes", h3))
S.append(P("<i>This hypothesis</i> also runs the A-A control (5, 20 or 384 trials; skipped if already done). Partners come "
           "free: P1a gives P1b, P2a gives P2b, and so on. Hours = trials × seconds per call × 1.03. The columns use the "
           "<b>new</b> trials when you run the rows in this order.", small))
S.append(table([
    ["Sidebar item", "Smoke (5)", "Pilot (20)", "Main: new trials", "qwen 5 s", "llama 5 s", "gemma 7 s", "3 models (Mac Pro)", "3 models, base laptop (12 s)"],
    ["AA gate", "5", "20", "384", "33 min", "33 min", "46 min", "1.9 h", "4.0 h"],
    ["P1a + P1b volume", "20", "80", "288", "25 min", "25 min", "35 min", "1.4 h", "3.0 h"],
    ["P2a + P2b valence", "25", "100", "384", "33 min", "33 min", "46 min", "1.9 h", "4.0 h"],
    ["P3c 5★ from 10 reviews", "25", "100", "384", "33 min", "33 min", "46 min", "1.9 h", "4.0 h"],
    ["P3a + P3b together", "100", "400", "1,344", "1.9 h", "1.9 h", "2.7 h", "6.5 h", "13.8 h"],
    ["P4a + P4b composite", "20", "80", "288", "25 min", "25 min", "35 min", "1.4 h", "3.0 h"],
    ["P5a + P5b consistency", "20", "80", "288", "25 min", "25 min", "35 min", "1.4 h", "3.0 h"],
    ["<b>All primary blocks</b>", "<b>170</b>", "<b>680</b>", "<b>3,360</b>", "<b>4.8 h</b>", "<b>4.8 h</b>", "<b>6.7 h</b>", "<b>16 h</b>", "<b>35 h</b>"],
    ["Each S1–S9 (secondary)", "15–35", "60–140", "192–576 (S8 1,152)", "16–49 min", "16–49 min", "23–69 min", "1–2.8 h", "2–5.9 h"],
    ["<b>Everything enabled</b>", "415", "1,660", "+4,800", "6.9 h", "6.9 h", "9.6 h", "23 h", "49 h"],
], [33, 14, 15, 24, 16, 16, 16, 19, 21]))
S.append(P("Other laptops, per model for all primary blocks: NVIDIA graphics card about 2 h; Windows without a graphics card "
           "about 2 days (so give each model its own laptop). Full size (not lean) is about 1.9× these times. All numbers "
           "are estimates until Round 2: hours per model for the main run ≈ the s per call you wrote down.", tiny))
S.append(P("How to read the results", h3))
S.append(table([
    ["Where", "What it tells you"],
    ["<b>Summary</b> (start here)", "Top line: gate passed for how many models; primary hypotheses supported / not supported / "
     "inconclusive. One row per hypothesis; the <b>last column, Conclusion</b>, gives the answer in one sentence"],
    ["<b>Verdicts</b>", "Exact numbers per hypothesis and model: estimate, 95% interval, q value, verdict, conclusion"],
    ["<b>Results</b> · <b>Runs</b>", "One row per trial in plain words (condition, chosen hotel, the model's reason) · one row per run"],
    ["Verdict words", "<b>Effect</b> = supported (if the direction matches) · <b>No meaningful effect</b> = a real null · "
     "<b>Inconclusive</b> = need more trials · <b>Real but negligible</b> = tiny effect · <b>Pilot</b> = too few trials"],
], [34, 140]))

# ============================================================== PAGE 5 · Part C storage, stops, second laptop
S.append(PageBreak())
S.append(P("Part C · Where everything is stored, what to back up, and what to do when something stops", h2))
S.append(table([
    ["What", "Where (inside the project folder)", "Back it up?"],
    ["Every answer of every model (the raw data)", M("runs/study_v1/raw/&lt;model&gt;__text__low.jsonl") + " (one file per model)",
     "<b>Yes, after every run</b> (zip to Google Drive). This is the only thing that cannot be recreated"],
    ["The plan and the frozen data snapshot", M("runs/study_v1/plan.jsonl") + ", " + M("runs/_db/"), "Yes, once after the lock"],
    ["Tables for analysis", M("runs/study_v1/export/") + " (trials.csv, long.csv, provenance.csv)", "No: rebuilt by Analyse"],
    ["Verdicts, summary, figures", M("runs/study_v1/analysis/") + " (00_summary.csv, verdicts.csv, figures)", "Keep the final one"],
    ["The Excel workbook", "Results → <b>Download results (.xlsx)</b> (also " + M("runs/study_v1/analysis/results_workbook.xlsx") + ")",
     "Yes: send this to Prof. Jha"],
    ["Pilots", M("runs/study_v1_pilot/") + " (same layout); older pilots in " + M("runs/_old_pilots/"), "Optional"],
    ["Google Sheet", "Summary, Verdicts, Results, Runs tabs (filled automatically)", "Google keeps it; File → Make a copy after the main run"],
], [42, 82, 50]))
S.append(Spacer(1, 2))
S.append(P("<b>Lab notebook (write these down):</b> date, laptop, model, step, snapshot code, git commit, s per call, "
           "trials done, anything unusual. The Runs tab records most of it automatically.", small))
S.append(P("If something stops or goes wrong", h3))
S.append(table([
    ["You see", "Do this"],
    ["Run stopped, Studio crashed, laptop slept or restarted", "Activate the environment, open Ollama, start the Studio, choose the same "
     "model, sidebar, <i>What to run</i> and <i>How much</i>, press <b>Run</b>: it continues where it stopped"],
    ["\"Stopped after 5 failed calls in a row … Ollama stopped answering\"", "Open or restart the Ollama app, press <b>Test</b> on the model, press Run again. Nothing is lost"],
    ["Model Test: \"Not working\"", "Press Test again (first load can time out); " + M("ollama list") + " must show the model"],
    ["Red \"Apps Script version …, but this repo expects version 6\"", "Paste the new Code.gs → Deploy → Manage deployments → Edit → New version"],
    ["\"The reviews, scenarios, blocks or settings changed since …\" refusal", "Someone edited the Sheet after results exist: undo the edit (and Sync), or decide on a new experiment_name"],
    ["Rows missing in the Sheet", "Results tab → <b>Send pending rows to the Sheet</b> (the laptop always keeps every result)"],
    ["Many \"not usable\" answers", "Note the model; above 5% after the pilot, discuss before the main run"],
    ["Red \"Check before trusting these results\"", "Laptops used different code, data or model versions: compare snapshot codes and commits"],
], [55, 119]))
S.append(P("Keep the laptop awake: <b>Windows</b> Settings → System → Power → Screen and sleep → when plugged in: Never; "
           "lid close → Do nothing; Windows Update → Pause updates for a week. <b>Mac</b> lid open; Battery → Options → "
           "\"Prevent automatic sleeping on power adapter\" (or " + M("caffeinate -dims") + " in a second terminal).", small))
S.append(P("A second laptop (only if one laptop is too slow)", h3))
S.append(P("On a Mac one laptop is usually enough (about 16 h for all three models). Use a second laptop when the hours from "
           "Round 2 do not fit your time, or when the laptops are Windows without a graphics card (then one model per laptop).", small))
S.append(numbered([
    "Part A steps A1–A2 on laptop B, but pull <b>only B's model</b>. Make B use the same code: on A " + M("git rev-parse --short HEAD") +
    ", on B " + M("git checkout &lt;that code&gt;") + ".",
    "A3 step 4 only: paste <b>the same link and token</b>, Save and test, <b>Sync from Sheet</b>. The snapshot code must equal A's. "
    "Never run setup(), never deploy again, never press Push starter data on B.",
    "On B: Round 2 (2.1, 2.2) and Round 3 (3.1, 3.2) for B's model only. Never run the same model on two laptops.",
    "When B has finished: zip " + M("runs/study_v1/raw/&lt;B's model&gt;__text__low.jsonl") + " → copy to laptop A's " +
    M("runs/study_v1/raw/") + " → on A: Results → Main run → Analyse. No red warning should appear.",
]))

# ============================================================== PAGE 6 · Part D future
S.append(PageBreak())
S.append(P("Part D · Later only: running the same study on ChatGPT, Gemini or Claude", h2))
S.append(box("Nothing to do now. Keep this for when the small-model results are in and Prof. Jha agrees a bigger-model "
             "round is worth it (perhaps 1–2 months from now). Details: " + M("docs/FUTURE_BIGGER_MODELS.md") + "."))
S.append(Spacer(1, 3))
S.append(P("Will the current setup work?", h3))
S.append(P("Mostly yes. The code already talks to OpenAI (ChatGPT models) and Gemini through their OpenAI-compatible APIs and "
           "to Claude through Anthropic's own API. A bigger model is added as one more model file in " +
           M("review_lab/config/models/") + " (provider, model name, and the name of the API key, which goes in a private " +
           M(".env") + " file, never in the Sheet). The plan, the review pages, the Sheet, resume and the analysis stay the "
           "same. What changes is cost, speed limits and a few settings.", small))
S.append(P("What has to be tuned, and why", h3))
S.append(table([
    ["Setting", "Small models now", "With ChatGPT / Gemini / Claude"],
    ["Model version", "Fixed by the " + M("ollama list") + " ID", "Use a dated (pinned) model name, so the model cannot change mid-study; log it"],
    ["Temperature", "1.0", "Keep 1.0 where allowed; some reasoning models fix it, so note any difference"],
    ["Seed", "Sent, so runs repeat", "Not every provider honours seeds: repeat runs vary more (fine with enough trials)"],
    ["Thinking / reasoning", "Low (direct answer)", "Keep it low or off for the main arm; extra thinking costs tokens and time"],
    ["Context window (num_ctx)", "16,384, set by us", "Not needed: these models take far longer prompts"],
    ["Answer format", "JSON, retried if broken", "Same JSON; can switch on the provider's JSON or structured-output mode"],
    ["Speed and limits", "One laptop, 5–7 s per call", "About 1–3 s per call, but each account has requests-per-minute limits. The runner "
     "makes one call at a time, so limits are rarely hit; after 5 failed calls in a row it stops, and Run resumes"],
    ["Cost", "Free (your electricity)", "Pay per token (see below). A batch API is about half price but needs a code change"],
    ["Data use", "Nothing leaves the laptop", "Check the provider's data settings; our prompts hold only fictional hotels"],
], [30, 45, 99]))
S.append(P("Rough cost (look up current prices before deciding)", h3))
S.append(P("Each call sends about 4,300 tokens and gets about 80–150 back. With about 3% retries, the lean primary plan (3,360 trials) is about "
           "<b>15 million input tokens and 0.3–0.5 million output tokens per model</b>; everything enabled (8,160 trials) "
           "is about 36 million input and 0.7–1.3 million output. Cost per model = input tokens × input price + output "
           "tokens × output price (prices are quoted per million tokens). A pilot of 680 calls costs about a fifth of the "
           "lean plan.", small))
S.append(P("How it would fit the study", h3))
S.append(numbered([
    "Treat the bigger models as a <b>new round</b> with its own pre-registration (for example " + M("experiment_name = study_v2") +
    "), or as an added model in " + M("study_v1") + " with a written deviation note. Same snapshot, prompts and plan.",
    "Run in the same order: Test → smoke test → A-A pilot → primary pilot → lock → main run, one model per run.",
    "Report small versus big models side by side: does the effect of rating, volume or consistency grow, shrink or flip "
    "with model size? That answers the reviewer question \"small models are not what people use\".",
    "Optional extra: the screenshot (vision) arm, where the model sees the page as an image like a person would.",
]))
S.append(Spacer(1, 6))
S.append(P("Checked on 8 Dec 2026 on a fresh copy of the repo (all automated tests pass; Studio, Sheet route, resume and "
           "laptop merge tested with stand-in models). Real model speed and error rates can only be measured on your laptop "
           "in Rounds 1–2. More detail: docs/STEP_SETTINGS.md, docs/RUN_TIMES.md, docs/SEQUENCE_AND_SECOND_LAPTOP.md.", tiny))


def footer(c, d):
    c.saveState(); c.setFont("DV", 7); c.setFillColor(colors.HexColor("#7b8794"))
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
    c.drawString(18 * mm, 10 * mm, f"{TITLE} · lab run guide")
    c.restoreState()


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
out = os.environ.get("RUN_GUIDE_OUT", os.path.join(ROOT, "docs", "Review_Lab_Run_Guide.pdf"))
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=13 * mm, bottomMargin=15 * mm,
                        title=f"{TITLE}: lab run guide", author="Akshay & Siddhant")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
