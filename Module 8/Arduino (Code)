#include "DHT.h"
#include <BluetoothSerial.h>
#define DHTPIN 5  
#define DHTTYPE DHT11   
DHT dht(DHTPIN, DHTTYPE);
BluetoothSerial bluetooth; 
#define LED_BUILTIN 18

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
Serial.begin(115200);        
bluetooth.begin("ESP_32");     
dht.begin();
Serial.println("DHT22 + Bluetooth Monitoring Ready");
}
void loop() {
float temp = dht.readTemperature();   
float hum  = dht.readHumidity();

if (bluetooth.available()) {
String cmd = bluetooth.readStringUntil('\n');   
cmd.trim();
if (cmd == "FAN ON") {
digitalWrite(LED_BUILTIN, HIGH);
} else if (cmd == "FAN OFF") {
digitalWrite(LED_BUILTIN, LOW);
  }
}
  if (!isnan(temp) && !isnan(hum)) {
    bluetooth.print("Temp: ");
    bluetooth.println(temp);  
    bluetooth.print("Hum: ");
    bluetooth.println(hum);

    Serial.print("Temp: ");
    Serial.print(temp);
    Serial.print(" °C | Hum: ");
    Serial.print(hum);
    Serial.println(" %");
  }
  else {
    Serial.println("Failed to read from DHT22 sensor!");
  }
  delay(2000);  
}
