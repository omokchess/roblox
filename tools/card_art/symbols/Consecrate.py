# -*- coding: utf-8 -*-
"""축성 — 벽돌 제단 위 성수 대접, 떨어지는 물방울 하나와 퍼지는 물결"""
import numpy as np
from carve import A, box, brick, planes, scoops, sdf, shard, stone_mats
from lib import OPT, ball, fbm3, grid, lathe, mat, mesh, rot, spline, sstep, tube, unit


def build():
    OPT.update(el=27, az=-18, lens=75, sep=11.5, fill=0.97, gamma=1.0, sky=0.8, amb=0.42, crease=0.12)
    stone, broken, black = stone_mats()
    ba, bb = (mat("Brick%d" % k, v, 0.9, axis=unit([0.3, 0.9, 0.6])) for k, v in enumerate((0.60, 0.44)))
    mortar = mat("Mortar", 0.14, 1.0, crease=False)
    silver = mat("Silver", 0.62, 0.28, 0.75, hd=True, sep=0.85)
    water = mat("Water", 0.50, 0.12, 0.2, hd=True, sep=0.9)
    dropm = mat("Drop", 0.80, 0.15, axis=(0, 0, 1), sep=0.75)
    cloth = mat("Stole", 0.86, 0.8, hd=True, sep=0.85, crease=False)
    glass = mat("Glass", 0.34, 0.3, red=True, sep=0.7)
    rng = np.random.default_rng(3)

    # 벽돌 세 켜(엇갈려 쌓기): 앞면과 두 옆면
    L, B, Hh = 0.92, 0.46, 0.36
    nx, ny, n = 3.22, 2.0, 0
    for j in range(3):
        z = 0.20 + j * (Hh + 0.045)
        for side in ("front", "right", "left"):
            span = nx if side == "front" else ny
            x = -span / 2
            l0 = L if (j % 2 == 0) == (side == "front") else B
            while x < span / 2 - 0.12:
                l = min(l0, span / 2 - x)
                l0 = L
                c = x + l / 2
                x += l + 0.045
                if side != "front" and c < -ny / 2 + B:
                    continue
                at = {"front": (c, -ny / 2 + B / 2, z), "right": (nx / 2 - B / 2, c, z), "left": (-nx / 2 + B / 2, c, z)}[side]
                brick("B%d" % n, A(*at) + rng.normal(0, 0.012, 3), (l, B, Hh) if side == "front" else (B, l, Hh), (ba, bb, ba)[rng.integers(3)], 500 + n,
                      R=rot((0, 0, 1), rng.normal(0, 1.2)), vox=0.026, chip=0.12)
                n += 1
    a, b, c = nx / 2 - 0.09, ny / 2 - 0.09, 1.22
    mesh("Mortar", [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a, -b, c), (a, -b, c), (a, b, c), (-a, b, c)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mortar, smooth=False)
    # 윗돌: 귀퉁이가 떨어져 나간 두꺼운 판
    top = 1.62
    cuts = [((1, -1, 0.5), 2.10), ((-1, -0.9, -0.6), 2.28), ((1, 0.2, -0.9), 1.60)]
    sdf("Slab", lambda P: planes(P, box(P, (1.86, 1.24, 0.19), 0.035), cuts) + 0.018 * fbm3(P, 2.2, 5, 3), (-2.0, -1.4, -0.3), (2.0, 1.4, 0.3), 0.019, stone,
        disp=lambda V: scoops(V, 0.35, 0.018, 4), at=(0, 0, top - 0.19))

    # 대접: 굽 달린 넓은 은그릇, 테두리에 구슬 무늬
    C = A(0, 0, top)
    prof = [(0.02, 0.02), (0.46, 0.02), (0.50, 0.05), (0.46, 0.10), (0.24, 0.16), (0.19, 0.24), (0.24, 0.31), (0.50, 0.37), (0.86, 0.54), (1.10, 0.80), (1.20, 1.06),
            (1.30, 1.10), (1.31, 1.15), (1.24, 1.17), (1.13, 1.12), (1.10, 1.02), (1.04, 0.86)]
    lathe("Bowl", prof, silver, n=180, at=C, smooth_prof=150)
    for k in range(40):
        w = 2 * np.pi * k / 40
        ball("Bead%d" % k, C + A(1.20 * np.cos(w), 1.20 * np.sin(w), 0.985), 0.070, glass, 14)
    # 물: 방울이 떨어진 자리에서 번지는 둥근 물결
    r = np.linspace(0.001, 1.10, 260)[:, None]
    th = np.linspace(0, 2 * np.pi, 220, endpoint=False)[None]
    h = 0.060 * np.cos(r * 24) * np.exp(-r * 1.5) * sstep(0, 0.1, r) + 0.15 * np.exp(-(r / 0.085) ** 2)
    grid("Water", np.stack([r * np.cos(th), r * np.sin(th), 1.03 + h + 0 * th], -1) + C, water, cu=True, hd="u")
    q = np.linspace(0, 1, 60)
    tube("Drop", np.stack([0 * q, 0 * q, 2.60 - 0.78 * q], -1) + C, np.interp(q, [0, 0.3, 0.55, 0.75, 0.90, 0.97, 1], [0.008, 0.07, 0.165, 0.215, 0.18, 0.10, 0.02]), dropm, n=48)

    # 흰 영대: 윗돌을 넘어 앞으로 늘어진 좁은 천
    c = spline([(0, 0.9, top + 0.012), (0, 0.0, top + 0.012), (0, -1.10, top + 0.014), (0, -1.262, top - 0.02), (0, -1.29, top - 0.35), (0, -1.28, top - 0.80), (0, -1.30, top - 1.12)], 160)
    t = np.linspace(-1, 1, 41)
    s = np.linspace(0, 1, 160)[:, None]
    P = c[:, None] + np.stack([0.98 + t * (0.21 + 0.05 * sstep(0.7, 1.0, s)) + 0.02 * np.sin(s * 9), -0.030 * np.sin(t * 5.0 + 0.6) * sstep(0.62, 0.9, s), 0 * t * s], -1)
    grid("Stole", P, cloth, hd="v", solid=0.022)
    for k in range(9):
        x = 0.745 + 0.47 * k / 8
        tube("Fr%d" % k, np.array([(x, -1.30, top - 1.10), (x + 0.01, -1.31, top - 1.22), (x, -1.30, top - 1.30)]), [0.022, 0.022, 0.012], cloth, n=6)
    for k, (x, y, z, rr) in enumerate(((1.85, -1.55, 0.1, 0.17), (2.2, -1.1, 0.07, 0.11), (-1.75, -1.5, 0.09, 0.14))):
        shard("Chip%d" % k, (x, y, z), rr, stone, 80 + k)
