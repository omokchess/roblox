# -*- coding: utf-8 -*-
"""draw_desk.py — 전투 책상 UI 그림(2026-12-22 사용자 "표지판같은 나무 형식은 유지하되, 책상 위에 있는 것같은 느낌").
책상 바닥·칸 자국·카드 뒷면·킵 압정과 도장·카드 그림자·명패·밧줄·소품, 그리고 총 피해 숫자 글꼴(넓은 펜촉으로 직접 그린 0~9).
돌리기: python tools/ui/draw_desk.py [이름…] → tools/ui/out/<이름>.png (올린 뒤 번호는 src/client/UiSkin.luau)"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ART = os.path.join(HERE, "..", "card_art", "out", "art")
INK, BONE, RED = (21, 17, 15), (235, 226, 205), (176, 34, 26)


def noise(w, h, cx, cy, seed):
    """가로로 이어 붙는 부드러운 잡음 0~1. cx·cy = 칸 크기(픽셀)"""
    r = np.random.default_rng(seed)
    nx, ny = max(1, round(w / cx)), max(2, round(h / cy) + 2)
    g = r.random((ny, nx))
    x, y = np.arange(w) * nx / w, np.arange(h) / cy
    xi, yi = x.astype(int), np.minimum(y.astype(int), ny - 2)
    fx, fy = x - xi, (y - yi)[:, None]
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = g[yi][:, xi % nx], g[yi][:, (xi + 1) % nx]
    c, d = g[yi + 1][:, xi % nx], g[yi + 1][:, (xi + 1) % nx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def image(rgb, a=None):
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    if a is None:
        return Image.fromarray(rgb, "RGB").convert("RGBA")
    return Image.fromarray(np.dstack([rgb, (np.clip(a, 0, 1) * 255).astype(np.uint8)]), "RGBA")


def flat(mask, color):
    im = Image.new("RGBA", mask.size, color + (0,))
    im.putalpha(mask)
    return im


def wood(w, h, seed, light, dark, spacing=7.0, knots=1):
    """나무 한 장: 결은 등고선처럼 옹이를 돌아가는 새긴 선"""
    r = random.Random(seed)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    f = y / spacing + 5.5 * noise(w, h, w / 3, h * 0.7, seed) + 1.6 * noise(w, h, w / 9, h / 3, seed + 1)
    for _ in range(knots):
        kx, ky = r.uniform(0.1, 0.9) * w, r.uniform(0.3, 0.7) * h
        dx = (x - kx + w / 2) % w - w / 2
        f += 4.2 * np.exp(-((dx / (h * 0.55)) ** 2 + ((y - ky) / (h * 0.2)) ** 2)) * np.sign(y - ky + 0.01)
    edge = np.abs(f - np.round(f))
    wide = 0.05 + 0.17 * noise(w, h, w / 14, 9, seed + 2) ** 2
    line = np.clip((wide - edge) / 0.07, 0, 1)
    tone = 0.55 * noise(w, h, w / 5, h / 2, seed + 3) + 0.3 * noise(w, h, w / 24, 3, seed + 4) + 0.15 * (f % 1)
    c = np.array(dark)[None, None] * (1 - tone[..., None]) + np.array(light)[None, None] * tone[..., None]
    return c * (1 - 0.55 * line[..., None])


def desk_top():
    w, h = 1024, 384
    out = np.zeros((h, w, 3))
    y, rows = 0, (58, 86, 108, 132)          # 앞쪽일수록 널이 넓다(내려다보는 책상)
    for i, ph in enumerate(rows):
        k = (0.86, 0.97, 1.0, 0.9)[i]
        light, dark = ((150 * k, 103 * k, 64 * k), (92 * k, 58 * k, 34 * k))
        p = wood(w, ph, 40 + i * 7, light, dark, 6.0 + i * 1.6, 1 if i in (1, 3) else 0)
        joint = (610, 230, 800, 420)[i]       # 널이 맞닿는 자리와 나무못
        p[:, joint:joint + 3] *= 0.25
        p[:, joint + 3:joint + 5] *= 1.25
        for px in (joint - 16, joint + 20):
            for py in (ph * 0.26, ph * 0.74):
                yy, xx = np.mgrid[0:ph, 0:w]
                d = np.hypot(xx - px, yy - py)
                p[d < 5.5] *= 0.42
                p[(d < 4.4) & (yy < py)] *= 1.5
        p[:2] *= 1.28
        p[-3:] *= 0.22
        out[y:y + ph] = p
        y += ph
    yy = np.arange(h)[:, None, None] / h
    out *= 0.74 + 0.36 * np.sin(np.clip(yy * 1.25 + 0.05, 0, 1) * math.pi)      # 가운데가 밝고 앞뒤가 어둡다
    out[:16] = wood(w, 16, 91, (176, 126, 80), (112, 74, 44), 4, 0)            # 책상 뒤쪽 턱
    out[:2] = (24, 15, 9)
    out[2:4] *= 1.35
    out[14:16] = (30, 19, 11)
    out[16:30] *= np.linspace(0.45, 1, 14)[:, None, None]
    for sx, sy, s in ((150, 214, 46), (455, 90, 30), (930, 300, 38)):          # 컵 자국
        d = np.hypot(((np.arange(w)[None] - sx + w / 2) % w - w / 2), (np.arange(h)[:, None] - sy) / 0.62)
        n = noise(w, h, 40, 20, 7)
        out *= 1 - 0.16 * np.clip(1 - np.abs(d - s) / (2.6 + 2 * n), 0, 1)[..., None]
    return image(out)


def ragged(w, h, m, j, seed, step=9):
    """가장자리가 고르지 않은 네모 마스크"""
    r = random.Random(seed)
    o = lambda: r.uniform(-j, j)
    p = [(x, m + o()) for x in range(m, w - m, step)] + [(w - m + o(), y) for y in range(m, h - m, step)]
    p += [(x, h - m + o()) for x in range(w - m, m, -step)] + [(m + o(), y) for y in range(h - m, m, -step)]
    im = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(im).polygon([(a * 2, b * 2) for a, b in p], fill=255)
    return im.resize((w, h), Image.LANCZOS)


def card_glow():
    """흰 카드 실루엣(가운데 128×208, 둘레 16 흐림) — 그림자·빛남·잔상을 물들여 쓴다"""
    return flat(ragged(160, 240, 18, 1.2, 3).filter(ImageFilter.GaussianBlur(6)).point(lambda v: min(255, int(v * 1.12))), (255, 255, 255))


def slot_mark():
    """책상에 카드 모양으로 파낸 자리"""
    w, h = 144, 234
    m = ragged(w, h, 5, 1.2, 5, 12)
    a = np.asarray(m) / 255.0
    inner = np.asarray(ImageChops.offset(m, 7, 9).filter(ImageFilter.GaussianBlur(7))) / 255.0
    shade = a * (0.40 + 0.5 * (1 - inner))
    im = image(np.zeros((h, w, 3)) + np.array([18, 10, 5]), shade)
    lip = ImageChops.subtract(ImageChops.offset(m, 2, 3), m)
    im.alpha_composite(flat(lip.point(lambda v: int(v * 0.55)), (214, 164, 110)))
    return im


def card_back():
    paper = Image.open(os.path.join(HERE, "..", "card_art", "out", "CardPaper_Silver.png")).convert("RGBA").resize((256, 415), Image.LANCZOS)
    a = paper.getchannel("A")
    n = noise(256, 415, 40, 40, 5) * 0.6 + noise(256, 415, 7, 7, 6) * 0.4
    im = image((0.72 + 0.5 * n)[..., None] * np.array([92, 34, 28]))
    s = 3
    d_im = Image.new("L", (256 * s, 415 * s), 0)
    d = ImageDraw.Draw(d_im)
    for k, t in ((15, 5), (23, 2)):
        d.rectangle([k * s, k * s, (256 - k) * s, (415 - k) * s], outline=255, width=t * s // 2)
    cx, cy = 128 * s, 207 * s
    for i in range(7):                                                         # 깊은 우물: 안으로 내려가는 마름모
        rx, ry = (92 - i * 12) * s, (150 - i * 20) * s
        d.polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)], outline=255, width=int((3.4 - i * 0.34) * s))
    for i in range(24):                                                        # 가운데서 퍼지는 빛
        t = i / 24 * 2 * math.pi
        r0, r1 = 13 * s, (27 if i % 2 else 40) * s
        d.line([(cx + math.cos(t) * r0, cy + math.sin(t) * r0 * 1.5), (cx + math.cos(t) * r1, cy + math.sin(t) * r1 * 1.5)], fill=255, width=2 * s)
    for sx in (0, 1):                                                          # 네 귀퉁이 빗금
        for sy in (0, 1):
            for i in range(9):
                q = (30 + i * 8) * s
                x0, y0, x1, y1 = 30 * s, q, q, 30 * s
                f = lambda x, y: ((256 * s - x) if sx else x, (415 * s - y) if sy else y)
                d.line([f(x0, y0), f(x1, y1)], fill=255, width=int(1.6 * s))
    line = d_im.resize((256, 415), Image.LANCZOS)
    line = Image.fromarray((np.asarray(line) * (0.55 + 0.45 * (n > 0.36))).astype(np.uint8))
    im.alpha_composite(flat(line, (214, 172, 104)))
    im.putalpha(a)
    return im


def keep_pin():
    s = 96
    y, x = np.mgrid[0:s, 0:s].astype(float)
    d = np.hypot(x - 44, y - 42)
    im = Image.new("RGBA", (s, s))
    sh = Image.new("L", (s, s), 0)
    ImageDraw.Draw(sh).ellipse([24, 28, 88, 90], fill=170)
    im.alpha_composite(flat(sh.filter(ImageFilter.GaussianBlur(5)), (20, 10, 4)))
    lit = np.clip(1.15 - np.hypot(x - 33, y - 30) / 46, 0.18, 1.1)
    ring = np.clip(1 - np.abs(d - 24) / 2.2, 0, 1)
    rgb = lit[..., None] * np.array([238, 186, 92]) * (1 - 0.5 * ring[..., None])
    rgb[np.hypot(x - 33, y - 30) < 6] = (255, 246, 214)
    im.alpha_composite(image(np.where((d > 31)[..., None], np.array([48, 26, 10]), rgb), np.clip(35 - d, 0, 1)))
    return im


def keep_stamp():
    """잉크로 찍은 '고정' 도장(192×128, 동그라미는 가운데 128). 글씨는 동그라미 밖으로 나간다. 덜 찍힌 자리가 있다"""
    w, s, k = 192, 128, 3
    m = Image.new("L", (w * k, s * k), 0)
    d = ImageDraw.Draw(m)
    box = lambda q: [(32 + q) * k, q * k, (160 - q) * k, (128 - q) * k]
    d.ellipse(box(6), fill=255)
    d.ellipse(box(14), fill=0)
    d.ellipse(box(18), outline=255, width=3 * k)
    f = ImageFont.truetype("C:/Windows/Fonts/NotoSerifKR-VF.ttf", 88 * k)
    f.set_variation_by_axes([900])
    word = Image.new("L", m.size, 0)
    ImageDraw.Draw(word).text((96 * k, 62 * k), "고정", font=f, fill=255, anchor="mm")
    gap = word.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MaxFilter(7))
    m = ImageChops.lighter(ImageChops.subtract(m, gap), word)                  # 글씨 둘레는 테를 비워 읽히게
    m = m.rotate(8, Image.BICUBIC).resize((w, s), Image.LANCZOS)
    worn = np.clip((noise(w, s, 9, 9, 4) * 0.6 + noise(w, s, 3, 3, 8) * 0.4 - 0.24) * 7, 0.15, 1)
    return flat(Image.fromarray((np.asarray(m) * worn).astype(np.uint8)), (255, 255, 255))


def plaque():
    """작은 나무 명패(9칸 늘리기, 회색조에 가까운 나무 — 게임에서 물들인다)"""
    w, h = 288, 120
    m = ragged(w, h, 4, 0.8, 8, 14)
    a = np.asarray(m) / 255.0
    c = wood(w, h, 77, (196, 150, 104), (142, 100, 64), 9, 0)
    c = c * 0.3 + np.array([186.0, 141.0, 96.0]) * 0.7 * (0.9 + 0.2 * noise(w, h, 90, 24, 9))[..., None]     # 글이 놓이니 결은 옅게
    y, x = np.mgrid[0:h, 0:w]
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) - 4
    up = (np.minimum(x, y) < np.minimum(w - 1 - x, h - 1 - y))
    c *= np.where(e < 7, np.where(up, 1.34, 0.6), 1)[..., None]
    c[(e >= 7) & (e < 9)] *= 0.5
    c[e < 1.6] = (28, 17, 10)
    return image(c, a)


def rope():
    """표지판을 매단 밧줄 + 쇠고리(세로 64×320)"""
    w, h = 64, 320
    im = Image.new("RGBA", (w * 3, h * 3))
    d = ImageDraw.Draw(im)
    for y in range(-30, 268 * 3, 21):
        d.polygon([(66, y + 22), (126, y - 10), (126, y + 16), (66, y + 48)], fill=(150, 112, 68), outline=(38, 22, 12))
        d.line([(76, y + 30), (118, y + 6)], fill=(196, 156, 102), width=4)
    d.rectangle([60, 0, 66, 268 * 3], fill=(38, 22, 12))
    d.rectangle([126, 0, 132, 268 * 3], fill=(38, 22, 12))
    d.ellipse([42, 262 * 3 - 20, 150, 262 * 3 + 88], outline=(22, 18, 16), width=26)
    d.ellipse([50, 262 * 3 - 12, 142, 262 * 3 + 80], outline=(104, 98, 92), width=8)
    return im.resize((w, h), Image.LANCZOS)


def prop(name, keep, wash, oval=None):
    """펜 그림 소품 하나를 책상 위에: 그림 바깥이 아닌 곳을 물감으로 채우고 그림자를 깐다. keep = 쓸 자리, wash(y 비율) = 색"""
    art = Image.open(os.path.join(ART, name + ".png")).convert("RGBA").crop(keep)
    if oval:                                                                   # 이 타원 밖(반짝임 따위)은 버린다
        m = Image.new("L", art.size, 0)
        ImageDraw.Draw(m).ellipse(oval, fill=255)
        art.putalpha(ImageChops.multiply(art.getchannel("A"), m))
    art = art.crop(art.getbbox())
    w, h = art.width + 40, art.height + 40
    art, inner = Image.new("RGBA", (w, h)), art
    art.paste(inner, (16, 12))
    a = art.getchannel("A")
    wall = a.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 60 else 0)
    pad = Image.new("L", (w + 2, h + 2), 0)
    pad.paste(wall, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    body = pad.crop((1, 1, w + 1, h + 1)).point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.MinFilter(5))
    out = Image.new("RGBA", (w, h))
    out.alpha_composite(flat(ImageChops.offset(body, 7, 8).filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.6)), (16, 9, 4)))
    n = (0.86 + 0.24 * noise(w, h, 30, 30, 2))[..., None]
    rgb = np.array([wash(y / h) for y in range(h)], float)[:, None] * n
    out.alpha_composite(image(rgb, np.asarray(body) / 255.0))
    out.alpha_composite(art)
    return out.crop(out.getbbox())


def dmg_brush():
    """총 피해 뒤에 깔리는 마른 붓질 한 획(검은 먹, 오른쪽에서 왼쪽으로 갈라진다)"""
    w, h = 768, 256
    y, x = np.mgrid[0:h, 0:w].astype(float)
    u, v = x / w, (y - h / 2 + 12 * np.sin(x / w * 4)) / (h / 2)
    body = np.clip((0.80 - np.abs(v) - 0.16 * noise(w, h, 90, 14, 3)) * 14, 0, 1)
    hair = noise(w, h, 260, 3.2, 5) * 0.7 + noise(w, h, 70, 2.4, 6) * 0.3
    dry = np.clip((hair - np.clip(0.80 - u * 1.7, 0.0, 1) - np.clip(u - 0.93, 0, 1) * 7) * 6, 0, 1)
    return image(np.zeros((h, w, 3)) + np.array(INK), body * dry * 0.9)


# ── 숫자 글꼴: 넓은 펜촉(35°)이 지나간 자국. 뼈대는 (0~0.62, 0~1) 안의 베지에 ──
DIGITS = {
    0: [[(0.34, 0.03), (-0.02, 0.16), (0.02, 0.86), (0.30, 0.97)], [(0.30, 0.97), (0.64, 0.84), (0.60, 0.14), (0.34, 0.03)]],
    1: [[(0.10, 0.24), (0.20, 0.20), (0.28, 0.12), (0.34, 0.03)], [(0.34, 0.03), (0.30, 0.35), (0.36, 0.65), (0.33, 0.93)], [(0.12, 0.94), (0.26, 0.86), (0.40, 1.02), (0.54, 0.90)]],
    2: [[(0.08, 0.26), (0.14, -0.04), (0.56, -0.06), (0.52, 0.30)], [(0.52, 0.30), (0.48, 0.56), (0.20, 0.70), (0.08, 0.93)], [(0.08, 0.93), (0.24, 0.80), (0.38, 1.04), (0.58, 0.86)]],
    3: [[(0.08, 0.10), (0.22, 0.00), (0.36, 0.14), (0.54, 0.04)], [(0.54, 0.04), (0.44, 0.18), (0.34, 0.30), (0.26, 0.42)], [(0.26, 0.42), (0.64, 0.34), (0.66, 0.92), (0.30, 0.97)], [(0.30, 0.97), (0.20, 0.98), (0.10, 0.92), (0.05, 0.82)]],
    4: [[(0.36, 0.02), (0.28, 0.28), (0.16, 0.46), (0.03, 0.64)], [(0.03, 0.64), (0.22, 0.56), (0.42, 0.74), (0.62, 0.60)], [(0.44, 0.34), (0.40, 0.54), (0.46, 0.76), (0.42, 0.99)]],
    5: [[(0.16, 0.06), (0.30, 0.00), (0.42, 0.14), (0.58, 0.03)], [(0.16, 0.06), (0.12, 0.20), (0.12, 0.30), (0.10, 0.44)], [(0.10, 0.44), (0.40, 0.30), (0.66, 0.42), (0.56, 0.72)], [(0.56, 0.72), (0.48, 0.98), (0.16, 1.02), (0.04, 0.84)]],
    6: [[(0.50, 0.03), (0.20, 0.14), (0.00, 0.44), (0.06, 0.72)], [(0.06, 0.72), (0.14, 1.04), (0.56, 1.04), (0.56, 0.70)], [(0.56, 0.70), (0.54, 0.42), (0.20, 0.42), (0.08, 0.66)]],
    7: [[(0.06, 0.14), (0.20, 0.00), (0.38, 0.18), (0.58, 0.04)], [(0.58, 0.04), (0.44, 0.34), (0.30, 0.62), (0.26, 0.98)], [(0.18, 0.54), (0.28, 0.48), (0.38, 0.58), (0.50, 0.50)]],
    8: [[(0.50, 0.12), (0.30, -0.06), (0.02, 0.12), (0.16, 0.34)], [(0.16, 0.34), (0.28, 0.50), (0.60, 0.56), (0.55, 0.80)], [(0.55, 0.80), (0.48, 1.04), (0.06, 1.02), (0.07, 0.76)], [(0.07, 0.76), (0.10, 0.54), (0.50, 0.40), (0.50, 0.12)]],
    9: [[(0.54, 0.32), (0.50, -0.04), (0.06, -0.02), (0.06, 0.30)], [(0.06, 0.30), (0.08, 0.58), (0.44, 0.60), (0.54, 0.34)], [(0.54, 0.32), (0.62, 0.62), (0.42, 0.86), (0.14, 0.98)]],
}
CELL = (200, 256)


def digit(n):
    k = 4
    w, h = CELL[0] * k, CELL[1] * k
    S = 196 * k
    ox, oy = (w - 0.62 * S) / 2, 30 * k
    nib, ang = 0.085 * S, math.radians(38)
    nx, ny = math.cos(ang) * nib, -math.sin(ang) * nib
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for b in DIGITS[n]:
        pts = []
        for i in range(61):
            t = i / 60
            c = [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3]
            pts.append((ox + S * sum(q * p[0] for q, p in zip(c, b)), oy + S * sum(q * p[1] for q, p in zip(c, b))))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for sx in (0, 1):
                d.polygon([(x0 - nx, y0 - ny), (x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny)], fill=255)
        for x, y in pts[::4]:                                                  # 가는 획도 끊기지 않게
            q = 0.024 * S
            d.ellipse([x - q, y - q, x + q, y + q], fill=255)
    m = m.resize(CELL, Image.LANCZOS)
    w, h = CELL
    r = np.random.default_rng(n)
    y, x = np.mgrid[0:h, 0:w]
    jx, jy = (noise(w, h, 13, 13, n + 20) - 0.5) * 5, (noise(w, h, 13, 13, n + 40) - 0.5) * 5     # 손으로 깎은 가장자리
    a = np.asarray(m)[np.clip(y + jy, 0, h - 1).astype(int), np.clip(x + jx, 0, w - 1).astype(int)]
    m = Image.fromarray(a).filter(ImageFilter.GaussianBlur(0.8)).point(lambda v: max(0, min(255, (v - 96) * 4)))
    out = Image.new("RGBA", CELL)
    fat = m.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.2))
    out.alpha_composite(flat(ImageChops.offset(fat, 5, 7), (0, 0, 0)))         # 두꺼운 먹 그림자 + 윤곽
    out.alpha_composite(flat(fat, (0, 0, 0)))
    # 아래쪽일수록 촘촘해지는 끌 자국
    s = (x * 0.55 + y) / 8.5
    cut = np.abs(s - np.round(s)) < np.clip((y / h - 0.42) * 0.36, 0, 0.2) * (noise(w, h, 24, 10, n + 60) > 0.38)
    tone = np.where(cut, 70, 255 - 26 * (y / h))
    out.alpha_composite(image(np.repeat(tone[..., None], 3, 2), np.asarray(m) / 255.0))
    return out


def dmg_digits():
    im = Image.new("RGBA", (1000, 512))
    for n in range(10):
        im.paste(digit(n), (n % 5 * 200, n // 5 * 256))
    return im


ITEMS = {
    "DeskTop": desk_top, "CardGlow": card_glow, "SlotMark": slot_mark, "CardBack": card_back, "KeepPin": keep_pin, "KeepStamp": keep_stamp,
    "Plaque": plaque, "Rope": rope, "DmgBrush": dmg_brush, "DmgDigits": dmg_digits,
    "PropCandle": lambda: prop("DeepBreath", (140, 88, 400, 360), lambda t: (246, 196, 96) if t < 0.24 else (228, 212, 178) if t < 0.68 else (176, 132, 66)),
    "PropCompass": lambda: prop("Merak", (90, 90, 420, 345), lambda t: (204, 170, 104), (2, 0, 318, 262)),
}


def main():
    names = sys.argv[1:] or list(ITEMS)
    for n in names:
        im = ITEMS[n]()
        im.save(os.path.join(OUT, n + ".png"))
        print(n, im.size)


if __name__ == "__main__":
    main()
