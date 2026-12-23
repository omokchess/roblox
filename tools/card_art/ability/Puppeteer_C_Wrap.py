# -*- coding: utf-8 -*-
"""끈 감기 — 끈이 칭칭 감긴 요요. 던져도 끈에 감겨 되돌아온다"""
from workshop import *


def build():
    look(el=4, side=0.62, fill=0.95, ground=False)
    dk = mat("Dk", 0.22, 0.25, 0.3, axis=(1, 0, 0), sep=0.85, crease=False)
    wh, br = mat("Wh", 0.95, 0.5, axis=(0.3, 0.2, 1), sep=1.1), brass("Br", 0.8)
    rd = red()
    n = unit(A(0.62, -0.78, 0.10))
    R = toward(n, A(0, 0, 1))
    c = A(0.15, 0, 0.0)
    half = [(0.001, 0.10), (0.42, 0.10), (0.80, 0.20), (0.98, 0.30), (1.02, 0.42), (0.98, 0.54), (0.84, 0.60), (0.80, 0.55), (0.001, 0.55)]
    for s in (-1, 1):
        lathe("Hf%d" % s, [(r, s * z) for r, z in half], dk, n=130, at=c, R=R, smooth_prof=0)
    lathe("Fc", [(0.001, 0.60), (0.66, 0.60), (0.70, 0.56)], wh, n=100, at=c, R=R)
    hoop("Rg", c + n * 0.60, R, 0.72, 0.035, br, 90)
    flat_star("Sr", c + n * 0.63, 0.52, mat("Sr", 0.20, 0.5, axis=(1, 0, 0), sep=0.85), np.stack([unit(np.cross(A(0, 0, 1), n)), unit(np.cross(n, np.cross(A(0, 0, 1), n))), n], 1), half=0.03)
    # 감긴 끈
    tube("Wd", coil(R, c, 0.60, -0.10, 0.10, 4), 0.055, rd, n=10)
    tube("Wd2", coil(R, c, 0.70, 0.08, -0.08, 3), 0.055, rd, n=10)
    # 위로 뻗은 끈과 고리
    e = R @ A(0, 0, 0)
    side = unit(np.cross(n, A(0, 0, 1)))
    p0 = c + side * -0.70
    p0 = p0 if p0[0] < c[0] else c + side * 0.70
    tube("Up", spline([p0 + A(0.02, 0, -0.25), p0, p0 + A(-0.10, 0, 0.80), p0 + A(-0.02, 0, 1.45), p0 + A(0.22, 0, 1.95)], 60), 0.042, red("Up"), n=10)
    t = np.linspace(0, 2 * np.pi, 50, endpoint=False)
    q = p0 + A(0.38, 0, 2.22)
    tube("Lp", np.stack([q[0] + 0.27 * np.cos(t), q[1] + 0.05 * np.sin(t), q[2] + 0.30 * np.sin(t)], -1), 0.042, red("Lp"), closed=True, n=10)
    ball("Kn", p0 + A(0.21, -0.02, 1.95), 0.085, red("Kn", hd=False, axis=(1, 0, 0)), 12)

    def draw(B):
        for x0, w in ((1.42, 10), (1.68, 7)):
            a = np.radians(np.linspace(-35, 30, 24))
            stroke(B, px(c + np.stack([x0 * np.cos(a), 0 * a, x0 * np.sin(a)], -1)), (1, w, 1))
            stroke(B, px(c + np.stack([-x0 * np.cos(a), 0 * a, x0 * np.sin(a) - 0.2], -1)), (1, w, 1))
    room(c + A(1.7, 0, 0), c + A(-1.7, 0, 0))
    return marks(draw)
