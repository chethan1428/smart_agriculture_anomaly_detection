import paho.mqtt.client as mqtt
import json, time
import numpy as np
import pandas as pd
from pathlib import Path
from collections import deque
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest

BROKER = "localhost"
TOPIC  = "smartfarm/data"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTCSV = DATA_DIR / "live_results.csv"

WINDOW = 200
BASELINE_MIN = 80

buf = deque(maxlen=WINDOW)
scaler = None
iforest = None

def solution_for(kind: str) -> str:
    SOL = {
        "Soil Moisture Low":  "Start irrigation or drip; add mulching to reduce evaporation.",
        "Soil Moisture High": "Stop irrigation; check drainage; consider raised beds.",
        "Temperature High":   "Use shade nets; increase irrigation; mulch to cool soil.",
        "Temperature Low":    "Cover with poly sheets; biomass burning; heaters for orchards.",
        "Humidity High":      "Increase ventilation; consider fungicide if risk persists.",
        "Humidity Low":       "Use misting/fogging; slightly increase irrigation.",
        "Sensor Fault":       "Check wiring/probe; recalibrate or replace sensor.",
        "Unknown":            "Inspect field; verify sensors."
    }
    return SOL.get(kind, SOL["Unknown"])

def classify_anomaly_type(df_tail: pd.DataFrame) -> str:
    row = df_tail.iloc[-1]
    sm, t, h = row.SoilMoisture, row.Temperature, row.Humidity

    # Out-of-range impossible
    if not (0 <= sm <= 100) or not (-10 <= t <= 80) or not (0 <= h <= 100):
        return "Sensor Fault"

    # Flatline (last 10 samples)
    if len(df_tail) >= 10:
        if df_tail['SoilMoisture'].tail(10).std() == 0 \
        or df_tail['Temperature'].tail(10).std() == 0 \
        or df_tail['Humidity'].tail(10).std() == 0:
            return "Sensor Fault"

    # Environmental quick tags
    if sm < 30:  return "Soil Moisture Low"
    if sm > 85:  return "Soil Moisture High"
    if t > 40:   return "Temperature High"
    if t < 12:   return "Temperature Low"
    if h > 90:   return "Humidity High"
    if h < 25:   return "Humidity Low"
    return "Unknown"

def append_row(d: dict):
    write_header = not OUTCSV.exists() or OUTCSV.stat().st_size == 0
    pd.DataFrame([d]).to_csv(OUTCSV, index=False, mode="a", header=write_header)

def on_message(client, userdata, msg):
    global scaler, iforest
    payload = json.loads(msg.payload.decode())
    record = {
        "Timestamp":    time.strftime("%Y-%m-%d %H:%M:%S"),
        "SoilMoisture": float(payload.get("SoilMoisture", np.nan)),
        "Temperature":  float(payload.get("Temperature",  np.nan)),
        "Humidity":     float(payload.get("Humidity",     np.nan)),
        "PumpStatus":   int(payload.get("PumpStatus", 0)),
    }
    buf.append(record)
    df = pd.DataFrame(list(buf))

    label = "Normal"
    kind  = "Unknown"
    sol   = ""

    if len(df) >= BASELINE_MIN:
        X = df[["SoilMoisture","Temperature","Humidity"]].values
        if scaler is None:
            scaler = StandardScaler().fit(X)
        Xs = scaler.transform(X)
        if iforest is None:
            iforest = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
            iforest.fit(Xs)
        pred = iforest.predict([Xs[-1]])[0]  # 1 or -1
        label = "Normal" if pred == 1 else "Anomaly"
        if label == "Anomaly":
            kind = classify_anomaly_type(df.tail(20))
            sol  = solution_for(kind)

    out = {**record, "AnomalyIF": label, "AnomalyType": kind, "Solution": sol}
    append_row(out)
    print(out)

if __name__ == "__main__":
    print("Live anomaly →", OUTCSV)
    c = mqtt.Client()
    c.on_message = on_message
    c.connect(BROKER, 1883, 60)
    c.subscribe(TOPIC)
    c.loop_forever()
