# -*- coding: utf-8 -*-
"""급소 — 팽팽한 쇠사슬에서 한 고리만 벌어졌다. 가장 약한 자리"""
import numpy as np
from lib import mat, tube
from props import pen, marks, look, A, rot


def build():
    look(el=10, side=0.74, fill=0.80, ground=False)
    ir = mat("Iron", 0.50, 0.35, 0.75, hd=True, sep=0.85)
    rd = mat("Weak", 0.50, 0.5, 0.2, hd=True, red=True, sep=0.8)
    g = np.radians(24)
    t = A(np.cos(g), 0, np.sin(g))
    L, W, r = 1.62, 1.02, 0.165
    pitch = L - 2.35 * r

    def link(k, m, tilt, cut=None):
        c = t * pitch * (k - 2)
        u = rot(t, tilt) @ A(-np.sin(g), 0, np.cos(g))
        hw, hl = W / 2 - r, L / 2 - W / 2
        a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        P = np.stack([hl * np.sign(np.cos(a)) * (np.abs(np.cos(a)) > 1e-9) + hw * np.cos(a), hw * np.sin(a)], -1)
        P = np.vstack([P, P[:1]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = 160
        q = np.stack([np.interp(np.linspace(0, s[-1], n, endpoint=False), s, P[:, j]) for j in (0, 1)], -1)
        if cut is not None:                        # 위 허리에서 벌어진다: 끊긴 두 끝이 밖으로 휜다
            mid = np.argmin(np.abs(q[:, 0] - cut) + (q[:, 1] < 0) * 9)
            q = np.roll(q, -mid, 0)[7:-7]
            e = np.minimum(np.arange(len(q)), np.arange(len(q))[::-1])
            q[:, 1] += 0.40 * np.clip(1 - e / 26, 0, 1) ** 1.6
            return tube("L%d" % k, c + q[:, :1] * t + q[:, 1:] * u, r, m, n=20)
        return tube("L%d" % k, c + q[:, :1] * t + q[:, 1:] * u, r, m, closed=True, n=20)
    link(0, ir, 14)
    link(1, ir, 78)
    link(2, rd, 6, cut=0.0)
    link(3, ir, 78)
    link(4, ir, 14)

    def draw(B):
        o = A(-np.sin(g), 0, np.cos(g))
        for a, r0, r1, w in ((0, 0.78, 1.22, 11), (24, 0.82, 1.18, 8), (-24, 0.82, 1.18, 8), (46, 0.92, 1.18, 6), (-46, 0.92, 1.18, 6)):
            v = rot(A(0, 1, 0), a) @ o
            pen(B, [v * r0, v * (r0 + r1) / 2, v * r1], (w, w, 1))
    return marks(draw)
