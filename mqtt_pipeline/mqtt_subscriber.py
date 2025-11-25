# mqtt_pipeline/mqtt_subscriber.py
import os, json, csv
import paho.mqtt.client as mqtt
from datetime import datetime

DATA_FILE = os.path.join("data", "sensor_data.csv")
TOPIC = "smartfarm/data"

os.makedirs("data", exist_ok=True)
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp","Temperature","Humidity","SoilMoisture","LDR","PumpStatus","SensorFault"])

def on_connect(client, userdata, flags, rc):
    print("Subscriber connected, rc:", rc)
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
    except:
        return
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = [ts,
           payload.get("Temperature"),
           payload.get("Humidity"),
           payload.get("SoilMoisture"),
           payload.get("LDR"),
           payload.get("PumpStatus"),
           payload.get("SensorFault")]
    with open(DATA_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(row)
    print("Logged raw:", row)

if __name__ == "__main__":
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect("localhost", 1883, 60)
    client.loop_forever()
