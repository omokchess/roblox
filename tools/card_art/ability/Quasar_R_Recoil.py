# -*- coding: utf-8 -*-
"""반발 — 뚜껑이 열리며 용수철이 튀어 오른 깜짝 상자. 머리 대신 쇠공이 달렸다"""
import numpy as np
from gear import px, rays
from lib import ball, mat, spline, tube, unit
from props import room, A, board, brass, look, marks, red, rot, wood, beam


def build():
    look(el=17, az=-20, side=0.62, fill=0.93)
    oak = wood("Box", 0.52, axis=(0.2, 0.3, 1))
    dk = wood("Edge", 0.26, axis=(0.2, 0.3, 1), sep=0.85)
    st = mat("Spring", 0.86, 0.3, 0.6, hd=True, sep=0.75)
    ir = mat("Ball", 0.34, 0.3, 0.7, axis=(0.2, 0.1, 1), sep=0.9)
    ink = mat("In", 0.02, 1.0, axis=(0, 0, 1), crease=False)
    w, h = 0.95, 1.5
    for i, (x, y, sx, sy) in enumerate(((0, -w, 2 * w, 0.12), (0, w, 2 * w, 0.12), (-w, 0, 0.12, 2 * w), (w, 0, 0.12, 2 * w))):
        board("Wall%d" % i, (sx, sy, h), oak, at=(x, y, h / 2), seed=i)
    board("Floor", (1.8, 1.8, 0.1), ink, at=(0, 0, 0.75), grain=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam("Ed%d%d" % (sx, sy), A(sx * (w + 0.03), sy * (w + 0.03), 0), A(sx * (w + 0.03), sy * (w + 0.03), h), (0.17, 0.17), dk)
    for z in (0.09, h - 0.09):
        for s in (-1, 1):
            beam("Hx%g%d" % (z, s), A(-w, s * (w + 0.04), z), A(w, s * (w + 0.04), z), (0.17, 0.12), dk, face=(0, s, 0))
            beam("Hy%g%d" % (z, s), A(s * (w + 0.04), -w, z), A(s * (w + 0.04), w, z), (0.17, 0.12), dk, face=(s, 0, 0))
    L = rot((1, 0, 0), -68)                        # 뒤로 젖혀진 뚜껑
    board("Lid", (2.1, 2.05, 0.13), oak, L, at=A(0, w + 0.05, h) + L @ A(0, 1.02, 0.0), seed=8)
    ax = lambda t: A(0.42 * t ** 2, 0, 0.8 + 2.55 * t)
    t = np.linspace(0, 1, 500)
    a = 2 * np.pi * 7.5 * t
    c = np.array([ax(u) for u in t])
    r = np.interp(t, [0, 1], [0.60, 0.40])
    tube("Spring", c + np.stack([r * np.cos(a), r * np.sin(a), -0.16 * r * np.cos(a) * t], -1), 0.068, st, n=10)
    C = ax(1.0) + A(0.12, 0, 0.42)
    ball("Ball", C, 0.56, ir, n=50)
    room(C + A(-1.0, 0, 0.5), C + A(1.0, 0, 0.5), C + A(0, 0, 1.08))
    e = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    M = rot((0, 1, 0), 14)
    tube("Band", C + np.stack([0.565 * np.cos(e), 0.565 * np.sin(e), 0 * e], -1) @ M.T, 0.06, red(), closed=True, n=10)
    return marks(lambda B: rays(B, px(C)[0], [(b, 0, q) for b, q in ((12, 80), (40, 60), (66, 85), (92, 60), (118, 85), (146, 60), (172, 80))], np.linalg.norm(px(C + A(0.56, 0, 0))[0] - px(C)[0]) + 34, 10))
