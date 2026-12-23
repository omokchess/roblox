# -*- coding: utf-8 -*-
"""운 좋은 정 — 돌을 정으로 깎아 만든 주사위 한 쌍, 하나는 아직 구른다"""
from workshop import *


PIP = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)],
       6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}


def die(name, at, s, R, m, dot, one, faces, seed):
    """faces: 국소 -y·+x·+z·-x 면의 눈. 눈은 파인 구멍"""
    h = s / 2
    N = {0: (A(0, -1, 0), A(1, 0, 0)), 1: (A(1, 0, 0), A(0, 1, 0)), 2: (A(0, 0, 1), A(1, 0, 0)), 3: (A(-1, 0, 0), A(0, 1, 0))}
    pits = []
    for k, v in enumerate(faces):
        n, u = N[k]
        w = np.cross(n, u)
        for a, b in PIP[v]:
            pits.append((n * h + (u * a + w * b) * h * 0.52, n, v))

    def f(P):
        d = smax(box(P, A(h, h, h), 0.03), np.linalg.norm(P, axis=-1) - h * 1.50, 0.05)
        for c, n, v in pits:
            r = (0.25 if v == 1 else 0.165) * h
            d = np.maximum(d, -(np.linalg.norm(P - c, axis=-1) - r))
        return d
    sdf(name, f, -A(h, h, h) - 0.05, A(h, h, h) + 0.05, s / 95, m, R=R, at=at, disp=lambda V: scoops(V, 0.24 * s, 0.018 * s, seed) + 0.006 * fbm3(V, 5, seed, 3))
    for i, (c, n, v) in enumerate(pits):
        r = (0.25 if v == 1 else 0.165) * h
        lathe("%sP%d" % (name, i), [(0.001, -0.02), (r * 0.99, -0.012)], one if v == 1 else dot, n=30, at=np.asarray(at) + R @ (c - n * 0.004), R=R @ toward(n, N[0][1] if abs(n[0]) < 0.9 else A(0, 1, 0)))


def build():
    look(el=26, side=0.68, fill=0.93)
    m, dot, one = stone(tone=0.94), black("Dot"), red("One", hd=False, axis=(1, 0, 0.3))
    s = 1.42
    die("Da", A(-0.78, 0.10, s / 2), s, rot((0, 0, 1), 32), m, dot, one, (5, 4, 1, 2), 4)
    die("Db", A(1.05, -0.35, 1.02), s * 0.98, rot((0, 0, 1), -24) @ rot((1, 0, 0), 28) @ rot((0, 1, 0), 24), m, dot, one, (3, 5, 6, 2), 7)
    rubble("Rb", ((-0.35, -1.25, 0.05, 0.10), (-1.35, -1.05, 0.06, 0.12), (0.05, -1.42, 0.04, 0.07), (-1.85, -0.45, 0.05, 0.09)), m, 15)

    def draw(B):
        c = A(1.05, -0.35, 1.02)
        arcs(B, c, A(1, 0, 0), A(0, 0, 1), [(1.32, 25, 75, 10), (1.52, 35, 65, 8), (1.30, -28, 2, 8)])
    room((2.45, -0.35, 1.6), (1.4, -0.35, 2.45))
    return marks(draw)
