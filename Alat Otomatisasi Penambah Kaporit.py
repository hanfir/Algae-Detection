#include <WiFi.h> 
#include <FirebaseESP32.h> 
#include <addons/TokenHelper.h> 
#include <addons/RTDBHelper.h> 
#include <BlynkSimpleEsp32.h> 
#include <time.h> 

#define WIFI_SSID "fh_348428" 
#define WIFI_PASSWORD "sasya1616" 

#define API_KEY "AIzaSyC62Uze7MHqcRFAuQiiO0aueIsS5IOegXY" 
#define DATABASE_URL "algae-detector-default-rtdb.firebaseio.com" 

#define USER_EMAIL "hiserharaihan@gmail.com" 
#define USER_PASSWORD "raihan2003" 

#define BLYNK_TEMPLATE_ID "TMPL6WNjH5CkS" 
#define BLYNK_TEMPLATE_NAME "alga" 
#define BLYNK_AUTH_TOKEN "XeyGA6FIWlIhNsuIvIblUUUqJX4LQ9Db" 

#define BLYNK_PRINT Serial 

FirebaseData fbdo; 
FirebaseAuth auth; 
FirebaseConfig config; 

const int motorB_1A = 26; 
const int motorB_2A = 25; 

bool pumpStarted = false; 
bool pumpActive = false; 
bool pumpOn = false; 
bool systemActive = true; 
unsigned long pumpStartTime = 0; 

BlynkTimer timer; 

void setup() { 
Serial.begin(115200); 

WiFi.begin(WIFI_SSID, WIFI_PASSWORD); 
Serial.print("Connecting to Wi-Fi..."); 
while (WiFi.status() != WL_CONNECTED) { 
delay(300); 
Serial.print("."); 
} 
Serial.println("\nWiFi connected"); 

config.api_key = API_KEY; 
auth.user.email = USER_EMAIL; 
auth.user.password = USER_PASSWORD; 
config.database_url = DATABASE_URL; 
config.token_status_callback = tokenStatusCallback; 
Firebase.reconnectNetwork(true); 
fbdo.setBSSLBufferSize(4096, 1024); 
Firebase.begin(&config, &auth); 

Blynk.begin(BLYNK_AUTH_TOKEN, WIFI_SSID, WIFI_PASSWORD, "blynk.cloud", 80); 

pinMode(motorB_1A, OUTPUT); 
pinMode(motorB_2A, OUTPUT); 

configTime(7 * 3600, 0, "pool.ntp.org"); 

Blynk.syncVirtual(V1); 

timer.setInterval(10000L, updateBlynkTanggal); 
} 

void loop() { 
  Blynk.run(); 
  timer.run(); 

  struct tm timeinfo; 
  if (!getLocalTime(&timeinfo)) { 
    Serial.println("Failed to obtain time"); 
    return; 
  } 

  static int lastCheckedMinute = -1; 
  if (timeinfo.tm_min != lastCheckedMinute) { 
    pumpActive = false; 
    lastCheckedMinute = timeinfo.tm_min; 
  } 

  if (systemActive && !pumpActive && 
    ((timeinfo.tm_wday == 2 || timeinfo.tm_wday == 5) && 
     timeinfo.tm_hour == 23 && (timeinfo.tm_min == 27 || timeinfo.tm_min == 28))) { 

  Serial.println("Turning pump ON"); 
  startPump(); 
  pumpStartTime = millis(); 
  pumpOn = true; 
  pumpActive = true; 

  String lastDate = formatTanggal(timeinfo); 
  Firebase.setString(fbdo, "/pump/tanggalTerakhir", lastDate); 

  struct tm nextTime = timeinfo; 
  if (timeinfo.tm_wday == 2) { 
    nextTime.tm_mday += 3; 
  } else if (timeinfo.tm_wday == 5) { 
    nextTime.tm_mday += 4; 
  } 
  mktime(&nextTime); 

  String nextDate = formatTanggal(nextTime); 
  Firebase.setString(fbdo, "/pump/tanggalSelanjutnya", nextDate); 

  logPumpEvent(timeinfo, "ON"); 
} 

  if (pumpOn && (millis() - pumpStartTime >= 16590)) { 
    stopPump(); 
    pumpOn = false; 
    Serial.println("Pump turned OFF after 17 seconds"); 
  } 
} 