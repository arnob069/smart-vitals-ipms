# University starter audit — 5 November 2026

Inspected the supplied starter ZIP and separately uploaded `01_first_model.ipynb`.

- ZIP: 40 directory/file entries (including folders), existing repository scaffold, no complete application.
- Dataset `data/demo_vitals.csv`: 1,800 rows from 60 synthetic patient IDs; 10 columns; 1,453 Normal, 137 Warning, 210 Critical; contains missing readings. **Practice only**, not final independently produced data.
- `notebooks/01_first_model.ipynb`: 45 notebook cells, starter exercise containing TODO blanks (`___`) in the model plan, split, baseline, random forest and save steps. No executed cell outputs in the uploaded copy.
- `tests/test_model.py`: two tests checking saved model predictions and missing values, both skip until a model is saved; not evidence of working R3/R9 prior to training.
- `simulator/`, `app/`, `dashboard/` and `src/`: only README outlines; no working implementation; database/auth/alerts unavailable.
- `requirements.txt`: numpy, pandas, scikit-learn, matplotlib, joblib, jupyter, pytest; future API/dashboard packages not yet added.
- Documentation scaffold includes `START_HERE.md`, report outline, data card, test plan, design plan, ADR, progress log and requirements checklist.
- The separate uploaded notebook matches the ZIP notebook (checked by cell count and content structure; original copies preserved).
- NOTE: Lecturer's example baseline/model scores are illustrative; this CSV's 1,453/1,800 Normal proportion is about 80.7%. Compute fresh held-out metrics on student-generated data.

**Status:** repository not yet run on student's PC. No application feature is marked complete.
