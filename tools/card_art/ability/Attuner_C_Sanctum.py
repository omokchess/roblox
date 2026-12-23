# -*- coding: utf-8 -*-
"""성소 — 둥근 기둥집 안에 모신 별 하나. 가드로 물러나 숨을 돌리는 자리"""
import numpy as np
from lib import ball, grid, lathe, mat, tube
from props import A, STAND, look, red
from stars import flat_star


def build():
    look(el=12, side=0.62, fill=0.96)
    st = mat("Stone", 0.80, 0.9, axis=(0, 0, 1), sep=1.0)
    dm = mat("Dome", 0.42, 0.6, 0.2, hd=True, sep=0.9, crease=False)
    br = mat("Star", 0.98, 0.4, 0.2, axis=(0.3, 0.2, 1), sep=1.1)
    for i, (r, z) in enumerate(((1.75, 0.0), (1.60, 0.16), (1.45, 0.32))):
        lathe("Sp%d" % i, [(0.001, z), (r, z), (r, z + 0.16), (0.001, z + 0.16)], st, n=130, smooth=False)
    for k in range(8):                             # 기둥 여덟
        g = np.radians(22.5 + 45 * k)
        o = A(1.16 * np.cos(g), 1.16 * np.sin(g), 0.48)
        lathe("Bs%d" % k, [(0.19, 0), (0.19, 0.06), (0.14, 0.12)], st, n=30, at=o)
        a = np.linspace(0, 2 * np.pi, 72, endpoint=False)[None]
        z = np.linspace(0.10, 1.42, 24)[:, None]
        r = (0.130 - 0.018 * z) * (1 - 0.10 * np.abs(np.sin(a * 6)))
        grid("Cl%d" % k, np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) + o, st, cu=True, hd="v")
        lathe("Cp%d" % k, [(0.10, 1.40), (0.14, 1.46), (0.20, 1.56), (0.20, 1.62), (0.001, 1.62)], st, n=30, at=o)
    lathe("Ent", [(0.98, 2.10), (1.36, 2.10), (1.36, 2.24), (1.40, 2.26), (1.40, 2.38), (1.54, 2.46), (1.54, 2.54), (1.36, 2.58), (0.98, 2.58)], st, n=150, smooth=False)
    lathe("Bd", [(1.385, 2.27), (1.43, 2.28), (1.43, 2.36), (1.385, 2.37)], red(), n=140)
    v = np.linspace(0, np.pi / 2, 60)[:, None]
    u = np.linspace(0, 2 * np.pi, 320, endpoint=False)[None]
    k = 1.24 * (1 + 0.012 * np.abs(np.sin(u * 8)))
    grid("Dome", np.stack([k * np.sin(v) * np.cos(u), k * np.sin(v) * np.sin(u), 2.56 + 1.02 * np.cos(v) + 0 * u], -1), dm, cu=True, hd="v")
    lathe("Lan", [(0.20, 3.54), (0.22, 3.60), (0.14, 3.66), (0.10, 3.78), (0.001, 3.80)], st, n=40)
    ball("Fin", A(0, 0, 3.88), 0.11, st, n=16)
    lathe("Alt", [(0.34, 0.48), (0.34, 0.56), (0.22, 0.62), (0.20, 1.00), (0.32, 1.08), (0.32, 1.16), (0.001, 1.16)], st, n=50)
    flat_star("Star", A(0, -0.05, 1.56), 0.44, br, half=0.07)
