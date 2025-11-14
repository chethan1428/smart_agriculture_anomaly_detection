import pandas as pd
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt

FEATURES = ['SoilMoisture','Temperature','Humidity']

def load_and_preprocess(csv_path: str):
    df = pd.read_csv(csv_path)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[FEATURES])
    return df, X_scaled, scaler

def plot_anomalies(df, col, anomaly_col):
    plt.figure(figsize=(10,4))
    plt.plot(df[col].values, label=col)
    an_idx = df.index[df[anomaly_col]=="Anomaly"]
    plt.scatter(an_idx, df.loc[an_idx, col], label="Anomaly")
    plt.legend()
    plt.title(f"{col} with Anomalies")
    plt.show()
