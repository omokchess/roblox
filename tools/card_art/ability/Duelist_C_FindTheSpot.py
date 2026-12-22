# -*- coding: utf-8 -*-
"""급소 찾기 — 자물쇠판의 열쇠구멍을 찾아 들어간 곁쇠 둘"""
import numpy as np
from lib import ball, mat, noise3, spline, tube
from props import A, STAND, board, brass, cutout, hoop, look, oval, rot, strip, wood


def build():
    look(el=10, az=-24, side=0.70, fill=0.93, ground=False)
    oak = wood("Door", 0.46, axis=(0.05, 0.3, 1), sep=1.05)
    pl = brass("Plate", 0.74, axis=(0.2, 0.1, 1), sep=0.95)
    iron = mat("Pick", 0.36, 0.3, 0.8, hd=True, sep=0.75)
    ink = mat("In", 0.0, 1.0, crease=False)
    red = mat("Tie", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False)
    up = STAND @ rot((0, 0, 1), 90)
    for i, (x, w, h) in enumerate(((-0.92, 0.86, 3.5), (0.0, 0.92, 3.7), (0.95, 0.90, 3.45))):
        board("Door%d" % i, (h, w, 0.24), oak, R=up, at=(x, 0.12, 0.05 * (i - 1)), seed=4 + i, grain=0.02, r=0.03)
    # 자물쇠판: 위아래가 백합꼴로 벌어진 옛 놋쇠판
    half = [(0, 1.42), (0.10, 1.28), (0.24, 1.22), (0.26, 1.08), (0.16, 0.98), (0.34, 0.86), (0.60, 0.80), (0.66, 0.62), (0.56, 0.46), (0.58, 0.0), (0.56, -0.46), (0.66, -0.62), (0.60, -0.80), (0.34, -0.86), (0.16, -0.98), (0.26, -1.08), (0.24, -1.22), (0.10, -1.28), (0, -1.42)]
    pts = np.array(half + [(-x, y) for x, y in half[-2:0:-1]])
    key = np.vstack([oval((0, 0.14), 0.155, n=30, a0=-60, a1=240), [(-0.13, -0.36), (0.13, -0.36)]])
    cutout("Plate", pts, 0.05, pl, STAND, at=(0, -0.05, 0), r=0.03, holes=[key], vox=0.013)
    cutout("Rim", key * 1.0 + A(0, 0)[:2], 0.02, ink, STAND, at=(0, -0.012, 0), r=0.004)
    lip = spline(np.column_stack([key[:, 0] * 1.28, 0 * key[:, 0] - 0.11, (key[:, 1] + 0.04) * 1.22 - 0.04]), 120, closed=True)
    tube("Lip", lip, 0.035, pl, closed=True, n=10)
    for x, z in ((0.44, 0.66), (-0.44, 0.66), (0.44, -0.66), (-0.44, -0.66), (0, 1.12), (0, -1.12)):
        ball("N%g%g" % (x, z), (x, -0.12, z), 0.062, iron, n=14)
    # 곁쇠 둘: 구멍에서 앞으로 나와 오른쪽 아래·왼쪽 아래로, 끝에 고리
    for i, (q, ring) in enumerate((([(0.02, 0.06, 0.16), (0.04, -0.35, 0.15), (0.16, -0.62, 0.04), (0.62, -0.86, -0.42), (1.18, -1.06, -0.98)], (1.34, -1.12, -1.14)),
                                   ([(-0.02, 0.06, -0.14), (-0.03, -0.30, -0.15), (-0.12, -0.48, -0.26), (-0.42, -0.60, -0.70), (-0.78, -0.70, -1.24)], (-0.90, -0.74, -1.44)))):
        tube("Pick%d" % i, spline(q, 90), np.linspace(0.042, 0.058, 90), iron, n=12)
        t = np.linspace(0, 1, 90)                                               # 꼬인 손잡이
        a, b = A(*q[-2]), A(*q[-1])
        tube("Tw%d" % i, a + (b - a) * t[:, None] + 0.045 * np.stack([np.cos(t * 40), 0 * t, np.sin(t * 40)], -1), 0.036, iron, n=8)
        hoop("Ring%d" % i, ring, STAND @ rot((0, 1, 0), 18), 0.20, 0.050, iron)
    c = A(1.44, -1.14, -1.32)
    for i, q in enumerate(([(0, 0, 0), (0.10, -0.06, -0.24), (-0.04, -0.06, -0.50), (0.08, -0.06, -0.74)], [(0, 0, 0), (0.22, -0.05, -0.16), (0.26, -0.05, -0.40), (0.40, -0.05, -0.56)])):
        strip("Tie%d" % i, [c + A(*v) for v in q], (1, 0, 0.2), 0.075, red, fork=0.09)
