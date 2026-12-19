# -*- coding: utf-8 -*-
"""Daphne — 서향꽃 송이(네 갈래 작은 꽃이 둥글게 모인 다발, 둘러 난 갸름한 잎), 흩날리는 꽃가루"""
import numpy as np
from bloom import A, flower, frame, sheet
from lib import OPT, ball, mat, spline, tube, unit


def build():
    OPT.update(el=14, az=0, lens=80, sep=11, ground=False, fill=0.95, sun=2.4, amb=0.7, sky=0.55, gamma=1.15, zj=0.02)
    pet = mat("Petal", 0.95, 0.8, hd=True, sep=0.95, crease=False)
    tub = mat("Tube", 0.55, 0.7, hd=True, sep=0.85, crease=False)
    dark = mat("Dark", 0.02, 1.0, hatch=False, line=0.4)
    sta = mat("Stamen", 1.0, 0.9, hatch=False, line=0.45)
    leaf = mat("Leaf", 0.26, 0.32, 0.2, hd=True, sep=0.9, crease=False)
    mid = mat("Mid", 0.95, 0.8, hatch=False, line=0.5)
    bark = mat("Bark", 0.40, 0.9, hd=True, sep=0.85)
    bud = mat("Bud", 0.34, 0.6, hd=True, red=True, sep=0.8, crease=False)
    pol = mat("Pollen", 1.0, 0.9, hatch=False, line=0.7)
    C = A(0, 0, 0)
    # 꽃 자리(손으로 고른 방향: 앞에서 보이는 열다섯) — (가로각, 세로각)
    spots = [(-2, 16), (-50, 10), (48, 14), (-28, 52), (30, 54), (-84, 36), (84, 38), (-86, -10), (86, -8), (-24, -22), (26, -24), (-62, -30), (64, -30), (0, 84), (-110, 60), (110, 60)]
    buds = [(-60, 78), (10, 70), (70, 76)]
    d_ = lambda a, b: A(np.sin(np.radians(a)) * np.cos(np.radians(b)), -np.cos(np.radians(a)) * np.cos(np.radians(b)), np.sin(np.radians(b)))
    line = [(0.05, 0.0), (0.18, 0.07), (0.40, 0.09), (0.60, 0.05), (0.76, -0.03)]
    wd = [0.07, 0.15, 0.205, 0.180, 0.095, 0.006]
    for k, (a, b) in enumerate(spots):
        d = d_(a, b)
        p = C + d * (1.30 + 0.07 * np.sin(k * 2.3))
        tube("Tb%d" % k, np.array([C + d * 0.35, C + d * 0.8, p - d * 0.05, p + d * 0.02]), [0.07, 0.09, 0.10, 0.12], tub, n=16, hd="v")
        ph = (10, 48, 30, 55, 20, 35, 5, 40, 62, 30, 70, 15, 50, 25, 0, 40)[k]
        # 마주난 두 쌍: 바깥 쌍이 조금 크고 낮다
        flower("Fa%d_" % k, p, d, 2, line, wd, pet, phase=ph, jit=0.5, seed=k, k=1.04, cup=-0.22, wave=0.05, ridge=0.018, ns=44, nt=25)
        flower("Fb%d_" % k, p + d * 0.025, d, 2, line, wd, pet, phase=ph + 90, jit=0.5, seed=k + 40, k=0.94, cup=-0.22, wave=0.05, ridge=0.018, ns=44, nt=25)
        R = frame(d)
        q = np.linspace(0, 2 * np.pi, 4, endpoint=False) + np.radians(ph + 45)
        ball("Ey%d" % k, p + d * 0.06, 0.105, dark, 14, sq=(1, 1, 1))
        for j in range(4):
            ball("Sm%d_%d" % (k, j), p + d * 0.13 + R @ A(0.065 * np.cos(q[j]), 0.065 * np.sin(q[j]), 0), 0.030, sta, 10)
    ball("Deep", C, 1.12, mat("Deep", 0.03, 1.0, axis=(0, 0, 1)), 40)                          # 꽃 사이 깊은 그늘
    # 덜 핀 붉은 봉오리 셋(한 곳)
    for k, (a, b) in enumerate(buds):
        d = unit(d_(a, b) + A(0, 0, 0.0))
        s = np.linspace(0, 1, 30)
        tube("Bd%d" % k, C + np.outer(1.30 + 0.85 * s, d), np.interp(s, [0, 0.4, 0.62, 0.85, 1], [0.07, 0.075, 0.15, 0.11, 0.015]), bud, n=24, hd="v")
    # 잎: 송이 아래 돌려난 두꺼운 잎, 흰 가운데맥
    LW = [0.05, 0.17, 0.30, 0.36, 0.32, 0.18, 0.01]
    for k, (a, L, up_, dz) in enumerate(((-96, 2.45, 0.10, -0.10), (96, 2.45, 0.12, -0.10), (-62, 2.30, -0.12, -0.45), (64, 2.30, -0.10, -0.45), (-24, 1.95, -0.50, -0.72), (28, 1.95, -0.48, -0.70), (-128, 2.35, 0.55, 0.1), (130, 2.35, 0.55, 0.1), (178, 2.3, 0.9, 0.2))):
        h = A(np.sin(np.radians(a)), -np.cos(np.radians(a)), 0)
        b0 = C + A(0, 0, -0.80)
        pts = [b0 + h * 0.15, b0 + h * L * 0.35 + A(0, 0, 0.18 + up_ * 0.35), b0 + h * L * 0.70 + A(0, 0, 0.16 + up_ * 0.75 + dz * 0.3), b0 + h * L + A(0, 0, up_ + dz)]
        n = unit(A(0, -0.55, 1.0) + h * 0.15)
        sheet("Lf%d" % k, pts, n, LW, leaf, cup=0.30, vein=38, ridge=0.015, seed=k, ns=110, nt=51, solid=0.03)
        c = spline(pts, 60)
        T = unit(np.gradient(c, axis=0))
        N = np.cross(unit(np.cross(T, np.broadcast_to(n, T.shape))), T)
        tube("Md%d" % k, c + N * 0.03, np.linspace(0.032, 0.008, 60), mid, n=8)
    tube("Twig", spline([C + A(0, 0, -0.35), C + A(0.02, 0, -1.2), C + A(-0.06, 0.05, -1.9), C + A(0.05, 0.05, -2.45)], 50), np.linspace(0.14, 0.17, 50), bark, n=20)
    # 바람에 실려 오른쪽 위로 흩어지는 꽃가루
    for k, (x, z, r) in enumerate(((1.75, 1.30, 0.065), (2.05, 1.62, 0.05), (2.42, 1.72, 0.07), (2.30, 1.28, 0.04), (2.85, 1.98, 0.055), (2.72, 1.48, 0.045), (3.20, 1.82, 0.04), (1.50, 1.75, 0.045), (1.95, 2.02, 0.04), (3.35, 2.25, 0.05), (2.55, 2.28, 0.035),
                                   (-1.85, 1.45, 0.05), (-2.25, 1.75, 0.04), (-1.60, 1.85, 0.035), (-2.65, 1.42, 0.045), (3.05, 1.18, 0.035))):
        ball("Po%d" % k, (x, -0.4, z), r, pol, 12)
