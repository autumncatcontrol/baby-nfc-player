# NFC 小唱片机 · baby-nfc-player

给宝宝做的一台"实体唱片机"：**按按钮 → 转盘慢转 → 放上带 NFC 标签的唱片 → 自动播放对应歌曲（单曲循环）→ 再按按钮停止。**

> 想做这个东西的起因很简单：4 岁的女儿喜欢点歌，但手机点歌对她来说太抽象。
> 唱片是看得见、摸得着、可以自己挑的 —— 所以她能"自己操作"，而不是"看大人演示"。

![唱片机](docs/images/hero.jpg)

> 📷 把实拍照放到 `docs/images/hero.jpg` 就会显示在这里

## 它长什么样

```
          ┌─────────────┐
          │   NFC 唱片    │  ← 100mm 圆片，背面贴 3 张 NFC 标签 + 磁铁
          └──────┬──────┘
                 │ 磁吸 + 自定位
        ╔════════╧════════╗
        ║   壳体 150×150×50  ║  ← 3D 打印 / 木板 / 纸壳
        ║  马达 + 读卡器     ║
        ╚════════╤════════╝
                 │ WiFi
        ┌────────┴────────┐
        │  树莓派桥接服务     │  ← 状态机、歌单映射
        └────────┬────────┘
                 │ WebSocket
   Music Assistant → QQ 音乐 → AirPlay → HomePod
```

## 为什么把逻辑放在服务端

设备端（ESP32）只做两件事：**读卡** + **按指令转马达**。
所有"什么时候播、播什么、什么时候停"都在树莓派上的 Python 服务里。

好处：

- 改播歌规则不用重新烧固件
- 卡片和歌曲的映射是一个可热改的 `cards.json`
- 出问题时，`curl /motor` 就能看到整台机器的状态

## 硬件

| 件 | 型号 | 说明 |
|---|---|---|
| 主控 | ESP32-S3 | WiFi + I2S |
| 读卡 | PN532（I²C） | **必须 5V 供电**，见下方踩坑 |
| 马达 | N20 减速电机 | + TC118S 驱动板 |
| 按钮 | 24mm 街机按钮 | 手感适合"长按" |
| 宿主 | 树莓派 5 | Music Assistant + 桥接服务 |
| 音箱 | HomePod | AirPlay 目标 |

## 工作流

1. 按按钮 → 马达以 10% 转速慢转，等待感应
2. 放上唱片 → 读卡窗口内感应到 UID → 播放对应歌曲，马达加速到 25%
3. 再按按钮 → 停止

## 关键踩坑（都写在 docs 里）

| 坑 | 原因 | 解法 |
|---|---|---|
| 能读到固件版本但读不到卡 | PN532 用 3V3 供电，被 ESP32 的 WiFi 峰值拖垮 | **改吃 5V** |
| 马达一转就读不到卡 | 有刷马达 EMI（实测成功率 0%） | **读卡窗口**：转 800ms 停 280ms |
| 播放 1 秒就停 | 固件把 `motor:30` 压成了 `motor:1` | 保留百分比 |
| 按钮按两次才生效 | 没做边沿检测 | `btnPrev` 边沿检测 |
| 电压 3.3~4.4V 乱跳 | ESP32 的 GND 接到了别的脚 | 接回 GND |

## 目录

```
bridge/      树莓派桥接服务（HTTP → Music Assistant）
firmware/    ESP32 固件（Arduino）
models/      壳体 3D 模型（OpenSCAD 参数化）
covers/      唱片封面生成脚本（Pillow → A4 PDF）
pi/          部署到树莓派的脚本
docs/        设计文档、踩坑记录、调试计划
diagrams/    数据链路图 / 接线图
```

## 快速开始

### 1. 桥接服务（树莓派）

```bash
cp bridge/config.example.json bridge/config.json   # 填入 MA 地址与 token
cp bridge/cards.example.json  bridge/cards.json
python3 bridge/bridge.py
```

### 2. 固件（ESP32-S3）

```bash
cd firmware/nfc-player
cp secrets.example.h secrets.h    # 填入 WiFi 与树莓派地址
# 用 Arduino IDE 或 arduino-cli 编译上传
```

### 3. 唱片

`covers/make_covers.py` 会生成 A4 排版好的 100mm 圆形封面 PDF，打印在不干胶纸上剪下来贴到唱片片上。

## 已知限制

- **马达转动时读卡率 0%** —— 靠读卡窗口绕开，等待阶段有轻微顿挫
- **AirPlay 建连 3~5 秒** —— 暂停/恢复能优化到 0.3s，但会占用 HomePod
- 25mm 标签读距约 2~3.5cm；17mm 抗金属标签更短

## License

Apache-2.0
