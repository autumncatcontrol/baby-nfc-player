/*
 * PWM 扫描测试：找到马达的「平滑区间」
 *
 * 接线（TC118S）：
 *   模块 V     -> 5V（外部电源，别从 ESP32 取）
 *   模块 G     -> GND（和 ESP32 共地！）
 *   模块 IN-A  -> GPIO 26（固定低电平）
 *   模块 IN-B  -> GPIO 25（PWM）
 *   模块 OUT-A/B -> 马达
 *
 * 逻辑：A低 + B高 => 正转；A低 + B低 => 停。
 * 所以 PWM 加在 B 上，占空比 = 速度（直觉一致）。
 *
 * 串口 115200。每档 4 秒，听哪一档开始变顺。
 */

const int PIN_INA = 26;
const int PIN_INB = 25;
const int PWM_FREQ = 20000;   // 20kHz，超出人耳，减少啸叫
const int PWM_RES  = 8;       // 8 bit -> 0..255

void setup() {
  Serial.begin(115200);
  delay(500);
  pinMode(PIN_INA, OUTPUT);
  digitalWrite(PIN_INA, LOW);             // A 固定低
  ledcAttach(PIN_INB, PWM_FREQ, PWM_RES); // ESP32 core 3.x
  Serial.println("\n=== PWM 扫描测试 ===");
  Serial.println("每档 4 秒，观察哪一档开始平滑");
}

void loop() {
  for (int duty = 25; duty <= 255; duty += 25) {   // 约 10% -> 100%
    ledcWrite(PIN_INB, duty);
    int pct = duty * 100 / 255;
    Serial.printf("占空比 %3d%%  (duty=%d)\n", pct, duty);
    delay(4000);
  }
  ledcWrite(PIN_INB, 0);
  Serial.println("--- 一轮结束，2 秒后重来 ---\n");
  delay(2000);
}
