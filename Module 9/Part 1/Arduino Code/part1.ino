#include <SoftwareSerial.h>
#include "HUSKYLENS.h"

HUSKYLENS huskylens;
SoftwareSerial mySerial(4, 5); // RX, TX

const bool COMMON_ANODE = false; // Change to true if your RGB LED is common anode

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
    delay(1000);
  }
}

void loop() {
  if (!huskylens.request()) {
    setRGB(0, 0, 0);
    return;
  }

  if (!huskylens.available()) {
    setRGB(0, 0, 0);
    return;
  }

  HUSKYLENSResult result = huskylens.read();

  // Filter out tiny false detections/noise
  if (result.width < 20 || result.height < 20) {
    setRGB(0, 0, 0);
    return;
  }

  // Update RGB LED based on learned Color ID
  if (result.ID == 1) {
    setRGB(255, 0, 0);   // Red
  } else if (result.ID == 2) {
    setRGB(120, 81, 169);   // Green
  } else if (result.ID == 3) {
    setRGB(0, 0, 250);   // Blue
  } else {
    setRGB(0, 0, 0);
  }

  // Print clean CSV row: ID,xCenter,yCenter,width,height
  Serial.print(result.ID);
  Serial.print(",");
  Serial.print(result.xCenter);
  Serial.print(",");
  Serial.print(result.yCenter);
  Serial.print(",");
  Serial.print(result.width);
  Serial.print(",");
  Serial.println(result.height);

  delay(100); // ~10 samples/sec to keep logs manageable
}