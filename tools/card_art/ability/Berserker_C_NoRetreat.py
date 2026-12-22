# -*- coding: utf-8 -*-
"""잠깐의 준비 — 깃발을 단 야전 천막. 싸움과 싸움 사이의 한숨"""
import numpy as np
from gear import black
from lib import ball, grid, mat, mesh, spline, tube
from props import red, look, strip, A, brass, wood


def build():
    look(el=12, az=-28, side=0.70, fill=0.94)
    cv = mat("Canvas", 0.93, 0.85, hd=True, sep=1.1, crease=False)
    fl = mat("Flap", 0.82, 0.85, hd=True, sep=1.0, crease=False)
    ink = black("In", 0.4)
    oak = wood("Oak", 0.42, hd=True)
    hemp = mat("Rope", 0.45, 0.8, hd=True, sep=0.8, line=0.7)
    W, E, T, y0, y1 = 1.45, 0.85, 2.35, -1.35, 1.35        # 처마 반폭·높이, 마루 높이, 앞뒤
    for s in (-1, 1):
        v, u = np.meshgrid(np.linspace(0, 1, 70), np.linspace(0, 1, 60))              # v 앞→뒤, u 마루→처마
        y = y0 - 0.12 + (y1 - y0 + 0.24) * v
        sag = 0.10 * np.sin(np.pi * u) * (0.6 + 0.4 * np.sin(np.pi * v)) + 0.02 * np.sin(np.pi * 6 * v) * u
        x = s * (W * 1.08 * u)
        z = T + (E - 0.06 - T) * u - sag
        grid("Rf%d" % s, np.stack([x, y, z], -1), cv, hd="v", solid=0.025)
        # 옆벽
        grid("Wl%d" % s, np.stack([s * (W + 0.10 * u + 0.03 * np.sin(np.pi * 7 * v) * u), y0 + (y1 - y0) * v, E * (1 - u)], -1), fl, hd="u", solid=0.02)
        # 앞자락: 가운데를 갈라 옆으로 걷어 묶었다
        q = np.linspace(0, 1, 60)
        inner = np.stack([s * np.interp(q, [0, 0.35, 0.62, 0.80, 1], [0.03, 0.30, 0.80, 0.78, 0.66]), 0 * q + y0 - 0.06 - 0.12 * np.exp(-((q - 0.66) / 0.12) ** 2), T * (1 - q) + 0.02], -1)
        outer = np.stack([s * np.interp(q, [0, (T - E) / T, 1], [0.03, W, W + 0.08]), 0 * q + y0, T * (1 - q) + 0.02], -1)
        k = np.linspace(0, 1, 40)[None, :, None]
        P = inner[:, None] * (1 - k) + outer[:, None] * k
        P[..., 1] += 0.06 * np.sin(k[..., 0] * np.pi * 5) * np.clip(q[:, None] * 2.4 - 0.4, 0, 1)
        grid("Fl%d" % s, P, fl, hd="v", solid=0.02)
        tube("Ti%d" % s, spline([inner[39] + A(-s * 0.06, -0.06, 0.05), inner[39] + A(s * 0.12, -0.16, 0), inner[39] + A(s * 0.34, -0.08, 0.10)], 16), 0.050, red("Ti"), n=10)
        for j, y in enumerate((y0, 0.0, y1)):      # 당김줄과 말뚝
            g = A(s * 2.25, y * 1.08, 0.06)
            tube("Gy%d%d" % (s, j), np.linspace(A(s * W * 1.06, y, E - 0.04), g + A(0, 0, 0.14), 8), 0.020, hemp, n=6)
            tube("Pg%d%d" % (s, j), np.array([g + A(-s * 0.02, 0, -0.05), g + A(s * 0.07, 0, 0.28)]), 0.055, oak, n=10)
    mesh("Dark", [(-W, y0 + 0.35, 0), (W, y0 + 0.35, 0), (W, y0 + 0.35, E), (0, y0 + 0.35, T - 0.08), (-W, y0 + 0.35, E)], [(0, 1, 2, 3, 4)], ink)
    for y in (y0 - 0.02, y1):
        tube("Po%g" % y, np.linspace(A(0, y + 0.12, 0), A(0, y + 0.0, T + (0.95 if y < 0 else 0.15)), 14), 0.050, oak, n=12)
    a = A(0, y0, T + 0.72)
    strip("Fg", [a, a + A(0.35, -0.10, 0.05), a + A(0.72, 0.02, -0.05), a + A(1.10, -0.06, 0.03)], (0, 0, 1), [0.20, 0.17, 0.12, 0.02], red(), solid=0.015)
    ball("Tp", (0, y0, T + 1.0), 0.09, brass("Tp"), 14)
