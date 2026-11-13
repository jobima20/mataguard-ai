# Validation — Protocol Definitions & Reproduction Guide

## Quick Start

```bash
# From the project root (activate your venv first):
python validation_check/run_all.py
```

Expected wall-clock time: < 5 minutes on a modern CPU.  
Expected output: matches the numbers in `validation_check/final_numbers.md`.

---

## Protocol Definitions

| Abbreviation | Full name | Data | Split method | Seed |
|---|---|---|---|---|
| **RAW_HO** | Naive holdout | 1,014 raw rows (with duplicates) | Stratified 80/20 | `random_state=42` |
| **RAW_SKF** | Naive cross-validation | 1,014 raw rows | 5-fold StratifiedKFold | `random_state=42` |
| **DD_HO** | Leak-free holdout | 452 unique rows (duplicates dropped first) | Stratified 80/20 | `random_state=42` |
| **DD_GKF** | Leak-free cross-validation | 452 unique rows | 5-fold GroupKFold (group = MD5 hash of 6 raw vitals as string) | deterministic (hash) |

**De-duplication:** `df.drop_duplicates()` on all columns before any split (`run_all.py:L~60`).  
**GroupKFold group key:** `hashlib.md5(str(tuple(row)).encode()).hexdigest()` on the 6 raw vitals — ensures no near-duplicate leaks across folds.  
**Scaler:** `StandardScaler` fit exclusively on the training fold(s) in every loop iteration; never fit on test data.

---

## Models Evaluated

| Label | Description |
|---|---|
| **LR — 6 raw vitals** | `LogisticRegression(max_iter=1000, random_state=42)` on Age, SystolicBP, DiastolicBP, BS, BodyTemp, HeartRate |
| **Ensemble — 6 raw vitals** | `VotingClassifier(voting='soft')` of `RandomForestClassifier(n_estimators=100, random_state=42)` + `GradientBoostingClassifier(n_estimators=100, random_state=42)` on 6 raw vitals |
| **Ensemble — 22 features** | Same VotingClassifier on 6 raw vitals + 16 engineered features (including 8 NFHS-5-derived state features assigned at random — see note below) |

---

## Results Table (reproduced by run_all.py)

Copied verbatim from `final_numbers.md`. Run the script to verify these numbers.

| Protocol | Model | n (test) | HR-n | Accuracy [95% CI] | Macro-F1 [95% CI] | HR-Precision [95% CI] | HR-Recall [95% CI] |
|---|---|---|---|---|---|---|---|
| DD_HO | LR — 6 raw | 91 | 23 | 0.582 [0.480, 0.678] | 0.534 [0.440, 0.626] | 0.813 [0.570, 0.934] | 0.565 [0.368, 0.744] |
| DD_HO | Ensemble — 6 raw | 91 | 23 | 0.571 [0.469, 0.668] | 0.539 [0.442, 0.629] | 0.889 [0.672, 0.969] | 0.696 [0.491, 0.844] |
| DD_HO | Ensemble — 22 feat | 91 | 23 | 0.560 [0.458, 0.658] | 0.532 [0.436, 0.618] | 0.889 [0.672, 0.969] | 0.696 [0.491, 0.844] |
| DD_GKF | LR — 6 raw | 452 | — | 0.584 | 0.548 [0.509, 0.593] | 0.672 | 0.643 |
| DD_GKF | Ensemble — 6 raw | 452 | — | 0.686 | 0.617 [0.569, 0.663] | 0.779 | 0.704 |
| DD_GKF | **Ensemble — 22 feat** | 452 | — | 0.704 | **0.633 [0.589, 0.680]** | 0.772 | 0.720 |
| RAW_HO | LR — 6 raw | 203 | 55 | 0.601 [0.532, 0.666] | 0.595 [0.528, 0.660] | 0.710 [0.587, 0.808] | 0.800 [0.676, 0.884] |
| RAW_HO | Ensemble — 6 raw | 203 | 55 | 0.872 [0.819, 0.911] | 0.879 [0.833, 0.921] | 0.963 [0.875, 0.990] | 0.945 [0.851, 0.981] |
| RAW_HO | Ensemble — 22 feat | 203 | 55 | 0.872 [0.819, 0.911] | 0.879 [0.833, 0.921] | 0.963 [0.875, 0.990] | 0.945 [0.851, 0.981] |
| RAW_SKF | LR — 6 raw | 1,014 | — | — | 0.604 [0.575, 0.634] | — | — |
| RAW_SKF | Ensemble — 6 raw | 1,014 | — | 0.864 | 0.868 [0.846, 0.888] | 0.917 | 0.919 |
| RAW_SKF | Ensemble — 22 feat | 1,014 | — | 0.860 | 0.864 [0.843, 0.885] | 0.916 | 0.912 |

---

## Note on State Features

State labels were assigned by `np.random.choice(37_states, size=n)` with `np.random.seed(42)` during data preparation (`notebooks/Week1_DataPrep.ipynb:Cell4:L281–286`). There is no geographic or clinical link between state labels and individual patient rows. All 8 NFHS-5-derived features are therefore noise. See `final_numbers.md §Task5` for permutation-importance details.

---

## Scripts

| File | Purpose |
|---|---|
| `run_all.py` | Main: dataset facts, all protocol × model combinations, tracing, state features |
| `full_analysis.py` | SHAP / permutation importance details |
| `test_protocol.py` | Protocol sanity checks |
| `test_ablation.py` | Ablation study (6 / 14 / 22 features) |
| `test_lr_match.py` | LR baseline matching |
| `find_exact_match.py` | Traces paper numbers to code |
| `safety_scan.py` | Security scan |
| `grep_scrub.py` | Retired-claims grep across all project files |
| `final_numbers.md` | **Canonical numbers** — source of truth |
| `results.md` | Full first-pass validation report |

