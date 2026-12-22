# -*- coding: utf-8 -*-
"""절제 — 접은 천 위에 엎어 놓은 술잔(오늘은 더 들지 않는다). 천 가장자리에 붉은 줄"""
import numpy as np
from lib import grid, lathe, mat, noise3, rot
from props import A, look


def build():
    look(el=19, side=0.70, fill=0.93)
    pew = mat("Pewter", 0.70, 0.28, 0.75, axis=(0, 0, 1), sep=0.9)
    lin = mat("Linen", 0.90, 0.9, axis=(0.3, 1, 0.2), sep=1.05, crease=False)
    red = mat("Hem", 0.36, 0.8, axis=(1, 0.3, 0.2), red=True, sep=0.8, crease=False)
    # 접은 천 네 겹: 겹마다 조금 어긋나고 앞쪽은 접힌 둥근 등
    u, v = np.meshgrid(np.linspace(-1, 1, 200), np.linspace(-1, 1, 160))
    for k, (g, dx, dy, W, D) in enumerate(((-17, 0.05, 0.0, 1.72, 1.20), (-15, -0.02, 0.02, 1.66, 1.17), (-18, 0.03, -0.01, 1.68, 1.15), (-16, 0, 0, 1.64, 1.14))):
        R = rot((0, 0, 1), g)
        X, Y = u * W, v * D
        w = 0.018 * noise3(np.stack([X * 1.5, Y * 1.5, 0 * X + k], -1), 1, 3 + k)
        edge = np.maximum(np.abs(u), np.abs(v)) ** 14
        Z = 0.075 + 0.085 * k + w * (1 + k) * 0.7 - 0.045 * edge
        P = np.stack([X + dx, Y + dy, Z], -1)
        o = grid("Cloth%d" % k, P @ R.T, lin, solid=0.06)
        if k == 3:
            from lib import grid_faces
            o.data.materials.append(red)
            m = np.maximum(np.abs(u) * W - (W - 0.22), np.abs(v) * D - (D - 0.22))
            F = grid_faces(*u.shape)
            o.data.polygons.foreach_set("material_index", ((np.abs(m) < 0.035).ravel()[F].sum(1) >= 3).astype(np.int32))
    # 엎은 잔: 입이 아래, 굽이 위
    Z = 0.36
    cup = [(0.84, 0.0), (0.88, 0.02), (0.88, 0.08), (0.85, 0.12), (0.88, 0.45), (0.86, 0.80), (0.74, 1.12), (0.50, 1.38), (0.24, 1.52), (0.15, 1.60), (0.12, 1.74), (0.20, 1.86), (0.24, 1.95), (0.20, 2.04), (0.11, 2.14), (0.10, 2.40),
           (0.14, 2.56), (0.30, 2.68), (0.58, 2.76), (0.70, 2.80), (0.72, 2.86), (0.68, 2.90), (0.52, 2.90), (0.46, 2.87), (0.001, 2.86)]
    lathe("Cup", cup, pew, n=170, at=(0, 0, Z))
    for z in (0.52, 0.62):
        lathe("Line%g" % z, [(0.87, z - 0.02), (0.905, z), (0.87, z + 0.02)], pew, n=150, at=(0, 0, Z))
