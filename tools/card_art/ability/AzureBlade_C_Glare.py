# -*- coding: utf-8 -*-
"""도발의 눈빛 — 지붕 끝에서 액을 노려보는 귀면 기와. 부릅뜬 눈, 뿔, 어금니 — 흙을 구워 만든 기와다"""
import numpy as np
from carve import box, cap, ell, sdf, smax, smin
from lib import fbm3, mat, rot
from props import A, look, red, tube_pegs


def build():
    look(el=6, side=0.66, fill=0.94, gamma=1.05)
    clay = mat("Clay", 0.62, 0.8, axis=(0.25, 0.25, 1), sep=0.9)
    dark = mat("Dark", 0.02, 1.0, axis=(0, 0, 1), sep=0.8, crease=False)
    rd = red("Bead", hd=False, axis=(0, 0, 1))
    m = lambda P: np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], -1)          # 좌우 대칭

    def f(P):
        Q = m(P)
        x, y, z = Q.T
        # 바탕판: 위는 둥글고 아래는 어깨가 벌어져 말린 기와
        w = np.interp(z, [0, 0.35, 0.8, 1.6, 2.4, 2.9, 3.2], [1.62, 1.66, 1.38, 1.32, 1.12, 0.72, 0.1])
        d = np.maximum(np.maximum(x - w, np.abs(y - 0.18) - 0.20), np.maximum(-z, z - 3.2)) * 0.8
        for c, r in ((A(1.42, 0.05, 0.42), 0.40), (A(1.24, 0.05, 1.10), 0.26)):                 # 소용돌이 말림
            e = np.hypot(x - c[0], z - c[2])
            d = np.minimum(d, np.maximum(e - r, np.abs(y - 0.10) - 0.30) + 0.05 * np.cos(e / r * 9.0))
        # 얼굴 덩어리
        d = smin(d, ell(Q, A(0, 0.05, 1.55), A(1.05, 0.62, 1.10)), 0.10)
        d = smin(d, ell(Q, A(0.56, -0.34, 1.18), A(0.36, 0.30, 0.30)), 0.10)                     # 광대
        d = smin(d, ell(Q, A(0.0, -0.62, 1.42), A(0.20, 0.26, 0.26)), 0.08)                      # 코
        d = smin(d, ell(Q, A(0.20, -0.50, 1.32), A(0.16, 0.20, 0.15)), 0.05)                     # 콧방울
        d = smin(d, cap(Q, A(0.10, -0.60, 1.88), A(0.92, -0.34, 2.36), 0.17, 0.12), 0.05)        # 치켜선 눈썹
        d = smin(d, cap(Q, A(0.0, -0.52, 2.05), A(0.0, -0.46, 2.35), 0.10, 0.06), 0.06)
        d = np.minimum(d, ell(Q, A(0.47, -0.52, 1.74), A(0.27, 0.22, 0.24)))                     # 눈알
        d = smax(d, -(np.hypot(np.hypot(x - 0.45, z - 1.74), 0.6 * (y + 0.74)) - 0.10), 0.02)    # 눈동자 구멍
        # 입: 옆으로 찢어진 틈
        lip = np.abs(z - 0.86 - 0.30 * (x / 0.8) ** 2) - 0.15 * np.clip(1 - (x / 0.86) ** 2, 0, 1) ** 0.5
        d = smax(d, -np.maximum(np.maximum(lip, x - 0.84), y + 0.10), 0.03)
        d = smin(d, cap(Q, A(0.0, -0.52, 1.06), A(0.82, -0.36, 1.34), 0.075, 0.05), 0.04)
        d = np.minimum(d, cap(Q, A(0.44, -0.50, 0.80), A(0.52, -0.60, 1.24), 0.10, 0.008))      # 어금니
        for k in range(3):
            d = np.minimum(d, box(Q, A(0.075, 0.08, 0.075), 0.02, at=(0.09 + 0.165 * k, -0.42 + 0.03 * k, 0.94 + 0.02 * k)))
        d = smin(d, cap(Q, A(0.0, -0.54, 0.70), A(0.80, -0.36, 1.00), 0.12, 0.07), 0.03)          # 어금니 뿌리를 덮는 아랫입술
        # 뿔
        for a, b, r0, r1 in ((A(0.52, -0.22, 2.45), A(0.86, -0.32, 2.86), 0.19, 0.13), (A(0.86, -0.32, 2.86), A(0.82, -0.36, 3.42), 0.13, 0.012)):
            d = smin(d, cap(Q, a, b, r0, r1), 0.05)
        return d + 0.010 * fbm3(P, 5.0, 3, 3)
    sdf("Oni", f, A(-1.95, -1.0, -0.02), A(1.95, 0.5, 3.6), 0.021, clay)
    from lib import ball
    for s in (-1, 1):
        ball("Pu%d" % s, A(s * 0.45, -0.66, 1.74), 0.10, dark, n=16)
    ball("In", A(0, 0.02, 0.92), 0.6, dark, n=20, sq=(1.35, 0.35, 0.5))
    ball("Bead", A(0, -0.55, 2.52), 0.15, rd, n=24)                             # 이마의 붉은 구슬
