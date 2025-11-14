import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import time

st.set_page_config(page_title="Smart Agriculture Anomaly Detection", layout="wide")
st.title("🌱 Smart Agriculture - IoT Anomaly Detection Dashboard")

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LIVE_FILE = DATA_DIR / "live_results.csv"
RAW_FILE  = DATA_DIR / "sensor_data.csv"

def load_any():
    path = LIVE_FILE if LIVE_FILE.exists() else RAW_FILE
    if not path.exists():
        return pd.DataFrame(), path
    # read with retry (file may be appended)
    for _ in range(2):
        try:
            return pd.read_csv(path), path
        except Exception:
            time.sleep(0.2)
    return pd.read_csv(path), path

df, used_path = load_any()
st.caption(f"Reading file: {used_path}")

if df.empty:
    st.warning("No data yet. Start your MQTT scripts or simulator.")
    st.stop()

# Latest metrics
c1, c2, c3, c4 = st.columns(4)
c1.metric("🌡️ Temp (°C)",  f"{df['Temperature'].iloc[-1]:.1f}" if pd.notna(df['Temperature'].iloc[-1]) else "NA")
c2.metric("💧 Soil (%)",    f"{df['SoilMoisture'].iloc[-1]:.1f}" if pd.notna(df['SoilMoisture'].iloc[-1]) else "NA")
c3.metric("💨 Humidity (%)",f"{df['Humidity'].iloc[-1]:.1f}" if pd.notna(df['Humidity'].iloc[-1]) else "NA")
if "PumpStatus" in df.columns:
    c4.metric("🔌 Pump", "ON" if df["PumpStatus"].iloc[-1] == 1 else "OFF")

# Anomaly panel
if "AnomalyIF" in df.columns:
    st.subheader("🚨 Anomaly Status")
    st.write(f"**Current:** {df['AnomalyIF'].iloc[-1]}")
    if "AnomalyType" in df.columns and "Solution" in df.columns:
        st.write(f"**Type:** {df['AnomalyType'].iloc[-1]}")
        st.info(f"✅ Recommended Action: {df['Solution'].iloc[-1]}")

# Plots
st.subheader("📈 Trends")
for feature in ["SoilMoisture","Temperature","Humidity"]:
    if feature not in df.columns: continue
    fig, ax = plt.subplots(figsize=(8,3))
    ax.plot(df[feature].values, label=feature)
    if "AnomalyIF" in df.columns:
        an_idx = df.index[df["AnomalyIF"]=="Anomaly"]
        ax.scatter(an_idx, df.loc[an_idx, feature], label="Anomaly", s=20)
    ax.set_title(f"{feature} over time")
    ax.set_xlabel("Samples")
    ax.set_ylabel(feature)
    ax.legend()
    st.pyplot(fig)
