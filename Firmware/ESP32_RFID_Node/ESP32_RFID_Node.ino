#include <SPI.h>
#include <MFRC522.h>

#define RST_PIN     22   // Shared Reset Pin for all 4 readers
#define NUM_READERS 4

// SS (SDA) Pin Mapping:
// Reader 1: GPIO 5  (Circulation Desk: Checkout & Return)
// Reader 2: GPIO 4  (Security Exit Gate: Anti-Theft Warning)
// Reader 3: GPIO 2  (Shelf 1 Monitor)
// Reader 4: GPIO 15 (Shelf 2 Monitor)
const byte ssPins[NUM_READERS] = {5, 4, 2, 15};

MFRC522 mfrc522[NUM_READERS];

unsigned long lastScanTime[NUM_READERS] = {0, 0, 0, 0};

// Custom cooldowns per reader (in milliseconds):
// Reader 1 gets 2s so holding a book doesn't accidentally toggle return right away
// Reader 2 gets 0.5s so it catches someone walking out quickly
const unsigned long scanCooldowns[NUM_READERS] = {2000, 500, 1000, 1000};

void setup() {
  Serial.begin(9600);
  while (!Serial);

  SPI.begin();

  for (uint8_t i = 0; i < NUM_READERS; i++) {
    mfrc522[i].PCD_Init(ssPins[i], RST_PIN);
    delay(10);
    mfrc522[i].PCD_DumpVersionToSerial();
  }

  Serial.println(F("System Ready: Circulation, Security Gate & 2 Shelves Active."));
}

void loop() {
  unsigned long currentMillis = millis();

  for (uint8_t i = 0; i < NUM_READERS; i++) {
    // Check reader-specific cooldown
    if (currentMillis - lastScanTime[i] < scanCooldowns[i]) {
      continue;
    }

    if (!mfrc522[i].PICC_IsNewCardPresent()) {
      continue;
    }

    if (!mfrc522[i].PICC_ReadCardSerial()) {
      continue;
    }

    // Convert UID byte array into uppercase HEX string
    String uidStr = "";
    for (byte b = 0; b < mfrc522[i].uid.size; b++) {
      if (mfrc522[i].uid.uidByte[b] < 0x10) {
        uidStr += "0";
      }
      uidStr += String(mfrc522[i].uid.uidByte[b], HEX);
    }
    uidStr.toUpperCase();

    // Output JSON payload to Python GUI
    Serial.print("{\"reader_id\":");
    Serial.print(i + 1);
    Serial.print(",\"uid\":\"");
    Serial.print(uidStr);
    Serial.println("\"}");

    mfrc522[i].PICC_HaltA();
    mfrc522[i].PCD_StopCrypto1();

    lastScanTime[i] = currentMillis;
    break;
  }

  delay(10);
}