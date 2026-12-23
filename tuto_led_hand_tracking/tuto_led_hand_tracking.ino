// Jessi Lab - Commande de cinq LED par reconnaissance des doigts.
// Version compatible avec led_control.py : 5 caracteres ASCII + fin de ligne.
const byte LED_PINS[5] = {2, 3, 4, 5, 6};
const unsigned long TIMEOUT_MS = 500;
char buffer[5];
byte position = 0;
bool overflow = false;
unsigned long lastCommand = 0;

void allOff() {
  for (byte i = 0; i < 5; i++) digitalWrite(LED_PINS[i], LOW);
}

void applyCommand() {
  // Un message doit contenir exactement cinq caracteres valides.
  if (overflow || position != 5) return;
  for (byte i = 0; i < 5; i++) {
    if (buffer[i] != '0' && buffer[i] != '1') return;
  }
  for (byte i = 0; i < 5; i++) {
    digitalWrite(LED_PINS[i], buffer[i] == '1' ? HIGH : LOW);
  }
  lastCommand = millis();
}

void setup() {
  for (byte i = 0; i < 5; i++) pinMode(LED_PINS[i], OUTPUT);
  allOff();
  Serial.begin(115200);
  lastCommand = millis();
}

void loop() {
  // Les etats recus correspondent au pouce, index, majeur,
  // annulaire et auriculaire, dans cet ordre.
  while (Serial.available() > 0) {
    char c = (char) Serial.read();
    if (c == '\n') {
      applyCommand();
      position = 0;
      overflow = false;
    } else if (c != '\r') {
      if (position < 5) buffer[position++] = c;
      else overflow = true;
    }
  }
  // Si les commandes s'arretent, on eteint les LED.
  if (millis() - lastCommand >= TIMEOUT_MS) allOff();
}
