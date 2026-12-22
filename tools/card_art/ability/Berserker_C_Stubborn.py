# -*- coding: utf-8 -*-
"""고집 — 고삐를 아무리 당겨도 꿈쩍 않는 말뚝. 쇠테를 두르고 땅에 깊이 박혔다"""
import numpy as np
from carve import ell, sdf
from gear import black
from lib import ball, grid, lathe, mat, noise3, rock, tube
from props import pen, marks, room, red, iron, rope, look, coil, basis, A, wood, hoop, unit, rot


def build():
    look(el=13, side=0.66, fill=0.95)
    oak = wood("Oak", 0.58, axis=(0.05, 0.1, 1), sep=1.0)
    endm = mat("End", 0.92, 0.9, axis=(1, 0.2, 0.1), sep=1.1)
    ir = iron("Band", 0.24)
    so = mat("Soil", 0.50, 0.95, axis=(0.2, 0.4, 1), sep=1.0)
    hemp = mat("Rope", 0.90, 0.8, hd=True, sep=0.8)
    st = mat("Ring", 0.6, 0.3, 0.8, hd=True, sep=0.75)
    c = A(-0.95, 0, 0)
    tl = rot((0, 1, 0), -5)
    H = 2.55
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    z = np.linspace(-0.1, H, 60)
    rr = 0.62 * (1 + 0.035 * np.sin(5 * a) + 0.02 * np.sin(13 * a + 1))
    P = np.stack([rr * np.cos(a) * np.ones((60, 1)), rr * np.sin(a) * np.ones((60, 1)), np.repeat(z[:, None], 220, 1)], -1)
    grid("Post", P @ tl.T + c, oak, cu=True, hd=None)
    lathe("Top", [(0.62, H - 0.02), (0.55, H + 0.07), (0.001, H + 0.09)], endm, n=80, at=c, R=tl)
    for q in (0.18, 0.32):
        g = np.linspace(0, 2 * np.pi, 80, endpoint=False)
        tube("An%g" % q, np.stack([q * np.cos(g), q * np.sin(g), 0 * g + H + 0.09], -1) @ tl.T + c, 0.011, black("An", 0.4), closed=True, n=6)
    lathe("Bd", [(0.63, H - 0.42), (0.69, H - 0.41), (0.69, H - 0.15), (0.63, H - 0.14)], ir, n=100, at=c, R=tl)
    # 솟은 흙과 돌
    sdf("Soil", lambda P: np.maximum(ell(P, (0, 0, -0.10), (1.30, 1.05, 0.42)), -P[:, 2]) + 0.05 * noise3(P, 4.0, 2), A(-1.5, -1.3, -0.02), A(1.5, 1.3, 0.55), 0.02, so, at=c)
    for i, (x, y, r) in enumerate(((-1.05, -0.75, 0.17), (-0.55, -1.05, 0.13), (0.85, -0.80, 0.19), (1.15, -0.45, 0.12), (0.3, -1.1, 0.10))):
        rock("Rk%d" % i, c + A(x, y, r * 0.5), r, mat("Rk", 0.85, 0.9, sep=1.0), 5 + i)
    # 고삐: 말뚝을 두 번 감고 오른쪽 위로 팽팽하다
    zc = 1.42
    o = tl @ A(0, 0, zc) + c
    q = coil(tl, c, 0.70, zc - 0.10, zc + 0.12, 2.25, 200)
    rope("Wd", q, 0.085, hemp)
    e = A(1.55, -0.15, 2.00)
    b = o + A(0.10, -0.70, 0.05)
    rope("Tn", np.array([b, e]), 0.085, hemp)
    ball("Kn", b, 0.19, hemp, 20)
    d = unit(e - b)
    tube("Tie", np.linspace(e - d * 0.42, e - d * 0.10, 8), 0.13, red(), n=14)
    hoop("Rg", e + d * 0.24, basis(A(0.15, -1, 0.1), d), 0.28, 0.062, st)
    room(e + A(0.55, 0, 0.5))

    def draw(B):                                   # 당기는 힘
        n = A(-d[2], 0, d[0])
        for k, h in ((0.62, 0.30), (0.62, -0.32), (0.40, 0.28), (0.40, -0.30)):
            p = b + (e - b) * k + n * h
            pen(B, [p - d * 0.22, p, p + d * 0.22], (1, 7, 1))
    return marks(draw)
