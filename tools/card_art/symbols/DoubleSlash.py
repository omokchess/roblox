# -*- coding: utf-8 -*-
"""횡베기 — 가로로 잘려 위아래가 어긋난 둥근 방패"""
import numpy as np
from carve import A, cap, sdf, shard, smin
from lib import OPT, fbm3, lathe, mat, noise3, rot, sstep, tube, unit

RAD = 2.1


def shield(P):
    """볼록한 둥근 방패(앞 = -y): 두꺼운 판, 말린 테, 네 줄 쇠띠, 가운데 배꼽쇠"""
    r = np.hypot(P[:, 0], P[:, 2])
    front = -0.62 * np.sqrt(np.clip(1 - (r / (RAD * 1.22)) ** 2, 0, 1)) - 0.0           # 앞면 높이(y)
    y = P[:, 1] - front
    plate = np.maximum(np.abs(y - 0.12) - 0.12, r - RAD) * 0.85
    f = np.minimum(plate, np.hypot(r - RAD, y - 0.10) - 0.19)                            # 테
    f = np.minimum(f, np.hypot(r - 1.36, y - 0.02) - 0.075)                              # 안쪽 둥근 띠
    a = np.arctan2(P[:, 2], P[:, 0]) + np.pi / 4
    k = np.round(a / (np.pi / 2)) * np.pi / 2
    off = r * np.sin(a - k)
    band = np.maximum(np.maximum(np.abs(off) - 0.15, np.abs(y) - 0.05), np.maximum(r - RAD, 0.5 - r))
    f = np.minimum(f, band)
    boss = np.linalg.norm((P - A(0, front.min() + 0.02, 0)) / A(1, 0.78, 1), axis=-1) - 0.56
    f = np.minimum(f, np.maximum(boss * 0.8, y - 0.2))
    f = np.minimum(f, np.maximum(np.abs(y + 0.02) - 0.07, r - 0.78))                     # 배꼽쇠 받침
    return smin(f, cap(P, (0, front.min() - 0.35, 0), (0, front.min() - 0.72, 0), 0.16, 0.02), 0.06)


def build():
    OPT.update(el=20, az=-20, lens=75, sep=11.5, ground=False, fill=0.95, gamma=1.0, sky=0.95, amb=0.4, crease=0.13)
    steel = mat("Steel", 0.60, 0.36, 0.7, axis=unit([0.10, 1, 0.12]))
    paint = mat("Paint", 0.36, 0.6, red=True, sep=0.8, axis=unit([0.10, 1, 0.12]), crease=False)
    rivet = mat("Rivet", 0.85, 0.3, 0.6, sep=0.7)
    ray = mat("Ray", 0.0, 1.0, hatch=False, line=0.5, crease=False)

    slope = lambda P: P[:, 2] - 0.05 * P[:, 0] - 0.012 * noise3(P, 3.0, 4)              # 칼이 지나간 결(거의 곧다)
    tilt = rot((1, 0, 0), -16)                                                           # 위가 뒤로 누움
    for s, nm, R, t in ((1, "Up", rot((0, 1, 0), 9) @ tilt, A(0.46, -0.10, 0.42)), (-1, "Low", rot((0, 1, 0), -4) @ tilt, A(-0.30, 0, -0.16))):
        # 칼자국 긁힘 둘과 우그러진 자리
        def f(P):
            g = np.maximum(shield(P) + 0.010 * fbm3(P, 1.6, 2, 3), -s * slope(P))
            for a, b, w in (((-1.5, 0, 1.15), (-0.7, 0, 0.75), 0.05), ((0.75, 0, -1.6), (1.35, 0, -0.75), 0.055), ((0.62, 0, 1.65), (1.0, 0, 1.12), 0.04)):
                q = P * [1, 0, 1]
                d = cap(q, a, b, w, 0.01)
                g = np.maximum(g, -np.maximum(d, P[:, 1] + 0.36 + 0.0 * d))
            return g

        lo, hi = A(-2.4, -1.5, -0.12 if s > 0 else -2.4), A(2.4, 0.5, 2.4 if s > 0 else 0.12)
        sdf("Half" + nm, f, lo, hi, 0.018, steel, disp=lambda V: 0.016 * np.clip(fbm3(V, 2.4, 7, 3), 0, 1), m2=paint,
            pick=lambda V: (np.abs(np.hypot(V[:, 0], V[:, 2]) - 1.36) < 0.10) & (V[:, 1] < -0.2) & (s * slope(V) > 0.03), R=R, at=t)
        for k in range(16):                                                              # 테의 징
            w = 2 * np.pi * (k + 0.5) / 16
            p = A(1.74 * np.cos(w), 0, 1.74 * np.sin(w))
            if s * slope(p[None])[0] < 0.12:
                continue
            p[1] = -0.62 * np.sqrt(1 - (1.74 / (RAD * 1.22)) ** 2)
            lathe("Rv%s%d" % (nm, k), [(0.115, 0.03), (0.11, -0.02), (0.07, -0.07), (0.002, -0.085)], rivet, n=24, R=R @ rot((1, 0, 0), -90), at=R @ p + t)
    # 칼이 지나간 자리: 양 끝으로 빠지는 곧은 획
    for k, (x0, x1, z0, z1) in enumerate(((-3.35, -2.55, -0.09, -0.06), (2.55, 3.45, 0.20, 0.24))):
        tube("Cut%d" % k, np.array([(x0 + (x1 - x0) * u, -0.2, z0 + (z1 - z0) * u) for u in np.linspace(0, 1, 12)]), np.interp(np.linspace(0, 1, 12), [0, 0.8, 1] if k == 0 else [0, 0.2, 1], [0.003, 0.028, 0.004] if k == 0 else [0.004, 0.028, 0.003]), ray, n=8)
    for k, (x, y, z, r) in enumerate(((2.45, -0.6, 0.55, 0.12), (2.75, -0.5, -0.12, 0.09), (-2.45, -0.6, 0.30, 0.11), (-2.75, -0.5, -0.45, 0.08), (2.25, -0.8, -0.38, 0.07))):
        shard("Chip%d" % k, (x, y, z), r, steel, 60 + k, sq=(1, 0.5, 0.7))
