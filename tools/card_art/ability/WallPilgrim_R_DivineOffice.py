# -*- coding: utf-8 -*-
"""성무일도 — 기도할 때를 일러 주는 돌 받침 위의 해시계. 바늘 그림자가 두 금을 함께 덮는다"""
from workshop import *


def build():
    look(el=30, az=-14, side=0.62, fill=0.95)
    m, dk, br = stone(tone=0.94, axis=(0, 0, 1)), stone("Dk", 0.66, axis=(0, 0, 1)), brass("Br", 0.42, axis=(0, 0, 1))
    pl = mat("Pl", 1.0, 0.7, axis=(0.2, 1, 0), sep=1.3, crease=False)
    lathe("B0", [(0.001, 0), (1.05, 0), (1.05, 0.16), (0.001, 0.16)], dk, n=8, R=rot((0, 0, 1), 22), smooth=False)
    shaft("Cl", [(0.80, 0.16), (0.82, 0.24), (0.60, 0.34), (0.46, 0.50), (0.38, 0.90), (0.40, 1.30), (0.56, 1.52), (0.80, 1.64), (0.82, 1.70)], m, n=90, smooth=80)
    for z, r in ((0.46, 0.52), (1.44, 0.53)):
        hoop("Rg%g" % z, (0, 0, z), FLAT, r, 0.055, dk, 90)
    M = rot((1, 0, 0), 9)
    o = A(0, 0, 1.84)
    lathe("Ds", [(0.001, -0.14), (1.30, -0.14), (1.42, -0.06), (1.42, 0.06), (1.36, 0.10), (1.28, 0.10), (1.26, 0.07), (0.001, 0.07)], m, n=170, at=o, R=M)
    lathe("Fc", [(0.001, 0.074), (1.25, 0.074)], pl, n=150, at=o, R=M)
    # 바늘: 뚫린 세모 날개
    P = np.stack([M @ A(0.0, 1, 0), M @ A(0, 0, 1), M @ A(1, 0, 0)], 1)
    cutout("Gn", [(-0.52, 0.0), (0.62, 0.0), (0.56, 0.98)], 0.035, br, P, o + M @ A(0, 0, 0.07), r=0.012, vox=0.010, holes=([(0.10, 0.13), (0.45, 0.13), (0.42, 0.56)],))
    # 둘레에 감긴 붉은 끈
    lathe("Rd", [(1.40, -0.035), (1.445, -0.03), (1.445, 0.03), (1.40, 0.035)], red(), n=170, at=o, R=M)
    for i, (x, y) in enumerate(((-1.35, -0.55), (1.30, -0.62), (0.2, -1.38))):
        for s in (-1, 0, 1):
            tube("Gs%d%d" % (i, s), spline([(x + 0.03 * s, y, 0), (x + 0.07 * s, y, 0.16), (x + 0.17 * s, y, 0.30)], 14), np.linspace(0.026, 0.004, 14), black("Gs%d%d" % (i, s)), n=5)

    def over(O):
        q = lambda r, g: o + M @ A(r * np.sin(np.radians(g)), -r * np.cos(np.radians(g)), 0.08)
        for i, g in enumerate(range(-105, 106, 15)):
            pen(O, [q(1.18, g), q(0.84 if i % 2 else 0.70, g)], (9, 5) if i % 2 == 0 else (6, 3), 6)
        for r in (0.60, 1.20):
            stroke(O, px(np.array([q(r, g) for g in np.linspace(-108, 108, 80)])), (5, 5))
    f = marks(lambda B: None, None)
    O = np.zeros((1080, 1434))
    over(O)
    f["black"] = np.maximum(f["black"], O * (f["ob"] == __import__("bpy").data.objects["Fc"].pass_index))
    return f
