# -*- coding: utf-8 -*-
"""역수 발도 — 받은 만큼 채워지면 반대로 튕겨 돌을 치는 정원의 대나무 방아(시시오도시). 물은 그리지 않는다"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, rock, rot, spline, tube, unit
from props import A, arcs, basis, look, marks, red


def build():
    look(el=12, side=0.67, fill=0.90)
    bam = mat("Bamboo", 0.78, 0.45, hd=True, sep=0.95)
    post = mat("Post", 0.42, 0.7, hd=True, sep=0.85)
    ink = mat("Hole", 0.02, 1.0, axis=(0, 0, 1), crease=False)
    st = mat("Stone", 0.60, 0.95, axis=(0.25, 0.9, 0.55), sep=0.95)
    d = unit(A(0.86, 0, 0.50))                    # 주둥이는 오른쪽 위로 들리고 엉덩이가 왼쪽 돌을 쳤다
    C = A(0.10, 0, 1.75)
    R = basis(d, A(0, -1, 0))
    r = 0.30
    lathe("Tube", [(0.001, -2.05), (r, -2.05), (r + 0.01, -1.98), (r, -1.9), (r, -0.92), (r + 0.045, -0.88), (r + 0.045, -0.82), (r, -0.78), (r, 0.40), (r + 0.045, 0.44), (r + 0.045, 0.50), (r, 0.54), (r, 1.55)], bam, n=80, at=C, R=R)
    # 비스듬히 깎은 주둥이
    a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    from lib import grid
    rows = [np.stack([k * np.cos(a), k * np.sin(a), 1.55 + (0.42 + 0.42 * np.sin(a)) * t], -1) for k, t in ((r, 0), (r, 0.5), (r, 1), (r * 0.82, 1), (r * 0.8, 0.6))]
    grid("Lip", np.array(rows) @ R.T + C, bam, cu=True, hd="u")
    lathe("In", [(r * 0.8, 1.72), (0.001, 1.72)], ink, n=40, at=C, R=R)
    for s in (-1, 1):
        x = np.array([(0.10, s * 0.52, 0), (0.10, s * 0.52, 1.2), (0.10, s * 0.52, 2.55)])
        tube("Post%d" % s, x, 0.125, post, n=20)
        for z in (0.7, 1.45, 2.2):
            lathe("Nd%d%g" % (s, z), [(0.12, -0.05), (0.155, 0), (0.12, 0.05)], post, n=30, at=(0.10, s * 0.52, z))
    tube("Pin", np.array([(0.10, -0.80, 1.75), (0.10, 0, 1.75), (0.10, 0.80, 1.75)]), 0.05, post, n=12)
    t = np.linspace(0, 1, 160)
    g = 2 * np.pi * 5 * t
    tube("Bind", np.stack([0.10 + 0.165 * np.cos(g), -0.52 + 0.165 * np.sin(g), 1.60 + 0.30 * t], -1), 0.036, red(), n=8)
    rock("Anvil", (-1.85, 0.0, 0.18), 0.62, st, 4, sq=(1.15, 0.9, 0.7))
    for i, (x, y, k) in enumerate(((-1.05, -0.45, 0.28), (0.85, -0.5, 0.34), (1.45, 0.1, 0.42), (0.55, 0.6, 0.3))):
        rock("St%d" % i, (x, y, 0.08), k, st, 11 + i, sq=(1.2, 1, 0.6))

    def draw(B):
        hit = px(C + d * -2.05 + A(-0.1, -0.2, -0.32))[0]
        rays(B, hit, [(128, 0, 70), (152, 0, 95), (176, 0, 80), (204, 0, 60)], 95, 9)
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.95, -14, 16, 9), (1.70, -16, 8, 6), (1.95, 168, 192, 8)])
    return marks(draw)
