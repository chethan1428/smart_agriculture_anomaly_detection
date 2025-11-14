import pandas as pd
from sklearn.ensemble import IsolationForest
from train_utils import load_and_preprocess, plot_anomalies

CSV = "../data/sensor_data.csv"

df, Xs, _ = load_and_preprocess(CSV)
model = IsolationForest(contamination=0.05, random_state=42)
df['anomaly_if'] = model.fit_predict(Xs)
df['anomaly_if'] = df['anomaly_if'].map({1: "Normal", -1: "Anomaly"})
df.to_csv("../data/if_results.csv", index=False)
print("Saved:", "../data/if_results.csv")
try:
    plot_anomalies(df, 'SoilMoisture', 'anomaly_if')
except Exception:
    pass
