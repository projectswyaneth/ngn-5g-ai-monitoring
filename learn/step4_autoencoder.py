import numpy as np
import pandas as pd

folder = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP\Balanced TCP-IP Layer\Balanced TCP-IP Layer\120-sec-CSV"
train_df = pd.read_csv(folder + r"\Training\Training_120s.csv")
test_df  = pd.read_csv(folder + r"\Testing\Testing_120s.csv")

id_cols = ["Unnamed: 0", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp"]

def clean(df):
    df = df.drop(columns=id_cols)
    y = df["Label"]
    X = df.drop(columns=["Label"])
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)
    return X, y

X_train, y_train = clean(train_df)
X_test,  y_test  = clean(test_df)

useless = [c for c in X_train.columns if X_train[c].nunique() == 1]
X_train = X_train.drop(columns=useless)
X_test  = X_test.drop(columns=useless)

from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix, recall_score

X_normal = X_train[y_train == "Normal"]
print("normal training flows:", len(X_normal))




from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix, recall_score

# 1. keep ONLY normal flows for training
X_normal = X_train[y_train == "Normal"]
print("normal training flows:", len(X_normal))

# 2. squash huge numbers, then scale
sc = StandardScaler().fit(np.log1p(np.abs(X_normal)))
def prep(a):
    return np.clip(sc.transform(np.log1p(np.abs(a))), -8, 8)

A = prep(X_normal)     # normal data for training
B = prep(X_test)       # the exam (normal + attacks mixed)

# 3. train the autoencoder: input and target are the SAME
ae = MLPRegressor(hidden_layer_sizes=(32, 8, 32), max_iter=400, random_state=0)
ae.fit(A, A)

# 4. rebuilding error for each row
err_train = ((ae.predict(A) - A) ** 2).mean(1)
err_test  = ((ae.predict(B) - B) ** 2).mean(1)

# 5. threshold from normal data only
threshold = np.percentile(err_train, 95)
print("threshold:", round(threshold, 4))

alarm = err_test > threshold              # our guess: True = attack
truth = (y_test != "Normal").values       # the real answer

print(confusion_matrix(truth, alarm))
print("caught attacks :", round(recall_score(truth, alarm), 3))
print("false alarms   :", round(alarm[~truth].mean(), 3))