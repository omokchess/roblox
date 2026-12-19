# -*- coding: utf-8 -*-
"""쪼개기 — 바위에 깊이 박힌 곡괭이 머리, 아래로 번지는 금"""
import numpy as np
from carve import A, box, chisel_mats, planes, scoops, sdf, shard, stone_mats
from lib import OPT, fbm3, grid, mat, noise3, seg_dist, spline, tube, unit


def build():
    OPT.update(el=13, az=-10, lens=75, sep=12, fill=0.97, gamma=0.9, sky=0.6, amb=0.42, light=(-0.55, -0.30, 0.9), crease=0.11)
    stone, broken, black = stone_mats()
    iron, head, wrap = chisel_mats()
    wood = mat("Haft", 0.58, 0.7, hd=True, sep=0.85, crease=False)
    cuts = [((0.12, -1, 0.22), 1.22), ((-0.75, -0.8, 0.30), 1.72), ((0.80, -0.7, 0.18), 1.80), ((0.22, -0.20, 1), 1.06), ((-0.75, 0.05, 1), 1.62), ((1.0, 0.1, 0.55), 2.10),
            ((-1, -0.1, 0.12), 2.22), ((-1, -0.6, -0.45), 2.12), ((0.5, -1, -0.45), 1.62), ((-0.35, -1, 0.95), 1.48)]
    # 금: 박힌 자리(위)에서 아래로 갈라지는 손 좌표(x, z), 굵기, 끝으로 가며 줄어드는 정도
    cr = [([(0.02, 2.48), (0.0, 2.0), (0.16, 1.72), (-0.04, 1.42), (0.12, 1.10), (-0.02, 0.78), (0.10, 0.42), (0.02, -0.1)], 0.085, 0.45),
          ([(0.16, 1.72), (0.50, 1.50), (0.62, 1.18), (1.10, 0.98), (1.38, 0.55)], 0.050, 0.60), ([(-0.04, 1.42), (-0.40, 1.22), (-0.52, 0.90), (-1.05, 0.74), (-1.40, 0.32)], 0.050, 0.60),
          ([(0.12, 1.10), (0.36, 0.82), (0.40, 0.45), (0.58, 0.22)], 0.040, 0.55), ([(-0.52, 0.90), (-0.48, 0.56), (-0.62, 0.30)], 0.040, 0.55),
          ([(0.0, 2.0), (-0.34, 1.96), (-0.62, 1.72), (-1.25, 1.66)], 0.045, 0.60), ([(0.62, 1.18), (0.86, 1.32), (1.45, 1.35)], 0.040, 0.55)]

    def body(P):
        Q = P - A(0, 0, 1.15)
        f = planes(Q, box(Q, (2.35, 1.5, 1.35), 0.1), cuts)
        return np.maximum(f, -P[:, 2]) + 0.09 * fbm3(P, 1.1, 5, 3)

    def f(P):
        d = np.full(len(P), 9.0)
        U = P[:, [0, 2]] + 0.03 * noise3(P * [1, 0, 1], 5.0, 3)[:, None]
        for pts, w, tp in cr:
            dd, t = seg_dist(U, pts)
            d = np.minimum(d, dd - 0.72 * w * (1 - tp * t))
        return np.maximum(body(P), -np.maximum(d, P[:, 1] - 0.3))

    sdf("Rock", f, (-2.7, -1.9, -0.1), (2.7, 1.8, 2.8), 0.020, stone, disp=lambda V: scoops(V, 0.55, 0.11, 7) + scoops(V, 0.2, 0.022, 8))
    sdf("Dark", lambda P: body(P) + 0.22, (-2.6, -1.8, 0.0), (2.6, 1.7, 2.7), 0.06, black)

    # 곡괭이: 한쪽 부리가 바위에 꽂히고 머리가 활처럼 휘어 오른쪽 위로(끝은 넓적한 날), 자루는 왼쪽 위로
    tip = A(0.02, -0.75, 1.73)
    c = spline([tip, tip + A(0.02, 0.0, 0.55), tip + A(0.14, 0.02, 1.08), tip + A(0.45, 0.05, 1.58), tip + A(0.92, 0.08, 1.93), tip + A(1.50, 0.12, 2.10), tip + A(2.05, 0.14, 2.08)], 140)
    T = unit(np.gradient(c, axis=0))
    Y = np.tile(A(0, 1.0, 0), (140, 1))
    N = unit(np.cross(T, Y))
    s = np.linspace(0, 1, 140)
    k = [0, 0.12, 0.35, 0.46, 0.60, 0.70, 0.92, 1.0]
    w = np.interp(s, k, [0.04, 0.15, 0.23, 0.32, 0.32, 0.23, 0.19, 0.16])[:, None]                       # 휘는 면 안의 두께
    d = np.interp(s, k, [0.04, 0.10, 0.15, 0.24, 0.24, 0.16, 0.34, 0.40])[:, None]                       # 앞뒤 폭
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    sq = np.minimum(1 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))), 1.22)
    sq = sq * (1 + 0.05 * noise3(np.stack([np.cos(a) + 0 * w, np.sin(a) + 0 * w, s[:, None] * 12 + 0 * a], -1), 1.3, 3))
    P = c[:, None] + (w * sq * np.cos(a))[..., None] * N[:, None] + (d * sq * np.sin(a))[..., None] * Y[:, None]
    grid("Pick", np.vstack([np.repeat(c[:1, None], 96, 1), P, np.repeat(c[-1:, None], 96, 1)]), iron, cu=True, hd="u")
    # 자루: 머리 눈(구멍)을 꿰고 나온다
    i = 74
    up = unit(N[i] + A(-0.10, -0.10, 0))
    v = np.linspace(-0.42, 2.35, 120)
    bow = 0.05 * np.sin(np.pi * np.clip(v / 3, 0, 1))
    tube("Haft", c[i] + np.outer(v, up) + np.outer(bow, T[i]), np.interp(v, [-0.42, 0.2, 1.0, 2.5, 2.9, 3.0], [0.205, 0.200, 0.180, 0.185, 0.22, 0.19]), wood, n=40, hd="v", flat=0.8)
    t = np.linspace(0, 10 * np.pi, 200)
    tube("Wrap", np.stack([0.215 * np.cos(t), 0.175 * np.sin(t), 0.50 + 0.36 * t / t[-1]], -1) @ np.stack([T[i], A(0, 1, 0), up], 1).T + c[i], 0.045, wrap, n=10)
    for k, (x, y, z, r) in enumerate(((-0.75, -1.0, 3.00, 0.15), (-1.25, -0.9, 3.25, 0.11), (-0.45, -1.0, 3.45, 0.08), (1.35, -1.0, 3.05, 0.13), (1.75, -1.0, 2.85, 0.08),
                                      (-0.65, -2.0, 0.12, 0.22), (0.55, -2.1, 0.12, 0.20), (2.1, -1.8, 0.1, 0.16), (-2.2, -1.6, 0.1, 0.17), (0.0, -2.3, 0.07, 0.12))):
        shard("Chip%d" % k, (x, y, z), r, stone, 20 + k)
