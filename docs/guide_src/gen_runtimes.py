import json, sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
from review_lab import sheetdb
from review_lab.studio import engine
from review_lab.design import load_config, scale_repeats, expected_trials_per_cell, enabled_blocks
stim = engine.load_stim(); full = load_config(); lean = scale_repeats(full, 2)
H = {h['hypothesis_id']: h for h in sheetdb.HYPOTHESES}
def cells(cfg, blocks):
    return [(b['name'], c, expected_trials_per_cell(cfg, stim, b, c)) for b in enabled_blocks(cfg) if b['name'] in blocks for c in b['cells']]
def tot(cfg, blocks, n=None): return sum(min(k, n) if n else k for _, _, k in cells(cfg, blocks))
MODES = [('smoke', 'Smoke test (Pilot, 5 per condition)', full, 5), ('pilot', 'Pilot (20 per condition)', full, 20),
         ('lean', 'Lean full plan (the Studio\'s *Full plan* with `lean_repeats` = 2, the default)', lean, None),
         ('full', 'Full size (`lean_repeats` empty)', full, None)]
ORDER = [('A-A gate', ['AA']), ('P1 volume', ['P1a', 'P1b']), ('P2 valence', ['P2a', 'P2b']), ('P3c market arm', ['P3c']),
         ('P3a/P3b matched arm', ['P3a', 'P3b']), ('P4 composite', ['P4a', 'P4b']), ('P5 consistency', ['P5a', 'P5b']),
         ('S1', ['S1']), ('S2', ['S2']), ('S3', ['S3']), ('S4', ['S4']), ('S5', ['S5']), ('S6', ['S6']), ('S7', ['S7']), ('S8', ['S8']), ('S9', ['S9']),
         ('RR', ['RR']), ('XR', ['XR']), ('R1', ['R1']), ('R2', ['R2']), ('R3', ['R3'])]
SPC = [2, 5, 5, 7, 12]
def hours(sec):
    if sec < 90: return f"{max(1, round(sec))} s"
    if sec < 5400: return f"{round(sec/60)} min"
    return f"{sec/3600:.{1 if sec < 36000 else 0}f} h"
L = []
w = L.append
w("# Run times per hypothesis (input for the run guide)\n")
w("Worked out on 8 Dec 2026 from the real planner (`engine.blocks_for`, `design.expected_trials_per_cell`,")
w("`design.scale_repeats`), the same code the Studio's Run tab uses. Script: `python docs/guide_src/gen_runtimes.py`")
w("(in the repo). All numbers are **trials per model**. A trial is one AI call, plus about 3% parse retries.\n")
w("**Times** = trials × seconds per call × 1.03, which is the same formula as the Run tab's *Rough time*. The Run tab")
w("matched these trial counts and times for every sidebar item (Pilot 5, Pilot 20 and Full plan, with one model and")
w("with three models ticked: 168 checks, 0 differences). Seconds per call are **not measured on your laptop**:")
w("2 s = a 3–4B model on an NVIDIA laptop GPU; 5 s = qwen2.5 3B, 5 s = llama3.2 3B and 7 s = gemma3 4B on an Apple")
w("M2–M4 Pro; 12 s = a base laptop (Apple M1/M2/M3 base, 16 GB); a Windows laptop with no GPU is about 40–60 s. These are\nestimates for prompts of about 4,200 tokens, not measurements: use the s per call from your own timing pilot.\n")
w("## How *This hypothesis* works\n")
w("- *This hypothesis* runs the hypothesis's own block, **plus the A-A control** (`aa_control`), plus any block its")
w("  analysis needs (P3a/P3b also run `p1_volume`; S8 runs `p1_volume`, `p2_valence` and `p5_variance`; RR runs")
w("  `p1_volume` and `p3_matched`; XR and R2 run `p2_valence`).")
w("- The A-A control adds **5 trials** (Pilot 5), **20** (Pilot 20) or **384** (Full plan, lean or full size: the A-A gate")
w("  is never shrunk). **A-A trials already done are skipped**: the job line then says \"(+N already done earlier,")
w("  skipped)\". The same goes for every other block that was already run in the same experiment, so the column")
w("  *new in this order* below is what a run really costs when the items are run in the order of the table.")
w("- Hypotheses in the same block are **one run**: running P1a also produces P1b, P2a gives P2b, P3a gives P3b, P4a gives")
w("  P4b, P5a gives P5b. RR and XR re-analyse primary blocks: after the primary run they cost nothing new.")
w("- Pilots go to `runs/study_v1_pilot/`, the Full plan to `runs/study_v1/`; skipping works within each folder only.")
w("- *Rough time* in the Run tab does **not** subtract trials already done; the resume line under it")
w("  (\"X of Y trials already done\") and the time left in the job line do.\n")
w("## 1. Conditions and trials per model, in the recommended run order\n")
w("| # | Sidebar item(s) | Own block | Also runs | Conditions (own / in the run) | Smoke 5 | Pilot 20 | Lean full | Full size | New in this order (lean) |")
w("|---|---|---|---|---|---|---|---|---|---|")
done = set(); rows = []
for i, (name, ids) in enumerate(ORDER, 1):
    h = H[ids[0]]; bl = engine.blocks_for(h, full); own = [h['block']]
    extra = [b for b in bl if b not in ('aa_control', h['block'])]
    new = tot(lean, [b for b in bl if b not in done]); done |= set(bl)
    vals = [tot(c, bl, n) for _, _, c, n in MODES]; rows.append((name, ids, vals, new))
    also = 'A-A' + (' + ' + ', '.join(f'`{e}`' for e in extra) if extra else '') if h['block'] != 'aa_control' else '–'
    w(f"| {i} | **{' / '.join(ids)}** | `{h['block']}` | {also} | {len(cells(full, own))} / {len(cells(full, bl))} | "
      + " | ".join(f"{v:,}" for v in vals) + f" | {new:,} |")
P = list(engine.PRIMARY_BLOCKS); ALL = [b['name'] for b in enabled_blocks(full)]
for lab, bl in (('*All primary blocks*', P), ('*Everything enabled*', ALL)):
    w(f"| | {lab} | | | – / {len(cells(full, bl))} | " + " | ".join(f"{tot(c, bl, n):,}" for _, _, c, n in MODES) + " | |")
w("")
w("The A-A share in each row: 5 / 20 / 384 / 384 (all rows except AA itself, which is only A-A). Items 1–7 in this order")
w(f"add up to {tot(lean, P):,} lean trials, the same as *All primary blocks*. S1–S9 and R1–R3 then add "
  f"{tot(lean, ALL) - tot(lean, P):,} (lean), so *Everything enabled* is {tot(lean, ALL):,}.\n")
w("Same-block groups: AA alone; **P1a + P1b**; **P2a + P2b** (+ RR, XR, R2 reuse it); **P3a + P3b** (`p3_matched`, + RR);")
w("**P3c** alone (`p3_market`); **P4a + P4b**; **P5a + P5b**; S1–S9, R1, R2, R3 each alone (S8 reuses P1, P2, P5 as its hotel")
w("comparison).\n")
for key, title, cfg, n in MODES:
    w(f"## {2 + [m[0] for m in MODES].index(key)}. Time per model and for 3 models: {title}\n")
    w("Rows = *This hypothesis* on a fresh experiment (A-A included). Last columns: three models one after another on one laptop.\n")
    w("| Sidebar item(s) | Trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro (5 + 5 + 7 s) | 3 models at 12 s |")
    w("|---|---|---|---|---|---|---|---|---|")
    extra_rows = [(r[0], r[1], r[2][[m[0] for m in MODES].index(key)]) for r in rows]
    extra_rows += [('All primary', ['*All primary blocks*'], tot(cfg, P, n)), ('Everything', ['*Everything enabled*'], tot(cfg, ALL, n))]
    for name, ids, t in extra_rows:
        w(f"| {' / '.join(f'**{x}**' if not x.startswith('*') else x for x in ids)} | {t:,} | " + " | ".join(hours(t * s * 1.03) for s in SPC)
          + f" | {hours(t * 17 * 1.03)} | {hours(t * 36 * 1.03)} |")
    w("")
w("## 6. The recommended sequence in numbers (per model)\n")
seq = [("Smoke test: *All primary blocks*, Pilot 5", tot(full, P, 5)),
       ("A-A pilot: *AA*, *This hypothesis*, Pilot 20 (the 5 smoke A-A trials are skipped)", 20 - 5),
       ("Primary pilot: *All primary blocks*, Pilot 20 (smoke and A-A pilot trials skipped)", tot(full, P, 20) - tot(full, P, 5) - 15),
       ("Main run, step 1: *AA*, *This hypothesis*, Full plan", 384),
       ("Main run, step 2: *All primary blocks*, Full plan (384 A-A skipped)", tot(lean, P) - 384),
       ("Secondary: *Everything enabled*, Full plan (primary skipped)", tot(lean, ALL) - tot(lean, P))]
w("| Step | New trials | 2 s (NVIDIA GPU) | qwen 5 s | llama 5 s | gemma 7 s | 12 s (base laptop) | 3 models, Apple Pro |")
w("|---|---|---|---|---|---|---|---|")
for lab, t in seq:
    w(f"| {lab} | {t:,} | " + " | ".join(hours(t * s * 1.03) for s in SPC) + f" | {hours(t * 17 * 1.03)} |")
t = sum(x for _, x in seq[:5])
w(f"| **Pilots + main run (no secondary)** | **{t:,}** | " + " | ".join(hours(t * s * 1.03) for s in SPC) + f" | **{hours(t * 17 * 1.03)}** |")
w("")
w("The smoke test runs on one model only (qwen2.5 3B, see STEP_SETTINGS.md), so its 3-model column is only for comparison.")
w(f"For the other two models nothing is skipped in the pilots: the A-A pilot is 20 new trials and the primary pilot {tot(full, P, 20) - 20:,}.\n")
w("The *Rough time* the Run tab shows before step 2 is for 3,360 trials (it does not subtract the 384 A-A trials already")
w("done), so it is about 13% higher than the real time (4.8 h instead of 4.3 h at 5 s); the time left in the job line is right once the run starts.")
open(os.path.join(ROOT, 'docs', 'RUN_TIMES.md'), 'w').write("\n".join(L) + "\n")
print("\n".join(L)[:6000])
