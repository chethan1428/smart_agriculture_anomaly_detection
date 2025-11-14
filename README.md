# Smart Agriculture – IoT Anomaly Detection (ESP32 + MQTT + ML + Streamlit)

## Run (software only)
1. `mosquitto`
2. `python mqtt_pipeline/mqtt_subscriber.py`
3. `python mqtt_pipeline/simulate_publisher.py`
4. `python mqtt_pipeline/mqtt_live_anomaly.py`
5. `streamlit run dashboard/app.py`

## Switch to hardware
- Flash `hardware/esp32_publisher.ino` (or relay version).
- Set `mqtt_server` = your PC's local IP.
- Keep steps 1, 4, 5 running (step 2 optional).

## Files
- `data/` – CSV outputs
- `mqtt_pipeline/` – MQTT in/out and live ML
- `ml_models/` – batch ML (IF + LSTM-AE)
- `dashboard/app.py` – web UI with anomalies + solutions
