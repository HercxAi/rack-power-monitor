#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>

#include "ade7953.h"
#include "config.h"

namespace {
constexpr int PIN_SCK = 4;
constexpr int PIN_MISO = 6;
constexpr int PIN_MOSI = 5;
constexpr int PIN_CS = 3;
constexpr int PIN_ADE_RST = 1;
constexpr int PIN_ADE_IRQ = 0;
constexpr int PIN_LED = 2;
constexpr int PIN_SDA = 7;
constexpr int PIN_SCL = 8;

Ade7953 meter(PIN_CS, PIN_ADE_RST, PIN_ADE_IRQ);
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
WebServer http(80);

struct Sample {
  float voltage = 0;
  float currentA = 0;
  float currentB = 0;
  float powerA = 0;
  float powerB = 0;
  float pf = 0;
  float energyWh = 0;
  float freq = 0;
  uint32_t ms = 0;
} latest;

String telemetryJson() {
  JsonDocument doc;
  doc["device"] = RPM_DEVICE_ID;
  doc["voltage_v"] = latest.voltage;
  doc["current_a"] = latest.currentA;
  doc["current_b"] = latest.currentB;
  doc["power_w"] = latest.powerA;
  doc["power_b_w"] = latest.powerB;
  doc["energy_wh"] = latest.energyWh;
  doc["power_factor"] = latest.pf;
  doc["frequency_hz"] = latest.freq;
  doc["uptime_ms"] = latest.ms;
  String out;
  serializeJson(doc, out);
  return out;
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(RPM_WIFI_SSID, RPM_WIFI_PASS);
  const uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 8000) {
    delay(200);
  }
}

void connectMqtt() {
  if (WiFi.status() != WL_CONNECTED || mqtt.connected()) {
    return;
  }
  mqtt.setServer(RPM_MQTT_HOST, RPM_MQTT_PORT);
  mqtt.connect(RPM_DEVICE_ID);
}

void publish() {
  if (!mqtt.connected()) {
    return;
  }
  const String topic = String("rack-power/") + RPM_DEVICE_ID + "/telemetry";
  mqtt.publish(topic.c_str(), telemetryJson().c_str(), true);
}
}  // namespace

void setup() {
  pinMode(PIN_LED, OUTPUT);
  Serial.begin(115200);
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
  Wire.begin(PIN_SDA, PIN_SCL);
  meter.begin();
  connectWifi();
  connectMqtt();

  http.on("/api/health", []() { http.send(200, "application/json", "{\"ok\":true}"); });
  http.on("/api/telemetry", []() { http.send(200, "application/json", telemetryJson()); });
  http.begin();
}

void loop() {
  float v = 0, ia = 0, ib = 0, wa = 0, wb = 0, pf = 0, e = 0, f = 0;
  meter.readSample(v, ia, ib, wa, wb, pf, e, f);
  latest.voltage = v * RPM_VOLTS_PER_COUNT;
  latest.currentA = ia * RPM_AMPS_PER_COUNT;
  latest.currentB = ib * RPM_AMPS_PER_COUNT;
  latest.powerA = wa * RPM_WATTS_PER_COUNT;
  latest.powerB = wb * RPM_WATTS_PER_COUNT;
  latest.pf = pf;
  latest.energyWh += e * RPM_WH_PER_COUNT;
  latest.freq = f;
  latest.ms = millis();

  digitalWrite(PIN_LED, (millis() / 500) % 2);
  if (WiFi.status() != WL_CONNECTED) {
    connectWifi();
  }
  connectMqtt();
  mqtt.loop();
  http.handleClient();

  static uint32_t lastPub = 0;
  if (millis() - lastPub > 1000) {
    publish();
    lastPub = millis();
  }
  delay(200);
}
