# -*- coding: utf-8 -*-
"""약초학 — 눌러 말린 풀을 붙인 펼친 표본책(글자 없음)"""
import numpy as np
from bloom import flower, sheet
from lib import ball, grid, mat, spline, tube
from props import A, look, red, strip, paper


def build():
    look(el=40, az=-8, side=0.69, fill=0.88)
    pg = paper("Page", 0.96, axis=(0.1, 1, 0), sep=1.25)
    ed = mat("Edge", 0.80, 0.9, axis=(0, 0, 1), sep=0.55)
    cv = mat("Cover", 0.24, 0.6, axis=(0, 1, 0.1), sep=0.9)
    lf = mat("Leaf", 0.30, 0.8, hd=True, sep=0.8, crease=False)
    lt = mat("Leaf2", 0.62, 0.8, hd=True, sep=0.85, crease=False)
    pt = mat("Pet", 0.97, 0.8, hd=True, sep=1.0, crease=False)
    tp = mat("Tape", 0.92, 0.9, axis=(1, 0, 0), sep=1.0)
    W, D = 2.05, 1.42
    f = lambda x: 0.30 + 0.30 * np.exp(-((np.abs(x) - 0.55) / 0.55) ** 2) - 0.34 * np.exp(-(x / 0.16) ** 2) - 0.10 * (np.abs(x) / W) ** 3       # 펼친 책장의 부푼 꼴
    x = np.linspace(-W, W, 180)
    y = np.linspace(-D, D, 30)
    X, Y = np.meshgrid(x, y)
    grid("Page", np.stack([X, Y, f(X)], -1), pg)
    for s in (-1, 1):                              # 책장 단면
        z = np.linspace(0.06, 1, 10)[:, None]
        grid("Fr%d" % s, np.stack([x + 0 * z, 0 * x + s * -D + 0 * z, np.maximum(f(x), 0.05) * z], -1)[:, ::s], ed)
        yy = np.linspace(-D, D, 30)
        grid("Sd%d" % s, np.stack([0 * yy + s * W + 0 * z, yy + 0 * z, 0 * yy + f(W) * z], -1), ed)
    k = W + 0.12
    grid("Cover", np.stack([*np.meshgrid(np.linspace(-k, k, 40), np.linspace(-D - 0.12, D + 0.12, 10)), np.full((10, 40), 0.045)], -1), cv, solid=0.045)
    on = lambda x_, y_, h=0.03: A(x_, y_, f(x_) + h)
    # 왼쪽: 깃꼴잎 풀과 꽃 한 송이
    c = spline([on(-1.20, -1.05), on(-1.12, -0.4), on(-1.02, 0.25), on(-1.10, 0.80)], 60)
    tube("St", c, np.linspace(0.035, 0.018, 60), lf, n=8)
    tube("Rt", spline([on(-1.20, -1.05), on(-1.30, -1.18), on(-1.42, -1.22)], 8), 0.016, lf, n=6)
    tube("Rt2", spline([on(-1.20, -1.05), on(-1.16, -1.20), on(-1.05, -1.26)], 8), 0.016, lf, n=6)
    for i in range(6):
        p = c[6 + i * 8]
        for s in (-1, 1):
            L = 0.52 - 0.035 * i
            q = [p, on(p[0] + s * L * 0.5, p[1] + 0.16), on(p[0] + s * L, p[1] + 0.22)]
            sheet("Lf%d%d" % (i, s), q, (0, 0, 1), [0.01, 0.105, 0.09, 0.006], lf if i % 2 else lt, vein=36, ridge=0.012, ns=34, nt=17, seed=i)
    flower("Fl", c[-1] + A(0, 0.02, 0.03), A(0, 0, 1), 9, [(0.05, 0), (0.18, 0.02), (0.34, 0.01)], [0.03, 0.065, 0.075, 0.02], pt, jit=0.4, ns=24, nt=11)
    ball("Fc", c[-1] + A(0, 0.02, 0.05), 0.085, mat("Fc", 0.2, 0.9, axis=(0, 1, 0), sep=0.7), 14)
    # 오른쪽: 은행잎꼴 큰 잎 하나와 고사리순
    b = on(1.05, -0.95)
    a = np.linspace(np.radians(28), np.radians(152), 90)
    t = np.linspace(0.02, 1, 40)[:, None]
    r = 0.95 * t * (1 + 0.05 * np.sin(9 * a) * t - 0.16 * np.exp(-((a - np.pi / 2) / 0.05) ** 2) * t)
    px_, py_ = 1.05 + r * np.cos(a), -0.32 + r * np.sin(a)
    grid("Gk", np.stack([px_, py_, f(px_) + 0.035 + 0.008 * np.cos(40 * a)], -1), lt, hd="v", solid=0.01)
    tube("Gs", spline([b, on(1.12, -0.7), on(1.05, -0.32)], 20), 0.030, lf, n=8)
    for i, (x0, y0, x1, y1) in enumerate(((-1.42, -0.62, -0.86, -0.50), (0.86, -0.70, 1.34, -0.58), (-1.26, 0.50, -0.86, 0.60))):   # 종이 띠로 붙였다
        strip("Tp%d" % i, [on(x0, y0, 0.06), on((x0 + x1) / 2, (y0 + y1) / 2, 0.085), on(x1, y1, 0.06)], (0.1, 1, 0), 0.05, tp, solid=0.01, n=20)
    # 책갈피 끈
    strip("Mk", [A(0.02, D, f(0.02) + 0.02), A(0.03, 0.3, f(0.03) + 0.03), A(0.02, -D + 0.02, f(0.02) + 0.05), A(0.10, -D - 0.18, 0.12), A(0.28, -D - 0.62, 0.03)], (1, 0, 0.1), 0.085, red("Mk"), fork=0.12)
