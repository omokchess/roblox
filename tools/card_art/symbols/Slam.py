# -*- coding: utf-8 -*-
"""내려찍기 — 버스터 소드(온 길이, 게임 비율)에 찍혀 둘로 쪼개진 모루"""
import numpy as np
from buster import buster
from carve import box, planes, sdf, shard, smin
from gear import A, back, px, rays, shot
from lib import OPT, RH, RW, fbm3, mat, noise3, rot, unit
from props import poly2, wood


def build():
    OPT.update(el=8, az=0, lens=95, sep=11.5, fill=0.95, gamma=1.1, sky=0.85, amb=0.5, zj=0.02, crease=0.12)
    iron = mat("Anvil", 0.52, 0.5, 0.5, axis=(0.15, 0.3, 1), sep=0.95)
    raw = mat("Raw", 0.86, 0.8, axis=(0.8, 0.2, 0.4), sep=0.9)
    # 모루: 옆모습(손 좌표)에 두께를 준다. 왼쪽이 뿔
    side = np.array([(-2.05, 1.76), (-1.55, 1.52), (-1.05, 1.36), (-0.62, 1.24), (-0.46, 0.96), (-0.52, 0.62), (-0.86, 0.36), (-1.02, 0.28), (-1.02, 0.0), (1.02, 0.0), (1.02, 0.28), (0.84, 0.36), (0.54, 0.62), (0.50, 0.96), (0.70, 1.22), (1.42, 1.34), (1.42, 1.80), (-0.90, 1.80), (-0.96, 1.86), (-1.50, 1.86)])
    crack = np.array([(0.10, 2.0), (0.04, 1.42), (0.17, 1.12), (0.02, 0.80), (0.12, 0.48), (-0.02, 0.22), (0.05, -0.1)])

    def body(P):
        x, y, z = P.T
        d = poly2(P[:, [0, 2]], side)
        w = np.interp(z, [0, 0.28, 0.42, 0.9, 1.25, 1.4], [0.62, 0.62, 0.42, 0.34, 0.46, 0.50]) * np.interp(x, [-2.1, -1.0, -0.9], [0.06, 0.40, 1.0])
        e = np.abs(y) - w
        return np.maximum(d, e) + 0.004 * fbm3(P, 5.0, 2, 3)

    def half(P, s):
        c = np.interp(P[:, 2], crack[::-1, 1], crack[::-1, 0]) + 0.03 * noise3(P * A(0, 5, 7), 1, 4)
        return np.maximum(body(P), s * (P[:, 0] - c))
    at = A(-0.62, 0, 0)
    for s in (1, -1):                                               # 두 조각이 바닥 모서리를 딛고 벌어진다
        R = rot((0, 1, 0), -s * 9)
        piv = A(-s * 0.9, 0, 0)
        sdf("Half%d" % s, lambda P, s=s: half(P, s), A(-2.2, -0.7, -0.05), A(1.55, 0.7, 1.95), 0.016, iron, R=R, at=at + piv - R @ piv + A(-s * 0.06, 0, 0), m2=raw,
            pick=lambda V: np.abs(V[:, 0] - np.interp(V[:, 2], crack[::-1, 1], crack[::-1, 0])) < 0.055)
    # 칼: 오른쪽 위 자루 → 왼쪽 아래 칼끝, 날(국소 +y)이 모루를 찍었다
    d = unit(A(-0.90, 0.0, -0.40))
    n = A(0.40, 0, -0.90)
    hit = at + A(0.06, 0, 1.36)
    buster(d, n, hit - d * 4.15 - unit(n) * 0.86)
    for i, (x, y, z, r) in enumerate(((-1.35, -0.6, 2.35, 0.13), (0.55, -0.5, 2.05, 0.10), (-2.9, -0.4, 0.10, 0.14), (1.30, -0.5, 0.08, 0.13), (-0.55, -0.9, 0.07, 0.12), (1.75, -0.2, 0.45, 0.08), (-3.0, -0.3, 0.95, 0.09), (0.1, -0.95, 0.06, 0.09))):
        shard("Ch%d" % i, (x, y, z), r, iron, 30 + i)
    f = shot()
    B = np.zeros((RH, RW))
    rays(B, px(hit + A(0, -0.4, 0.30))[0], [(172, 0, 70), (190, 40, 150), (205, 0, 70), (-14, 40, 160), (-30, 0, 70), (4, 0, 80), (222, 60, 130), (-48, 60, 130)], 130, 9)
    f["black"] = B * back(f)
    return f
