# 需求、方案与决策

更新：2026-11-26

## 用户目标与已有资源

- 一盒定制图案、形状、有小唱片触感的 NFC 实体唱片。
- 宝宝自行挑选，插入墙上或其他固定位置的装置即播放。
- 喜欢 Yoto 的产品完成度，但不喜欢薄卡片触感；期望联网管理音乐，避免反复拔卡维护 MP3 文件。
- 已有大号 HomePod，主要使用 QQ 音乐；具体 HomePod 代际及 QQ 音乐会员权益未确认。
- 有闲置 iPad；可做管理面板或 AirPlay 播放端，不能直接替代本方案的 HA/MA 服务端。
- 希望装置外观简洁，有质感；第一版尽量没有额外实体按钮。

## 拟议架构（尚未实测）

墙上装置：PN532 NFC 读卡模块 + ESP32（ESPHome 固件）+ 插槽外壳 + 电源。
常开主机：树莓派或其他合适电脑，运行 Home Assistant（HA）和 Music Assistant（MA）。
播放端：已有 HomePod。

控制流：NFC 标签 → PN532 → I²C/SPI → ESP32 → Wi-Fi/TCP、ESPHome Native API → HA 标签事件 → 卡片与歌曲/歌单映射 → MA 播放动作。
音频流：QQ 音乐资源 → MA 所在主机 → AirPlay → HomePod。

- ESP32/读卡器和 HA 不转发音频，MA 所在主机持续在音频通路上。
- NFC 可只读 UID 做绑定，也可写入 NDEF 业务标识；不把临时音频 URL 或账号凭据写入卡片。
- 支持 NFC 读写的手机可通过 NFC Tools 或 HA Companion 写标签，是否需要写卡取决于选定标识方案。
- 墙上装置与树莓派可分开放置；不是必须把树莓派装进唱片机外壳。
- 备选：支持 Linux 的 USB 读卡器或 GPIO 模块直接连接主机，不使用 ESP32。

## 交互方向

- 插入播放；拔出暂停，需检测在位并防抖。
- 重新插入同一张的续播策略待实现和确认。
- 音量优先使用 HomePod 语音/顶部触控，家长可通过管理面板控制。
- HomePod 的语音/触控暂停、恢复能否正确控制 MA 的第三方 AirPlay 会话，必须实测。
- 考虑重复读卡、快速换卡、旧播放请求晚到、网络重连、主机重启时卡片仍在位等状态问题。

## 限制与待确认

- MA QQ 音乐适配器由社区维护，采用类似网页登录方式；平台更改可能导致失效。
- 曲目和音质受账号权益、地区和实际输出链路限制，不承诺全部曲目或源 Hi-Res 原样输出。
- QQ 音乐到 MA 的曲库同步并非保证即时。
- 需确认电脑操作系统、可常开设备、家庭网络、HomePod 版本及登录权益。
- 未采购树莓派、读卡器或样卡；不应先批量定制硬件。

## 参考资料

- [MA QQ 音乐接入](https://www.music-assistant.io/music-providers/qqmusic/)
- [MA AirPlay / HomePod](https://www.music-assistant.io/player-support/airplay/)
- [MA 安装](https://www.music-assistant.io/installation/)
- [HA 标签](https://www.home-assistant.io/integrations/tag/)
- [HA 的 MA 集成](https://www.home-assistant.io/integrations/music_assistant/)
- [ESPHome PN532](https://esphome.io/components/binary_sensor/pn532/)
- [ESPHome Native API](https://esphome.io/components/api/)
- [Yoto 自制卡](https://us.yotoplay.com/make-your-own)

参考页面在讨论中查询过；实际实施时核对所安装版本。

## 硬件选型草案（2026-11-26）

- 主机：Raspberry Pi 5 4GB、官方 27W USB-C 电源、64GB microSD、Pi 5 带风扇外壳；建议网线连接路由器。
- 墙上装置：ESP32-WROOM-32 USB-C 开发板与 PN532 I²C/SPI 模块，均选已焊排针；母对母杜邦线连接。USB 电源接 ESP32，再按实际模块电压规格给 PN532 供电。
- 样卡：NTAG213 5～10 张；先验证再定制外壳和批量卡片。读卡装置走 Wi-Fi，树莓派可走网线，均在同一家庭局域网。
- 型号、数量、搜索词见 draw.io 第二页「硬件采购与接线」和 diagrams/hardware-shopping.png。具体商品 SKU 未确认，尚未采购。
- 用户已确认两份容器镜像下载完成，并执行 vm-stop；家庭播放尚未验证。

## 家庭联调完成与外观更新（2026-11-26 晚）

用户确认实测成功：QQ 音乐 → Music Assistant → 客厅 HomePod 播放；HA 经 MA 暂停/恢复；HA 调用 script.nfc_test_play 指定 QQ 音乐媒体 URI 播放成功。

Mac 的 Colima 项目 VM 原为 shared 网络，不能原地改 mode；已通过保留 Docker 数据盘、备份 runtime 后重建为 bridged，恢复服务。家庭 DHCP 地址曾由 192.168.110.2 变为 192.168.110.10，导致 HA 连接旧地址失败；HA → MA 改用 http://127.0.0.1:8095 后用户确认实时状态恢复。不要把局域网临时 IP 当固定地址。

当前产品决定：
- 参考 MUJI 壁挂 CD 机外观，保留圆形 NFC 唱片慢速旋转效果。
- 不保留唱臂，不做拉电源线开关。
- 第一版采用外接电源，偏好白色电源线；不做电池版。
- 四个实体按钮：播放、暂停、音量加、音量减；独立电源开关方式待确定。
- KeLeBox 作为机械结构参考，不能直接套用其本地 TF 音乐固件。尚未拿到可分析的 3D 模型与源代码。
- 用户计划下单已讨论的树莓派，次日继续选读卡/控制/电机模块和 3D 打印外壳。购买完成尚未确认。

下一步：树莓派到货后，将 HA/MA 配置及账号数据迁移至 Raspberry Pi OS Lite 64-bit + Docker/Compose；验证指定歌曲播放、暂停/恢复、音量，以及重启后服务恢复。迁移后先停 Mac 实例，避免两套服务同时控制同一 HomePod。前端硬件、旋转机构和 NFC 链路尚未实测。
