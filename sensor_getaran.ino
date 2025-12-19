#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <MPU6050.h>
#include <lorawan.h>

// ================= PIN =================
#define PIN_GETAR    13
#define PIN_BUZZER   17

// ================= LCD =================
LiquidCrystal_I2C lcd(0x27, 16, 2);

// ================= MPU6050 =================
MPU6050 mpu;
int16_t ax, ay, az;

// ================= ANTARES ABP =================
const char *devAddr = "d50c6983";
const char *nwkSKey = "c9bac47f512d22520000000000000000";
const char *appSKey = "0000000000000000e7d3d31d723d3f5a";

// ================= LoRa =================
char payload[120];
char outStr[255];
byte recvStatus = 0;

// ================= INTERVAL =================
unsigned long previousMillis = 0;
const unsigned long interval = 5000; 

// ================= RFM95 PIN (LYNX-32) =================
const sRFM_pins RFM_pins = {
  .CS   = 5,
  .RST  = 0,
  .DIO0 = 27,
  .DIO1 = 2,
};

void setup() {
  Serial.begin(115200);
  delay(2000);

  pinMode(PIN_GETAR, INPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);

  // ===== I2C =====
  Wire.begin(21, 22);
  Wire.setClock(100000);

  // ===== LCD =====
  lcd.init();
  lcd.backlight();
  lcd.print("System Init");

  // ===== MPU6050 =====
  mpu.initialize();
  delay(1000);
  lcd.clear();

  if (!mpu.testConnection()) {
    lcd.print("MPU ERROR");
    Serial.println("STATUS:MPU6050 ERROR");
  } else {
    lcd.print("MPU OK");
    Serial.println("STATUS:MPU6050 OK");
  }

  delay(1500);
  lcd.clear();

  // ===== LoRa =====
  if (!lora.init()) {
    lcd.print("LoRa ERROR");
    Serial.println("STATUS:LoRa INIT ERROR");
    while (1);
  }

  lora.setDeviceClass(CLASS_C);
  lora.setDataRate(SF10BW125);
  lora.setChannel(MULTI);
  lora.setTxPower(15);

  lora.setNwkSKey(nwkSKey);
  lora.setAppSKey(appSKey);
  lora.setDevAddr(devAddr);

  lcd.print("System Ready");
  Serial.println("STATUS:System Ready");
}

void loop() {
  if (millis() - previousMillis >= interval) {
    previousMillis = millis();
    
    int getar = digitalRead(PIN_GETAR);
    mpu.getAcceleration(&ax, &ay, &az);

    digitalWrite(PIN_BUZZER, getar ? HIGH : LOW);

    // ===== LCD =====
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("G:"); lcd.print(getar ? "YES" : "NO");
    lcd.setCursor(0, 1);
    lcd.print("AX:"); lcd.print(ax);

    // ===== SERIAL (UNTUK PYTHON) =====
    Serial.print("DATA,");
    Serial.print(getar); Serial.print(",");
    Serial.print(ax);    Serial.print(",");
    Serial.print(ay);    Serial.print(",");
    Serial.println(az);

    // ===== PAYLOAD =====
    String data = "{";
    data += "\"getar\":" + String(getar) + ",";
    data += "\"ax\":" + String(ax) + ",";
    data += "\"ay\":" + String(ay) + ",";
    data += "\"az\":" + String(az);
    data += "}";

    data.toCharArray(payload, sizeof(payload));
    lora.sendUplink(payload, strlen(payload), 0);
  }

  lora.update();
  recvStatus = lora.readData(outStr);

  if (recvStatus) {
    if (strncmp(outStr, "BUZZER_ON", recvStatus) == 0) {
      digitalWrite(PIN_BUZZER, HIGH);
      lcd.clear();
      lcd.print("BUZZER ON");
      Serial.println("STATUS:BUZZER ON (DOWNLINK)");
    }
    else if (strncmp(outStr, "BUZZER_OFF", recvStatus) == 0) {
      digitalWrite(PIN_BUZZER, LOW);
      lcd.clear();
      lcd.print("BUZZER OFF");
      Serial.println("STATUS:BUZZER OFF (DOWNLINK)");
    }
  }
}