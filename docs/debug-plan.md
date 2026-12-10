# 调试方案（分层排查）

> 出问题时，**从上往下逐层验证**，不要一次改多个变量。

## 链路分层

```
① PN532 读卡  →  ② ESP32 发 HTTP  →  ③ 桥接服务  →  ④ MA  →  ⑤ HomePod
                                                      ↓
                                                  ⑥ 马达转动
```

## 每层的「通过标准」和「验证方法」

| 层 | 通过标准 | 怎么验证 |
|---|---|---|
| **① 读卡** | 串口打印出 7 字节 UID | 只烧「读卡测试」草图，不连 WiFi |
| **② HTTP** | 串口打印 `HTTP 200` | 手机/电脑上先 curl 一遍，确认桥接正常 |
| **③ 桥接** | curl 返回 `{"status":"playing"}` | `curl "http://192.168.110.35:8080/play?card=TEST0001"` |
| **④ MA** | 日志出现 `player_queues/play_media` | `docker logs -f ma` |
| **⑤ HomePod** | 出声 | 用 MA 网页点播放 |
| **⑥ 马达** | 转起来 | 只烧「马达测试」草图 |

## 三个独立测试草图（关键：隔离变量）

### 草图 A：只测马达（不碰 NFC/WiFi）
- 按钮按下 → 马达转；再按 → 停
- 验证：TC118S 接线、PWM 速度、正反转

### 草图 B：只测读卡（不碰 WiFi/马达）
- 串口每 500ms 打印一次卡片 UID
- 验证：PN532 的 I2C 接线、拨码开关、供电

### 草图 C：全链路
- 读卡 → HTTP → 桥接 → MA → HomePod
- 马达按「播放中」状态转动

## 常用命令卡片

```bash
# 桥接服务
curl "http://192.168.110.35:8080/health"
curl "http://192.168.110.35:8080/status"
curl "http://192.168.110.35:8080/cards"
sudo journalctl -u record-bridge -f          # 实时日志

# Music Assistant
sudo docker logs -f ma                        # 实时日志
curl "http://192.168.110.35:8095/info"        # 服务信息

# 树莓派
ip -4 addr show | grep inet
ping -c2 192.168.110.39                       # 探 HomePod
```

## 串口日志建议格式（ESP32 侧）

```
[BOOT]  WiFi connected, ip=192.168.110.xx
[NFC]   card=04A2B3C4
[HTTP]  GET /play?card=04A2B3C4 -> 200 {"status":"playing"}
[BTN]   pressed -> state=PLAYING
[ERR]   http failed: -1
```

**每一层都打印，出问题时一眼看出断在哪。**

## 常见故障 → 最可能原因

| 现象 | 最可能原因 |
|---|---|
| 读不到卡 | PN532 拨码没设 I2C / SDA-SCL 接反 / 没供电 |
| 读到卡但 HTTP 失败 | WiFi 没连上 / IP 写错 / 桥接服务没起 |
| HTTP 200 但没声音 | HomePod 没被 MA 发现 / 音量 0 / queue_id 变了 |
| 声音有了但马达不转 | TC118S 的 INA/INB 电平 / 马达供电没接 / 共地没做 |
| 马达转但唱片打滑 | 磁力不足 / 铁片太薄 / 转盘不平 |

## 调试原则

1. **一次只改一个变量**
2. **先手工验证每一层**（curl / MA 网页），再接 ESP32
3. **日志永远开着**（`journalctl -f` + 串口监视器）
4. 出问题先问：**「断在哪一层？」**，而不是「为什么不行」
