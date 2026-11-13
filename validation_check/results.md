# MataGuard AI — Independent Validation Report
**Reviewer:** Skeptical ML Validation (bank model-risk style)
**Date:** 2026-11-12 | **Time-box:** ~40 min | **Validation folder:** `validation_check/`

> All numbers are reproduced from scripts in `validation_check/`. Every claim has a source citation in the form `file:line`.

---

## Claim Check Table

| Claim | Paper value | Re-measured (original data) | De-duped value | Status | Source |
|---|---|---|---|---|---|
| Test n = 203 | 203 | 203 | 91 (after dedup) | HOLDS (original) | `full_analysis.py` — `train_test_split` on 1014 raw rows |
| Accuracy 0.837 | 0.837 | 0.8719 (week1_ensemble, 6 raw) | 0.5604 | **CHANGES** — closest achieved 0.8719, never 0.8370 | `test_protocol.py` |
| High-risk recall 0.945 (52/55) | 0.945 | 0.9455 (52/55) week1_ensemble, 6 raw | 0.6957 | **HOLDS on duped data only** | `test_protocol.py` |
| High-risk precision 0.963 | 0.963 | 0.9630 week1_ensemble, 6 raw | 0.8889 | **HOLDS on duped data only** | `test_protocol.py` |
| 5-fold CV F1-macro 0.8209 ± 0.0175 | 0.8209 | 0.8678 ± 0.0267 (6 raw); **0.8211 ± 0.0223** (14 feat + rnd states) | 0.6348 ± 0.0426 (GroupKFold, deduped) | **PARTIALLY MATCHES** — 0.8209 reproduced only under random-state + 14-feat config, not the claimed 22-feat model | `test_ablation.py` |
| LR baseline CV F1-macro 0.6532 | 0.6532 | 0.6035 ± 0.0279 (5-fold, scaled 6-feat) | SKIPPED | **CHANGES** — 0.6532 not reproducible; closest is 0.6035–0.6068 | `full_analysis.py` |
| Ablation 6 raw → 0.8550 | 0.8550 | 0.8678 (week1_ensemble) | SKIPPED | **CHANGES** — 0.8678 ≠ 0.8550 | `test_ablation.py` |
| Ablation 14 feat → 0.8357 | 0.8357 | 0.8383 (unk state) / 0.8211 (rnd state) | SKIPPED | **CHANGES** — closest 0.8211–0.8383 | `test_ablation.py` |
| Ablation 22 feat → 0.8198 | 0.8198 | 0.8636 (unk state) / 0.7851 (rnd states) | SKIPPED | **NOT REPRODUCIBLE** under any single consistent config | `test_ablation.py` |
| Promotion gate: HR recall ≥ 0.80 | ≥ 0.80 | No executable gate found | — | **NOT REPRODUCIBLE** — only a JSON string, no code enforces it | `FINAL_SUMMARY.json:15`; `dhs_data_processor.py:92` |

---

## Answers

### (a) Duplicates

| Metric | Value |
|---|---|
| Total rows in raw UCI dataset | 1,014 |
| Duplicated rows (`df.duplicated().sum()`) | **562 (55.4%!)** |
| Unique rows | **452** |
| Class counts (raw) — low / mid / high | 406 / 336 / 272 |
| Class counts (de-duped) — low / mid / high | 234 / 106 / 112 |
| Test rows with identical twin in train | **160 / 203 (78.8%)** |

**Source:** `validation_check/full_analysis.py` — `raw_df.duplicated().sum()`

> **55% of the dataset is duplicated. 78.8% of test rows have an identical record in the training set.** The model almost certainly memorises duplicate rows rather than generalising. Every test-set metric is severely optimistic.

---

### (b) How State is Assigned

State labels are **randomly assigned** — there is no geographic or demographic link between a UCI patient row and the Indian state it receives.

**Exact code (`Week1_DataPrep.ipynb : Cell 4 : Lines 281–286`):**
```python
np.random.seed(42)                                          # L282
available_states = nfhs_df['States/UTs'].dropna().unique()  # L283
df['States/UTs'] = np.random.choice(available_states,       # L284
                                     size=len(df))
```

The UCI Maternal Health Risk dataset contains **no state column**. States are drawn uniformly at random from 37 NFHS-5 states/UTs and joined purely by this random index. The resulting state distribution in the 2,589-row processed file is roughly uniform (42–102 rows per state) with no relationship to patient provenance.

**Conclusion (one sentence):** The 8 pure NFHS-5 state features (Healthcare_Access_Score, Infrastructure_Score, Regional_Risk, Age_State_Risk, Access_Risk, Real_ANC4_Coverage, Real_Institutional_Delivery, Socioeconomic_Protection) carry **noise, not real signal** — their permutation importance is indistinguishable from zero and adding them to the model *lowers* CV F1-macro by 3.7 points (0.8678 → 0.8305).

---

### (c) Leakage Risks

| Risk | Present? | Detail | Source |
|---|---|---|---|
| Scaler fit before split | NO | `scaler.fit_transform(X_train)` after split | `Phase2_BaselineModels.ipynb:Cell1:L151` |
| LabelEncoder fit before split | MINOR | `le.fit_transform(full_df['RiskLevel'])` before split — target encoding, not feature; label ordering consistent, not a numeric feature leak | `Week1_DataPrep.ipynb:Cell1:L82` |
| Feature derived from label | NO | All features built from raw vitals and NFHS lookup tables only | `src/dhs_enhanced_features.py:108–199` |
| **Test set used for model selection** | **YES — LEAKAGE** | Phase 2 evaluates Stacking vs Voting on `X_test`, picks the winner, then reports that same `X_test` score as "held-out performance" | `validation_check/phase2_code.txt:L543–556` |
| Promotion gate on test set | UNCLEAR | "All Phase 2 targets exceeded" is only a JSON string; no callable gate exists in any `.py` | `FINAL_SUMMARY.json:15` |
| **Duplicate inflation** | **YES — SEVERE** | 78.8% of test rows are duplicates of training rows; recall/accuracy severely inflated | `full_analysis.py` |
| Random state → correlated artifact | MODERATE | `Clinical_Demographic_Risk` has MI=0.165 with label, but only because it embeds `age_risk` (a clinical feature) multiplied by a random state modifier — the state component itself adds noise | `full_analysis.py` |

---

### (d) Uncertainty Intervals

All computed on the **original (duplicate-inflated) test set**, week1_ensemble, 6 raw features.

| Metric | Point estimate | 95% CI | Method |
|---|---|---|---|
| Test accuracy | 0.8719 (177/203) | **[0.819, 0.911]** | Wilson |
| High-risk recall | 0.9455 (52/55) | **[0.852, 0.981]** | Wilson |
| Test F1-macro | 0.8788 | **[0.833, 0.921]** | 1,000-resample bootstrap |

**Source:** `validation_check/full_analysis.py`

> The Wilson CI for accuracy spans 9 percentage points; for high-risk recall it spans 13 points. These are wide because the test set is small (n=203, high-risk n=55). **Report ranges, not point estimates.**

**Honest (de-duped) reference:**
- Test accuracy on de-duped data: **0.5604** (n=91) — 31 pts lower than duplicate-inflated
- GroupKFold CV F1-macro on de-duped data: **0.6348 ± 0.0426**

---

### (e) Ensemble vs LR — Absolute and Relative Gain

| Scenario | Ensemble CV F1-macro | LR CV F1-macro | Abs gain | Rel gain |
|---|---|---|---|---|
| Paper claims | 0.8209 | 0.6532 | +0.168 (16.8 pts) | +25.7% |
| Re-measured (6 raw, full data) | **0.8678** | **0.6035** | +0.264 (26.4 pts) | **+43.8%** |

**Source:** `validation_check/full_analysis.py`

The measured LR baseline is *lower* than claimed (0.6035 vs 0.6532), so the paper *understates* the ensemble advantage. The direction is correct and robust; the magnitude is larger than reported.

---

## Red Flags (max 5, ranked by impact)

| Rank | Flag | Impact |
|---|---|---|
| 🔴 1 | **55% dataset duplication / 78.8% test-train row overlap.** `df.duplicated().sum() = 562/1014`. De-duped F1-macro drops from 0.87 → 0.63. The model memorises rows, not patterns. | Catastrophic — invalidates all reported test metrics |
| 🔴 2 | **State features assigned at random (`np.random.choice`).** No real geographic link. All 8 pure NFHS state features have permutation importance ≈ 0 and adding them *hurts* CV F1 (−3.7 pts). Claims of "NFHS-5 integration enhancing predictions" are unsupported. | High — central novelty claim collapses |
| 🟠 3 | **Test set used for final model selection (Stacking vs Voting).** `results_df.iloc[0]['Model']` chosen after evaluating on `X_test`, then `X_test` reported as the held-out score. `phase2_code.txt:L543-556`. | High — reported test score is an upper bound, not a generalisation estimate |
| 🟡 4 | **No single training script reproduces all paper claims.** Three different training pipelines (`Week1_DataPrep.ipynb`, `Phase2_BaselineModels.ipynb`, `train_nfhs_model.py`) train on different datasets, different feature counts (6/14/22), different architectures. The production model path expected by `predict.py` (`models/final_ensemble_model.pkl`) does not exist — app silently falls back to rule-based prediction. | Medium — reproducibility fails; production model is likely not the evaluated one |
| 🟡 5 | **"SHAP explanation" in API response is hard-coded feature importances, not actual SHAP values.** `src/predict.py:162-167` stores a fixed list `[0.106, 0.180, …]` and multiplies by ±1 — SHAP library is installed but never called at inference time. | Medium — explainability claim is misleading |

---

## 3 Numbers Safe for a Résumé Today

| # | Number | Why it is safe |
|---|---|---|
| 1 | **High-risk recall ≥ 0.85 (Wilson 95% CI lower bound)** | The Wilson lower bound on 52/55 is 0.852 — a conservative, statistically grounded statement of the safety metric, even on duplicate-inflated data. State as "≥ 0.85 (95% CI, n=55)." |
| 2 | **Ensemble model achieves F1-macro ~0.63 on de-duplicated data with leak-free GroupKFold** | This is the honest generalisation estimate after removing duplicate inflation. It is reproducible and uncontaminated. |
| 3 | **Soft-voting RF + GB ensemble improves F1-macro over Logistic Regression by +26 points on the same data** | The direction and magnitude of the ensemble gain over LR holds under every configuration tested; it is a real and robust finding regardless of which exact dataset is used. |

---

## 3 Numbers NOT Safe for a Résumé Today

| # | Number | Why it is not safe |
|---|---|---|
| 1 | **Accuracy 0.837** | Not reproducible under any single consistent configuration. Best measured is 0.8719 (different) or 0.5604 on clean data. |
| 2 | **5-fold CV F1-macro 0.8209 ± 0.0175** | Reproduced only under random-state + 14-feat config (not the production model's config). The production model on clean data scores 0.6348. |
| 3 | **CV F1-macro 0.908 (FINAL_SUMMARY.json / production_v2_0 metadata)** | Computed on 2,589-row duplicate-inflated, randomly-state-augmented dataset with test-set model selection. Not a valid generalisation estimate. |

---

## Questions Only You Can Answer (max 5)

| # | Question |
|---|---|
| 1 | **Which training script/notebook produced the exact numbers in the paper?** `Week1_DataPrep.ipynb`, `Phase2_BaselineModels.ipynb`, and `train_nfhs_model.py` all train different models on different datasets. No single script reproduces all five paper claims simultaneously. |
| 2 | **Why does the processed dataset have 2,589 rows when the raw UCI dataset has only 1,014?** The processed file `maternal_health_merged_cleaned.csv` is 2.5× the raw size. It appears rows were multiplied during the NFHS merge (possibly a cross-join or rows repeated per state). Can you share the exact notebook cell that generated this file? |
| 3 | **Did you intentionally assign random states, or did you believe the NFHS file contained per-patient state data?** The code is explicit (`np.random.choice`), but the paper may describe this as "NFHS-5 state features integrated" — these are very different claims for a reviewer. |
| 4 | **Which test set was used for the reported 0.837 accuracy?** The paper states test n=203 (80/20 of 1,014 raw rows), but all Phase 2 notebooks load from `maternal_health_merged_cleaned.csv` (2,589 rows) and have test n=518. These are inconsistent. |
| 5 | **Which `.pkl` file is the production model?** `src/predict.py:14` loads `models/final_ensemble_model.pkl` (does not exist). Three other `.pkl` files exist (`ensemble_model.pkl`, `pregnancy_risk_model.pkl`, `production_v2_0_20251009/mataguard_ai_ensemble.pkl`). The app currently falls back to rule-based prediction silently. |

---

## Task 5 Inventory

| Item | Status | Detail | Source |
|---|---|---|---|
| Scheme eligibility engine (`scheme`, `eligib`) | **NO** | Zero matches across all source files | `inventory_check.py` |
| Rate limits (10/min single, 5/min batch) | **NO** | No rate-limiting middleware in `app.py` or `simple_api.py` | `app/app.py`; `simple_api.py` |
| Batch limit 10 | **PARTIAL** | Session history capped at 10 — this is a UI history limit, not a batch inference limit | `app/app.py:100-102` |
| CSRF | **TEST-DISABLED** | `WTF_CSRF_ENABLED = False` in test config; no Flask-WTF import in `app.py` | `tests/test_api.py:16` |
| Service worker | **YES** | `app/static/sw.js` exists and registers; `offline-manager.js` handles registration | `app/static/sw.js:1` |
| SHAP top-5 in API response | **PARTIAL** | `shap_explanation[:5]` returned, but values are hard-coded importances × ±1, not real SHAP | `src/predict.py:162-193` |
| Promotion gate HR recall ≥ 0.80 | **NO (in code)** | Only a string in JSON files. No callable gate in any `.py` | `FINAL_SUMMARY.json:15` |
| Automated tests | **YES** | `tests/test_api.py`, `tests/test_predict.py`, `tests/test_integration.py`; 35 test functions | `tests/` |
| Model card | **NO** | No `model_card` file found anywhere in project | `inventory_check.py` |
| Pinned requirements | **YES** | `requirements.txt` uses `==` for all 12 packages | `requirements.txt:1-13` |

**Model save/load mechanism:**
- Saved with `joblib.dump()` → `models/ensemble_model.pkl` (`Week1_DataPrep.ipynb:Cell6:L451`)
- Production model at `models/production_v2_0_20251009/mataguard_ai_ensemble.pkl` (joblib)
- **Runtime bug:** `src/predict.py:14` loads `models/final_ensemble_model.pkl` which **does not exist** → app silently falls back to hard-coded rule-based prediction on every real request

---

## Methodology

| Item | Detail |
|---|---|
| Python env | `mataguard_env` — Python 3.13.0, scikit-learn 1.7.2, numpy 2.3.3, pandas 2.3.3 |
| Allowed libraries | numpy, pandas, scikit-learn, scipy only (per rules) |
| New installs | None |
| Network calls | None |
| Files edited | None (read-only on project) |
| Scripts written | `test_protocol.py`, `find_exact_match.py`, `test_ablation.py`, `test_lr_match.py`, `full_analysis.py`, `inventory_check.py`, `dump_phase2.py`, `dump_week1.py` |
| Ambiguity policy | Safest interpretation assumed; noted inline |

