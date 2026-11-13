import pandas as pd
import numpy as np
import sys
sys.path.append('src')
from dhs_enhanced_features import EnhancedDHSFeatures
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, classification_report

# Load raw UCI dataset
raw_df = pd.read_csv('data/raw/Maternal-Health-Risk-Data-Set.csv')
print("Raw df shape:", raw_df.shape)
print("Columns:", raw_df.columns.tolist())

# Check how features can be constructed
# 1) 6 raw vitals
raw_features = ['Age', 'SystolicBP', 'DiastolicBP', 'BS', 'BodyTemp', 'HeartRate']

# Let's check EnhancedDHSFeatures
enhancer = EnhancedDHSFeatures()
print("Enhanced feature names (22):", enhancer.get_feature_names())

# How were features generated?
# Case A: row by row with State not provided (or default 'Unknown')
feat_list_default = []
for _, row in raw_df.iterrows():
    d = row.to_dict()
    feat_list_default.append(enhancer.calculate_enhanced_features(d))
X_22_default = pd.DataFrame(feat_list_default, columns=enhancer.get_feature_names())

# Case B: Was State assigned randomly as in Week1_DataPrep?
# In Week1_DataPrep.ipynb:
# np.random.seed(42)
# available_states = ...
# df['States/UTs'] = np.random.choice(available_states, size=len(df))
# Let's check states in enhancer.nfhs5_indicators:
states_list = list(enhancer.nfhs5_indicators.keys())
np.random.seed(42)
random_states = np.random.choice(states_list, size=len(raw_df))
feat_list_random = []
for (_, row), st in zip(raw_df.iterrows(), random_states):
    d = row.to_dict()
    d['State'] = st
    feat_list_random.append(enhancer.calculate_enhanced_features(d))
X_22_random = pd.DataFrame(feat_list_random, columns=enhancer.get_feature_names())

print("Testing models...")
le = LabelEncoder()
y = le.fit_transform(raw_df['RiskLevel'])
print("Label mapping:", dict(zip(le.classes_, le.transform(le.classes_))))

# Models: soft voting RF + GB
# In Week1_DataPrep:
# rf: n_estimators=150, class_weight='balanced', random_state=42, max_depth=10
# gb: n_estimators=120, random_state=42, max_depth=6
# voting: soft
rf = RandomForestClassifier(n_estimators=150, class_weight='balanced', random_state=42, max_depth=10)
gb = GradientBoostingClassifier(n_estimators=120, random_state=42, max_depth=6)
ensemble = VotingClassifier([('rf', rf), ('gb', gb)], voting='soft')

# Also test standard RF/GB params if any
# Let's test 80/20 split on raw_df
for case_name, X_curr in [("6 raw", raw_df[raw_features]), 
                         ("14 feat default", X_22_default[enhancer.get_feature_names()[:14]]),
                         ("22 feat default", X_22_default),
                         ("14 feat random", X_22_random[enhancer.get_feature_names()[:14]]),
                         ("22 feat random", X_22_random)]:
    X_train, X_test, y_train, y_test = train_test_split(X_curr, y, test_size=0.2, random_state=42, stratify=y)
    ensemble.fit(X_train, y_train)
    y_pred = ensemble.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1_m = f1_score(y_test, y_pred, average='macro')
    # high-risk is class 0 or class 'high risk'
    high_idx = le.transform(['high risk'])[0]
    rec_high = recall_score(y_test, y_pred, labels=[high_idx], average=None)[0]
    prec_high = precision_score(y_test, y_pred, labels=[high_idx], average=None)[0]
    
    # 5-fold CV macro F1
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(ensemble, X_curr, y, cv=cv, scoring='f1_macro')
    
    print(f"\n--- {case_name} ---")
    print(f"Test Acc: {acc:.4f}, Test F1-macro: {f1_m:.4f}, High Risk Rec: {rec_high:.4f}, High Risk Prec: {prec_high:.4f}")
    print(f"5-fold CV F1-macro: {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

