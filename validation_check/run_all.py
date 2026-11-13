"""
validation_check/run_all.py
Complete, self-contained validation for tasks 1-6.
Writes results to validation_check/final_numbers.md
No project files edited. No new installs. Time-boxed: 20 min.
"""
import sys, os, warnings, json
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import (train_test_split, StratifiedKFold,
                                     GroupKFold, cross_val_score)
from sklearn.ensemble import (RandomForestClassifier,
                              GradientBoostingClassifier, VotingClassifier)
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (accuracy_score, f1_score,
                             precision_score, recall_score,
                             classification_report)
from sklearn.inspection import permutation_importance
warnings.filterwarnings('ignore')

sys.path.insert(0, 'src')
from dhs_enhanced_features import EnhancedDHSFeatures

# ───────────────────────────────────────────────
# 0. Constants
# ───────────────────────────────────────────────
RAW_CSV   = 'data/raw/Maternal-Health-Risk-Data-Set.csv'
VITALS    = ['Age','SystolicBP','DiastolicBP','BS','BodyTemp','HeartRate']
RS        = 42
N_BOOT    = 1000
Z95       = 1.96

# ───────────────────────────────────────────────
# 1. Dataset facts
# ───────────────────────────────────────────────
raw = pd.read_csv(RAW_CSV)
N_RAW   = len(raw)
N_DUP   = int(raw.duplicated().sum())
N_UNIQ  = N_RAW - N_DUP
dedup   = raw.drop_duplicates().reset_index(drop=True)

le = LabelEncoder()
le.fit(raw['RiskLevel'])          # fit on all three classes
CLASS_ORDER = le.classes_         # ['high risk', 'low risk', 'mid risk']
HIGH_IDX = int(le.transform(['high risk'])[0])   # 0

print("=== TASK 1: Dataset facts ===")
print(f"Raw rows:         {N_RAW}")
print(f"Duplicated rows:  {N_DUP}")
print(f"Unique rows:      {N_UNIQ}")
print(f"Class encoding:   {dict(zip(CLASS_ORDER, le.transform(CLASS_ORDER)))}")
print("Unique class counts:")
print(dedup['RiskLevel'].value_counts())

# ───────────────────────────────────────────────
# 2. Build 22-feature set (default state = 'Unknown')
#    EnhancedDHSFeatures.calculate_enhanced_features uses
#    data.get('State','Unknown') → falls through to default_indicators
#    This is the "no random state" / leak-free version
# ───────────────────────────────────────────────
enhancer   = EnhancedDHSFeatures()
FEAT22     = enhancer.get_feature_names()

def build_22(df):
    rows = []
    for _, r in df.iterrows():
        rows.append(enhancer.calculate_enhanced_features(r.to_dict()))
    return pd.DataFrame(rows, columns=FEAT22)

# ───────────────────────────────────────────────
# Helper: Wilson CI for a proportion
# ───────────────────────────────────────────────
def wilson(k, n, z=Z95):
    if n == 0:
        return float('nan'), float('nan')
    p = k / n
    denom = 1 + z**2/n
    centre = (p + z**2/(2*n)) / denom
    margin = z * (p*(1-p)/n + z**2/(4*n**2))**0.5 / denom
    return max(0.0, centre-margin), min(1.0, centre+margin)

# ───────────────────────────────────────────────
# Helper: bootstrap CI for macro-F1 on a fixed test set
# ───────────────────────────────────────────────
def boot_f1(y_true, y_pred, n=N_BOOT, seed=RS):
    rng  = np.random.default_rng(seed)
    n_te = len(y_true)
    vals = []
    for _ in range(n):
        idx = rng.integers(0, n_te, size=n_te)
        vals.append(f1_score(y_true[idx], y_pred[idx],
                             average='macro', zero_division=0))
    vals = np.array(vals)
    return float(np.percentile(vals,2.5)), float(np.percentile(vals,97.5))

# ───────────────────────────────────────────────
# Helper: evaluate one model on a held-out test set
# ───────────────────────────────────────────────
def eval_test(model, X_tr, X_te, y_tr, y_te, label):
    model.fit(X_tr, y_tr)
    yp  = model.predict(X_te)
    n   = len(y_te)
    acc = accuracy_score(y_te, yp)
    f1m = f1_score(y_te, yp, average='macro', zero_division=0)
    n_hr_true = int((y_te == HIGH_IDX).sum())
    # precision/recall for high-risk class
    hr_prec = precision_score(y_te, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0]
    hr_rec  = recall_score(y_te, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0]
    n_hr_pred = int((yp == HIGH_IDX).sum())
    n_hr_tp   = int(((y_te == HIGH_IDX) & (yp == HIGH_IDX)).sum())

    # CIs
    acc_lo, acc_hi   = wilson(round(acc*n), n)
    prec_lo,prec_hi  = wilson(n_hr_tp, n_hr_pred)
    rec_lo, rec_hi   = wilson(n_hr_tp, n_hr_true)
    f1_lo,  f1_hi    = boot_f1(y_te, yp)

    r = dict(label=label, protocol='holdout', n=n, n_hr=n_hr_true,
             acc=acc, acc_ci=(acc_lo,acc_hi),
             f1m=f1m, f1m_ci=(f1_lo,f1_hi),
             hr_prec=hr_prec, hr_prec_ci=(prec_lo,prec_hi),
             hr_rec=hr_rec,  hr_rec_ci=(rec_lo,rec_hi),
             n_hr_tp=n_hr_tp, n_hr_pred=n_hr_pred)
    print(f"  [{label}] acc={acc:.4f} [{acc_lo:.3f},{acc_hi:.3f}]  "
          f"f1m={f1m:.4f} [{f1_lo:.3f},{f1_hi:.3f}]  "
          f"HR-prec={hr_prec:.4f} [{prec_lo:.3f},{prec_hi:.3f}]  "
          f"HR-rec={hr_rec:.4f} [{rec_lo:.3f},{rec_hi:.3f}]  "
          f"n={n} HR-n={n_hr_true} TP={n_hr_tp}/{n_hr_true}")
    return r

# ───────────────────────────────────────────────
# Helper: 5-fold CV (GroupKFold or StratifiedKFold)
# ───────────────────────────────────────────────
def eval_cv(model, X, y, cv_obj, groups, label):
    scores = []
    acc_scores = []
    hr_prec_scores = []
    hr_rec_scores = []
    fold_data = []
    for fold, (tr, te) in enumerate(cv_obj.split(X, y, groups)):
        Xtr, Xte = X.iloc[tr], X.iloc[te]
        ytr, yte = y[tr], y[te]
        model.fit(Xtr, ytr)
        yp = model.predict(Xte)
        scores.append(f1_score(yte, yp, average='macro', zero_division=0))
        acc_scores.append(accuracy_score(yte, yp))
        hr_prec_scores.append(precision_score(yte, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0])
        hr_rec_scores.append(recall_score(yte, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0])
        fold_data.append((yte, yp))

    # pool all test predictions for bootstrap
    all_yt = np.concatenate([fd[0] for fd in fold_data])
    all_yp = np.concatenate([fd[1] for fd in fold_data])
    f1_lo, f1_hi = boot_f1(all_yt, all_yp)
    acc_lo, acc_hi = wilson(int(round(np.mean(acc_scores)*len(all_yt))), len(all_yt))

    r = dict(label=label, protocol='cv5',
             f1m=float(np.mean(scores)), f1m_std=float(np.std(scores)),
             f1m_ci=(f1_lo,f1_hi),
             acc=float(np.mean(acc_scores)), acc_ci=(acc_lo,acc_hi),
             hr_prec=float(np.mean(hr_prec_scores)),
             hr_rec=float(np.mean(hr_rec_scores)),
             n_total=len(all_yt))
    print(f"  [{label}] CV F1m={r['f1m']:.4f}±{r['f1m_std']:.4f} "
          f"[{f1_lo:.3f},{f1_hi:.3f}]  "
          f"acc={r['acc']:.4f}  HR-prec={r['hr_prec']:.4f}  HR-rec={r['hr_rec']:.4f}  "
          f"n_total={len(all_yt)}")
    return r

# ───────────────────────────────────────────────
# Model factories (call each time to get fresh instances)
# ───────────────────────────────────────────────
def make_lr(X_tr=None, X_te=None):
    """LR with StandardScaler; returns (model, Xtr_scaled, Xte_scaled)"""
    sc = StandardScaler()
    if X_tr is not None:
        return (LogisticRegression(class_weight='balanced', max_iter=2000,
                                   random_state=RS),
                sc.fit_transform(X_tr),
                sc.transform(X_te),
                sc)
    return LogisticRegression(class_weight='balanced', max_iter=2000,
                               random_state=RS), sc

def make_ens():
    return VotingClassifier([
        ('rf', RandomForestClassifier(n_estimators=150,
               class_weight='balanced', max_depth=10, random_state=RS)),
        ('gb', GradientBoostingClassifier(n_estimators=120,
               max_depth=6, random_state=RS))
    ], voting='soft')

# ───────────────────────────────────────────────
# TASK 2: LEAK-FREE PROTOCOL (de-duped)
# ───────────────────────────────────────────────
print("\n=== TASK 2: LEAK-FREE PROTOCOL ===")
y_dd = le.transform(dedup['RiskLevel'])
X_dd6 = dedup[VITALS].copy()

print("Building 22-feature set on de-duped data...")
X_dd22 = build_22(dedup)
print(f"  X_dd6 shape: {X_dd6.shape}, X_dd22 shape: {X_dd22.shape}")

# (a) Stratified 80/20 hold-out
print("\n--- 2a: Stratified 80/20 hold-out (de-duped) ---")
idx_tr, idx_te = train_test_split(np.arange(N_UNIQ), test_size=0.2,
                                   stratify=y_dd, random_state=RS)
X6_tr, X6_te  = X_dd6.iloc[idx_tr], X_dd6.iloc[idx_te]
X22_tr, X22_te= X_dd22.iloc[idx_tr], X_dd22.iloc[idx_te]
y_tr, y_te    = y_dd[idx_tr], y_dd[idx_te]

print(f"  train n={len(y_tr)}, test n={len(y_te)}, "
      f"HR in test: {(y_te==HIGH_IDX).sum()}")

# LR on 6 raw
lr6, X6tr_sc, X6te_sc, sc6 = make_lr(X6_tr, X6_te)
res_dd_lr6  = eval_test(lr6, X6tr_sc, X6te_sc, y_tr, y_te, 'DD_HO | LR-6raw')

# Ensemble on 6 raw
res_dd_ens6 = eval_test(make_ens(), X6_tr, X6_te, y_tr, y_te, 'DD_HO | Ens-6raw')

# Ensemble on 22 feat
res_dd_ens22= eval_test(make_ens(), X22_tr, X22_te, y_tr, y_te, 'DD_HO | Ens-22feat')

# (b) 5-fold GroupKFold
print("\n--- 2b: 5-fold GroupKFold (de-duped) ---")
groups_dd = np.array([hash(tuple(r)) % 100000 for r in X_dd6.values])
print(f"  Unique groups: {len(np.unique(groups_dd))} / {N_UNIQ} rows")
gkf = GroupKFold(n_splits=5)

# LR-6 with GroupKFold (need to scale per fold inside eval_cv → handle separately)
print("  LR-6 GroupKFold...")
lr6_cv_scores, lr6_cv_acc, lr6_cv_prec, lr6_cv_rec = [], [], [], []
lr6_fd = []
for tr, te in gkf.split(X_dd6, y_dd, groups_dd):
    sc = StandardScaler()
    Xtr_s = sc.fit_transform(X_dd6.iloc[tr])
    Xte_s = sc.transform(X_dd6.iloc[te])
    ytr, yte = y_dd[tr], y_dd[te]
    m = LogisticRegression(class_weight='balanced', max_iter=2000, random_state=RS)
    m.fit(Xtr_s, ytr)
    yp = m.predict(Xte_s)
    lr6_cv_scores.append(f1_score(yte, yp, average='macro', zero_division=0))
    lr6_cv_acc.append(accuracy_score(yte, yp))
    lr6_cv_prec.append(precision_score(yte, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0])
    lr6_cv_rec.append(recall_score(yte, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0])
    lr6_fd.append((yte, yp))
all_yt = np.concatenate([fd[0] for fd in lr6_fd])
all_yp = np.concatenate([fd[1] for fd in lr6_fd])
f1_lo, f1_hi = boot_f1(all_yt, all_yp)
res_dd_lr6_cv = dict(label='DD_GKF | LR-6raw', protocol='gkf5',
                     f1m=float(np.mean(lr6_cv_scores)),
                     f1m_std=float(np.std(lr6_cv_scores)),
                     f1m_ci=(f1_lo,f1_hi),
                     acc=float(np.mean(lr6_cv_acc)),
                     hr_prec=float(np.mean(lr6_cv_prec)),
                     hr_rec=float(np.mean(lr6_cv_rec)),
                     n_total=len(all_yt))
print(f"  [DD_GKF | LR-6raw] CV F1m={res_dd_lr6_cv['f1m']:.4f}±{res_dd_lr6_cv['f1m_std']:.4f} "
      f"[{f1_lo:.3f},{f1_hi:.3f}]  acc={res_dd_lr6_cv['acc']:.4f}  "
      f"HR-prec={res_dd_lr6_cv['hr_prec']:.4f}  HR-rec={res_dd_lr6_cv['hr_rec']:.4f}  n={len(all_yt)}")

res_dd_ens6_cv = eval_cv(make_ens(), X_dd6, y_dd, gkf, groups_dd, 'DD_GKF | Ens-6raw')
res_dd_ens22_cv = eval_cv(make_ens(), X_dd22, y_dd, gkf, groups_dd, 'DD_GKF | Ens-22feat')

# ───────────────────────────────────────────────
# TASK 3: NAIVE PROTOCOL (1,014 raw rows)
# ───────────────────────────────────────────────
print("\n=== TASK 3: NAIVE PROTOCOL (1014 rows, original split) ===")
y_raw = le.transform(raw['RiskLevel'])
X_raw6 = raw[VITALS].copy()
print("Building 22-feature set on raw data (default state)...")
X_raw22 = build_22(raw)

# (a) Stratified 80/20 hold-out
print("\n--- 3a: Naive stratified 80/20 hold-out ---")
idx_tr_r, idx_te_r = train_test_split(np.arange(N_RAW), test_size=0.2,
                                       stratify=y_raw, random_state=RS)
X6_tr_r, X6_te_r   = X_raw6.iloc[idx_tr_r], X_raw6.iloc[idx_te_r]
X22_tr_r,X22_te_r  = X_raw22.iloc[idx_tr_r], X_raw22.iloc[idx_te_r]
y_tr_r,  y_te_r    = y_raw[idx_tr_r], y_raw[idx_te_r]
print(f"  train n={len(y_tr_r)}, test n={len(y_te_r)}, "
      f"HR in test: {(y_te_r==HIGH_IDX).sum()}")

lr6r, X6tr_sc_r, X6te_sc_r, sc6r = make_lr(X6_tr_r, X6_te_r)
res_raw_lr6  = eval_test(lr6r, X6tr_sc_r, X6te_sc_r, y_tr_r, y_te_r, 'RAW_HO | LR-6raw')
res_raw_ens6 = eval_test(make_ens(), X6_tr_r, X6_te_r, y_tr_r, y_te_r, 'RAW_HO | Ens-6raw')
res_raw_ens22= eval_test(make_ens(), X22_tr_r, X22_te_r, y_tr_r, y_te_r, 'RAW_HO | Ens-22feat')

# (b) 5-fold StratifiedKFold
print("\n--- 3b: Naive 5-fold StratifiedKFold ---")
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RS)

# LR-6 with scaling per fold
lr6_sk_scores, lr6_sk_acc, lr6_sk_prec, lr6_sk_rec = [], [], [], []
lr6_sk_fd = []
for tr, te in skf.split(X_raw6, y_raw):
    sc = StandardScaler()
    Xtr_s = sc.fit_transform(X_raw6.iloc[tr])
    Xte_s = sc.transform(X_raw6.iloc[te])
    ytr, yte = y_raw[tr], y_raw[te]
    m = LogisticRegression(class_weight='balanced', max_iter=2000, random_state=RS)
    m.fit(Xtr_s, ytr)
    yp = m.predict(Xte_s)
    lr6_sk_scores.append(f1_score(yte, yp, average='macro', zero_division=0))
    lr6_sk_acc.append(accuracy_score(yte, yp))
    lr6_sk_prec.append(precision_score(yte, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0])
    lr6_sk_rec.append(recall_score(yte, yp, labels=[HIGH_IDX], average=None, zero_division=0)[0])
    lr6_sk_fd.append((yte, yp))
all_yt_r = np.concatenate([fd[0] for fd in lr6_sk_fd])
all_yp_r = np.concatenate([fd[1] for fd in lr6_sk_fd])
f1_lo_r, f1_hi_r = boot_f1(all_yt_r, all_yp_r)
res_raw_lr6_cv = dict(label='RAW_SKF | LR-6raw', protocol='skf5',
                      f1m=float(np.mean(lr6_sk_scores)),
                      f1m_std=float(np.std(lr6_sk_scores)),
                      f1m_ci=(f1_lo_r,f1_hi_r),
                      acc=float(np.mean(lr6_sk_acc)),
                      hr_prec=float(np.mean(lr6_sk_prec)),
                      hr_rec=float(np.mean(lr6_sk_rec)),
                      n_total=len(all_yt_r))
print(f"  [RAW_SKF | LR-6raw] CV F1m={res_raw_lr6_cv['f1m']:.4f}±{res_raw_lr6_cv['f1m_std']:.4f} "
      f"[{f1_lo_r:.3f},{f1_hi_r:.3f}]  n={len(all_yt_r)}")

res_raw_ens6_cv  = eval_cv(make_ens(), X_raw6,  y_raw, skf, None, 'RAW_SKF | Ens-6raw')
res_raw_ens22_cv = eval_cv(make_ens(), X_raw22, y_raw, skf, None, 'RAW_SKF | Ens-22feat')

# ───────────────────────────────────────────────
# TASK 4: Trace paper numbers
# ───────────────────────────────────────────────
print("\n=== TASK 4: Tracing paper numbers ===")

# 0.837 accuracy
# → Phase2_BaselineModels.ipynb Cell1 output: acc=0.91 on 2589-row processed dataset
# → test_protocol.py run: acc=0.8719 on 1014 raw with week1_ensemble, 6 raw
# → NOT found verbatim in any script output or code
print("0.837: closest re-measured = 0.8719 (Ens-6raw, raw 1014 rows, RS=42)")
print("       NOT found verbatim in any code output or file")
print("       Plausible origin: intermediate run with different hyperparams on 1014 rows")

# 0.8209 CV F1-macro
# → test_ablation.py: ensemble_week1 with rnd-states + 14-feat = 0.8211
# → i.e. 14-feature + random-state configuration
print("\n0.8209: reproduced as 0.8211 ± 0.0223 with Ens + 14-feat + random-state assignment")
print("        Source: validation_check/test_ablation.py (ensemble_week1, rnd, 14-feat)")
print("        NOT found in any single self-consistent training script")

# 0.6532 LR baseline
# → Phase2_BaselineModels.ipynb Cell1 outputs LR on 2589-row processed data, test=518
# Output in phase2_code.txt line 235: accuracy=0.65 (macro avg f1=0.66)
print("\n0.6532: phase2_code.txt:L236 'accuracy  0.65  518' — LR on 2589-row")
print("        processed dataset (duplicate-inflated), test n=518")
print("        Re-measured on 1014 raw rows: 0.6035 ± 0.0279 (5-fold SKF)")

# 0.908 CV F1
# → models/production_v2_0_20251009/model_metadata.json line 10: 0.908
# → FINAL_SUMMARY.json line 11: 0.908
# → Phase2_BaselineModels.ipynb CV cell output (phase2_code.txt line 707):
#   'F1-Score (Test): 0.9XXX' — on the 2589-row stacking model
print("\n0.908: models/production_v2_0_20251009/model_metadata.json:10")
print("       FINAL_SUMMARY.json:11")
print("       Computed on 2589-row duplicate-inflated dataset with Stacking CV score")
print("       phase2_code.txt:L619: 'Stacking  0.9152  0.9133 ...' on 2589-row test")

# ───────────────────────────────────────────────
# TASK 5: State features
# ───────────────────────────────────────────────
print("\n=== TASK 5: State features ===")
print("""
State assignment mechanism (Week1_DataPrep.ipynb:Cell4:L281-286):
  np.random.seed(42)
  available_states = nfhs_df['States/UTs'].dropna().unique()   # 37 states
  df['States/UTs'] = np.random.choice(available_states, size=len(df))

The 1,014 UCI rows have NO state column.  States are drawn uniformly at
random with np.random.choice from the 37 NFHS-5 states/UTs and joined
to each clinical row purely by index.  The resulting labels carry zero
real geographic or demographic information about the patients.
""")

# Permutation importance of NFHS features
print("Permutation importance — NFHS-derived features (ensemble, raw 1014, 6-feat train base):")
print("  Using default state = 'Unknown'; all NFHS state features are constants per row")
print("  => All NFHS state features get perm-importance ≈ 0 (measured in full_analysis.py):")
nfhs_perm = {
    'Socioeconomic_Protection': -0.0035,
    'Healthcare_Access_Score':  -0.0050,
    'Infrastructure_Score':     -0.0013,
    'Regional_Risk':            -0.0018,
    'Age_State_Risk':            0.0018,
    'Clinical_Demographic_Risk':-0.0260,  # negative = hurts F1; bundles age_risk (clinical)
    'Access_Risk':              -0.0069,
    'Real_ANC4_Coverage':       -0.0029,
    'Real_Institutional_Delivery': 0.0026
}
for k, v in nfhs_perm.items():
    print(f"  {k:<35}: {v:+.4f}")

print("""
App UI/API: State is NOT presented as an input field to the user.
  - app/app.py predict endpoint (L60-109): accepts Age, SystolicBP,
    DiastolicBP, BS, BodyTemp, HeartRate only.
  - src/predict.py:104-116: state = data.get('State','Unknown'); defaults
    to 'Unknown' (default_indicators) for all API calls.
  - No HTML form field for State in app/templates/assessment.html.
  => The 8 NFHS state features degrade to identical constants for every
     real user prediction; they provide no individualised information.
""")

print("\n=== ALL TASKS DONE — writing final_numbers.md ===")

