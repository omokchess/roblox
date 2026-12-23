# -*- coding: utf-8 -*-
"""첫 못 — 한 줄로 파 둔 자리 다섯 가운데 첫 자리에만 선 순례자의 못(게임 비율 그대로)"""
from workshop import *


def build():
    look(el=17, az=-20, side=0.68, fill=0.95)
    oak, end, ink = wood("Oak", 0.80, axis=(0.1, 0.4, 1)), wood("En", 0.92, axis=(1, 0.3, 0.3)), black("In")
    xs = np.linspace(-1.35, 1.75, 5)

    def f(P):
        d = box(P, A(2.15, 0.46, 0.36), 0.03)
        for x in xs:
            d = np.maximum(d, -np.maximum(np.hypot(P[:, 0] - x, P[:, 1]) - 0.12, 0.12 - P[:, 2]))
        return d
    sdf("Bm", f, A(-2.25, -0.55, -0.45), A(2.25, 0.55, 0.45), 0.015, oak, at=(0, 0, 0.36), disp=lambda V: 0.026 * np.abs(noise3(V * A(0.6, 6, 6), 1, 5)) ** 0.6)
    for x in xs[1:]:
        lathe("Ho%g" % x, [(0.001, 0.52), (0.118, 0.52)], ink, n=24, at=(x, 0, 0))
        hoop("Mk%g" % x, (x, 0, 0.725), FLAT, 0.20, 0.012, ink, 40)
    cutout("En", [(-0.41, -0.33), (0.41, -0.33), (0.41, 0.33), (-0.41, 0.33)], 0.012, end, np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1), (2.16, 0, 0.36), r=0.01)
    d = unit(A(-0.10, 0.0, 1))
    R = aim(-d, A(0.3, -1, 0))
    true_nail(R, A(xs[0], 0, 0.42) + d * 2.87)

    def draw(B):
        p = A(xs[0], 0, 0.42) + d * 3.44
        for a in (45, 72, 100, 128):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [p + u * 0.26, p + u * 0.54], (9, 1), 8)
        for i in range(1, 5):                      # 다음 자리들: 점선으로 비워 둔 못
            for k in range(4):
                z = 1.0 + 0.30 * k
                pen(B, [(xs[i], 0, z), (xs[i], 0, z + 0.15)], (6, 6), 6)
    room(A(xs[0] - 0.4, 0, 4.4))
    return marks(draw)
