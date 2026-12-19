# -*- coding: utf-8 -*-
"""섬광 — 절벽 위 등대가 쏘는 두 줄기 빛(밤하늘 빗금을 빛이 가른다)"""
import numpy as np
from carve import cells, sdf
from gear import A, black, px, ragged, shot, sky, stroke
from lib import OPT, RH, RW, ball, fbm3, lathe, mat, mesh, noise3, sstep, tube, unit


def build():
    OPT.update(el=3, az=0, lens=80, sep=11.5, ground=False, gamma=1.1, sky=0.7, amb=0.45, sun=3.0, zj=0.03, violet=True, crease=0.12,
               frame=[(-2.05, 0, -1.33), (2.05, 0, 1.55)])
    white = mat("White", 0.92, 0.8, hd=True, sep=0.95)
    band = mat("Band", 0.26, 0.7, hd=True, sep=0.9)
    iron = mat("Iron", 0.28, 0.4, 0.6, hd=True, sep=0.8)
    stone = mat("Rock", 0.58, 0.95, axis=unit([0.25, 0.5, 1]), sep=1.0)
    lamp = mat("Lamp", 1.0, 1.0, hatch=False, glow=2.0, line=0.7)
    ink = black("Ink", 0.6)

    # 탑: 아래로 갈수록 부드럽게 벌어지는 몸, 띠 다섯
    rr = lambda z: 0.225 + 0.145 * np.clip((0.78 - z) / 1.30, 0, 1) ** 1.35
    zs = np.linspace(-0.55, 0.78, 6)
    for k in range(5):
        z = np.linspace(zs[k], zs[k + 1], 30)
        lathe("Tower%d" % k, np.stack([rr(z), z], -1), white if k % 2 == 0 else band, n=110)
    for k, (z, a) in enumerate(((0.10, -75), (0.50, -102), (-0.30, -96))):                        # 작은 창
        g = np.radians(a)
        d = A(np.cos(g), np.sin(g), 0)
        s = A(-d[1], d[0], 0)
        w, h = 0.040, 0.085
        e = np.linspace(0, np.pi, 12)
        pts = [d * (rr(z + y) + 0.008) + s * w * x + A(0, 0, z + y) for x, y in [(-1, -h), (1, -h)] + [(np.cos(q), h * 0.4 + w * np.sin(q)) for q in e]]
        mesh("Win%d" % k, pts, [tuple(range(len(pts)))], ink, smooth=False)
    # 발코니(까치발 받친 판 + 난간), 등실, 지붕
    lathe("Corbel", [(0.225, 0.74), (0.25, 0.78), (0.33, 0.85), (0.355, 0.86), (0.36, 0.90), (0.34, 0.915), (0.10, 0.915)], iron, n=90)
    for z in (0.99, 1.07):
        a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
        tube("Rail%g" % z, np.stack([0.335 * np.cos(a), 0.335 * np.sin(a), z + 0 * a], -1), 0.010, iron, closed=True, n=8)
    for k in range(14):
        a = 2 * np.pi * (k + 0.5) / 14
        tube("Post%d" % k, np.array([(0.335 * np.cos(a), 0.335 * np.sin(a), q) for q in (0.91, 1.0, 1.075)]), 0.010, iron, n=6)
    lathe("Base", [(0.17, 0.91), (0.175, 0.98), (0.165, 0.985), (0.1, 0.985)], iron, n=60)
    lathe("Glass", [(0.14, 0.985), (0.145, 1.10), (0.14, 1.215)], lamp, n=60)
    for k in range(8):
        a = 2 * np.pi * (k + 0.5) / 8
        tube("Mull%d" % k, np.array([(0.152 * np.cos(a), 0.152 * np.sin(a), q) for q in (0.98, 1.1, 1.22)]), 0.010, iron, n=6)
    lathe("Roof", [(0.10, 1.21), (0.20, 1.205), (0.205, 1.225), (0.185, 1.25), (0.13, 1.33), (0.05, 1.385), (0.03, 1.40), (0.02, 1.42)], iron, n=70)
    ball("Knob", (0, 0, 1.435), 0.032, iron, 14)
    tube("Rod", np.array([(0, 0, 1.45), (0, 0, 1.50), (0, 0, 1.55)]), [0.010, 0.008, 0.003], iron, n=6)

    # 절벽: 왼쪽은 깎아지르고 오른쪽은 층지어 내려가는 바위
    def f(P):
        x, y, z = P.T
        topz = -0.50 - 0.16 * sstep(0.42, 0.75, x) - 0.20 * sstep(0.85, 1.05, x) - 0.22 * sstep(1.18, 1.35, x) - 0.05 * sstep(-0.4, -0.75, x)
        topz = topz + 0.035 * noise3(P * A(3, 3, 0), 1, 7)
        xl = -0.80 - 0.10 * sstep(-0.6, -1.2, z) + 0.10 * noise3(P * A(0, 2.5, 3.5), 1, 4)
        xr = 1.52 + 0.10 * noise3(P * A(0, 2.5, 3.5), 1, 5)
        d = np.maximum(z - topz, np.maximum(xl - x, x - xr))
        d = np.maximum(d, np.abs(y) - 0.62 - 0.25 * noise3(P * A(2.2, 0, 1.0), 1, 6))
        bot = -1.16 + 0.13 * noise3(P * A(2.5, 1, 0), 1, 9) + 0.20 * np.abs(x - 0.35) ** 2 * 0.25
        return np.maximum(d, bot - z) * 0.8

    def crag(V):
        d1, dd, i = cells(V * A(1, 1, 0.62) + 0.06 * noise3(V * 3, 1, 2)[:, None], 3.6, 5)       # 모난 바위 켜와 그 사이 골
        q = cells(V * A(0.7, 0.7, 1.6), 7.5, 8)
        return 0.085 * (i - 0.4) + 0.065 * (1 - sstep(0.0, 0.16, dd)) + 0.022 * (q[2] - 0.5) + 0.02 * (1 - sstep(0, 0.12, q[1])) + 0.008 * fbm3(V, 6, 3, 2)
    sdf("Cliff", f, A(-1.15, -1.1, -1.50), A(1.80, 1.1, -0.35), 0.0125, stone, disp=crag)
    f = shot()

    c = px(A(0, 0, 1.10))[0]
    y, x = np.mgrid[0:RH, 0:RW].astype(np.float64)
    dx, dy = x - c[0], c[1] - y
    r = np.hypot(dx, dy)
    th = np.degrees(np.arctan2(dy, dx))
    B, Vi, light = np.zeros((RH, RW)), np.zeros((RH, RW)), np.zeros((RH, RW), bool)
    for a0, hw in ((9.0, 8.5), (188.0, 9.5)):
        w = np.abs((th - a0 + 180) % 360 - 180)
        light |= w < hw
        for s in (-1, 1):                                                               # 빛줄기 가장자리와 속의 가는 살
            g = np.radians(a0 + s * hw)
            d = A(np.cos(g), -np.sin(g))
            stroke(B, [c + d * 60, c + d * 400, c + d * 690], [5, 5, 1])
        for s, i, o in ((-0.55, 150, 520), (-0.2, 110, 640), (0.2, 130, 560), (0.55, 170, 610), (0.0, 320, 690), (-0.38, 330, 600), (0.4, 300, 500)):
            g = np.radians(a0 + s * hw)
            d = A(np.cos(g), -np.sin(g))
            stroke(Vi, [c + d * i, c + d * (i + o) / 2, c + d * o], [1, 4.5, 0.8])
    glow = r < 92
    wb = noise3(np.stack([x / 300, y / 300, 0 * x], -1), 1, 4)
    dark = (0.40 + 0.22 * sstep(0.2, 0.75, np.abs(dx) / RW * 2 + 0.2 * wb)) * ragged(5, (0.5, 0.36), (0.49, 0.345), 2.8)
    S = sky(dark * sstep(92, 190, r + 20 * wb), 12.5, 4) * ~light * ~glow
    near = f["ob"] > 0
    halo = near.copy()
    for a_, b_ in ((8, 0), (-8, 0), (0, 8), (0, -8), (6, 6), (-6, 6), (6, -6), (-6, -6)):
        halo |= np.roll(np.roll(near, a_, 0), b_, 1)
    # 등 둘레의 짧은 빛살
    for k in range(28):
        a = k * 360 / 28 + 4
        if min(abs((a - q + 180) % 360 - 180) for q in (9, 188)) < 13 or 235 < a < 305:
            continue
        d = A(np.cos(np.radians(a)), -np.sin(np.radians(a)))
        stroke(B, [c + d * 98, c + d * 125, c + d * (150 if k % 2 else 178)], [5, 5, 1])
    # 바다: 절벽 밑 잔물결 몇 줄
    for p, w in (([(-1.72, -0.92), (-1.45, -0.89), (-1.2, -0.93), (-0.98, -0.90)], 6), ([(-1.55, -1.06), (-1.3, -1.03), (-1.0, -1.07)], 5), ([(1.62, -1.05), (1.76, -1.02), (1.92, -1.06)], 5),
                 ([(-1.85, -1.17), (-1.5, -1.14), (-1.15, -1.18), (-0.85, -1.15)], 5), ([(1.45, -1.18), (1.7, -1.15), (1.9, -1.18)], 5)):
        stroke(B, px(np.array([(a, 0, b) for a, b in p])), [1, w, w * 0.7, w, 1])
    f["black"] = np.maximum(S * ~halo, np.maximum(B, Vi) * ~halo).astype(np.float64)
    f["accent"] = Vi * ~halo * (B == 0)
    return f
