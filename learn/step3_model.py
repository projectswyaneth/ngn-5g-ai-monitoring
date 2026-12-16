import numpy as np
import pandas as pd

folder = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP\Balanced TCP-IP Layer\Balanced TCP-IP Layer\120-sec-CSV"
train_df = pd.read_csv(folder + r"\Training\Training_120s.csv")
test_df  = pd.read_csv(folder + r"\Testing\Testing_120s.csv")

id_cols = ["Unnamed: 0", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp"]

# a cleaning "machine": give it a table, get back X and y
def clean(df):
    df = df.drop(columns=id_cols)
    y = df["Label"]
    X = df.drop(columns=["Label"])
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)
    return X, y

X_train, y_train = clean(train_df)
X_test,  y_test  = clean(test_df)

# useless columns: decide using TRAINING data only, then remove from both
useless = [c for c in X_train.columns if X_train[c].nunique() == 1]
X_train = X_train.drop(columns=useless)
X_test  = X_test.drop(columns=useless)

print("Train:", X_train.shape, " Test:", X_test.shape)

from sklearn.preprocessing import LabelEncoder

le = LabelEncoder()
le.fit(y_train)                    # learn the list of labels from training data
y_train_n = le.transform(y_train)  # words -> numbers
y_test_n  = le.transform(y_test)   # same mapping for the test data

print(list(le.classes_))
print(y_train[:5].tolist(), "->", y_train_n[:5].tolist())

from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import f1_score

# scaler + model joined into one "pipeline"
lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))

lr.fit(X_train, y_train_n)          # LEARN from the training data
pred = lr.predict(X_test)           # guess the answers for the exam

print("LR macro F1:", round(f1_score(y_test_n, pred, average="macro"), 3))

from sklearn.ensemble import RandomForestClassifier

rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X_train, y_train_n)
pred_rf = rf.predict(X_test)
print("RF macro F1:", round(f1_score(y_test_n, pred_rf, average="macro"), 3))

from xgboost import XGBClassifier

xgb = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                    random_state=42)
xgb.fit(X_train, y_train_n)
pred_xgb = xgb.predict(X_test)
print("XGB macro F1:", round(f1_score(y_test_n, pred_xgb, average="macro"), 3))

from sklearn.metrics import classification_report, confusion_matrix

print(confusion_matrix(y_test_n, pred_xgb))
print(classification_report(y_test_n, pred_xgb, target_names=le.classes_))

import matplotlib.pyplot as plt

imp = pd.Series(xgb.feature_importances_, index=X_train.columns)
imp = imp.sort_values(ascending=False).head(12)
print(imp)

imp[::-1].plot.barh(figsize=(8, 5))
plt.title("Top 12 features - XGBoost")
plt.tight_layout()
plt.savefig("learn/features.png", dpi=120)
print("saved learn/features.png")

# ---- leakage test: keep the IDs this time ----
both = pd.concat([train_df, test_df], ignore_index=True)   # stack the two tables
n_train = len(train_df)                                    # remember where to cut

both = both.drop(columns=["Unnamed: 0", "Timestamp"])
y_both = both["Label"]
X_both = both.drop(columns=["Label"])

for c in X_both.columns:                 # encode ONCE, on all the data together
    if X_both[c].dtype == object:
        X_both[c] = X_both[c].astype("category").cat.codes
X_both = X_both.replace([np.inf, -np.inf], np.nan).fillna(0)

Xtr2 = X_both[:n_train]                  # first 1302 rows = train
Xte2 = X_both[n_train:]                  # the rest = test

xgb2 = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42)
xgb2.fit(Xtr2, y_train_n)
pred2 = xgb2.predict(Xte2)
print("XGB WITH IPs/ports:", round(f1_score(y_test_n, pred2, average="macro"), 3))
print("XGB WITHOUT (real) :", round(f1_score(y_test_n, pred_xgb, average="macro"), 3))