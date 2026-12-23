# -*- coding: utf-8 -*-
"""자비 — 나누어 주려고 천을 깔고 담은 빵 바구니"""
from workshop import *


def build():
    look(el=18, az=-10, side=0.70, fill=0.94)
    wk = [mat("Wk%d" % i, t, 0.8, hd=True, sep=0.75, crease=False, line=0.8) for i, t in enumerate((0.62, 0.30))]
    br = mat("Bread", 0.58, 0.8, axis=(1, 0.1, 0.3), sep=0.95, crease=False)
    cr = mat("Crust", 0.95, 0.9, axis=(1, 0.1, 0.3), sep=1.1, crease=False, line=0.8)
    cl = mat("Cloth", 0.95, 0.9, hd=True, sep=1.1, crease=False)

    def slash(o, lines, nm):
        """보는 쪽 빵 겉에 칼집을 얹는다"""
        for k, q in enumerate(lines):
            w = caster(o)(spline(np.array(q), 9), (0, 1, -0.33), 0.012)
            if len(w) > 4:
                tube("%s%d" % (nm, k), w, np.interp(np.linspace(0, 1, len(w)), [0, 0.5, 1], [0.012, 0.045, 0.012]), cr, n=8)
    # 엮은 바구니: 가로대가 날대 앞뒤를 넘나든다
    a = np.linspace(0, 2 * np.pi, 320, endpoint=False)
    n = 26
    for j in range(8):
        t = j / 7
        rx, ry = 1.08 + 0.30 * t, 0.72 + 0.22 * t
        w = 0.035 * np.cos(a * n / 2 + np.pi * j)
        tube("Rw%d" % j, np.stack([(rx + w) * np.cos(a), (ry + w) * np.sin(a), 0 * a + 0.07 + 0.105 * j], -1), 0.062, wk[j in (3, 4)], closed=True, n=8)
    e = np.stack([1.42 * np.cos(a), 0.97 * np.sin(a), 0 * a + 0.93], -1)
    rope("Rm", np.vstack([e, e[:1]]), 0.085, wk[0])
    h = np.linspace(0, np.pi, 80)
    H = np.stack([1.36 * np.cos(h), 0 * h + 0.05, 0.92 + 1.28 * np.sin(h) ** 0.9], -1)
    rope("Hd", H, 0.080, wk[0])
    # 깔린 천: 앞으로 늘어진 자락과 붉은 단
    u, v = np.meshgrid(np.linspace(-1, 1, 90), np.linspace(0, 1, 40))
    g = np.radians(-90 + 40 * u)
    out = 1.0 + 0.10 * np.minimum(v * 5, 1)
    fall = np.maximum(v - 0.18, 0)
    P = np.stack([(1.42 * out + 0.05 * np.sin(u * 14) * fall) * np.cos(g) * (1 - 0.10 * fall), (0.97 * out + 0.06 * np.sin(u * 14 + 1) * fall) * np.sin(g), 1.02 - 0.62 * fall * (1.0 - 0.35 * np.abs(u) ** 1.5) - 0.02 * v], -1)
    grid("Cl", P, cl, hd="v", solid=0.02)
    tube("He", P[-1] + A(0, -0.02, 0.0), 0.034, red("He"), n=8)
    # 빵 셋: 길쭉한 것 둘과 둥근 것, 칼집 자국
    for i, (c, g_, tl, L, r) in enumerate(((A(-0.52, 0.10, 1.22), 40, -26, 0.92, 0.27), (A(0.16, 0.28, 1.36), 78, -48, 0.98, 0.25))):
        R = rot((0, 0, 1), g_ - 90) @ rot((0, 1, 0), tl)
        f = lambda P, L=L, r=r: ell(P, (0, 0, 0), (L, r, r * 0.92))
        o = sdf("Bg%d" % i, f, A(-L, -r, -r) * 1.1, A(L, r, r) * 1.1, 0.016, br, R=R, at=c)
        slash(o, [[c + R @ A(-0.52 * L + 1.04 * L * k / 3 + 0.12 * q, 0, 0) + A(0, 0, 0.17 * q) for q in (-1, 0, 1)] for k in range(4)], "Sl%d" % i)
    c = A(0.62, -0.18, 1.20)
    o = sdf("Rd", lambda P: ell(P, (0, 0, 0), (0.56, 0.50, 0.42)), A(-0.65, -0.6, -0.5), A(0.65, 0.6, 0.5), 0.015, br, at=c)
    slash(o, [[c + A(-0.26, 0, 0.0), c + A(0, 0, 0.10), c + A(0.26, 0, 0.22)], [c + A(0.24, 0, -0.02), c + A(0, 0, 0.10), c + A(-0.22, 0, 0.24)]], "Cx")
    sdf("R2", lambda P: ell(P, (0, 0, 0), (0.42, 0.38, 0.32)), A(-0.5, -0.5, -0.4), A(0.5, 0.5, 0.4), 0.015, br, at=(-0.18, -0.42, 1.14))
