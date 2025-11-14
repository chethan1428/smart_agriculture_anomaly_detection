import paho.mqtt.client as mqtt
import json, time, random

BROKER = "localhost"
TOPIC  = "smartfarm/data"

c = mqtt.Client()
c.connect(BROKER, 1883, 60)

soil = 55.0
temp = 29.0
hum  = 62.0

print("Simulating →", TOPIC)
while True:
    # drift
    soil = max(0, min(100, soil + random.uniform(-1.5, 1.5)))
    temp = max(10, min(50,  temp + random.uniform(-0.5, 0.5)))
    hum  = max(20, min(95,  hum  + random.uniform(-1.0, 1.0)))

    # inject occasional anomalies
    if random.random() < 0.03: soil += random.choice([-25, 25])
    if random.random() < 0.02: temp += random.choice([-10, 12])
    if random.random() < 0.02: hum  += random.choice([-20, 22])

    payload = {
        "SoilMoisture": round(soil, 1),
        "Temperature":  round(temp, 1),
        "Humidity":     round(hum, 1),
        "PumpStatus":   0
    }
    c.publish(TOPIC, json.dumps(payload))
    print("Pub:", payload)
    time.sleep(2)
