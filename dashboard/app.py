# dashboard/app.py
import streamlit as st
import pandas as pd
import os
import matplotlib.pyplot as plt

st.set_page_config(page_title="Smart Agriculture Dashboard", page_icon="🌾", layout="wide")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_FILE = os.path.join(ROOT, "data", "live_results.csv")

st.title("🌾 Smart Agriculture – Real-Time Monitoring Dashboard")
st.caption("Streaming sensor data → Isolation Forest anomaly detection → Live visualization")

if not os.path.exists(DATA_FILE):
    st.warning("No data available yet. Start the simulator and the live anomaly script.")
    st.stop()

@st.cache_data(ttl=2)
def load_data(path):
    # use on_bad_lines='warn' to skip malformed rows and not crash
    try:
        df = pd.read_csv(path, on_bad_lines="warn")
    except Exception as e:
        raise
    return df

# Safe load
try:
    df = load_data(DATA_FILE)
except Exception as e:
    st.error(f"Data loading error: {e}")
    st.stop()

if df.empty:
    st.warning("Waiting for data...")
    st.stop()

# Ensure expected columns (if missing, create with defaults)
expected_cols = [
    "Timestamp","Temperature","Humidity","SoilMoisture","LDR",
    "PumpStatus","SensorFault","AnomalyIF","AnomalyType","Solution",
    "IF_raw_pred","IF_score","RuleSoilAnom"
]
for c in expected_cols:
    if c not in df.columns:
        df[c] = pd.NA

# Work with last 200 rows for plotting
df = df.tail(200).reset_index(drop=True)
latest = df.iloc[-1]

# --- Metric cards ---
col1, col2, col3, col4, col5 = st.columns(5)

def metric_card(col, title, value, unit=""):
    with col:
        st.markdown(
            f"""
            <div style="
                background-color:black;
                padding: 12px;
                border-radius: 10px;
                box-shadow: 0px 2px 6px rgba(0,0,0,0.08);
            ">
                <h5 style="margin:0;color:#e63946;font-weight:600;">{title}</h5>
                <h2 style="margin:0;">{value} {unit}</h2>
            </div>
            """,
            unsafe_allow_html=True,
        )

# safe formatting helpers
def fmt_num(x, prec=1, fallback="--"):
    try:
        if pd.isna(x):
            return fallback
        return f"{float(x):.{prec}f}"
    except:
        return fallback

metric_card(col1, "Temperature (°C)", fmt_num(latest["Temperature"], 1), "°C")
metric_card(col2, "Humidity (%)", fmt_num(latest["Humidity"], 0), "%")
metric_card(col3, "Soil Moisture (%)", fmt_num(latest["SoilMoisture"], 0), "%")
metric_card(col4, "Light (LDR %)", fmt_num(latest["LDR"], 0), "%")
pump_status = "ON" if str(latest["PumpStatus"]) in ["1", "True", "true"] else "OFF"
metric_card(col5, "Pump Status", pump_status, "")

st.markdown("## 🔍 Anomaly Status")
an_label = str(latest.get("AnomalyIF", ""))
an_type = str(latest.get("AnomalyType", "-"))
an_solution = str(latest.get("Solution", ""))

if an_label.lower() in ["sensorfault", "sensor fault", "sensorfault", "sensorfault"]:
    st.error("🚨 Sensor Fault detected — check wiring or replace sensor.")
elif an_label.lower() in ["anomaly", "true"]:
    st.error(f"⚠ Anomaly detected — Type: *{an_type}*")
    if an_solution and an_solution != "nan":
        st.info(f"💡 Suggested action: *{an_solution}*")
else:
    st.success("✅ Normal operation")

# --- Trends ---
st.markdown("## 📈 Sensor Trends (last 200 samples)")
left, right = st.columns(2)

with left:
    fig, ax = plt.subplots()
    if "Temperature" in df.columns:
        ax.plot(df["Temperature"].astype(float).values, marker='o', markersize=3, label="Temperature")
    ax.set_title("Temperature")
    ax.set_ylabel("°C")
    ax.grid(True)
    st.pyplot(fig)

with right:
    fig2, ax2 = plt.subplots()
    if "SoilMoisture" in df.columns:
        ax2.plot(df["SoilMoisture"].astype(float).values, marker='o', markersize=3, label="SoilMoisture", color="orange")
    ax2.set_title("Soil Moisture")
    ax2.set_ylabel("%")
    ax2.grid(True)
    st.pyplot(fig2)

left2, right2 = st.columns(2)
with left2:
    fig3, ax3 = plt.subplots()
    if "LDR" in df.columns:
        ax3.plot(df["LDR"].astype(float).values, marker='o', markersize=3, label="LDR", color="green")
    ax3.set_title("Light (LDR)")
    ax3.set_ylabel("%")
    ax3.grid(True)
    st.pyplot(fig3)

with right2:
    fig4, ax4 = plt.subplots()
    if "Humidity" in df.columns:
        ax4.plot(df["Humidity"].astype(float).values, marker='o', markersize=3, label="Humidity", color="purple")
    ax4.set_title("Humidity")
    ax4.set_ylabel("%")
    ax4.grid(True)
    st.pyplot(fig4)

# --- IF score histogram (helps tuning) ---
st.markdown("## 📊 IF Decision Score (for tuning)")
if "IF_score" in df.columns:
    try:
        scores = pd.to_numeric(df["IF_score"], errors="coerce").dropna()
        if not scores.empty:
            fig5, ax5 = plt.subplots()
            ax5.hist(scores, bins=30)
            ax5.set_title("IsolationForest decision_function scores (higher = more normal)")
            st.pyplot(fig5)
        else:
            st.info("No IF_score values yet.")
    except Exception:
        st.info("IF_score not numeric or not available yet.")
else:
    st.info("IF_score column not present yet.")

# --- Recent logs ---
st.markdown("## 📝 Recent Logs")
display_cols = [c for c in expected_cols if c in df.columns]
st.dataframe(df[display_cols].tail(10), use_container_width=True)
