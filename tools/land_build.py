# -*- coding: utf-8 -*-
"""land_build.py — 여덟 지역을 잇는 땅(2026-12-28)을 부품 표로 짓는다. 손 배치표 = land_plan.py, 글 = 회사/대륙_합치기_구상.md

  python tools/land_build.py 그림        → C:/claude/이음땅_설계도.png (높이만 셈해서 그린다)
  python tools/land_build.py            → tools/land_out/*.json + 검사
  GEO_DATA=tools/land_out GEO_TOP=이음땅 python tools/geo_studio.py push [구역 …]

땅 엔진 = green_build(층층 판·벼랑 바위·바위 턱). 넓어서 칸을 20 으로 키웠다. 좌표는 대륙 좌표.
지역이 이미 선 자리(continent_edge.json, 20 칸 높이표)는 한 칸만 파고들어 밑으로 들어가고, 지역 가장자리보다 높아지지 않는다."""
import json
import math
import os
import sys
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import canyon_build as CB  # noqa: E402
import geo_build as B  # noqa: E402
import green_build as GB  # noqa: E402
import land_plan as L  # noqa: E402
import mire_build as MB  # noqa: E402
import plain_dress as PD  # noqa: E402

CELL, E, X0, Z0, NX, NZ = 20, 10, -4000, -5000, 400, 500
MB.C = CELL
WARP = [(60, 0), (100, 20), (40, -20), (80, 40), (140, 0), (60, -40), (40, 20), (100, -20), (80, 60), (60, 20), (120, -20), (40, 0), (80, -40), (100, 40)]   # (띠 폭, 밀기): 표의 곧은 변을 들쭉날쭉하게
PEAK = [   # 돌산 본보기: 아래부터 (x0, x1, z0, z1, 높이 비) — 반폭의 배수
    [(-1, .94, -.9, 1, .15), (-.84, .72, -.8, .84, .33), (-.66, .6, -.5, .72, .52), (-.5, .34, -.42, .44, .71), (-.36, .16, -.3, .2, .87), (-.24, .02, -.24, .06, 1)],
    [(-.9, 1, -1, .86, .2), (-.6, .9, -.86, .6, .4), (-.44, .74, -.6, .5, .58), (-.1, .66, -.56, .22, .8), (.12, .5, -.44, .02, 1), (-.8, -.4, .1, .62, .3)],
    [(-1, 1, -.7, .9, .17), (-.9, .5, -.6, .8, .36), (-.8, .2, -.5, .56, .6), (-.66, -.1, -.4, .3, .84), (-.52, -.22, -.3, .1, 1), (.3, .86, -.4, .4, .42), (.44, .74, -.24, .14, .62)],
    [(-.86, .9, -1, 1, .18), (-.7, .8, -.7, .84, .38), (-.4, .7, -.6, .5, .55), (-.3, .3, -.5, .3, .78), (-.16, .14, -.3, .08, 1), (.34, .66, .0, .4, .7)],
]
ICE = {"gr0": (226, 233, 243), "gr1": (236, 240, 246), "gr2": (231, 237, 245), "gr3": (240, 244, 250), "gr4": (245, 248, 252), "gr5": (219, 228, 240), "wild": (212, 223, 237), "dirt": (98, 104, 114), "dirtD": (84, 90, 99), "roadS": (190, 201, 216), "roadD": (180, 192, 209), "roadL": (199, 209, 222),
       "rk0": (86, 95, 104), "rk1": (97, 106, 115), "rk2": (110, 118, 128), "rk3": (76, 84, 93), "rkW": (66, 73, 82), "moss": (236, 240, 246), "mossD": (226, 233, 243), "mossL": (244, 247, 252)}
TONE = {   # 구역마다 (색, 재질 바꾸기)
    "눈": (ICE, {"Grass": "Snow", "Limestone": "Snow", "Ground": "Snow"}),
    "초원": (GB.LOOK["평원"][3], {}), "숲": (GB.LOOK["숲"][3], {}),
    "고개": ({"gr0": (104, 112, 84), "gr1": (112, 118, 90), "gr2": (118, 124, 96), "gr3": (126, 130, 102), "gr4": (132, 136, 108), "gr5": (98, 106, 80), "wild": (138, 138, 112), "dirt": (96, 90, 78), "dirtD": (82, 77, 68), "roadS": (142, 134, 116), "roadD": (130, 123, 107), "roadL": (152, 144, 126),
            "rk0": (110, 109, 104), "rk1": (122, 120, 114), "rk2": (134, 131, 124), "rk3": (98, 98, 95), "rkW": (84, 85, 83), "moss": (110, 118, 88), "mossD": (100, 108, 80), "mossL": (122, 128, 98)}, {}),
    "마른들": ({"gr0": (150, 142, 84), "gr1": (158, 149, 90), "gr2": (164, 154, 95), "gr3": (170, 160, 102), "gr4": (176, 166, 110), "gr5": (142, 136, 80), "wild": (134, 138, 76), "dirt": (132, 108, 78), "dirtD": (114, 94, 69), "roadS": (172, 146, 106), "roadD": (160, 136, 99), "roadL": (182, 156, 116),
             "rk0": (138, 126, 106), "rk1": (150, 137, 115), "rk2": (161, 147, 124), "rk3": (125, 115, 97), "rkW": (108, 99, 84), "moss": (154, 146, 88), "mossD": (142, 135, 80), "mossL": (166, 156, 98)}, {}),
    "모래": ({"gr0": (200, 172, 120), "gr1": (206, 178, 124), "gr2": (211, 183, 130), "gr3": (215, 188, 136), "gr4": (219, 193, 142), "gr5": (194, 166, 115), "wild": (176, 160, 104), "dirt": (170, 140, 98), "dirtD": (152, 124, 87), "roadS": (188, 158, 112), "roadD": (177, 148, 105), "roadL": (198, 168, 122),
            "rk0": (178, 124, 84), "rk1": (190, 135, 92), "rk2": (201, 146, 101), "rk3": (164, 113, 77), "rkW": (142, 97, 68), "moss": (208, 180, 126), "mossD": (198, 170, 118), "mossL": (216, 189, 137)}, {"Grass": "Sand", "Ground": "Sand", "Limestone": "Sandstone", "Slate": "Sandstone"}),
    "재": ({"gr0": (98, 92, 84), "gr1": (106, 99, 90), "gr2": (113, 106, 96), "gr3": (121, 113, 102), "gr4": (128, 120, 108), "gr5": (90, 85, 78), "wild": (110, 112, 78), "dirt": (78, 70, 64), "dirtD": (66, 60, 56), "roadS": (142, 130, 116), "roadD": (130, 119, 106), "roadL": (152, 140, 125),
           "rk0": (74, 69, 68), "rk1": (84, 78, 76), "rk2": (95, 88, 85), "rk3": (64, 60, 60), "rkW": (54, 51, 52), "moss": (112, 105, 94), "mossD": (100, 94, 85), "mossL": (122, 114, 102)}, {"Grass": "Sand", "Ground": "Sand", "Slate": "Basalt"}),
    "갯벌": ({"gr0": (86, 84, 62), "gr1": (94, 92, 66), "gr2": (100, 98, 70), "gr3": (108, 106, 76), "gr4": (114, 114, 80), "gr5": (78, 76, 58), "wild": (112, 118, 74), "dirt": (76, 66, 54), "dirtD": (64, 56, 47), "roadS": (126, 112, 88), "roadD": (114, 101, 80), "roadL": (136, 122, 97),
            "rk0": (84, 84, 76), "rk1": (96, 95, 86), "rk2": (108, 106, 96), "rk3": (74, 75, 69), "rkW": (60, 62, 56), "moss": (92, 98, 62), "mossD": (80, 86, 55), "mossL": (104, 110, 70)}, {}),
    "펄": ({k: v for k, v in zip(("gr0", "gr1", "gr2", "gr3", "gr4", "gr5", "wild"), ((92, 84, 76), (98, 89, 80), (104, 94, 84), (110, 99, 88), (116, 105, 93), (86, 79, 72), (98, 98, 74)))}, {"Grass": "Mud", "Ground": "Mud"}),
}
TONE["눈녹이"] = TONE["초원"]
TONE["펄"][0].update({k: v for k, v in TONE["갯벌"][0].items() if k not in TONE["펄"][0]})
AREAS = list(TONE)


def near(a, n=1, all_=False):
    """둘레 n 칸까지 번지기(all_ = 깎기)"""
    for _ in range(n):
        b = [np.roll(a, d, (0, 1)) for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))]
        a = np.logical_and.reduce(b) if all_ else np.logical_or.reduce(b)
    return a


def shift(n):
    out, i = np.zeros(n), 0
    k = 0
    while i < n:
        w, d = WARP[k % len(WARP)]
        out[i:i + w // CELL] = d
        i, k = i + w // CELL, k + 1
    return out


def raster():
    """칸마다: 땅인가 m, 높이 y, 구역 a, 지역 자리 r"""
    xs, zs = X0 + (np.arange(NX) + .5) * CELL, Z0 + (np.arange(NZ) + .5) * CELL
    px, pz = xs[:, None] + shift(NZ)[None, :], zs[None, :] + shift(NX)[:, None]
    R = lambda b: (b[0] <= px) & (px < b[1]) & (b[2] <= pz) & (pz < b[3])                    # noqa: E731
    m, y, a = np.zeros((NX, NZ), bool), np.zeros((NX, NZ)), np.zeros((NX, NZ), int)
    for b in L.LAND:
        m |= R(b)
    # 지역 자리: 높이표에 뭐라도 있는 칸 + 그 안에 갇힌 빈칸
    edge = np.array(json.load(open(os.path.join(HERE, "continent_edge.json"))), float)
    r = near(near(edge > -90, 2), 2, True) | (edge > -90)
    free, sea = ~r, np.zeros_like(r)
    sea[0, :] = sea[:, 0] = True
    while True:
        s = near(sea) & free | sea
        if (s == sea).all():
            break
        sea = s
    r = ~sea
    river = np.zeros_like(m)
    for _, w, pts in L.RIVERS:
        for p, q in zip(pts, pts[1:]):
            k = int(math.dist(p, q) // 8) + 1
            for t in range(k + 1):
                x, z = p[0] + (q[0] - p[0]) * t / k, p[1] + (q[1] - p[1]) * t / k
                river |= (abs(px - x) < w / 2) & (abs(pz - z) < w / 2)
    for b in L.SEA:
        river |= (b[0] <= xs[:, None]) & (xs[:, None] < b[1]) & (b[2] <= zs[None, :]) & (zs[None, :] < b[3])
        m &= ~((b[0] <= xs[:, None]) & (xs[:, None] < b[1]) & (b[2] <= zs[None, :]) & (zs[None, :] < b[3]))
    m &= ~(river & ~near(r, 2))
    m &= ~near(r, 1, True)
    gap = m & ~r                                                                             # 지역 가장자리에 파인 물틈(깊이 80 까지)은 메운다
    for _ in range(4):
        gap |= np.logical_or.reduce([np.roll(gap, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))]) & r & (edge < -90)
    m |= gap
    for n, *b in L.AREA:
        a[R(b)] = AREAS.index(n)
    for *b, v in L.BASE:
        y[R(b)] = v
    for x0, x1, z0, z1, lo, hi, side in L.HILLS:
        n = max(1, round((hi - lo) / 4))
        for k in range(n):
            i, o = 28 * k, 10 * k
            y[R((x0 + (i if "W" in side else o), x1 - (i if "E" in side else o), z0 + (i if "N" in side else o), z1 - (i if "S" in side else o)))] = lo + (hi - lo) * (k + 1) / n
    for x, z, s, lo, hi, k, flip in L.PEAKS:
        for a0, a1, b0, b1, f in PEAK[k]:
            if flip:
                a0, a1 = -a1, -a0
            q = R((x + a0 * s, x + a1 * s, z + b0 * s, z + b1 * s))
            y[q] = np.maximum(y[q], round(lo + (hi - lo) * f))
    # 지역 가장자리: 멀어지며 한 칸에 4 씩만 높아질 수 있다
    low = np.where((edge > 3) & r, edge, 999.0)
    for _ in range(2):
        low = np.minimum.reduce([np.roll(low, d, (0, 1)) for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))])
    cap, seen = np.where(near(r, 1), low, 999.0), near(r, 1)
    y[r & m] = np.minimum(y, low - 1)[r & m]
    for k in range(6):
        y[seen & m & ~r] = np.minimum(y, np.maximum(cap + 8 * ((k + 1) // 2), 4))[seen & m & ~r]
        nxt = np.minimum.reduce([np.roll(cap, d, (0, 1)) for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))])
        cap, seen = nxt, near(seen)
    y = np.round(y / 2) * 2
    y[r & m] -= 1
    for n, w, pts in L.ROADS:                                                                # 문턱: 길 끝을 지역 밑으로 한 발(60) 더 밀어 넣어 틈을 메운다
        for (x, z, u), (s, t, _) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            l = math.dist((x, z), (s, t))
            dx, dz, h = (x - s) / l, (z - t) / l, w / 2 + 10
            q = (abs(xs[:, None] - x - dx * 30) < abs(dx) * 30 + abs(dz) * h) & (abs(zs[None, :] - z - dz * 30) < abs(dz) * 30 + abs(dx) * h) & r
            m[q], y[q] = True, u - 1
    ups, decks, paths = [], [], []
    for n, w, pts, steep in [(*g, s) for s in (0, 1) for g in L.ROADS]:                       # 길 둘레는 길 높이, 오름 밑은 낮은 쪽 높이
        for (o, _, _), (x, z, u), (s, t, v), (c, *_) in zip([(None,) * 3] + pts, pts, pts[1:], pts[2:] + [(None,) * 3]):
            if u != v and any(p is not None and (p == g) != (x == s) for p, g in ((o, x), (c, s))):
                print("  ! 꺾이는 데서 바로 오름", n, (x, z), (s, t))
            if steep != (abs(u - v) > 4):                                                    # 오름은 나중에: 위쪽 평지가 오름 끝을 덮지 않게
                continue
            h = w / 2 + (10 if u == v else 6)
            b = (min(x, s) - h, max(x, s) + h, min(z, t) - h, max(z, t) + h) if u == v else (min(x, s), max(x, s), z - h, z + h) if z == t else (x - h, x + h, min(z, t), max(z, t))
            q = (xs[:, None] > b[0]) & (xs[:, None] < b[1]) & (zs[None, :] > b[2]) & (zs[None, :] < b[3])
            y[q & ~r] = min(u, v)
            m |= q & ~r & ~river
            if abs(u - v) > 4:
                assert x == s or z == t, (n, x, z)
                c = [round(g / E) * E for g in b]
                way = ("E" if (s > x) == (v > u) else "W") if z == t else ("S" if (t > z) == (v > u) else "N")
                ups.append((n, c[0] - X0, c[1] - X0, c[2] - Z0, c[3] - Z0, way, min(u, v), max(u, v)))
    M = lambda x, z: m[int((x - X0) // CELL), int((z - Z0) // CELL)]                          # noqa: E731
    for n, w, pts in L.ROADS:
        for (x, z, u), (s, t, v) in zip(pts, pts[1:]):
            if abs(u - v) > 4:                                                               # 4 까지는 길 판이 .7 씩 이어 오른다
                continue
            k = max(1, int(math.dist((x, z), (s, t)) // 5))
            run, wet = [], []
            for i in range(k + 1):
                p, q = x + (s - x) * i / k, z + (t - z) * i / k
                on = M(p, q)
                if on:
                    run.append((p, q, u + (v - u) * i / k))
                elif river[int((p - X0) // CELL), int((q - Z0) // CELL)] and not r[int((p - X0) // CELL), int((q - Z0) // CELL)]:
                    wet.append((p, q))
                if not on and run or i == k and run:
                    if len(run) > 1:
                        paths.append((n, w, run))
                    run = []
            if wet:
                a_, b_ = sorted((wet[0], wet[-1]))
                h = w / 2 + 1.6
                c = (a_[0] - 12, b_[0] + 12, z - h, z + h) if z == t else (x - h, x + h, a_[1] - 12, b_[1] + 12)
                decks.append((n, c[0] - X0, c[1] - X0, c[2] - Z0, c[3] - Z0, u))
    return SimpleNamespace(m=m, y=y, a=a, r=r, river=river, ups=ups, decks=decks, paths=paths, xs=xs, zs=zs)


def steep(G):
    """바위 턱 오름은 .2 보다 눕혀야 한 걸음에 두 턱이 겹치지 않는다(2026-12-28 걸어 본 값)"""
    run = lambda u: u[2] - u[1] if u[5] in "EW" else u[4] - u[3]                             # noqa: E731
    return [(u[0], u[1] + X0, u[3] + Z0, round((u[7] - u[6]) / run(u), 2)) for u in G.ups if (u[7] - u[6]) / run(u) > .21]


def draw(G):
    from PIL import Image, ImageDraw, ImageFont
    k = 4
    edge = np.array(json.load(open(os.path.join(HERE, "continent_edge.json"))), float)
    im = np.zeros((NX, NZ, 3))
    im[:] = (52, 92, 116)
    for i, n in enumerate(AREAS):
        c = np.array(TONE[n][0]["gr2"], float)
        q = G.m & (G.a == i)
        im[q] = c * (.62 + np.clip(G.y[q], 0, 60)[:, None] / 60 * .5)
    im[G.r] = np.clip(110 + edge[G.r][:, None] * .5, 90, 160)
    pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((NX * k, NZ * k), 0)
    d = ImageDraw.Draw(pic)
    F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
    f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 13)
    P = lambda x, z: ((x - X0) / CELL * k, (z - Z0) / CELL * k)                              # noqa: E731
    for n, w, pts in L.ROADS:
        d.line([P(*p[:2]) for p in pts], fill=(250, 226, 150), width=4)
    for u in G.ups:
        d.rectangle((*P(u[1] + X0, u[3] + Z0), *P(u[2] + X0, u[4] + Z0)), fill=(230, 90, 60))
    for u in G.decks:
        d.rectangle((*P(u[1] + X0, u[3] + Z0), *P(u[2] + X0, u[4] + Z0)), fill=(255, 255, 255))
    for x, z, s, lo, hi, *_ in L.PEAKS:
        d.text(P(x, z), str(hi), font=F, fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(20, 20, 20))
    for n, x, z, _ in L.SPOTS:
        d.text(P(x, z), n, font=F, fill=(255, 230, 120), anchor="mm", stroke_width=3, stroke_fill=(20, 20, 20))
    for v in range(-3500, 4000, 500):
        d.text((P(v, 0)[0], 4), str(v), font=f, fill=(255, 255, 255))
    for v in range(-4500, 5000, 500):
        d.text((4, P(0, v)[1]), str(v), font=f, fill=(255, 255, 255))
    pic.save("C:/claude/이음땅_설계도.png")
    print("이음 땅 %.1f백만 · 오름 %d · 다리 %d · 가파른 오름(걷다 걸린다) %s" % (G.m.sum() * 400 / 1e6, len(G.ups), len(G.decks), steep(G)))


# 100 칸 하나에 놓는 무리: (틀, 동, 남, 배율). 구역 무늬마다 둘셋을 돌려 쓴다. "바위" = 넓은 덩이
CLUMP = {
    "s": [[("Snow_Pine_B", -22, 14, 1.0), ("바위", 26, -20, 1.4)], [("Snow_Pine_A", 18, 10, 1.0), ("Snow_Pine_B", 32, -12, .8)], [("바위", -10, 6, 1.8)], [("Snow_Birch_A", -26, -18, 1), ("바위", 22, 24, 1.2)]],
    "S": [[("Snow_Pine_A", -30, -24, 1.2), ("Snow_Pine_B", -8, -34, 1.1), ("Snow_Pine_A", 24, -14, 1.0), ("Snow_Pine_B", -20, 10, .9), ("Snow_Pine_A", 8, 26, 1.3), ("Snow_Pine_B", 36, 30, 1.0)], [("Snow_Pine_A", 0, 0, 1.4), ("Snow_Pine_B", 28, 14, 1.0), ("Snow_Pine_B", -26, 22, 1.1), ("바위", -28, -24, 1.6), ("Snow_Birch_A", 22, -28, 1)]],
    "i": [[("바위", -16, 10, 2.2), ("바위", 28, -22, 1.4)], [("바위", 14, 0, 1.8)], []],
    "t": [[("Birch_A", -24, 12, 1), ("V_Tuft_A", 10, -14, 1.2), ("V_Tuft_C", 26, 22, 1.2), ("V_Tuft_B", -8, -34, 1.1)], [("V_Tuft_C", -20, -20, 1.2), ("V_Tuft_A", 18, 8, 1.2), ("Bush_A", 30, -26, 1)], [("Pine_B", 14, 16, 1), ("V_Tuft_B", -24, 4, 1.2), ("바위", -14, -30, 1.3)]],
    "T": [[("Pine_A", -26, -20, 1.1), ("Pine_B", 6, -30, 1), ("Birch_A", 28, -8, 1.1), ("Pine_A", 14, 22, 1), ("Birch_A", -18, 18, 1), ("V_Tuft_A", 0, 0, 1.2), ("V_Tuft_C", -36, 34, 1.2)], [("Birch_A", -20, 0, 1.1), ("Birch_A", 2, 20, 1), ("Pine_B", 26, 10, 1.1), ("Pine_A", 10, -26, 1.2), ("Bush_B", -30, 28, 1.1)]],
    "r": [[("바위", -20, 12, 1.6), ("V_Tuft_B", 18, -16, 1.2), ("V_Tuft_C", 30, 24, 1.1)], [("V_Tuft_B", -26, -10, 1.2), ("V_Tuft_A", 12, 26, 1.1), ("바위", 28, -24, 1.2)], [("Pine_B", -12, -20, 1), ("바위", 20, 18, 2.0), ("V_Tuft_B", -28, 26, 1.2)]],
    "R": [[("Pine_A", -22, -18, 1.2), ("Pine_B", 8, -28, 1.1), ("Pine_A", 26, 10, 1.0), ("바위", -14, 22, 1.8), ("V_Tuft_B", 30, 34, 1.2)], [("Pine_A", 4, 4, 1.4), ("Pine_B", -28, 18, 1), ("Pine_B", 30, -20, 1.1), ("V_Tuft_B", -20, -28, 1.3)]],
    "m": [[("V_Pampas_A", -26, -18, 1.2), ("V_Tuft_C", -4, 6, 1.2), ("V_Tuft_A", 22, -24, 1.2), ("V_Flower_W", 30, 18, 1.1), ("V_Tuft_B", -22, 30, 1.1)], [("V_Tuft_A", -28, 8, 1.2), ("V_Tuft_C", 10, -30, 1.3), ("V_Pampas_B", 26, 12, 1.2), ("V_Flower_W", -6, 28, 1.1), ("Birch_A", -20, -28, 1)], [("Oak_A", 6, 0, 1.2), ("V_Tuft_A", -30, -14, 1.2), ("V_Tuft_C", 30, 30, 1.2), ("바위", -26, 26, 1.3)]],
    "M": [[("Oak_A", -18, -16, 1.4), ("Oak_B", 22, 14, 1.3), ("Birch_A", 24, -26, 1.1), ("Bush_A", -30, 24, 1.1), ("V_Tuft_C", 0, 34, 1.2), ("V_Pampas_A", -38, -38, 1.1)], [("Oak_B", 0, 4, 1.5), ("Birch_A", -30, -22, 1), ("Birch_A", -20, 28, 1.1), ("Bush_B", 30, -28, 1.2), ("V_Tuft_A", 34, 26, 1.2)]],
    "B": [[("Birch_A", -28, -20, 1.1), ("Birch_A", -8, 4, 1), ("Birch_A", 14, -26, 1.2), ("Birch_A", 28, 12, 1), ("V_Flower_W", 0, 28, 1.1), ("V_Tuft_A", -30, 26, 1.2)], [("Birch_A", 0, -14, 1.2), ("Birch_A", 22, 20, 1), ("Birch_A", -24, 14, 1.1), ("V_Tuft_C", 28, -26, 1.2), ("Bush_A", -26, -28, 1)]],
    "F": [[("Giant_A", -12, -10, 1.3), ("Oak_B", 28, 20, 1.3), ("V_Fern_A", 20, -26, 1.3), ("V_Fern_B", -30, 26, 1.4), ("V_Fern_A", 4, 30, 1.2)], [("Oak_A", 14, 8, 1.5), ("Pine_A", -26, -18, 1.4), ("V_Fern_A", -14, 22, 1.4), ("Bush_A", 32, -28, 1.2), ("V_Fern_B", 0, -34, 1.2)], [("Giant_A", 10, 14, 1.15), ("Birch_A", -28, -26, 1.2), ("Birch_A", -30, 12, 1), ("V_Fern_A", 24, -20, 1.3), ("V_Tuft_B", -4, -20, 1.3)]],
    "f": [[("V_Fern_A", -22, -14, 1.3), ("Birch_A", 20, 16, 1.1), ("V_Tuft_B", 8, -30, 1.2), ("V_Fern_B", -10, 28, 1.2)], [("V_Fern_B", 14, -8, 1.3), ("Bush_A", -26, 18, 1.1), ("V_Tuft_B", 28, 28, 1.2)]],
    "d": [[("V_Pampas_A", -26, -16, 1.3), ("V_Pampas_B", 8, 22, 1.2), ("V_Tuft_C", 26, -22, 1.2), ("V_Pampas_A", 32, 8, 1.1)], [("V_Pampas_B", -20, 14, 1.3), ("바위", 22, -10, 1.5), ("V_Pampas_A", 0, -30, 1.2)], [("Oak_A", -8, 6, 1.1), ("V_Pampas_B", 24, 24, 1.2), ("V_Pampas_A", -30, -26, 1.2), ("V_Stubble", 20, -20, 1.3)], [("V_Pampas_A", 16, -4, 1.3), ("V_Tuft_C", -22, -24, 1.2), ("V_Pampas_B", -14, 28, 1.2)]],
    "D": [[("Oak_A", -14, -8, 1.4), ("Oak_B", 26, 20, 1.1), ("V_Pampas_A", 18, -26, 1.3), ("V_Pampas_B", -28, 24, 1.3), ("Bush_B", 0, 32, 1.1)], [("Oak_B", 6, 0, 1.3), ("V_Pampas_A", -26, -20, 1.3), ("V_Pampas_B", 30, -26, 1.2), ("바위", -20, 26, 1.6)]],
    "x": [[("Z_Bush", -20, 12, 1.4), ("바위", 24, -18, 1.6)], [("Z_Bush", 16, -20, 1.3), ("V_Stubble", -24, 18, 1.3), ("V_Stubble", 26, 26, 1.2)], [("바위", -8, 6, 1.9), ("Z_Bush", 28, 22, 1.2)], [("V_Stubble", 6, -12, 1.3)]],
    "X": [[("Oak_B", -14, -10, 1.1), ("V_Pampas_A", 18, 14, 1.3), ("V_Pampas_B", 30, -24, 1.2), ("Z_Bush", -28, 26, 1.4)], [("바위", 10, 4, 2.2), ("V_Pampas_B", -26, -14, 1.3), ("Z_Bush", 28, 28, 1.3), ("Bush_B", -14, 28, 1.1)]],
    "a": [[("D_Bush_Burnt", -22, 10, 1.6), ("D_Grass_A", 16, -20, 1.8), ("바위", 26, 22, 1.5)], [("D_Grass_B", -16, -22, 1.8), ("D_Bush_Ash", 20, 12, 1.6), ("D_Grass_A", 32, -28, 1.6)], [("Log_A", 6, 8, 1.6), ("D_Bush_Burnt", -26, -16, 1.6), ("D_Grass_B", 28, 26, 1.6)]],
    "A": [[("Birch_A", -20, -14, 1.1), ("Log_A", 14, 18, 1.8), ("D_Bush_Ash", 28, -20, 1.7), ("D_Grass_A", -28, 26, 1.8), ("D_Bush_Burnt", 0, -34, 1.7)], [("Oak_B", 8, -6, 1.1), ("D_Bush_Burnt", -24, 18, 1.8), ("바위", 26, 26, 1.9), ("D_Grass_B", -20, -28, 1.8)]],
    "w": [[("Y_Bush_A", -22, 14, 1.4), ("V_Tuft_B", 14, -18, 1.4), ("Y_Reed_A", 28, 24, 1.3)], [("Y_Reed_B", -12, -20, 1.4), ("Y_Bush_B", 22, 10, 1.3), ("V_Tuft_B", -28, 28, 1.3)], [("Y_Bush_C", 10, 4, 1.4), ("바위", -24, -16, 1.6), ("Y_Reed_A", 24, -28, 1.3)]],
    "W": [[("Y_Cyp_A", -18, -12, 1.1), ("Y_Cyp_C", 20, 18, 1), ("Y_Bush_A", 26, -22, 1.4), ("Y_Reed_A", -28, 26, 1.3)], [("Y_Cyp_B", 8, 2, 1.15), ("Y_Bush_B", -26, 16, 1.4), ("Y_Dead_A", -22, -26, 1.1), ("V_Tuft_B", 30, 28, 1.4)]],
    "g": [[("Y_Reed_A", -18, 12, 1.4), ("Y_Log_A", 20, -14, 1.4)], [("Y_Dead_B", 10, 8, 1), ("Y_Reed_B", -26, -20, 1.4)], [("Y_Reed_A", 26, 22, 1.4), ("바위", -14, -10, 1.3)], []],
}
WOOD = ("Snow_", "Birch", "Pine", "Oak", "Giant", "Y_Cyp", "Y_Dead")


def dress(P, S, G, bad):
    import canyon_town as T
    e = lambda x, z: (int((x - X0) // E), int((z - Z0) // E))                                # noqa: E731
    ups = [(u[1] + X0 - 9, u[2] + X0 + 9, u[3] + Z0 - 9, u[4] + Z0 + 9) for u in G.ups] + [(u[1] + X0 - 6, u[2] + X0 + 6, u[3] + Z0 - 6, u[4] + Z0 + 6) for u in G.decks]
    held = [(x, z) for _, x, z, *_ in L.THINGS]

    def free(x, z, r, flat=1.0, road=True):
        i, j = e(x, z)
        k = math.ceil(r / E)
        if not (k <= i < NX * 2 - k and k <= j < NZ * 2 - k):
            return None
        q = (slice(i - k, i + k + 1), slice(j - k, j + k + 1))
        if not S.m[q].all() or fat_r[q].any() or np.ptp(S.y[q]) > flat or (S.kind[q] == 5 if road else S.kind[i:i + 1, j:j + 1] == 5).any() or any(b[0] - r < x < b[1] + r and b[2] - r < z < b[3] + r for b in ups):
            return None
        return S.at(x, z)
    fat_r = G.r.repeat(2, 0).repeat(2, 1)

    def put(n, x, y, z, yaw, s):
        if n[0] == "Z":
            P.push(x, y, z)
            T.jars(P, (n, 0, 0, yaw, s))
            return P.pop()
        P.kit(n, x, round(y, 3), z, yaw, round(s, 3))
        P.kits[-1] += [False, P.group]
    P.zone, count = "나무", 0
    for i, j, half in [(i, j, h) for h in (0, 1) for i in range(80) for j in range(100)]:       # 둘째 바퀴는 반 칸 비켜 풀과 바위만: 무리 사이가 비지 않게
        for _ in (0,):
            cx, cz = X0 + i * 100 + 50 + half * 50, Z0 + j * 100 + 50 + half * 50
            k = next((g[0] for g in reversed(L.GREEN) if g[1] <= cx < g[2] and g[3] <= cz < g[4]), ".")
            if k == ".":
                continue
            v = (i * 5 + j * 3 + i // 3 + half * 3) % 8
            for m, (n, a, b, s) in enumerate(CLUMP[k][(i * 2 + j + j // 4 + half) % len(CLUMP[k])]):
                for _ in range(v & 3):
                    a, b = -b, a
                x, z = cx + (-a if v & 4 else a), cz + b
                tree = n.startswith(WOOD)
                if half and tree:
                    continue
                y = free(x, z, 12 if tree or n == "바위" else 5)
                if y is None or any(abs(x - p) < 34 and abs(z - q) < 34 for p, q in held):
                    continue
                count += 1
                P.group = "나무" if tree else "풀숲"
                yaw = (i * 67 + j * 41 + m * 83) % 360
                s *= (.94, 1.06, 1.0, 1.12)[(i + j * 3 + m) % 4]
                if n != "바위":
                    put(n, x, y - (.4 if tree else .1), z, yaw, s)
                    continue
                for w, (x0, x1, z0, z1, h, cap) in enumerate(PD.BOULDER[(i + j + m) % 4]):
                    r = (x + x0 * s, x + x1 * s, z + z0 * s, z + z1 * s)
                    P.box("들 바위", r[0], r[1], y - 3, y + h * s - (.9 if cap else 0), r[2], r[3], ("rk0", "rk1", "rk3", "rk2")[(i + w) % 4], "Slate")
                    if cap:
                        P.box("들 바위 풀", r[0] - .3, r[1] + .3, y + h * s - .9, y + h * s, r[2] - .3, r[3] + .3, ("moss", "mossL", "mossD")[(j + w) % 3], "Grass")
    P.zone, P.group, lamps = "길가", "등불", 0
    for n, w, pts in L.ROADS:                                                                # 길 등불: 걸어서 여덟 걸음 참마다, 길 양쪽 번갈아
        gone, side = 60, 1
        for (x, z, u), (s, t, v) in zip(pts, pts[1:]):
            l = math.dist((x, z), (s, t))
            while gone < l:
                p, q = x + (s - x) * gone / l, z + (t - z) * gone / l
                o = side * (w / 2 + 4)
                p, q = (p, q + o) if z == t else (p + o, q)
                y = free(p, q, 1, 3, False) if u == v else None
                if y is not None and not any(abs(p - a) < 12 and abs(q - b) < 12 for a, b in held):
                    put(L.LAMP[AREAS[G.a[int((p - X0) // CELL), int((q - Z0) // CELL)]]], p, y - .2, q, (90 if side > 0 else -90) if z != t else (0 if side > 0 else 180), 1)
                    held.append((p, q))
                    lamps, side = lamps + 1, -side
                gone += 170 if y is not None else 20
            gone -= l
    P.group = "물건"
    for n, x, z, yaw, s in L.THINGS:
        y = S.at(x, z)
        if y is None:
            bad.append("바다 위 물건 %s (%d, %d)" % (n, x, z))
            continue
        put(n, x, y, z, yaw, s)
    print("  나무·풀 %d · 등불 %d" % (count, lamps))


def main():
    G = raster()
    i4 = AREAS.index("눈녹이")
    B.C.update(GB.LOOK["평원"][3])
    for n, (c, _) in TONE.items():
        c = {**GB.LOOK["평원"][3], **c}
        B.C.update({"%s@%s" % (k, n): v for k, v in {**c, "mudD": c["dirtD"], "mud": c["dirt"]}.items()})
    P = B.Parts()
    raw = P.put

    def put(name, size, at, color, mat="Basalt", **kw):                                     # 색 이름을 그 자리 구역 빛으로 갈아입힌다
        if name == "턱 풀":                                                                   # 오름 위 덮개는 길 빛
            color, mat = "roadD", "Limestone"
        if len(P.frames) == 1:
            x, z = at[0], at[2]
            i, j = min(NX - 1, max(0, int((x - X0) // CELL))), min(NZ - 1, max(0, int((z - Z0) // CELL)))
            n = AREAS[G.a[i, j]]
            if G.a[i, j] == i4 and (i // 4 * 3 + j // 3 * 5 + (i + j) // 7) % 5 < (3 if z < -1900 else 1):
                n = "눈"                                                                      # 녹다 만 눈: 북쪽일수록 많다
            if "%s@%s" % (color, n) in B.C:
                color, mat = "%s@%s" % (color, n), TONE[n][1].get(mat, mat)
        for ax in (0, 2):                                                                    # 로블록스 부품은 한 변 2,048 까지: 넘으면 나눈다
            if size[ax] > 2000:
                for s in (-.25, .25):
                    q, z_ = list(at), list(size)
                    q[ax], z_[ax] = at[ax] + size[ax] * s, size[ax] / 2
                    put(name, z_, q, color, mat, **kw)
                return
        return raw(name, size, at, color, mat, **kw)
    P.put = put
    W = lambda b: (X0 + b[0], X0 + b[1], Z0 + b[2], Z0 + b[3])                               # noqa: E731
    land = SimpleNamespace(X0=X0, X1=X0 + NX * CELL, Z0=Z0, Z1=Z0 + NZ * CELL, HOLE=(X0, X0, Z0, Z0), ROCK=[], WATER=[], PATHS=G.paths, ins=MB.M.ins, steps=MB.M.steps)
    G.D = dict(ups=G.ups, decks=G.decks, ground=[], at=(X0, Z0))
    G.flat, G.W, G.Land, G.X, G.Z = (), W, land, lambda p: X0 + p, lambda q: Z0 + q
    MB.M = land
    for k in ("X0", "X1", "Z0", "Z1"):
        setattr(MB.Same, k, getattr(land, k))
    MB.Same.AT = (0, 0)
    n = MB.N.F
    road, val = np.zeros((NX * n, NZ * n), bool), np.full((NX * n, NZ * n), np.nan)
    for _, w, pts in G.paths:
        for x, z, y in land.steps(pts, 3):
            q = (slice(round((x - w / 2 - X0) / E), round((x + w / 2 - X0) / E)), slice(round((z - w / 2 - Z0) / E), round((z + w / 2 - Z0) / E)))
            road[q], val[q] = True, y
    MB.grids = lambda: (G.m, G.y, np.zeros((NX, NZ), int), road, val)
    GB.Green.SAME = .4
    wide = lambda table, k: [(round(l * k), [(p * k, q * k, *r) for p, q, *r in row]) for l, row in table]              # 넓은 들이라 벼랑 바위도 넓은 것으로  # noqa: E731
    GB.BACK, GB.FRONT, GB.STEPS, MB.LIPS = wide(GB.BACK, 1.8), wide(GB.FRONT, 1.7), wide(GB.STEPS, 1.8), wide(MB.LIPS, 1.7)
    S = GB.Green(G)
    print("층 %d" % len(S.edges), flush=True)
    P.zone, P.group, bad = "땅", "땅", ["가파름 %s" % (v,) for v in steep(G)]
    S.build(P)
    fat = lambda a: a.repeat(n, 0).repeat(n, 1)                                              # noqa: E731
    k = len(P.rows)
    MB.shore(P, SimpleNamespace(m=S.m | fat(G.r), y=np.where(S.m, S.y, 14.0)))                # 지역이 선 자리도 뭍으로 보고 물가를 두른 뒤, 지역 쪽 것과 밑바위는 뺀다
    mine = near(G.m & ~G.r, 1)
    P.rows[k:] = [r for r in P.rows[k:] if r[1] != "밑바위" and mine[min(NX - 1, int((r[6][0] - X0) // CELL)), min(NZ - 1, int((r[6][2] - Z0) // CELL))]]
    P.group = "밑바위"
    for a, b, c, d, *_ in B.rects(G.m.T.astype(float), G.m.T.astype(int), G.m.T):
        P.box("밑바위", X0 + a * CELL + .05, X0 + b * CELL - .05, MB.BED, -5.5, Z0 + c * CELL + .05, Z0 + d * CELL - .05, "rkW", "Slate")
    GB.ledges(P, S, G)
    P.zone = "길가"
    PD.bridge(P, G, S)
    dress(P, S, G, bad)
    B.unflicker(P.rows, rounds=12)
    spots = [dict(zone="길가", name=a, tag="TeleportSpot", at=[x, (S.at(x, z) or 20) + 3.2, z], yaw=yaw, attributes=dict(SpotName=a, Region="이음 땅")) for a, x, z, yaw in L.SPOTS]
    views = [(a, x, z, S.at(x, z) or 20, c, d, y, True) for a, x, z, c, d, y in L.VIEWS]
    out = os.path.join(HERE, "land_out")
    os.makedirs(out, exist_ok=True)
    for a, v in (("carve", []), ("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models), ("doors", [])):
        with open(os.path.join(out, a + ".json"), "w", encoding="utf-8") as h:
            json.dump(v, h, ensure_ascii=False, separators=(",", ":"))
    c = {}
    for r in P.rows:
        c[r[1]] = c.get(r[1], 0) + 1
    print("부품 %d · 틀 %d" % (len(P.rows), len(P.kits)), dict(sorted(c.items(), key=lambda v: -v[1])[:16]))
    bad += ["반짝임 %s ↔ %s %s" % (P.rows[a][1], P.rows[b][1], P.rows[a][6][:3]) for a, b, *_ in B.flicker(P.rows)]
    soft = ("땅", "땅 밑", "층 돌", "이끼", "땅 자락", "턱 돌", "물가 바위", "물가 이끼", "밑바위", "턱 바위", "턱 풀", "다리 판")
    lo, hi, _ = B.world_boxes([r for r in P.rows if r[8] and r[1] not in soft])
    for a, w, pts in G.paths:
        bad += ["길 %s %s" % (a, v) for v in CB.walk_check(lo, hi, [(x, z, S.at(x, z)) for x, z, _ in land.steps(pts, 4)], lambda x, z: S.at(x, z) if S.at(x, z) is not None else -99) if not ("단차" in str(v) and abs(float(str(v).split()[-1])) < 1.9)]
    for b in bad if "전부" in sys.argv else bad[:30]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "그림" in sys.argv:
        draw(raster())
        sys.exit()
    sys.exit(1 if main() else 0)
