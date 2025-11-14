#include <Adafruit_NeoPixel.h>
 
#define PIN1 2   // Datenleitung erster Streifen
#define PIN2 3   // Datenleitung zweiter Streifen
#define PIN3 4   // Datenleitung dritter Streifen
#define PIN4 5   // Datenleitung vierter Streifen
 
#define NUMPIXELS_MAIN 8
#define NUMPIXELS_AMBIENT 15
 
Adafruit_NeoPixel strip1(NUMPIXELS_MAIN, PIN1, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel strip2(NUMPIXELS_MAIN, PIN2, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel strip3(NUMPIXELS_AMBIENT, PIN3, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel strip4(NUMPIXELS_AMBIENT, PIN4, NEO_GRB + NEO_KHZ800);
 
int brightnessPercentMain = 100;    // Startwert 100% für Hauptstreifen
int brightnessPercentAmbient = 100; // Startwert 100% für Ambientstreifen
 
void setup() {
  Serial.begin(9600);
 
  strip1.begin();
  strip2.begin();
  strip3.begin();
  strip4.begin();
 
  strip1.show();
  strip2.show();
  strip3.show();
  strip4.show();
 
  Serial.println("Befehle:");
  Serial.println("BRIGHTNESS_RING <0-100>");
  Serial.println("BRIGHTNESS_AMBIENT <0-100>");
 
  setAllWhite();
  setAmbientWhite();
}
 
void loop() {
  if (Serial.available() > 0) {
    String input = Serial.readStringUntil('\n');
    input.trim();
 
    if (input.startsWith("BRIGHTNESS_RING")) {
      int value = input.substring(16).toInt(); // Text nach "BRIGHTNESS_RING"
      value = constrain(value, 0, 100);
      brightnessPercentMain = value;
      Serial.print("Ring-Helligkeit auf ");
      Serial.print(value);
      Serial.println("% gesetzt.");
      setAllWhite();
    }
    else if (input.startsWith("BRIGHTNESS_AMBIENT")) {
      int value = input.substring(18).toInt(); // Text nach "BRIGHTNESS_AMBIENT"
      value = constrain(value, 0, 100);
      brightnessPercentAmbient = value;
      Serial.print("Ambient-Helligkeit auf ");
      Serial.print(value);
      Serial.println("% gesetzt.");
      setAmbientWhite();
    }
    else {
      Serial.println("Ungültiger Befehl (nur: BRIGHTNESS_RING oder BRIGHTNESS_AMBIENT <0-100>)");
    }
  }
}
 
void setAllWhite() {
  int level = map(brightnessPercentMain, 0, 100, 0, 255);
  for (int i = 0; i < NUMPIXELS_MAIN; i++) {
    strip1.setPixelColor(i, strip1.Color(level, level, level));
    strip2.setPixelColor(i, strip2.Color(level, level, level));
  }
  strip1.show();
  strip2.show();
}
 
void setAmbientWhite() {
  int level = map(brightnessPercentAmbient, 0, 100, 0, 255);
  for (int i = 0; i < NUMPIXELS_AMBIENT; i++) {
    strip3.setPixelColor(i, strip3.Color(level, level, level));
    strip4.setPixelColor(i, strip4.Color(level, level, level));
  }
  strip3.show();
  strip4.show();
}