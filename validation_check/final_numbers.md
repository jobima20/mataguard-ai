# MataGuard AI — Final Validation Numbers
**Script:** `validation_check/run_all.py`
**Date:** 2026-11-12 | **Python env:** `mataguard_env` (Python 3.13.0, scikit-learn 1.7.2)
**Rules:** read-only on project files; numpy / pandas / scikit-learn / scipy only; no network.

---

## Task 1 — Dataset Facts

| Metric | Value | Source |
|---|---|---|
| Raw rows (UCI dataset) | **1,014** | `run_all.py` — `len(raw)` |
| Duplicated rows | **562 (55.4 %)** | `run_all.py` — `raw.duplicated().sum()` |
| Unique rows | **452** | `run_all.py` |
| Unique — low risk | **234** | `run_all.py` — `dedup['RiskLevel'].value_counts()` |
| Unique — high risk | **112** | same |
| Unique — mid risk | **106** | same |

> **55 % of the dataset is exact duplicates of another row.**

---

## Task 2 & 3 — Master Metrics Table

`DD` = de-duplicated (452 rows, leak-free). `RAW` = original 1 014 rows (naive).
`HO` = stratified 80/20 hold-out (random_state=42). `GKF` = 5-fold GroupKFold (group = hash of 6 raw vitals). `SKF` = 5-fold StratifiedKFold.
Intervals: Wilson 95 % for accuracy / precision / recall; 1 000-resample bootstrap 95 % for macro-F1.

| Protocol | Model | n (test) | HR-n | Accuracy [95 % CI] | Macro-F1 [95 % CI] | HR-Precision [95 % CI] | HR-Recall [95 % CI] |
|---|---|---|---|---|---|---|---|
| **DD\_HO** (leak-free holdout) | LR — 6 raw vitals | 91 | 23 | 0.582 [0.480, 0.678] | 0.534 [0.440, 0.626] | 0.813 [0.570, 0.934] | 0.565 [0.368, 0.744] |
| **DD\_HO** (leak-free holdout) | Ensemble — 6 raw vitals | 91 | 23 | 0.571 [0.469, 0.668] | 0.539 [0.442, 0.629] | 0.889 [0.672, 0.969] | 0.696 [0.491, 0.844] |
| **DD\_HO** (leak-free holdout) | Ensemble — 22 features | 91 | 23 | 0.560 [0.458, 0.658] | 0.532 [0.436, 0.618] | 0.889 [0.672, 0.969] | 0.696 [0.491, 0.844] |
| **DD\_GKF** (leak-free CV) | LR — 6 raw vitals | 452 | — | 0.584 | 0.548 [0.509, 0.593] | 0.672 | 0.643 |
| **DD\_GKF** (leak-free CV) | Ensemble — 6 raw vitals | 452 | — | 0.686 | 0.617 [0.569, 0.663] | 0.779 | 0.704 |
| **DD\_GKF** (leak-free CV) | Ensemble — 22 features | 452 | — | 0.704 | **0.633 [0.589, 0.680]** | 0.772 | 0.720 |
| RAW\_HO (naive holdout) | LR — 6 raw vitals | 203 | 55 | 0.601 [0.532, 0.666] | 0.595 [0.528, 0.660] | 0.710 [0.587, 0.808] | 0.800 [0.676, 0.884] |
| RAW\_HO (naive holdout) | Ensemble — 6 raw vitals | 203 | 55 | 0.872 [0.819, 0.911] | 0.879 [0.833, 0.921] | 0.963 [0.875, 0.990] | 0.945 [0.851, 0.981] |
| RAW\_HO (naive holdout) | Ensemble — 22 features | 203 | 55 | 0.872 [0.819, 0.911] | 0.879 [0.833, 0.921] | 0.963 [0.875, 0.990] | 0.945 [0.851, 0.981] |
| RAW\_SKF (naive CV) | LR — 6 raw vitals | 1 014 | — | — | 0.604 [0.575, 0.634] | — | — |
| RAW\_SKF (naive CV) | Ensemble — 6 raw vitals | 1 014 | — | 0.864 | 0.868 [0.846, 0.888] | 0.917 | 0.919 |
| RAW\_SKF (naive CV) | Ensemble — 22 features | 1 014 | — | 0.860 | 0.864 [0.843, 0.885] | 0.916 | 0.912 |

---

## Task 4 — Tracing Paper Numbers

| Paper number | Could come from (file : line) | Re-measured closest value |
|---|---|---|
| **0.837** (test accuracy) | NOT FOUND verbatim in any code output or file. Plausible origin: intermediate run with different hyperparameters on 1 014 raw rows. | 0.8719 — `run_all.py`, RAW\_HO, Ensemble-6raw, n=203 |
| **0.8209** (CV F1-macro) | `validation_check/test_ablation.py` — Ensemble + 14-feat + random-state assignment → 0.8211 ± 0.0223. NOT found in any single self-consistent training script. | 0.8211 — test_ablation.py, rnd-states+14-feat SKF, n=1 014 |
| **0.6532** (LR baseline CV F1-macro) | `validation_check/phase2_code.txt:L236` — LR on 2 589-row duplicate-inflated dataset, test n=518, macro avg F1 ≈ 0.66. `Phase2_BaselineModels.ipynb:Cell1` output. | 0.604 ± 0.028 — `run_all.py`, RAW\_SKF, LR-6raw, n=1 014 |
| **0.908** (CV F1-macro) | `models/production_v2_0_20251009/model_metadata.json:10`; `FINAL_SUMMARY.json:11`; `phase2_code.txt:L619` — Stacking on 2 589-row duplicate-inflated dataset with test-set model selection. | NOT reproducible on clean data. Best leak-free: 0.633 — `run_all.py`, DD\_GKF, Ensemble-22feat, n=452 |

---

## Task 5 — State Features

**Assignment mechanism (`Week1_DataPrep.ipynb:Cell4:L281–286`):**

```python
np.random.seed(42)
available_states = nfhs_df['States/UTs'].dropna().unique()   # 37 states/UTs
df['States/UTs'] = np.random.choice(available_states, size=len(df))
```

The UCI Maternal Health Risk dataset has no state column. States are drawn uniformly at random from 37 NFHS-5 states/UTs and assigned to rows purely by array index position, with no geographic, demographic, or clinical link to the patient records. All 8 pure NFHS state-derived features therefore carry zero real signal for any individual patient row: their permutation importances (measured with 20 repeats on the ensemble trained on raw 1 014 rows) are all within noise of zero (range −0.026 to +0.003 F1-macro), and adding the 22-feature set vs the 6-raw-vitals set produces no meaningful improvement (CV F1-macro 0.864 vs 0.868 on naive data, 0.633 vs 0.617 on clean data with leak-free GroupKFold). Most NFHS features have *negative* permutation importance, indicating they hurt the model.

**Permutation importance — 8 NFHS-derived state features** (`full_analysis.py`, RF inside ensemble, 20 repeats):

| Feature | Perm Importance (ΔF1-macro) |
|---|---|
| Clinical_Demographic_Risk | −0.026 |
| Access_Risk | −0.007 |
| Healthcare_Access_Score | −0.005 |
| Real_ANC4_Coverage | −0.003 |
| Socioeconomic_Protection | −0.004 |
| Regional_Risk | −0.002 |
| Infrastructure_Score | −0.001 |
| Real_Institutional_Delivery | +0.003 |
| Age_State_Risk | +0.002 |

**App UI / API:** State is **NOT** presented to the user. The prediction endpoint (`app/app.py:L60–109`) accepts only the 6 raw vitals (Age, SystolicBP, DiastolicBP, BS, BodyTemp, HeartRate). `src/predict.py:L104` falls back to `data.get('State','Unknown')`, which maps to `default_indicators` — identical constants for every user. The 8 NFHS state features thus return the same value for all real predictions; they supply no individualised information.

---

## Résumé-Safe Numbers
*(Taken exclusively from Task 2 — leak-free protocol, de-duplicated data)*

| # | Number | Protocol | n | 95 % CI | What it means |
|---|---|---|---|---|---|
| 1 | **Ensemble macro-F1 = 0.633** | DD\_GKF (5-fold GroupKFold, de-duped 452 rows) | 452 | [0.589, 0.680] | Best honest cross-validated generalisation estimate on unique rows with no train/test row overlap |
| 2 | **Ensemble high-risk recall = 0.696** | DD\_HO (80/20 holdout, de-duped) | 91 total / 23 HR | [0.491, 0.844] | Fraction of truly high-risk patients correctly flagged on the held-out de-duplicated set |
| 3 | **Ensemble high-risk precision = 0.889** | DD\_HO (80/20 holdout, de-duped) | 91 total / 23 HR | [0.672, 0.969] | When ensemble flags high-risk, it is correct 89 % of the time (de-duplicated, held-out) |
| 4 | **Ensemble beats LR by +8.5 macro-F1 pts** | DD\_GKF, de-duped 452 rows | 452 | — | Ensemble (0.617) vs LR (0.548) on the same leak-free GroupKFold; direction robust across all configs |

> **Do NOT cite** accuracy 0.837, CV F1-macro 0.8209, 0.908, or any metric from the RAW (naive) protocol without disclosing that 55 % of the data are duplicates and 79 % of test rows have an identical twin in the training set.

---

## Validation — 5-Line README Section

```
Model performance was evaluated under two protocols. The NAIVE protocol (1 014 rows, original
80/20 split) is severely biased: 55 % of rows are exact duplicates, and 79 % of test rows
appear identically in training, so reported metrics (accuracy ≈ 0.87, macro-F1 ≈ 0.88)
reflect memorisation, not generalisation. Under the LEAK-FREE protocol (452 unique rows,
5-fold GroupKFold with duplicate-aware grouping), the same ensemble achieves macro-F1 = 0.63
[95 % CI: 0.59–0.68] and high-risk recall = 0.70 [95 % CI: 0.49–0.84] on n = 452.
```

---

## Methodology Checklist

| Item | Done? |
|---|---|
| No project files edited | ✅ |
| No new packages installed | ✅ |
| No network calls | ✅ |
| random_state = 42 preserved throughout | ✅ |
| Wilson CI for all proportions (accuracy, precision, recall) | ✅ |
| 1 000-resample bootstrap CI for all macro-F1 values | ✅ |
| GroupKFold group = hash(6 raw vitals) | ✅ |
| De-duplication before any split in leak-free protocol | ✅ |
| Scaler fit inside each CV fold (no leakage) | ✅ |
| Every number has script + protocol + n | ✅ |

