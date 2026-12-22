# -*- coding: utf-8 -*-
"""정 다듬기 — 반쯤 다듬은 큰 돌덩이에 세워 댄 석공 정(게임 비율 그대로), 흩어진 돌조각"""
import numpy as np
from carve import A, box, planes, scoops, sdf, shard, stone_mats
from gear import aim, whole
from lib import OPT, fbm3, mat, noise3, sstep, unit


def build():
    OPT.update(el=19, az=-24, lens=85, sep=11.5, fill=0.97, gamma=1.0, sky=0.75, amb=0.42, crease=0.11)
    stone, broken, black = stone_mats()
    half = A(1.75, 1.25, 1.02)
    C = A(0, 0, half[2])
    # 다듬은 왼쪽은 곧은 육면체, 오른쪽은 캐낸 그대로의 울퉁불퉁한 덩어리
    cuts = [((1, -0.3, 0.5), 2.10), ((0.5, -1, 0.35), 1.62), ((0.9, -0.2, -0.45), 2.15), ((0.35, 0.2, 1), 1.42), ((0.75, 0.9, 0.2), 2.05), ((0.2, -1, -0.5), 1.78), ((1, 0.1, 1.2), 1.75)]

    def rawness(Q):
        return sstep(-0.02, 0.07, Q[:, 0] + 0.25 * Q[:, 2] - 0.12 - 0.16 * noise3(Q * [0.2, 1, 1], 2.2, 6))

    def f(P):
        Q = P - C
        raw = planes(Q, box(Q, half + A(0.28, 0.24, 0.22), 0.2), cuts)
        raw = np.maximum(raw, -Q[:, 2] - half[2]) + 0.10 * fbm3(Q, 1.3, 3, 3)
        k = rawness(Q)
        return box(Q, half, 0.03) * (1 - k) + raw * k

    def disp(V):
        return rawness(V - C) * (scoops(V, 0.40, 0.13, 5) + scoops(V, 0.17, 0.03, 6))

    sdf("Block", f, (-2.0, -1.8, -0.1), (2.4, 1.8, 2.7), 0.019, stone, disp=disp)
    # 정: 다듬은 자리와 거친 자리의 경계에 날을 대고 섰다. 돌의 절반 키
    d = unit([0.36, -0.20, -1])
    R = aim(-d, (0.6, 0.8, 0))
    ax = R[:, 2]
    K = 1.18
    whole("MasonHammer_Off", dict(MasonSteel=mat("Steel", 0.62, 0.3, 0.6, axis=ax, sep=0.8), MasonIron=mat("Iron", 0.24, 0.35, 0.7, axis=ax, sep=0.8), MasonEdge=mat("Edge", 0.95, 0.3, 0.4, axis=ax, sep=0.8),
                                  MasonLeather=mat("Leather", 0.34, 0.75, axis=ax, sep=0.75, red=True), MasonBrass=mat("Brass", 0.8, 0.3, 0.6, axis=ax, sep=0.7, line=0.6)),
          R, at=A(-0.10, -0.28, 2.00) - R @ A(0, 0, -1.02 * K), k=K)
    for k, (x, y, z, r, q) in enumerate(((0.42, -0.75, 2.42, 0.13, 0.7), (0.85, -0.20, 2.75, 0.13, 0.6), (1.20, -0.6, 3.10, 0.10, 0.7), (0.60, -0.5, 3.12, 0.07, 0.7),
                                         (0.35, -2.05, 0.14, 0.26, 0.6), (1.10, -2.30, 0.12, 0.20, 0.6), (-0.65, -2.25, 0.10, 0.17, 0.6), (2.75, -1.15, 0.14, 0.24, 0.6),
                                         (-1.45, -2.0, 0.07, 0.11, 0.6), (1.9, -2.1, 0.08, 0.13, 0.6))):
        shard("Chip%d" % k, (x, y, z), r, stone, 20 + k, sq=(1, 0.9, q))
