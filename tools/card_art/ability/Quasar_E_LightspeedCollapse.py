# -*- coding: utf-8 -*-
"""광속 붕괴 — 빛의 빠르기를 재는 톱니바퀴(피조의 바퀴). 잇새를 지난 빛줄기가 거울에 닿는다"""
import numpy as np
from gear import px, stroke
from lib import grid, lathe, mat, rot, tube, ball
from props import A, basis, beam, brass, cutout, look, marks, pen, red, wood, arcs, oval


def build():
    look(el=11, az=-24, side=0.66, fill=0.86)
    br = brass("Wheel", 0.64, axis=(0.3, 0.2, 1), sep=0.92)
    dk = wood("Stand", 0.34, axis=(0.2, 0.3, 1), sep=0.85)
    ir = mat("Iron", 0.30, 0.35, 0.8, axis=(0, 1, 0), sep=0.75)
    C = A(0, 0, 2.02)
    R = basis(A(0, -1, 0), A(1, 0, 0))
    n, r0, r1 = 22, 1.24, 1.50
    p = []
    for k in range(n):
        g = 2 * np.pi * k / n
        for u, r in ((0.0, r0), (0.04, r1), (0.46, r1), (0.50, r0)):
            a = g + u * 2 * np.pi / n
            p.append((r * np.cos(a), r * np.sin(a)))
    holes = []
    for k in range(5):                             # 살 사이 창
        g = np.radians(np.linspace(72 * k + 10, 72 * k + 62, 14))
        holes.append(np.concatenate([np.stack([1.02 * np.cos(g), 1.02 * np.sin(g)], -1), np.stack([0.40 * np.cos(g[::-1]), 0.40 * np.sin(g[::-1])], -1)]))
    cutout("Wheel", p, 0.075, br, R, C, r=0.012, vox=0.015, holes=holes)
    lathe("Hub", [(0.001, 0.34), (0.12, 0.34), (0.16, 0.28), (0.20, 0.10), (0.20, -0.62), (0.001, -0.62)], ir, n=50, at=C, R=R)
    beam("Post", A(0, 0.42, 0.1), A(0, 0.42, 2.25), (0.34, 0.26), dk)
    beam("Base", A(-1.45, 0.35, 0.11), A(1.45, 0.35, 0.11), (0.95, 0.22), dk, face=(0, 0, 1))
    tube("Crank", [C + A(0, -0.32, 0), C + A(0.05, -0.36, 0)], 0.05, ir)
    # 빛: 오른쪽 위 이 사이를 스치는 곧은 줄기(장면 좌표, 바퀴 뒤로 지나간다)
    g = np.radians(2 * 180 * 2.75 / n)
    q = C + 1.38 * A(np.cos(g), 0, np.sin(g))
    d = A(0.42, 1.0, 0.0) / np.hypot(0.42, 1.0)
    # 붉은 띠: 굴대에 감긴 벨트
    a = np.linspace(0, 2 * np.pi, 60)
    tube("Belt", C + np.stack([0.24 * np.cos(a), 0 * a - 0.20, 0.24 * np.sin(a)], -1), 0.055, red(), n=8)
    # 거울(왼쪽 앞에 비스듬히 선 둥근 거울) — 빛은 오른쪽 뒤에서 와 잇새를 지나 여기 맺힌다
    m = q + A(-1, 0, 0) * 0 + A(1.05, -0.9, 0.0)
    f = marks(lambda B: arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.72, 118, 172, 9), (1.72, 196, 236, 9), (1.90, 128, 162, 6)]))
    L = np.zeros(f["ob"].shape)
    o = px(q)[0]
    v = A(1.0, -0.30) / np.hypot(1.0, 0.30)
    H, W = f["ob"].shape
    back = (f["ob"] == 0) | (f["ob"] == 30000)
    for s, w0, w1 in ((-1, 5, 15), (0, 7, 9), (1, 5, 15)):                     # 잇새에서 오른쪽 위로 벌어지는 빛
        e = o + v * 330 + A(0.29, 0.96) * s * 62
        stroke(L, np.array([o + A(0.29, 0.96) * s * 12, (o + e) / 2, e]), [w0, w1, 2])
    K = np.zeros(f["ob"].shape)
    stroke(K, np.array([o - v * 640, o - v * 320, o]), [2, 10, 12])
    f["black"] = np.maximum(f["black"], np.maximum(L, K * back))
    return f
