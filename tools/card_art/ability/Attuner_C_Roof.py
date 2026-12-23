# -*- coding: utf-8 -*-
"""두베의 지붕 — 틈을 연 둥근 지붕의 천문대. 그 아래 모두가 든다"""
import numpy as np
from gear import black
from lib import grid, lathe, mat, rot, tube, unit, ball
from props import A, STAND, basis, brass, cutout, look, red, masonry


def build():
    look(el=10, side=0.66, fill=0.95)
    st = mat("Wall", 0.72, 0.9, axis=(0, 0, 1), sep=1.0)
    dome = mat("Dome", 0.62, 0.35, 0.4, hd=True, sep=0.9, crease=False)
    dk = mat("Rib", 0.25, 0.5, 0.4, hd=True, sep=0.8)
    ink = black("In", 0.8)
    r = 1.45
    lathe("Step", [(0.001, 0), (1.72, 0), (1.72, 0.16), (1.58, 0.18), (1.58, 0.32), (1.44, 0.34)], st, n=130, smooth=False)
    lathe("Wall", [(1.38, 0.32), (1.38, 1.60), (1.50, 1.66), (1.58, 1.78), (1.58, 1.88), (1.40, 1.92)], st, n=130)
    lathe("Bd", [(1.385, 1.40), (1.43, 1.42), (1.43, 1.52), (1.385, 1.54)], red(), n=130)
    C = A(0, 0, 1.90)
    M = rot((0, 0, 1), 28)                         # 틈이 앞 오른쪽을 본다
    v = np.linspace(0.005, np.pi / 2, 120)[:, None]
    u = np.linspace(0, 2 * np.pi, 480, endpoint=False)[None]
    D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v) + 0 * u], -1)
    seam = 1 + 0.010 * (np.abs(np.sin(u * 8)) > 0.12)
    keep = ~((np.abs(D[..., 0]) < 0.22) & (D[..., 1] < 0.12) & (D[..., 2] > 0.10))
    grid("Dome", D * r * seam[..., None] @ M.T + C, dome, cu=True, hd="v", keep=keep, solid=0.05)
    ball("In", C, 1.36, ink, n=40)
    for s in (-1, 1):                              # 틈의 두 테
        a = np.linspace(np.radians(8), np.radians(97), 40)
        x = s * 0.23
        k = np.sqrt(1.47 ** 2 - (x * 1.47) ** 2)
        tube("Rb%d" % s, np.stack([0 * a + x * 1.47, -k * np.cos(a), k * np.sin(a)], -1) @ M.T + C, 0.060, dk, n=10)
    d = unit(M @ A(0, -0.82, 0.70))
    T = basis(d, A(0, 0, 1))
    lathe("Tel", [(0.17, 0.9), (0.17, 1.95), (0.22, 1.98), (0.22, 2.20), (0.18, 2.22), (0.16, 2.1)], brass("Tel", 0.85, axis=d), n=60, at=C, R=T)
    lathe("Tl", [(0.17, 2.12), (0.001, 2.14)], ink, n=40, at=C, R=T)
    ball("Top", C + A(0, 0, r + 0.06), 0.10, dk, n=16)
    arch = lambda w, h: [(-w, 0), (w, 0), (w, h)] + [(w * np.cos(t), h + w * np.sin(t)) for t in np.linspace(0.15, np.pi - 0.15, 14)] + [(-w, h)]
    G = rot((0, 0, 1), -22)
    cutout("DrF", arch(0.36, 0.52), 0.05, dk, G @ STAND, at=G @ A(0, -1.40, 0.32), vox=0.012)
    cutout("Dr", arch(0.26, 0.50), 0.05, ink, G @ STAND, at=G @ A(0, -1.45, 0.32), vox=0.012)
    for g in (38, 68):
        W = rot((0, 0, 1), g)
        cutout("Wn%d" % g, arch(0.12, 0.26), 0.05, ink, W @ STAND, at=W @ A(0, -1.38, 0.80), vox=0.010)
