# -*- coding: utf-8 -*-
"""철벽 — 버팀목에 기대 세운 큰 네모 방패(파비스). 가운데가 솟고, 둘레에 징, 앞면에 뾰족한 못, 가로지른 붉은 띠"""
import numpy as np
from lib import ball, grid, lathe, mat, noise3, rot, sstep, tube
from props import A, basis, board, look, unit, wood


def build():
    look(el=13, az=0, side=0.70, fill=0.93)
    oak = wood("Plank", 0.56, axis=(0.05, 0.4, 1), sep=1.05, crease=True)
    red = mat("Band", 0.34, 0.7, axis=(1, 0.2, 0.1), red=True, sep=0.85)
    iron = mat("Iron", 0.34, 0.35, 0.8, hd=True, sep=0.8)
    stud = mat("Stud", 0.78, 0.3, 0.7, sep=0.7)
    prop = wood("Prop", 0.36, axis=(0.1, 1, 0.3))
    W, H = 1.18, 3.5
    T = rot((0, 0, 1), -27) @ rot((1, 0, 0), -9)                  # 오른쪽 옆이 조금 보이게 틀고 뒤로 기댄다

    def surf(x, z):
        """앞면: 세로로 솟은 가운데 골, 양옆은 뒤로 휜다"""
        return -0.20 * np.exp(-(x / 0.26) ** 2) + 0.24 * (x / W) ** 2
    top = lambda x: H - 0.16 * (x / W) ** 2
    x, t = np.meshgrid(np.linspace(-W, W, 241), np.linspace(0, 1, 361))
    z = t * top(x)
    q = (x / W + 1) * 3.5
    gap = np.exp(-((q - np.round(q)) / 0.035) ** 2) * (np.abs(x) > 0.3)          # 널 이음
    y = surf(x, z) + 0.035 * gap + 0.012 * noise3(np.stack([x * 6, z * 0.9, 0 * x], -1), 1, 2)
    inband = np.abs(z - 2.05) < 0.20
    P = np.stack([x, y - 0.018 * inband, z], -1)
    o = grid("Face", P @ T.T, oak, solid=0.13)
    o.data.materials.append(red)
    from lib import grid_faces
    F = grid_faces(*x.shape)
    o.data.polygons.foreach_set("material_index", (inband.ravel()[F].sum(1) >= 3).astype(np.int32))
    # 쇠테와 징
    s = np.linspace(-W, W, 40)
    path = np.vstack([np.stack([s, 0 * s, 0 * s + 0.05], -1), np.stack([0 * s + W, 0 * s, np.linspace(0.05, top(W), 40)], -1), np.stack([s[::-1], 0 * s, top(s[::-1])], -1), np.stack([0 * s - W, 0 * s, np.linspace(top(W), 0.05, 40)], -1)])
    path[:, 1] = surf(path[:, 0], 0) - 0.01
    tube("Rim", path @ T.T, 0.085, iron, closed=True, n=12)
    for i, (sx, sz) in enumerate([(a, b) for b in (0.42, 1.25, 2.85) for a in (-0.92, 0.92)] + [(-0.5, 3.12), (0.5, 3.12), (-0.5, 0.32), (0.5, 0.32)]):
        ball("Stud%d" % i, A(sx, surf(sx, 0) - 0.03, sz) @ T.T, 0.075, stud, n=16)
    # 뾰족한 못(반격의 표): 가운데 하나 크게, 둘레 넷
    for i, (sx, sz, k) in enumerate(((0, 2.05, 1.45), (-0.55, 1.20, 1), (0.55, 1.20, 1), (-0.55, 2.78, 1), (0.55, 2.78, 1))):
        lathe("Spike%d" % i, np.array([(0.15, -0.02), (0.15, 0.03), (0.095, 0.05), (0.085, 0.10), (0.045, 0.40), (0.001, 0.66)]) * k, stud, n=32, at=A(sx, surf(sx, 0) + 0.0, sz) @ T.T, R=basis(T @ A(0, -1, 0), A(1, 0, 0.1)))
    # 버팀목
    a, b = T @ A(0.35, 0.30, 2.5), A(1.60, 1.75, 0.0)
    d = b - a
    board("Prop", (np.linalg.norm(d), 0.19, 0.16), prop, R=basis(d, A(0, 0, 1)) @ np.array([(0, 1.0, 0), (0, 0, 1.0), (1.0, 0, 0)]), at=(a + b) / 2, seed=3)
