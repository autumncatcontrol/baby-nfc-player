#!/usr/bin/env python3
"""生成 NFC 唱片机的唱片封面：8 首儿歌，A4 不干胶排版，可直接打印。"""
from PIL import Image, ImageDraw, ImageFont
import os, math

DPI = 300
MM = DPI / 25.4                      # 1mm = 11.811 px
A4 = (int(210 * MM), int(297 * MM))

DISC_MM = 100                         # 唱片直径（10cm 无中心孔）
BLEED_MM = 0                          # 无出血（贴满即可）
OUTER_MM = DISC_MM + BLEED_MM * 2     # 100

CN_FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
EMOJI_FONT = "/System/Library/Fonts/Apple Color Emoji.ttc"

def px(mm): return int(round(mm * MM))

def font(mm_size, path=CN_FONT):
    return ImageFont.truetype(path, px(mm_size))

SONGS = [
    dict(title="妈妈我爱你",          emoji=["❤️"],                 bg="#F7D6D0", fg="#7A3B2E"),
    dict(title="One Two Three\nFour Five", text_icon="1 2 3 4 5", bg="#FBE8A6", fg="#6B4A0F"),
    dict(title="五个小茄子",          emoji=["🍆","🍆","🍆","🍆","🍆"], bg="#E6D7F0", fg="#4A2F63"),
    dict(title="好饿的毛毛虫",        emoji=["🐛"],                 bg="#CFE8C8", fg="#2F5233"),
    dict(title="一只小蜜蜂",          emoji=["🐝"],                 bg="#FCE3A3", fg="#6B4A0F"),
    dict(title="听我说谢谢你",        emoji=["🙏"],                 bg="#F8CFC0", fg="#7A3320"),
    dict(title="洗手歌",              emoji=["🧼"],                 bg="#CFE6F5", fg="#24506B"),
    dict(title="公交车的轮子\n转呀转", emoji=["🚌"],                 bg="#F2B5B5", fg="#6E1F1F"),
]

def draw_disc(song):
    """画一张 84mm（含出血）的圆形封面"""
    S = px(OUTER_MM)
    img = Image.new("RGB", (S, S), "white")
    d = ImageDraw.Draw(img)
    c = S / 2
    r_bleed = S / 2
    r_disc = px(DISC_MM) / 2

    # 圆底
    d.ellipse([c - r_disc, c - r_disc, c + r_disc, c + r_disc], fill=song["bg"])

    # 唱片沟槽（同心细环）
    for i, rr in enumerate([r_disc * 0.92, r_disc * 0.86, r_disc * 0.80]):
        col = song["fg"]
        d.ellipse([c - rr, c - rr, c + rr, c + rr],
                  outline=col, width=max(1, px(0.18)))

    # 外圈
    d.ellipse([c - r_disc, c - r_disc, c + r_disc, c + r_disc],
              outline=song["fg"], width=px(0.9))

    # ---- 图标（放在中心孔上方，避开 r<10mm）----
    icon_y = -px(12)
    emojis = song.get("emoji", [])
    text_icon = song.get("text_icon")
    n = len(emojis)

    if song.get("drawn_icon") == "crown":
        gold = song["fg"]
        w = px(30); h = px(22)
        bx, by = c - w/2, c + icon_y - h/2
        # 底座
        d.rounded_rectangle([bx, by + h*0.72, bx + w, by + h], radius=px(1.2), fill=gold)
        # 三个尖
        pts = [(bx, by + h*0.72), (bx + w*0.18, by + h*0.18), (bx + w*0.30, by + h*0.72)]
        d.polygon(pts, fill=gold)
        pts = [(bx + w*0.26, by + h*0.72), (bx + w*0.50, by), (bx + w*0.74, by + h*0.72)]
        d.polygon(pts, fill=gold)
        pts = [(bx + w*0.70, by + h*0.72), (bx + w*0.82, by + h*0.18), (bx + w, by + h*0.72)]
        d.polygon(pts, fill=gold)
        # 尖顶圆珠
        for cx_, cy_ in [(bx + w*0.18, by + h*0.18), (bx + w*0.50, by), (bx + w*0.82, by + h*0.18)]:
            r_ = px(1.6)
            d.ellipse([cx_-r_, cy_-r_, cx_+r_, cy_+r_], fill=gold)
        # 底座宝石（同色描边）
        for i in range(3):
            cx_ = bx + w*(0.22 + i*0.28)
            cy_ = by + h*0.86
            r_ = px(1.1)
            d.ellipse([cx_-r_, cy_-r_, cx_+r_, cy_+r_], fill=song["bg"], outline=gold, width=max(2, px(0.25)))
    elif text_icon:
        tf0 = font(20)
        bb = d.textbbox((0, 0), text_icon, font=tf0)
        w = bb[2] - bb[0]
        d.text((c - w / 2, c + icon_y - px(10)), text_icon, font=tf0, fill=song["fg"])
    elif n == 1:
        ef = ImageFont.truetype(EMOJI_FONT, 160)
        icon_px = px(30)
        tmp = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((10, 10), emojis[0], font=ef, embedded_color=True)
        tmp = tmp.crop(tmp.getbbox() or (0, 0, 200, 200)).resize((icon_px, icon_px), Image.LANCZOS)
        img.paste(tmp, (int(c - icon_px / 2), int(c + icon_y - icon_px / 2)), tmp)
    else:
        ef = ImageFont.truetype(EMOJI_FONT, 160)
        size = px(15 if n >= 4 else 20)
        step = size * 1.02
        x0 = c - step * (n - 1) / 2
        for i, e in enumerate(emojis):
            tmp = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
            ImageDraw.Draw(tmp).text((10, 10), e, font=ef, embedded_color=True)
            tmp = tmp.crop(tmp.getbbox() or (0, 0, 200, 200)).resize((size, size), Image.LANCZOS)
            img.paste(tmp, (int(x0 + i * step - size / 2), int(c + icon_y - size / 2)), tmp)

    sub = song.get("subtitle")

    # ---- 标题 ----
    title = song["title"]
    lines = title.split("\n")
    size_mm = 10.0 if len(lines) == 1 else 8.0
    if len(lines[0]) > 6:
        size_mm = 7.4
    tf = font(size_mm)
    line_h = px(size_mm * 1.25)
    total_h = line_h * len(lines)
    y0 = c + px(26) - total_h / 2

    for i, line in enumerate(lines):
        bbox = d.textbbox((0, 0), line, font=tf)
        w = bbox[2] - bbox[0]
        d.text((c - w / 2, y0 + i * line_h), line, font=tf, fill=song["fg"])

    if sub:
        sf = font(4.0)
        bb2 = d.textbbox((0, 0), sub, font=sf)
        d.text((c - (bb2[2]-bb2[0])/2, y0 + total_h + px(3)), sub, font=sf, fill=song["fg"])

    return img

def build_pdf(out_pdf, out_preview, cols=1, rows=2):
    discs = [draw_disc(s) for s in SONGS]
    per_page = cols * rows
    pages = []
    for p in range(0, len(discs), per_page):
        page = Image.new("RGB", A4, "white")
        d = ImageDraw.Draw(page)
        group = discs[p:p + per_page]
        gap_x = (A4[0] - cols * px(OUTER_MM)) / (cols + 1)
        gap_y = (A4[1] - rows * px(OUTER_MM)) / (rows + 1)
        for i, disc in enumerate(group):
            r_, c_ = divmod(i, cols)
            x = gap_x + c_ * (px(OUTER_MM) + gap_x)
            y = gap_y + r_ * (px(OUTER_MM) + gap_y)
            page.paste(disc, (int(x), int(y)))
            # 裁切参考线（浅灰虚线圆）
            ccx, ccy = x + disc.width / 2, y + disc.height / 2
            rr = px(DISC_MM) / 2
            for a in range(0, 360, 12):
                d.arc([ccx - rr, ccy - rr, ccx + rr, ccy + rr], a, a + 6,
                      fill="#CCCCCC", width=2)
            # 圆外标注歌名（剪切后作参考）
            label = SONGS[p + i]["title"].replace("\n", " ")
            lf = font(3.2)
            bb = d.textbbox((0, 0), label, font=lf)
            lw = bb[2] - bb[0]
            d.text((ccx - lw / 2, y + disc.height + px(1.2)), label,
                   font=lf, fill="#999999")
        pages.append(page)

    pages[0].save(out_pdf, "PDF", resolution=DPI, save_all=True, append_images=pages[1:])
    # 预览图（前 2 页缩小）
    pages[0].resize((pages[0].width // 4, pages[0].height // 4), Image.LANCZOS).save(
        out_preview, "PNG")
    return len(pages)

if __name__ == "__main__":
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    layouts = [("covers_A4_1x2_安全边距.pdf", 1, 2),   # 2 个/页，页边距 32mm，绝对安全
               ("covers_A4_2x2_紧凑.pdf",   2, 2)]   # 4 个/页，页边距 3.3mm，需打印机支持
    for name, c, r in layouts:
        n = build_pdf(os.path.join(here, name), os.path.join(here, "preview_p1.png"),
                      cols=c, rows=r)
        print(f"{name}: {n} 页")
