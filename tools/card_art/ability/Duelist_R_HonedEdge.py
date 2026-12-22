# -*- coding: utf-8 -*-
"""날 세우기 — 손잡이를 돌리는 둥근 숫돌과 나무 받침틀(청의 검사의 네모 숫돌과 다르게 바퀴꼴)"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, fbm3, grid, lathe, mat, rot, spline, tube
from props import A, basis, board, look, unit, wood


def build():
    look(el=17, az=-32, side=0.72, fill=0.92)
    stone = mat("Stone", 0.72, 0.95, axis=(0, 1, 0.0), sep=1.0)
    face = mat("Face", 0.62, 0.95, axis=(0.3, 0.2, 1), sep=1.05)
    oak = wood("Oak", 0.48, axis=(0.1, 1, 0.3))
    oak2 = wood("Oak2", 0.36, axis=(1, 0.1, 0.2))
    iron = mat("Iron", 0.30, 0.35, 0.8, hd=True, sep=0.75)
    red = mat("Grip", 0.36, 0.6, hd=True, red=True, sep=0.75)
    Ra, C, W = 1.22, A(0, 0, 2.02), 0.24
    Rx = basis(A(0, -1, 0), A(1, 0, 0))                          # 굴대는 y(앞뒤)
    # 바퀴: 조금 닳아 고르지 않은 둘레, 가운데 네모 나무 굴대통
    a = np.linspace(0, 2 * np.pi, 360, endpoint=False)[None]
    pr = np.array([(0.24, -W), (0.7, -W - 0.01), (Ra - 0.05, -W), (Ra, -W + 0.05), (Ra - 0.02, 0.0), (Ra, W - 0.05), (Ra - 0.05, W), (0.7, W + 0.01), (0.24, W)])
    t = np.linspace(0, len(pr) - 1, 200)
    r, z = (np.interp(t, range(len(pr)), pr[:, i])[:, None] for i in (0, 1))
    r = r + 0.014 * fbm3(np.stack([np.cos(a) + 0 * z, np.sin(a) + 0 * z, z + 0 * a], -1), 3, 4, 3)
    grid("Wheel", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) @ Rx.T + C, face, cu=True)
    board("Hub", (0.42, 0.42, 0.62), oak2, R=Rx @ rot((0, 0, 1), 20), at=C, seed=8)
    tube("Axle", np.array([(0, -0.95, 0), (0, 0, 0), (0, 0.85, 0)]) + C, 0.075, iron, n=18)
    # 손잡이: 굴대 끝에서 꺾여 내려와 붉게 감은 자루
    tube("Crank", spline([(0, -0.90, 0), (0.03, -1.00, 0), (0.18, -1.05, -0.10), (0.42, -1.06, -0.36), (0.58, -1.08, -0.54), (0.64, -1.16, -0.60), (0.64, -1.28, -0.60)], 90) + C, 0.062, iron, n=14)
    lathe("Grip", [(0.05, 0), (0.105, 0.03), (0.13, 0.20), (0.10, 0.42), (0.115, 0.50), (0.06, 0.56), (0.001, 0.57)], red, n=36, at=C + A(0.64, -1.24, -0.60), R=Rx)
    # 받침틀: 긴 각재 둘(굴대를 받침), 벌린 다리 넷, 가로대
    for s in (-1, 1):
        board("Beam%d" % s, (3.3, 0.24, 0.24), oak, at=(0, s * 0.58, 1.86), seed=3 + s)
        board("Chock%d" % s, (0.46, 0.24, 0.24), oak2, at=(0, s * 0.58, 2.08), seed=13 + s)
        for q in (-1, 1):
            p, b = A(q * 1.22, s * 0.58, 1.80), A(q * 1.52, s * 0.86, 0.0)
            d = b - p
            board("Leg%d%d" % (s, q), (np.linalg.norm(d), 0.22, 0.22), oak, R=np.stack([unit(d), unit(np.cross(A(0, 1, 0), d)) * 1.0, unit(np.cross(d, np.cross(A(0, 1, 0), d)))], 1), at=(p + b) / 2, seed=20 + s + 3 * q)
    for q in (-1, 1):
        board("Tie%d" % q, (0.20, 1.5, 0.20), oak2, at=(q * 1.30, 0, 1.86), seed=31 + q)
        board("Low%d" % q, (0.14, 1.35, 0.16), oak2, at=(q * 1.42, 0, 0.62), seed=41 + q)
    f = shot()
    B = np.zeros((RH, RW))
    for rr, a0, a1, w in ((1.42, 98, 150, 8), (1.56, 108, 140, 6), (1.42, 30, 66, 7)):              # 도는 쪽
        g = np.radians(np.linspace(a0, a1, 40))
        stroke(B, px(np.stack([rr * np.cos(g), 0 * g - W, rr * np.sin(g)], -1) + C), [1, w, 1])
    f["black"] = B * back(f)
    return f
