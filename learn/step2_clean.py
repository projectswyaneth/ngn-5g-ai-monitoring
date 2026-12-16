import numpy as np
import pandas as pd

path = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP\Balanced TCP-IP Layer\Balanced TCP-IP Layer\120-sec-CSV\Training\Training_120s.csv"
df = pd.read_csv(path)

# columns that say "who is talking" -> remove them
id_cols = ["Unnamed: 0", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp"]
df = df.drop(columns=id_cols)

y = df["Label"]
X = df.drop(columns=["Label"])
# find columns that never change
useless = []
for c in X.columns:
    if X[c].nunique() == 1:      # nunique = number of different values
        useless.append(c)

print("Useless columns:", useless)

X = X.drop(columns=useless)
X = X.replace([np.inf, -np.inf], np.nan)   # turn infinity into "empty"
print("Empty cells:", X.isna().sum().sum())
X = X.fillna(0)                             # fill empty cells with 0
print(X.shape, y.shape)