# -*- coding: utf-8 -*-
"""쇠약 — 의자 등에 기대 세운 나무 목발 한 쌍"""
from workshop import *


def build():
    look(el=6, az=0, side=0.60, fill=0.97)
    oak, dk, rb = wood("Oak", 0.70, hd=True), wood("Dk", 0.42, axis=(0.2, 0.2, 1)), mat("Rb", 0.14, 0.8, axis=(0, 0, 1), sep=0.8)
    pd = red("Pd", tone=0.42)
    for s, foot, top, y in ((-1, A(-0.98, 0, 0.08), A(0.52, 0.14, 3.70), 0.12), (1, A(0.98, -0.25, 0.08), A(-0.52, -0.10, 3.70), -0.12)):
        d = unit(top - foot)
        w = unit(np.cross(d, A(0, 1, 0)))
        L = np.linalg.norm(top - foot)
        P = lambda x, z: foot + w * x + d * z
        # 갈라진 두 살이 밑에서 하나로 모인다
        for k in (-1, 1):
            q = spline([P(k * 0.045, 0.95), P(k * 0.055, 1.25), P(k * 0.20, 1.85), P(k * 0.27, 2.6), P(k * 0.29, L - 0.06)], 80)
            tube("Lg%d%d" % (s, k), q, 0.058, oak, n=12, hd="v")
        tube("Sh%d" % s, np.linspace(P(0, 0.10), P(0, 1.32), 30), np.interp(np.linspace(0, 1, 30), [0, 1], [0.062, 0.078]), oak, n=14, hd="v")
        lathe("Ti%d" % s, [(0.001, -0.08), (0.115, -0.07), (0.125, 0.0), (0.090, 0.10), (0.085, 0.24), (0.001, 0.25)], rb, n=30, at=foot, R=toward(d))
        # 손잡이 막대, 겨드랑이 받침, 조임못
        X = toward(w, d)
        shaft("Gp%d" % s, [(0.001, -0.33), (0.055, -0.32), (0.070, -0.15), (0.078, 0), (0.070, 0.15), (0.055, 0.32), (0.001, 0.33)], dk, at=P(0, 2.32), R=X, n=20)
        c = P(0, L)
        q = np.array([c + w * x + d * (0.05 - 0.10 * (1 - (x / 0.45) ** 2)) for x in np.linspace(-0.45, 0.45, 30)])
        tube("Pd%d" % s, q, np.interp(np.linspace(0, 1, 30), [0, 0.12, 0.88, 1], [0.09, 0.135, 0.135, 0.09]), pd, n=18)
        for z in (1.02, 1.24):
            X2 = toward(A(0, -1, 0), d)
            lathe("Bt%d%g" % (s, z), [(0.001, 0.13), (0.045, 0.125), (0.05, 0.05)], brass("Bt%d%g" % (s, z)), n=16, at=P(0, z), R=X2)

    def draw(B):
        pass
    return marks(draw)
