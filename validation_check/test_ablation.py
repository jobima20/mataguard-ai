import pandas as pd
import numpy as np
import sys
sys.path.append('src')
from dhs_enhanced_features import EnhancedDHSFeatures
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

raw_df = pd.read_csv('data/raw/Maternal-Health-Risk-Data-Set.csv')
raw_features = ['Age', 'SystolicBP', 'DiastolicBP', 'BS', 'BodyTemp', 'HeartRate']
enhancer = EnhancedDHSFeatures()
feat_names_22 = enhancer.get_feature_names()

le = LabelEncoder()
y = le.fit_transform(raw_df['RiskLevel'])

# Let's check states assignment options:
# 1) random choice from 15 states with seed 42
np.random.seed(42)
st_15 = np.random.choice(list(enhancer.nfhs5_indicators.keys()), size=len(raw_df))
feats_22_rnd = []
for (_, r), st in zip(raw_df.iterrows(), st_15):
    d = r.to_dict()
    d['State'] = st
    feats_22_rnd.append(enhancer.calculate_enhanced_features(d))
df_22_rnd = pd.DataFrame(feats_22_rnd, columns=feat_names_22)
df_14_rnd = df_22_rnd[feat_names_22[:14]]
df_6 = raw_df[raw_features]

# 2) default state (Unknown)
feats_22_unk = []
for _, r in raw_df.iterrows():
    d = r.to_dict()
    feats_22_unk.append(enhancer.calculate_enhanced_features(d))
df_22_unk = pd.DataFrame(feats_22_unk, columns=feat_names_22)
df_14_unk = df_22_unk[feat_names_22[:14]]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

candidate_models = {
    "rf_default": RandomForestClassifier(random_state=42),
    "rf_week1": RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10),
    "rf_100_depth10": RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10),
    "gb_default": GradientBoostingClassifier(random_state=42),
    "gb_week1": GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6),
    "ensemble_week1": VotingClassifier([
        ('rf', RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10)),
        ('gb', GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6))
    ], voting='soft'),
    "ensemble_defaults": VotingClassifier([
        ('rf', RandomForestClassifier(random_state=42)),
        ('gb', GradientBoostingClassifier(random_state=42))
    ], voting='soft'),
    "ensemble_phase2": VotingClassifier([
        ('rf', RandomForestClassifier(n_estimators=150, max_depth=15, max_features='log2', random_state=42)),
        ('gb', GradientBoostingClassifier(n_estimators=100, max_depth=7, learning_rate=0.1, random_state=42))
    ], voting='soft')
}

print("Testing candidate models on 6 raw features:")
for m_name, model in candidate_models.items():
    s6 = cross_val_score(model, df_6, y, cv=cv, scoring='f1_macro')
    print(f"{m_name:18}: 6 raw = {s6.mean():.4f} ± {s6.std():.4f}")

print("\nTesting on 14 and 22 features (rnd vs unk):")
for m_name in ["rf_default", "rf_week1", "ensemble_week1", "ensemble_defaults", "ensemble_phase2"]:
    m = candidate_models[m_name]
    s14_rnd = cross_val_score(m, df_14_rnd, y, cv=cv, scoring='f1_macro').mean()
    s22_rnd = cross_val_score(m, df_22_rnd, y, cv=cv, scoring='f1_macro').mean()
    s14_unk = cross_val_score(m, df_14_unk, y, cv=cv, scoring='f1_macro').mean()
    s22_unk = cross_val_score(m, df_22_unk, y, cv=cv, scoring='f1_macro').mean()
    print(f"{m_name:18}: [rnd] 14={s14_rnd:.4f}, 22={s22_rnd:.4f} | [unk] 14={s14_unk:.4f}, 22={s22_unk:.4f}")

