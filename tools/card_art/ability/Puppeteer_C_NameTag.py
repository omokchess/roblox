# -*- coding: utf-8 -*-
"""이름표 — 붉은 끈을 꿴 빈 이름표. 이름이 오를 때마다 하나씩 단다"""
from workshop import *


def build():
    look(el=5, side=0.72, fill=0.93, ground=False)
    pp = mat("Tag", 0.95, 0.85, axis=(1, 0.2, 0.2), sep=1.2, crease=False)
    p2 = mat("Tag2", 0.52, 0.85, axis=(1, 0.2, 0.2), sep=0.95, crease=False)
    br, dk, rd = brass("Br", 0.55), black("Dk"), red()
    T = lambda g, tilt: rot((0, 1, 0), g) @ rot((0, 0, 1), tilt) @ STAND
    poly = [(-0.62, -1.75), (0.62, -1.75), (0.62, 0.05), (0.32, 0.42), (-0.32, 0.42), (-0.62, 0.05)]
    hole = oval((0, 0.12), 0.12, 0.12, 24)
    o = A(0, 0, 1.0)
    out = []
    for i, (g, tilt, at, m) in enumerate(((-52, 10, A(0.10, 0.22, 0), p2), (-24 + 48 * 1.0, -8, A(-0.05, -0.05, 0), pp))):
        M = T(g, tilt)
        c = o + at - M @ A(0, 0.12, 0)
        cutout("Tg%d" % i, poly, 0.028, m, M, c, r=0.012, holes=(hole,), vox=0.013)
        hoop("Ey%d" % i, c + M @ A(0, 0.12, 0.03), M, 0.155, 0.040, br, 50)
        out.append((c, M))
    c, M = out[1]
    P = lambda x, y, z=0.035: c + M @ A(x, y, z)
    # 가장자리 줄과 빈 칸 둘, 붉은 도장 자리 대신 별 하나
    e = [(-0.53, -1.65), (0.53, -1.65), (0.53, 0.02), (0.28, 0.33), (-0.28, 0.33), (-0.53, 0.02)]
    flat_star("Sr", P(0, -0.40), 0.25, dk, M, half=0.012)
    h = o + A(0, -0.12, 0.0)
    # 두 이름표를 꿴 끈: 위로 고리를 지어 나비매듭
    for s in (-1, 1):
        tube("Cd%d" % s, spline([h + A(s * 0.03, -0.12, 0.0), h + A(s * 0.06, -0.10, 0.25), h + A(s * 0.16, 0.02, 0.60), h + A(s * 0.20, 0.05, 0.84), h + A(s * 0.08, 0, 1.04), h + A(0, 0, 1.07)], 50), 0.042, rd, n=10)
    tube("Cl", spline([h + A(0.03, -0.12, 0.0), h + A(0, 0.05, -0.06), h + A(-0.03, 0.30, 0.05)], 14), 0.042, rd, n=10)
    bow("Bw", h + A(0, -0.10, 0.44), 0.62, red("Bw"), tails=((-0.75, -0.55), (0.75, -0.50)))

    def over(O):
        for i in range(6):
            a, b = e[i], e[(i + 1) % 6]
            pen(O, [P(*a), P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), P(*b)], (6, 6), 12)
        for y in (-0.92, -1.18, -1.44):
            pen(O, [P(-0.38, y), P(0, y - 0.006), P(0.38, y)], (6, 8, 6), 16)
    return marks(lambda B: None, over)
