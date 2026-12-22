# -*- coding: utf-8 -*-
"""파수 — 붉은 끈을 단 파수꾼의 뿔나팔"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, grid, lathe, mat, noise3, spline, tube, unit
from props import A, basis, brass, hoop, look, rope


def build():
    look(el=8, side=0.70, fill=0.86, ground=False)
    horn = mat("Horn", 0.60, 0.4, 0.1, hd=True, sep=1.0, crease=False)
    br = brass("Band", 0.74, hd=True, sep=0.75)
    ink = mat("In", 0.03, 1.0, sep=0.8, crease=False)
    red = mat("Cord", 0.36, 0.7, hd=True, red=True, sep=0.75)
    c = spline([(-1.95, 0.0, 1.10), (-1.72, 0, 0.40), (-1.20, 0, -0.22), (-0.42, -0.02, -0.52), (0.42, -0.08, -0.34), (1.05, -0.18, 0.20), (1.42, -0.30, 0.86)], 260)
    s = np.linspace(0, 1, 260)
    r = np.interp(s, [0, 0.1, 0.35, 0.65, 0.9, 1.0], [0.085, 0.10, 0.20, 0.36, 0.52, 0.62])
    r = r * (1 + 0.02 * noise3(np.stack([s * 26, 0 * s, 0 * s], -1), 1, 2))
    T = unit(np.gradient(c, axis=0))
    tube("Horn", c, r, horn, n=64)
    R = basis(T[-1], A(0, -1, 0))
    # 나팔 입: 놋쇠 테와 어두운 속
    lathe("Lip", [(0.60, -0.16), (0.655, -0.15), (0.67, 0.0), (0.70, 0.05), (0.66, 0.09), (0.58, 0.06), (0.55, 0.0)], br, n=100, at=c[-1], R=R)
    lathe("Mouth", [(0.60, 0.05), (0.42, 0.03), (0.001, 0.02)], ink, n=60, at=c[-1], R=R)
    for k, w in ((18, 0.07), (96, 0.09), (190, 0.10)):
        q = r[k]
        lathe("Band%d" % k, [(q, -w - 0.02), (q + 0.045, -w), (q + 0.05, 0), (q + 0.05 + 0.03 * w * 4, w), (q, w + 0.02)], br, n=80, at=c[k], R=basis(T[k], A(0, -1, 0)))
    lathe("Piece", [(0.10, -0.02), (0.075, 0.10), (0.085, 0.24), (0.15, 0.36), (0.16, 0.42), (0.12, 0.43), (0.05, 0.36)], br, n=50, at=c[0], R=basis(-T[0], A(0, -1, 0)))
    # 고리 둘과 어깨끈
    ends = []
    for k in (96, 190):
        n = unit(np.cross(T[k], A(0, 1, 0)))
        n = n if n[2] > 0 else -n
        p = c[k] + n * (r[k] + 0.15)
        hoop("Eye%d" % k, p, basis(T[k] + A(0, 0.4, 0), n), 0.10, 0.028, br)
        ends.append(p + n * 0.09)
    a, b = ends
    path = spline([a, a + A(-0.12, -0.05, 0.50), a + A(0.02, -0.06, 1.05), (a + b) / 2 + A(-0.10, -0.06, 1.48), b + A(0.05, -0.05, 1.02), b + A(0.16, -0.04, 0.45), b], 200)
    rope("Cord", path, 0.062, red)
    f = shot()
    B = np.zeros((RH, RW))
    o = c[-1]
    u, v = T[-1], unit(np.cross(T[-1], A(0, 1, 0)))
    for d, h, w in ((0.42, 0.42, 7), (0.66, 0.58, 8), (0.92, 0.74, 7)):         # 소리 물결
        t = np.linspace(-1, 1, 30)
        stroke(B, px(o + np.outer(d - 0.16 * t ** 2 * h * 2, u) + np.outer(t * h, v)), [1, w, 1])
    f["black"] = B * back(f)
    return f
