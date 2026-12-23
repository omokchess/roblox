# -*- coding: utf-8 -*-
"""채집 — 뿌리째 캔 풀과 버섯이 담긴 손바구니"""
import numpy as np
from bloom import flower, sheet
from lib import ball, lathe, mat, spline, tube, unit
from props import A, bow, look, red, rope


def build():
    look(el=17, side=0.70, fill=0.94)
    wk = mat("Wicker", 0.60, 0.8, hd=True, sep=0.7)
    ws = mat("Stake", 0.44, 0.8, hd=True, sep=0.7)
    lf = mat("Leaf", 0.34, 0.6, hd=True, sep=0.85, crease=False)
    lt = mat("Leaf2", 0.66, 0.6, hd=True, sep=0.9, crease=False)
    rt = mat("Root", 0.86, 0.8, axis=(1, 0, 0.3), sep=0.85, crease=False)
    pt = mat("Pet", 0.98, 0.8, hd=True, sep=1.05, crease=False)
    # 배 모양 바구니(타원)
    kx, ky = 1.62, 0.95
    f = lambda z: np.interp(z, [0, 0.12, 0.5, 0.92], [0.62, 0.74, 0.94, 1.0])
    n = 30
    a = np.linspace(0, 2 * np.pi, 600, endpoint=False)
    for i, z in enumerate(np.arange(0.05, 0.90, 0.092)):
        k = f(z) + 0.028 * np.sin(a * n / 2 + np.pi * (i % 2))
        tube("Wv%d" % i, np.stack([kx * k * np.cos(a), ky * k * np.sin(a), 0 * a + z], -1), 0.050, wk, closed=True, n=8)
    for i in range(n):
        w = 2 * np.pi * (i + 0.5) / n
        z = np.linspace(0.04, 0.94, 14)
        tube("Sk%d" % i, np.stack([kx * f(z) * np.cos(w), ky * f(z) * np.sin(w), z], -1), 0.034, ws, n=8)
    q = np.stack([kx * 1.01 * np.cos(a), ky * 1.01 * np.sin(a), 0 * a + 0.96], -1)
    rope("Rm", np.vstack([q, q[:2]]), 0.080, wk)
    lathe("In", [(0.001, 0.70), (0.92, 0.72)], mat("In", 0.03, 1.0, crease=False), n=60).scale = (kx, ky, 1)
    # 손잡이: 가운데를 가로지르는 굽은 테, 붉은 끈
    t = np.linspace(0, np.pi, 80)
    H = np.stack([0.10 * np.sin(t), -ky * 1.02 * np.cos(t), 0.80 + 1.95 * np.sin(t) ** 0.75], -1)
    H = np.stack([1.62 * np.cos(t), 0.0 * t, 0.86 + 1.75 * np.sin(t) ** 0.8], -1)
    tube("Hd", H, 0.085, wk, n=14, hd="u")
    s = np.linspace(0.40, 0.60, 160)
    a2 = s * 2 * np.pi * 34
    c = np.stack([np.interp(s, np.linspace(0, 1, 80), H[:, k]) for k in range(3)], -1)
    tube("Wr", c + 0.095 * np.stack([0 * s, np.cos(a2), np.sin(a2)], -1), 0.040, red("Wr"), n=8)
    # 왼쪽: 뿌리 굵은 약초(당근꼴 뿌리가 바구니 밖으로)
    for i, (x, y, dx, L, r) in enumerate(((-1.05, -0.45, -0.62, 1.0, 0.17), (-0.72, -0.62, -0.42, 0.95, 0.14))):
        d = unit(A(dx, -0.45, -0.18))
        p = A(x, y, 1.10 + 0.04 * i)
        u = np.linspace(0, 1, 40)
        tube("Rt%d" % i, p + np.outer(u * L, d) + np.stack([0 * u, 0 * u, -0.18 * u ** 2], -1), r * np.interp(u, [0, 0.08, 0.5, 1], [0.6, 1.0, 0.55, 0.03]) * (1 + 0.05 * np.sin(u * 60)), rt, n=18)
        for j in range(4):
            e = unit(-d + A(0.12 * (j - 1.5), 0.10 * (j - 1), 0.55))
            sheet("Rl%d%d" % (i, j), [p, p + e * 0.45 + A(0, 0, 0.12), p + e * 0.95 + A(0, 0, 0.12)], (0, -0.8, 0.6), [0.03, 0.14, 0.12, 0.01], lf if j % 2 else lt, vein=38, ridge=0.012, saw=0.18, nsaw=8, seed=i * 5 + j, ns=50)
    # 가운데 뒤: 잎 무성한 풀과 흰 꽃 셋
    for i, (x, L, e) in enumerate(((-0.40, 1.15, -0.22), (0.0, 1.40, 0.05), (0.38, 1.10, 0.28), (0.72, 0.85, 0.50))):
        c = spline([A(x, 0.1, 0.8), A(x + e * 0.3, 0.05, 0.8 + L * 0.5), A(x + e, 0.0, 0.8 + L)], 40)
        tube("Sm%d" % i, c, 0.028, lf, n=8)
        for j in range(4):
            p = c[10 + j * 7]
            for s_ in (-1, 1):
                sheet("Sl%d%d%d" % (i, j, s_), [p, p + A(s_ * 0.17, -0.05, 0.12), p + A(s_ * 0.36, -0.05, 0.10)], (0, -1, 0.5), [0.01, 0.075, 0.06, 0.004], lt if (i + j) % 2 else lf, vein=35, ridge=0.01, ns=26, nt=13)
        if i < 3:
            flower("Sf%d" % i, c[-1], unit(A(e * 0.4, -0.8, 0.6)), 6, [(0.03, 0), (0.14, 0.03), (0.27, 0.02)], [0.03, 0.085, 0.08, 0.02], pt, jit=0.4, seed=i, ns=22, nt=11)
            ball("Sc%d" % i, c[-1] + A(0, -0.04, 0.03), 0.065, mat("Sc%d" % i, 0.15, 0.9, sep=0.7), 12)
    # 오른쪽: 버섯 둘
    for i, (x, y, z, r, tl) in enumerate(((0.92, -0.42, 1.12, 0.34, 0.35), (1.30, -0.22, 1.05, 0.25, 0.6))):
        u = unit(A(tl, -0.35, 0.8))
        from props import basis
        tube("Ms%d" % i, np.linspace(A(x, y, z) - u * 0.25, A(x, y, z) + u * 0.22, 8), 0.085, pt, n=14)
        lathe("Mc%d" % i, spline([(0.03, -0.02, 0), (r * 0.95, -0.03, 0), (r, 0.06, 0), (r * 0.7, 0.24, 0), (0.001, 0.32, 0)], 30)[:, :2], mat("Mc%d" % i, 0.42, 0.5, axis=u, sep=0.85, crease=False), n=60, at=A(x, y, z) + u * 0.2, R=basis(u, A(1, 0, 0)))
