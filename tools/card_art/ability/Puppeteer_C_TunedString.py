# -*- coding: utf-8 -*-
"""조율된 줄 — 날실을 고르게 팽팽히 맨 작은 베틀, 짜다 만 천과 북"""
from workshop import *


def build():
    look(el=7, az=-14, side=0.64, fill=0.95)
    oak, dk = wood("Oak", 0.60, axis=(0.1, 0.2, 1)), wood("Dk", 0.34, axis=(1, 0.2, 0.3))
    wh = mat("Wp", 0.95, 0.8, hd=True, sep=0.7, crease=False, line=0.6)
    cl = [mat("Cl%d" % i, t, 0.85, axis=(0, 0, 1), sep=0.9, crease=False) for i, t in enumerate((0.95, 0.24, 0.62))]
    rd = red()
    H, W = 3.0, 1.18
    for s in (-1, 1):
        board("Ps%d" % s, (H, 0.20, 0.24), oak, R=np.stack([A(0, 0, 1), A(-1, 0, 0), A(0, -1, 0)], 1), at=(s * W, 0, H / 2), seed=4 + s)
        beam("Ft%d" % s, A(s * W, -0.72, 0.10), A(s * W, 0.72, 0.10), (0.20, 0.22), dk, face=(0, 0, 1))
        beam("Br%d" % s, A(s * W, -0.52, 0.20), A(s * W, -0.04, 0.85), (0.12, 0.14), dk, face=(s, 0, 0))
        ball("Fn%d" % s, (s * W, 0, H + 0.10), 0.15, dk, 18)
    X = toward(A(1, 0, 0), A(0, 0, 1))
    for i, (z, r) in enumerate(((2.72, 0.13), (0.55, 0.16))):    # 위아래 도투마리
        lathe("Rl%d" % i, [(0.001, -W - 0.22), (r * 0.6, -W - 0.20), (r * 0.6, -W - 0.06), (r, -W + 0.10), (r, W - 0.10), (r * 0.6, W + 0.06), (r * 0.6, W + 0.20), (0.001, W + 0.22)], dk, n=50, at=(0, -0.10, z), R=X)
    n = 15
    xs = np.linspace(-0.86, 0.86, n)
    top = 1.62                                     # 짠 천이 올라온 높이
    for i, x in enumerate(xs):
        tube("Wp%d" % i, np.array([(x, -0.24, 2.72), (x, -0.25 - 0.03 * (i % 2), 2.1), (x, -0.26, top - 0.05)]), 0.022, wh, n=8)
    # 짠 천: 가로 줄무늬
    rows = [(0.55, 0.78, 1), (0.78, 0.90, 0), (0.90, 1.00, 3), (1.00, 1.12, 0), (1.12, 1.30, 2), (1.30, 1.40, 0), (1.40, 1.48, 3), (1.48, top, 1)]
    for j, (z0, z1, m) in enumerate(rows):
        u, v = np.meshgrid(np.linspace(-0.93, 0.93, 120), np.linspace(z0, z1, 8))
        y = -0.27 - 0.018 * np.cos((u + 0.93) / 1.86 * (n) * np.pi * 2)
        grid("Cl%d" % j, np.stack([u, y, v], -1), red("Rc%d" % j, hd=False, axis=(0, 0, 1)) if m == 3 else cl[m], hd="u", solid=0.02)
    # 바디(빗)와 북
    board("Hd", (2.15, 0.12, 0.10), oak, R=STAND, at=(0, -0.34, 2.02), seed=9)
    board("Hd2", (2.15, 0.07, 0.10), oak, R=STAND, at=(0, -0.34, 2.32), seed=11)
    S = rot((0, 1, 0), 8)
    c = A(0.10, -0.42, 1.76)
    cutout("Sh", [(-0.50, 0), (-0.32, 0.10), (0.32, 0.10), (0.50, 0), (0.32, -0.10), (-0.32, -0.10)], 0.07, dk, S @ STAND, c, r=0.03, holes=([(-0.24, 0.045), (0.24, 0.045), (0.24, -0.045), (-0.24, -0.045)],))
    tube("Bb", np.array([c + S @ A(-0.24, 0, 0), c + S @ A(0.24, 0, 0)]), 0.050, rd, n=12)
    tube("Wf", spline([c + S @ A(-0.30, -0.02, 0), (-0.55, -0.40, 1.80), (-0.95, -0.34, 1.68), (-0.93, -0.29, 1.58)], 30), 0.022, red("Wf"), n=8)
