# -*- coding: utf-8 -*-
"""전도 — 온 들판에 들리도록 외치는 커다란 확성 나팔과 붉은 어깨끈"""
from workshop import *


def build():
    look(el=4, az=0, side=0.70, fill=0.92, ground=False)
    br, dk, rd = brass("Br", 0.80, axis=(1, 0, 0.2), crease=False), black("Dk"), red()
    d = unit(A(0.80, -0.42, 0.30))
    R = toward(d, A(0, 0, 1))
    o = A(-1.35, 0.4, -0.45)
    prof = [(0.17, -0.30), (0.20, -0.24), (0.10, -0.10), (0.085, 0.15), (0.12, 0.7), (0.24, 1.35), (0.45, 1.95), (0.78, 2.42), (0.98, 2.58)]
    q = spline(np.array([(r, z, 0) for r, z in prof]), 120)
    lathe("Hn", np.vstack([q[:, :2], [(1.02, 2.60), (0.99, 2.63)], (q[::-1, :2] * A(0.96, 1) + A(0, 0.02))[:60]]), br, n=170, at=o, R=R)
    lathe("In", [(0.34, 1.85), (0.001, 1.80)], dk, n=60, at=o, R=R)
    hoop("Lp", o + d * 2.61, R, 1.0, 0.045, brass("Lp", 0.55), 120)
    for z, r in ((0.45, 0.115), (1.38, 0.265)):
        lathe("Bn%g" % z, [(r - 0.01, z - 0.06), (r + 0.045, z - 0.05), (r + 0.045, z + 0.05), (r + 0.01, z + 0.07)], brass("Bn%g" % z, 0.4), n=70, at=o, R=R)
    # 손잡이와 늘어진 어깨끈
    a, b = o + d * 0.45 + A(0, -0.02, -0.14), o + d * 1.38 + A(0, -0.02, -0.28)
    strip("St", [a, a + A(0.05, -0.05, -0.62), a + A(0.42, -0.08, -1.02), b + A(0.02, -0.08, -0.72), b], (0.2, -1, 0.1), 0.075, rd, solid=0.03)
    for i, p in enumerate((a, b)):
        hoop("Rg%d" % i, p + A(0, 0, 0.03), STAND, 0.075, 0.024, dk, 24)

    def draw(B):                                   # 앞으로 퍼지는 소리
        c = o + d * 2.62
        for r, w, s in ((0.55, 9, 26), (0.85, 10, 30), (1.15, 9, 32)):
            t = np.radians(np.linspace(-s, s, 30))
            e = unit(A(d[0], 0, d[2]))
            f = A(-e[2], 0, e[0])
            stroke(B, px(c + (0.35 + r) * (np.cos(t)[:, None] * e + 1.15 * np.sin(t)[:, None] * f)), (1, w, 1))
    room(o + d * 2.62 + A(1.45, 0, 1.0), o + d * 2.62 + A(1.55, 0, 0.0))
    return marks(draw)
