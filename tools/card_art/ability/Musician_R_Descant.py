# -*- coding: utf-8 -*-
"""데스캉트 — 횃대에서 높은 소리로 노래하는 태엽 꾀꼬리"""
import numpy as np
from bloom import sheet
from carve import ell, cap, smin, sdf
from gear import black
from lib import ball, lathe, tube
from props import pen, marks, room, red, iron, look, cutout, basis, A, brass, wood, shaft, unit


def build():
    look(el=8, az=-16, side=0.62, fill=0.95)
    bo = brass("Body", 0.78, axis=(1, 0.1, -0.35), sep=0.92)
    wg = brass("Wing", 0.52, axis=(0.2, 1, 0.1), sep=0.85, crease=False)
    dk = iron("Dk", 0.26)
    oak = wood("Oak", 0.42, axis=(0, 0, 1))
    Z = 2.30

    def bird(P):
        d = ell(P, (0.05, 0, Z), (0.86, 0.56, 0.60))
        d = smin(d, ell(P, (-0.46, 0, Z + 0.42), (0.52, 0.46, 0.50)), 0.16)
        d = smin(d, ell(P, (-0.66, 0, Z + 0.86), (0.42, 0.38, 0.38)), 0.14)
        d = smin(d, cap(P, A(0.60, 0, Z - 0.05), A(1.02, 0, Z - 0.16), 0.32, 0.14), 0.14)
        return d
    seam = lambda V: 0.02 * np.exp(-((V[:, 2] - Z - 0.62 + 0.30 * (V[:, 0] + 0.6)) / 0.020) ** 2) * (V[:, 0] < 0.0)
    sdf("Bird", bird, A(-1.2, -0.7, Z - 0.8), A(1.3, 0.7, Z + 1.35), 0.0145, bo, disp=seam)
    h = A(-0.66, 0, Z + 0.86)
    for s, (ang, ln) in enumerate(((34, 0.50), (4, 0.42))):          # 벌린 부리
        t = np.radians(ang)
        d = A(-np.cos(t), 0, np.sin(t))
        lathe("Bk%d" % s, [(0.13, 0), (0.09, ln * 0.5), (0.001, ln)], dk, n=26, at=h + d * 0.34, R=basis(d, A(0, 1, 0)))
    for s in (-1, 1):
        ball("Ey%d" % s, h + A(-0.14, s * 0.33, 0.10), 0.080, black("Ey"), 14)
        # 날개: 겹친 깃 넷
        for k, (a, L) in enumerate(((-6, 1.30), (-16, 1.16), (-27, 0.98), (-40, 0.78))):
            t = np.radians(a)
            p = A(-0.32, s * (0.52 + 0.03 * k), Z + 0.20)
            e = A(np.cos(t), s * 0.05, np.sin(t))
            sheet("Wg%d%d" % (s, k), [p, p + e * L * 0.5 + A(0, s * 0.06, 0.05), p + e * L], (0, s, 0.1), [0.10, 0.20, 0.17, 0.02], wg, vein=32, ridge=0.012, solid=0.02, seed=k)
    for k, a in enumerate((-20, -8, 4)):           # 꼬리깃
        t = np.radians(a - 4)
        e = A(np.cos(t), 0, np.sin(t))
        p = A(0.92, 0.10 * (k - 1), Z - 0.14)
        sheet("Tl%d" % k, [p, p + e * 0.5, p + e * 1.10], (0.1, -1, 0.25), [0.10, 0.16, 0.17, 0.05], wg, vein=32, ridge=0.012, solid=0.02, seed=9 + k)
    # 등의 태엽 손잡이(붉은 칠)
    K = A(0.26, 0, Z + 0.52)
    u = unit(A(0.35, 0, 1))
    tube("Ks", np.array([K, K + u * 0.36]), 0.055, dk, n=12)
    cutout("Kw", [(-0.08, -0.05), (-0.24, -0.21), (-0.40, -0.12), (-0.40, 0.12), (-0.24, 0.21), (-0.08, 0.05), (0.08, 0.05), (0.24, 0.21), (0.40, 0.12), (0.40, -0.12), (0.24, -0.21), (0.08, -0.05)], 0.05, red("Kw", hd=False, axis=(0, 1, 0)), basis(A(0, -1, 0), A(u[2], 0, -u[0])),
           at=K + u * 0.46, r=0.02)
    for s in (-1, 1):                              # 다리와 횃대
        tube("Lg%d" % s, np.array([(0.0, s * 0.18, Z - 0.48), (-0.06, s * 0.18, Z - 0.86)]), 0.045, dk, n=10)
    tube("Per", np.array([(-0.06, -0.62, Z - 0.92), (-0.06, 0.62, Z - 0.92)]), 0.085, oak, n=16)
    shaft("Post", [(0.13, Z - 0.90), (0.10, Z - 1.10), (0.18, Z - 1.22), (0.10, Z - 1.36), (0.12, 0.42), (0.26, 0.34), (0.74, 0.24), (0.82, 0.16), (0.82, 0)], oak, at=(-0.06, 0, 0), n=80, smooth=0)

    def draw(B):
        o = h + A(-0.62, 0, 0.22)
        for g, r0, r1, w in ((163, 0.24, 0.62, 10), (140, 0.24, 0.72, 11), (117, 0.26, 0.60, 9), (186, 0.24, 0.52, 9)):
            v = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + v * r0, o + v * (r0 + r1) / 2, o + v * r1], (3, w, 1))
    room(h + A(-1.35, 0, 0), h + A(-0.9, 0, 0.85))
    return marks(draw)
