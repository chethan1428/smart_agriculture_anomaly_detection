import paho.mqtt.client as mqtt
import json, csv, time, os
from pathlib import Path

BROKER = "localhost"         # change to your PC IP if needed
TOPIC  = "smartfarm/data"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTCSV = DATA_DIR / "sensor_data.csv"

FIELDS = ["Timestamp","SoilMoisture","Temperature","Humidity","PumpStatus"]

def ensure_header():
    write_header = not OUTCSV.exists() or OUTCSV.stat().st_size == 0
    if write_header:
        with open(OUTCSV, "w", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        row = {
            "Timestamp":    time.strftime("%Y-%m-%d %H:%M:%S"),
            "SoilMoisture": payload.get("SoilMoisture"),
            "Temperature":  payload.get("Temperature"),
            "Humidity":     payload.get("Humidity"),
            "PumpStatus":   payload.get("PumpStatus", 0),
        }
        with open(OUTCSV, "a", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writerow(row)
        print("Saved:", row)
    except Exception as e:
        print("Bad message:", e)

if __name__ == "__main__":
    ensure_header()
    c = mqtt.Client()
    c.on_message = on_message
    c.connect(BROKER, 1883, 60)
    c.subscribe(TOPIC)
    print("Subscribed:", TOPIC, "| logging to:", OUTCSV)
    c.loop_forever()
