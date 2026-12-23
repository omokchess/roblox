# -*- coding: utf-8 -*-
"""녹 번짐 — 날 끝에서부터 녹 얼룩이 번져 오는 톱"""
from workshop import *


def build():
    look(el=2, side=0.72, fill=0.92, ground=False)
    st, oak, br = mat("St", 0.97, 0.35, 0.3, axis=(0.3, 0, 1), sep=1.15, crease=False), wood("Oak", 0.46, axis=(0.5, 0, 1)), brass("Br", 0.85)
    M = rot((0, 1, 0), -24) @ STAND
    # 날: 앞으로 갈수록 좁고 아래에 이가 섰다
    L, h0, h1 = 3.35, 0.98, 0.42
    n = 22
    low = []
    for i in range(n):
        x = -L * (1 - i / n)
        low += [(x, 0.0), (x + L / n * 0.30, -0.13)]
    p = low + [(0, 0), (0, h0), (-L, h1)]
    cutout("Bl", p, 0.022, st, M, (0.35, 0, 0), r=0.004, vox=0.013)
    # 손잡이: 고리꼴
    H = np.array([(-0.16, -0.10), (-0.22, 0.30), (-0.16, 0.82), (0.06, 1.12), (0.46, 1.20), (0.66, 1.10), (0.86, 1.14), (0.98, 0.98), (0.92, 0.60), (1.00, 0.20), (1.06, -0.14), (0.88, -0.34), (0.62, -0.24), (0.40, -0.26), (0.16, -0.16)])
    G = np.array([(0.30, 0.20), (0.26, 0.55), (0.36, 0.80), (0.56, 0.82), (0.64, 0.55), (0.66, 0.22), (0.50, 0.08)])
    sp = lambda q: spline(np.array([(x, y, 0) for x, y in q]), 80, closed=True)[:, :2]
    cutout("Hd", sp(H), 0.10, oak, M, (0.35, 0, 0), r=0.055, vox=0.013, holes=(sp(G),))
    q = lambda x, y, z=0.0: M @ A(x, y, z) + A(0.35, 0, 0)
    for x, y in ((-0.02, 0.12), (0.06, 0.52), (0.10, 0.90)):
        lathe("Sc%g" % y, [(0.001, 0.13), (0.07, 0.125), (0.085, 0.10)], br, n=24, at=q(x, y), R=M)
    tube("Rd", coil(M @ rot((1, 0, 0), -90) @ rot((0, 1, 0), 0), q(0.80, 0.54), 0.17, -0.16, 0.16, 5), 0.036, red(), n=8)

    def over(O):                                   # 녹: 끝에서 짙고 안쪽으로 잦아드는 얼룩
        rng = np.random.default_rng(3)
        for cx, cy, r in ((-3.05, 0.20, 0.26), (-2.55, 0.34, 0.22), (-2.35, 0.08, 0.14), (-1.95, 0.42, 0.15), (-1.45, 0.20, 0.10), (-1.10, 0.52, 0.07)):
            t = np.linspace(0, 2 * np.pi, 60)
            rr = r * (1 + 0.16 * np.sin(t * 3 + cx) + 0.12 * np.sin(t * 7 + cy * 9) + 0.07 * np.sin(t * 11))
            for k in np.arange(0.12, 1.01, 0.13):
                stroke(O, px(np.array([q(cx + a * k * np.cos(b), cy + a * k * np.sin(b), 0.03) for a, b in zip(rr, t)])), (7, 5, 8, 5))
            for _ in range(int(120 * r)):
                g, d = rng.uniform(0, 2 * np.pi), r * rng.uniform(1.15, 1.9)
                c = q(cx + d * np.cos(g), cy + d * np.sin(g), 0.03)
                pen(O, [c, c + A(0.012, 0, 0.008)], (rng.uniform(4, 9),) * 2, 4)
    f = marks(lambda B: None, None)
    O = np.zeros((1080, 1434))
    over(O)
    f["black"] = np.maximum(f["black"], O * (f["ob"] == __import__("bpy").data.objects["Bl"].pass_index))
    return f
