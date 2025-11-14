#include <WiFi.h>
#include <PubSubClient.h>
#include "DHT.h"

#define DHTPIN 4
#define DHTTYPE DHT11
#define RELAY_PIN 5
#define SOIL_PIN 34

DHT dht(DHTPIN, DHTTYPE);

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* mqtt_server = "192.168.x.x";

WiFiClient espClient;
PubSubClient client(espClient);

int DRY_ON  = 30; // turn pump ON if soil below
int WET_OFF = 60; // turn pump OFF if soil above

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
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);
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

  // Hysteresis control
  static bool pumpOn = false;
  if (!pumpOn && soilPct < DRY_ON)  { pumpOn = true;  digitalWrite(RELAY_PIN, HIGH); }
  if ( pumpOn && soilPct > WET_OFF) { pumpOn = false; digitalWrite(RELAY_PIN, LOW);  }

  char payload[140];
  snprintf(payload, sizeof(payload),
    "{\"SoilMoisture\":%.1f,\"Temperature\":%.1f,\"Humidity\":%.1f,\"PumpStatus\":%d}",
    soilPct, t, h, pumpOn ? 1 : 0);

  client.publish("smartfarm/data", payload);
  Serial.println(payload);
  delay(5000);
}
