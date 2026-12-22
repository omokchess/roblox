# -*- coding: utf-8 -*-
"""집중력의 향상 — 마음을 모아 먹을 가는 벼루. 먹은 벼루에 기대 있고 붓은 붓받침에 누웠다"""
import numpy as np
from carve import box, sdf, smin
from lib import ball, lathe, mat, rot, spline, tube, unit
from props import A, basis, board, brass, look, red


def build():
    look(el=34, side=0.73, fill=0.86)
    st = mat("Slate", 0.34, 0.6, axis=(0.25, 0.9, 0.55), sep=0.92)
    ink = mat("Ink", 0.02, 0.4, axis=(0, 1, 0), sep=0.8, crease=False)
    stick = mat("Stick", 0.16, 0.5, axis=(0.3, 0.2, 1), sep=0.8)
    gilt = brass("Gilt", 0.85, sep=0.75)
    bam = mat("Bamboo", 0.80, 0.4, hd=True, sep=0.9)
    hair = mat("Hair", 0.55, 0.8, hd=True, sep=0.75, crease=False)
    por = mat("Rest", 0.92, 0.3, axis=(0, 0, 1), sep=1.0)
    R = rot((0, 0, 1), 16)
    def slab(P):
        x, y, z = P.T
        d = box(P, A(1.35, 0.95, 0.24), 0.06, at=(0, 0, 0.24))
        well = np.maximum(((np.abs(x / 1.10) ** 4 + np.abs(y / 0.72) ** 4) ** 0.25 - 1) * 0.7, -(z - (0.40 - 0.22 * np.clip((-x - 0.15) / 0.7, 0, 1))))
        return np.maximum(d, -well)
    sdf("Slab", slab, A(-1.45, -1.05, -0.02), A(1.45, 1.05, 0.55), 0.016, st, R=R, at=(-0.35, 0.1, 0))
    board("Pool", (0.62, 1.30, 0.02), ink, R, at=A(-0.35, 0.1, 0) + R @ A(-0.77, 0, 0.30), grain=0, r=0.01)
    # 먹: 네모 막대, 벼루 바닥에 비스듬히 세워 턱에 기댔다
    d = unit(A(0.52, 0.42, 0.80))
    M = basis(d, A(0.6, -0.8, 0))
    b = A(-0.10, 0.05, 0.42)
    board("Stick", (0.40, 0.24, 1.55), stick, M, at=b + d * 0.75, grain=0, r=0.03)
    board("Band", (0.42, 0.26, 0.10), gilt, M, at=b + d * 1.20, grain=0, r=0.02)
    board("Band2", (0.42, 0.26, 0.05), gilt, M, at=b + d * 1.05, grain=0, r=0.02)
    # 붓과 붓받침
    p, q = A(-1.55, -1.42, 0.20), A(1.75, -1.10, 0.42)
    u = unit(q - p)
    tube("Brush", np.linspace(p, q, 20), 0.085, bam, n=18)
    lathe("Hair", [(0.085, 0), (0.12, 0.10), (0.125, 0.26), (0.075, 0.48), (0.001, 0.70)], hair, n=40, at=p, R=basis(-u, A(0, 0, 1)), smooth_prof=40)
    lathe("Fer", [(0.10, -0.12), (0.105, 0.02)], gilt, n=30, at=p, R=basis(-u, A(0, 0, 1)))
    for i, (x, h) in enumerate(((0.92, 0.30), (1.16, 0.42), (1.40, 0.30))):
        ball("Rest%d" % i, (x, -1.17 + 0.03 * i, 0.10), h * 0.62, por, sq=(0.75, 0.8, 1.0))
    tube("Loop", spline([q, q + A(0.18, -0.05, 0.02), q + A(0.30, -0.18, -0.20), q + A(0.16, -0.30, -0.36), q + A(0.02, -0.14, -0.18), q], 40), 0.026, red(), n=8)
