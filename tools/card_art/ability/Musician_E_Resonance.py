# -*- coding: utf-8 -*-
"""공명 — 공명상자 위에 꽂힌 소리굽쇠, 열린 상자 입에서 번지는 소리 물결, 곁에 누운 붉은 펠트 망치"""
import numpy as np
from carve import box, sdf
from gear import back, black, px, shot, stroke
from lib import OPT, RH, RW, ball, mat, spline, tube
from props import A, brass, rot, shaft, unit, wood

L, D, H = 2.5, 1.15, 0.95          # 상자 길이(x)·깊이(y)·높이(z), 입은 +x 끝


def build():
    OPT.update(el=17, az=38, lens=75, sep=11.5, fill=0.94, gamma=1.1, sky=0.85, amb=0.42, zj=0.02, crease=0.12,
               frame=[(-1.4, -0.7, 0), (-1.4, 0.7, 0), (1.4, 0.7, 0), (1.3, -1.3, 0), (-0.25, 0, 3.45), (2.35, 0, 0.6), (-0.6, -1.3, 0)])
    oak = wood("Oak", 0.40, axis=unit(A(0, 0.6, 0.8)))
    rail = wood("Rail", 0.36, axis=unit(A(0, 0.6, 0.8)), sep=0.9)
    hole = black("Hole", 0.6)
    steel = mat("Steel", 0.86, 0.25, 0.9, hd=True, sep=0.9)
    collar = brass("Collar", 0.6)
    felt = mat("Felt", 0.42, 0.95, axis=(1, 0.2, 0.3), red=True, sep=0.85)
    handle = wood("Handle", 0.55, axis=(1, 0, 0), sep=0.8)

    # 상자: 판 다섯 장(+x 끝은 열림), 밑판은 조금 넓은 받침
    t = 0.075

    def shell(P):
        outer = box(P, A(L / 2, D / 2, H / 2), 0.025, at=(0, 0, H / 2 + 0.10))
        inner = box(P, A(L / 2, D / 2 - t, H / 2 - t), 0.01, at=(t, 0, H / 2 + 0.10))
        return np.maximum(outer, -inner)
    sdf("Box", shell, A(-L / 2 - 0.05, -D / 2 - 0.05, 0.05), A(L / 2 + 0.05, D / 2 + 0.05, H + 0.15), 0.012, oak)
    for k, x in enumerate((-L / 2 + 0.22, L / 2 - 0.22)):                       # 밑 받침 둘(양 끝을 가로지르는 각목)
        sdf("Foot%d" % k, lambda P, x=x: box(P, A(0.09, D / 2 + 0.08, 0.05), 0.02, at=(x, 0, 0.05)), A(x - 0.12, -D / 2 - 0.12, -0.01),
            A(x + 0.12, D / 2 + 0.12, 0.11), 0.01, rail)
    sdf("Dark", lambda P: box(P, A(L / 2 - 0.25, D / 2 - t - 0.01, H / 2 - t - 0.01), 0.0, at=(-0.15, 0, H / 2 + 0.10)), A(-L / 2, -D / 2, 0.1),
        A(L / 2, D / 2, H + 0.1), 0.02, hole)

    # 소리굽쇠: 놋쇠 받이에 꽂힌 자루, 둥글게 휜 밑동에서 곧게 선 두 갈래
    x0, top = -0.25, H + 0.10
    shaft("Socket", [(0.17, 0), (0.17, 0.04), (0.13, 0.07), (0.10, 0.10), (0.085, 0.16), (0.09, 0.19), (0.001, 0.19)], collar, at=(x0, 0, top - 0.01))
    stem = [(x0, 0, top + 0.12), (x0, 0, top + 0.6)]
    tube("Stem", spline(stem, 20), np.linspace(0.072, 0.064, 20), steel, n=20)
    ball("Knob", (x0, 0, top + 0.64), 0.10, steel, 20, sq=(1, 1, 0.9))
    g, h0 = 0.21, top + 0.66                                                       # 갈래 사이 반폭, 휨이 시작하는 높이
    a = np.linspace(np.pi, 2 * np.pi, 41)
    left = np.stack([np.full(24, x0 - g), np.zeros(24), np.linspace(h0 + 1.55, h0 + g, 24)], -1)
    arc = np.stack([x0 + g * np.cos(a), 0 * a, h0 + g + g * np.sin(a)], -1)
    U = np.vstack([left[:-1], arc, (left * A(-1, 1, 1) + A(2 * x0, 0, 0))[::-1][1:]])
    tube("Fork", U, 0.095, steel, n=18, flat=0.75)

    # 붉은 펠트 망치: 상자 앞 탁자에 비스듬히 누웠다
    hd = unit(A(-0.45, -1, 0))
    c = A(0.45, -0.95, 0.155)
    tube("Handle", [c + hd * 0.15, c + hd * 0.6, c + hd * 1.05], [0.05, 0.045, 0.055], handle, n=12)
    side = unit(np.cross(hd, A(0, 0, 1)))
    tube("Head", [c - side * 0.24, c - side * 0.22, c + side * 0.22, c + side * 0.24], [0.145, 0.155, 0.155, 0.145], felt, n=28, hd="v")
    f = shot()

    # 떨림: 두 갈래 끝 양옆의 짧은 활, 상자 입에서 오른쪽으로 번지는 물결
    B = np.zeros((RH, RW))
    for sd in (-1, 1):
        for j in range(3):
            o = A(x0 + sd * (g + 0.22 + 0.15 * j), 0, h0 + 1.30)
            q = np.stack([o[0] + 0.05 * sd * np.cos(np.linspace(-0.9, 0.9, 12)), 0 * np.ones(12), o[2] + (0.32 + 0.06 * j) * np.sin(np.linspace(-0.9, 0.9, 12))], -1)
            stroke(B, px(q), [1, 5 - j, 5 - j, 1])
    m = A(L / 2 + 0.05, 0, H / 2 + 0.10)
    for j, r in enumerate((0.42, 0.68, 0.94)):
        e = np.linspace(-0.85, 0.85, 30)
        q = m + np.stack([r * np.cos(e), 0 * e, r * np.sin(e) * 0.9], -1)
        stroke(B, px(q), [1, 7 - j * 1.4, 7 - j * 1.4, 1])
    f["black"] = B * back(f)
    return f
