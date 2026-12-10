#!/usr/bin/env python3
"""生成单张唱片封面（A4 居中，100mm）"""
import importlib.util, os
from PIL import Image, ImageDraw

spec = importlib.util.spec_from_file_location("mc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_covers.py"))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)

SONG = dict(
    title="野心家",
    subtitle="张靓颖",
    drawn_icon="crown",
    bg="#16233F",
    fg="#E8C87A",
)

here = os.path.dirname(os.path.abspath(__file__))
disc = mc.draw_disc(SONG)
page = Image.new("RGB", mc.A4, "white")
d = ImageDraw.Draw(page)
x = (mc.A4[0] - disc.width) // 2
y = (mc.A4[1] - disc.height) // 2
page.paste(disc, (x, y))
# 裁切参考
ccx, ccy = x + disc.width/2, y + disc.height/2
rr = mc.px(mc.DISC_MM)/2
for a in range(0, 360, 12):
    d.arc([ccx-rr, ccy-rr, ccx+rr, ccy+rr], a, a+6, fill="#CCCCCC", width=2)
page.save(os.path.join(here, "野心家_A4_单张.pdf"), "PDF", resolution=mc.DPI)
page.resize((page.width//4, page.height//4), Image.LANCZOS).save(os.path.join(here, "preview_yexinjia.png"))
disc.save(os.path.join(here, "野心家_封面.png"))
print("生成：野心家_A4_单张.pdf / 野心家_封面.png")
