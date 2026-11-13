import pandas as pd
import numpy as np
import sys
sys.path.append('src')
from dhs_enhanced_features import EnhancedDHSFeatures
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, confusion_matrix

raw_df = pd.read_csv('data/raw/Maternal-Health-Risk-Data-Set.csv')
raw_features = ['Age', 'SystolicBP', 'DiastolicBP', 'BS', 'BodyTemp', 'HeartRate']
enhancer = EnhancedDHSFeatures()
feat_names_22 = enhancer.get_feature_names()

# Check how state might have been assigned
# In Week1_DataPrep.ipynb:
# available_states = nfhs_df['States/UTs'].dropna().unique()
# df['States/UTs'] = np.random.choice(available_states, size=len(df))
# Let's check available states from NFHS_5_Factsheets_Data.xls if available
import os
if os.path.exists('data/raw/NFHS_5_Factsheets_Data.xls'):
    try:
        nfhs_xls = pd.read_excel('data/raw/NFHS_5_Factsheets_Data.xls')
        # find state column
        st_col = [c for c in nfhs_xls.columns if 'state' in str(c).lower()][0]
        avail_states_xls = nfhs_xls[st_col].dropna().unique().tolist()
    except Exception as e:
        avail_states_xls = list(enhancer.nfhs5_indicators.keys())
else:
    avail_states_xls = list(enhancer.nfhs5_indicators.keys())

# Also try the 15 states in enhancer.nfhs5_indicators
states_options = [
    ("enhancer_keys", list(enhancer.nfhs5_indicators.keys())),
    ("avail_states_xls", avail_states_xls),
    ("no_state", None)
]

le = LabelEncoder()
y = le.fit_transform(raw_df['RiskLevel'])

# Let's test different ensemble configs:
# 1) rf(150, balanced, depth 10) + gb(120, depth 6)
# 2) default rf(100) + default gb(100)
# 3) rf(100, random_state=42) + gb(100, random_state=42)
# 4) rf tuned from phase 2: rf(150, log2, depth 15) + gb(100, depth 7, lr 0.1)
models_to_test = {
    "week1_ensemble": VotingClassifier([
        ('rf', RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10)),
        ('gb', GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6))
    ], voting='soft'),
    "default_ensemble": VotingClassifier([
        ('rf', RandomForestClassifier(random_state=42)),
        ('gb', GradientBoostingClassifier(random_state=42))
    ], voting='soft'),
    "phase2_ensemble": VotingClassifier([
        ('rf', RandomForestClassifier(n_estimators=150, max_depth=15, max_features='log2', random_state=42)),
        ('gb', GradientBoostingClassifier(n_estimators=100, max_depth=7, learning_rate=0.1, random_state=42))
    ], voting='soft'),
    "simple_rf_gb": VotingClassifier([
        ('rf', RandomForestClassifier(n_estimators=100, random_state=42)),
        ('gb', GradientBoostingClassifier(n_estimators=100, random_state=42))
    ], voting='soft')
}

print("Searching across model configs and feature sets...")
for st_name, st_list in states_options:
    if st_list is not None:
        np.random.seed(42)
        st_assigned = np.random.choice(st_list, size=len(raw_df))
        feats_22 = []
        for (_, row), st in zip(raw_df.iterrows(), st_assigned):
            d = row.to_dict()
            d['State'] = st
            feats_22.append(enhancer.calculate_enhanced_features(d))
    else:
        feats_22 = []
        for _, row in raw_df.iterrows():
            d = row.to_dict()
            feats_22.append(enhancer.calculate_enhanced_features(d))
            
    df_22 = pd.DataFrame(feats_22, columns=feat_names_22)
    df_14 = df_22[feat_names_22[:14]]
    df_6 = raw_df[raw_features]
    
    for m_name, ens in models_to_test.items():
        # Check 22 feat test metrics
        X_train, X_test, y_train, y_test = train_test_split(df_22, y, test_size=0.2, random_state=42, stratify=y)
        ens.fit(X_train, y_train)
        y_pred = ens.predict(X_test)
        acc = accuracy_score(y_test, y_pred)
        
        high_idx = le.transform(['high risk'])[0]
        cm = confusion_matrix(y_test, y_pred)
        # recall of high risk
        rec = recall_score(y_test, y_pred, labels=[high_idx], average=None)[0]
        prec = precision_score(y_test, y_pred, labels=[high_idx], average=None)[0]
        
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        # Check cv on df_22
        cv_22 = cross_val_score(ens, df_22, y, cv=cv, scoring='f1_macro')
        
        print(f"[{st_name} | {m_name}] Test Acc: {acc:.4f}, HR Rec: {rec:.4f}, HR Prec: {prec:.4f}, 5-fold CV 22: {cv_22.mean():.4f} ± {cv_22.std():.4f}")
        
        if abs(acc - 0.837) < 0.01 or abs(cv_22.mean() - 0.8209) < 0.01:
            print(f"*** CLOSE MATCH FOUND with {st_name} and {m_name} ***")
            # compute ablation
            cv_6 = cross_val_score(ens, df_6, y, cv=cv, scoring='f1_macro').mean()
            cv_14 = cross_val_score(ens, df_14, y, cv=cv, scoring='f1_macro').mean()
            print(f"    Ablation 6: {cv_6:.4f}, 14: {cv_14:.4f}, 22: {cv_22.mean():.4f}")

