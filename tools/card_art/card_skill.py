# -*- coding: utf-8 -*-
"""
card_skill.py — 양피지 스킬 카드(초안 2026-12-11). 전투 중 스킬 카드 드로우용 — 탑 능력 카드(일반·희귀·필수)와 다르다.

  1) skill_pose.py 가 찍은 명암·윤곽(R6 캐릭터 한 순간)을 펜 잉크 빗금 그림으로 바꾸고
  2) 등급(동 < 은 < 금, 사용자 2026-12-11)마다 상태가 다른 양피지에 얹는다.
       동 = 오래 굴러다닌 낡은 쪽지(누렇고 얼룩·접힌 금·찢긴 귀퉁이·바랜 잉크, 구리빛 잉크 선)
       은 = 잘 보관한 양피지(깨끗한 결·종이 가장자리 털·은박 가장자리·푸른 회색 밀랍 봉인)
       금 = 새 송아지 가죽(매끈·금박 가장자리·붉은 밀랍 봉인에 별 문양·리본)
  상자 속 상자·모서리 꺾쇠·빛 번짐은 쓰지 않는다(ui-woodcut-style 금지 목록).

돌리는 법: python tools/card_art/card_skill.py <그림 이름> <명암·윤곽 머리 경로> [카드 이름] [설명(\\n 줄바꿈)]
  → tools/card_art/out/art/<그림 이름>.png(512x360 투명 잉크 그림 — 게임 그림 칸),
    out/CardPaper_<등급>.png(512x830 종이 — 게임 카드 바탕), out/<그림 이름>_sheet.png(세 등급 미리보기)
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
INK = (40, 26, 17)
RED = (150, 28, 22)
# 게임 카드(LevelUpUi: 높이 = 폭 x 1.62)와 같은 비율. CardView 가 이 자리에 맞춰 글을 얹는다.
W, H = 512, 830
DIV = 0.48          # 가운데 가로선(CardView Divider 와 같은 비율)
ART_BOX = (30, 22, 482, 340)  # 그림 칸(그림 파일 512x360 을 여기 비율로) — 아래 340~398 은 이름 자리
FONT = ("C:/Windows/Fonts/batang.ttc", 2)  # 궁서(붓글씨)


# ── 잡음 ──────────────────────────────────────────


def noise(w, h, cell, seed):
    """값 잡음: 작은 난수 판을 부드럽게 늘림(0~1)"""
    rng = np.random.default_rng(seed)
    g = rng.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + cell * 2, h + cell * 2), Image.BICUBIC)
    return np.asarray(im, np.float32)[cell:cell + h, cell:cell + w] / 255.0


def fbm(w, h, seed, cells=(160, 64, 24, 8), amps=(0.45, 0.3, 0.17, 0.08)):
    return sum(a * noise(w, h, c, seed + i) for i, (c, a) in enumerate(zip(cells, amps)))


# ── 잉크 그림 ─────────────────────────────────────


def hatch(size, ang, spacing, width, seed, wobble=1.4):
    """손으로 그은 듯한 빗금: 흔들리고 군데군데 끊긴 평행선"""
    w, h = size
    im = Image.new("L", size, 0)
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    ca, sa = math.cos(ang), math.sin(ang)
    diag = math.hypot(w, h) / 2
    off = -diag
    while off < diag:
        ph = rng.random() * 6.3
        pts = []
        s = -diag
        while s < diag:
            j = math.sin(s * 0.018 + ph) * wobble + rng.uniform(-0.35, 0.35)
            pts.append((w / 2 + ca * s - sa * (off + j), h / 2 + sa * s + ca * (off + j)))
            s += 10
        i = 0
        while i < len(pts) - 1:
            n = rng.randint(5, 22)
            if len(pts[i:i + n]) > 1:
                d.line(pts[i:i + n], fill=255, width=width)
            i += n + (1 if rng.random() < 0.35 else 0)
        off += spacing * rng.uniform(0.85, 1.15)
    return im


def dense(pts, step=1.2):
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(1, k + 1)]
    return out


def stroke(d, pts, w0, w1, fill):
    """끝이 가늘어지는 붓 획(점 목록을 따라 원을 촘촘히 찍음)"""
    pts = dense(pts)
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        r = (w0 + (w1 - w0) * i / max(1, n - 1)) / 2
        if r > 0.3:
            d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def bez(p0, p1, p2, n=60):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / (n - 1) for i in range(n))]


def ink_art(head, fx, seed=7):
    marks = json.load(open(head + ".json", encoding="utf-8"))
    tone = Image.open(head + "_tone.png").convert("RGBA")
    line = Image.open(head + "_line.png").convert("RGBA")
    S = tone.size
    ta = np.asarray(tone, np.float32)
    la = np.asarray(line, np.float32)
    L = ta[..., :3].mean(-1)
    body = la[..., 3] > 128
    ground = (ta[..., 3] > 128) & ~body
    # 네 계단: 종이(>215) · 빗금 하나 · 엇빗금 · 촘촘한 엇빗금(<115)
    deep = L < 115
    dark = L < 165
    mid = L < 215
    edge = (la[..., :3].mean(-1) < 110) & (la[..., 3] > 60)
    # 얼굴(검게 찍힌 눈·입)은 굵히지 않는다: 윤곽선과 따로
    feat = edge & (np.asarray(Image.fromarray(body.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(9))) > 0)

    m = np.zeros(S[::-1], np.float32)
    h45 = np.asarray(hatch(S, math.radians(-50), 8, 2, seed), np.float32) / 255
    h30 = np.asarray(hatch(S, math.radians(25), 7, 2, seed + 1), np.float32) / 255
    h80 = np.asarray(hatch(S, math.radians(82), 6, 2, seed + 5), np.float32) / 255
    hg = np.asarray(hatch(S, math.radians(-4), 8, 2, seed + 2, wobble=0.8), np.float32) / 255
    m = np.maximum(m, h45 * (body & mid))
    m = np.maximum(m, h30 * (body & dark))
    m = np.maximum(m, h80 * (body & deep))
    # 땅 그림자: 발밑에서 멀어질수록 끊김
    ys, xs = np.nonzero(body)
    fx_, fy_ = xs.mean(), ys.max()
    dist = np.hypot(np.arange(S[0])[None, :] - fx_, (np.arange(S[1])[:, None] - fy_) * 2.2)
    fade = np.clip(1.3 - dist / 260, 0, 1)
    m = np.maximum(m, hg * (ground & dark) * (fade > noise(S[0], S[1], 6, seed + 3)))
    ed = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    ed = np.asarray(ed, np.float32) / 255
    m = np.maximum(m, ed)
    m = np.maximum(m, feat.astype(np.float32))
    # 잉크 고임·마름(한 획 안에서 진하기가 다름)
    m *= 0.72 + 0.28 * noise(S[0], S[1], 14, seed + 4)
    art = np.zeros((S[1], S[0], 4), np.float32)
    art[..., :3] = INK
    art[..., 3] = m * 255
    img = Image.fromarray(art.clip(0, 255).astype(np.uint8), "RGBA")
    fx(img, {k: [(x * S[0], y * S[1]) for x, y in v] for k, v in marks.items()}, seed)
    a = np.asarray(img)[..., 3]
    ys, xs = np.nonzero(a > 20)
    pad = 30
    return img.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(S[0], xs.max() + pad), min(S[1], ys.max() + pad)))




# ── 양피지 ────────────────────────────────────────

GRADES = {
    # 바탕색, 얼룩 수, 가장자리 털(px), 가장자리 그을림 폭, 잉크 진하기
    # leaf = 책 가장자리 금속박 색(없으면 None), rule = 가운데 선 색, seal = (밀랍 색, 문양)
    "Bronze": dict(base=(196, 167, 118), stains=4, fray=8, burn=42, ink=0.78, grain=0.16, leaf=None,
                   rule=(118, 70, 36, 235), seal=None, label="동"),
    "Silver": dict(base=(222, 203, 160), stains=1, fray=3, burn=24, ink=0.95, grain=0.1, leaf=(196, 200, 206),
                   rule=(46, 31, 20, 225), seal=((70, 88, 112), "cross"), label="은"),
    "Gold": dict(base=(236, 225, 199), stains=0, fray=0, burn=13, ink=1.0, grain=0.06, leaf=(200, 158, 70),
                 rule=(176, 132, 52, 255), seal=((138, 30, 28), "star"), label="금"),
}


def edge_mask(g, seed):
    """종이 모양: 동은 털이 일고 귀퉁이가 찢김, 은은 손 뜬 종이 가장자리, 금은 반듯"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy])
    if g["fray"]:
        d = d - (noise(W, H, 9, seed) * 0.6 + noise(W, H, 3, seed + 1) * 0.4) * g["fray"] - 2
    mask = np.clip(d, 0, 1.5) / 1.5
    if g is GRADES["Bronze"]:
        # 오른쪽 아래 귀퉁이가 찢겨 나감(위는 등급·NEW 자리라 비움)
        cx, cy = W - 14, H - 20
        tear = np.hypot(xx - cx, yy - cy) + noise(W, H, 5, seed + 9) * 16
        mask *= np.clip((tear - 56) / 2, 0, 1)
    return mask, d


def parchment(grade, seed=3):
    g = GRADES[grade]
    rng = np.random.default_rng(seed)
    base = np.array(g["base"], np.float32)
    f = fbm(W, H, seed)
    col = base[None, None, :] * (0.86 + 0.24 * f[..., None])
    # 결: 가는 섬유
    fib = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fib)
    for _ in range(620):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        a = rng.normal(0.15, 0.5)
        ln = rng.uniform(6, 26)
        fd.line((x, y, x + math.cos(a) * ln, y + math.sin(a) * ln), fill=int(rng.uniform(30, 90)), width=1)
    fib = np.asarray(fib, np.float32)[..., None] / 255
    col = col * (1 - fib * 0.12)
    col *= 1 - g["grain"] * (np.asarray(Image.effect_noise((W, H), 40), np.float32)[..., None] / 255 - 0.5)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # 얼룩: 가운데는 옅고 가장자리 고리는 진함(물 마른 자국)
    for i in range(g["stains"]):
        # 그림 칸은 동만 얼룩이 넘어온다
        y_lo = 60 if grade == "Bronze" else int(H * 0.62)
        cx, cy, r = rng.uniform(40, W - 40), rng.uniform(y_lo, H - 60), rng.uniform(36, 92)
        dd = np.hypot(xx - cx, (yy - cy) * rng.uniform(0.8, 1.25)) + noise(W, H, 12, seed + 20 + i) * 30
        ring = np.exp(-((dd - r) / 5.0) ** 2) * 0.22 + (dd < r) * 0.07
        col *= (1 - ring[..., None] * np.array([0.6, 0.85, 1.1]))
    if grade == "Bronze":
        # 접혔던 금: 한쪽은 밝고 한쪽은 어둡게
        t = (xx * 0.28 - yy + H * 0.62) / 1.5
        col *= 1 + (np.exp(-((t - 1.5) / 1.4) ** 2) * 0.10 - np.exp(-((t + 1.5) / 2.2) ** 2) * 0.13)[..., None]
    mask, d = edge_mask(g, seed)
    # 가장자리: 오래될수록 넓게 그을림(잡음으로 들쭉날쭉)
    burn = np.clip(1 - (d + noise(W, H, 20, seed + 5) * g["burn"] * 0.5) / g["burn"], 0, 1) ** 1.6
    col *= (1 - burn[..., None] * np.array([0.55, 0.62, 0.7]))
    if g["leaf"]:
        # 책 가장자리 금속박(가죽 둘레만, 안쪽 테두리 아님) — 은은 조금 가늘게
        gold = np.clip(1 - d / (5 if grade == "Gold" else 3.5), 0, 1)
        sheen = 0.75 + 0.5 * noise(W, H, 40, seed + 7) + 0.25 * np.sin((xx + yy) / 23)
        lc = g["leaf"]
        gc = np.stack([lc[0] * sheen, lc[1] * sheen, lc[2] * sheen], -1)
        crack = np.asarray(Image.effect_noise((W, H), 70), np.float32)[..., None] / 255
        gc *= 0.85 + 0.3 * crack
        col = col * (1 - gold[..., None]) + gc * gold[..., None]
    rgba = np.dstack([col.clip(0, 255), mask * 255])
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def wax_seal(r, color, emblem, seed):
    """밀랍 봉인: 들쭉날쭉한 둘레 + 눌린 안쪽 원(왼위 밝음·오른아래 그늘) + 문양"""
    S = int(r * 2.6)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) - S / 2
    ang = np.arctan2(yy, xx)
    rr = np.hypot(xx, yy)
    rng = random.Random(seed)
    wob = sum(math.cos(k * 0 + 0) * 0 for k in range(1))
    rad = r * (1 + 0.06 * np.sin(ang * 5 + rng.random() * 6) + 0.04 * np.sin(ang * 11 + rng.random() * 6) + wob)
    blob = np.clip((rad - rr) / 1.5, 0, 1)
    c = np.array(color, np.float32)
    shade = 0.78 + 0.35 * np.clip(1 - rr / rad, 0, 1) ** 0.5 - 0.12 * (xx + yy) / (r * 2)
    inner = r * 0.66
    ring = np.exp(-((rr - inner) / 2.2) ** 2)
    light = np.clip(-(xx + yy) / (rr + 1e-3), -1, 1)
    shade = shade - ring * 0.25 * light * -1 - ring * 0.1
    col = c[None, None, :] * shade[..., None]
    img = Image.fromarray(np.dstack([col.clip(0, 255), blob * 255]).astype(np.uint8), "RGBA")
    # 눌린 문양(어두운 오목 + 한 칸 밝은 테)
    m = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(m)
    cx = cy = S / 2
    if emblem == "star":
        pts = []
        for k in range(16):
            a = -math.pi / 2 + k * math.pi / 8
            q = inner * (0.78 if k % 2 == 0 else 0.32)
            pts.append((cx + math.cos(a) * q, cy + math.sin(a) * q))
        md.polygon(pts, fill=255)
    else:
        md.ellipse((cx - inner * 0.5, cy - inner * 0.5, cx + inner * 0.5, cy + inner * 0.5), outline=255, width=5)
        md.line((cx, cy - inner * 0.75, cx, cy + inner * 0.75), fill=255, width=5)
    hi = ImageChops.offset(m, -1, -1)
    lo = ImageChops.offset(m, 2, 2)
    dark = Image.new("RGBA", (S, S), tuple(int(v * 0.55) for v in color) + (255,))
    bright = Image.new("RGBA", (S, S), tuple(min(255, int(v * 1.35)) for v in color) + (255,))
    img.paste(bright, (0, 0), ImageChops.subtract(hi, m))
    img.paste(dark, (0, 0), ImageChops.subtract(m, lo).point(lambda v: int(v * 0.9)))
    img.paste(dark, (0, 0), lo.point(lambda v: int(v * 0.35)))
    img.putalpha(Image.fromarray((blob * 255).astype(np.uint8)))
    # 봉인 밑 그림자
    sh = Image.new("RGBA", (S + 12, S + 12), (0, 0, 0, 0))
    sh.paste((30, 18, 10, 110), (8, 9), img.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    sh.alpha_composite(img, (2, 2))
    return sh


def rule(d, y, x0, x1, color, seed, width=3):
    """손으로 그은 가로선: 살짝 휘고 끝이 가늘다"""
    rng = random.Random(seed)
    pts = []
    n = int((x1 - x0) / 1.5)
    ph = rng.random() * 6
    for i in range(n):
        t = i / (n - 1)
        pts.append((x0 + (x1 - x0) * t, y + math.sin(t * 3 + ph) * 2.2 + rng.uniform(-0.4, 0.4)))
    for i, (x, yv) in enumerate(pts):
        t = i / (n - 1)
        r = width * (0.35 + 0.65 * math.sin(math.pi * t) ** 0.4)
        d.ellipse((x - r, yv - r, x + r, yv + r), fill=color)


def paper(grade, seed=3):
    """게임에 까는 종이 한 장: 양피지 + 가운데 손 그은 선 + (은·금) 선 오른쪽 끝 봉인. 그림·글 없음"""
    g = GRADES[grade]
    p = parchment(grade, seed)
    d = ImageDraw.Draw(p)
    y = int(H * DIV)
    rule(d, y, 34, W - 34, g["rule"], seed + 11, 2.4)
    if g["seal"]:
        col, emblem = g["seal"]
        cx = W - 62
        if grade == "Gold":
            rib = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            rd = ImageDraw.Draw(rib)
            for sx in (-1, 1):
                x0 = cx + sx * 7
                rd.polygon([(x0, y), (x0 + sx * 18, y + 70), (x0 + sx * 10, y + 61), (x0 + sx * 1, y + 73), (x0 - sx * 8, y + 3)], fill=(112, 22, 24, 255))
            p.alpha_composite(rib)
        r = 28 if grade == "Gold" else 24
        p.alpha_composite(wax_seal(r, col, emblem, seed), (cx - int(r * 1.5), y - int(r * 1.5)))
    return p


def art_tile(art):
    """스킬 그림 파일: 512x360 투명, 그림을 칸에 맞춰 가운데"""
    tw, th = 512, 360
    s = min((tw - 20) / art.width, (th - 10) / art.height)
    a = art.resize((max(1, int(art.width * s)), max(1, int(art.height * s))), Image.LANCZOS)
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    t.alpha_composite(a, ((tw - a.width) // 2, (th - a.height) // 2))
    return t


def preview(grade, tile, name, desc):
    """게임 화면 모양 미리보기(CardView 양피지 판과 같은 자리)"""
    g = GRADES[grade]
    p = paper(grade)
    x0, y0, x1, y1 = ART_BOX
    a = tile.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    if g["ink"] < 1:
        al = np.asarray(a, np.float32).copy()
        al[..., 3] *= g["ink"]
        a = Image.fromarray(al.astype(np.uint8), "RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.alpha_composite(a, (x0, y0))
    p.alpha_composite(Image.composite(layer, Image.new("RGBA", (W, H), (0, 0, 0, 0)), p.split()[3]))
    d = ImageDraw.Draw(p)
    ink = INK + (int(240 * g["ink"]),)
    f = ImageFont.truetype(FONT[0], 40, index=FONT[1])
    tw = d.textlength(name, font=f)
    d.text(((W - tw) / 2, 342), name, font=f, fill=ink)
    fs = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 19)
    d.text((22, 14), g["label"], font=fs, fill=ink)
    fb = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 21)
    y = int(H * DIV) + 58
    for line in desc.replace(chr(92) + "n", chr(10)).split(chr(10)):
        d.text((26, y), line, font=fb, fill=ink)
        y += 32
    return p


def main():
    key, head = sys.argv[1], sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else key
    desc = sys.argv[4] if len(sys.argv) > 4 else ""
    os.makedirs(os.path.join(OUT, "art"), exist_ok=True)
    from skill_fx import FX
    tile = art_tile(ink_art(head, FX.get(key, lambda *a: None)))
    tile.save(os.path.join(OUT, "art", key + ".png"))
    cards = []
    for grade in ("Bronze", "Silver", "Gold"):
        paper(grade).save(os.path.join(OUT, "CardPaper_%s.png" % grade))
        cards.append(preview(grade, tile, name, desc))
    sheet = Image.new("RGBA", (W * 3 + 80, H + 40), (34, 28, 24, 255))
    for i, c in enumerate(cards):
        sheet.alpha_composite(c, (20 + i * (W + 20), 20))
    sheet.convert("RGB").save(os.path.join(OUT, key + "_sheet.png"))
    print("만듦", key)


if __name__ == "__main__":
    main()
