# -*- coding: utf-8 -*-
"""결속 — 밝은 밧줄과 어두운 밧줄을 하나로 맺은 맞매듭. 네 끝은 붉은 실로 감았다"""
import numpy as np
from lib import mat, spline, tube
from props import A, look, rope, rot


def build():
    look(el=58, side=0.73, fill=0.90, crease=0.2)
    pale = mat("Pale", 0.88, 0.8, hd=True, sep=0.8, line=0.8)
    dark = mat("Dark", 0.36, 0.8, hd=True, sep=0.75, line=0.8)
    red = mat("Whip", 0.36, 0.7, hd=True, red=True, sep=0.7)
    r, Rz = 0.21, rot((0, 0, 1), 33)
    # 맞매듭: 저마다 상대의 두 가닥을 한 바퀴 감싼다. z 부호가 위아래를 정한다(손 좌표)
    half = [(-2.55, 0.62, 0.0), (-1.75, 0.42, 0.0), (-1.05, 0.27, -0.20), (-0.55, 0.34, -0.04), (0.0, 0.52, 0.21), (0.50, 0.66, 0.05), (0.92, 0.50, -0.19), (1.10, 0.20, -0.22)]
    a = half + [(x, -y, z) for x, y, z in half[::-1]]
    a[0], a[-1] = (-2.60, 0.95, 0.0), (-2.45, -0.80, 0.0)
    b = [(-x, y, -z) for x, y, z in a]
    b[0], b[-1] = (2.45, 0.85, 0.0), (2.62, -0.92, 0.0)
    for nm, q, m in (("A", a, pale), ("B", b, dark)):
        p = (spline(np.array(q) * [1, 1, 1.05], 500) + A(0, 0, 0.46)) @ Rz.T
        rope(nm, p, r, m, pitch=1.05)
        for e, (i, j) in enumerate(((14, 34), (-15, -35))):                      # 끝을 감은 붉은 실
            o, d = p[i], p[j] - p[i]
            d = d / np.linalg.norm(d)
            n = np.cross(d, A(0, 0, 1))
            t = np.linspace(0, 1, 160)
            g = 2 * np.pi * 5 * t
            tube("W%s%d" % (nm, e), o + np.outer(0.26 * t, d) + 0.225 * (np.outer(np.cos(g), n) + np.outer(np.sin(g), A(0, 0, 1))), 0.040, red, n=8)
        for e, (i, j) in enumerate(((0, 8), (-1, -9))):                          # 풀린 올
            o, d = p[i], p[i] - p[j]
            d = d / np.linalg.norm(d)
            n = np.cross(d, A(0, 0, 1))
            for k, (u, v, L) in enumerate(((-0.14, 0.04, 0.26), (-0.05, 0.12, 0.34), (0.05, 0.02, 0.30), (0.13, 0.08, 0.24), (0.0, -0.08, 0.28))):
                tube("Fr%s%d%d" % (nm, e, k), np.array([o + n * u * 0.8 + A(0, 0, v * 0.6), o + n * u * 1.2 + d * L * 0.6 + A(0, 0, v), o + n * u * 2.0 + d * L + A(0, 0, v * 0.5)]), [0.045, 0.036, 0.006], m, n=6)
