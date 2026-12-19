# -*- coding: utf-8 -*-
"""실과 본능 — 실타래에 비스듬히 꽂힌 은바늘, 풀려 나와 바늘귀를 지나는 붉은 실"""
import numpy as np
from bloom import A, frame
from lib import OPT, ball, grid, mat, spline, tube, unit


def yarn(name, pts, r, m, pitch=0.16, n=10):
    """두 올을 꼰 실: 굵기가 오르내리고 빗금이 꼬임을 탄다"""
    p = np.asarray(pts, np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = max(8, int(s[-1] / 0.035))
    q = np.stack([np.interp(np.linspace(0, s[-1], k), s, p[:, i]) for i in range(3)], -1)
    return tube(name, q, r * (1 + 0.13 * np.abs(np.sin(np.linspace(0, s[-1], k) * np.pi / pitch))), m, n=n)


def build():
    OPT.update(el=14, az=0, lens=80, sep=11, fill=0.95, gamma=1.05, sky=0.8, amb=0.5, zj=0.012, crease=0.2, shadow=1.3)
    wool = mat("Wool", 0.80, 0.8, hd=True, sep=0.8, crease=False, line=0.95)
    deep = mat("Deep", 0.03, 1.0, axis=(0, 0, 1))
    red = mat("Red", 0.34, 0.7, hd=True, red=True, sep=0.75, crease=False)
    steel = mat("Steel", 0.85, 0.22, 0.6, hd=True, sep=0.85)
    hole = mat("Hole", 0.0, 1.0, hatch=False, line=0.5)
    C, Rb = A(-0.25, 0, 1.50), 1.50
    ball("Core", C, Rb - 0.07, deep, 40)
    # 실타래: 방향을 바꿔 가며 다섯 묶음으로 감은 결. 나중 묶음일수록 겉에 얹힌다
    rng = np.random.default_rng(6)
    W = [((0.10, -0.35, 1.0), 15, 0.96, 0.00), ((0.95, -0.50, 0.45), 11, 0.60, 0.055), ((-0.80, -0.35, 0.62), 10, 0.55, 0.11), ((0.28, -0.22, -0.95), 8, 0.36, 0.165), ((0.72, 0.15, 0.80), 6, 0.26, 0.215)]
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    for j, (ax, n, wid, up) in enumerate(W):
        R = frame(ax)
        for i in range(n):
            h = wid * (2 * (i + 0.5) / n - 1) + rng.uniform(-0.01, 0.01)
            rr = np.sqrt(max(1 - h * h, 0.02))
            tl = rng.uniform(-0.05, 0.05)
            L = np.stack([rr * np.cos(a), rr * np.sin(a), h + tl * np.cos(a + rng.uniform(0, 6))], -1)
            L = unit(L) * (Rb + up - 0.02 * rng.random())
            p = C + L @ R.T
            tube("Wd%d_%d" % (j, i), p, 0.078 * (1 + 0.10 * np.sin(a * 46)), wool, closed=True, n=10)
    # 바늘: 실타래를 왼쪽 아래에서 오른쪽 위로 꿰뚫는다(앞쪽 절반은 실 위로)
    d = unit(A(0.84, -0.15, 0.42))
    eye = C + A(0.05, -0.95, 0.15) + d * 2.95
    L = 6.35
    q = np.linspace(0, 1, 160)
    r = np.interp(q, [0, 0.012, 0.04, 0.09, 0.14, 0.19, 0.7, 0.92, 1], [0.03, 0.095, 0.155, 0.172, 0.145, 0.095, 0.080, 0.045, 0.004])
    top = eye + d * 0.46
    R = frame(-d, (0.2, -1, 0.2))
    c = top - np.outer(q * L, d)
    an = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    flat = np.interp(q, [0, 0.14, 0.2, 1], [0.55, 0.55, 1, 1])[:, None]
    side = unit(np.cross(d, [0, -1.0, 0]))
    fr = np.cross(side, d)
    grid("Needle", c[:, None] + (r[:, None] * np.cos(an))[..., None] * side + (r[:, None] * flat * np.sin(an))[..., None] * fr, steel, cu=True, hd="v")
    s = np.linspace(-1, 1, 24)
    tube("Eye", eye + np.outer(s * 0.23, d) + fr * np.sign(fr[1]) * -0.085, 0.074 * np.sqrt(np.clip(1 - s ** 2, 0.02, 1)), hole, n=14)
    # 붉은 실: 타래에서 풀려 → 바닥에 고리를 그리고 → 바늘귀로 올라가 → 꼬리를 드리운다
    g = 0.075
    ey = eye + fr * np.sign(fr[1]) * -0.14
    path = spline([C + unit(A(0.66, -0.72, 0.10)) * (Rb - 0.25), C + unit(A(0.74, -0.70, -0.06)) * (Rb + 0.22), C + unit(A(0.80, -0.62, -0.42)) * (Rb + 0.24), (1.28, -1.25, 0.42), (1.75, -1.45, g), (2.45, -1.15, g), (2.35, -0.60, g),
                   (1.75, -0.95, g + 0.10), (2.30, -1.65, g + 0.08), (3.15, -1.25, g), (3.45, -0.70, 0.55), (3.30, -0.70, 1.70), (2.95, -0.95, 2.62), ey], 600)
    yarn("Red", path, 0.040, red, 0.13)
    f0 = eye - fr * np.sign(fr[1]) * 0.10
    yarn("Tail", spline([eye + fr * np.sign(fr[1]) * -0.14, eye + A(-0.16, 0.10, 0.20), f0 + A(-0.42, 0.05, 0.10), f0 + A(-0.62, 0, -0.25), f0 + A(-0.52, 0, -0.62), f0 + A(-0.72, 0, -0.92)], 80), 0.038, red, 0.13)
