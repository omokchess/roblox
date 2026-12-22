# -*- coding: utf-8 -*-
"""배음 — 물 높이가 저마다 다른 유리잔 넷. 하나를 문지르면 다른 잔이 따라 운다"""
import numpy as np
from lib import lathe, mat, tube
from props import marks, room, arcs, red, look, A


def build():
    look(el=11, side=0.74, fill=0.90)
    gl = mat("Glass", 0.99, 0.2, axis=(0, 0, 1), sep=1.35, crease=False)
    wa = mat("Water", 0.84, 0.25, 0.1, axis=(0, 0, 1), sep=0.85, crease=False)
    top = mat("Wtop", 0.80, 0.3, axis=(0.1, 1, 0.1), sep=1.1)
    X = (-1.86, -0.62, 0.62, 1.86)
    F = (0.80, 0.58, 0.38, 0.18)
    Z0, Z1 = 1.18, 2.75
    prof = lambda z: np.interp((z - Z0) / (Z1 - Z0), [0, 0.06, 0.18, 0.40, 0.62, 0.85, 1], [0.05, 0.22, 0.42, 0.55, 0.56, 0.50, 0.46])
    for i, (x, f) in enumerate(zip(X, F)):
        at = (x, 0.15 * (i % 2), 0)
        lathe("Ft%d" % i, [(0.001, 0), (0.48, 0), (0.50, 0.03), (0.34, 0.07), (0.10, 0.12), (0.055, 0.24), (0.048, 0.8), (0.07, 0.86), (0.05, 0.92), (0.05, Z0)], gl, n=70, at=at)
        w = Z0 + 0.10 + f * (Z1 - Z0 - 0.25)
        z = np.linspace(Z0, w, 40)
        lathe("Wa%d" % i, np.stack([prof(z), z], -1), wa, n=90, at=at)
        lathe("Wt%d" % i, [(prof(w), w), (0.001, w)], top, n=70, at=at)
        z = np.linspace(w, Z1, 30)
        lathe("Up%d" % i, np.stack([prof(z), z], -1), gl, n=90, at=at)
        lathe("In%d" % i, np.stack([prof(z) - 0.02, z], -1)[::-1], gl, n=90, at=at)
        if i == 1:
            a = np.linspace(0, 2 * np.pi * 2, 70)
            tube("Rb", np.array(at) + np.stack([0.085 * np.cos(a), 0.085 * np.sin(a), 0.98 + 0.10 * a / a[-1]], -1), 0.040, red(), n=8)
    c = A(X[1], 0.15, Z1)
    room(c + A(0, 0, 0.85))

    def draw(B):
        for i, (x, k) in enumerate(zip(X, (0.7, 1.0, 0.75, 0.55))):
            o = A(x, 0.15 * (i % 2), Z1 - 0.35 * k)
            arcs(B, o, A(1, 0, 0), A(0, 0, 1), [(0.62 * k + 0.12, 62, 118, 9 * k), (0.86 * k + 0.12, 66, 114, 7 * k)] + ([(1.12, 68, 112, 6)] if i == 1 else []))
    return marks(draw)
