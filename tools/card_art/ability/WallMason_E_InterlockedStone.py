# -*- coding: utf-8 -*-
"""맞물린 돌 — 조각 퍼즐처럼 깎아 맞물리는 돌판 넷. 마지막 하나가 막 들어간다"""
from workshop import *

T = [(0, 0), (0.30, 0.0), (0.42, 0.02), (0.43, 0.08), (0.36, 0.16), (0.36, 0.25), (0.43, 0.32), (0.57, 0.32), (0.64, 0.25), (0.64, 0.16), (0.57, 0.08), (0.58, 0.02), (0.70, 0.0), (1, 0)]


def side_(a, b, s):
    """a → b 변. s 는 혹이 나온 쪽(왼쪽 +, 오른쪽 -, 0 곧음)"""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.array([-d[1], d[0]])
    if not s:
        return np.array([a])
    q = spline(np.array([(x, y, 0) for x, y in T]), 40)[:-1]
    return a + q[:, :1] * d + q[:, 1:2] * n * s * 0.85


def piece(x, y, L, sides):
    c = [(x, y), (x + L, y), (x + L, y + L), (x, y + L)]
    return np.vstack([side_(c[i], c[(i + 1) % 4], s) for i, s in enumerate(sides)])


def build():
    look(el=46, az=-16, side=0.70, fill=0.94)
    m = [stone("S%d" % i, t, axis=(0.3, 1, 0.3 * i)) for i, t in enumerate((0.92, 0.66, 0.74))]
    rb = red("Rb", hd=False, axis=(0.3, 1, 0.3), tone=0.62)
    L = 1.35
    dent = lambda i: (lambda V: 0.012 + 0.030 * np.clip(fbm3(V + i * 7.7, 2.6, i, 3), 0, 1) + 0.010 * fbm3(V, 7, i + 4, 2))
    cs = [((-L, -L), (0, 1, -1, 0), m[0], A(0, 0, 0.2), 0), ((-L, 0), (1, -1, 0, 0), m[1], A(0, 0, 0.2), 0), ((0, 0), (1, 0, 0, 1), m[2], A(0, 0, 0.2), 0),
          ((0, -L), (0, 0, -1, -1), rb, A(0.46, -0.30, 0.62), -11)]
    for i, ((x, y), sd, mt, at, g) in enumerate(cs):
        p = piece(x, y, L, sd)
        o = np.array([x + L / 2, y + L / 2])
        M = rot((0, 0, 1), g) @ (rot((1, 0.6, 0), 9) if g else np.eye(3))
        cutout("P%d" % i, (p - o) * 0.985, 0.19, mt, M, A(o[0], o[1], 0) + at, r=0.035, vox=0.013, disp=dent(i))

    def draw(B):
        for a, b in ((A(1.42, -1.72, 0), A(1.70, -1.98, 0)), (A(1.82, -1.20, 0), A(2.16, -1.36, 0)), (A(0.85, -1.98, 0), A(1.0, -2.30, 0))):
            pen(B, [a, b], (9, 1), 8)
    return marks(draw)
