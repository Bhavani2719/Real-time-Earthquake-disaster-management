#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>

// WiFi credentials
const char* ssid = "Varsha";
const char* password = "shetty24";

// ThingSpeak API
const char* server = "http://api.thingspeak.com/update";
String apiKey = "YO4H30U34WVAYU2X";

// Sensor & Thresholds
const int sensorPin = A0;
const float referenceVoltage = 3.3;
const float sensitivity = 0.3;
const float gThreshold = 1.0;

// Timers
unsigned long lastDetectionTime = 0;
unsigned long lastUploadTime = 0;
unsigned long detectionInterval = 7000;    // 7 sec
unsigned long uploadInterval = 15000;      // 15 sec

// Last recorded values
float lastAccelX = 0.0;
int lastQuakeFlag = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);

  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi Connected");
  Serial.println("System Ready");
}

void loop() {
  unsigned long currentMillis = millis();

  // 1. Earthquake detection every 7 seconds
  if (currentMillis - lastDetectionTime >= detectionInterval) {
    int raw = analogRead(sensorPin);
    float voltage = (raw / 1023.0) * referenceVoltage;
    float accelX = (voltage - (referenceVoltage / 2)) / sensitivity;
    bool quake = abs(accelX) > gThreshold;

    lastAccelX = accelX;
    lastQuakeFlag = quake ? 1 : 0;

    Serial.print("Accel X: ");
    Serial.print(accelX);
    Serial.print(" g | Earthquake: ");
    Serial.println(quake ? "YES" : "NO");

    lastDetectionTime = currentMillis;
  }

  // 2. ThingSpeak upload every 15 seconds
  if (currentMillis - lastUploadTime >= uploadInterval) {
    if (WiFi.status() == WL_CONNECTED) {
      WiFiClient client;
      HTTPClient http;

      String url = server;
      url += "?api_key=" + apiKey;
      url += "&field1=" + String(lastAccelX, 3);
      url += "&field2=" + String(lastQuakeFlag);

      Serial.println("Sending to ThingSpeak:");
      Serial.println(url);

      http.begin(client, url);  // Proper usage for ESP8266 core 3.x+
      int httpCode = http.GET();

      if (httpCode > 0) {
        Serial.print("ThingSpeak Response: ");
        Serial.println(httpCode);
      } else {
        Serial.print("HTTP Error: ");
        Serial.println(http.errorToString(httpCode));
      }

      http.end();
    } else {
      Serial.println("WiFi disconnected!");
    }

    lastUploadTime = currentMillis;
  }

  delay(200); // Slight delay for stability
}
