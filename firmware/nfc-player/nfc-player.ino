#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_PN532.h>

// ================= 配置 =================
// 敏感信息放在 secrets.h（已被 .gitignore 忽略）
// 首次使用：cp secrets.example.h secrets.h 然后填入自己的 WiFi 和树莓派地址
#include "secrets.h"
const char* WIFI_SSID = WIFI_SSID_DEF;
const char* WIFI_PASS = WIFI_PASS_DEF;
const char* BRIDGE    = BRIDGE_URL;

// ================= 引脚 =================
#define PIN_SDA 21
#define PIN_SCL 22
#define PIN_INA 26
#define PIN_INB 25
#define PIN_BTN 27
#define BTN_ENABLED 1   // 按键模块（V→3V3, G→GND, S→GPIO27）

const int PWM_FREQ = 20000;
const int PWM_RES  = 8;
const int MOTOR_DUTY = 77;          // 默认 30%（服务端可下发 0~100）

Adafruit_PN532 nfc(-1, -1);

int motorCmd = 0;                    // 服务端下发的马达指令
int lastApplied = -1;
int waitingFlag = 0;
unsigned long btnOverrideUntil = 0;   // 按钮按下后的本地优先期
unsigned long lastReport = 0;
String lastUid = "";
unsigned long lastBtnMs = 0;
bool btnPrev = false;
unsigned long lastBeat = 0;
uint32_t pnFw = 0;
String lastGoodUid = "";
String lastSensed = "";          // 最近一次成功读到的卡
unsigned long lastGoodAt = 0;     // 最近一次成功的时间
const unsigned long HOLD_MS = 1500; // 1.5 秒内有成功读取，就认为卡还在

void applyMotor(int pct) {
  if (pct == lastApplied) return;
  lastApplied = pct;
  int duty = 0;
  if (pct > 0) {
    duty = map(pct, 1, 100, 20, 255);
    if (duty < 20) duty = 20;
  }
  ledcWrite(PIN_INA, duty);
  Serial.printf("[MOTOR] %d%% (duty=%d)\n", pct, duty);
}

String readUid() {
  uint8_t uid[7] = {0};
  uint8_t len = 0;
  if (nfc.readPassiveTargetID(PN532_MIFARE_ISO14443A, uid, &len, 120)) {
    String s = "";
    for (uint8_t i = 0; i < len; i++) {
      if (i) s += ":";
      if (uid[i] < 0x10) s += "0";
      s += String(uid[i], HEX);
    }
    s.toUpperCase();
    return s;
  }
  return "";
}

void report(const String &uid) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  String path = "/card?uid=" + (uid.length() ? uid : String(""));
  http.begin(String(BRIDGE) + path);
  http.setTimeout(2000);
  int code = http.GET();
  if (code == 200) {
    String body = http.getString();
    int idx = body.indexOf("\"motor\":");
    if (idx >= 0) {
      if (millis() > btnOverrideUntil) {              // 按钮刚按下时不接受服务端旧值
        motorCmd = body.substring(idx + 8).toInt();   // 保留百分比（0~100）
      }
      int wi = body.indexOf("\"waiting\":");
      if (wi >= 0) {
        int after = body.indexOf(":", wi) + 1;
        waitingFlag = (body.substring(after).indexOf("true") >= 0) ? 1 : 0;
      }
    }
  } else {
    Serial.printf("[HTTP] /card -> %d\n", code);
  }
  http.end();
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n=== NFC 唱片机（纯传感器模式）===");

  pinMode(PIN_INB, OUTPUT);
  digitalWrite(PIN_INB, LOW);
  ledcAttach(PIN_INA, PWM_FREQ, PWM_RES);
  ledcWrite(PIN_INA, 0);
  pinMode(PIN_BTN, INPUT);   // 模块自带下拉，按下=HIGH

  Wire.begin(PIN_SDA, PIN_SCL);
  nfc.begin();
  uint32_t v = nfc.getFirmwareVersion();
  pnFw = v;
  if (!v) Serial.println("[NFC] PN532 未找到");
  else {
    Serial.printf("[NFC] PN532 %d.%d\n", (v >> 16) & 0xFF, (v >> 8) & 0xFF);
    nfc.SAMConfig();
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.printf("[WiFi] 连接 %s", WIFI_SSID);
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) { delay(300); Serial.print("."); }
  Serial.printf("\n[WiFi] IP=%s\n", WiFi.localIP().toString().c_str());
  Serial.println("准备工作：放卡 / 转卡");
}

void loop() {
  // 马达转动时 EMI 太强：每 2.5 秒开一个 350ms 的"读卡窗口"
  unsigned long nowMs = millis();
  bool readWindow = (waitingFlag && motorCmd > 0) && (nowMs % 800 < 280);
  String raw;
  if (readWindow) {
    ledcWrite(PIN_INA, 0);          // 窗口内暂停马达
    raw = readUid();
    ledcWrite(PIN_INA, map(motorCmd, 1, 100, 20, 255));
  } else {
    raw = readUid();
  }
  if (raw.length()) {
    if (readWindow && raw != lastSensed) {
      lastSensed = raw;
      Serial.printf("[SENSE] 窗口内读到卡 %s\n", raw.c_str());
      if (WiFi.status() == WL_CONNECTED) {
        HTTPClient http;
        http.begin(String(BRIDGE) + "/sense?uid=" + raw);
        http.setTimeout(4000);
        http.GET();
        http.end();
      }
    }
    lastGoodUid = raw;
    lastGoodAt = millis();
  }
  // 去抖动：短时间内的偶发读失败不算"卡走了"
  String uid = (lastGoodAt && millis() - lastGoodAt < HOLD_MS) ? lastGoodUid : String("");

  if (uid != lastUid) {
    if (uid.length()) Serial.printf("[NFC] 卡片 %s\n", uid.c_str());
    else Serial.println("[NFC] 无卡");
    lastUid = uid;
  }

  // 每 800ms 上报一次当前卡片状态，服务端回传马达指令
  if (millis() - lastReport > 400) {
    lastReport = millis();
    report(uid);
  }

  applyMotor(motorCmd);

  // 按钮：切换 播放/停止（按下=HIGH，模块自带下拉）
#if BTN_ENABLED
  bool btnNow = (digitalRead(PIN_BTN) == HIGH);
  if (btnNow && !btnPrev && millis() - lastBtnMs > 300) {
    lastBtnMs = millis();
    // 立即本地切换，马达响应 <100ms
    if (motorCmd > 0) { motorCmd = 0; }
    else { motorCmd = 30; }
    btnOverrideUntil = millis() + 1500;
    applyMotor(motorCmd);
    Serial.printf("[BTN] 按下 卡=%s\n", lastGoodUid.length() ? lastGoodUid.c_str() : "-");
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;
      http.setConnectTimeout(1500);
      String path = "/btn?uid=" + (lastGoodUid.length() ? lastGoodUid : String(""));
      http.begin(String(BRIDGE) + path);
      http.setTimeout(4000);
      int code = http.GET();
      Serial.printf("[BTN] HTTP %d\n", code);
      http.end();
    }
  }
  btnPrev = btnNow;
#endif

  // 心跳：每 3 秒打印一次内部状态（便于无串口交互时排查）
  if (millis() - lastBeat > 3000) {
    lastBeat = millis();
    uint32_t live = nfc.getFirmwareVersion();   // 实时探测 PN532
    Serial.printf("[HB] wifi=%d fw=%08X live=%08X uid=%s motor=%d\n",
                  WiFi.status() == WL_CONNECTED, pnFw, live,
                  uid.length() ? uid.c_str() : "-", motorCmd);
  }

  delay(50);
}
