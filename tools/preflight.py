"""Read-only preflight; never dumps environment variables or credentials."""
import platform
import shutil
import subprocess
import sys


def check(label, command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[未通过] {label}: {exc}")
        return False
    print(f"[{'通过' if result.returncode == 0 else '未通过'}] {label}")
    print((result.stdout or result.stderr).strip()[:1600])
    return result.returncode == 0


print(f"系统: {platform.system()} / {platform.machine()}")
ok = check("Colima", ["colima", "version"])
ok = check("Docker CLI", ["docker", "--version"]) and ok
compose = ["docker-compose", "version"] if shutil.which("docker-compose") else ["docker", "compose", "version"]
ok = check("Compose", compose) and ok
running = check("项目独立 Docker 环境", ["docker", "--context", "colima-nfc-player", "info", "--format", "{{.OperatingSystem}}"])
print("下一步：先运行 bash tools/dev.sh prepare 下载；回家后运行 bash tools/dev.sh start。")
print("配置使用 Linux VM 桥接 + 容器 host 网络；普通 NAT 的网页可达不代表 AirPlay 可用。")
sys.exit(0 if ok and running else 1)
