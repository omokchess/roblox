# -*- coding: utf-8 -*-
"""수선화 — 알뿌리째 물에 꽂은 유리 화병의 수선화. 넘친 것을 그릇이 받아 둔다"""
import numpy as np
from bloom import flower, frame
from glassware import clear, glass, glint, lip
from greenery import field, greens, leaf, stem, strap
from lib import grid, lathe, mat, spline, tube, unit
from props import A, basis, bow, marks, red


def horn(name, p, ax, k, m, md):
    """덧꽃부리: 끝이 주름져 벌어진 나팔"""
    R = frame(ax)
    a = np.linspace(0, 2 * np.pi, 140, endpoint=False)
    q = spline([(0.13, 0.0, 0), (0.19, 0.25, 0), (0.24, 0.50, 0), (0.33, 0.68, 0), (0.40, 0.70, 0)], 50)[:, :2]
    f = np.linspace(0, 1, 50)[:, None] ** 3
    r = q[:, :1] * (1 + 0.10 * f * np.cos(14 * a))
    z = q[:, 1:] + 0.045 * f * np.sin(14 * a)
    P = np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) * k
    grid(name, P @ R.T + p, m, cu=True, hd="v", solid=0.02)
    lathe(name + "I", [(0.17 * k, 0.24 * k), (0.001, 0.22 * k)], md, n=40, at=p, R=R)


def build():
    field(el=9, side=0.58, fill=0.95, ground=True)
    g = greens()
    P = [(0.02, 0.05), (0.50, 0.05), (0.62, 0.16), (0.64, 0.55), (0.48, 0.95), (0.30, 1.22), (0.30, 1.32), (0.46, 1.52), (0.60, 1.72)]
    glass("G", P, clear())
    lathe("Ft", [(0.30, 0.0), (0.56, 0.0), (0.58, 0.05), (0.50, 0.10), (0.30, 0.08)], mat("Ft", 0.95, 0.2, axis=(0, 0, 1), sep=1.1), n=80)
    a = np.linspace(0, 2 * np.pi, 70, endpoint=False)      # 물낯은 테만(뿌리가 비쳐 보이게)
    tube("WL", np.stack([0.50 * np.cos(a), 0.50 * np.sin(a), 0 * a + 0.92], -1), 0.012, mat("WL", 0.5, 0.5, hatch=False, line=0.5), closed=True, n=6)
    lip("Lp", 0.60, 1.72, mat("Rim", 0.96, 0.3, hd=True), th=0.04)
    bulb = mat("Bulb", 0.52, 0.7, hd=True, sep=0.85, crease=False)
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    q = spline([(0.12, 1.24, 0), (0.36, 1.40, 0), (0.47, 1.68, 0), (0.40, 1.98, 0), (0.22, 2.20, 0), (0.12, 2.36, 0)], 60)[:, :2]
    grid("Bulb", np.stack([q[:, :1] * np.cos(a), q[:, :1] * np.sin(a), np.repeat(q[:, 1:], 90, 1)], -1), bulb, cu=True, hd="v")
    rt = mat("Root", 0.80, 0.8, hatch=False, line=0.5)
    rng = np.random.default_rng(3)
    for i in range(15):                            # 물속의 흰 뿌리
        w = 2 * np.pi * i / 15
        d = A(np.cos(w), np.sin(w) * 0.7 - 0.25, 0)
        L = rng.uniform(0.6, 0.98)
        tube("Rt%d" % i, spline([A(0, 0, 1.28) + d * 0.10, A(0, 0, 1.0) + d * 0.18, A(0, 0, 1.28 - L * 0.6) + d * 0.30, A(0.06 * np.sin(i * 3), 0, 1.28 - L) + d * 0.36], 24), 0.024, rt, n=6)
    c1 = stem("S1", [(0.02, -0.02, 2.2), (0.05, -0.02, 3.0), (0.02, -0.02, 3.8), (-0.06, -0.08, 4.12), (-0.16, -0.28, 4.18)], [0.065, 0.055, 0.045], g.st)
    c2 = stem("S2", [(0.08, 0.0, 2.2), (0.28, 0.0, 2.8), (0.52, 0.0, 3.25), (0.70, -0.06, 3.38), (0.86, -0.2, 3.34)], [0.055, 0.045, 0.040], g.st)
    for i, (p, ax, k) in enumerate(((c1[-1] + A(-0.02, -0.06, 0), A(-0.30, -1, 0.06), 1.0), (c2[-1] + A(0.02, -0.04, 0), A(0.55, -0.95, -0.02), 0.78))):
        ax = unit(ax)
        flower("Pa%d" % i, p, ax, 3, [(0.08, 0.0), (0.42, 0.05), (0.76, 0.03), (0.98, -0.06)], [0.10, 0.30, 0.27, 0.012], g.w, phase=30, jit=0.3, seed=i, k=k, cup=0.18, vein=7, ridge=0.02, ns=50, nt=25)
        flower("Pb%d" % i, p + ax * 0.03, ax, 3, [(0.08, 0.0), (0.42, 0.07), (0.76, 0.06), (0.98, -0.02)], [0.10, 0.30, 0.27, 0.012], g.w, phase=90, jit=0.3, seed=i + 4, k=k, cup=0.18, vein=7, ridge=0.02, ns=50, nt=25)
        horn("Hn%d" % i, p + ax * 0.03, ax, k, g.g, g.eye)
    for i, (x1, h, w, y) in enumerate(((-0.95, 3.55, 0.13, 0.05), (-0.42, 3.05, 0.13, -0.08), (0.92, 2.85, 0.12, -0.05), (0.38, 3.95, 0.13, 0.12))):
        strap("Lf%d" % i, [(0.03 * i - 0.04, y, 2.2), (x1 * 0.25, y, 2.2 + (h - 2.2) * 0.5), (x1, y - 0.05, h)], w, g.lf if i % 2 else g.lt, tip=0.03)
    tube("Tie", np.array([A(0, 0, 1.22), A(0, 0, 1.33)]), 0.34, red("Tie"), n=30)
    bow("Bow", A(0, -0.40, 1.27), 0.55, red("Bow"), tails=((-0.50, -0.75), (0.58, -0.65)))

    def over(O):
        glint(O, P, [(-0.80, 0.20, 0.78, 9), (0.84, 0.25, 0.65, 6)])
    return marks(lambda B: None, over)
