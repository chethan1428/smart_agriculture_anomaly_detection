#include <WiFi.h>
#include <PubSubClient.h>
#include "DHT.h"

#define DHTPIN 4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* mqtt_server = "192.168.x.x"; // your laptop IP running Mosquitto

WiFiClient espClient;
PubSubClient client(espClient);

const int SOIL_PIN = 34;

void setup_wifi() {
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) delay(500);
}

void reconnect() {
  while (!client.connected()) {
    if (client.connect("ESP32Client")) break;
    delay(2000);
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  setup_wifi();
  client.setServer(mqtt_server, 1883);
}

void loop() {
  if (!client.connected()) reconnect();
  client.loop();

  float t = dht.readTemperature();
  float h = dht.readHumidity();
  int soilRaw = analogRead(SOIL_PIN);
  float soilPct = map(soilRaw, 0, 4095, 100, 0);

  char payload[120];
  snprintf(payload, sizeof(payload),
    "{\"SoilMoisture\":%.1f,\"Temperature\":%.1f,\"Humidity\":%.1f,\"PumpStatus\":0}",
    soilPct, t, h);

  client.publish("smartfarm/data", payload);
  Serial.println(payload);
  delay(5000);
}
