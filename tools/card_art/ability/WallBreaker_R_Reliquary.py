# -*- coding: utf-8 -*-
"""성유물 — 벽돌 한 조각을 모신 집 모양 성유물함. 창살 너머로 그 조각이 보인다"""
from workshop import *


def build():
    look(el=11, az=-26, side=0.68, fill=0.94)
    br, br2 = brass("Br", 0.80, axis=(0.1, 0.2, 1), crease=False), brass("B2", 0.42, axis=(0.1, 0.2, 1))
    rf = mat("Rf", 0.34, 0.4, 0.5, axis=(1, 0, 0), sep=0.85)
    ink, gem = black("In"), mat("Gem", 0.98, 0.2, hatch=False, glow=0.7, line=0.8)
    W, D, H, z0 = 1.35, 0.68, 1.02, 0.42
    # 몸통(앞에 큰 창)
    def body(P):
        d = box(P, A(W, D, H / 2), 0.02, at=(0, 0, z0 + H / 2))
        x, y, z = P.T
        w = np.maximum(np.abs(x) - 0.72, np.abs(z - z0 - H / 2) - 0.34)
        return np.maximum(d, -np.maximum(w, y + D - 0.42))
    sdf("Bd", body, A(-1.45, -0.8, 0.35), A(1.45, 0.8, 1.55), 0.016, br)
    board("In", (1.44, 0.02, 0.68), ink, at=(0, -D + 0.40, z0 + H / 2), grain=0)
    M = rot((0, 1, 0), -6)
    o = A(0.0, -D + 0.20, z0 + 0.40)
    brick("Rl", o, (0.94, 0.28, 0.40), mat("Rl", 1.0, 0.9, axis=(0.3, 1, 0.4), sep=1.2, crease=False), 14, R=M, chip=0.10, r=0.012)
    for x in (-0.22, 0.22):                        # 벽돌을 묶은 붉은 끈 두 줄
        tube("Rt%g" % x, np.array([o + M @ A(x, y, z) for y, z in ((-0.155, -0.20), (-0.155, 0), (-0.155, 0.21), (0, 0.215))]), 0.032, red("Rt%g" % x), n=8)
    for x in (-0.60, 0.0, 0.60):
        tube("Gr%g" % x, np.array([(x, -D - 0.01, z0 + 0.16), (x, -D - 0.01, z0 + H - 0.16)]), 0.026, br, n=10)
    for q in (((-0.76, 0.14), (0.76, 0.14)), ((0.76, 0.14), (0.76, 0.88)), ((0.76, 0.88), (-0.76, 0.88)), ((-0.76, 0.88), (-0.76, 0.14))):
        a, b = (A(p[0], -D - 0.015, z0 + p[1]) for p in q)
        tube("Fm%g%g" % (q[0][0], q[0][1]), np.array([a, (a + b) / 2, b]), 0.045, br2, n=10)
    for x in (-1.06, 1.06):                        # 양옆 보석
        for z in (0.24, 0.52, 0.80):
            ball("Gm%g%g" % (x, z), (x, -D - 0.01, z0 + z), 0.082, gem, 14, sq=(1, 0.6, 1))
    # 지붕: 앞뒤 비탈, 비늘 기와, 용마루의 구슬
    zr, hr = z0 + H, 0.86
    for s in (-1, 1):
        sl = unit(A(0, -s * (D + 0.12), -hr))
        nrm = unit(np.cross(A(1, 0, 0), sl)) * (1 if s > 0 else 1)
        top = A(0, 0, zr + hr)
        L = np.hypot(D + 0.12, hr)
        cutout("Rs%d" % s, [(-W - 0.10, 0), (W + 0.10, 0), (W + 0.10, L), (-W - 0.10, L)], 0.035, br, np.stack([A(1, 0, 0), sl, np.cross(A(1, 0, 0), sl)], 1), top, r=0.01)
        if s > 0:
            N = np.cross(A(1, 0, 0), sl)
            N = N if N[1] < 0 else -N
            for j in range(5):
                n = 12
                for i in range(n + (j % 2)):
                    x = -W + 2 * W * (i + (0.5 if j % 2 == 0 else 0)) / n
                    c = top + sl * (L * (j + 0.55) / 5) + N * (0.055 + 0.012 * (j % 2)) + A(x, 0, 0)
                    p = np.vstack([[(-0.105, -0.10), (0.105, -0.10)], oval((0, 0.02), 0.105, 0.11, 12, 0, 180)])
                    cutout("Sc%d_%d" % (j, i), p, 0.016, rf, np.stack([A(1, 0, 0), sl, np.cross(A(1, 0, 0), sl)], 1), c, r=0.005, vox=0.012)
    for x in (-W - 0.02, W + 0.02):                # 박공벽
        cutout("Gb%g" % x, [(-D - 0.02, 0), (D + 0.02, 0), (0, hr - 0.03)], 0.04, br, np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1), (x, 0, zr), r=0.01)
    X = toward(A(1, 0, 0), A(0, 0, 1))
    lathe("Rg", [(0.001, -W - 0.16), (0.07, -W - 0.14), (0.07, W + 0.14), (0.001, W + 0.16)], br2, n=24, at=(0, 0, zr + hr + 0.04), R=X)
    for i in range(5):
        ball("Rb%d" % i, (-W + 2 * W * i / 4, 0, zr + hr + 0.17), 0.105 if i != 2 else 0.15, br, 16)
    board("Bs", (2 * W + 0.34, 2 * D + 0.34, 0.14), br2, at=(0, 0, 0.35), grain=0, r=0.03)
    for i, (x, y) in enumerate(((-1.3, -0.68), (1.3, -0.68), (-1.3, 0.68), (1.3, 0.68))):
        ball("Ft%d" % i, (x, y, 0.15), 0.155, br, 18)
