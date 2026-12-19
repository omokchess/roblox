# -*- coding: utf-8 -*-
"""도발 — 활짝 편 쥘부채(살 열다섯, 접은 종이, 두른 먹띠, 붉은 술)"""
import numpy as np
from bloom import A
from lib import OPT, ball, grid, grid_faces, lathe, mat, mesh, noise3, rot, spline, tube

N, R0, R1 = 15, 1.42, 3.55


def build():
    OPT.update(el=6, az=0, lens=85, sep=11, ground=False, fill=0.95, gamma=1.0, sky=0.7, amb=0.5, zj=0.03, crease=0.07)
    paper = mat("Paper", 0.95, 0.8, hd=True, sep=0.95)
    wash = mat("Wash", 0.13, 0.9, hd=True, sep=0.9)
    rib = mat("Rib", 0.62, 0.4, hd=True, sep=0.75)
    guard = mat("Guard", 0.16, 0.25, 0.5, hd=True, sep=0.8)
    pin = mat("Pin", 0.8, 0.3, 0.8, hd=True, sep=0.7)
    cord = mat("Cord", 0.35, 0.7, hd=True, red=True, sep=0.75)
    T = rot((0, 1, 0), 8) @ rot((1, 0, 0), 4)
    a0, a1 = 14.0, 166.0

    def pos(th, r, y):
        return np.stack([r * np.cos(th), y, r * np.sin(th)], -1) @ T.T

    # 종이: 살마다 산·골이 번갈아 접힌다. 바깥 끝으로 갈수록 골이 깊다
    nf, per, nr = N - 1, 36, 320
    u = np.linspace(0, nf, nf * per + 1)[None]
    r = np.linspace(R0, R1, nr)[:, None]
    tri = np.abs((u % 1) - 0.5) * 2
    th = np.radians(a0 + (a1 - a0) * u / nf)
    q = (r - R0) / (R1 - R0)
    y = -(0.13 + 0.17 * q) * tri + 0.03 * noise3(np.stack([u * 0.6 + 0 * r, r * 1.2 + 0 * u, 0 * u * r], -1), 1, 3)
    rr = r * (1 - 0.012 * tri * q)
    P = pos(th + 0 * r, rr + 0 * u, y)
    # 먹띠: 안쪽 넓은 띠, 그 위 가는 줄, 바깥 가장자리 띠 (같은 종이에 다른 먹)
    qq = q + 0 * th
    dark = ((qq > 0.07) & (qq < 0.36)) | ((qq > 0.41) & (qq < 0.435)) | ((qq > 0.90) & (qq < 0.965))
    ob = mesh("Paper", P, grid_faces(nr, nf * per + 1), paper, hd=np.gradient(P, axis=0), smooth=False)
    ob.data.materials.append(wash)
    F = grid_faces(nr, nf * per + 1)
    ob.data.polygons.foreach_set("material_index", (dark.ravel()[F].sum(1) >= 3).astype(np.int32))

    # 살: 사북에서 종이 속으로. 납작하고 사북 쪽이 좁다(끝 두 개는 굵은 겉대)
    for k in range(N):
        w = np.radians(a0 + (a1 - a0) * k / (N - 1))
        edge = k in (0, N - 1)
        s = np.linspace(-0.34, R1 + 0.03 if edge else R0 + 0.12, 60)
        hw = np.interp(s, [-0.34, -0.26, 0.0, 0.5, 1.2, 1.5, R1], [0.03, 0.11, 0.135, 0.085, 0.115, 0.11, 0.10])
        hw = hw * (1.45 if edge else 1.0)
        th_ = 0.05 if edge else 0.016
        y0 = -0.03 * (k - N / 2) - 0.02 + (-0.16 if k == N - 1 else 0.14 if k == 0 else 0)
        d, c = A(np.cos(w), 0, np.sin(w)), A(-np.sin(w), 0, np.cos(w))
        ring = [(-1, -0.6), (-0.8, -1), (0.8, -1), (1, -0.6), (1, 1), (-1, 1)]
        G = np.array([[d * a + c * hw_ * i + A(0, y0 + th_ * j, 0) for i, j in ring] for a, hw_ in zip(s, hw)]) @ T.T
        grid("Rib%d" % k, G, guard if edge else rib, cu=True, hd="v", smooth=False)
    # 사북(못머리)과 고리
    front = A(0, -0.42, 0)
    Rx = rot((1, 0, 0), 90)
    lathe("Pin", [(0.17, 0.0), (0.17, 0.05), (0.13, 0.10), (0.05, 0.13), (0.001, 0.135)], pin, at=T @ front, R=T @ Rx, n=40)
    # 술: 매듭 → 굵은 술 머리 → 실 여러 가닥
    base = T @ A(0, -0.42, -0.30)
    s1 = spline([T @ A(0, -0.50, -0.05), base + A(-0.10, 0, -0.10), base + A(0.02, 0, -0.42)], 40)
    s2 = spline([T @ A(0, -0.50, -0.05), base + A(0.12, 0, -0.14), base + A(0.02, 0, -0.42)], 40)
    tube("C1", s1, 0.034, cord, n=10)
    tube("C2", s2, 0.034, cord, n=10)
    kn = base + A(0.02, 0, -0.48)
    ball("Knot", kn, 0.105, cord, 20, sq=(1.1, 1, 0.9))
    tube("Neck", np.array([kn + A(0, 0, -0.08), kn + A(0.01, 0, -0.20), kn + A(0.02, 0, -0.30)]), [0.075, 0.10, 0.085], cord, n=20)
    for k in range(11):
        x = (k - 5) / 5
        e = kn + A(0.05 + 0.23 * x + 0.02 * np.sin(k * 2.1), -0.05 * np.cos(x * 1.5), -0.88 - 0.05 * np.cos(k * 1.7))
        tube("Th%d" % k, spline([kn + A(0.02 + 0.05 * x, -0.03, -0.27), kn + A(0.03 + 0.15 * x, -0.06, -0.52), e], 24), [0.030] * 20 + [0.028, 0.024, 0.018, 0.01], cord, n=8)
