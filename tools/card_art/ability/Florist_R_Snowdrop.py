# -*- coding: utf-8 -*-
"""스노드롭 — 눈을 뚫고 고개 숙인 꽃 셋"""
import numpy as np
from bloom import flower, sheet
from greenery import field, greens, stem, strap
from lib import ball, grid, lathe, mat, noise3, unit
from props import A, basis, bow, red


def build():
    field(el=9, side=0.66, fill=0.95, gamma=1.15)
    g = greens()
    sn = mat("Snow", 1.0, 0.95, axis=(0.1, 1, 0.1), sep=1.7, crease=False)
    e = np.linspace(0, 1, 60)[:, None]             # 눈 둔덕: 둥근 가장자리가 톱니지지 않게 극좌표로
    t = np.linspace(0, 2 * np.pi, 260, endpoint=False)
    rim = 1 + 0.05 * np.sin(3 * t + 1) + 0.03 * np.sin(7 * t)
    X, Y = 1.75 * e * rim * np.cos(t), 0.85 * e * rim * np.sin(t)
    Z = 0.46 * np.clip(1 - e ** 2.2, 0, 1) ** 0.6 + 0.07 * noise3(np.stack([X, Y, 0 * X], -1), 1.6, 4) * (1 - e) - 0.22 * np.exp(-((X / 0.42) ** 2 + ((Y + 0.05) / 0.30) ** 2))
    grid("Snow", np.stack([X, Y, Z], -1), sn, cu=True)
    for i, (dx, h, xe, drop, k, y0) in enumerate(((0.02, 3.05, -0.72, 0.42, 1.0, -0.12), (0.14, 2.35, 0.86, 0.38, 0.92, -0.2), (-0.12, 1.72, -1.05, 0.34, 0.80, -0.32))):
        s = np.sign(xe)
        c = stem("St%d" % i, [(dx, y0, 0.1), (dx + s * 0.02, y0, h * 0.55), (dx + s * 0.12, y0, h * 0.90), (dx + xe * 0.50, y0 - 0.04, h + 0.10), (dx + xe * 0.88, y0 - 0.06, h - 0.10), (dx + xe, y0 - 0.06, h - drop)], [0.062, 0.052, 0.045, 0.028], g.st)
        # 꽃턱잎(꼭대기의 갸름한 싸개)
        q = c[58]
        sheet("Sp%d" % i, [q, q + A(s * 0.10, -0.02, 0.26), q + A(s * 0.34, -0.03, 0.42)], (0, -1, 0.1), [0.035, 0.065, 0.045, 0.004], g.lt, vein=5, ridge=0.008, ns=30, nt=13)
        p = c[-1]
        ax = unit(A(s * 0.12, -0.16, -1))
        ball("Ov%d" % i, p + ax * 0.10 * k, 0.12 * k, g.lf, 18, sq=(0.9, 0.9, 1.25))
        o = p + ax * 0.22 * k
        lathe("In%d" % i, [(0.06, 0.0), (0.17, 0.12), (0.21, 0.34), (0.23, 0.50), (0.20, 0.50)], g.g, n=60, at=o, R=basis(ax, A(1, 0, 0)))
        flower("Pt%d" % i, o, ax, 3, [(0.05, 0.0), (0.24, 0.20), (0.36, 0.55), (0.34, 0.92)], [0.06, 0.26, 0.33, 0.24, 0.02], g.w, phase=(78, 95, 70)[i], jit=0.2, seed=i, k=k, cup=0.55, vein=5, ridge=0.012, blunt=0.12, ns=60, nt=31)
    for i, (x0, x1, h, w) in enumerate(((-0.16, -0.62, 1.35, 0.11), (0.20, 0.55, 1.62, 0.12), (0.05, 0.22, 1.05, 0.10), (-0.05, -0.30, 1.75, 0.11))):
        strap("Lf%d" % i, [(x0, -0.18 + 0.05 * i, 0.12), (x0 * 0.6 + x1 * 0.4, -0.22 + 0.05 * i, h * 0.55), (x1, -0.25 + 0.05 * i, h)], w, g.lf if i % 2 else g.lt, tip=0.03)
    bow("Bow", A(0.04, -0.42, 0.72), 0.52, red("Bow"), tails=((-0.50, -0.42), (0.58, -0.38)))
