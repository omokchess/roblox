# -*- coding: utf-8 -*-
"""은방울꽃 — 넓은 잎 둘 사이로 휜 줄기에 매달린 방울 꽃"""
import numpy as np
from greenery import field, greens, leaf, stem
from lib import ball, grid, spline, tube, unit
from props import A, basis, bow, red


def bell(name, p, ax, k, m, dk):
    """둥근 방울: 여섯 갈래 끝이 바깥으로 말린다"""
    R = basis(unit(ax), A(1, 0, 0))
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    q = spline([(0.02, 0, 0), (0.20, 0.03, 0), (0.33, 0.20, 0), (0.34, 0.42, 0), (0.30, 0.55, 0), (0.42, 0.66, 0), (0.50, 0.62, 0)], 44)[:, :2]
    f = np.clip((np.linspace(0, 1, 44)[:, None] - 0.62) / 0.38, 0, 1) ** 1.5
    lobe = np.abs(np.cos(3 * a))
    r = q[:, :1] * (1 + f * (0.16 * lobe - 0.16))
    z = q[:, 1:] - 0.10 * f * (1 - lobe)
    grid(name, np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) * k @ R.T + p, m, cu=True, hd="v", solid=0.018)
    for i in range(3):
        ball("%sA%d" % (name, i), p + R @ A(0.10 * np.cos(i * 2.1), 0.10 * np.sin(i * 2.1), 0.62) * k, 0.045 * k, dk, 8)


def build():
    field(el=5, side=0.66, fill=0.96)
    g = greens()
    W = [0.10, 0.40, 0.54, 0.40, 0.012]
    leaf("La", [(-0.06, 0.12, -2.0), (-0.42, 0.10, -1.0), (-0.98, 0.05, 0.10), (-1.42, 0.0, 1.35)], (0.25, -1, 0.1), W, g.lf, g.mid, vein=7, cup=0.45)
    leaf("Lb", [(0.12, 0.05, -2.0), (0.50, 0.0, -1.1), (1.05, -0.05, -0.2), (1.55, -0.12, 0.72)], (-0.25, -1, 0.15), W, g.lt, g.mid, vein=7, cup=0.45, k=0.92)
    c = stem("St", [(0.02, -0.12, -2.05), (-0.02, -0.14, -0.6), (0.05, -0.16, 0.75), (0.36, -0.18, 1.62), (0.92, -0.20, 1.88), (1.32, -0.22, 1.66)], [0.060, 0.050, 0.026], g.st, n=140)
    for i, (k, s, L) in enumerate(((60, -1, 0.52), (70, 1, 0.52), (81, -1, 0.50), (91, 1, 0.48), (101, -1, 0.46), (112, 1, 0.40), (123, 1, 0.34), (133, 1, 0.27))):
        p = c[k]
        d = A(s * 0.36, -0.12, 0.0)
        e = p + (d if i < 5 else A(0.05, -0.10, -0.12)) + A(0, 0, -0.10)
        kk = (0.98, 0.98, 0.94, 0.88, 0.84, 0.76, 0.62, 0.46)[i]
        tube("Pd%d" % i, spline([p, p + d * 0.6 + A(0, 0, 0.10 if i < 5 else -0.02), e], 20), 0.018, g.st, n=7)
        bell("Be%d" % i, e, A(s * 0.10, -0.22, -1), kk * 0.92, g.w, g.eye)
    ball("Tip", c[-1] + A(0.02, 0, -0.05), 0.065, g.w, 12)
    bow("Bow", A(0.02, -0.52, -1.30), 0.78, red("Bow"), tails=((-0.45, -0.78), (0.55, -0.70)))
