# -*- coding: utf-8 -*-
"""별걸 다 쓰네 — 서랍마다 깃털·조가비·솔방울·버섯이 삐져나온 약장"""
import numpy as np
from bloom import sheet
from lib import ball, lathe, mat, spline, tube, unit
from props import A, STAND, board, brass, look, red, rot, wood


def build():
    look(el=15, az=-20, side=0.66, fill=0.94)
    oak = wood("Oak", 0.42, axis=(0.1, 0.15, 1))
    fr = wood("Front", 0.62, axis=(0.05, 0.1, 1))
    dk = mat("Dark", 0.02, 1.0, crease=False)
    br = brass("Brass", 0.75, sep=0.75)
    W, H, D = 2.5, 2.7, 0.95
    board("Top", (W + 0.26, D + 0.24, 0.13), oak, at=(0, 0, H + 0.20), seed=1)
    board("Bot", (W + 0.20, D + 0.20, 0.20), oak, at=(0, 0, 0.10), seed=2)
    for s in (-1, 1):
        board("Sd%d" % s, (H, D, 0.10), oak, R=np.stack([A(0, 0, 1), A(0, 1, 0), A(-1, 0, 0)], 1), at=(s * (W / 2 - 0.02), 0, H / 2 + 0.16), seed=3 + s)
    board("Core", (W - 0.1, D - 0.12, H - 0.06), dk, at=(0, 0.06, H / 2 + 0.16))
    FR = np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1)
    OUT = {(0, 2): 0.62, (2, 1): 0.70, (1, 0): 0.58}
    w, h = 0.76, 0.80
    for i in range(3):
        for j in range(3):
            x, z, o = (i - 1) * 0.80, 0.62 + j * 0.87, OUT.get((i, j), 0.0)
            y = -D / 2 - o
            board("Dr%d%d" % (i, j), (w, h, 0.08), fr, R=FR, at=(x, y, z), seed=i * 3 + j)
            if o:
                for s in (-1, 1):
                    board("Ds%d%d%d" % (i, j, s), (o, h * 0.8, 0.05), oak, R=np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1), at=(x + s * (w / 2 - 0.05), y + o / 2, z - 0.04))
                board("Db%d%d" % (i, j), (w - 0.1, o, 0.05), dk, at=(x, y + o / 2, z + 0.16))
            if (i, j) == (1, 1):
                a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
                tube("Tag", A(x, y - 0.09, z - 0.04) + np.stack([0.12 * np.cos(a), 0 * a, 0.12 * np.sin(a)], -1), 0.035, red("Tag"), closed=True, n=10)
            else:
                ball("Kb%d%d" % (i, j), A(x, y - 0.10, z), 0.085, br, 14)
    # 왼쪽 위: 깃털 둘
    fe = mat("Feather", 0.80, 0.8, hd=True, sep=0.8, crease=False)
    qu = mat("Quill", 0.98, 0.7, hatch=False, line=0.5)
    b = A(-0.80, -D / 2 - 0.35, 2.50)
    for i, (dx, L, t) in enumerate(((-0.55, 1.35, 0.72), (0.10, 1.20, 0.42))):
        p = [b, b + A(dx * 0.35, -0.02, L * 0.45), b + A(dx * 0.75, -0.03, L * 0.8), b + A(dx * 1.05, -0.04, L)]
        sheet("Fe%d" % i, p, (0.1, -1, 0), [0.02, 0.10, 0.19, 0.17, 0.01], fe if i else mat("Fe2", 0.30, 0.7, hd=True, sep=0.8, crease=False), vein=38, ridge=0.01, saw=0.10, nsaw=9, seed=i, ns=70)
        c = spline(p, 40)
        tube("Qu%d" % i, c + A(0, -0.03, 0), np.linspace(0.022, 0.006, 40), qu, n=8)
    # 오른쪽 가운데: 부채 조가비와 솔방울
    b = A(0.80, -D / 2 - 0.40, 1.92)
    a = np.linspace(np.radians(12), np.radians(168), 120)
    t = np.linspace(0.02, 1, 40)[:, None]
    from lib import grid
    r = 0.44 * t * (1 + 0.03 * np.cos(14 * a) * t)
    grid("Shell", b + A(-0.16, 0, 0.02) + np.stack([r * np.cos(a), -0.20 * np.sin(np.pi * t ** 0.8) - 0.035 * np.cos(14 * a) * t, r * np.sin(a) * 1.05], -1), mat("Shell", 0.95, 0.7, hd=True, sep=0.95), hd="v", solid=0.03)
    pc = mat("Cone", 0.40, 0.8, axis=(0, 0, 1), sep=0.75)
    c = b + A(0.24, -0.02, 0.10)
    for k in range(8):
        n = 7
        rr = 0.20 * np.sin(np.pi * (0.18 + 0.72 * k / 7)) ** 0.8
        for i in range(n):
            g = 2 * np.pi * (i + 0.5 * (k % 2)) / n
            d = A(np.cos(g), np.sin(g), 0)
            ball("Cn%d_%d" % (k, i), c + d * rr + A(0, 0, 0.075 * k), 0.085, pc, 10, sq=(1, 1, 0.6))
    # 가운데 아래: 버섯과 뿌리
    b = A(0.0, -D / 2 - 0.32, 0.98)
    st = mat("Stem", 0.95, 0.8, axis=(0, 0, 1), sep=1.1)
    for i, (x, h_, r_) in enumerate(((-0.12, 0.30, 0.23), (0.20, 0.20, 0.17))):
        tube("Ms%d" % i, np.linspace(b + A(x, 0, -0.1), b + A(x, 0, h_), 8), 0.065, st, n=14)
        lathe("Mc%d" % i, [(0.02, -0.02), (r_, 0.0), (r_ * 0.96, 0.08), (r_ * 0.6, 0.18), (0.001, 0.22)], mat("Mc%d" % i, 0.5, 0.6, axis=(0, 0, 1), sep=0.85, crease=False), n=50, at=b + A(x, 0, h_))
