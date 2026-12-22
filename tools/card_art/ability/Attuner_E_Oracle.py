# -*- coding: utf-8 -*-
"""신탁 — 고리에 매달린 놋쇠 아스트롤라베(별을 가리키는 칼끝 장식 그물판, 눈금 테, 가로지른 자, 가운데 못에 박힌 붉은 돌)"""
import numpy as np
from carve import cap, sdf
from lib import OPT, grid, mat, spline
from props import A, hoop, rot, shaft


def build():
    OPT.update(el=6, az=0, lens=80, sep=11.5, ground=False, fill=0.95, gamma=1.35, hi=72, sky=0.9, amb=0.42, zj=0.02, crease=0.12)
    mater = mat("Mater", 0.55, 0.35, 0.5, hd=True, sep=0.9)
    plate = mat("Plate", 1.0, 0.7, 0.0, hd=True, sep=1.05)
    rete_m = mat("Rete", 0.60, 0.35, 0.45, axis=(0.3, 0.2, 1), sep=0.85)
    rule_m = mat("Rule", 0.70, 0.35, 0.5, axis=(0.5, 0.3, 1), sep=0.85)
    gem = mat("Gem", 0.30, 0.15, axis=(0.3, 0.2, 1), red=True, sep=0.8, crease=False)
    # 판 자리: 국소 x 오른쪽, y 위, z 보는 쪽 → 장면(조금 돌려 테 두께가 보이게)
    R = rot((0, 0, 1), 22) @ rot((1, 0, 0), 8) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], np.float64)
    C = A(0, 0, 0)
    put = lambda P: np.asarray(P, np.float64) @ R.T + C

    # 어미판: 눈금 새긴 테(두껍게 솟음) 안에 고도선·자오선을 새긴 판
    nr, na = 320, 1440
    r = np.linspace(0.002, 1.0, nr)[:, None]
    a = np.linspace(0, 2 * np.pi, na, endpoint=False)[None]
    X, Y = r * np.cos(a), r * np.sin(a)
    groove = lambda d, w: 1 - np.clip(np.abs(d) / w, 0, 1) ** 2
    g = np.zeros(X.shape)
    for k, (cy, rr) in enumerate(((-0.10, 0.70), (0.02, 0.55), (0.12, 0.43), (0.20, 0.32), (0.26, 0.22), (0.31, 0.13))):   # 고도선
        g = np.maximum(g, groove(np.hypot(X, Y - cy) - rr, 0.010))
    for rr in (0.36, 0.55):                                                                          # 회귀선·적도
        g = np.maximum(g, groove(r - rr, 0.008) * 0.8)
    g = np.maximum(g, groove(X, 0.008) * (Y < 0.83))                                                  # 자오선
    g = np.maximum(g, groove(Y + 0.10, 0.008) * (np.abs(X) < 0.83))                                   # 지평선
    tick = np.where(r > 0.93, groove(np.sin(a * 36) * 0.06, 0.012), groove(np.sin(a * 72) * 0.04, 0.010) * (r > 0.955))
    limb = np.clip((r - 0.855) / 0.012, 0, 1)
    h = 0.07 * (1 - limb) + 0.16 * limb - 0.010 * g * (1 - limb) - 0.012 * tick * limb - 0.004 * (np.abs(r - 0.925) < 0.004)
    top = np.dstack([X, Y, h])
    grid("Mater", put(top), plate, cu=True, hd="u")
    side = np.stack([top[-1] * A(1, 1, 0) + A(0, 0, z) for z in np.linspace(0.16, 0.0, 8)])
    grid("Rim", put(side), mater, cu=True, hd="u")
    grid("Back", put(np.dstack([X[::8], Y[::8], 0 * X[::8]])[::-1]), mater, cu=True)

    # 그물판(리테): 바깥 고리, 치우친 황도 고리, 십자 살, 별을 가리키는 칼끝 장식
    def rete(P):
        q = P * A(1, 1, 0)
        rr = np.hypot(P[:, 0], P[:, 1])
        d = np.abs(rr - 0.835) - 0.028
        d = np.minimum(d, np.abs(np.hypot(P[:, 0], P[:, 1] - 0.24) - 0.56) - 0.035)
        d = np.minimum(d, np.maximum(np.abs(P[:, 0]) - 0.026, rr - 0.84))
        d = np.minimum(d, np.maximum(np.abs(P[:, 1] + 0.10) - 0.024, rr - 0.84))
        d = np.minimum(d, rr - 0.085)
        for (x0, y0), (x1, y1), w in (((-0.30, -0.52), (-0.48, -0.34), 0.05), ((0.30, -0.52), (0.50, -0.30), 0.05), ((-0.54, 0.30), (-0.70, 0.22), 0.045),
                                      ((0.55, 0.32), (0.70, 0.18), 0.045), ((-0.22, 0.78), (-0.36, 0.60), 0.04), ((0.22, 0.78), (0.38, 0.62), 0.04),
                                      ((0.0, -0.74), (-0.14, -0.62), 0.04), ((-0.02, 0.30), (-0.20, 0.20), 0.035), ((0.62, -0.10), (0.46, -0.22), 0.04)):
            d = np.minimum(d, cap(q, A(x0, y0, 0), A(x1, y1, 0), w, 0.004))
        for s in (-1, 1):                                                                            # 아래쪽 덩굴 장식
            c = spline([(s * 0.05, -0.30, 0), (s * 0.22, -0.26, 0), (s * 0.30, -0.40, 0), (s * 0.20, -0.48, 0), (s * 0.13, -0.40, 0)], 24)
            for i in range(len(c) - 1):
                d = np.minimum(d, cap(q, c[i], c[i + 1], 0.018, 0.018))
        return np.maximum(d, np.abs(P[:, 2] - 0.095) - 0.022)
    sdf("Rete", rete, A(-0.9, -0.9, 0.06), A(0.9, 0.9, 0.13), 0.0055, rete_m, R=R, at=C)

    # 자(알리다드): 가운데 못에 꿰여 비스듬히 가로지른다, 끝은 뾰족
    th = np.radians(-32)
    u, v = A(np.cos(th), np.sin(th), 0), A(-np.sin(th), np.cos(th), 0)

    def rule(P):
        s, t = P @ u, P @ v
        w = 0.04 * np.clip((0.93 - np.abs(s)) / 0.22, 0, 1) + 0.002
        d = np.maximum(np.abs(t) - w, np.abs(s) - 0.93)
        d = np.minimum(d, np.hypot(s, t) - 0.085)
        return np.maximum(d, np.abs(P[:, 2] - 0.15) - 0.02)
    sdf("Rule", rule, A(-1, -1, 0.11), A(1, 1, 0.19), 0.0055, rule_m, R=R, at=C)
    shaft("Pin", [(0.05, 0.0), (0.05, 0.21), (0.09, 0.22), (0.09, 0.25), (0.001, 0.25)], rule_m, at=C, R=R, smooth=0)

    # 왕관(옥좌)과 고리: 테 꼭대기에 솟은 둥근 장식, 걸쇠, 큰 고리
    def throne(P):
        x, y = P[:, 0], P[:, 1]
        d = np.hypot(x, y - 1.13) - 0.17
        d = np.minimum(d, np.maximum(np.abs(x) - (0.30 - 0.55 * (y - 0.90)), np.abs(y - 1.0) - 0.10))
        for s in (-1, 1):
            d = np.minimum(d, np.hypot(x - s * 0.17, y - 1.03) - 0.09)
        d = np.maximum(d, -(np.hypot(x, y - 1.13) - 0.07))
        d = np.maximum(d, 0.98 - np.hypot(x, y) + 0.04 * (y < 0.95))
        return np.maximum(d, np.abs(P[:, 2] - 0.08) - 0.075)
    sdf("Throne", throne, A(-0.45, 0.82, -0.02), A(0.45, 1.35, 0.18), 0.006, mater, R=R, at=C)
    hoop("Shackle", put(A(0, 1.13, 0.08)), R @ rot((0, 1, 0), 90), 0.12, 0.032, rule_m)
    hoop("Ring", put(A(0, 1.42, 0.08)), R, 0.21, 0.04, rule_m)
    shaft("Gem", [(0.075, 0.245), (0.07, 0.27), (0.05, 0.295), (0.001, 0.305)], gem, at=C, R=R, smooth=40)
