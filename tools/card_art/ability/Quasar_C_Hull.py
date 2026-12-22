# -*- coding: utf-8 -*-
"""외피 — 무거운 물속에서도 버티는 구리 잠수 투구. 나사 박은 목테와 쇠살 친 둥근 창"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, basis, brass, look, red, rot, unit


def build():
    look(el=9, az=0, side=0.66, fill=0.94)
    cop = brass("Copper", 0.60, sep=0.95)
    br = brass("Trim", 0.80, axis=(0.1, 1, 0.2), sep=0.8)
    gl = mat("Glass", 0.10, 0.12, 0.2, axis=(0.3, 0.2, 1), sep=0.85, crease=False)
    C = A(0, 0, 2.05)
    ball("Dome", C, 1.12, cop, n=90, sq=(1, 1, 1.03))
    lathe("Neck", [(0.92, 1.42), (1.00, 1.24), (1.10, 1.18), (1.12, 1.04), (1.02, 1.0)], cop, n=130)
    # 어깨판: 앞뒤로 넓게 내려온다
    lathe("Bib", [(0.98, 1.04), (1.22, 0.96), (1.52, 0.66), (1.66, 0.26), (1.66, 0.12), (1.58, 0.10)], cop, n=150, smooth_prof=60)
    lathe("Hem", [(1.62, 0.02), (1.76, 0.02), (1.78, 0.10), (1.74, 0.18), (1.62, 0.18)], br, n=150)
    for k in range(14):
        a = 2 * np.pi * (k + 0.5) / 14
        ball("Bt%d" % k, A(1.70 * np.cos(a), 1.70 * np.sin(a), 0.22), 0.075, br, n=12)
        ball("Nb%d" % k, A(1.12 * np.cos(a), 1.12 * np.sin(a), 1.11), 0.055, br, n=10)
    # 창: 앞 큰 것, 양옆 작은 것
    for i, (g, e, r) in enumerate(((18, 4, 0.56), (-62, 6, 0.36), (92, 6, 0.36))):
        d = A(np.sin(np.radians(g)) * np.cos(np.radians(e)), -np.cos(np.radians(g)) * np.cos(np.radians(e)), np.sin(np.radians(e)))
        R = basis(d, A(0, 0, 1))
        k = np.sqrt(1.12 ** 2 - r ** 2)
        lathe("Win%d" % i, [(r + 0.06, k - 0.12), (r + 0.13, k + 0.08), (r + 0.12, k + 0.18), (r + 0.02, k + 0.22), (r - 0.05, k + 0.16), (r - 0.05, k + 0.10)], br, n=90, at=C, R=R)
        lathe("Gl%d" % i, [(r - 0.04, k + 0.11), (r * 0.5, k + 0.15), (0.001, k + 0.16)], gl, n=60, at=C, R=R)
        for j in (-1, 0, 1):                       # 쇠살
            y = j * r * 0.52
            x = np.sqrt(max(r * r - y * y, 0.01)) - 0.01
            for ax in ((0, 1) if i == 0 else (0,)):
                p, q = (A(-x, y, k + 0.22), A(x, y, k + 0.22)) if ax == 0 else (A(y, -x, k + 0.22), A(y, x, k + 0.22))
                tube("Gr%d%d%d" % (i, j, ax), np.linspace(C + R @ p, C + R @ q, 6), 0.036, br, n=8)
    # 꼭대기 고리와 공기 대롱
    tube("Loop", C + np.array([(0.26 * np.cos(a), 0, 1.10 + 0.30 * np.sin(a)) for a in np.linspace(0, np.pi, 24)]), 0.062, br, n=10)
    from lib import spline
    tube("Hose", spline([C + A(-0.75, 0.35, 0.72), C + A(-1.18, 0.3, 1.02), C + A(-1.52, 0.2, 0.72), C + A(-1.62, 0.1, 0.05), C + A(-1.72, 0.0, -0.75)], 60), 0.12, red(), n=16)
    lathe("Hs", [(0.17, 0), (0.17, 0.20), (0.001, 0.2)], br, n=30, at=C + A(-0.68, 0.33, 0.66), R=basis(A(-0.8, 0, 0.55), A(0, 0, 1)))
