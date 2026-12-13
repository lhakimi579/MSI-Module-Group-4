#include <SoftwareSerial.h>
#include "HUSKYLENS.h"

HUSKYLENS huskylens;
SoftwareSerial mySerial(4, 5); // RX, TX

const bool COMMON_ANODE = false; // Set to true if your RGB LED uses a common + pin
const int pinRed = 11;
const int pinGreen = 12;
const int pinBlue = 13;

void setRGB(int r, int g, int b) {
  r = constrain(r, 0, 255);
  g = constrain(g, 0, 255);
  b = constrain(b, 0, 255);

  if (COMMON_ANODE) {
    r = 255 - r;
    g = 255 - g;
    b = 255 - b;
  }

  analogWrite(pinRed, r);
  analogWrite(pinGreen, g);
  analogWrite(pinBlue, b);
}

void setup() {
  Serial.begin(9600);
  mySerial.begin(9600);

  pinMode(pinRed, OUTPUT);
  pinMode(pinGreen, OUTPUT);
  pinMode(pinBlue, OUTPUT);
  setRGB(0, 0, 0);

  while (!huskylens.begin(mySerial)) {
    Serial.println("HuskyLens not connected!");
    delay(1000);
  }
  Serial.println("HuskyLens Ready.");
}

void loop() {
  if (!huskylens.request()) {
    Serial.println("Request failed");
    setRGB(0, 0, 0);
    return;
  }

  if (!huskylens.available()) {
    setRGB(0, 0, 0);
    return;
  }

  HUSKYLENSResult result = huskylens.read();

  // Ignore small detections/noise
  if (result.width < 20 || result.height < 20) {
    setRGB(0, 0, 0);
    return;
  }

  Serial.print("Detected Color ID: ");
  Serial.print(result.ID);
  Serial.print(" at (X: ");
  Serial.print(result.xCenter);
  Serial.print(", Y: ");
  Serial.print(result.yCenter);
  Serial.print(") Size: ");
  Serial.print(result.width);
  Serial.print("x");
  Serial.println(result.height);

  if (result.ID == 1) {
    setRGB(255, 0, 0);   // Color 1 -> Red
  } else if (result.ID == 2) {
     setRGB(120, 81, 169);   // Color 2 -> Green
  } else if (result.ID == 3) {
    setRGB(0, 0, 255);   // Color 3 -> Blue
  } else {
    setRGB(0, 0, 0);
  }
}