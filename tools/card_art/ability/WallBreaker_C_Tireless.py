# -*- coding: utf-8 -*-
"""최선의 교본 — 벽을 허무는 순서를 그린 도면 두루마리, 누름돌과 연필"""
from workshop import *


def build():
    look(el=42, az=-8, side=0.68, fill=0.94)
    pp = mat("Pp", 0.97, 0.9, hd=True, sep=1.35, crease=False)
    oak, br, st = wood("Oak", 0.48, axis=(1, 0.2, 0.3)), brass("Br", 0.75), stone("St", 0.7)
    W, H = 3.3, 2.1
    M = rot((0, 0, 1), 5)
    # 양 끝이 말린 도면
    s = np.linspace(-1, 1, 220)
    flat = 1.28
    r = 0.17

    def sec(u):
        x = np.abs(u) * (flat + 1.75)
        if x < flat:
            return A(np.sign(u) * x, 0.012)
        g = (x - flat) / r
        q = r * (1 - 0.035 * g / 1.0 * 0.5)
        return A(np.sign(u) * (flat + q * np.sin(g)), 0.012 + r - q * np.cos(g))
    C = np.array([sec(u) for u in s])
    v = np.linspace(-H / 2, H / 2, 40)[:, None]
    P = np.stack([C[None, :, 0] + 0 * v, v + 0 * C[None, :, 0], C[None, :, 1] + 0 * v], -1)
    grid("Pp", P @ M.T, pp, hd="v", solid=0.012)
    L = lambda x, y, z=0.02: M @ A(x, y, z)
    # 삼각자, 연필, 누름돌
    T = M @ rot((0, 0, 1), -10)
    cutout("Sq", [(-0.62, 0), (0.62, 0), (-0.62, 0.86)], 0.025, oak, T, L(0.62, -1.36, 0.06), r=0.01, holes=([(-0.44, 0.16), (0.12, 0.16), (-0.44, 0.55)],))
    d = unit(M @ A(0.75, 0.60, 0.06))
    p = L(-0.30, -1.10, 0.085)
    tube("Pc", np.array([p, p + d * 1.15]), 0.070, red("Pc", hd=False, axis=d), n=6)
    tube("Pt", np.array([p - d * 0.20, p]), [0.008, 0.070], wood("Pt", 0.95), n=12)
    tube("Pe", np.array([p + d * 1.15, p + d * 1.25]), 0.072, br, n=12)
    shard("Wt", L(-1.02, 0.72, 0.14), 0.27, st, 8, sq=(1, 1, 0.7))

    def over(O):
        # 도면: 벽돌 벽과 한가운데의 표적 동그라미, 치는 쪽 화살표
        x0, x1, y0, h = -1.02, 0.42, -0.62, 0.235
        ln = lambda a, b, w=6: pen(O, [L(*a), L((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), L(*b)], (w, w), 10)
        for j in range(6):
            ln((x0, y0 + h * j), (x1, y0 + h * j), 7 if j in (0, 5) else 5)
        for j in range(5):
            for i in range(5):
                x = x0 + (x1 - x0) * ((i + (0.5 if j % 2 else 0)) / 4)
                if x <= x1 + 1e-6:
                    ln((x, y0 + h * j), (x, y0 + h * (j + 1)), 5)
        c = (-0.30, -0.03)
        t = np.linspace(0, 2 * np.pi, 50)
        for r_, w in ((0.34, 11), (0.13, 9)):
            stroke(O, px(np.array([L(c[0] + r_ * np.cos(a), c[1] + r_ * np.sin(a)) for a in t])), (w, w))
        a, b = L(1.12, 0.42), L(0.30, 0.10)
        pen(O, [a, (a + b) / 2 + A(0, 0.06, 0), b], (10, 10), 20)
        head(O, (a + b) / 2 + A(0, 0.06, 0), b, 34, 11)
        for i in range(3):
            ln((0.62, 0.74 - 0.13 * i), (1.12 - 0.12 * (i == 2), 0.74 - 0.13 * i), 5)
    f = marks(lambda B: None, None)
    O = np.zeros((1080, 1434))
    over(O)
    f["black"] = np.maximum(f["black"], O * (f["ob"] == __import__("bpy").data.objects["Pp"].pass_index))    # 도면 위에만
    return f
