# -*- coding: utf-8 -*-
"""탈류 — 오른쪽 위에서 내려 그은 한 칼금에 사선으로 잘려 아래 자락이 떨어지는 군기"""
import numpy as np
from gear import A, back, px, shot, stroke
from lib import OPT, RH, RW, ball, grid, mat, noise3, rot, spline, sstep, tube
from props import shaft, strip, wood

K, Z0 = 0.62, 1.80                                                 # 칼금 기울기와 높이(깃발 자리)


def build():
    OPT.update(el=6, az=0, lens=90, sep=11.5, ground=False, fill=0.94, gamma=1.05, sky=0.8, amb=0.5, zj=0.03, crease=0.2)
    cloth = mat("Cloth", 0.70, 0.9, hd=True, sep=1.0, crease=False)
    pale = mat("Pale", 0.95, 0.9, hd=True, sep=1.0, crease=False)
    pole = wood("Pole", 0.42, axis=(0, 0, 1), sep=0.85)
    iron = mat("Iron", 0.40, 0.3, 0.8, sep=0.75)
    red = mat("Cord", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False)
    W, H = 1.50, 3.05
    x, t = np.meshgrid(np.linspace(-W, W, 420), np.linspace(0, 1, 520))
    z = 3.35 - t * (H + 0.10 * np.cos(x / W * np.pi))
    y = (0.05 + 0.13 * t) * np.sin(x * 4.6 + 0.9 * t + 0.5) + 0.05 * t * noise3(np.stack([x * 1.6, z * 0.9, 0 * x], -1), 1, 3)
    P = np.stack([x, y, z], -1)
    fork = z > 0.30 + 0.55 * (1 - np.abs(x) / W)                    # 제비꼬리 아랫단
    g = z - (Z0 + K * x) + 0.018 * noise3(np.stack([x * 22, 0 * x, 0 * x], -1), 1, 8)
    hem = (np.abs(np.abs(x) - (W - 0.17)) < 0.05) | (np.abs(z - 3.05) < 0.05)
    sun = np.hypot(x, z - 1.95)                                      # 문양: 해(둥근 판과 빛살 여덟) — 칼금이 그 가운데를 지난다
    a = np.arctan2(z - 1.95, x)
    ray = (np.abs((a / (2 * np.pi) * 12 + 0.5) % 1 - 0.5) < 0.24 * (1 - (sun - 0.50) / 0.42)) & (sun > 0.50) & (sun < 0.92)
    white = hem | (sun < 0.42) | ray
    c = A(0, 0, Z0)
    R2, mv = rot((0, 1, 0), 9), A(-0.34, -0.10, -0.62)               # 떨어지는 아래 자락(칼금을 따라 미끄러진다)
    for nm, side, f in (("Up", g > 0, lambda q: q), ("Low", g < 0, lambda q: (q - c) @ R2.T + c + mv)):
        q = f(P)
        grid(nm + "D", q, cloth, hd="v", keep=side & fork & ~white, solid=0.02)
        grid(nm + "W", q + A(0, -0.004, 0), pale, hd="v", keep=side & fork & white, solid=0.02)
    # 깃대: 가로대와 세로대, 창끝, 끝의 술
    tube("Pole", np.array([(0, 0.20, -1.15), (0, 0.20, 1.0), (0, 0.20, 3.75)]), 0.070, pole, n=16)
    tube("Bar", np.array([(-1.78, 0.02, 3.42), (0, 0.02, 3.42), (1.78, 0.02, 3.42)]), 0.062, pole, n=16)
    shaft("Spear", [(0.09, 3.70), (0.11, 3.76), (0.06, 3.84), (0.17, 4.02), (0.12, 4.22), (0.001, 4.52)], iron, at=(0, 0.20, 0), smooth=0)
    for s in (-1, 1):
        ball("Knob%d" % s, (s * 1.84, 0.02, 3.42), 0.10, iron, n=20)
        q = A(s * 1.70, -0.05, 3.38)
        tube("Cd%d" % s, spline([q, q + A(s * 0.05, -0.05, -0.3), q + A(-s * 0.02, -0.05, -0.62)], 30), 0.030, red, n=8)
        shaft("Ts%d" % s, [(0.03, 0.02), (0.075, 0), (0.06, -0.06), (0.085, -0.12), (0.125, -0.52), (0.001, -0.53)], red, at=q + A(-s * 0.02, -0.05, -0.62), n=40, smooth=0)
    for i in range(7):                                               # 가로대에 꿴 고리 끈
        u = -1.35 + 0.45 * i
        e = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        tube("Tie%d" % i, np.stack([0 * e + u, 0.02 + 0.10 * np.cos(e), 3.38 + 0.12 * np.sin(e)], -1), 0.030, pale, closed=True, n=8)
    f = shot()
    B = np.zeros((RH, RW))
    p = lambda u, o=0.0: px(A(u, -0.1, Z0 + K * u - 0.20 + o))[0]
    stroke(B, np.array([p(3.0), p(2.2), p(1.75)]), [1, 10, 7])       # 칼이 지나간 자취: 오른쪽 위에서 왼쪽 아래로
    stroke(B, np.array([p(-1.80), p(-2.4), p(-3.0)]), [7, 8, 1])
    stroke(B, np.array([p(2.75, -0.16), p(2.3, -0.16), p(1.95, -0.16)]), [1, 6, 1])
    stroke(B, np.array([p(-2.05, 0.16), p(-2.4, 0.16), p(-2.75, 0.16)]), [1, 5, 1])
    for i, (u, o) in enumerate(((-1.35, 0.25), (1.95, 0.35), (-1.75, -0.35), (2.05, -0.55), (1.65, -0.75))):      # 날리는 실밥
        c0 = p(u, o)
        stroke(B, spline([(c0[0], c0[1], 0), (c0[0] + 14, c0[1] - 16, 0), (c0[0] + 30, c0[1] + 2, 0), (c0[0] + 44, c0[1] - 14, 0)], 24)[:, :2], [1, 5, 1])
    f["black"] = B * back(f)
    return f
