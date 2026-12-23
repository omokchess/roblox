# -*- coding: utf-8 -*-
"""녹슨 못 — 굽고 녹슨 못이 삐죽삐죽 담긴 찌그러진 깡통. 함부로 건드리면 옮는다"""
from workshop import *


def build():
    look(el=17, az=0, side=0.62, fill=0.95)
    tin, dk = mat("Tn", 0.80, 0.35, 0.5, axis=(0, 0, 1), sep=0.95, crease=False), black("Dk")
    ns = [mat("Nl%d" % i, t, 0.7, 0.3, axis=(1, 0.4, 0.2), sep=0.75) for i, t in enumerate((0.40, 0.24, 0.56))]
    a = np.linspace(0, 2 * np.pi, 300, endpoint=False)[None]
    z = np.linspace(0, 1.72, 160)[:, None]
    dent = 0.17 * np.exp(-(((a - np.radians(292)) / 0.42) ** 2) - ((z - 0.98) / 0.34) ** 2) + 0.08 * np.exp(-(((a - np.radians(236)) / 0.30) ** 2) - ((z - 0.42) / 0.20) ** 2)
    rib = 0.022 * np.cos(z / 1.72 * 2 * np.pi * 9) * (np.abs(z - 0.86) < 0.62)
    r = 0.90 + rib - dent
    grid("Cn", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1), tin, cu=True, hd="u")
    for zz in (0.03, 1.71):
        hoop("Rm%g" % zz, (0, 0, zz), FLAT, 0.915, 0.045, tin, 120)
    lathe("In", [(0.001, 1.38), (0.88, 1.38), (0.86, 1.70)], dk, n=80)
    # 반쯤 젖혀진 뚜껑
    M = rot((1, 0, 0), -66)
    L = lambda V: np.asarray(V, float) @ M.T + A(0, 0.88, 1.74)
    lathe("Ld", [(0.001, 0.02), (0.72, 0.02), (0.74, 0.05), (0.84, 0.05), (0.88, 0.0), (0.84, -0.02), (0.001, -0.02)], tin, n=120, at=L([(0, 0.88, 0)])[0], R=M)
    # 못들
    spec = ((-0.52, -0.20, -0.50, -0.20, 1.55, 0.05, 0), (-0.22, -0.35, -0.16, -0.30, 1.75, 0.22, 1), (0.10, -0.30, 0.10, -0.28, 1.45, -0.18, 2), (0.42, -0.25, 0.46, -0.22, 1.70, 0.10, 0), (0.62, 0.05, 0.78, -0.08, 1.45, -0.12, 1),
            (-0.05, 0.10, -0.06, -0.05, 2.00, 0.10, 1), (0.28, 0.12, 0.26, 0.0, 1.90, -0.20, 0), (-0.40, 0.15, -0.34, 0.0, 1.85, -0.12, 2), (-0.68, 0.02, -0.80, -0.08, 1.35, 0.15, 1))
    for i, (x, y, dx, dy, ln, ck, k) in enumerate(spec):
        small_nail("N%d" % i, (x * 0.7, y * 0.7, 0.95), (dx, dy, 1), ln, ns[k], r=0.058, crook=ck)
    # 바닥에 떨어진 못과 붉은 끈 표
    small_nail("G0", (-1.45, -0.75, 0.05), (0.95, -0.25, 0.03), 0.95, ns[0], r=0.055, crook=0.10, side=(0, 1, 0))
    small_nail("G1", (0.75, -1.15, 0.05), (0.90, 0.35, 0.03), 0.85, ns[1], r=0.055, crook=-0.10, side=(0, 1, 0))
    t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    for q in (1.46, 1.54):
        tube("St%g" % q, np.stack([0.935 * np.cos(t), 0.935 * np.sin(t), 0 * t + q], -1), 0.036, red("St%g" % q), closed=True, n=8)

    def over(O):                                   # 녹 얼룩
        rng = np.random.default_rng(9)
        for _ in range(90):
            g = np.radians(rng.uniform(200, 340))
            zz = 0.25 + 1.0 * rng.uniform() ** 1.6
            p = A(0.90 * np.cos(g), 0.90 * np.sin(g), zz)
            pen(O, [p, p + A(0.02, 0, 0.012)], (rng.uniform(4, 9),) * 2, 4)
    f = marks(lambda B: None, None)
    O = np.zeros((1080, 1434))
    over(O)
    f["black"] = np.maximum(f["black"], O * (f["ob"] == __import__("bpy").data.objects["Cn"].pass_index))
    return f
