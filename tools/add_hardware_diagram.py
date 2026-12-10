from pathlib import Path
import xml.etree.ElementTree as E
p=Path(__file__).resolve().parents[1]/'diagrams/nfc-homepod-dataflow.drawio'
t=E.parse(p); f=t.getroot()
for old in list(f):
    if old.get('id')=='hardware-shopping': f.remove(old)
d=E.SubElement(f,'diagram',id='hardware-shopping',name='硬件采购与接线')
m=E.SubElement(d,'mxGraphModel',grid='1',page='0',background='#FFFFFF',adaptiveColors='auto')
r=E.SubElement(m,'root'); E.SubElement(r,'mxCell',id='0'); E.SubElement(r,'mxCell',id='1',parent='0')
def box(i,label,x,y,w=250,h=110,color='#EEF4FF',extra=''):
    c=E.SubElement(r,'mxCell',id=i,value=label,parent='1',vertex='1',style=f'rounded=1;whiteSpace=wrap;html=1;fontFamily=Helvetica;fontSize=16;fontColor=#1B1F24;spacing=12;fillColor={color};strokeColor=#AAB8CA;{extra}')
    E.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),attrib={'as':'geometry'})
def edge(i,a,b,label,color='#5273A8',dash=False):
    c=E.SubElement(r,'mxCell',id=i,source=a,target=b,value=label,parent='1',edge='1',style=f'edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=14;strokeWidth=2;strokeColor={color};fontColor={color};labelBackgroundColor=#FFFFFF;endArrow=block;dashed={int(dash)};')
    E.SubElement(c,'mxGeometry',relative='1',attrib={'as':'geometry'})
box('title','<b>NFC 小唱片机 · 硬件采购与连接</b><br>蓝色＝待购买　绿色＝家里已有　橙色箭头＝供电　虚线＝无线通信',40,10,1330,80,'none','strokeColor=none;fontSize=23;align=left;')
box('wall','<b>A · 墙上的读卡装置</b>　两块板装入同一个外壳',40,110,620,390,'#F7F8FA','verticalAlign=top;align=left;')
box('host','<b>B · 路由器附近的常开主机</b>',760,110,610,390,'#F7F8FA','verticalAlign=top;align=left;')
box('pn','<b>① PN532 NFC 模块 ×1</b><br>I²C / SPI · 已焊排针<br>读取卡片编号',80,190)
box('esp','<b>② ESP32 开发板 ×1</b><br>ESP32-WROOM-32 · USB-C<br>已焊排针 · 刷 ESPHome',370,190)
box('pi','<b>④ Raspberry Pi 5 ×1</b><br>4GB 内存 · 64 位系统<br>运行 Home Assistant + MA',800,190)
box('piacc','<b>主机配件</b><br>64GB microSD 卡 ×1<br>Pi 5 专用带风扇外壳 ×1',1090,190)
box('power1','<b>③ 读卡装置电源 ×1</b><br>合规 5V USB 适配器<br>USB 数据线 ×1 → ESP32',370,370,250,100,'#FFF6E0')
box('pnnotes','ESP32 给 PN532 供电<br>杜邦线：母对母，一组<br>电压与引脚按具体模块核对',80,370,250,100,'#FFF6E0')
box('power2','<b>⑤ 树莓派电源 ×1</b><br>官方 27W USB-C 电源<br>支持 5V / 5A',800,370,250,100,'#FFF6E0')
box('sdnotes','microSD 读卡器 ×1<br>电脑写系统用，已有可复用<br>网线 ×1：主机接路由器',1090,370,250,100)
box('cards','<b>⑥ NFC 样卡 5～10 张</b><br>NTAG213 · 13.56MHz<br>无源，不需要电池',80,570)
box('router','<b>家庭路由器 · 已有</b><br>ESP32 / HomePod 连 Wi-Fi<br>树莓派建议插网线',620,570,290,110,'#E7F6EC')
box('pod','<b>HomePod 大音箱 · 已有</b><br>保留原有电源连接<br>接收 AirPlay 音频并播放',1060,570,280,110,'#E7F6EC')
edge('card-pn','cards','pn','NFC 感应','#5273A8',True)
edge('pn-esp','pn','esp','I²C 数据')
edge('usb','power1','esp','USB 供电','#C27824')
edge('pipower','power2','pi','USB-C 供电','#C27824')
edge('wifi','esp','router','Wi-Fi · 2.4GHz','#5273A8',True)
edge('lan','pi','router','网线 · 双向通信')
edge('airplay','router','pod','Wi-Fi / AirPlay 音频','#5273A8',True)
box('list','<b>直接复制搜索</b><br>树莓派5 4GB 官方27W电源 套装　｜　PN532 NFC 模块 I2C SPI 已焊排针<br>ESP32 WROOM32 开发板 Type-C 已焊排针　｜　NTAG213 NFC 白卡　｜　杜邦线 母对母',40,750,1330,120,'#EEF4FF','align=left;')
box('later','<b>后续再定制：</b>插槽外壳 / 小唱片外壳与图案。先确认读卡距离和插卡位置，再做 3D 打印。<br><b>连接说明：</b>读卡装置与树莓派不接实体线；通过同一个家庭局域网通信。普通网线不给树莓派供电。<br><b>当前状态：</b>推荐采购规格，尚未购买或完成家庭端到端验证；不需要额外声卡、功放或喇叭。',40,900,1330,120,'#FFF6E0','align=left;')
routes = {
 'card-pn': ('exitX=0;exitY=0.5;entryX=0;entryY=0.5;', [(55,625),(55,245)]),
 'wifi': ('exitX=1;exitY=0.5;entryX=0.25;entryY=0;', [(700,245),(700,540),(692,540)]),
 'lan': ('exitX=0;exitY=0.5;entryX=0.75;entryY=0;', [(735,245),(735,525),(837,525)]),
}
for eid,(style,points) in routes.items():
 c=r.find(f"mxCell[@id='{eid}']"); c.set('style',c.get('style')+style)
 arr=E.SubElement(c.find('mxGeometry'),'Array',{'as':'points'})
 for x,y in points: E.SubElement(arr,'mxPoint',x=str(x),y=str(y))
# Namespace IDs to avoid collisions with draw.io document elements during decoding.
for page_index, page in enumerate(f.findall('diagram')):
    cells = page.findall('.//mxCell')
    mapping = {c.get('id'): f'nfc-page{page_index+1}-cell{i}' for i, c in enumerate(cells)}
    for c in cells:
        for attr in ('id', 'parent', 'source', 'target'):
            if c.get(attr) in mapping:
                c.set(attr, mapping[c.get(attr)])
t.write(p,encoding='utf-8',xml_declaration=True)
assert len(f.findall('diagram'))==2
for page in f.findall('diagram'):
    cells=page.findall('.//mxCell'); ids=[c.get('id') for c in cells]; assert len(ids)==len(set(ids))
print('Updated:',p,'pages:',[x.get('name') for x in f])
