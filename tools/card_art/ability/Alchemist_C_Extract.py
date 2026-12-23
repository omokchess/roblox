# -*- coding: utf-8 -*-
"""농축 — 쇠 받침대에 건 분별 깔때기. 짙은 것이 밑으로 가라앉아 모인다"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid, plug
from lib import ball, lathe, mat, tube
from props import A, board, brass, iron, look, marks, red, wood, hoop, FLAT


def build():
    look(el=9, side=0.52, fill=0.95)
    fe = iron("Iron", 0.24)
    br = brass("Brass", 0.72, sep=0.8)
    board("Base", (1.9, 1.15, 0.16), wood("Oak", 0.46, axis=(0.1, 1, 0.2)), at=(0.28, 0.1, 0.08))
    P0 = A(0.95, 0.12, 0)
    tube("Post", np.linspace(P0 + A(0, 0, 0.15), P0 + A(0, 0, 4.25), 40), 0.062, fe, n=16)
    ball("Pk", P0 + A(0, 0, 4.30), 0.095, br, 16)
    Z = 3.02
    P = [(0.045, 0.62), (0.05, 1.20), (0.06, 1.42), (0.16, 1.62), (0.48, 2.10), (0.74, 2.62), (0.78, 2.98), (0.62, 3.34), (0.32, 3.56), (0.17, 3.68), (0.16, 3.92)]
    glass("G", P, clear())
    dk = mat("Dense", 0.08, 0.25, axis=(0, 0, 1), sep=0.9, crease=False)
    lq = mat("Thin", 0.86, 0.3, axis=(0, 0, 1), sep=1.1, crease=False)
    liquid("Up", P, 2.86, lq, top=mat("Tp", 0.97, 0.3, axis=(0.1, 1, 0.1), sep=1.2), inset=0.055)
    liquid("Dn", P, 2.30, dk, inset=0.045)
    lip("Lp", 0.17, 3.92, mat("Rim", 0.95, 0.3, hd=True), th=0.045)
    plug("Pl", 0.15, 3.84, 0.24, mat("Cork", 0.45, 0.9, axis=(0, 0, 1), sep=0.8))
    # 꼭지
    tube("Ck", np.linspace(A(-0.26, 0, 1.30), A(0.26, 0, 1.30), 14), np.interp(np.linspace(0, 1, 14), [0, 0.5, 1], [0.075, 0.105, 0.075]), br, n=16)
    tube("CkH", np.linspace(A(0.34, 0, 1.13), A(0.34, 0, 1.47), 10), 0.062, red("CkH"), n=14)
    # 고리와 죔쇠
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    zr = 2.60
    tube("Rn", np.stack([0.80 * np.cos(a), 0.80 * np.sin(a), 0 * a + zr], -1), 0.050, fe, closed=True, n=12)
    tube("Arm", np.linspace(A(0.80, 0.03, zr), P0 + A(0, 0, zr), 6), 0.055, fe, n=12)
    lathe("Cl", [(0.06, -0.13), (0.13, -0.12), (0.13, 0.12), (0.06, 0.13)], br, n=30, at=P0 + A(0, 0, zr))
    # 받는 작은 잔
    C = [(0.02, 0.0), (0.34, 0.0), (0.37, 0.05), (0.40, 0.52)]
    glass("Bk", C, clear("C2"), at=(0, 0, 0.16))
    liquid("Bl", C, 0.44, dk, at=(0, 0, 0.16), top=mat("BT", 0.6, 0.3, axis=(0.1, 1, 0.1), sep=1.0))
    lip("Bp", 0.40, 0.52, mat("Rm2", 0.95, 0.3, hd=True), at=(0, 0, 0.16), th=0.03)

    def over(O):
        glint(O, P, [(-0.76, 2.95, 3.32, 9), (0.80, 2.95, 3.25, 7), (-0.82, 2.40, 2.80, 8)])
    return marks(lambda B: None, over)
