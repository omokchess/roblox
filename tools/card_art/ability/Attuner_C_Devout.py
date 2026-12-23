# -*- coding: utf-8 -*-
"""경건 — 두 날개를 연 작은 세 폭 제단화. 가운데 별 하나, 양쪽에 작은 별"""
import numpy as np
from lib import mat, rot, tube, ball
from props import A, STAND, brass, board, cutout, look, red, wood
from stars import flat_star


def build():
    look(el=9, side=0.72, fill=0.94)
    fr = brass("Frame", 0.62, axis=(0.2, 0.3, 1), sep=0.85)
    bg = mat("Field", 0.20, 0.8, axis=(0.3, 0.2, 1), sep=1.0, crease=False)
    st = mat("Star", 1.0, 0.6, hatch=False, glow=0.6, line=0.9)
    oak = wood("Base", 0.38)

    def arch(w, h, half=False, n=26):
        """뾰족 활꼴. half = 오른쪽 날개(반쪽 활)"""
        x = np.linspace(0, 1, n)
        top = [(w * (1 - t), h + 0.95 * w * np.sin(np.pi / 2 * t) ** 0.8) for t in x]
        if half:
            return [(0, 0), (w, 0)] + top
        return [(-w, 0), (w, 0)] + top + [(-a, b) for a, b in top[-2::-1]]

    def leaf(nm, w, h, M, at, half):
        P, Q = np.array(arch(w, h, half)), np.array(arch(w - (0.26 if half else 0.16), h - 0.04, half))
        Q = Q + ((0.13, 0.14) if half else (0, 0.14))
        cutout(nm + "F", P, 0.09, fr, M, at=at, vox=0.014, holes=[Q])
        cutout(nm + "B", P * 0.985 + (0.005, 0.01), 0.03, bg, M, at=np.asarray(at) - M[:, 2] * 0.03, vox=0.016)
    O = A(0, 0.1, 0.42)
    leaf("C", 0.98, 1.95, STAND, O, False)
    flat_star("S", O + STAND @ A(0, 1.55, 0.05), 0.62, st, half=0.03)
    for s in (-1, 1):
        flat_star("s%d" % s, O + STAND @ A(s * 0.42, 0.62, 0.05), 0.17, st, half=0.02)
    tube("Rd", np.array([O + STAND @ A(x, 0.18, 0.12) for x in (-0.78, 0, 0.78)]), 0.05, red(), n=10)
    for s in (-1, 1):
        M = rot((0, 0, 1), s * 38) @ STAND @ np.diag([s, 1, 1.0 * s])   # 앞으로 접힌 날개(왼쪽은 뒤집힌 짝)
        if s < 0:
            M = rot((0, 0, 1), -38) @ STAND
            P = lambda w, h: [(-x, y) for x, y in arch(w, h, True)][::-1]
            Q = np.array(arch(0.72, 1.91, True)) + (0.13, 0.14)
            at = O + A(-1.02, -0.02, 0)
            cutout("LF", P(0.98, 1.95), 0.09, fr, M, at=at, vox=0.014, holes=[Q * (-1, 1)])
            cutout("LB", np.array(P(0.98, 1.95)) * 0.985, 0.03, bg, M, at=at - M[:, 2] * 0.03, vox=0.016)
        else:
            M = rot((0, 0, 1), 38) @ STAND
            at = O + A(1.02, -0.02, 0)
            leaf("R", 0.98, 1.95, M, at, True)
        for z, k in ((1.45, 0.25), (0.72, 0.16)):
            flat_star("w%d%g" % (s, z), at + M @ A(s * 0.46, z, 0.05), k, st, M, half=0.02)
    board("Base", (2.5, 0.85, 0.30), oak, at=(0, 0.05, 0.25), seed=3)
    board("Foot", (2.75, 1.05, 0.12), oak, at=(0, 0.05, 0.06), seed=5)
    ball("Top", O + A(0, 0, 2.98), 0.11, fr, n=16)
