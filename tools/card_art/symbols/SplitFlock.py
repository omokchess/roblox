# -*- coding: utf-8 -*-
"""갈라진 신도 — 마주 선 목자의 지팡이 둘과 후광을 새긴 돌판이 한가운데로 갈라진 모습(짐승 머리는 그리지 않는다)"""
import numpy as np
from carve import A, box, scoops, sdf, shard, stone_mats
from lib import OPT, fbm3, mat, noise3, rot, seg_dist, spline, sstep

W, T, H0, B = 1.75, 0.30, 1.95, 1.20      # 반폭, 반두께, 어깨 높이, 아치 높이
HC = A(0, 2.18)                           # 후광 가운데(x, z)
CROOK = spline([(1.02, 0.30, 0), (1.00, 0.90, 0), (1.02, 1.42, 0), (0.98, 1.76, 0), (0.77, 1.92, 0), (0.54, 1.78, 0), (0.50, 1.52, 0), (0.68, 1.42, 0)], 90)[:, :2]


def outline(x, z):
    """아치 돌판의 앞 윤곽까지 거리(안쪽 음수)"""
    up = (np.hypot(x / W, np.maximum(z - H0, 0) / B) - 1) * B
    return np.where(z > H0, np.maximum(up, np.abs(x) - W), np.abs(x) - W)


def relief(x, z):
    """돋을새김 높이"""
    o = outline(x, z)
    h = 0.055 * sstep(-0.20, -0.17, o)                                                       # 테두리
    r, a = np.hypot(x - HC[0], z - HC[1]), np.arctan2(z - HC[1], x - HC[0])
    ray = np.abs((a / (2 * np.pi) * 16 + 0.5) % 1 - 0.5) * 2 * np.pi / 16 * r                    # 후광 살 열여섯
    h = np.maximum(h, 0.05 * (1 - sstep(0.030, 0.055, ray)) * (r > 0.44) * (r < 0.72) * (o < -0.22))
    d, t = seg_dist(np.stack([np.abs(x), z], -1), CROOK)
    return np.maximum(h, 0.15 * (1 - sstep(0.072, 0.098, d)))


def jag(y, z):
    """갈라진 금의 좌우 자리"""
    o = 0 * z
    return 0.10 * noise3(np.stack([o, y, z * 1.7], -1), 1, 5) + 0.06 * noise3(np.stack([o, y * 2.2, z * 5.2], -1), 1, 8) + 0.20 * (np.abs((z * 1.15 + 0.2) % 1 - 0.5) - 0.25)


def build():
    OPT.update(el=12, az=0, lens=85, sep=11.5, fill=0.96, gamma=0.9, sky=0.65, amb=0.45, light=(-0.60, -0.40, 0.75), crease=0.12)
    stone, broken, _ = stone_mats()
    red = mat("Halo", 0.36, 0.7, axis=(0, 1, 0.2), sep=0.75, red=True, crease=False)      # 붉게 칠한 후광 고리

    def slab(P):
        x, y, z = P.T
        return np.maximum(np.maximum(outline(x, z), np.abs(y) - T - np.where(y < 0, relief(x, z), 0)) * 0.7, -z)

    def halo(P):
        q = np.hypot(P[:, 0] - HC[0], P[:, 2] - HC[1]) - 0.36
        return np.hypot(q, P[:, 1] + T + 0.01) - 0.062

    pick = lambda V: np.abs(V[:, 0] - jag(V[:, 1], V[:, 2])) < 0.03
    disp = lambda V: np.where(pick(V), scoops(V, 0.30, 0.06, 4), scoops(V, 0.32, 0.010, 2)) + 0.006 * fbm3(V, 5, 3, 3)
    for s, tilt, dx in ((-1, -5.0, -0.06), (1, 8.0, 0.10)):
        cut = lambda P: -s * (P[:, 0] - jag(P[:, 1], P[:, 2]))
        R = rot((0, 1, 0), tilt)
        piv = A(s * W, 0, 0)                                                   # 바깥 아래 모서리를 딛고 벌어진다
        at = piv - R @ piv + A(dx, 0, 0.30)
        lo, hi = ((-W - 0.1, -0.5, -0.05), (0.45, 0.4, 3.3)) if s < 0 else ((-0.45, -0.5, -0.05), (W + 0.1, 0.4, 3.3))
        sdf("Half%d" % s, lambda P: np.maximum(slab(P), cut(P)), lo, hi, 0.016, stone, disp=disp, m2=broken, pick=pick, R=R, at=at)
        sdf("Halo%d" % s, lambda P: np.maximum(halo(P), cut(P) + 0.02), A(-0.5, -0.45, 1.7), A(0.5, -0.2, 2.7), 0.010, red, R=R, at=at)
        # 받침돌도 함께 갈라졌다
        sdf("Base%d" % s, lambda P: np.maximum(box(P, (2.10, 0.62, 0.17), 0.04, at=(0, 0, 0.17)), -s * (P[:, 0] - 0.8 * jag(P[:, 1], P[:, 2]) - 0.05 * s)),
            A(-2.2, -0.7, -0.05), A(2.2, 0.7, 0.42), 0.02, stone, disp=lambda V: scoops(V, 0.32, 0.018, 9), at=A(s * 0.05, 0, 0))
    for k, (x, y, z, r) in enumerate(((0.04, -1.00, 0.10, 0.17), (-0.36, -1.25, 0.08, 0.12), (0.46, -1.30, 0.08, 0.13), (1.10, -1.15, 0.06, 0.09), (-1.20, -1.10, 0.06, 0.10),
                                      (0.10, -0.3, 3.30, 0.10), (-0.10, -0.3, 3.52, 0.07), (0.30, -0.3, 3.60, 0.06))):
        shard("Chip%d" % k, (x, y, z), r, stone, 60 + k)
