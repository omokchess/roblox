# -*- coding: utf-8 -*-
"""긴 호흡 — 주름통을 끝까지 펼친 손풍금. 다음 소리를 위해 숨을 가득 들였다"""
import numpy as np
from gear import black
from lib import ball, grid, mat, tube
from props import marks, room, arcs, red, look, board, A


def build():
    look(el=9, side=0.74, fill=0.90, ground=False)
    pale = mat("Fold", 0.90, 0.8, hd=True, sep=1.0, crease=False, line=0.8)
    blk = mat("Case", 0.30, 0.3, 0.4, axis=(0.2, 1, 0.3), sep=0.9)
    wh = mat("Key", 0.98, 0.4, sep=1.1, line=0.8)
    ink = black("Kb", 0.5)
    st = mat("Btn", 0.92, 0.3, 0.5, sep=0.8, line=0.8)
    O = A(0, 0, -2.15)
    r, h, dp = 2.75, 1.55, 0.95
    fr = lambda g: (A(np.cos(g), 0, np.sin(g)), A(-np.sin(g), 0, np.cos(g)))
    n = 15
    g = np.radians(np.linspace(121, 59, 2 * n + 1))
    sq = []                                        # 네모 단면 둘레
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        sq += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, 12, endpoint=False)]
    sq = np.array(sq)
    P = []
    for i, q in enumerate(g):
        e, _ = fr(q)
        k = 1.0 if i % 2 else 0.86
        P.append(O + (r + sq[:, :1] * h / 2 * k) * e + sq[:, 1:] * dp / 2 * k * A(0, 1, 0))
    grid("Bel", np.array(P), pale, cu=True, hd="u", smooth=False)
    for i in range(1, 2 * n, 2):                   # 주름 모서리의 붉은 덧천
        for c in (0, 12):
            j = np.arange(c - 1, c + 2) % 48
            tube("Cn%d%d" % (i, c), np.array(P)[i][j] + A(0, -0.012, 0), 0.032, red("Cn"), n=6)
    for s, q in ((-1, 121), (1, 59)):              # 양쪽 통
        e, t = fr(np.radians(q + (9 if s < 0 else -9)))
        out = t * (1 if s < 0 else -1)
        c = O + r * e
        R = np.stack([out, e, np.cross(out, e)], 1)
        F = R[:, 2] * (1 if R[1, 2] < 0 else -1)   # 앞쪽
        board("Cs%d" % s, (0.78, h * 1.12, dp * 1.12), blk, R=R, at=c, grain=0.0, r=0.10)
        front = F * (dp * 0.56 + 0.01)
        if s < 0:
            for i in range(3):
                for j in range(6):
                    ball("Bt%d%d" % (i, j), c + front + out * (-0.20 + 0.20 * i) + e * (-0.58 + 0.23 * j + 0.05 * (i % 2)), 0.060, st, 12)
        else:                                      # 건반
            for j in range(9):
                board("Wk%d" % j, (0.52, 0.165, 0.09), wh, R=R, at=c + front + out * 0.12 + e * (-0.70 + 0.175 * j), grain=0.0, r=0.015)
            for j in (0, 1, 3, 4, 5, 7):
                board("Bk%d" % j, (0.30, 0.085, 0.10), ink, R=R, at=c + front * 1.12 + out * 0.01 + e * (-0.612 + 0.175 * j), grain=0.0, r=0.012)
    room(O + A(0, 0, r + 1.35))

    def draw(B):
        arcs(B, O, A(1, 0, 0), A(0, 0, 1), [(r + 1.02, 98, 116, 8), (r + 1.02, 64, 82, 8), (r + 1.24, 102, 112, 6), (r + 1.24, 68, 78, 6)])
    return marks(draw)
