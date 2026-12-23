# -*- coding: utf-8 -*-
"""잔해 더미 — 부순 돌을 버들 바구니에 가득 채워 세운 돌망태 셋. 잔해가 곧 방벽이 된다"""
from workshop import *


def build():
    look(el=14, az=-14, side=0.63, fill=0.94)
    wk = [mat("Wk%d" % i, t, 0.8, hd=True, sep=0.75, crease=False, line=0.8) for i, t in enumerate((0.60, 0.28))]
    m, b, oak = stone(tone=0.92), broke(), wood("Oak", 0.5, hd=True)
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    n = 18

    def gabion(name, x, y, k, seed, band=False):
        r, H = 0.66 * k, 1.42 * k
        J = 12
        for j in range(J):
            z = 0.06 + (H - 0.10) * j / (J - 1)
            w = 0.038 * np.cos(a * n / 2 + np.pi * j)
            rr = r * (1 + 0.05 * np.sin(np.pi * j / (J - 1))) + w
            tube("%sR%d" % (name, j), np.stack([x + rr * np.cos(a), y + rr * np.sin(a), 0 * a + z], -1), 0.058 * k, red("%sr%d" % (name, j)) if band and j == 8 else wk[j in (3, 4)], closed=True, n=8)
        for i in range(n):                         # 날대 끝이 위로 솟는다
            g = 2 * np.pi * i / n
            tube("%sS%d" % (name, i), np.array([(x + r * np.cos(g), y + r * np.sin(g), H - 0.1), (x + r * 1.01 * np.cos(g), y + r * 1.01 * np.sin(g), H + 0.16 + 0.03 * (i % 3))]), 0.036, oak, n=8)
        rng = np.random.default_rng(seed)
        for i in range(9):
            g = 2 * np.pi * i / 6 + 0.4
            q = 0.38 * k if i < 6 else 0.14 * k
            shard("%sK%d" % (name, i), (x + q * np.cos(g), y + q * np.sin(g), H + (0.06 if i < 6 else 0.28) * k + rng.uniform(-0.03, 0.03)), (0.25 + 0.05 * rng.random()) * k, (m, b, m)[i % 3], seed + i)
    gabion("A", -0.98, 0.0, 1.0, 10)
    gabion("B", 0.52, 0.10, 1.12, 40, band=True)
    gabion("C", 1.62, -0.55, 0.74, 70)
    rubble("Gd", ((-0.30, -0.85, 0.12, 0.19), (0.05, -1.0, 0.08, 0.13), (-1.5, -0.82, 0.08, 0.14), (0.75, -1.02, 0.07, 0.12), (-0.62, -1.02, 0.06, 0.10)), (m, b), 90)
