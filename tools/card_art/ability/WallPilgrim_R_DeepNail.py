# -*- coding: utf-8 -*-
"""깊은 못 — 나무를 깊숙이 파고든 손잡이 송곳(타래송곳)과 말려 나온 대팻밥"""
from workshop import *


def build():
    look(el=13, az=-18, side=0.62, fill=0.96)
    oak, end = wood("Oak", 0.72, axis=(0.1, 0.4, 1)), wood("En", 0.92, axis=(1, 0.3, 0.3))
    ir, hn, rd = iron("Ir", 0.42), wood("Hn", 0.40, axis=(1, 0, 0)), red()
    # 앞을 도려내 속이 보이는 나무토막
    H = 1.55
    def f(P):
        d = box(P, A(1.35, 0.72, H / 2), 0.03, at=(0, 0, H / 2))
        x, y, z = P.T
        w = np.maximum(np.hypot(x, y) - 0.30, 0.18 - z)                                          # 구멍
        c = np.maximum(np.maximum(np.abs(x) - 0.36 - 0.03 * noise3(P, 4, 2), 0.16 - z), y + 0.05)
        return np.maximum(d, -np.minimum(w, c))
    sdf("Bk", f, A(-1.45, -0.8, 0), A(1.45, 0.8, 1.65), 0.016, oak, disp=lambda V: 0.022 * np.abs(noise3(V * A(0.6, 5, 5), 1, 3)) ** 0.6)
    board("Dk", (0.70, 0.02, 1.36), mat("Dk", 0.14, 0.9, axis=(0, 0, 1), sep=0.8), at=(0, 0.26, 0.86), grain=0)
    for x in (-1.36, 1.36):
        cutout("En%g" % x, [(-0.66, -0.72), (0.66, -0.72), (0.66, 0.72), (-0.66, 0.72)], 0.012, end, np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1), (x, 0, H / 2), r=0.01)
    # 타래: 굵은 두 줄 나사
    z = np.linspace(0.30, 1.95, 420)
    for s in (0, np.pi):
        a = 2 * np.pi * (z - 0.30) / 0.52 + s
        r = 0.185 * np.clip((z - 0.28) / 0.18, 0.15, 1)
        tube("Tw%g" % s, np.stack([r * np.cos(a), r * np.sin(a) - 0.02, z], -1), 0.062, ir, n=8, flat=1.5)
    tube("Cr", np.array([(0, -0.02, 0.18), (0, -0.02, 0.32), (0, -0.02, 1.9), (0, -0.02, 2.75)]), [0.006, 0.07, 0.085, 0.085], ir, n=14)
    # 가로 손잡이
    X = toward(A(1, 0, 0), A(0, 0, 1))
    shaft("Hd", [(0.001, -1.10), (0.13, -1.08), (0.165, -0.95), (0.12, -0.60), (0.13, -0.30), (0.19, 0.0), (0.13, 0.30), (0.12, 0.60), (0.165, 0.95), (0.13, 1.08), (0.001, 1.10)], hn, at=(0, -0.02, 2.86), R=X, n=50)
    for s in (-1, 1):
        tube("Rd%d" % s, coil(X, A(0, -0.02, 2.86), 0.140, s * 0.40, s * 0.66, 6), 0.030, rd, n=8)
    # 말린 대팻밥
    sh = mat("Sv", 0.97, 0.9, hd=True, sep=1.0, crease=False)
    for i, (x, y, zz, g, k) in enumerate(((0.62, -0.42, H + 0.13, 20, 1.0), (-0.66, -0.30, H + 0.12, -35, 0.9), (-0.55, -1.05, 0.13, 10, 1.0), (0.92, -1.05, 0.11, -25, 0.85))):
        t = np.linspace(0, 3.2 * np.pi, 60)
        r = 0.14 * k * (1 - t / 22)
        u, v = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0), A(0, 0, 1)
        w = np.cross(u, v)
        strip("Cu%d" % i, A(x, y, zz) + (r * np.cos(t))[:, None] * u + (r * np.sin(t))[:, None] * v + (0.05 * k * t / 3)[:, None] * w, w, 0.07 * k, sh, n=70, solid=0.012)

    def draw(B):
        pass
    return marks(draw)
