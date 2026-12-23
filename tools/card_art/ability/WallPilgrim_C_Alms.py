# -*- coding: utf-8 -*-
"""적선 — 끈을 푼 돈주머니와 쏟아져 나온 동전"""
from workshop import *


def build():
    look(el=20, az=0, side=0.68, fill=0.94)
    cl, br, dk, rd = mat("Cl", 0.52, 0.85, hd=True, sep=0.95, crease=False), brass("Br", 0.88, axis=(0.3, 0.2, 1), crease=False), black("Dk"), red()
    a = np.linspace(0, 2 * np.pi, 320, endpoint=False)[None]
    q = spline(np.array([(0.02, 0.0, 0), (0.70, 0.03, 0), (1.04, 0.36, 0), (1.08, 0.80, 0), (0.88, 1.28, 0), (0.52, 1.60, 0), (0.33, 1.76, 0), (0.36, 1.92, 0), (0.60, 2.16, 0), (0.74, 2.28, 0)]), 200)
    r, z = q[:, :1], q[:, 1:2]
    pl = np.interp(z, [0, 0.9, 1.35, 1.76, 2.28], [0, 0.01, 0.055, 0.16, 0.13])
    R = r * (1 + pl * np.cos(a * 11 + 0.6 * np.sin(a * 2)) + 0.05 * np.sin(a * 2 + 1) * (z < 1.5) + 0.04 * np.sin(a * 3 + z * 2) * (z < 1.6))
    Z = z + 0.05 * np.sin(a * 3 + 1) * np.clip(z - 1.8, 0, 1) * 2
    c = A(-0.42, 0.10, 0)
    M = rot((0, 1, 0), 5)
    V = np.stack([R * np.cos(a), R * np.sin(a) * 0.86, Z], -1) @ M.T + c
    V[..., 2] = np.maximum(V[..., 2], 0.005)
    grid("Bg", V, cl, cu=True, hd="v", solid=0.03)
    lathe("Ik", [(0.001, 1.95), (0.40, 1.95)], dk, n=40, at=c)
    # 졸라맨 끈과 늘어진 두 끝
    t = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    for zz in (1.72, 1.80):
        tube("Rp%g" % zz, np.stack([0.385 * np.cos(t), 0.335 * np.sin(t), 0 * t + zz], -1) @ M.T + c, 0.050, rd, closed=True, n=8)
    p = np.array([0.08, -0.36, 1.75]) @ M.T + c
    for i, pts in enumerate(([(0, 0, 0), (0.24, -0.20, -0.10), (0.46, -0.42, -0.52), (0.42, -0.58, -0.92)], [(0, 0, 0), (-0.22, -0.20, -0.06), (-0.44, -0.40, -0.40), (-0.36, -0.58, -0.72)])):
        L = spline([p + A(*v) for v in pts], 50)
        tube("Rt%d" % i, L, 0.042, red("Rt%d" % i), n=8)
        tassel("Ts%d" % i, L[-1] + A(0, 0, 0.02), 0.34, red("Tx%d" % i))
    ball("Kn", p + A(0, -0.03, 0), 0.105, red("Kn", hd=False, axis=(1, 0, 0)), 12)
    # 동전: 두 무더기와 선 것, 구르는 것
    def coin(nm, at, n, r=0.30, st=True):
        Q = toward(n, A(1, 0, 0) if abs(unit(n)[0]) < 0.9 else A(0, 1, 0))
        lathe(nm, [(0.001, -0.035), (r, -0.035), (r, 0.035), (r * 0.86, 0.040), (r * 0.82, 0.020), (0.001, 0.020)], br, n=60, at=at, R=Q, smooth=False)
        if st:
            flat_star(nm + "S", np.asarray(at, float) + Q @ A(0, 0, 0.03), r * 0.52, dk, Q, half=0.010)
    rng = np.random.default_rng(3)
    for k in range(4):
        coin("A%d" % k, (1.10 + 0.03 * rng.normal(), -0.35 + 0.03 * rng.normal(), 0.04 + 0.075 * k), (0, 0, 1), st=k == 3)
    for i, (x, y, zz, n) in enumerate(((0.62, -1.02, 0.045, (0, 0, 1)), (1.62, -0.78, 0.045, (0, 0, 1)), (1.05, -1.12, 0.10, (0.18, -0.12, 1)), (-0.15, -1.22, 0.045, (0, 0, 1)), (1.52, -0.12, 0.30, (-0.42, -0.86, 0.20)), (-1.10, -1.15, 0.045, (0, 0, 1)))):
        coin("C%d" % i, (x, y, zz), n)

    def draw(B):
        for q_, r_ in ((A(1.50, 0, 1.35), 34), (A(1.05, 0, 1.95), 26), (A(-1.75, 0, 1.75), 28)):
            pen_star(B, q_, r_, 7)
    room((1.85, 0, 1.3), (-1.95, 0, 1.7))
    return marks(draw)
