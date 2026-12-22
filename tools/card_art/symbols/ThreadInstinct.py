# -*- coding: utf-8 -*-
"""실과 본능 — 실타래에 비스듬히 꽂힌 긴 은바늘(게임 비율 그대로), 풀려 나와 바늘귀를 지나는 붉은 실"""
import numpy as np
from bloom import A, frame
from gear import aim, whole
from lib import OPT, ball, mat, spline, tube, unit

EYE = 0.89      # 바늘귀 가운데(무기 자리의 높이)


def yarn(name, pts, r, m, pitch=0.16, n=10):
    """두 올을 꼰 실: 굵기가 오르내리고 빗금이 꼬임을 탄다"""
    p = np.asarray(pts, np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = max(8, int(s[-1] / 0.035))
    q = np.stack([np.interp(np.linspace(0, s[-1], k), s, p[:, i]) for i in range(3)], -1)
    return tube(name, q, r * (1 + 0.13 * np.abs(np.sin(np.linspace(0, s[-1], k) * np.pi / pitch))), m, n=n)


def build():
    OPT.update(el=8, az=0, lens=100, sep=10.5, fill=0.95, gamma=1.05, sky=0.8, amb=0.5, zj=0.012, crease=0.2, shadow=1.3)
    wool = mat("Wool", 0.80, 0.8, hd=True, sep=0.8, crease=False, line=0.85)
    deep = mat("Deep", 0.03, 1.0, axis=(0, 0, 1))
    red = mat("Red", 0.34, 0.7, hd=True, red=True, sep=0.75, crease=False, line=0.8)
    K = 0.52                                             # 실타래 배율(반지름 약 0.8 — 바늘 길이의 1/3 지름)
    C, Rb = A(-0.62, 0.25, 1.62 * K), 1.50 * K
    ball("Core", C, Rb - 0.07 * K, deep, 40)
    # 실타래: 방향을 바꿔 가며 다섯 묶음으로 감은 결. 나중 묶음일수록 겉에 얹힌다
    rng = np.random.default_rng(6)
    W = [((0.10, -0.35, 1.0), 12, 0.96, 0.00), ((0.95, -0.50, 0.45), 9, 0.60, 0.055), ((-0.80, -0.35, 0.62), 8, 0.55, 0.11), ((0.28, -0.22, -0.95), 6, 0.36, 0.165), ((0.72, 0.15, 0.80), 5, 0.26, 0.215)]
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    for j, (ax, n, wid, up) in enumerate(W):
        R = frame(ax)
        for i in range(n):
            h = wid * (2 * (i + 0.5) / n - 1) + rng.uniform(-0.01, 0.01)
            rr = np.sqrt(max(1 - h * h, 0.02))
            tl = rng.uniform(-0.05, 0.05)
            L = np.stack([rr * np.cos(a), rr * np.sin(a), h + tl * np.cos(a + rng.uniform(0, 6))], -1)
            L = unit(L) * (Rb + (up - 0.02 * rng.random()) * K)
            tube("Wd%d_%d" % (j, i), C + L @ R.T, 0.098 * K * (1 + 0.10 * np.sin(a * 46)), wool, closed=True, n=10)
    # 바늘: 게임 바늘 그대로. 끝은 왼쪽 아래 바닥, 귀와 손잡이는 오른쪽 위
    d = unit(A(-0.845, 0.02, -0.53))
    R = aim(d, (0.53, -0.95, -0.845))      # 귀는 무기 x 로 뚫렸다 — 귀가 보이게 돌린다
    ax = R[:, 2]
    at = A(-2.02, -0.32, 0.10) - d * 4.55
    whole("Needle_Main", dict(Silver=mat("Steel", 0.92, 0.25, 0.5, axis=ax, sep=0.8, crease=False), Brass=mat("Brass", 0.75, 0.3, 0.6, axis=ax, sep=0.7, line=0.55),
                              DarkWood=mat("DarkWood", 0.55, 0.6, axis=ax, sep=0.75, line=0.6), Gem=mat("Gem", 0.9, 0.3, axis=ax, sep=0.7, line=0.6), Thread=mat("Bind", 0.85, 0.8, axis=ax, sep=0.7, line=0.4)), R, at,
          keep=lambda V, k: np.hypot(V[:, 0], V[:, 1]) < 0.16 if k == "Thread" else np.ones(len(V), bool))      # 날밑에 늘어진 잔실은 뺀다
    N = lambda *p: R @ A(*p) + at
    # 붉은 실: 타래에서 풀려 → 바닥에 고리를 그리고 → 바늘귀로 올라가 꿰고 → 꼬리를 드리운다
    g = 0.035
    path = spline([C + unit(A(0.66, -0.72, 0.10)) * (Rb - 0.12), C + unit(A(0.80, -0.62, -0.30)) * (Rb + 0.13), (0.45, -0.60, 0.12), (0.80, -0.75, g), (1.22, -0.60, g), (1.20, -0.25, g),
                   (0.85, -0.42, g + 0.06), (1.20, -0.85, g + 0.04), (1.72, -0.65, g), (1.95, -0.45, 0.35), (1.80, -0.50, 1.0), N(0.35, 0.10, EYE), N(0.14, 0, EYE), N(-0.14, 0, EYE),
                   N(-0.30, -0.12, EYE + 0.08), N(-0.36, -0.26, EYE + 0.24), N(-0.36, -0.30, EYE + 0.40) + A(0, 0, -0.25)], 700)
    yarn("Red", path, 0.022, red, 0.09)
