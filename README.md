# MataGuard AI — Maternal Health Risk Assessment

> **Decision-support prototype only. Not a diagnostic tool. Always refer to a qualified clinician.**

A Flask progressive-web-app that accepts six clinical vitals (Age, Systolic BP, Diastolic BP, Blood Sugar, Body Temperature, Heart Rate) and returns a three-class maternal risk assessment (low / mid / high). Built on a soft-voting ensemble (Random Forest + Gradient Boosting) trained on the UCI Maternal Health Risk dataset.

**Data credit:** Ahmed, M. (2020). *Maternal Health Risk* [Dataset]. UCI Machine Learning Repository. <https://doi.org/10.24432/C5DP5D> (CC BY 4.0)

---

## Stack

| Component | Version |
|---|---|
| Python | 3.13 |
| Flask | 2.3.3 |
| Flask-Session | 0.5.0 |
| Flask-CORS | 4.0.0 |
| scikit-learn | 1.3.2 (VotingClassifier — RF + GB) |
| joblib | 1.3.2 |
| numpy | 1.24.3 |
| pandas | 2.1.3 |
| Werkzeug | 2.3.7 |

Model persistence: `joblib`. The app loads `models/final_ensemble_model.pkl` at startup; if that file is absent, it falls back silently to a rule-based heuristic (`src/predict.py:L25–34`).

---

## How to Install and Run

```bash
# 1. Clone the repo
git clone <repo-url>
cd mataguard

# 2. Create and activate a virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy the environment template and set a real SECRET_KEY
cp .env.example .env
# Edit .env — set SECRET_KEY to a random string of ≥ 32 characters

# 5. Train the model (produces models/ensemble_model.pkl)
# See validation_check/README.md for the exact commands.

# 6. Start the app
python app/app.py
# Visit http://localhost:5000
```

---

## Features (verified by code grep)

| Feature | Status | Evidence |
|---|---|---|
| Progressive Web App / offline via Service Worker | ✅ YES | `app/static/sw.js:1` |
| Automated test suite | ✅ YES | `tests/` — 35 test functions; run with `pytest tests/` |
| Pinned requirements | ✅ YES | `requirements.txt` uses `==` for all packages |
| Session-capped history (last 10 assessments) | ✅ YES | `app/app.py:L100–102` |
| SHAP feature importances in API response | ⚠️ PARTIAL | Pre-computed importances returned; runtime SHAP not called (`src/predict.py:L162–167`) |
| CSRF protection | ⚠️ PARTIAL | WTF_CSRF_ENABLED=False in test config (`tests/test_api.py:L16`); no Flask-WTF in app |
| Rate limiting | ❌ NO | Config key present in `.env` only; no limiter in app code |
| Model card | ❌ NO | — |

---

## Reproduce the Validation

```bash
python validation_check/run_all.py
```

See `validation_check/README.md` for protocol definitions (RAW_HO / DD_HO / DD_GKF), seeds, and expected output.

---

## Validation

### De-duplication finding

The UCI dataset as downloaded contains **1,014 rows; 562 (55.4%) are exact duplicates** of another row, leaving **452 unique rows**. Class distribution on unique rows: low-risk 234, high-risk 112, mid-risk 106 (`validation_check/run_all.py` — `raw.duplicated().sum()`).

### Naive vs Leak-Free Results

`DD` = de-duplicated 452 rows (leak-free). `RAW` = original 1,014 rows (naive).  
`HO` = stratified 80/20 holdout (random_state=42). `GKF` = 5-fold GroupKFold (group = hash of 6 raw vitals).  
95% CI: Wilson for proportions; 1,000-resample bootstrap for macro-F1.

| Protocol | Model | n (test) | HR-n | Accuracy [95% CI] | Macro-F1 [95% CI] | HR-Precision [95% CI] | HR-Recall [95% CI] |
|---|---|---|---|---|---|---|---|
| **DD_HO** (leak-free holdout) | LR — 6 raw vitals | 91 | 23 | 0.582 [0.480, 0.678] | 0.534 [0.440, 0.626] | 0.813 [0.570, 0.934] | 0.565 [0.368, 0.744] |
| **DD_HO** (leak-free holdout) | Ensemble — 6 raw vitals | 91 | 23 | 0.571 [0.469, 0.668] | 0.539 [0.442, 0.629] | 0.889 [0.672, 0.969] | 0.696 [0.491, 0.844] |
| **DD_HO** (leak-free holdout) | Ensemble — 22 features | 91 | 23 | 0.560 [0.458, 0.658] | 0.532 [0.436, 0.618] | 0.889 [0.672, 0.969] | 0.696 [0.491, 0.844] |
| **DD_GKF** (leak-free CV) | LR — 6 raw vitals | 452 | — | 0.584 | 0.548 [0.509, 0.593] | 0.672 | 0.643 |
| **DD_GKF** (leak-free CV) | Ensemble — 6 raw vitals | 452 | — | 0.686 | 0.617 [0.569, 0.663] | 0.779 | 0.704 |
| **DD_GKF** (leak-free CV) | **Ensemble — 22 features** | 452 | — | 0.704 | **0.633 [0.589, 0.680]** | 0.772 | 0.720 |
| RAW_HO (naive holdout) | LR — 6 raw vitals | 203 | 55 | 0.601 [0.532, 0.666] | 0.595 [0.528, 0.660] | 0.710 [0.587, 0.808] | 0.800 [0.676, 0.884] |
| RAW_HO (naive holdout) | Ensemble — 6 raw vitals | 203 | 55 | 0.872 [0.819, 0.911] | 0.879 [0.833, 0.921] | 0.963 [0.875, 0.990] | 0.945 [0.851, 0.981] |
| RAW_HO (naive holdout) | Ensemble — 22 features | 203 | 55 | 0.872 [0.819, 0.911] | 0.879 [0.833, 0.921] | 0.963 [0.875, 0.990] | 0.945 [0.851, 0.981] |
| RAW_SKF (naive CV) | LR — 6 raw vitals | 1,014 | — | — | 0.604 [0.575, 0.634] | — | — |
| RAW_SKF (naive CV) | Ensemble — 6 raw vitals | 1,014 | — | 0.864 | 0.868 [0.846, 0.888] | 0.917 | 0.919 |
| RAW_SKF (naive CV) | Ensemble — 22 features | 1,014 | — | 0.860 | 0.864 [0.843, 0.885] | 0.916 | 0.912 |

Source: `validation_check/final_numbers.md` — `validation_check/run_all.py`

**Résumé-safe numbers (leak-free only):**
1. Ensemble macro-F1 = **0.633** [95% CI: 0.589, 0.680] — DD_GKF, n = 452
2. Ensemble high-risk recall = **0.696** [95% CI: 0.491, 0.844] — DD_HO, n = 91 / 23 HR
3. Ensemble high-risk precision = **0.889** [95% CI: 0.672, 0.969] — DD_HO, n = 91 / 23 HR
4. Ensemble beats LR by **+8.5 macro-F1 points** — DD_GKF, n = 452

### State-Feature Finding

The UCI dataset has no state column. During data preparation (`notebooks/Week1_DataPrep.ipynb:Cell4:L281–286`), Indian state labels were assigned by `np.random.choice(37_states, size=n)` — a uniform random draw with no geographic or clinical link to individual records. The 8 NFHS-5-derived state features (Healthcare_Access_Score, Infrastructure_Score, Regional_Risk, etc.) therefore carry no real signal: permutation importance across all 8 features ranges from −0.026 to +0.003 F1-macro (20 repeats on the ensemble; `validation_check/full_analysis.py`), and adding the 22-feature set vs the 6-raw-vitals set produces no meaningful improvement on clean data (DD_GKF macro-F1: 0.633 vs 0.617). Most NFHS features have *negative* permutation importance. The app's assessment form includes a State field (`app/templates/assessment.html:34`), but the backend ignores it: `src/predict.py:L104` defaults all users to `'Unknown'`, which maps to identical constant NFHS values for every prediction. **Conclusion: state features are noise and are not used as model input at inference time.**

---

## Audit Note

Earlier figures circulating in drafts (accuracy 83.7%, high-risk recall 94.5%, CV F1-macro 0.8209, 0.908, 90.8%) were computed on the raw 1,014-row dataset without de-duplication, which causes 79% of test rows to have an identical twin in training (data leakage). **These figures are retired.** The leak-free numbers in the table above supersede them. All details in `validation_check/results.md` and `validation_check/final_numbers.md`.

---

## Known Limitations

1. **452 unique training rows** — small dataset; confidence intervals are wide (high-risk holdout n = 23).
2. **Single-source data** — UCI Maternal Health Risk dataset originates from Bangladesh; generalisability to other populations is unknown.
3. **NFHS-5 state features are noise** — randomly assigned during training, identical constants at inference; they add no individual information.
4. **No external validation cohort** — the model has not been tested on data from any clinical site.
5. **Calibration unchecked** — predicted probabilities have not been calibrated against observed outcomes.
6. **Decision-support only** — not approved for clinical diagnosis or autonomous decision-making. All assessments must be reviewed by a qualified healthcare professional.

