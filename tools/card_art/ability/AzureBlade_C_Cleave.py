# -*- coding: utf-8 -*-
"""공간 가르기 — 가운데가 갈라져 양쪽으로 젖혀진 포렴(노렌). 가른 틈으로 바람이 지난다"""
import numpy as np
from lib import ball, grid, lathe, mat, noise3, sstep, tube
from props import A, basis, look, marks, pen, red, wood


def build():
    look(el=6, side=0.73, fill=0.86, ground=False)
    cl = mat("Cloth", 0.40, 0.8, hd=True, sep=0.92, crease=False)
    pat = mat("Pat", 1.0, 0.9, hd=True, sep=1.1, crease=False)
    pole = wood("Pole", 0.55, axis=(1, 0, 0), sep=0.85)
    X = basis(A(1, 0, 0), A(0, 0, 1))
    lathe("Rod", [(0.001, -2.35), (0.095, -2.35), (0.095, 2.35), (0.001, 2.35)], pole, n=40, at=(0, 0, 1.55), R=X)
    for s in (-1, 1):
        lathe("Cap%d" % s, [(0.001, -0.12), (0.12, -0.10), (0.16, 0), (0.12, 0.10), (0.001, 0.12)], pole, n=40, at=(s * 2.40, 0, 1.55), R=X)
    H = 2.85
    for s in (-1, 1):
        u, t = np.meshgrid(np.linspace(0, 1, 170), np.linspace(0, 1, 170))        # u 0 = 바깥, 1 = 가운데 틈
        blow = sstep(0.02, 1, t) * u ** 1.6                                      # 틈 쪽 자락이 밖으로 젖혀진다
        x = 2.05 - 1.98 * u + 0.95 * blow
        z = 1.42 - H * t + 0.75 * blow * t
        y = -0.95 * blow * np.sin(np.pi * np.clip(t * 0.8 + 0.1, 0, 1)) - 0.09 * np.sin(u * 15 + t * 1.5) * t + 0.05 * noise3(np.stack([u * 3, t * 3, 0 * u + s], -1), 1, 3) * t
        P = np.stack([s * x, y, z], -1)
        o = grid("Cl%d" % s, P, cl, hd="v", solid=0.02)
        o.data.materials.append(pat)
        from lib import grid_faces
        F = grid_faces(170, 170)
        qx, qz = (u - 0.52) * 1.98, (t - 0.52) * H
        r = np.hypot(qx, qz)
        m = ((r < 0.62) & (r > 0.46)) | (r < 0.24) | (np.abs(t - 0.93) < 0.018)     # 염색 무늬: 고리와 점, 밑단 줄
        o.data.polygons.foreach_set("material_index", (m.ravel()[F].sum(1) >= 2).astype(np.int32))
        for k in range(5):                         # 막대에 꿴 고리 끈
            xx = s * (0.22 + 0.42 * k)
            a = np.linspace(0, 2 * np.pi, 40)
            tube("Lp%d%d" % (s, k), np.stack([xx + 0 * a, 0.13 * np.cos(a), 1.53 + 0.17 * np.sin(a)], -1), 0.055, red("R%d%d" % (s, k)) if k in (0, 4) else cl, n=8, closed=False)

    def draw(B):
        for q, w in (([(0.0, 1.15), (0.02, 0.2), (-0.02, -0.8), (0.0, -1.55)], 13), ([(-0.16, 0.45), (-0.18, -0.35), (-0.26, -1.05)], 7), ([(0.15, 0.25), (0.18, -0.5), (0.28, -1.2)], 7)):
            pen(B, [(x, -0.3, z) for x, z in q], (1, w, w, 1))
    return marks(draw)
