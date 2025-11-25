import json
import random
import time
import paho.mqtt.client as mqtt

BROKER = "localhost"
TOPIC = "smartfarm/data"
PUBLISH_INTERVAL = 0.1  # seconds

client = mqtt.Client()

def random_normal(mean, std, low=None, high=None):
    v = random.gauss(mean, std)
    if low is not None: v = max(low, v)
    if high is not None: v = min(high, v)
    return v

def generate_payload():
    # realisticish simulated values
    temperature = round(random_normal(28, 2, 10, 45), 2)
    humidity = round(random_normal(60, 5, 20, 95), 2)
    soil_pct = int(random_normal(50, 12, 0, 100))
    ldr_pct = int(random_normal(60, 25, 0, 100))
    # simulate pump status: pump toggles if soil low, but simulator random for demo
    pump_status = 1 if soil_pct < 30 else 0
    # occasionally set sensor fault (rare)
    sensor_fault = 1 if random.random() < 0.01 else 0

    payload = {
        "Temperature": temperature,
        "Humidity": humidity,
        "SoilMoisture": soil_pct,
        "LDR": ldr_pct,
        "PumpStatus": pump_status,
        "SensorFault": sensor_fault
    }
    return payload

def main():
    client.connect(BROKER, 1883, 60)
    client.loop_start()
    print("Simulating ->", TOPIC)
    try:
        while True:
            payload = generate_payload()
            client.publish(TOPIC, json.dumps(payload))
            print("Pub:", payload)
            time.sleep(PUBLISH_INTERVAL)
    except KeyboardInterrupt:
        print("Stopping simulator")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
