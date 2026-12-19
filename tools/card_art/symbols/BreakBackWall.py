# -*- coding: utf-8 -*-
"""뒷벽 허물기 — 가운데가 뚫린 벽돌 벽, 구멍으로 새는 빛"""
import numpy as np
from carve import A, brick, shard, stone_mats
from lib import OPT, mat, mesh, rot, tube, unit


def build():
    OPT.update(el=9, az=-12, lens=70, sep=11.5, fill=0.97, gamma=0.9, sky=0.5, amb=0.45, crease=0.13)
    ax = unit([0.3, 0.9, 0.6])
    a_, b_, c_ = (mat("Brick%d" % k, v, 0.9, axis=ax) for k, v in enumerate((0.60, 0.42, 0.78)))
    mortar = mat("Mortar", 0.16, 1.0, axis=ax, crease=False)
    redm = mat("RedBrick", 0.34, 0.85, axis=ax, red=True, sep=0.9)
    ray = mat("Ray", 0.0, 1.0, hatch=False, line=0.34, crease=False)
    stone = stone_mats()[0]
    rng = np.random.default_rng(4)
    BW, BH, BD, G, cz = 0.98, 0.42, 0.62, 0.055, 2.45
    # 손 좌표: 줄마다 벽의 왼쪽·오른쪽 끝, 구멍의 왼쪽·오른쪽 끝
    left = [-3.15, -3.10, -3.05, -2.70, -2.95, -2.55, -2.75, -2.30, -2.45, -2.00, -1.60]
    right = [3.20, 3.05, 3.15, 2.95, 2.60, 2.85, 2.45, 2.65, 2.20, 2.30, 1.10]
    hl = [None, None, -0.55, -1.05, -1.30, -1.42, -1.22, -1.05, -0.62, None, None]
    hr = [None, None, 0.35, 0.95, 1.18, 1.30, 1.36, 0.95, 0.40, None, None]
    n = 0
    for j in range(11):
        z = (BH + G) * (j + 0.5)
        x = -4 * (BW + G) + (j % 2) * (BW + G) / 2
        while x < 3.6:
            x0, x1 = x - BW / 2, x + BW / 2
            x += BW + G
            if x0 < left[j] - 0.3 or x1 > right[j] + 0.3:
                continue
            if hl[j] is not None:
                o0, o1 = hl[j], hr[j]
                if x0 > o0 - 0.30 and x1 < o1 + 0.30:
                    continue
                if x1 > o0 and x0 < o0:
                    x1 = min(x1, o0 + 0.05)
                elif x0 < o1 and x1 > o1:
                    x0 = max(x0, o1 - 0.05)
            if x1 - x0 < 0.2:
                continue
            c = (x0 + x1) / 2
            near = np.hypot(c / 1.6, (z - cz) / 1.5) if hl[j] is not None else 9
            loose = max(0, 1.35 - near) * 0.5                                  # 구멍 가까이는 흔들려 틀어졌다
            R = rot((0, 1, 0), rng.normal(0, 1.0 + 7 * loose)) @ rot((0, 0, 1), rng.normal(0, 1.5 + 10 * loose))
            brick("B%d" % n, A(c, rng.normal(0, 0.03) - 0.10 * loose, z), (x1 - x0, BD, BH), (a_, b_, c_, a_)[rng.integers(4)], 100 + n, R=R, vox=0.030, chip=0.13 + 0.10 * loose)
            n += 1
        # 줄눈: 벽돌 사이로만 보이는 어두운 속판
        for p, q in [(left[j] + 0.25, right[j] - 0.25)] if hl[j] is None else [(left[j] + 0.25, hl[j] - 0.15), (hr[j] + 0.15, right[j] - 0.25)]:
            z0, z1 = z - (BH + G) / 2, z + (BH + G) / 2
            V = [(p, -0.2, z0), (q, -0.2, z0), (q, -0.2, z1), (p, -0.2, z1), (p, 0.2, z0), (q, 0.2, z0), (q, 0.2, z1), (p, 0.2, z1)]
            mesh("Mortar", V, [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7)], mortar, smooth=False).pass_index = 9000
    # 새는 빛: 구멍 한가운데에서 퍼지는 가는 줄(길고 짧게 번갈아)
    c0 = A(0.0, -0.75, cz)
    for k in range(30):
        w = 2 * np.pi * (k + 0.35 * np.sin(k * 2.3)) / 30
        d = A(np.cos(w), -0.15, np.sin(w))
        r0 = (0.50, 0.80, 0.62)[k % 3]
        r1 = r0 + (0.72, 0.34, 0.50)[k % 3]
        tube("Ray%d" % k, np.array([c0 + d * (r0 + (r1 - r0) * t) for t in (0, 0.3, 0.7, 1)]), [0.004, 0.012, 0.010, 0.003], ray, n=6)
    # 안쪽에서 밀려 떨어지는 벽돌들
    brick("Red", A(0.35, -1.15, 1.02), (BW, BD, BH), redm, 7, R=rot((0, 1, 0), 34) @ rot((1, 0, 0), 25) @ rot((0, 0, 1), 18), vox=0.024, chip=0.07)
    for k, (x, y, z, l, ry, rz, m) in enumerate(((-0.95, -1.35, 0.22, 0.95, 4, 24, a_), (0.35, -1.75, 0.21, 0.7, 0, -32, c_), (1.55, -1.25, 0.24, 1, -8, 12, b_),
                                                 (-2.2, -1.3, 0.20, 0.6, 0, -14, a_), (-0.30, -1.15, 0.52, 0.9, 14, -20, b_))):
        brick("Fall%d" % k, (x, y, z), (BW * l, BD, BH), m, 300 + k, R=rot((0, 0, 1), rz) @ rot((0, 1, 0), ry), vox=0.026, chip=0.09)
    for k, (x, y, z, r) in enumerate(((-1.6, -1.95, 0.09, 0.15), (1.15, -2.1, 0.08, 0.14), (2.3, -1.6, 0.1, 0.17), (-0.25, -2.2, 0.06, 0.10), (-0.35, -1.0, 1.35, 0.10), (0.95, -1.0, 1.55, 0.08))):
        shard("Chip%d" % k, (x, y, z), r, stone, 60 + k)
