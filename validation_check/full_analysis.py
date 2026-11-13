"""
TASK 2: Duplicates & Leakage Analysis
TASK 3: State Features - correlation/MI/permutation importance
TASK 4: Uncertainty - Wilson CI + bootstrap CI
"""
import pandas as pd
import numpy as np
import sys, warnings
warnings.filterwarnings('ignore')
sys.path.append('src')
from dhs_enhanced_features import EnhancedDHSFeatures
from sklearn.model_selection import train_test_split, StratifiedKFold, GroupKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, classification_report, confusion_matrix)
from sklearn.inspection import permutation_importance
from sklearn.feature_selection import mutual_info_classif

# ─────────────── 0. Load data ───────────────
raw_df = pd.read_csv('data/raw/Maternal-Health-Risk-Data-Set.csv')
raw_features = ['Age', 'SystolicBP', 'DiastolicBP', 'BS', 'BodyTemp', 'HeartRate']
enhancer = EnhancedDHSFeatures()
feat_names_22 = enhancer.get_feature_names()
le = LabelEncoder()
y_all = le.fit_transform(raw_df['RiskLevel'])
high_idx = le.transform(['high risk'])[0]
print("Label encoding:", dict(zip(le.classes_, le.transform(le.classes_))))

# ─────────────── TASK 2A: Duplicates ───────────────
print("\n" + "="*60)
print("TASK 2A: DUPLICATE ANALYSIS")
print("="*60)

n_rows = len(raw_df)
n_dupes = raw_df.duplicated().sum()
n_unique = n_rows - n_dupes
print(f"Total rows:            {n_rows}")
print(f"Duplicated rows:       {n_dupes}")
print(f"Unique rows:           {n_unique}")
print(f"Class counts (raw):")
print(raw_df['RiskLevel'].value_counts())

# De-duped dataset
raw_deduped = raw_df.drop_duplicates().reset_index(drop=True)
print(f"\nAfter de-duplication:")
print(f"  Rows: {len(raw_deduped)}")
print(raw_deduped['RiskLevel'].value_counts())

# Count test rows with an identical twin in train (using 80/20 split on ORIGINAL data)
X_raw = raw_df[raw_features]
X_train_orig, X_test_orig, y_train_orig, y_test_orig = train_test_split(
    X_raw, y_all, test_size=0.2, random_state=42, stratify=y_all
)
# For each test row, check if identical row exists in train
train_tuples = set(map(tuple, X_train_orig.values))
test_in_train = sum(1 for row in X_test_orig.values if tuple(row) in train_tuples)
print(f"\nTest rows with identical twin in train: {test_in_train} / {len(X_test_orig)}")

# ─────────────── TASK 2B: Scaler fit timing ───────────────
print("\n" + "="*60)
print("TASK 2B: LEAKAGE CHECKS")
print("="*60)

# Check Phase2 code: scaler is fit on X_train (line 151: scaler.fit_transform(X_train))
print("Scaler fit timing: AFTER split (Phase2_BaselineModels.ipynb:Cell1:L151)")
print("  scaler.fit_transform(X_train) - OK, no leakage")
print("LabelEncoder fit: BEFORE split (Week1_DataPrep.ipynb:Cell1:L82)")
print("  LabelEncoder fit on full dataset before split - MINOR, but target")
print("  encoding, not feature encoding, so no data leakage in features")

# Any feature built from label?
print("\nFeature-from-label check:")
print("  'Clinical_Risk_Score' is built from raw vitals only (not from label) - OK")
print("  'SocioRisk' comes from NFHS lookup by state, not from label - OK")
print("  'National_MMR_Risk' is a constant (national avg) - OK")

# Is held-out test used for model selection?
print("\nTest set used for selection?")
print("  Phase2 Cell2:L544-556: 'best_model_name = results_df.iloc[0][Model]'")
print("  Selection of Stacking vs Voting used X_test => YES, test set used for model selection (leakage)")
print("  Source: validation_check/phase2_code.txt:L543-556")

# Promotion gate
print("  Promotion gate: check FINAL_SUMMARY.json -> 'All Phase 2 targets exceeded'")
print("  No explicit >= 0.80 high-risk recall gate found in code")

# ─────────────── TASK 2C: De-duped evaluation ───────────────
print("\n" + "="*60)
print("TASK 2C: EVALUATION ON DE-DUPED DATA")
print("="*60)

# Build 22-feat from raw_deduped with default state (no random states)
feats_deduped = []
for _, r in raw_deduped.iterrows():
    d = r.to_dict()
    feats_deduped.append(enhancer.calculate_enhanced_features(d))
X_deduped_22 = pd.DataFrame(feats_deduped, columns=feat_names_22)
X_deduped_6  = raw_deduped[raw_features]
y_deduped    = le.transform(raw_deduped['RiskLevel'])

# Standard split on de-duped
X_tr22, X_te22, y_tr, y_te = train_test_split(
    X_deduped_22, y_deduped, test_size=0.2, random_state=42, stratify=y_deduped
)

ensemble_week1 = VotingClassifier([
    ('rf', RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10)),
    ('gb', GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6))
], voting='soft')
ensemble_week1.fit(X_tr22, y_tr)
y_pred_dd = ensemble_week1.predict(X_te22)

acc_dd   = accuracy_score(y_te, y_pred_dd)
f1m_dd   = f1_score(y_te, y_pred_dd, average='macro')
rec_dd   = recall_score(y_te, y_pred_dd, labels=[high_idx], average=None)[0]
prec_dd  = precision_score(y_te, y_pred_dd, labels=[high_idx], average=None)[0]
print(f"De-duped test: acc={acc_dd:.4f}, F1-macro={f1m_dd:.4f}, HR-recall={rec_dd:.4f}, HR-prec={prec_dd:.4f}")
print(f"  Test n: {len(y_te)}")

# GroupKFold CV (groups = hash of 6 raw vitals)
groups = np.array([hash(tuple(r)) % 10000 for r in X_deduped_6.values])
gkf = GroupKFold(n_splits=5)
cv_gk = cross_val_score(ensemble_week1, X_deduped_22, y_deduped,
                         cv=gkf, scoring='f1_macro', groups=groups)
print(f"De-duped GroupKFold CV F1-macro: {cv_gk.mean():.4f} ± {cv_gk.std():.4f}")

# ─────────────── TASK 3: STATE FEATURES ───────────────
print("\n" + "="*60)
print("TASK 3: STATE FEATURE ANALYSIS")
print("="*60)

# How states assigned - confirmed from code
print("State assignment mechanism (Week1_DataPrep.ipynb:Cell4:L281-286):")
print("  np.random.seed(42)")
print("  available_states = nfhs_df['States/UTs'].dropna().unique()")
print("  df['States/UTs'] = np.random.choice(available_states, size=len(df))")
print("  => RANDOM assignment of state labels, no real geographic link")

# State distribution in processed data
proc_df = pd.read_csv('data/processed/maternal_health_merged_cleaned.csv')
print(f"\nState distribution in training data ({len(proc_df)} rows):")
st_dist = proc_df['States/UTs'].value_counts()
print(st_dist.to_string())

# Compute NFHS-derived columns for the raw UCI dataset with random state assignment
np.random.seed(42)
nfhs_states_pool = list(proc_df['States/UTs'].unique())
st_assigned = np.random.choice(nfhs_states_pool, size=len(raw_df))
feats_all = []
for (_, r), st in zip(raw_df.iterrows(), st_assigned):
    d = r.to_dict()
    d['State'] = st
    feats_all.append(enhancer.calculate_enhanced_features(d))
df_all_22 = pd.DataFrame(feats_all, columns=feat_names_22)

# Correlation of NFHS-derived features with label
nfhs_feat_names = feat_names_22[13:]  # features beyond first 13 are NFHS-derived
print("\nCorrelation of NFHS-derived features with RiskLevel_encoded:")
for col in nfhs_feat_names:
    corr = np.corrcoef(df_all_22[col], y_all)[0, 1]
    print(f"  {col:35s}: corr={corr:.4f}")

# Mutual information
mi = mutual_info_classif(df_all_22[nfhs_feat_names], y_all, random_state=42)
print("\nMutual Information with RiskLevel:")
for name, m in zip(nfhs_feat_names, mi):
    print(f"  {name:35s}: MI={m:.4f}")

# Permutation importance of NFHS features in ensemble
print("\nPermutation importance (NFHS-derived features, test set, 22-feat):")
X_tr_perm, X_te_perm, y_tr_perm, y_te_perm = train_test_split(
    df_all_22, y_all, test_size=0.2, random_state=42, stratify=y_all
)
ensemble_perm = VotingClassifier([
    ('rf', RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10)),
    ('gb', GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6))
], voting='soft')
ensemble_perm.fit(X_tr_perm, y_tr_perm)

# Use RF inside ensemble for permutation importance (RF is first estimator)
rf_fitted = ensemble_perm.estimators_[0]
perm = permutation_importance(rf_fitted, X_te_perm, y_te_perm,
                              n_repeats=20, random_state=42, scoring='f1_macro')
print(f"{'Feature':<35} {'Mean':>8} {'Std':>8}")
for i, name in enumerate(feat_names_22):
    print(f"  {name:<35}{perm.importances_mean[i]:>8.4f} {perm.importances_std[i]:>8.4f}")

# F1 with vs without NFHS features
cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores_6   = cross_val_score(ensemble_week1, raw_df[raw_features], y_all, cv=cv5, scoring='f1_macro')
scores_22  = cross_val_score(ensemble_week1, df_all_22, y_all, cv=cv5, scoring='f1_macro')
# 14 = first 14 features (clinical only)
scores_14  = cross_val_score(ensemble_week1, df_all_22[feat_names_22[:14]], y_all, cv=cv5, scoring='f1_macro')
print(f"\nCV F1-macro without NFHS (6 raw):  {scores_6.mean():.4f} ± {scores_6.std():.4f}")
print(f"CV F1-macro without NFHS (14 feat):{scores_14.mean():.4f} ± {scores_14.std():.4f}")
print(f"CV F1-macro WITH NFHS (22 feat):   {scores_22.mean():.4f} ± {scores_22.std():.4f}")

# ─────────────── TASK 4: UNCERTAINTY INTERVALS ───────────────
print("\n" + "="*60)
print("TASK 4: UNCERTAINTY / CONFIDENCE INTERVALS")
print("="*60)

# Use original protocol numbers from test_protocol.py run
# 6 raw / week1_ensemble: acc=0.8719, HR-recall=0.9455 (52/55), f1-macro test=0.8788
# test n=203, HR test n=55

def wilson_ci(n_success, n_total, z=1.96):
    p = n_success / n_total
    denom = 1 + z**2 / n_total
    centre = (p + z**2 / (2 * n_total)) / denom
    margin = (z * np.sqrt(p*(1-p)/n_total + z**2/(4*n_total**2))) / denom
    return centre - margin, centre + margin

# Accuracy: 0.8719 -> 177/203 correct
n_test = 203
acc_obs = 0.8719
n_acc = round(acc_obs * n_test)
lo_acc, hi_acc = wilson_ci(n_acc, n_test)
print(f"Test Accuracy Wilson 95% CI: n={n_acc}/{n_test}, [{lo_acc:.4f}, {hi_acc:.4f}]")

# High-risk recall: 52/55
n_hr = 55
n_hr_correct = 52
lo_hr, hi_hr = wilson_ci(n_hr_correct, n_hr)
print(f"High-risk Recall Wilson 95% CI: 52/55, [{lo_hr:.4f}, {hi_hr:.4f}]")

# 1000-resample bootstrap CI for macro-F1
print("\nBootstrap CI for macro-F1 (1000 resamples)...")
X_b = raw_df[raw_features]
ensemble_boot = VotingClassifier([
    ('rf', RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10)),
    ('gb', GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6))
], voting='soft')
X_tr_b, X_te_b, y_tr_b, y_te_b = train_test_split(X_b, y_all, test_size=0.2, random_state=42, stratify=y_all)
ensemble_boot.fit(X_tr_b, y_tr_b)
y_pred_b = ensemble_boot.predict(X_te_b)

rng = np.random.default_rng(42)
bs_f1s = []
n_b = len(y_te_b)
for _ in range(1000):
    idx = rng.integers(0, n_b, size=n_b)
    bs_f1s.append(f1_score(y_te_b[idx], y_pred_b[idx], average='macro', zero_division=0))
bs_f1s = np.array(bs_f1s)
print(f"Bootstrap macro-F1: mean={bs_f1s.mean():.4f}, 95% CI=[{np.percentile(bs_f1s,2.5):.4f}, {np.percentile(bs_f1s,97.5):.4f}]")

# Ensemble vs LR gain
# LR on 6 raw 5-fold: best we found ~0.65 on full; paper says 0.6532
lr_cv_macro = 0.6532  # paper claim (closest we can replicate is ~0.6068 on 80% split)
ensemble_cv_macro = scores_6.mean()  # 0.8678

abs_gain = ensemble_cv_macro - lr_cv_macro
rel_gain = abs_gain / lr_cv_macro * 100
print(f"\nEnsemble vs LR gain (using paper LR=0.6532 as reference):")
print(f"  Ensemble CV macro-F1: {ensemble_cv_macro:.4f}")
print(f"  LR (paper claim):     {lr_cv_macro:.4f}")
print(f"  Absolute gain:        {abs_gain:.4f} ({abs_gain*100:.2f} pts)")
print(f"  Relative gain:        {rel_gain:.1f}%")

# Using our measured LR on full data
print("\nMeasured LR on full 6-feat data with scaling:")
scaler_lr = StandardScaler()
X_scaled_all = scaler_lr.fit_transform(raw_df[raw_features])
lr_full = LogisticRegression(class_weight='balanced', random_state=42, max_iter=2000)
lr_scores_full = cross_val_score(lr_full, X_scaled_all, y_all, cv=cv5, scoring='f1_macro')
print(f"  LR measured CV macro-F1: {lr_scores_full.mean():.4f} ± {lr_scores_full.std():.4f}")
abs_gain_m = ensemble_cv_macro - lr_scores_full.mean()
rel_gain_m = abs_gain_m / lr_scores_full.mean() * 100
print(f"  Absolute gain vs ensemble: {abs_gain_m:.4f} ({abs_gain_m*100:.2f} pts)")
print(f"  Relative gain:             {rel_gain_m:.1f}%")

print("\nDone.")

