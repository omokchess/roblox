# -*- coding: utf-8 -*-
"""동정 — 끈으로 묶어 걸어 둔 폭신한 권투 장갑 한 켤레. 때리되 다치지 않게"""
from workshop import *


def build():
    look(el=5, side=0.66, fill=0.95, ground=False)
    lt = mat("Lt", 0.42, 0.3, 0.15, axis=(0.2, 0.3, 1), sep=0.95, crease=False)
    cf = mat("Cf", 0.93, 0.6, axis=(0, 0, 1), sep=1.05, crease=False)
    lc, ink, ir = mat("Lc", 0.95, 0.8, hd=True, sep=0.7, line=0.8), black("In"), iron("Ir", 0.25, hd=True)

    def glove_(P):
        """국소: 손목 위(z+), 주먹 아래(z-), 엄지 x+ 앞(y-)"""
        x, y, z = P.T
        d = ell(P, (0, 0, -0.62), (0.66, 0.50, 0.72))
        d = smin(d, ell(P, (0.02, -0.10, -0.82), (0.62, 0.48, 0.50)), 0.12)
        k = np.hypot(x / 0.42, y / 0.34)
        d = smin(d, np.maximum((k - 1) * 0.34, np.abs(z - 0.15) - 0.42), 0.16)
        th = chain(P, [(0.44, -0.22, -0.02), (0.68, -0.32, -0.36), (0.60, -0.38, -0.72)], [0.20, 0.235, 0.21])
        return smin(d, th, 0.035)
    for i, (at, s, g, t) in enumerate(((A(-0.80, 0.10, 0.25), 1, 10, -12), (A(0.72, -0.15, -0.05), -1, -9, 14))):
        R = rot((0, 1, 0), g) @ rot((0, 0, 1), t) @ np.diag([s, 1.0, 1.0])
        # 거울상은 좌표로 뒤집는다(면 방향 유지)
        Q = rot((0, 1, 0), g) @ rot((0, 0, 1), t)
        F = lambda P, s=s: glove_(P * A(s, 1, 1))
        sdf("Gv%d" % i, F, A(-1.0, -0.8, -1.5), A(1.0, 0.7, 0.5), 0.017, lt, R=Q, at=at)
        a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
        for z0, z1, k0, k1, m in ((0.44, 0.96, 1.04, 1.18, cf),):
            t_ = np.linspace(0, 1, 16)[:, None]
            rr = k0 + (k1 - k0) * t_ + 0.012 * np.cos(a * 14)
            grid("Cf%d" % i, np.stack([0.42 * rr * np.cos(a), 0.34 * rr * np.sin(a), z0 + (z1 - z0) * t_ + 0 * a], -1) @ Q.T + at, m, cu=True, hd="u")
            grid("Ci%d" % i, np.stack([0.42 * (rr - 0.10) * np.cos(a), 0.34 * (rr - 0.12) * np.sin(a), z0 + (z1 - z0) * t_ + 0 * a], -1) @ Q.T + at, ink, cu=True, hd="u")
        E = lambda k, z: np.stack([0.42 * k * np.cos(a), 0.34 * k * np.sin(a), 0 * a + z], -1) @ Q.T + at
        tube("Hm%d" % i, E(1.17, 0.96), 0.050, cf, closed=True, n=10)
        tube("Rb%d" % i, E(1.08, 0.50), 0.065, red("Rb%d" % i), closed=True, n=10)
        for j in (0, 2):                         # 손목의 엇갈린 끈
            z = 0.62 + 0.11 * j
            for q in (-1, 1):
                f = lambda x_, z_: at + Q @ A(x_ - 0.06 * s, -0.34 * np.sqrt(max(1.36 - ((x_) / 0.42) ** 2, 0.05)) - 0.02, z_)
                tube("Lx%d%d%d" % (i, j, q), np.array([f(-0.12 * q, z), f(0, z + 0.05), f(0.12 * q, z + 0.10)]), 0.016, mat("Lk%d%d%d" % (i, j, q), 0.05, 0.8, hatch=False, line=0.22), n=6)
        # 못까지 올라가는 끈
        tube("St%d" % i, spline([at + Q @ A(0.0, -0.40, 0.90), at + Q @ A(0.0, -0.30, 1.15), at * 0.45 + A(0, -0.1, 1.42), A(0.06 * (1 if i else -1), -0.12, 2.12)], 40), 0.040, lc, n=8)
    # 걸린 못과 매듭
    lathe("Nl", [(0.001, 0.10), (0.15, 0.08), (0.17, 0.02), (0.08, -0.02), (0.07, -0.5)], ir, n=40, at=(0, -0.20, 2.16), R=toward(A(0, -1, 0.15), A(1, 0, 0)))
    tube("Kn", np.array([(-0.16, -0.16, 2.02), (0, -0.20, 2.27), (0.16, -0.16, 2.02)]), 0.040, lc, n=8)
