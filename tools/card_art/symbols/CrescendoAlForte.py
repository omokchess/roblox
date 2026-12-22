# -*- coding: utf-8 -*-
"""Cresc. al forte — 점점 커지는 소리의 물결에 줄이 모두 끊어져 튕겨 나가는 바이올린(몸통은 온전한 게임 바이올린, 비율 그대로)"""
import numpy as np
from gear import A, aim, back, black, px, shot, stroke, whole
from lib import OPT, RH, RW, mat, spline, tube, unit


def build():
    OPT.update(el=4, az=0, lens=90, sep=11.0, ground=False, fill=0.93, gamma=1.0, sky=0.9, amb=0.5, zj=0.012, crease=0.12)
    a = np.radians(27)
    RR = aim(A(np.sin(a), 0.05, np.cos(a)), A(-0.26, -1.0, 0.10))        # 앞판이 보는 쪽으로, 목이 오른쪽 위로
    S = lambda p: np.asarray(p, np.float64) @ RR.T
    ax = RR[:, 2]
    whole("Violin_Off", dict(ViolinTop=mat("Top", 0.86, 0.45, 0.1, axis=RR @ A(1, 0.25, 0.12), sep=0.9), ViolinMaple=mat("Maple", 0.42, 0.35, 0.2, axis=ax, sep=0.8),
                             ViolinEbony=mat("Ebony", 0.06, 0.25, 0.3, axis=ax, sep=0.8, crease=False), ViolinSilver=mat("Silver", 0.8, 0.3, 0.6, axis=ax, sep=0.8, line=0.5),
                             ViolinBridge=mat("Pale", 0.95, 0.6, axis=ax, sep=0.8, line=0.8)), RR)
    cord = black("String", 0.55)
    red = mat("RedString", 0.0, 1.0, red=True, crease=False, line=0.75)

    # 끊어진 줄 넷: 줄머리 쪽과 줄걸이판 쪽이 저마다 튕겨 말린다(손 좌표 x, y, z — 바이올린 자리)
    def whip(nm, pts, r0, turns, m, hand=1, r=0.009):
        p = spline(pts, 70)
        e, dr = p[-1], unit(p[-1] - p[-3])
        a0 = np.arctan2(dr[2], dr[0]) - hand * np.pi / 2
        t = np.linspace(0, turns * 2 * np.pi, 80)
        rr = r0 * (1 - 0.80 * t / t[-1])
        c = e - r0 * A(np.cos(a0), 0, np.sin(a0))
        cu = c + np.stack([rr * np.cos(a0 + hand * t), -0.03 * t / 6, rr * np.sin(a0 + hand * t)], -1)
        q = np.vstack([p, cu[1:]])
        tube(nm, S(q), np.interp(np.linspace(0, 1, len(q)), [0, 0.8, 1], [r, r, r * 0.6]), m, n=8)
    n0 = lambda x: (x, 0.25, 0.30)
    whip("U0", [n0(0.03), (0.07, 0.36, 0.10), (0.22, 0.46, 0.12), (0.38, 0.5, 0.14), (0.46, 0.5, 0.30)], 0.09, 1.6, red, 1, 0.012)
    whip("U1", [n0(0.01), (0.00, 0.40, 0.05), (0.10, 0.5, -0.06), (0.30, 0.5, -0.16), (0.50, 0.5, -0.10)], 0.085, 1.4, cord, 1)
    whip("U2", [n0(-0.01), (-0.06, 0.40, 0.10), (-0.24, 0.5, 0.02), (-0.40, 0.5, 0.10), (-0.44, 0.5, 0.26)], 0.09, 1.5, cord, -1)
    whip("U3", [n0(-0.03), (-0.10, 0.36, 0.24), (-0.26, 0.45, 0.28), (-0.36, 0.5, 0.46)], 0.085, 1.4, cord, -1)
    t0 = A(-0.01, 0.46, -1.24)
    whip("L0", [t0, t0 + A(-0.12, 0.06, 0.07), t0 + A(-0.32, 0.05, 0.06), t0 + A(-0.50, 0, -0.10)], 0.075, 1.5, cord, 1)
    whip("L1", [t0, t0 + A(0.10, 0.08, 0.06), t0 + A(0.28, 0.06, 0.05), t0 + A(0.48, 0, -0.12)], 0.075, 1.5, cord, -1)
    f = shot()
    B = np.zeros((RH, RW))
    c = A(px(S(A(0, 0.2, -0.80)))[0][0], RH * 0.53)
    # 점점 커지는 소리: 안쪽은 짧고 가늘고 잔잔하게, 밖으로 갈수록 길고 굵고 거칠게 떤다
    for R, h, w, am in ((270, 13, 8, 0), (375, 21, 15, 3), (500, 29, 26, 8), (650, 36, 42, 14)):
        for sg in (1, -1):
            t = np.radians(np.linspace(-h, h, 160))
            q = R + am * np.sin(t * 26 + sg)
            stroke(B, c + np.stack([sg * q * np.cos(t), q * np.sin(t)], -1), w * np.sin(np.linspace(0.06, np.pi - 0.06, 50)) ** 0.7)
    f["black"] = B * back(f)
    return f
