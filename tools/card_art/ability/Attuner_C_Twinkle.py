# -*- coding: utf-8 -*-
"""반짝임 — 작은 방석 위에서 반짝이는 깎은 보석"""
import numpy as np
from carve import sdf
from lib import ball, mat, mesh, rot, tube, spline
from props import A, look, marks, red, room, iron
from stars import pen_star


def build():
    look(el=17, side=0.66, fill=0.93)
    gm = mat("Gem", 0.95, 0.12, 0.35, axis=(0.5, 0.2, 1), sep=0.95)
    cu = mat("Cush", 0.22, 0.9, axis=(0, 0, 1), sep=0.95, crease=False)
    rd = red()

    def cush(P):
        x, y, z = P.T
        u, v = np.abs(x) / 1.45, np.abs(y) / 1.15
        e = np.maximum(u, v)
        th = 0.52 * np.sqrt(np.clip(1 - np.clip(e, 0, 1) ** 3.2, 0, 1)) + 0.03 - 0.20 * np.exp(-(x * x + y * y) / 0.35) * (z > 0)
        return np.maximum(np.maximum(np.abs(z) - th, np.abs(x) - 1.45 + 0.14 * np.cos(v * 1.5)), np.abs(y) - 1.15 + 0.14 * np.cos(u * 1.5)) * 0.6
    M = rot((0, 0, 1), 14)
    sdf("Cush", cush, A(-1.6, -1.3, -0.7), A(1.6, 1.3, 0.7), 0.024, cu, R=M, at=(0, 0, 0.55))
    c = [M @ A(sx * 1.40, sy * 1.10, 0) + A(0, 0, 0.55) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i, p in enumerate(c):                      # 네 귀의 술
        d = p - A(0, 0, 0.55)
        d = d / np.linalg.norm(d)
        ball("Kn%d" % i, p + d * 0.05, 0.10, rd, n=14)
        for j in (-1, 0, 1):
            e = A(-d[1], d[0], 0) * j * 0.10
            tube("Ts%d%d" % (i, j), spline([p + d * 0.08, p + d * 0.22 + e * 0.7 - A(0, 0, 0.12), p + d * 0.28 + e - A(0, 0, 0.36)], 12), 0.035, rd, n=7)
    # 브릴리언트로 깎은 돌: 뾰족한 배, 허리, 어깨, 넓은 탁자면
    n = 10
    ring = lambda r, z, o: np.stack([r * np.cos(2 * np.pi * (np.arange(n) + o) / n), r * np.sin(2 * np.pi * (np.arange(n) + o) / n), np.full(n, z)], -1)
    V = np.vstack([[(0, 0, 0)], ring(0.62, 0.62, 0.5), ring(1.16, 1.16, 0), ring(1.16, 1.24, 0), ring(0.98, 1.52, 0.5), ring(0.66, 1.70, 0)])
    I = lambda k, i: 1 + k * n + i % n
    F = [(0, I(0, i + 1), I(0, i)) for i in range(n)]
    for i in range(n):
        F += [(I(0, i), I(0, i + 1), I(1, i + 1)), (I(0, i), I(1, i + 1), I(1, i)), (I(1, i), I(1, i + 1), I(2, i + 1), I(2, i)), (I(2, i), I(2, i + 1), I(3, i)), (I(3, i), I(2, i + 1), I(3, i + 1)),
              (I(3, i), I(3, i + 1), I(4, i + 1)), (I(3, i), I(4, i + 1), I(4, i))]
    F = [f if (f[0] == 0) else f for f in F] + [tuple(I(4, i) for i in range(n))]
    # 배 쪽 삼각: 반 칸 어긋난 두 고리 사이를 다시 잇는다
    K = rot((0, 1, 0), 9) @ rot((1, 0, 0), -6)
    mesh("Gem", V @ K.T * 0.92 + A(-0.05, -0.05, 0.86), F, gm, smooth=False)
    room((0, 0, 3.55), (1.7, 0, 3.0), (-1.7, 0, 2.6))

    def over(O):
        import bpy
        from gear import px, stroke
        cam = np.array(bpy.context.scene.camera.location)
        W = V @ K.T * 0.92 + A(-0.05, -0.05, 0.86)
        mid = W.mean(0)
        for f in F:                                # 앞을 보는 면의 모서리만 긋는다
            q = W[list(f)]
            nn = np.cross(q[1] - q[0], q[2] - q[0])
            nn = nn * np.sign(nn @ (q.mean(0) - mid))
            if nn @ (cam - q.mean(0)) > 0:
                e = px(q)
                for a, b in zip(e, np.roll(e, -1, 0)):
                    stroke(O, np.array([a, (a + b) / 2, b]), [6, 5, 6])
        pen_star(O, A(1.18, 0, 2.72), 82, 10)
        pen_star(O, A(-1.22, 0, 2.30), 56, 9)
        pen_star(O, A(0.30, 0, 3.22), 46, 8)
    return marks(lambda B: None, over)
