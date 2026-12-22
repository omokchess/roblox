# -*- coding: utf-8 -*-
"""에스토카다 — 검술 도해의 원 한가운데를 찍은 쇠 컴퍼스(한 점으로 모은 찌르기). 원은 붉은 먹으로 그렸다"""
import numpy as np
from gear import A, black, px, rays, shot
from lib import OPT, RH, RW, ball, fbm3, grid, lathe, mat, spline, tube, unit
from props import STAND, basis, beam, brass, cutout, shaft


def build():
    OPT.update(el=33, az=0, lens=70, sep=11.5, fill=0.95, gamma=1.1, sky=0.85, amb=0.5, zj=0.02, crease=0.12)
    pap = mat("Paper", 0.93, 0.9, axis=(0.3, 1, 0), sep=1.15, crease=False)
    iron = mat("Iron", 0.42, 0.3, 0.8, hd=True, sep=0.8)
    br = brass("Brass", 0.72, sep=0.75)
    red = mat("Ink", 0.36, 0.9, hd=True, red=True, sep=0.7, line=0.6)
    ln = black("Line", 0.3)
    dot = black("Dot", 0.5)
    # 도해 종이: 귀가 말린 넓은 한 장
    u, v = np.meshgrid(np.linspace(-1, 1, 300), np.linspace(-1, 1, 220))
    W, D = 2.75, 2.05
    curl = lambda x, y: 0.30 * np.clip((x / W * 0.8 + y / D * 0.6 - 0.98) / 0.42, 0, 1) ** 1.6 + 0.34 * np.clip((-x / W * 0.8 - y / D * 0.6 - 0.98) / 0.42, 0, 1) ** 1.6 + 0.012 * fbm3(np.stack([x, y, 0 * x], -1), 0.8, 3, 2)
    X, Y = u * W, v * D
    grid("Paper", np.stack([X, Y, 0.03 + curl(X, Y)], -1), pap, solid=0.02)
    on = lambda q: np.column_stack([q, 0.045 + curl(np.asarray(q)[:, 0], np.asarray(q)[:, 1])])
    r = 1.52
    seg = lambda a, b, n=40: np.linspace(0, 1, n)[:, None] * (np.asarray(b) - np.asarray(a)) + np.asarray(a)
    e = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    tube("Circle", on(np.stack([r * np.cos(e), r * np.sin(e)], -1)), 0.030, red, closed=True, n=8)
    c4 = [(r * np.cos(a), r * np.sin(a)) for a in np.radians((45, 135, 225, 315))]
    for i in range(4):                                             # 안에 든 네모와 그 대각선(발 디딤 자리)
        tube("Sq%d" % i, on(seg(c4[i], c4[(i + 1) % 4])), 0.013, ln, n=6)
    for i, (a, b) in enumerate(((c4[0], c4[2]), (c4[1], c4[3]), ((-r * 1.12, 0), (r * 1.12, 0)), ((0, -r * 1.12), (0, r * 1.12)), ((-r, 0), (0, r)), ((0, r), (r, 0)), ((r, 0), (0, -r)), ((0, -r), (-r, 0)))):
        tube("Ch%d" % i, on(seg(a, b)), 0.010, ln, n=6)
    for i, a in enumerate(np.radians(np.arange(0, 360, 45))):
        lathe("Dot%d" % i, [(0.045, 0), (0.001, 0.012)], dot, n=20, at=on(np.array([(r * np.cos(a), r * np.sin(a))]))[0])
    # 컴퍼스: 한 다리는 한가운데를 찍고, 한 다리는 원을 딛는다
    piv = A(0.52, 0.12, 3.75)
    feet = (A(0, 0, 0.02), A(r * np.cos(np.radians(-22)), r * np.sin(np.radians(-22)), 0.05))
    for i, q in enumerate(feet):
        d = unit(q - piv)
        m = piv + d * np.linalg.norm(q - piv) * 0.62
        s = -1 if i == 0 else 1
        beam("Leg%d" % i, piv + d * 0.10 + A(s * 0.03, 0, 0), m, (0.25, 0.17), iron, face=(0.2, -1, 0.1), r=0.04, grain=0.0)
        L = np.linalg.norm(q - m)
        lathe("Sock%d" % i, [(0.12, -0.12), (0.165, -0.08), (0.165, 0.04), (0.12, 0.08), (0.10, 0.16)], br, n=40, at=m, R=basis(d, A(1, 0, 0)))
        lathe("Pt%d" % i, [(0.095, 0.10), (0.085, L * 0.5), (0.05, L * 0.8), (0.004, L)], iron, n=36, at=m, R=basis(d, A(1, 0, 0)))
    lathe("Hinge", [(0.001, -0.18), (0.30, -0.18), (0.34, -0.14), (0.34, 0.14), (0.30, 0.18), (0.12, 0.19), (0.11, 0.26), (0.001, 0.28)], br, n=70, at=piv, R=basis(A(0.05, -1, 0.15), A(1, 0, 0)))
    shaft("Knob", [(0.10, 0.30), (0.12, 0.38), (0.075, 0.46), (0.085, 0.72), (0.12, 0.80), (0.08, 0.88), (0.001, 0.90)], br, at=piv, smooth=0)
    # 다리 사이를 벌려 잡는 활(놋쇠)
    a, b = (piv + (q - piv) * 0.46 for q in feet)
    mid = (a + b) / 2
    tube("Arc", spline([a, a * 0.6 + b * 0.4 + A(0, -0.06, -0.12), a * 0.3 + b * 0.7 + A(0, -0.06, -0.10), b + A(0.24, -0.04, 0.10)], 60), 0.040, br, n=12)
    f = shot()
    B = np.zeros((RH, RW))
    c = px(feet[0])[0]
    rays(B, c, [(158, 0, 58), (186, 0, 84), (214, 0, 56), (244, 0, 62), (272, 0, 50)], 26, 9, ry=0.75)        # 막 찍힌 자리
    f["black"] = B
    return f
