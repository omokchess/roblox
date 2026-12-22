# -*- coding: utf-8 -*-
"""송진 — 활 자국이 팬 둥근 송진 한 덩이. 붉은 헝겊에 싸 두고 쓴다"""
import numpy as np
from carve import sdf
from lib import grid, lathe, mat, noise3, rock, sstep, tube
from props import basis, unit, red, look, A, brass, rot


def build():
    look(el=40, side=0.68, fill=0.90)
    ro = mat("Ros", 0.74, 0.12, 0.05, axis=(0, 0, 1), sep=0.95)
    tn = brass("Tin", 0.80, sep=0.85)
    cl = mat("Cl", 0.90, 0.9, axis=(0.6, 1, 0.3), sep=1.15, crease=False)
    rd = red()
    x, y = np.meshgrid(np.linspace(-1, 1, 160), np.linspace(-1, 1, 160))
    e = np.maximum(np.abs(x), np.abs(y))
    h = 0.05 + 0.26 * sstep(0.45, 1.0, e) * (0.5 + 0.5 * np.sin(5.2 * np.arctan2(y, x) + 1.0)) + 0.04 * noise3(np.stack([x * 3, y * 3, 0 * x], -1), 1, 4)
    k = 1.75 * (1 + 0.05 * noise3(np.stack([x * 2, y * 2, 0 * x + 5], -1), 1, 2))
    Rz = rot((0, 0, 1), 38)
    P = np.stack([x * k, y * k, h], -1) @ Rz.T
    grid("Cloth", P, cl, solid=0.03)
    ring = np.vstack([P[4, 4:-4], P[4:-4, -5], P[-5, 4:-4][::-1], P[4:-4, 4][::-1]])
    tube("Hem", ring + A(0, 0, 0.03), 0.045, rd, closed=True, n=8)
    c = A(0, 0, 0.12)
    lathe("Tin", [(0.001, 0), (1.24, 0), (1.28, 0.05), (1.28, 0.50), (1.32, 0.54), (1.28, 0.60), (1.20, 0.58), (1.18, 0.10)], tn, n=130, at=c)

    def cake(P):
        x, y, z = P.T
        d = np.maximum(np.hypot(x, y) - 1.12 + 0.5 * np.maximum(z - 0.72, 0), np.abs(z - 0.42) - 0.42)
        d = np.maximum(d, np.hypot(x, y) + z - 1.86)
        u = x * np.cos(0.6) + y * np.sin(0.6)
        for q, dp in ((0.05, 0.13), (0.42, 0.08), (-0.30, 0.09), (-0.62, 0.06)):          # 활이 지나간 골
            w = -x * np.sin(0.6) + y * np.cos(0.6) - q
            d = np.maximum(d, -(np.hypot(w, z - 0.84 - 0.10 + dp * 0.2) - dp))
        chip = np.linalg.norm(P - A(0.92, -0.72, 0.80), axis=-1) - 0.30
        return np.maximum(d, -chip)
    sdf("Cake", cake, A(-1.2, -1.2, -0.03), A(1.2, 1.2, 0.92), 0.0135, ro, at=c + A(0, 0, 0.06))
    # 뒤에 기대 세운 뚜껑
    ld = unit(A(-0.25, -0.80, 0.55))
    lathe("Lid", [(0.001, 0.0), (0.95, 0.0), (1.02, 0.04), (1.05, 0.12), (1.26, 0.13), (1.32, 0.10), (1.34, 0.0), (1.34, -0.26), (1.28, -0.28)], tn, n=130, at=(0.75, 1.75, 1.12), R=basis(ld, A(1, 0, 0)))
    lathe("LidRg", [(0.60, 0.01), (0.64, 0.05), (0.68, 0.01)], tn, n=100, at=(0.75, 1.75, 1.12), R=basis(ld, A(1, 0, 0)))
    for i, (px_, py_, r) in enumerate(((1.55, -1.15, 0.13), (1.25, -1.40, 0.08), (1.75, -0.85, 0.07))):
        rock("Ch%d" % i, (px_, py_, 0.20 + r * 0.6), r, ro, 4 + i)
