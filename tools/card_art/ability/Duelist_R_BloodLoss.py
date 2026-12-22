# -*- coding: utf-8 -*-
"""실혈 — 옆구리 솔기가 터져 낟알이 새는 곡식 자루. 새는 것은 밀알(붉은 색 없음), 붉은 것은 목을 묶은 끈뿐"""
import numpy as np
from gear import black, stitches
from lib import ball, fbm3, grid, mat, noise3, rot, spline, sstep, tube
from props import A, bow, look


def build():
    look(el=17, side=0.72, fill=0.92)
    jute = mat("Jute", 0.74, 0.95, axis=(0.15, 0.2, 1), sep=0.95)
    corn = mat("Corn", 0.82, 0.8, axis=(1, 0.2, 0.3), sep=0.75, line=0.6)
    ink = black("Hole")
    cord = mat("Cord", 0.36, 0.7, hd=True, red=True, sep=0.75)
    # 자루: 배가 부르고 바닥이 퍼진 통, 목에서 주름이 모임
    prof = spline([(0.90, 0.0, 0), (1.18, 0.10, 0), (1.32, 0.55, 0), (1.28, 1.15, 0), (1.08, 1.75, 0), (0.72, 2.18, 0), (0.36, 2.42, 0), (0.30, 2.52, 0), (0.40, 2.66, 0), (0.62, 2.95, 0), (0.70, 3.08, 0)], 320)
    a = np.linspace(0, 2 * np.pi, 640, endpoint=False)[None]
    r, z = prof[:, :1], prof[:, 1:2]
    neck = np.exp(-((z - 2.5) / 0.42) ** 2)
    e = np.stack([np.cos(a) + 0 * z, np.sin(a) + 0 * z, 0 * a + z * 0.5], -1)
    fold = np.sin(a * 11 + 2.2 * noise3(e * 1.3, 1, 3))
    rr = r * (1 + 0.13 * neck * fold + 0.05 * noise3(e * 1.2, 1, 5) + 0.018 * fbm3(e, 3.0, 7, 3)) + 0.05 * sstep(2.7, 3.05, z) * np.sin(a * 7 + 1)
    # 터진 솔기: 오른쪽 앞 아래의 버들잎 꼴 틈
    ac, zc = np.radians(-52), 0.80
    da = ((a - ac + np.pi) % (2 * np.pi) - np.pi) * 1.3
    u = (z - zc) / 0.42
    slit = np.abs(da - 0.10 * u) < 0.17 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + 0.02 * noise3(e * 9, 1, 9)
    rr = rr + 0.07 * np.exp(-((np.abs(da - 0.10 * u) - 0.19) / 0.07) ** 2) * (np.abs(u) < 1)
    P = np.stack([rr * np.cos(a), rr * np.sin(a) * 0.86, z + 0.05 * np.sin(a * 3) * sstep(2.6, 3.0, z)], -1)
    grid("Sack", P, jute, cu=True, keep=~slit, solid=0.03)
    grid("Dark", P[::6, ::8] * A(0.94, 0.94, 0.99), ink, cu=True)
    # 솔기의 땀(틈 위아래)
    for z0, z1 in ((1.26, 1.98), (0.06, 0.36)):
        i = [np.argmin(np.abs(prof[:, 1] - q)) for q in np.linspace(z0, z1, 40)]
        j = int(((ac % (2 * np.pi)) / (2 * np.pi)) * 640)
        for s in (-6, 6):
            stitches("St%g%d" % (z0, s), P[i, j + s] * A(1.015, 1.015, 1), ink, r=0.014, on=0.07, off=0.05)
    # 끈
    t = np.linspace(0, 2 * np.pi * 2.2, 160)
    tube("Tie", np.stack([0.37 * np.cos(t), 0.33 * np.sin(t), 2.44 + 0.13 * t / t[-1]], -1), 0.055, cord, n=10)
    bow("Bow", A(0.10, -0.38, 2.50), 0.62, cord)
    # 새는 낟알: 틈에서 흘러 더미로(손으로 정한 더미 셋 + 흩어진 알)
    rng = np.random.default_rng(6)
    out = A(1.32 * np.cos(ac), 1.32 * 0.86 * np.sin(ac), 0)
    c = out + A(0.42, -0.30, 0)
    k = 0

    def seed(p, sc=1.0):
        nonlocal k
        ball("G%d" % k, p, 0.058 * sc, corn, n=9, sq=np.abs(rot((0, 0, 1), rng.uniform(0, 180)) @ A(0.7, 0, 0)) + A(0.75, 0.75, 0.75))
        k += 1
    for h, rad, n in ((0.03, 0.86, 40), (0.10, 0.70, 34), (0.18, 0.54, 28), (0.27, 0.38, 20), (0.35, 0.24, 12), (0.43, 0.10, 5)):
        for i in range(n):
            g = 2 * np.pi * i / n + rng.uniform(-0.12, 0.12)
            q = rad * rng.uniform(0.88, 1.06)
            seed(c + A(q * np.cos(g), q * 0.85 * np.sin(g), h + rng.uniform(-0.02, 0.02)))
    ball("Heap", c, 0.80, corn, n=30, sq=(1, 0.85, 0.50))
    fall = spline([out * 0.98 + A(0, 0, 0.98), out * 1.06 + A(0.06, -0.04, 0.80), out * 1.10 + A(0.18, -0.12, 0.55), c + A(-0.05, 0, 0.40)], 26)
    for p in fall:
        for _ in range(4):
            seed(p + rng.normal(0, 0.055, 3))
    for x, y in ((1.05, -0.35), (1.22, 0.10), (-0.85, -0.55), (0.35, -0.98), (1.35, -0.55), (-1.02, -0.22), (0.86, -0.80)):
        seed(c + A(x, y * 0.8, 0.04), 1.1)
