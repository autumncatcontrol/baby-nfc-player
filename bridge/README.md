# 桥接服务（ESP32 → Music Assistant → HomePod）

跑在树莓派上的一个极简 HTTP 服务。ESP32 只需要发一个 GET 请求。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/play?card=<UID>` | 播放卡片对应的歌 |
| GET | `/stop` | 停止 |
| GET | `/resume` | 继续 |
| GET | `/status` | 当前播放状态（JSON） |
| GET | `/cards` | 查看卡片映射表 |
| GET | `/health` | 健康检查 |

返回示例：

```json
{"status":"playing","uid":"TEST0001","name":"卡农（钢琴）","uri":"qqmusic--...://track/..."}
```

未登记的卡返回 404，并带上 UID，方便登记：

```json
{"error":"未登记的卡片","uid":"DEADBEEF","hint":"把 UID 加到 cards.json 里"}
```

## 卡片映射（cards.json）

两种写法：

```json
{
  "A1B2C3D4": { "name": "卡农", "query": "卡农 钢琴" },
  "E5F6A7B8": { "name": "小星星", "uri": "qqmusic--A7S9QrTJ://track/003bTgTi4Aiym2" }
}
```

- `query`：每次播放时现场搜索（好写，但可能匹配到别的版本）
- `uri`：精确指定（推荐，稳定）

UID 可以带冒号也可以不带，服务会自动归一化。

## 部署（树莓派）

```bash
# 1. 依赖
sudo apt install -y python3-venv
python3 -m venv ~/bridge-venv
~/bridge-venv/bin/pip install websockets -i https://pypi.tuna.tsinghua.edu.cn/simple

# 2. 文件
mkdir -p ~/record-player
cp bridge.py config.json cards.json ~/record-player/
echo '<MA 长期令牌>' > ~/ma-token.txt && chmod 600 ~/ma-token.txt

# 3. 服务
sudo cp record-bridge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now record-bridge

# 4. 验证
curl "http://localhost:8080/health"
curl "http://localhost:8080/play?card=TEST0001"
```

## 配置（config.json）

| 字段 | 说明 |
|---|---|
| `ma_url` | Music Assistant 的 WebSocket 地址 |
| `token_file` | 长期令牌文件路径 |
| `queue_id` | 目标播放器的 queue id（HomePod 是 `ap2efecd2baf70`） |
| `port` | HTTP 端口，默认 8080 |
| `dedupe_seconds` | 同一张卡的重复触发去重窗口 |

## 排查

```bash
sudo systemctl status record-bridge
sudo journalctl -u record-bridge -f
```
