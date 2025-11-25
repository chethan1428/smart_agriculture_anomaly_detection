import os
import json
import time
from pathlib import Path
from collections import deque
import joblib
import numpy as np
import pandas as pd
import paho.mqtt.client as mqtt

from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest

# ------------------------
# Config
# ------------------------
BROKER = "localhost"
TOPIC = "smartfarm/data"

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODELS_DIR = ROOT / "models"
DATA_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

OUTCSV = DATA_DIR / "live_results.csv"
RAW_CSV = DATA_DIR / "sensor_data.csv"

SCALER_PATH = MODELS_DIR / "scaler_if.joblib"
IF_MODEL_PATH = MODELS_DIR / "if_model.joblib"
IF_SCORE_THRESH_PATH = MODELS_DIR / "if_score_threshold.joblib"

# buffer and training params
WINDOW = 400         # rolling buffer kept in memory
BUFFER_TO_TRAIN = 200  # initial samples to train on
BASELINE_MIN = BUFFER_TO_TRAIN

FEATURE_COLS = ["Temperature", "Humidity", "SoilMoisture", "LDR"]

buf = deque(maxlen=WINDOW)
trained = False

# ensure CSV header
HEADER = ["Timestamp","Temperature","Humidity","SoilMoisture","LDR","PumpStatus","SensorFault",
          "AnomalyIF","AnomalyType","Solution","IF_raw_pred","IF_score","RuleSoilAnom"]
if not OUTCSV.exists():
    pd.DataFrame(columns=HEADER).to_csv(OUTCSV, index=False)

if not RAW_CSV.exists():
    pd.DataFrame(columns=["Timestamp","Temperature","Humidity","SoilMoisture","LDR","PumpStatus","SensorFault"]).to_csv(RAW_CSV, index=False)

# ------------------------
# Helper: Solutions mapping
# ------------------------
def solution_for(kind: str) -> str:
    SOL = {
        "Soil Moisture Low":  "Start irrigation or check pump.",
        "Soil Moisture High": "Stop irrigation; check drainage.",
        "Temperature High":   "Use shade nets; increase watering.",
        "Temperature Low":    "Cover plants; protect from cold nights.",
        "Humidity High":      "Increase ventilation; monitor disease risk.",
        "Humidity Low":       "Use misting; slightly increase irrigation.",
        "Light Low":          "Low sunlight — adjust shade or reposition plants.",
        "Light High":         "Too much light — consider shading during peak hours.",
        "Sensor Fault":       "Check wiring / replace sensor.",
        "Unknown":            "Inspect field and sensor telemetry."
    }
    return SOL.get(kind, SOL["Unknown"])

# ------------------------
# Improved classifier
# ------------------------
import numpy as _np  # internal alias for classifier

def classify_anomaly_type(df_tail: pd.DataFrame) -> str:
    """
    Improved classifier:
    - Impossible-range & flatline -> Sensor Fault
    - Deterministic rules (soil/temp/humidity/ldr thresholds)
    - Fallback: compute z-scores vs recent baseline and pick the feature with largest deviation
    """
    cols = ["SoilMoisture","Temperature","Humidity","LDR"]
    for c in cols:
        if c not in df_tail.columns:
            return "Unknown"

    try:
        row = df_tail.iloc[-1]
        sm = float(row.SoilMoisture)
        t  = float(row.Temperature)
        h  = float(row.Humidity)
        ldr = float(row.LDR)
    except Exception:
        return "Unknown"

    # impossible / unrealistic ranges -> sensor fault
    if not (0 <= sm <= 100) or not (0 <= ldr <= 100):
        return "Sensor Fault"
    if not (-20 <= t <= 80) or not (0 <= h <= 100):
        return "Sensor Fault"

    # flatline checks
    if len(df_tail) >= 10:
        if df_tail['SoilMoisture'].tail(10).std() == 0:
            return "Sensor Fault"
        if df_tail['Temperature'].tail(10).std() == 0:
            return "Sensor Fault"
        if df_tail['Humidity'].tail(10).std() == 0:
            return "Sensor Fault"
        if df_tail['LDR'].tail(10).std() == 0:
            return "Sensor Fault"

    # deterministic rules
    if sm < 30:
        return "Soil Moisture Low"
    if sm > 85:
        return "Soil Moisture High"
    if t > 40:
        return "Temperature High"
    if t < 12:
        return "Temperature Low"
    if h > 90:
        return "Humidity High"
    if h < 20:
        return "Humidity Low"
    if ldr < 20:
        return "Light Low"
    if ldr > 95:
        return "Light High"

    # fallback: z-score vs recent baseline
    N = min(len(df_tail), 60)
    window = df_tail.tail(N)[cols].astype(float)

    stds = window.std(ddof=0)
    if (stds == 0).all():
        return "Unknown"

    means = window.mean()
    latest_vals = window.iloc[-1].values.astype(float)

    z = []
    for i, c in enumerate(cols):
        s = stds[c]
        if s == 0 or _np.isnan(s):
            z.append(0.0)
        else:
            z.append((latest_vals[i] - means[c]) / s)

    abs_z = _np.abs(z)
    idx = int(_np.argmax(abs_z))
    feature = cols[idx]
    zval = z[idx]

    if feature == "SoilMoisture":
        return "Soil Moisture Low" if zval < 0 else "Soil Moisture High"
    if feature == "Temperature":
        return "Temperature High" if zval > 0 else "Temperature Low"
    if feature == "Humidity":
        return "Humidity High" if zval > 0 else "Humidity Low"
    if feature == "LDR":
        return "Light Low" if zval < 0 else "Light High"

    return "Unknown"

# ------------------------
# CSV append helper
# ------------------------
def append_row_csv(d: dict):
    # ensure all header keys exist
    out = {k: d.get(k, "") for k in HEADER}
    pd.DataFrame([out]).to_csv(OUTCSV, index=False, mode="a", header=False)

# ------------------------
# MQTT callbacks
# ------------------------
def on_connect(client, userdata, flags, rc):
    print("Connected to broker (rc={}), subscribing to {}".format(rc, TOPIC))
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    global trained
    try:
        payload = json.loads(msg.payload.decode())
    except Exception as e:
        print("Invalid JSON payload:", e)
        return

    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    record = {
        "Timestamp": ts,
        "Temperature": payload.get("Temperature", np.nan),
        "Humidity": payload.get("Humidity", np.nan),
        "SoilMoisture": payload.get("SoilMoisture", np.nan),
        "LDR": payload.get("LDR", np.nan),
        "PumpStatus": int(payload.get("PumpStatus", 0)),
        "SensorFault": int(payload.get("SensorFault", 0))
    }

    # write raw record
    try:
        pd.DataFrame([record]).to_csv(RAW_CSV, index=False, mode="a", header=not Path(RAW_CSV).exists())
    except Exception:
        pass

    # if sensor reports explicit fault -> short-circuit
    if int(record["SensorFault"]) == 1:
        out = {
            **record,
            "AnomalyIF": "SensorFault",
            "AnomalyType": "Sensor Fault",
            "Solution": solution_for("Sensor Fault"),
            "IF_raw_pred": "",
            "IF_score": "",
            "RuleSoilAnom": ""
        }
        append_row_csv(out)
        print("SensorFault logged:", out)
        return

    # append to buffer and possibly train
    buf.append(record)
    df = pd.DataFrame(list(buf))

    # if not trained and buffer large enough, train scaler + IF
    if (not trained) and len(df) >= BUFFER_TO_TRAIN:
        try:
            print("Training IsolationForest on initial buffer (n={})...".format(len(df)))
            train_df = df[FEATURE_COLS].astype(float).dropna()
            # scaler
            scaler = StandardScaler().fit(train_df.values)
            joblib.dump(scaler, SCALER_PATH)
            Xs = scaler.transform(train_df.values)
            # Isolation Forest (sensitivity tuned for demo)
            if_model = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
            if_model.fit(Xs)
            joblib.dump(if_model, IF_MODEL_PATH)
            # score threshold (percentile based)
            scores = if_model.decision_function(Xs)
            score_threshold = float(np.percentile(scores, 5.0))
            joblib.dump(score_threshold, IF_SCORE_THRESH_PATH)
            print("Training complete. IF score threshold (5th pct):", score_threshold)
            print("IF decision score stats — mean:{:.4f} std:{:.4f} min:{:.4f} max:{:.4f}".format(
                scores.mean(), scores.std(), scores.min(), scores.max()))
            trained = True
        except Exception as e:
            print("Training failed:", e)
            trained = False

    # if not trained yet, write warmup row
    if not trained:
        out = {
            **record,
            "AnomalyIF": "Training",
            "AnomalyType": "-",
            "Solution": "Models warming up",
            "IF_raw_pred": "",
            "IF_score": "",
            "RuleSoilAnom": ""
        }
        append_row_csv(out)
        print("Warming up... buffer size:", len(buf))
        return

    # inference (trained)
    try:
        scaler = joblib.load(SCALER_PATH)
        if_model = joblib.load(IF_MODEL_PATH)
        score_threshold = joblib.load(IF_SCORE_THRESH_PATH)
    except Exception as e:
        print("Model load failed:", e)
        # fallback to training state
        out = {
            **record,
            "AnomalyIF": "Error",
            "AnomalyType": "ModelLoadError",
            "Solution": "Restart or retrain models",
            "IF_raw_pred": "",
            "IF_score": "",
            "RuleSoilAnom": ""
        }
        append_row_csv(out)
        return

    # prepare features
    try:
        X_raw = np.array([[float(record[c]) for c in FEATURE_COLS]], dtype=float)
    except Exception:
        X_raw = np.array([[np.nan]*len(FEATURE_COLS)])

    Xs = scaler.transform(X_raw)
    score = float(if_model.decision_function(Xs)[0])
    pred_raw = int(if_model.predict(Xs)[0])  # 1 normal, -1 anomaly

    # rule-based soil anomaly fallback
    rule_soil = False
    try:
        rule_soil = (float(record["SoilMoisture"]) < 30)
    except Exception:
        rule_soil = False

    # decide anomaly using score threshold OR rule
    is_if_anom = (score < float(score_threshold))
    is_anom = bool(is_if_anom or rule_soil)
    label = "Anomaly" if is_anom else "Normal"

    # determine human-friendly type
    anom_type = "-"
    sol = ""
    if is_anom:
        # compute using last few rows (bigger baseline)
        tail = df.tail(60)
        anom_type = classify_anomaly_type(tail)
        sol = solution_for(anom_type)

    out = {
        **record,
        "AnomalyIF": label,
        "AnomalyType": anom_type,
        "Solution": sol,
        "IF_raw_pred": pred_raw,
        "IF_score": score,
        "RuleSoilAnom": int(rule_soil)
    }

    append_row_csv(out)

    # debug prints for tuning
    try:
        print("INFER -> pred:", pred_raw, "score:", round(score,4), "threshold:", round(float(score_threshold),4),
              "rule_soil:", rule_soil, "->", label, "| type:", anom_type)
    except Exception:
        print("INFER -> result logged")

# ------------------------
# Main: start MQTT loop
# ------------------------
if __name__ == "__main__":
    print("Starting live anomaly detector ->", OUTCSV)
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, 1883, 60)
    client.loop_forever()