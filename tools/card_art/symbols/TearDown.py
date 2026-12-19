# -*- coding: utf-8 -*-
"""허물다 — 벽은 다 무너지고 문틀만 남은 폐허"""
import numpy as np
from carve import A, box, brick, planes, rough, sdf, shard, stone_mats
from lib import OPT, fbm3, grid, mat, rot, seg_dist, spline, sstep, unit


def build():
    OPT.update(el=12, az=-16, lens=75, sep=11.5, fill=0.97, gamma=0.95, sky=0.65, amb=0.45, crease=0.12)
    stone, broken, black = stone_mats()
    ax = unit([0.3, 0.9, 0.6])
    ba, bb, bc = (mat("Brick%d" % k, v, 0.9, axis=ax) for k, v in enumerate((0.58, 0.42, 0.76)))
    cloth = mat("Rag", 0.32, 0.8, hd=True, red=True, sep=0.85, crease=False)
    rng = np.random.default_rng(6)

    def slab(name, at, size, seed, R=None, cuts=(), crack=None, m=stone):
        h = A(*size) / 2

        def f(P):
            g = planes(P, box(P, h, 0.035), cuts)
            if crack:
                dd, t = seg_dist(P[:, [0, 2]], crack)
                g = np.maximum(g, -np.maximum(dd - 0.035 * (1.1 - t), P[:, 1] + 0.05))
            return g + 0.02 * fbm3(P + seed, 1.8, seed, 3)

        sdf(name, f, -h - 0.1, h + 0.1, 0.021, m, disp=lambda V: rough(V + seed, seed, 0.028, 0.006, 0.32), R=R, at=at)

    # 문틀: 다듬은 큰 돌 셋씩 쌓은 기둥 + 주춧돌 + 처마 달린 인방
    for s in (-1, 1):
        x = s * 1.12
        slab("Foot%d" % s, (x, 0, 0.52), (0.82, 0.86, 0.30), 3 + s)
        z = 0.67
        for k, hh in enumerate((1.02, 0.86, 1.10) if s < 0 else (0.88, 1.12, 0.98)):
            c = [((s * 1, -0.8, (-1) ** k * 0.5), 0.50)] if (k + s) % 2 else [((-s * 0.8, -1, 0.9), 0.70)]
            slab("Jamb%d_%d" % (s, k), (x + rng.normal(0, 0.018), rng.normal(0, 0.02), z + hh / 2), (0.60, 0.66, hh - 0.03), 10 + k + s * 4, R=rot((0, 1, 0), rng.normal(0, 0.7)), cuts=c)
            z += hh
    slab("Lintel", (0.03, 0, 3.94), (3.30, 0.78, 0.56), 21, R=rot((0, 1, 0), 2.2), cuts=[((1, -0.4, 0.8), 1.52), ((-1, -0.7, -0.6), 1.62)],
         crack=[(0.30, 0.34), (0.22, 0.12), (0.36, -0.02), (0.28, -0.34)])
    slab("Cornice", (-0.22, -0.04, 4.33), (3.05, 0.98, 0.20), 23, R=rot((0, 1, 0), 2.2), cuts=[((1, -0.3, 0.3), 1.28)])
    # 디딤돌 두 단
    slab("Step1", (0, -0.55, 0.11), (3.5, 1.9, 0.22), 31, cuts=[((1, -1, 0), 1.75)])
    slab("Step2", (0, -0.25, 0.30), (2.9, 1.25, 0.18), 33)

    # 양옆에 남은 벽돌 토막(줄마다 남은 길이, 손 좌표): 문틀에 붙어 계단처럼 무너져 내린다
    BW, BH, G = 0.72, 0.30, 0.035
    n = 0
    for s, reach in ((-1, (1.75, 1.80, 1.45, 1.10, 0.95, 0.75, 0.40, 0.36)), (1, (1.70, 1.35, 1.40, 0.80, 0.42))):
        for j, L in enumerate(reach):
            x = 0.0
            first = True
            while x < L - 0.12:
                l = BW / 2 if first and j % 2 else BW
                first = False
                l = min(l, max(0.22, L - x))
                c = s * (1.45 + x + l / 2)
                end = x + l > L - 0.3
                brick("W%d" % n, A(c, 0.04 + rng.normal(0, 0.015), 0.16 + (BH + G) * j), (l, 0.50, BH), (ba, bb, bc, ba)[rng.integers(4)], 200 + n,
                      R=rot((0, 1, 0), rng.normal(0, 5 if end else 0.8)) @ rot((0, 0, 1), rng.normal(0, 8 if end else 1)), vox=0.024, chip=0.13 if end else 0.08)
                x += l + G
                n += 1

    # 인방에 걸린 채 찢겨 나부끼는 붉은 천
    c = spline([(-0.62, -0.42, 3.72), (-0.60, -0.50, 3.30), (-0.42, -0.58, 2.80), (-0.50, -0.50, 2.25), (-0.18, -0.60, 1.70)], 140)
    s = np.linspace(0, 1, 140)[:, None]
    t = np.linspace(-1, 1, 70)[None]
    w = 0.30 - 0.04 * s
    end = 1 - 0.30 * np.abs(((t * 1.5 + 0.3) % 1) - 0.5) - 0.10 * t                    # 갈가리 찢긴 아랫단
    P = c[:, None] + np.stack([t * w, 0.07 * np.sin(t * 5 + s * 4) * sstep(0, 0.3, s) + 0 * t, -0.03 * np.abs(t) * s], -1)
    grid("Rag", P, cloth, hd="v", solid=0.015, keep=(s < end) & ~((np.abs(t - 0.45 - 0.1 * s) < 0.10 * sstep(0.45, 1.0, s)) & (s > 0.45)))

    # 흩어진 잔해(손 좌표)
    for k, (x, y, z, l, a1, a2, m) in enumerate(((-1.95, -1.35, 0.16, 0.72, 4, 25, ba), (-2.75, -0.85, 0.16, 0.6, -6, -20, bc), (2.15, -1.15, 0.16, 0.72, 5, -28, bb), (2.95, -0.6, 0.16, 0.55, 0, 30, ba),
                                                 (-2.35, -1.05, 0.42, 0.62, 16, 50, bb), (0.75, -1.95, 0.15, 0.6, 0, 18, bc), (-3.25, -0.3, 0.15, 0.5, 0, 10, bb))):
        brick("Fall%d" % k, (x, y, z), (l, 0.46, BH), m, 400 + k, R=rot((0, 0, 1), a2) @ rot((0, 1, 0), a1), vox=0.024, chip=0.10)
    for k, (x, y, z, r) in enumerate(((1.45, -1.85, 0.13, 0.24), (-0.75, -2.0, 0.10, 0.18), (2.75, -1.5, 0.09, 0.15), (-1.35, -1.95, 0.07, 0.12), (3.35, -0.9, 0.09, 0.15), (-2.5, -1.7, 0.08, 0.13), (0.15, -0.6, 0.47, 0.13))):
        shard("Chip%d" % k, (x, y, z), r, stone, 60 + k)
