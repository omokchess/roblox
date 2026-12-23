# -*- coding: utf-8 -*-
"""시편 — 놋쇠 잠금쇠를 채운 두꺼운 책. 갈피에서 붉은 끈이 흘러나왔다"""
import numpy as np
from lib import ball, grid, mat, rot, spline, tube
from props import A, basis, board, brass, cutout, look, paper, red, strip
from stars import flat_star


def build():
    look(el=36, side=0.72, fill=0.92)
    cv = mat("Cover", 0.24, 0.6, axis=(0.3, 1, 0.3), sep=0.95)
    pg = paper("Pages", 0.95, axis=(0, 0, 1), sep=0.62)
    br = brass("Brass", 0.84, axis=(0.3, 1, 0.2), sep=0.9)
    M = rot((0, 0, 1), 26)
    P = lambda x, y, z: M @ A(x, y, z)
    w, h, t = 1.18, 1.55, 0.62
    board("Lo", (2 * w, 2 * h, 0.11), cv, M, at=P(0, 0, 0.055), grain=0, r=0.03)
    board("Hi", (2 * w, 2 * h, 0.11), cv, M, at=P(0, 0, t + 0.165), grain=0, r=0.03)
    board("Pg", (2 * w - 0.20, 2 * h - 0.20, t), pg, M, at=P(-0.02, 0, 0.11 + t / 2), grain=0, r=0.01)
    a = np.linspace(-np.pi / 2, np.pi / 2, 24)     # 둥근 등(왼쪽)
    y = np.linspace(-h, h, 120)[:, None]
    bump = 0.05 * sum(np.exp(-((y - c) / 0.07) ** 2) for c in (-1.0, -0.35, 0.35, 1.0))
    r = (t / 2 + 0.11)
    grid("Spine", np.stack([-w + 0.05 - (0.24 + bump) * np.cos(a), y + 0 * a, r + (r + bump * 0.3) * np.sin(a)], -1) @ M.T, cv, solid=0.03)
    z = t + 0.225
    for sx in (-1, 1):                             # 모서리 쇠
        for sy in (-1, 1):
            c = np.array([(0, 0), (-sx * 0.42, 0), (0, -sy * 0.42)])
            cutout("Cn%d%d" % (sx, sy), c if sx * sy < 0 else c[::-1], 0.025, br, M, at=P(sx * (w - 0.01), sy * (h - 0.01), z), vox=0.010, r=0.01)
    tube("Fr", spline([P(x, y_, z) for x, y_ in ((-0.80, -1.15), (0, -1.17), (0.80, -1.15), (0.82, 0), (0.80, 1.15), (0, 1.17), (-0.80, 1.15), (-0.82, 0))], 160, closed=True), 0.022, br, closed=True, n=6)
    flat_star("St", P(0, 0, z + 0.03), 0.62, br, M, half=0.05)
    for y0 in (-0.78, 0.78):                       # 앞마구리를 넘는 잠금쇠
        strip("Cl%g" % y0, [P(0.72, y0, z + 0.03), P(w + 0.02, y0, z + 0.03), P(w + 0.10, y0, z - 0.12), P(w + 0.09, y0, 0.45), P(w + 0.08, y0, 0.05)], M[:, 1], 0.13, br, solid=0.05)
        ball("Kn%g" % y0, P(0.86, y0, z + 0.07), 0.075, br, n=14)
    strip("Rib", [P(0.30, -h + 0.2, 0.44), P(0.32, -h - 0.02, 0.42), P(0.36, -h - 0.25, 0.12), P(0.50, -h - 0.62, 0.05), P(0.36, -h - 0.98, 0.06)], M[:, 0], 0.10, red(), fork=0.13)
