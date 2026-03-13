/*
 * Load Cell Reader for HX711
 * 
 * Wiring (HX711 to Arduino UNO):
 *   DAT (Data)  -> D8 (Yellow wire)
 *   CLK (Clock) -> D9 (White wire)
 *   VCC         -> 5V (Red wire)
 *   GND         -> GND (Black wire)
 * 
 * Serial Commands:
 *   READ  - Returns current raw reading from load cells
 *   TARE  - Zeros the scale (sets current reading as offset)
 *   AVG:n - Returns average of n readings (e.g., AVG:10)
 */

#include "HX711.h"

const int HX711_DATA_PIN = 8;
const int HX711_CLOCK_PIN = 9;

HX711 scale;
long offset = 0;

void setup() {
    Serial.begin(9600);
    while (!Serial) {
        ; // Wait for serial port to connect
    }
    
    scale.begin(HX711_DATA_PIN, HX711_CLOCK_PIN);
    scale.set_gain(128);
    
    Serial.println("READY");
}

void loop() {
    if (Serial.available() > 0) {
        String command = Serial.readStringUntil('\n');
        command.trim();
        command.toUpperCase();
        
        if (command == "READ") {
            if (scale.is_ready()) {
                long reading = scale.read() - offset;
                Serial.println(reading);
            } else {
                Serial.println("ERROR:NOT_READY");
            }
        }
        else if (command == "TARE") {
            if (scale.is_ready()) {
                offset = scale.read();
                Serial.println("OK:TARED");
            } else {
                Serial.println("ERROR:NOT_READY");
            }
        }
        else if (command.startsWith("AVG:")) {
            int numReadings = command.substring(4).toInt();
            if (numReadings < 1 || numReadings > 100) {
                numReadings = 10;
            }
            
            if (scale.is_ready()) {
                long sum = 0;
                for (int i = 0; i < numReadings; i++) {
                    sum += scale.read();
                    delay(10);
                }
                long average = (sum / numReadings) - offset;
                Serial.println(average);
            } else {
                Serial.println("ERROR:NOT_READY");
            }
        }
        else if (command == "RAW") {
            if (scale.is_ready()) {
                long reading = scale.read();
                Serial.println(reading);
            } else {
                Serial.println("ERROR:NOT_READY");
            }
        }
        else if (command == "PING") {
            Serial.println("PONG");
        }
        else {
            Serial.println("ERROR:UNKNOWN_COMMAND");
        }
    }
}
