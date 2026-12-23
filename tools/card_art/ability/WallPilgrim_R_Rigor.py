# -*- coding: utf-8 -*-
"""경직 — 가시를 곤두세우고 벌어진 밤송이 하나. 터지면 사방으로 튄다"""
from workshop import *


def build():
    look(el=20, az=0, side=0.66, fill=0.95)
    sp = [mat("Sp%d" % i, t, 0.8, hd=True, sep=0.7, line=0.55, crease=False) for i, t in enumerate((0.30, 0.62, 0.92))]
    core, inn = mat("Co", 0.24, 0.9, axis=(0, 0, 1), sep=0.8), mat("In", 0.96, 0.9, axis=(0.3, 0.2, 1), sep=1.2, crease=False)
    nt = mat("Nt", 0.56, 0.22, 0.4, axis=(0.1, 0.1, 1), sep=0.9, crease=False)
    pale = mat("Pa", 0.95, 0.8, axis=(1, 0, 0), sep=1.1, crease=False)
    c, R0 = A(0, 0, 1.12), 0.95
    v = unit(A(0, -0.86, 0.50))                    # 벌어진 쪽
    rng = np.random.default_rng(11)

    def f(P):                                      # 세 쪽으로 벌어진 속 빈 껍데기
        r = np.linalg.norm(P, axis=-1)
        d = np.maximum(r - R0, R0 - 0.20 - r)
        ax = P @ v
        e1 = unit(np.cross(v, A(1, 0, 0)))
        a = np.arctan2(P @ e1, P @ A(1, 0, 0))
        rim = 0.50 - 0.07 * np.cos(7 * a)          # 네 갈래 이빨 진 아가리
        return np.maximum(d, ax - rim * R0)
    sdf("Bu", f, A(-1, -1, -1) * 1.05, A(1, 1, 1) * 1.05, 0.018, core, at=c, m2=inn, pick=lambda V: np.linalg.norm(V, axis=-1) < R0 - 0.12)
    # 밤 셋
    e1 = A(1, 0, 0)
    e2 = unit(np.cross(v, e1))
    for i, (x, y, g, k) in enumerate(((0.0, 0.0, 0, 1.45),)):
        q = [(0.001, -0.40), (0.24, -0.40), (0.40, -0.22), (0.43, 0.02), (0.34, 0.26), (0.15, 0.44), (0.05, 0.54), (0.001, 0.62)]
        Z = unit(A(0.10, -0.25, 1))
        Q = toward(Z, e1)
        lathe("Nt%d" % i, spline(np.array([(a * k, b * k, 0) for a, b in q]), 60)[:, :2], nt, n=80, at=c + e1 * x + e2 * y + v * 0.42 - A(0, 0, 0.08), R=Q @ np.diag([1.0, 0.72, 1.0]))
    # 가시: 겉에서 밖으로 뻗은 바늘 다발
    n = 760
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        g = np.pi * (1 + 5 ** 0.5) * i
        D = A(np.sqrt(1 - z * z) * np.cos(g), np.sqrt(1 - z * z) * np.sin(g), z)
        a = np.arctan2(D @ unit(np.cross(v, A(1, 0, 0))), D @ A(1, 0, 0))
        if D @ v > 0.50 - 0.07 * np.cos(7 * a):
            continue
        u = unit(D + rng.normal(0, 0.26, 3))
        L = rng.uniform(0.34, 0.52)
        p = c + D * (R0 - 0.03)
        if (p + u * L)[2] < 0.02:
            u = unit(A(u[0], u[1], max(u[2], -0.15)))
            if (p + u * L)[2] < 0.02:
                continue
        tube("S%d" % i, np.array([p, p + u * L * 0.5, p + u * L]), [0.030, 0.022, 0.003], sp[i % 3], n=5)
    # 튀어 나간 밤 둘, 곁의 잎과 붉은 끈
    for i, (at, z) in enumerate(((A(-1.62, -0.55, 0.36), A(-0.75, -0.2, 0.62)), (A(1.60, -0.60, 0.36), A(0.8, -0.25, 0.55)))):
        q = [(0.001, -0.36), (0.22, -0.36), (0.36, -0.20), (0.385, 0.02), (0.30, 0.24), (0.13, 0.40), (0.045, 0.49), (0.001, 0.55)]
        Q = toward(unit(z), A(0, 0, 1))
        s_ = spline(np.array([(a, b, 0) for a, b in q]), 60)[:, :2]
        lathe("Nx%d" % i, s_, red("Rn", hd=False, axis=(0.1, 0.1, 1)) if i else nt, n=80, at=at, R=Q)
        lathe("Ny%d" % i, s_[2:18] * A(1.012, 1.0) - A(0, 0.004), pale, n=80, at=at, R=Q)

    def draw(B):
        for a, r in ((100, 1.62), (78, 1.62), (122, 1.62), (150, 1.72), (30, 1.72)):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [c + u * r, c + u * (r + 0.28)], (10, 1), 8)
    room(c + A(0, 0, 1.95))
    return marks(draw)
