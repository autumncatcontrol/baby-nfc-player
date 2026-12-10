# 今晚：Home Assistant → QQ 音乐 → HomePod

## 范围和当前状态

已准备 Compose、独立 Colima 启动脚本、HA 播放/暂停脚本。尚未启动服务、登录 QQ 音乐或在 HomePod 上验证。
不需要 NFC 卡、不需要树莓派。HA Container 没有应用商店，MA 是另一个容器，随后在 HA 中添加集成。

## 1. 网络与依赖

让 Mac 和 HomePod 连接同一个家庭局域网，避免访客网络/客户端隔离。无需主动关闭所有 VPN；若发现失败，先检查局域网访问和分流。

macOS 的 Docker 实际运行在 Linux VM 中。容器 `network_mode: host` 只共享 VM 网络，不直接共享 Mac 网络。
因此这里使用 Colima 桥接网络，把 VM 接入家庭 LAN；选错网卡、路由器不接受额外 MAC 或 Wi-Fi 桥接失败，都可能阻止发现。
桥接可用性必须实测。如果 VM 无法获得家庭网段的地址，可尝试有线网卡，或改用有桥接能力的 Linux/HAOS VM；不要把普通端口映射当成替代。

Mac 已发现 Colima v0.10.3 和 Docker CLI。Compose 依赖安装结果见 README 的最新记录。缺少时：`brew install docker-compose`。

### 现在：只下载准备

```bash
cd /Users/uno/CrommaCodeProject/nfc-record-player
bash tools/dev.sh prepare
```

只准备 VM 基础镜像和 HA/MA 容器镜像，不创建应用配置、不启动 HA/MA、不登录账号。
macOS 的 Docker 拉取镜像需要 Linux 引擎，因此会临时启动独立 profile `nfc-player` 的 VM，采用普通 NAT 网络；结束（包括下载失败）会尝试关闭该 VM，已下载内容保留。可以重试同一命令。
不会操作已有的 default profile，也不切换全局 Docker context。若项目 VM 正在运行，prepare/start 会先停止它以切换网络；因此勿在已有播放会话时执行。
为保证准备阶段不自动启动旧容器，本地联调配置采用 `restart: "no"`。

### 回家：启动，不拉取应用镜像

```bash
bash tools/dev.sh start
bash tools/dev.sh address
```

start 复用同一 VM 的镜像缓存，切换到桥接模式，检查所有应用镜像已存在，再用 `--pull never --no-build` 启动 HA/MA。缺少镜像时明确报错，回到 prepare 下载。
桥接的系统网络辅助组件首次初始化可能仍需要网络和管理员认证；start 不保证整台机器完全离线启动，QQ 音乐播放本来也需要联网。
默认桥接 Wi-Fi `en0`；有线可用 `NFC_NETWORK_INTERFACE=enX bash tools/dev.sh start`。
`check` 在项目 VM 关闭时报告未运行是预期行为。

从 `address` 输出选择与家庭网络同网段的 VM IPv4 地址，不要选择 docker0、loopback 或内部 NAT 地址。
浏览器访问 `http://<VM_IP>:8123`（HA）和 `http://<VM_IP>:8095`（MA）；首次初始化需要等待。
数据库/登录态在被 gitignore 排除的 `runtime/`，不要提交或分享这个目录。首次 HA 拉取 stable；MA 暂设文档显示的 2.10.13，可用环境变量覆盖。成功后记录镜像 digest。

## 2. 创建账号并配置 MA

1. 打开 HA 完成新用户初始化，再打开 MA 完成它自己的初始化。
2. MA 设置 → Music Sources → QQ Music。用 **QQ 音乐 App** 扫二维码登录，不能用 QQ/微信代扫。
3. MA 设置 → Player Providers → AirPlay；检查是否发现 HomePod，按提示完成配对。
4. 如果 HomePod 拒绝接入，检查“家庭 App → 家庭设置 → 扬声器与电视的访问权限”。MA 文档说明“仅共享此家庭的用户”会阻止接入，可改为“同一网络上的所有人”；如果启用了密码，在 MA 中配置，不要发到聊天中。
5. 选择 HomePod，先调到较低音量，播放 QQ 音乐里账号有权播放的一首歌。确认真正出声，随后测试一份歌单。

这一步失败先排查 MA，不要同时调试 HA 自动化。保存可播放媒体的 URI（从 MA 分享/详情中复制，菜单随版本可能不同），不要使用临时 CDN URL。

## 3. 从 Home Assistant 触发

HA → 设置 → 设备与服务 → 添加集成 → Music Assistant。
如果未自动发现，填 `http://127.0.0.1:8095`（本配置两容器都用同一 VM 的 host 网络），按集成向导完成认证；也可填 VM 的 LAN 地址。

启用 HA 个人资料里的高级模式后，进入开发者工具 → 动作，选择 `script.nfc_test_play`，使用表单选 **MA 集成创建的 HomePod 实体**，填写媒体 URI 和起始音量。
不要误选 Apple TV 集成提供的同名 HomePod。也可用以下 YAML，替换占位值：

```yaml
action: script.nfc_test_play
data:
  player_entity: media_player.替换为MA的HomePod实体
  media_uri: 替换为已验证的MA媒体URI
  volume: 0.15
```

暂停：

```yaml
action: script.nfc_test_pause
data:
  player_entity: media_player.替换为MA的HomePod实体
```

继续播放可直接调用 HA 的 `media_player.media_play`，目标选择同一个 MA 实体。
这是软件控制验证，不能代表 HomePod 的 Siri/触控回传已经可用，要另测。

## 4. 验收与排错

- MA 手动播放单曲/歌单成功。
- HA 脚本正确触发同一曲目，暂停/继续、音量可用。
- HomePod 顶部和 Siri 的音量、暂停、恢复分别记录结果。
- 两首歌连续播放、网络空闲后再播放成功。
- 服务重启后恢复访问；不要求自动开始播放。

```bash
bash tools/dev.sh status
bash tools/dev.sh logs music-assistant
bash tools/dev.sh logs homeassistant
bash tools/dev.sh stop
bash tools/dev.sh vm-stop
```

`stop` 保留数据。请勿随意删除 VM 或 runtime。日志可能含私人媒体或地址，分享前检查。
若更新了 `config/homeassistant/scripts.yaml`，启动脚本不会覆盖运行配置；需主动复制到 runtime 对应文件，再从 HA 重载脚本。

## 参考

- https://www.music-assistant.io/installation/
- https://www.music-assistant.io/music-providers/qqmusic/
- https://www.music-assistant.io/player-support/airplay/
- https://www.home-assistant.io/actions/music_assistant.play_media/
- https://colima.run/docs/commands/

## 已定位：镜像拉取报 `[::1]:53 connection refused`

2026-11-26 实机发现 VM 的 `/etc/resolv.conf` 指向缺失的 systemd-resolved stub，且对应服务未安装。
启动脚本现仅在解析文件缺失或已由本项目托管时，使用当前 macOS 的首个非回环 IPv4 DNS 生成 VM 专用解析配置。
切换网络后重新启动会刷新这个地址，也可用 `NFC_DNS=<可达DNS地址>` 显式覆盖。不会改 Mac 全局 DNS。
已验证 VM 可解析 ghcr.io、HTTPS 返回预期的 401 鉴权挑战，并实际开始下载 MA 2.10.13 镜像。
浏览器直接打开 GHCR manifests URL 返回 UNAUTHORIZED 是正常鉴权挑战，不能据此判断 Docker pull 失败。

## 已定位：DNS 正常但大镜像层长期无进度

2026-11-26：VM 的 curl 继承了代理，但 Docker daemon 的 HTTP/HTTPS Proxy 为空，镜像下载仍直连。
已添加 tools/configure-vm-proxy.sh，在 VM 启动后同步其现有代理到项目 VM 的 Docker systemd drop-in；配置变化时重启 daemon，未配置代理时移除本项目 drop-in。
脚本源码在项目目录；生成的运行环境配置位于项目 VM 内，不包含在迁移到树莓派的配置里。Linux 环境应根据当地网络独立配置 Docker 代理。
已确认 Docker HTTPS proxy configured，重新串行拉取验证中。是否完成以 downloads 命令为准。
