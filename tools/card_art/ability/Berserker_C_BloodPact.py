# -*- coding: utf-8 -*-
"""피의 맹약 — 붉은 끈으로 묶고 인장을 매단 두루마리. 풀 수 없는 약속"""
import numpy as np
from lib import grid, lathe, mat, tube
from props import red, look, strip, bow, A, brass, seal, rot


def build():
    look(el=34, side=0.66, fill=0.92)
    pp = mat("Paper", 0.93, 0.9, hd=True, sep=1.15, crease=False)
    rd = red()
    wx = mat("Seal", 0.16, 0.35, 0.2, axis=(0.2, 0.3, 1), sep=0.9)
    R = rot((0, 0, 1), 24)
    L = 3.9
    at = A(0, 0, 0.62)
    t = np.linspace(0, 1, 420)
    a = 2 * np.pi * 3.4 * t + 0.6
    r = 0.60 - 0.36 * t
    x = np.linspace(-L / 2, L / 2, 30)
    prof = np.stack([r * np.cos(a), r * np.sin(a)], -1)
    P = np.stack([np.repeat(x[None], 420, 0) + (0.10 * (t[:, None] - 0.4)) * np.sign(x), np.repeat(prof[:, :1], 30, 1), np.repeat(prof[:, 1:], 30, 1)], -1)
    H = np.stack([0 * P[..., 0], np.repeat(np.gradient(prof[:, 0])[:, None], 30, 1), np.repeat(np.gradient(prof[:, 1])[:, None], 30, 1)], -1)
    grid("Roll", P @ R.T + at, pp, solid=0.018, hd="v")
    # 가운데를 감은 붉은 끈 두 줄과 매듭
    for k, x0 in enumerate((-0.10, 0.10)):
        g = np.linspace(0, 2 * np.pi, 90, endpoint=False)
        tube("Cd%d" % k, np.stack([0 * g + x0, 0.645 * np.cos(g), 0.645 * np.sin(g)], -1) @ R.T + at, 0.055, rd, closed=True, n=10)
    o = R @ A(0, -0.42, 0.52) + at
    bow("Bow", o + A(0, -0.05, 0.05), 0.95, rd, side=(0, -0.8, 0.7), tails=((-0.75, -0.62), (0.05, -0.2)))
    # 매단 인장: 바닥에 놓인 둥근 밀랍 갑
    c = A(1.10, -1.62, 0.02)
    lathe("Cs", [(0.001, 0), (0.62, 0), (0.66, 0.05), (0.66, 0.16), (0.60, 0.20), (0.001, 0.18)], brass("Cs", 0.7), n=100, at=c)
    seal("Seal", c + A(0, 0, 0.17), rot((0, 0, 1), 15), 0.54, wx, emblem="star", seed=4)
    strip("Tag", [o + A(0.05, -0.08, 0), o + A(0.30, -0.42, -0.30), c + A(-0.45, 0.50, 0.14), c + A(-0.20, 0.42, 0.20), c + A(-0.05, 0.25, 0.24)], (0.7, 0.4, 0.3), 0.085, rd, solid=0.03)
