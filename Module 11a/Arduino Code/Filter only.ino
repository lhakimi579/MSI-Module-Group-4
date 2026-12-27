#define SENSOR_PIN A0
#define ACTUATOR_PIN 9
#define NUM_SAMPLES 9       // Change to 3, 5, or 9 for Task 2
#define TEMP_THRESHOLD 30.0  // Trigger temperature in °C

float samples[NUM_SAMPLES];
int sampleIndex = 0;

void setup() {
  Serial.begin(9600);
  pinMode(ACTUATOR_PIN, OUTPUT);

  // Pre-fill array so the initial average doesn't start near 0°C
  float initialTemp = (analogRead(SENSOR_PIN) * (5.0 / 1023.0)) * 100.0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    samples[i] = initialTemp;
  }
}

void loop() {
  // 1. Read analog value and convert to Celsius (LM35: 10mV per °C)
  int raw = analogRead(SENSOR_PIN);
  float voltage = raw * (5.0 / 1023.0);
  float temperature = voltage * 100.0;

  // 2. Store new sample in the circular buffer
  samples[sampleIndex] = temperature;
  sampleIndex = (sampleIndex + 1) % NUM_SAMPLES;

  // 3. Calculate Moving Average
  float sum = 0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    sum += samples[i];
  }
  float filteredTemp = sum / NUM_SAMPLES;

  // 4. Print in Serial Plotter-friendly format
  Serial.print("Raw:");
  Serial.print(temperature);
  Serial.print(",");
  Serial.print("Filtered:");
  Serial.println(filteredTemp);

  // 5. Control buzzer based on filtered temperature
  if (filteredTemp > TEMP_THRESHOLD) {
    tone(ACTUATOR_PIN, 1000);  // 1000 Hz beep
  } else {
    noTone(ACTUATOR_PIN);
  }

  delay(200);
}
