# -*- coding: utf-8 -*-
"""인형의 눈물 — 리본에 매단 물방울꼴 깎은 유리 장식. 떨어지는 빛이 모두를 달랜다"""
from workshop import *


def build():
    look(el=4, side=0.66, fill=0.95, ground=False)
    gl = mat("Gl", 0.97, 0.15, 0.1, axis=(0.3, 0.3, 1), sep=1.0)
    gd = mat("Gd", 0.42, 0.15, 0.3, axis=(0.3, 0.3, 1), sep=0.9)
    br = brass("Br", 0.72)

    def drop(name, at, k, m, n=12):
        """각지게 깎은 물방울: 위가 뾰족하고 아래가 둥글다"""
        prof = np.array([(0.02, 0.0), (0.09, -0.30), (0.26, -0.68), (0.52, -1.06), (0.64, -1.34), (0.56, -1.64), (0.32, -1.84), (0.001, -1.92)]) * k
        a = 2 * np.pi * np.arange(n) / n
        V, F = [], []
        for i, (r, z) in enumerate(prof):
            aa = a + (np.pi / n if i % 2 else 0)
            V += [(r * np.cos(t), r * np.sin(t), z) for t in aa]
        for i in range(len(prof) - 1):
            for j in range(n):
                p, q = i * n + j, i * n + (j + 1) % n
                u, v = p + n, q + n
                F += [(p, u, q), (q, u, v)] if i % 2 else [(p, u, v), (p, v, q)]
        mesh(name, np.array(V) + np.asarray(at), F, m, smooth=False)
        lathe(name + "C", np.array([(0.001, 0.09), (0.06, 0.07), (0.075, 0.0), (0.075, -0.07), (0.05, -0.09)]) * k, br, n=40, at=at)
        hoop(name + "R", np.asarray(at) + A(0, 0, 0.16) * k, STAND, 0.085 * k, 0.028 * k, br, 30)
    c = A(0, 0, 2.05)
    drop("Big", c, 1.0, gl)
    for s in (-1, 1):
        drop("Sm%d" % s, A(s * 0.92, 0.0, 2.02), 0.52, gd, 10)
        tube("Ch%d" % s, spline([(s * 0.92, 0, 2.14), (s * 0.86, 0, 2.42), (s * 0.42, 0, 2.62), (s * 0.1, 0, 2.60)], 30), 0.030, br, n=8)
    links("Lk", [A(0, 0, 2.24), A(0, 0, 2.60)], br, L=0.16, W=0.11, r=0.022)
    bow("Bw", (0, -0.08, 2.76), 0.66, red(), tails=((-0.85, -0.40), (0.85, -0.40)))

    def draw(B):
        o = A(0, 0, 0.80)
        for g, r0, r1, w in ((-22, 0.86, 1.22, 9), (202, 0.86, 1.22, 9), (4, 0.84, 1.10, 6), (176, 0.84, 1.10, 6)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + u * r0, o + u * r1], (w, 1), 10)
    return marks(draw)
