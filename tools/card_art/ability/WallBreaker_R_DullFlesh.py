# -*- coding: utf-8 -*-
"""무딘 살 — 층층이 쌓은 모래주머니. 한 자루를 내주고 충격을 삼킨다"""
from workshop import *


def build():
    look(el=13, az=-16, side=0.65, fill=0.94)
    sk = [mat("Sk%d" % i, t, 0.95, axis=(1, 0.1, 0.15), sep=s, crease=False) for i, (t, s) in enumerate(((0.62, 0.95), (0.42, 0.9), (0.78, 1.0)))]
    dk = black("Dk", 0.4)

    def sack(name, at, g, m, seed, tilt=0, k=1.0):
        R = rot((0, 0, 1), g) @ rot((0, 1, 0), tilt)
        L, W, H = 0.62 * k, 0.36 * k, 0.215 * k

        def f(P):
            x, y, z = P.T
            t = np.clip(np.abs(x) / L, 0, 1.2)
            w = W * (1 - 0.42 * t ** 4)
            h = H * (1 - 0.50 * t ** 3)
            q = np.stack([x / L, y / w, z / h], -1)
            d = box(P, A(L, W, H), 0.13) + 0.02 * t ** 3 - 0.030 * (1 - np.minimum(t, 1) ** 2)
            ear = box(P, A(0.085, W * 0.62, 0.035), 0.02, at=(L + 0.05, 0, 0))                # 묶은 귀
            ear2 = box(P, A(0.05, W * 0.55, 0.03), 0.02, at=(-L - 0.02, 0, 0))
            return smin(smin(d, ear, 0.06), ear2, 0.05)
        sdf(name, f, A(-L - 0.2, -W - 0.1, -H - 0.1), A(L + 0.22, W + 0.1, H + 0.1), 0.014, m, R=R, at=at,
            disp=lambda V: 0.035 * fbm3(V * A(1.2, 2, 2), 2.0, seed, 3) + 0.010 * np.sin(V[:, 0] * 26 + 3 * noise3(V, 3, seed)) * (np.abs(V[:, 0]) > L * 0.72))
        P = lambda x, y, z: np.asarray(at) + R @ A(x, y, z)
        # 꿰맨 입
        for j in range(5):
            y = -W * 0.5 + W * j / 4
            tube("%ss%d" % (name, j), np.array([P(L + 0.0, y - 0.02, 0.05), P(L + 0.05, y, 0.062), P(L + 0.10, y + 0.03, 0.05)]), 0.012, dk, n=6)
    y = 0.0
    lay = [((-1.28, 0.23), (0.0, 0.23), (1.28, 0.23)), ((-1.0, 0.65), (0.26, 0.65), (1.30, 0.65)), ((-0.66, 1.07), (0.62, 1.07)), ((0.02, 1.49),)]
    n = 0
    rng = np.random.default_rng(2)
    for r, row in enumerate(lay):
        for i, (x, z) in enumerate(row):
            sack("B%d" % n, (x, rng.uniform(-0.05, 0.05), z), rng.uniform(-6, 6), sk[(n * 2 + r) % 3], n + 3, tilt=rng.uniform(-2, 2))
            n += 1
    # 붉은 끈으로 묶어 표시한 자루 하나와 앞에 굴러 나온 것
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    for x in (-0.12, 0.14):
        tube("Rp%g" % x, np.stack([0 * a + 0.02 + x, 0.42 * np.cos(a), 1.49 + 0.275 * np.sin(a)], -1), 0.036, red("Rp%g" % x), closed=True, n=8)
    sack("Fr", (0.95, -1.0, 0.21), 16, sk[2], 30, k=0.9)
    c = A(0.02, 0, 1.05)

    def draw(B):                                   # 부딪힌 충격이 옆으로 흩어진다
        for s in (-1, 1):
            for z, x0, L, w in ((2.08, 0.55, 0.30, 8), (1.78, 0.98, 0.40, 9)):
                pen(B, [(s * x0, 0, z), (s * (x0 + L * 0.6), 0, z + 0.10), (s * (x0 + L), 0, z + 0.06)], (w, w, 1), 12)
        pen(B, [(-0.02, 0, 1.98), (0.0, 0, 2.30)], (9, 1), 8)
    room((0, 0, 2.33))
    return marks(draw)
