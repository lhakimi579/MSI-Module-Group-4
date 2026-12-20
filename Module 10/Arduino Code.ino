#include <Wire.h>
#include <SoftwareSerial.h>
#include <ModbusRtu.h>

// ---------------- Configuration ----------------
const uint8_t SLAVE_ID = 1;
const long BAUD_RATE = 9600;

const uint8_t LIMIT_SWITCH_PIN = 2;  // Digital input (active LOW with INPUT_PULLUP)
const uint8_t RELAY_PIN        = 7;  // Relay IN1 pin
const bool    RELAY_ACTIVE_LOW = true;

const uint8_t MPU_ADDR         = 0x68;
const uint8_t TF_RX_PIN        = 10; // Connects to TF-Luna TX
const uint8_t TF_TX_PIN        = 11; // Connects to TF-Luna RX

// Holding register map (16-bit unsigned words polled by Raspberry Pi)
// 0: Limit switch state (1 = pressed/triggered, 0 = released)
// 1: MPU6050 X-axis acceleration (raw / 100 scaled signed stored as uint16_t)
// 2: MPU6050 Y-axis acceleration (raw / 100 scaled signed stored as uint16_t)
// 3: MPU6050 Z-axis acceleration (raw / 100 scaled signed stored as uint16_t)
// 4: TF-Luna LiDAR distance in cm
// 5: TF-Luna LiDAR signal strength
// 6: Pump / Relay control command from Pi (1 = ON, 0 = OFF)
// 7: Actual pump / relay output state (1 = ON, 0 = OFF)
enum {
  REG_LIMIT_SWITCH = 0,
  REG_MPU_AX,
  REG_MPU_AY,
  REG_MPU_AZ,
  REG_LIDAR_DIST_CM,
  REG_LIDAR_STRENGTH,
  REG_PUMP_CMD,
  REG_PUMP_STATUS,
  REG_COUNT
};

uint16_t au16data[REG_COUNT] = {0};

Modbus slave(SLAVE_ID, Serial, 0); // USB serial (RS-232/USB mode, txenpin = 0)
SoftwareSerial tfSerial(TF_RX_PIN, TF_TX_PIN);

unsigned long lastSensorMs = 0;
const unsigned long SENSOR_INTERVAL_MS = 100;

void initMPU6050() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B); // PWR_MGMT_1 register
  Wire.write(0x00); // Wake up MPU6050
  Wire.endTransmission(true);
}

void readMPU6050(int16_t &ax, int16_t &ay, int16_t &az) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B); // ACCEL_XOUT_H
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, (uint8_t)6, (uint8_t)true);

  if (Wire.available() >= 6) {
    ax = (int16_t)((Wire.read() << 8) | Wire.read());
    ay = (int16_t)((Wire.read() << 8) | Wire.read());
    az = (int16_t)((Wire.read() << 8) | Wire.read());
  }
}

bool readTFLuna(uint16_t &distCm, uint16_t &strength) {
  uint8_t frame[9];
  const uint8_t HEADER = 0x59;

  while (tfSerial.available() >= 9) {
    if (tfSerial.read() == HEADER) {
      if (tfSerial.peek() == HEADER) {
        frame[0] = HEADER;
        frame[1] = tfSerial.read();
        for (uint8_t i = 2; i < 9; i++) {
          frame[i] = tfSerial.read();
        }
        uint8_t sum = 0;
        for (uint8_t i = 0; i < 8; i++) {
          sum += frame[i];
        }
        if ((sum & 0xFF) == frame[8]) {
          distCm = (uint16_t)(frame[2] | (frame[3] << 8));
          strength = (uint16_t)(frame[4] | (frame[5] << 8));
          return true;
        }
      }
    }
  }
  return false;
}

void setPumpRelay(bool turnOn) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, turnOn ? LOW : HIGH);
  } else {
    digitalWrite(RELAY_PIN, turnOn ? HIGH : LOW);
  }
  au16data[REG_PUMP_STATUS] = turnOn ? 1 : 0;
}

void updateSensorsAndPlcLogic() {
  // 1. Limit switch (active LOW with pull-up)
  bool limitPressed = (digitalRead(LIMIT_SWITCH_PIN) == LOW);
  au16data[REG_LIMIT_SWITCH] = limitPressed ? 1 : 0;

  // 2. MPU6050 accelerometer
  int16_t ax = 0, ay = 0, az = 0;
  readMPU6050(ax, ay, az);
  au16data[REG_MPU_AX] = (uint16_t)(ax / 100);
  au16data[REG_MPU_AY] = (uint16_t)(ay / 100);
  au16data[REG_MPU_AZ] = (uint16_t)(az / 100);

  // 3. TF-Luna LiDAR distance & strength
  uint16_t distCm = 0, strength = 0;
  if (readTFLuna(distCm, strength)) {
    au16data[REG_LIDAR_DIST_CM] = distCm;
    au16data[REG_LIDAR_STRENGTH] = strength;
  }

  // 4. PLC-style logic: Master command (register 6) + local limit-switch safety interlock
  bool masterWantsPump = (au16data[REG_PUMP_CMD] != 0);
  bool allowPump = masterWantsPump && !limitPressed;
  setPumpRelay(allowPump);
}

void setup() {
  pinMode(LIMIT_SWITCH_PIN, INPUT_PULLUP);
  pinMode(RELAY_PIN, OUTPUT);
  setPumpRelay(false);

  Wire.begin();
  initMPU6050();

  tfSerial.begin(115200); // TF-Luna default UART baud rate
  Serial.begin(BAUD_RATE);
  slave.start();
}

void loop() {
  unsigned long now = millis();
  if (now - lastSensorMs >= SENSOR_INTERVAL_MS) {
    lastSensorMs = now;
    updateSensorsAndPlcLogic();
  }

  slave.poll(au16data, REG_COUNT);
}