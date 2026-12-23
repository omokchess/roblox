# -*- coding: utf-8 -*-
"""못 갈기 — 나무 받침에 누인 쇠줄과 그 위에 엇갈려 갈던 순례자의 못(게임 비율 그대로)"""
from workshop import *


def build():
    look(el=48, az=0, side=0.71, fill=0.94)
    oak, st, hn = wood("Oak", 0.72, axis=(0.1, 1, 0.2)), mat("St", 0.62, 0.4, 0.5, axis=(1, 0.4, 0), sep=0.95, crease=False), wood("Hn", 0.42, hd=True)
    G = rot((0, 0, 1), -24)
    board("Bk", (2.9, 1.15, 0.34), oak, G, at=(0.05, 0, 0.17), seed=3, grain=0.02)
    # 쇠줄: 그물눈이 새겨진 납작한 쇠, 슴베와 붉은 테 자루
    M = rot((0, 0, 1), -24)
    o = A(-0.10, 0.02, 0.41)
    q = lambda x, y, z=0.0: o + M @ A(x, y, z)
    cutout("Fl", [(-1.55, -0.20), (1.15, -0.25), (1.30, -0.09), (1.46, -0.05), (1.46, 0.05), (1.30, 0.09), (1.15, 0.25), (-1.55, 0.20)], 0.065, st, M, o, r=0.02, vox=0.014)
    X = toward(M @ A(1, 0, 0), A(0, 0, 1))
    shaft("Hd", [(0.001, 0), (0.11, 0.0), (0.12, 0.12), (0.10, 0.18), (0.15, 0.45), (0.155, 0.70), (0.11, 0.95), (0.001, 1.0)], hn, at=q(1.42, 0), R=X, n=30)
    lathe("Hf", [(0.10, 0.0), (0.135, 0.01), (0.135, 0.13), (0.11, 0.14)], brass("Hf"), n=30, at=q(1.42, 0), R=X)
    # 못: 줄 위를 가로질러 끝을 갈고 있다
    d = unit(A(0.80, 0.52, 0.05))                  # 머리 → 끝
    R = aim(d, A(0.1, 0, 1))
    true_nail(R, A(-0.30, -0.12, 0.68) - R @ A(0, 0, 1.75))
    rng = np.random.default_rng(2)
    for i in range(26):                            # 쇳밥
        x, y = rng.normal(0.35, 0.45), rng.normal(-0.95, 0.16)
        u = rng.uniform(0, np.pi)
        v = A(np.cos(u), np.sin(u), 0) * 0.045
        tube("Sv%d" % i, np.array([A(x, y, 0.02) - v, A(x, y, 0.02) + v]), 0.013, black("Sv") if i == 0 else __import__("bpy").data.materials["Sv"], n=4)

    def over(O):
        for i in range(34):                        # 줄의 그물눈
            x = -1.50 + 0.078 * i
            for s in (-1, 1):
                a, b = q(x, -0.19 * s, 0.07), q(x + 0.12, 0.19 * s, 0.07)
                pen(O, [a, b], (3, 3), 6)
    f = marks(lambda B: None, None)
    O = np.zeros((1080, 1434))
    over(O)
    f["black"] = np.maximum(f["black"], O * (f["ob"] == __import__("bpy").data.objects["Fl"].pass_index))
    B = np.zeros((1080, 1434))
    p = A(-0.30, -0.12, 0.68) + d * 1.12
    for g in (35, 62, 90, 118):
        u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
        pen(B, [p + u * 0.16, p + u * 0.46], (10, 1), 8)
    f["black"] = np.maximum(f["black"], B * back(f))
    return f
