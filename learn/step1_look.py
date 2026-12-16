import pandas as pd

# 1. Put the path to ONE training CSV file here
path = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP\Balanced TCP-IP Layer\Balanced TCP-IP Layer\120-sec-CSV\Training\Training_120s.csv"

df = pd.read_csv(path)   # read the table into a "DataFrame"

print(df.shape)          # (number of rows, number of columns)
print(df.columns.tolist())
print(df.head())         # first 5 rows
print(df["Label"].value_counts())