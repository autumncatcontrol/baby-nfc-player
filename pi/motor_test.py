#!/usr/bin/env python3
"""马达 PWM 测试：正转/反转，速度从慢到快"""
from gpiozero import Motor
from time import sleep
import sys

IN_A = 17   # 物理 11 脚
IN_B = 27   # 物理 13 脚

m = Motor(forward=IN_A, backward=IN_B)
print("开始测试：每个速度 3 秒", flush=True)
try:
    for s in [0.25, 0.4, 0.55, 0.7, 0.85, 1.0]:
        print(f"正转 {int(s*100)}%", flush=True)
        m.forward(s); sleep(3)
    m.stop(); sleep(1)
    for s in [0.25, 0.5, 0.75, 1.0]:
        print(f"反转 {int(s*100)}%", flush=True)
        m.backward(s); sleep(3)
    m.stop()
    print("测试结束", flush=True)
except KeyboardInterrupt:
    m.stop()
    print("已停止", flush=True)
