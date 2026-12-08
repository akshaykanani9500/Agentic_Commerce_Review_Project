# Set up Review Lab in VS Code (Windows or Mac)

You only need steps 1–7 once. Each step says what you should see if it worked.
After that, everything happens in the Studio: see [STUDIO_GUIDE.md](STUDIO_GUIDE.md).

## 1. Install the tools

| Tool | Get it | Check it worked (in a terminal) |
|---|---|---|
| Python **3.12 or 3.13** (if python.org offers 3.14 first, pick 3.13 from "all releases") | https://www.python.org/downloads/ (Windows: tick **"Add python.exe to PATH"**) | `python --version` (Mac: `python3 --version`) |
| Git | https://git-scm.com/downloads | `git --version` |
| VS Code | https://code.visualstudio.com | — |
| VS Code extension "Python" (Microsoft) | Extensions panel → search "Python" | — |
| Ollama (runs the open-weight models on your laptop) | https://ollama.com/download | `ollama --version` |

> On Mac, use `python3` wherever this guide says `python` until the virtual environment is active.

## 2. Clone the repo in VS Code

1. Open VS Code and press `Ctrl+Shift+P` (Mac: `Cmd+Shift+P`), then choose **Git: Clone**.
2. Paste `https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git`
3. Pick a folder **outside OneDrive or iCloud** (for example `C:\code` or `~/code`) and click **Open** when
   VS Code asks. Synced folders make `.venv` slow and can break Windows' 260-character path limit.

Or in a terminal:
```bash
git clone https://github.com/akshaykanani9500/Agentic_Commerce_Review_Project.git
cd Agentic_Commerce_Review_Project
code .
```
`code .` works only if VS Code is on your PATH (Windows installer: tick **"Add to PATH"**; Mac: in VS Code press
`Cmd+Shift+P` → **Shell Command: Install 'code' command in PATH**). Otherwise open VS Code and use
**File → Open Folder** and pick the `Agentic_Commerce_Review_Project` folder.

## 3. Create a virtual environment

Open the terminal in VS Code (**Terminal → New Terminal**). It opens in the repo folder.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```
If PowerShell says scripts are disabled, run this once, then activate again:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**Mac / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

✅ The terminal prompt now starts with `(.venv)`.

Then tell VS Code to use it: `Ctrl+Shift+P` → **Python: Select Interpreter** → pick the one with `.venv`.

## 4. Install the packages

```bash
pip install -r review_lab/requirements.txt
```
This takes 1–3 minutes. ✅ It ends with "Successfully installed …".

Only needed for **screenshot mode** (vision models, a robustness check):
```bash
python -m playwright install chromium
```

## 5. Check everything works (no AI model needed)

```bash
python -m review_lab validate
python -m pytest review_lab
python -m review_lab demo
```
✅ `validate` ends with "Validation passed."
✅ pytest ends with "… passed" and no failures. Always run tests as `python -m pytest review_lab`.
✅ `demo` runs the whole pipeline with two no-AI agents and ends with "Demo finished". It took about 20 seconds
on our 2-core test machine; on a slow laptop allow a few minutes (it prints as it goes, so it has not hung).
The two agents are `no-ai-test` (planted preferences, also in the Studio) and `mock` (a random chooser used only
by `demo` and the tests, so `python -m review_lab models` does not list it). Its verdicts say "Pilot" (it is tiny on purpose). The full check that the analysis finds
real effects is the test `test_planted_signs_recovered`, which pytest already ran.

## 6. Pull the three models (once)

Ollama runs as a background app after you install it (Mac: the llama icon in the menu bar; Windows: the tray).
In a terminal:
```bash
ollama pull qwen2.5:3b      # about 1.9 GB (Alibaba)
ollama pull llama3.2:3b     # about 2.0 GB (Meta)
ollama pull gemma3:4b       # about 3.3 GB (Google)
ollama list                 # ✅ shows all three
```
Then check each one answers (with `(.venv)` active):
```bash
python -m review_lab models                               # lists the configs
python -m review_lab hello --model ollama-qwen2.5-3b      # ✅ "parse_ok": true
python -m review_lab hello --model ollama-llama3.2-3b
python -m review_lab hello --model ollama-gemma3-4b
```
The first call loads the model into memory and can take a minute. You can also press **Test** in the Studio.

**Hardware:** all three models are small (under 5B parameters): together about 7 GB of disk, and one at a time
they need about 3–5 GB of free RAM, so an 8 GB laptop works and 16 GB is comfortable. Close heavy apps during long
runs. Speed: about 5–7 s per call on an Apple M2–M4 Pro, about 12 s on a base Apple laptop, about 2 s with an
NVIDIA GPU, and about 40–60 s on a Windows laptop with no GPU (slow but possible: about 2 days per model for the
recommended plan, so split the models across laptops; see [docs/RUN_TIMES.md](docs/RUN_TIMES.md)). Plug in the charger and stop the laptop from sleeping
(Windows: Settings → System → Power → Screen and sleep → Never while plugged in; Mac: System Settings →
Battery → Options → "Prevent automatic sleeping when the display is off"). Each prompt is about 4,200 tokens.

**Write down the exact model versions** for the pre-registration: copy the **ID** column of `ollama list` (the short digest of each model), plus the model names.

## 7. Start the Studio and connect the Sheet

```bash
python -m review_lab studio
```
✅ Your browser opens **http://127.0.0.1:8800**. Then follow [STUDIO_GUIDE.md](STUDIO_GUIDE.md), Part A, to
connect the Google Sheet "Hotel Review - Agentic Commerce" (run `setup()` once, deploy, push the starter data,
sync).

Press `Ctrl+C` in the terminal to stop the Studio. Starting it again continues where you left off.

## 8. The same steps from the terminal (optional)

Everything in the Studio also works on the command line. Give a pilot its own experiment name
(`--experiment study_v1_pilot`, the same folder the Studio uses), otherwise the pilot trials are saved in the main
run's folder and count as already done there:
```bash
python -m review_lab plan --per-cell 20 --experiment study_v1_pilot                         # pilot plan, 20 per condition
python -m review_lab run --models no-ai-test --per-cell 20 --experiment study_v1_pilot      # test agent first (seconds)
python -m review_lab run --models ollama-qwen2.5-3b ollama-llama3.2-3b ollama-gemma3-4b --per-cell 20 --blocks aa_control p1_volume --experiment study_v1_pilot
python -m review_lab export --experiment study_v1_pilot
python -m review_lab analyze --experiment study_v1_pilot                                    # runs/study_v1_pilot/analysis/
python -m review_lab verdicts --experiment study_v1_pilot
```
For the main run, leave out `--experiment` (it uses `experiment_name`, `study_v1`).
If a run stops (laptop sleeps, Ctrl+C), run the same command again: it continues where it stopped.

## 9. Daily workflow

1. Edit scenarios, hotel names, reviews or reviewers in the **Google Sheet**, then press **Sync** in the Studio.
   (Or edit `review_lab/stimuli/` and run `python -m review_lab validate`.)
2. **Change `experiment_name`** in the Settings tab for every new study, so runs never mix.
3. Run, then **Analyse all results**. Copy `runs/` to Google Drive now and then: it is not in Git.
4. Commit code changes with Git (`git add`, `git commit`, `git push`). If you have no push rights to the repo,
   push to your own fork or a branch and open a pull request.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found (Windows) | Reinstall Python and tick "Add to PATH", or use `py` instead of `python` |
| Typing `python` opens the **Microsoft Store** (Windows) | Settings → Apps → Advanced app settings → App execution aliases → turn OFF `python.exe` and `python3.exe`. Or create the venv with `py -3.13 -m venv .venv` |
| `code` not found | VS Code is not on PATH: use File → Open Folder instead (step 2) |
| `No module named review_lab` | Run commands from the repo root folder (the one with `README.md`) |
| `No module named fastapi` | The venv is not active. Activate it (step 3) |
| `ConnectError` / "Connection refused" | Ollama is not running. Open the Ollama app or run `ollama serve` |
| `model "qwen2.5:3b" not found` | `ollama pull qwen2.5:3b` |
| gemma3 4B is slower than the other two or the laptop freezes | gemma3 4B is the largest of the three (about 3.3 GB). Close other apps; run the models one at a time |
| Many parse failures | Set `json_mode: true` in the model YAML (`review_lab/config/models/`), keep `parse_retries: 1` |
| `prompt_maybe_truncated` in the failure table | Keep `num_ctx: 16384` in the model YAML; Ollama's default window is too small |
| Port 8800 or 8765 busy | Another Studio is running. Close it, or `python -m review_lab studio --port 8820 --site-port 8785` |
| Screenshot mode: "Executable doesn't exist" | `python -m playwright install chromium` |
