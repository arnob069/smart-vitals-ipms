# Smart Vitals — Day 1 (Windows, 2 hours)

**Goal:** install an isolated Python environment, run the lecturer starter's practice-data check, read the assessed requirements, and review the design-plan draft. *This is NOT a completed application.*

## A. Install software (time budget: 45 minutes)

1. Install Python **3.11 or 3.12** from https://www.python.org/downloads/ (enable the `Add Python to PATH` option when available). If Python is already installed, check its version before changing it.
2. Install Visual Studio Code from https://code.visualstudio.com/.
3. Install the **Python** and **Jupyter** extensions from Microsoft in VS Code.
4. Unzip `SmartVitals_Day1_Starter.zip` into `Documents` or your chosen coursework folder. Open **the inner `smart-vitals-ipms` folder** in VS Code using File → Open Folder. Do not open a random directory.

## B. Prepare the environment (time budget: 25 minutes)

Open VS Code → **Terminal → New Terminal**, make sure the terminal current directory is `smart-vitals-ipms` and enter one command at a time:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `py -3.12` is not available, and `py -3.11 --version` works, replace it with `py -3.11`. If `py` does not exist, use an installed Python version: `python -m venv .venv`. You do not need to activate the environment because the following commands call its Python executable directly.

## C. Verify (time budget: 30 minutes)

Run:

```powershell
.\.venv\Scripts\python.exe scripts\day1_check.py
.\.venv\Scripts\python.exe -m pytest -q
```

**Expected:** preflight ends with `DAY 1 PREFLIGHT: PASS`. The newly supplied two foundation tests pass. **Two tests inherited from the lecturer may show SKIPPED** until you train and save your first model. Record your real output, not an assumed result.

If Jupyter/VS Code prompts to select a notebook kernel, choose the `.venv` Python interpreter. Do not overwrite the original notebook today.

## D. Understand and review (time budget: 20 minutes)

- Open `START_HERE.md`, `docs/requirements-checklist.md`, `docs/21-day-roadmap.md`.
- Open `docs/architecture.png`, then `docs/design-plan-draft.md`; check that you can explain each box and your planned tradeoffs.
- Add your name and ID **only in the university form you will submit**, and do not submit the draft without reviewing it. Ask the tutor how much AI-assisted code is allowed and how to disclose it.
- Record your outcomes in `docs/progress-log.md` as **tested on your machine** only after you run the commands.

## If something fails

Send ChatGPT **the exact PowerShell error text or a screenshot** and say `ERROR Day 1`. Do not change multiple things at once.

## What to send after Day 1

The final line from `scripts/day1_check.py`, the pytest summary (`2 passed, 2 skipped`, or the actual output), and whether you could open the design draft. Then we can begin Day 2: patient profiles and risk categories.
