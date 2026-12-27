# -*- coding: utf-8 -*-
"""geo_peak_draw.py — 넓어진 지열지대: 위에서 본 배치도 + 남쪽·동쪽에서 본 옆모습(탑과 같은 축척). → C:/claude/화산_설계도.png"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import geo_peak_plan as K
import geo_plan_draw as G

OUT = "C:/claude/화산_설계도.png"
S, MX, MY, PW = .62, 90, 130, 760
RAMP = [(-3.5, (38, 58, 70)), (8, (56, 62, 74)), (26, (84, 82, 86)), (44, (108, 94, 84)), (78, (138, 112, 86)), (147, (166, 134, 98)), (264, (190, 158, 118)), (462, (210, 182, 146)), (796, (232, 212, 184)), (1010, (250, 244, 232))]


def hue(v):
    for (a, p), (b, q) in zip(RAMP, RAMP[1:]):
        if v <= b:
            t = max(0, (v - a) / (b - a))
            return tuple(int(m + (n - m) * t) for m, n in zip(p, q))
    return RAMP[-1][1]


def font(n, bold=True):
    return ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % ("malgunbd" if bold else "malgun"), n)


def main():
    G.CELL = 10
    h, k = G.raster()
    mw, mh = int((G.X1 - G.X0) * S), int((G.Z1 - G.Z0) * S)
    ew = int((G.Z1 - G.Z0) * .32)
    W, EH = MX + mw + 60 + PW + 60, 500
    im = Image.new("RGB", (W, MY + mh + 80 + EH), (24, 22, 24))
    d = ImageDraw.Draw(im)
    P = lambda x, z: (MX + (x - G.X0) * S, MY + (z - G.Z0) * S)

    def text(x, y, s, n=20, c=(255, 246, 222), a="mm", w=3, bold=True):
        d.multiline_text((x, y), s, font=font(n, bold), fill=c, anchor=a, stroke_width=w, stroke_fill=(18, 16, 18), align="center" if a == "mm" else "left", spacing=5)
    # 위에서
    c = 10 * S
    for r in range(h.shape[0]):
        for q in range(h.shape[1]):
            v = float(h[r, q])
            col = np.array((232, 92, 28) if k[r, q] == 3 else (170, 86, 72) if k[r, q] == 4 else hue(v), float)
            if r and k[r, q] != 3:
                up = float(h[r - 1, q])
                col *= .62 if up > v + 12 else 1.12 if up < v - 12 else 1
            if q and h[r, q - 1] > v + 12 and k[r, q] != 3:
                col *= .8
            x, y = MX + q * c, MY + r * c
            d.rectangle([x, y, x + c, y + c], fill=tuple(int(min(255, m)) for m in col))
    d.line([P(G.X0, -3705), P(G.X1, -3705)], fill=(120, 226, 230), width=2)
    text(P(-1000, 0)[0], P(0, -3722)[1], "↑ 새로 넓히는 땅", 19, (150, 240, 246))
    new = {p[0] for p in K.PATHS}
    for n, w, pts in G.PATHS:
        q = [P(p[0], p[1]) for p in pts]
        d.line(q, fill=(26, 22, 20), width=max(9, int(w * S) + 5), joint="curve")
        d.line(q, fill=(255, 236, 170) if n in new else (200, 188, 170), width=max(5, int(w * S)), joint="curve")
    for n, x, z, w, dd, y in K.FLATS:
        d.rectangle([P(x - w / 2, z - dd / 2), P(x + w / 2, z + dd / 2)], outline=(255, 226, 120), width=3)
    for n, b, lo, hi in K.SHAFTS:
        x, y = P((b[0] + b[1]) / 2, (b[2] + b[3]) / 2)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(0, 190, 206), outline=(255, 255, 255), width=2)
    for s, x, z in (("검은 만", -1230, -5165), ("거인의 작업대 462", -1480, -4600), ("큰 화구 752", -1482, -4260), ("뿔 1010", -1690, -4425), ("용암 줄기\n744 → 바다", -1000, -4120), ("용암 갯벌", -660, -4470),
                    ("식은 비탈", -2300, -4460), ("재의 목", -1650, -3730), ("굴뚝 둘", -1230, -4690), ("옆 가마\n(지금 화산)", -1770, -3340), ("채석장", -1200, -3600), ("황궁", -1320, -3280), ("칼로도르", -780, -3100), ("용암 호수", -1320, -2870),
                    ("온천 단구", -1850, -2500), ("벌판", -1250, -2450), ("나루", -640, -2130)):
        text(*P(x, z), s, 21)
    text(MX, 46, "지열지대 넓히기 · 화산 본체 「큰산」 설계도", 40, a="lm", w=0)
    text(MX, 94, "위에서 본 그림(위가 북쪽). 노란 길 = 새 길, 노란 네모 = 새 싸움터, 청록 점 = 단숨에 오르내리는 굴뚝", 20, (200, 192, 182), "lm", 0, False)
    # 옆모습: 멀리 있는 줄부터 겹쳐 그린다
    base = MY + mh + 60 + EH - 60
    d.rectangle([0, MY + mh + 34, W, MY + mh + 80 + EH], fill=(16, 15, 18))

    def side(x0, sc, rows, title):
        n = rows.shape[1]
        for i, row in enumerate(rows):
            f = i / len(rows)
            for q in range(n):
                v = float(row[q])
                if v > -3:
                    c = tuple(int(m * (.42 + .58 * f) + g * (1 - f) * .5) for m, g in zip(hue(v), (120, 84, 70)))
                    d.rectangle([x0 + q * 10 * sc, base - v * sc, x0 + (q + 1) * 10 * sc, base], fill=c)
        text(x0, base + 26, title, 20, a="lm", w=0)
    sc = .32
    side(MX, sc, h, "남쪽에서 본 모습")
    side(MX + mw * sc / S + 250, sc, h.T[:, ::-1], "동쪽에서 본 모습(왼쪽 남, 오른쪽 북)")
    tx = MX + mw * sc / S + 60
    for w, y0, y1 in ((190, 13, 39), (120, 37, 138), (108, 121, 230), (96, 213, 327), (84, 310, 425), (72, 401, 514), (40, 490, 630), (14, 630, 753)):   # Studio 실측 탑 층
        d.rectangle([tx + 45 - w * sc / 2, base - y1 * sc, tx + 45 + w * sc / 2, base - y0 * sc], fill=(150, 168, 190))
    text(tx + 45, base + 26, "탑의 성역 탑", 19, (190, 210, 235), w=0)
    end = MX + mw * sc / S + 250 + ew
    for v, s, c in ((753, "탑 꼭대기 753", (150, 200, 255)), (1010, "새 뿔 1010", (255, 226, 160)), (796, "새 테두리 796", (255, 226, 160)), (500, "지금 화산 500", (255, 150, 110))):
        d.line([MX, base - v * sc, end, base - v * sc], fill=c, width=2)
        text(end + 12, base - v * sc, s, 19, c, "lm", 0)
    # 오른쪽 글
    x, y = MX + mw + 50, MY + 10

    def line(s, n=22, c=(232, 226, 218), dy=33, bold=False):
        nonlocal y
        text(x, y, s, n, c, "lm", 0, bold)
        y += dy

    def head(s):
        nonlocal y
        y += 16
        line(s, 27, (255, 214, 150), 42, True)
    head("크기")
    line("섬   1,640 × 1,690  →  1,860 × 3,170")
    line("산   밑변 1,430 × 1,305 · 테두리 796 · 뿔 1,010")
    line("탑보다 테두리 43, 뿔 257 높다")
    head("층 높이 — 지금 규칙(30%씩)을 그대로 이음")
    for a, b in (("30 · 39 · 51 · 66", "108 · 147 · 198 · 264  지금 화산과 같은 높이"), ("86 · 112", "350 · 462  작업대"), ("145 · 189", "607 · 796  테두리")):
        line("%s  →  %s" % (a, b))
    head("오르는 길")
    up = {p[0]: G.length(p[2]) for p in K.PATHS}
    run = sum(up[n] for n in ("재의 목 길", "큰산 오름길 1", "작업대", "큰산 오름길 2"))
    for s in ("1  옆 가마(지금 화산) 북쪽 테 264 에서 「재의 목」을 건넌다", "2  서쪽 턱을 타고 작업대 462 까지", "3  작업대를 가로질러 동쪽 턱, 용암 위 사슬다리 607", "4  남쪽 턱을 돌아 테두리 796, 화구 바닥 752",
              "달리면 %d초(재의 목부터). 폭 16" % (run / G.RUN), "작업대에 닿으면 굴뚝 둘이 켜진다 → 북쪽 발치에서", "바람을 타고 한 번에 462 까지 / 내려가기"):
        line(s)
    head("새 자리 다섯")
    for s in ("거인의 작업대  산허리의 넓은 단. 모루·집게·식은 쇠", "큰 화구  꼭대기. 용암 못 한가운데 식은 판(큰 싸움터)", "용암 갯벌  용암 줄기가 바다로 떨어지는 동쪽 해안", "검은 만  북쪽 바닷가. 배를 대는 뒷문", "식은 비탈  서쪽. 굳은 용암과 김 나는 틈"):
        line(s)
    head("그대로 두는 것")
    for s in ("지금 화산·채석장·황궁·칼로도르·온천·벌판은 안 부순다", "지금 화산은 큰산 어깨에 붙은 「옆 가마」가 된다"):
        line(s)
    im.save(OUT)
    im.resize((im.width // 2, im.height // 2)).save(sys.argv[1]) if len(sys.argv) > 1 else None
    print(OUT, im.size)


if __name__ == "__main__":
    main()
