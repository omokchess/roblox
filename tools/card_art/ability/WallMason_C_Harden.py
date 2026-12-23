# -*- coding: utf-8 -*-
"""굳히기 — 아궁이에 불이 든 병 모양 벽돌 가마. 구울수록 단단해진다"""
from workshop import *


def build():
    look(el=8, az=-8, side=0.62, fill=0.96)
    m, ink = stone(tone=0.86, axis=(0, 0, 1)), black("In")
    fl, rd = mat("Fl", 0.98, 0.9, hatch=False, glow=0.7), red("Fc", hatch=False, glow=0.2)
    q = spline(np.array([(1.22, 0.0, 0), (1.20, 0.55, 0), (1.10, 1.05, 0), (0.86, 1.60, 0), (0.56, 2.10, 0), (0.42, 2.55, 0), (0.38, 3.0, 0), (0.40, 3.16, 0)]), 200)

    def rr(z):
        return np.interp(z, q[:, 1], q[:, 0])

    def f(P):
        x, y, z = P.T
        s = np.hypot(x, y)
        d = np.maximum(np.maximum(s - rr(z), z - 3.16), -z)
        for z0, k in ((0.10, 0.09), (1.20, 0.05), (3.08, 0.07)):                                  # 테돌림
            d = np.minimum(d, np.maximum(s - rr(z0) - k, np.abs(z - z0) - 0.09))
        d = np.minimum(d, np.maximum(np.maximum(np.hypot(x, np.maximum(z - 0.50, 0)) - 0.55, np.abs(y + 1.0) - 0.36), -z))
        d = np.maximum(d, -np.maximum(np.hypot(x, np.maximum(z - 0.50, 0)) - 0.38, y + 0.75))      # 아궁이
        return np.maximum(d, -np.maximum(s - 0.27, 2.7 - z))

    def disp(V):                                   # 돌려 쌓은 벽돌 줄눈
        x, y, z = V.T
        h = 0.155
        row = np.floor(z / h)
        a = np.arctan2(y, x) * np.maximum(rr(z), 0.4)
        w = 0.33
        d = np.minimum(h / 2 - np.abs((z / h) % 1 - 0.5) * h, w / 2 - np.abs((a / w + 0.5 * (row % 2)) % 1 - 0.5) * w)
        return 0.022 * (1 - sstep(0.006, 0.020, d)) + 0.010 * noise3(V, 5, 3)
    sdf("Kn", f, A(-1.4, -1.5, 0), A(1.4, 1.4, 3.25), 0.016, m, disp=disp)
    cutout("Mo", np.vstack([[(-0.38, 0), (0.38, 0)], oval((0, 0.50), 0.38, 0.38, 24, 0, 180)]), 0.02, ink, STAND, (0, -0.80, 0.0), r=0.004, vox=0.012)
    for i, (x, h, w) in enumerate(((-0.20, 0.42, 0.11), (0.02, 0.62, 0.15), (0.22, 0.40, 0.10))):
        flame("F%d" % i, (x, -0.98, 0.10), h, w, fl, rd)
    for i, (x, g) in enumerate(((-0.20, 14), (0.20, -12), (0.0, 90))):
        d = rot((0, 0, 1), g) @ A(0, 1, 0)
        tube("Lg%d" % i, np.array([A(x, -1.10, 0.07) - d * 0.28, A(x, -1.10, 0.07) + d * 0.28]), 0.06, wood("Lg%d" % i, 0.3), n=8)
    # 구운 벽돌 몇 장
    for i, (x, y, z, g) in enumerate(((1.52, -0.55, 0.12, 12), (1.55, -0.50, 0.36, -10), (-1.55, -0.65, 0.12, -18))):
        brick("Bk%d" % i, (x, y, z), (0.56, 0.30, 0.22), stone("Bk%d" % i, 0.62), 50 + i, R=rot((0, 0, 1), g), chip=0.03, r=0.015)

    def draw(B):
        for x, k in ((-0.12, 1), (0.14, -1)):
            pen(B, [(x, 0, 3.24), (x + 0.10 * k, 0, 3.42), (x - 0.08 * k, 0, 3.62), (x + 0.08 * k, 0, 3.84)], (2, 9, 1))
    room((0, 0, 3.88))
    return marks(draw)
