# 整目录迁移到树莓派

全部项目源码、配置、图、测试、文档均在 nfc-record-player 下。Mac 的 Colima 虚拟机与 Docker 内部缓存由工具管理，不在项目目录，也无需复制到树莓派。

## 前提

树莓派使用 64 位 ARM Linux，并已安装 Docker Engine 和 Docker Compose 插件，当前用户可以使用 Docker。连接 HomePod 所在局域网。树莓派无需 Colima。

## 文件范围

- `compose.yaml`、`config/`、`tools/`、`docs/`、`diagrams/`、`tests/`：直接复制。
- `.env`（如果有）：保留以保持镜像版本一致，不要发到公共仓库。
- `runtime/`（初始化后产生）：HA/MA 的数据库、登录态和配置。先停止应用，再用保留权限的方式复制；含凭据，勿公开。
- `artifacts/images.tar`（可选生成）：Docker 镜像离线包；不是源码，不要提交到 Git。

Mac 上下载完成、虚拟机仍运行时执行 `bash tools/dev.sh export`，将镜像保存到项目内的 artifacts/images.tar。
如果虚拟机已停止，可用 `colima start nfc-player --activate=false` 启动原 profile，再 export；不需要启动 HA/MA。
离线包较大，复制前确认目标磁盘空间。当前 Mac 为 ARM64；这些镜像不能用于 32 位树莓派系统。

拷贝整个目录后，在树莓派目录执行：

```bash
# 有离线包：
bash tools/linux.sh load
# 或联网下载，二选一：
bash tools/linux.sh prepare

bash tools/linux.sh start
```

浏览器访问 http://<树莓派IP>:8123 和 :8095。迁移已有配置时可能需要重新确认 AirPlay 配对、账号登录状态。
Mac 和树莓派不要同时运行同一份播放配置。这里仍采用显式启动，不自动开机运行；开机策略在基础链路稳定后决定。

Linux 脚本已做静态检查，尚未在真实树莓派运行。
