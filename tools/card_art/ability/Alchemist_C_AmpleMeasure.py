# -*- coding: utf-8 -*-
"""넉넉한 계량 — 놋쇠 천칭, 왼 접시에 말린 열매가 테 밖으로 넘치게 수북이 쌓여 몇 알은 굴러떨어지고 저울대가 그쪽으로 기울었다(오른 접시엔 추 둘).
수치만 오르는 카드의 본: '상한이 오른다' = 그 자원을 담는 그릇이 넘치도록 찼다."""
import numpy as np
from bloom import sheet
from lib import OPT, ball, mat, tube
from props import A, brass, shaft, unit

TILT = np.radians(11)            # 왼쪽이 내려간 저울대
PIV = A(0, 0, 2.30)
HALF, DROP = 1.28, 1.12          # 저울대 반길이, 접시가 매달린 깊이


def pan(name, c, m, k=1.42):
    """얕은 접시: 말린 테, 바닥 가운데 볼록"""
    shaft(name, [(r * k, z * k) for r, z in [(0.001, -0.135), (0.20, -0.13), (0.36, -0.10), (0.45, -0.04), (0.49, 0.02), (0.505, 0.035), (0.49, 0.045), (0.47, 0.02), (0.42, -0.03),
                 (0.33, -0.075), (0.18, -0.10), (0.001, -0.105)]], m, at=c, n=96, smooth=140)


def build():
    OPT.update(el=12, az=-14, lens=75, sep=11.5, fill=0.73, gamma=1.1, sky=0.9, amb=0.45, zj=0.02, crease=0.12)
    br = brass("Brass", 0.62, hd=True)
    dark = brass("BrassDark", 0.45, axis=(0.2, 0.3, 1), sep=0.85)
    berry = mat("Berry", 0.72, 0.55, axis=(0.4, 0.2, 1), sep=0.9)
    seedk = mat("Fill", 0.04, 1.0, axis=(0, 0, 1))
    leaf = mat("Leaf", 0.55, 0.7, hd=True, sep=0.9, crease=False)
    cord = mat("Cord", 0.30, 0.6, 0.5, axis=(0, 0, 1), sep=0.8, line=0.7)

    # 받침·기둥·꼭지
    shaft("Foot", [(0.001, 0.0), (0.62, 0.0), (0.64, 0.05), (0.58, 0.10), (0.40, 0.14), (0.30, 0.22), (0.20, 0.26), (0.001, 0.26)], dark, n=96, smooth=120)
    shaft("Column", [(0.001, 0.24), (0.15, 0.24), (0.11, 0.34), (0.13, 0.40), (0.075, 0.55), (0.065, 1.9), (0.10, 2.05), (0.07, 2.12), (0.085, 2.30), (0.001, 2.34)],
          br, n=64, smooth=160)
    shaft("Finial", [(0.001, 2.52), (0.07, 2.56), (0.08, 2.62), (0.03, 2.72), (0.001, 2.80)], br, n=48, smooth=40)
    ball("Pivot", PIV, 0.10, dark, 20, sq=(1, 0.8, 1))
    # 저울대: 가운데가 굵고 끝으로 가늘어지며, 끝마다 고리
    ax = A(np.cos(TILT), 0, np.sin(TILT))
    s = np.linspace(-1, 1, 60)
    tube("Beam", PIV + np.outer(s * HALF, ax), 0.065 - 0.03 * np.abs(s) ** 1.5, br, n=16, flat=0.65)
    up = A(-np.sin(TILT), 0, np.cos(TILT))
    tube("Needle", [PIV, PIV + up * 0.25, PIV + up * 0.48], [0.035, 0.022, 0.004], dark, n=10)
    ends = [PIV - ax * HALF, PIV + ax * HALF]
    pans = []
    for k, e in enumerate(ends):
        q = np.linspace(0, 2 * np.pi, 40)
        tube("Eye%d" % k, e + np.stack([0.06 * np.cos(q), 0 * q, -0.08 + 0.06 * np.sin(q)], -1), 0.018, br, n=8, closed=True)
        c = e - A(0, 0, DROP)
        pans.append(c)
        pan("Pan%d" % k, c, br)
        for j in range(3):                                                    # 세 가닥 줄
            a = np.radians(90 + 120 * j)
            tube("Cd%d_%d" % (k, j), [e - A(0, 0, 0.14), c + A(0.68 * np.cos(a), 0.68 * np.sin(a), 0.05)], 0.013, cord, n=6)

    # 왼 접시: 열매를 층층이 고깔로 쌓고(겉에 보이는 것만), 잎 셋을 꽂고, 넘친 몇 알은 탁자에
    c = pans[0]
    rng = np.random.default_rng(4)
    ball("Fill", c + A(0, 0, 0.0), 0.50, seedk, 24, sq=(1, 1, 1.0))
    k = 0
    for z, r, n in ((0.08, 0.60, 13), (0.24, 0.50, 11), (0.40, 0.37, 8), (0.54, 0.21, 5), (0.66, 0.0, 1)):
        for i in range(n):
            a = 2 * np.pi * (i + 0.5 * (k % 2)) / n + rng.uniform(-0.1, 0.1)
            ball("B%d_%d" % (n, i), c + A(r * np.cos(a), r * np.sin(a), z + rng.uniform(-0.02, 0.03)), 0.135 * rng.uniform(0.9, 1.1), berry, 20, noise=0.12, seed=n * 20 + i)
        k += 1
    for k, (h, l) in enumerate(((A(-0.80, -0.25, 0.75), 0.62), (A(0.75, -0.3, 0.75), 0.55), (A(-0.15, 0.1, 1.0), 0.52))):
        h = unit(h)
        b = c + A(0, 0, 0.42) + h * 0.12
        sheet("L%d" % k, [b, b + h * l * 0.5 + A(0, 0, 0.05), b + h * l], A(0.1, -1, 0.35), [0.03, 0.12, 0.16, 0.11, 0.01], leaf, cup=0.25, vein=35, ridge=0.012, seed=k, ns=70, nt=31, solid=0.012)
    for k, (x, y) in enumerate(((-1.62, -0.30), (-1.22, -0.55), (-0.90, -0.15))):
        ball("Fall%d" % k, (x, y, 0.12), 0.13, berry, 20, noise=0.12, seed=k + 90)
    # 오른 접시: 놋쇠 추 둘
    c = pans[1]
    for k, (x, y, r, h) in enumerate(((-0.18, 0.08, 0.25, 0.42), (0.28, -0.12, 0.17, 0.28))):
        shaft("W%d" % k, [(0.001, 0), (r, 0), (r + 0.01, 0.02), (r + 0.01, h - 0.03), (r - 0.02, h), (r * 0.45, h + 0.01), (r * 0.4, h + 0.06), (r * 0.55, h + 0.09),
                          (r * 0.3, h + 0.13), (0.001, h + 0.13)], br, at=c + A(x, y, -0.14), smooth=60)
