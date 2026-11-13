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

# Let's test Logistic Regression baseline on 6 features, 14 features, 22 features
# with StandardScaler
scaler = StandardScaler()

for name, X_curr in [("6 raw", raw_df[raw_features])]:
    X_scaled = scaler.fit_transform(X_curr)
    # Check LogisticRegression CV
    for c_val in [1.0, 0.1, 10.0]:
        for penalty in ['l2', None]:
            for cw in [None, 'balanced']:
                lr = LogisticRegression(class_weight=cw, random_state=42, max_iter=1000, C=c_val, penalty=penalty)
                cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
                scores = cross_val_score(lr, X_scaled, y, cv=cv, scoring='f1_macro')
                if abs(scores.mean() - 0.6532) < 0.01:
                    print(f"LR MATCH: cw={cw}, C={c_val}, penalty={penalty}: {scores.mean():.4f} ± {scores.std():.4f}")

# Also test LR without scaling or with unscaled
for name, X_curr in [("6 raw", raw_df[raw_features])]:
    for cw in [None, 'balanced']:
        lr = LogisticRegression(class_weight=cw, random_state=42, max_iter=1000)
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        scores = cross_val_score(lr, X_curr, y, cv=cv, scoring='f1_macro')
        if abs(scores.mean() - 0.6532) < 0.01:
            print(f"LR unscaled MATCH: cw={cw}: {scores.mean():.4f} ± {scores.std():.4f}")

# Also check CV on X_train only (e.g. 5-fold CV inside the 80% train split)
X_train_raw, X_test_raw, y_train, y_test = train_test_split(raw_df[raw_features], y, test_size=0.2, random_state=42, stratify=y)
X_train_scaled = scaler.fit_transform(X_train_raw)
for cw in [None, 'balanced']:
    lr = LogisticRegression(class_weight=cw, random_state=42, max_iter=1000)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(lr, X_train_scaled, y_train, cv=cv, scoring='f1_macro')
    print(f"LR on train split: cw={cw}: {scores.mean():.4f} ± {scores.std():.4f}")

