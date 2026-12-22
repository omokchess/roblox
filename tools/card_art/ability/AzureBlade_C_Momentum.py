# -*- coding: utf-8 -*-
"""기세 — 센 바람을 가득 물고 몸을 뻗은 잉어 깃발(고이노보리). 천으로 만든 것이라 입에 테가 있고 줄에 매였다"""
import numpy as np
from lib import ball, grid, lathe, mat, rot, spline, tube, unit
from props import A, basis, look, marks, pen, red, wood
from gear import px, stroke


def build():
    look(el=4, side=0.73, fill=0.84, ground=False, gamma=1.2)
    cl = mat("Cloth", 0.86, 0.8, hd=True, sep=1.0, crease=False)
    fin = mat("Fin", 0.36, 0.8, hd=True, sep=0.85, crease=False)
    rd = red()
    c = spline([(-1.75, 0, 0.62), (-0.9, 0, 0.75), (0.1, 0, 0.42), (1.0, 0, 0.55), (1.75, 0, 1.02)], 220)
    s = np.linspace(0, 1, 220)
    r = np.interp(s, [0, 0.06, 0.25, 0.5, 0.8, 1.0], [0.50, 0.55, 0.60, 0.50, 0.32, 0.24])
    r = r * (1 + 0.03 * np.sin(s * 34) * s)
    T = unit(np.gradient(c, axis=0))
    N = unit(np.cross(T, A(0, 1, 0)))
    N = N * np.sign(N[:, 2:3])
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    P = c[:, None] + (r[:, None] * np.sin(a))[..., None] * N[:, None] + (0.62 * r[:, None] * np.cos(a))[..., None] * A(0, -1, 0)
    grid("Body", P, cl, cu=True, hd="u", solid=0.012)
    hoopp = c[0] + (r[0] * 1.02 * np.sin(a))[:, None] * N[0] + (0.62 * r[0] * 1.02 * np.cos(a))[:, None] * A(0, -1, 0)
    tube("Mouth", hoopp, 0.055, rd, closed=True, n=12)
    # 꼬리 두 갈래와 지느러미
    def flap(nm, line, wd, m):
        k = spline(line, 60)
        t = unit(np.gradient(k, axis=0))
        n = unit(np.cross(t, A(0, 1, 0)))
        w = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(wd)), wd)
        v = np.linspace(-1, 1, 24)
        Q = k[:, None] + (v[None] * w[:, None])[..., None] * n[:, None]
        Q[..., 1] += 0.07 * np.sin(np.linspace(0, 9, 60))[:, None]
        grid(nm, Q, m, hd="v", solid=0.012)
    e = c[-1]
    flap("Ta", [e - T[-1] * 0.1, e + A(0.35, 0, 0.42), e + A(0.68, 0, 1.0), e + A(0.62, 0, 1.42)], [0.20, 0.26, 0.20, 0.03], fin)
    flap("Tb", [e - T[-1] * 0.1, e + A(0.42, 0, 0.12), e + A(0.90, 0, -0.10), e + A(1.22, 0, -0.42)], [0.20, 0.26, 0.20, 0.03], fin)
    for i, (k, sg, L) in enumerate(((62, 1, 0.72), (78, -1, 0.66), (140, -1, 0.42))):
        b = c[k] + N[k] * sg * r[k] * 0.86 + A(0, -0.12, 0)
        flap("Fn%d" % i, [b, b + A(0.28 * L, -0.05, sg * 0.48 * L), b + A(0.95 * L, -0.05, sg * 0.86 * L)], [0.24 * L / 0.7, 0.22 * L / 0.7, 0.02], fin)
    # 매단 줄과 장대
    for sg in (-1, 1):
        tube("Ln%d" % sg, np.linspace(c[0] + N[0] * sg * r[0], A(-2.42, 0, 0.72), 12), 0.022, wood("S%d" % sg, 0.3, hd=True), n=6)
    tube("Pole", np.linspace(A(-2.48, 0.05, -1.55), A(-2.48, 0.05, 1.95), 20), 0.070, wood("Pole", 0.5, hd=True), n=14)
    ball("Top", A(-2.48, 0.05, 2.02), 0.14, rd, n=16)

    def over(O):
        front = lambda k, v: c[k] + r[k] * np.sin(v) * N[k] + 0.62 * r[k] * np.cos(v) * A(0, -1, 0) - A(0, 0.01, 0)
        for k in range(58, 205, 15):               # 비늘: 엇갈린 반달 줄
            for j, v0 in enumerate(np.linspace(-1.05, 1.05, 5 if (k // 15) % 2 else 4)):
                v = np.linspace(-0.27, 0.27, 14)
                stroke(O, px(np.array([front(int(k + 9 * np.cos(q / 0.27 * 1.45)), v0 + q) for q in v])), [3, 7, 3])
        v = np.linspace(-1.3, 1.3, 30)
        stroke(O, px(np.array([front(int(44 + 6 * np.cos(q)), q) for q in v])), [4, 12, 4])                # 아가미
        q = np.radians(np.linspace(0, 360, 30))
        stroke(O, px(np.array([front(int(24 + 9 * np.cos(z)), 0.42 + 0.26 * np.sin(z)) for z in q])), [10] * 3)
        stroke(O, px(np.array([front(23, 0.40), front(25, 0.44)])), [26, 26])

    def draw(B):
        for q, w in (([(-1.6, 1.75), (-0.6, 1.95), (0.5, 1.72), (1.2, 1.85)], 9), ([(-0.9, 2.2), (0.0, 2.32), (0.8, 2.12)], 6), ([(-1.5, -0.55), (-0.5, -0.45), (0.6, -0.75), (1.5, -0.55)], 9), ([(-0.6, -0.95), (0.3, -1.05), (1.1, -0.95)], 6)):
            pen(B, [(x, 0, z) for x, z in q], (1, w, w, 1))
    return marks(draw, over)
