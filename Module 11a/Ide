#define SENSOR_PIN A0
#define ACTUATOR_PIN 9
#define NUM_SAMPLES 3        // Change to 3, 5, and 9 to compare latency
#define TEMP_THRESHOLD 30.0

float samples[NUM_SAMPLES];
int sampleIndex = 0;

void setup() {
  Serial.begin(9600);
  pinMode(ACTUATOR_PIN, OUTPUT);

  float initialTemp = (analogRead(SENSOR_PIN) * (5.0 / 1023.0)) * 100.0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    samples[i] = initialTemp;
  }
}

void loop() {
  // 1. Read analog value and convert to Celsius
  int raw = analogRead(SENSOR_PIN);
  float voltage = raw * (5.0 / 1023.0);
  float temperature = voltage * 100.0;

  // --- Start Latency Timer ---
  unsigned long startTime = micros();

  // 2. Store new sample & calculate Moving Average
  samples[sampleIndex] = temperature;
  sampleIndex = (sampleIndex + 1) % NUM_SAMPLES;

  float sum = 0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    sum += samples[i];
  }
  float filteredTemp = sum / NUM_SAMPLES;

  // --- Stop Latency Timer ---
  unsigned long elapsedTime = micros() - startTime;

  // 3. Print results to Serial Monitor
  Serial.print("Raw:");
  Serial.print(temperature);
  Serial.print(",Filtered:");
  Serial.print(filteredTemp);
  Serial.print(",Latency_us:");
  Serial.println(elapsedTime);

  // 4. Control buzzer based on filtered temperature
  if (filteredTemp > TEMP_THRESHOLD) {
    tone(ACTUATOR_PIN, 1000);
  } else {
    noTone(ACTUATOR_PIN);
  }

  delay(200);
}
