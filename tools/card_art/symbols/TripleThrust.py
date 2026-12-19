# -*- coding: utf-8 -*-
"""찔러찔러또찔러 — 짚을 감아 만든 연습 과녁, 붉은 가운데 둘레로 마름모 구멍 셋"""
import numpy as np
from carve import A, ink_mat
from lib import OPT, grid, lathe, mat, noise3, rot, spline, tube, unit

HOLES = ((-0.66, 0.52, 24), (0.70, 0.30, -18), (-0.08, -0.80, 8))          # 과녁 위 x, z, 기울기
RAD, PITCH = 1.78, 0.205


def inside(x, z, k=1.0):
    """세모날이 낸 마름모 구멍 안인가"""
    out = np.zeros(np.shape(x), bool)
    for cx, cz, a in HOLES:
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        u, v = (x - cx) * c + (z - cz) * s, -(x - cx) * s + (z - cz) * c
        out |= np.abs(u) / 0.19 + np.abs(v) / 0.44 < k
    return out


def build():
    OPT.update(el=9, az=-14, lens=80, sep=11.5, fill=0.97, gamma=1.0, sky=0.75, amb=0.45, zj=0.02, crease=0.13)
    straw = mat("Straw", 0.74, 0.9, hd=True, sep=0.85)
    red = mat("Paint", 0.40, 0.8, hd=True, red=True, sep=0.85)
    wood = mat("Wood", 0.46, 0.85, hd=True, sep=0.9)
    black = ink_mat()
    R = rot((1, 0, 0), -9)                                                           # 뒤로 조금 기댐
    at = A(0, 0, 2.15)
    put = lambda P: np.asarray(P, np.float64) @ R.T + at

    # 짚 줄을 달팽이처럼 감은 판. 묶음 매듭마다 잘록하다
    turns = RAD / PITCH
    w = np.linspace(0.35 * 2 * np.pi, turns * 2 * np.pi, 5200)
    rr = PITCH * w / (2 * np.pi)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr * np.cos(w)), np.diff(rr * np.sin(w))))])
    fat = 0.126 * (1 - 0.16 * np.abs(np.cos(s * 9.5)) ** 8) * (1 + 0.05 * noise3(np.stack([s, 0 * s, 0 * s], -1), 2.5, 3))
    fat[-260:] *= np.linspace(1, 0.15, 260)                                          # 바깥 끝은 가늘게 물린다
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)[None]
    rad = rr[:, None] + fat[:, None] * np.cos(a)
    P = np.stack([rad * np.cos(w)[:, None], 1.15 * fat[:, None] * np.sin(a), rad * np.sin(w)[:, None]], -1)
    keep = ~(inside(P[..., 0], P[..., 2]) & (P[..., 1] < 0.02))
    cut = int(np.searchsorted(rr, 0.50))
    grid("Eye", put(P[:cut + 1]), red, cu=True, hd="v", keep=keep[:cut + 1])
    grid("Coil", put(P[cut:]), straw, cu=True, hd="v", keep=keep[cut:])
    lathe("Back", [(0.001, 0.0), (RAD - 0.08, 0.0)], black, n=96, at=at, R=R @ rot((1, 0, 0), 90))      # 구멍 속 어둠
    # 구멍에서 삐져나온 짚
    for k, (cx, cz, ca) in enumerate(HOLES):
        for j, (dx, dz, l) in enumerate(((-0.17, 0.10, 0.26), (0.15, -0.14, 0.24))):
            b = A(cx + dx, -0.06, cz + dz)
            d = unit(A(dx * 9, -0.7, dz * 3))
            tube("St%d%d" % (k, j), put(spline([b, b + d * l * 0.5, b + d * l + A(0, 0, -0.06)], 10)), np.linspace(0.020, 0.006, 10), straw, n=6)

    # 받침: 앞다리 둘, 뒷다리 하나, 가로대
    for k, (p, q, r) in enumerate((((-0.55, 0.30, 4.35), (-1.50, -0.30, 0.0), 0.105), ((0.55, 0.30, 4.35), (1.50, -0.30, 0.0), 0.105), ((0.0, 0.34, 4.20), (0.30, 1.90, 0.0), 0.095), ((-1.45, -0.16, 0.62), (1.45, -0.16, 0.56), 0.085))):
        tube("Leg%d" % k, np.linspace(p, q, 30) + 0.012 * noise3(np.linspace(p, q, 30), 2.0, k)[:, None], r, wood, n=4, hd="v", smooth=False)
    for k, x in enumerate((-1.34, 1.34)):
        lathe("Peg%d" % k, [(0.001, 0.07), (0.05, 0.06), (0.06, 0.0), (0.06, -0.1)], black, n=16, at=(x, -0.30, 0.59), R=rot((1, 0, 0), 90))
