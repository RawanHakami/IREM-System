#include <Arduino.h>

// IREM barrier controller for Arduino Uno - FR6: receive the command and confirm it.
// (The servo is added in FR7.)

String currentStatus = "OPEN";

void sendStatus() {
  Serial.print("OK:");
  Serial.println(currentStatus);
}

void setup() {
  Serial.begin(9600);
  Serial.setTimeout(1000);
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

  if (command == "PING") {
    sendStatus();
  } else if (command == "OPEN") {
    currentStatus = "OPEN";
    sendStatus();
  } else if (command == "CLOSE" || command == "CLOSED") {
    currentStatus = "CLOSED";
    sendStatus();
  } else {
    Serial.println("ERROR:UNKNOWN_COMMAND");
  }
}
