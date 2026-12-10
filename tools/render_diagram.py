from pathlib import Path
from html import escape
p=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="900" viewBox="0 0 1280 900"><defs><marker id="blue" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#3265b0"/></marker><marker id="green" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#16866d"/></marker></defs><rect width="1280" height="900" fill="white"/>']
def text(x,y,lines,size=15,color='#243247',anchor='middle'):
 for i,line in enumerate(lines):p.append(f'<text x="{x}" y="{y+i*(size+8)}" text-anchor="{anchor}" font-family="PingFang SC,Arial,sans-serif" font-size="{size}" fill="{color}">{escape(line)}</text>')
def box(x,y,w,h,lines,fill='#eef4ff',stroke='#9db8f2'):
 p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}"/>');text(x+w/2,y+30,lines)
def arrow(d,x,y,lines,green=False):
 c='#16866d' if green else '#3265b0'; mid='green' if green else 'blue'
 p.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{3 if green else 2}" marker-end="url(#{mid})"/>');text(x,y,lines,13,c)
text(40,48,['NFC 小唱片 → QQ 音乐 → HomePod'],27,anchor='start')
text(40,80,['蓝色：控制 / 元数据    绿色：音频数据    ｜    拟议方案，尚未联调'],15,anchor='start')
box(245,120,275,340,['墙上插槽装置 · USB 供电'],'#f7f8fa','#d5dae1')
box(610,120,300,520,['树莓派 / 常开电脑'],'#f7f8fa','#d5dae1')
box(30,210,170,100,['NFC 小唱片','无源标签','UID / 可选 NDEF'],'#f3eeff','#b9a6f0')
box(275,210,215,75,['PN532 读卡模块','射频识别 / 读取标签'])
box(275,365,215,75,['ESP32 + ESPHome','轮询 / 在位检测 / 防抖'])
box(650,195,220,75,['卡片映射配置','tag_id → 歌单 / 音箱'],'#f3eeff','#b9a6f0')
box(650,365,220,75,['Home Assistant','事件处理 / 自动化'])
box(650,550,220,75,['Music Assistant','鉴权 / 队列 / 音频处理'],'#e7f6ec','#8bcb9f')
box(1030,365,220,100,['QQ 音乐服务','登录态 / 元数据','歌曲资源解析'],'#f2f4f7','#b8c0cc')
box(1030,550,220,75,['音频资源 / CDN','音频字节流'],'#e7f6ec','#8bcb9f')
box(650,760,220,80,['HomePod','AirPlay 接收 / 扬声器'],'#e7f6ec','#8bcb9f')
arrow('M200 250 L275 250',237,190,['① NFC','13.56 MHz'])
arrow('M382 285 L382 365',440,316,['② I²C / SPI','命令 / 响应'])
arrow('M490 402 L650 402',570,323,['③ Wi-Fi / TCP','ESPHome API','tag_id + 设备ID'])
arrow('M760 270 L760 365',811,310,['查映射'])
arrow('M760 440 L760 550',760,480,['④ MA 播放动作','媒体 + 音箱 + 队列策略'])
arrow('M870 570 L955 570 L955 415 L1030 415',1023,495,['⑤ 鉴权 / 资源解析','请求与响应'])
arrow('M1030 595 L870 595',950,652,['⑥ HTTP(S)','拉取音频'],True)
arrow('M760 625 L760 760',828,682,['⑦ 局域网 AirPlay','音频流 + 会话控制'],True)
box(30,520,490,320,[],'#fff9db','#e9d58a')
text(55,553,['交互与边界'],19,anchor='start')
text(55,595,['插入：识别 → 选歌 → 播放','拔出：防抖 → 移除事件 → HA 请求 MA 暂停','音频经过树莓派上的 MA，不经过 HA / ESP32','HomePod 可调音量；第三方流暂停 / 恢复需实测','QQ 音乐接入由社区维护，平台更新可能影响兼容','卡片只存身份，不存歌曲或账号凭据'],15,anchor='start')
p.append('</svg>')
f=Path(__file__).resolve().parents[1] / 'diagrams' / 'nfc-homepod-dataflow.svg';f.write_text('\n'.join(p))
import xml.etree.ElementTree as E
E.parse(f)
print(f)
