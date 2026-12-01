#include <Arduino.h>
#include <Servo.h>

// IREM barrier controller for Arduino Uno.
// Connect the servo signal to D9 and use a suitable external 5 V supply
// for the servo, with the supply ground connected to Arduino GND.

Servo barrierServo;

const uint8_t SERVO_PIN = 9;
const uint8_t OPEN_ANGLE = 90;
const uint8_t CLOSED_ANGLE = 0;
const unsigned long SERVO_SETTLE_MS = 700;

String currentStatus = "OPEN";

void sendStatus() {
  Serial.print("OK:");
  Serial.println(currentStatus);
}

void setup() {
  Serial.begin(9600);
  Serial.setTimeout(1000);

  barrierServo.attach(SERVO_PIN);
  barrierServo.write(OPEN_ANGLE);
  currentStatus = "OPEN";
  delay(SERVO_SETTLE_MS);

  Serial.println("READY");
}

void loop() {
  if (Serial.available() <= 0) {
    return;
  }

  // FR6: receive the command from the IREM System (OPEN / CLOSE / PING)
  String command = Serial.readStringUntil('\n');
  command.trim();
  command.toUpperCase();

  // FR7: execute the open / close action, then confirm it (OK:OPEN / OK:CLOSED)
  if (command == "PING") {
    sendStatus();
  } else if (command == "OPEN") {
    barrierServo.write(OPEN_ANGLE);
    currentStatus = "OPEN";
    delay(SERVO_SETTLE_MS);
    sendStatus();
  } else if (command == "CLOSE" || command == "CLOSED") {
    barrierServo.write(CLOSED_ANGLE);
    currentStatus = "CLOSED";
    delay(SERVO_SETTLE_MS);
    sendStatus();
  } else {
    Serial.println("ERROR:UNKNOWN_COMMAND");
  }
}
