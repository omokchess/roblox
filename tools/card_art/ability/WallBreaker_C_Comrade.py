# -*- coding: utf-8 -*-
"""병 주고 약 주기 — 나무망치 옆에 바로 놓인 붕대 두루마리와 약연고 통"""
from workshop import *


def build():
    look(el=17, az=-12, side=0.64, fill=0.94)
    hd, hn = wood("Hd", 0.34, axis=(1, 0.2, 0.2)), wood("Hn", 0.68, hd=True)
    ga = mat("Gz", 0.97, 0.95, hd=True, sep=1.05, crease=False)
    tn, tn2 = mat("Tin", 0.60, 0.3, 0.6, axis=(0, 0, 1), sep=0.9), mat("Balm", 0.95, 0.4, axis=(0, 0, 1), sep=1.2)
    # 머리를 바닥에 대고 세운 망치
    mallet("Mt", A(0.62, 0.55, 2.38), A(-0.30, 0.0, -1.0), A(1.0, 0, -0.30), hd, hn, k=1.18, L=1.62, r=0.36, w=1.10, band=iron("Bd", 0.6, axis=(0, 0, 1)))
    # 붕대 두루마리: 세워 놓고 한 자락 풀었다
    c = A(0.72, -0.62, 0)
    t = np.linspace(0, 1, 500)
    g = -2 * np.pi * 6.2 * t + np.radians(250)
    r = 0.12 + 0.36 * t
    P = np.stack([c[0] + r * np.cos(g), c[1] + r * np.sin(g)], -1)
    k = np.linspace(0, 1, 90)[1:, None]
    T = unit(P[-1] - P[-4])
    tail = P[-1] + T * 0.0 + np.c_[np.interp(k[:, 0], [0, 0.3, 1], [0, -0.42, -1.55]), np.interp(k[:, 0], [0, 0.3, 1], [0, -0.16, -0.30])] * 1.0 + np.c_[0 * k, 0.05 * np.sin(k * 9)]
    Q = np.vstack([P, tail])
    z = np.array([0.03, 0.30, 0.62])
    G = np.stack([np.repeat(Q[:, :1], 3, 1), np.repeat(Q[:, 1:], 3, 1), np.repeat(z[None], len(Q), 0)], -1)
    s = np.clip((np.arange(len(Q)) - 500) / 88, 0, 1)
    G[..., 1] -= (s[:, None] ** 0.7) * np.array([0.42, 0.20, -0.02])[None] * 1.0      # 풀린 자락은 눕는다
    G[..., 2] = np.where(s[:, None] > 0, G[..., 2] * (1 - 0.86 * s[:, None] ** 0.6) + 0.03, G[..., 2])
    grid("Gz", G, ga, hd="v", solid=0.022)
    # 연고 통: 뚜껑을 열어 기대 놓았다
    o = A(-0.72, -1.05, 0)
    lathe("Tn", [(0.001, 0), (0.42, 0), (0.44, 0.03), (0.44, 0.27), (0.41, 0.30), (0.38, 0.28), (0.38, 0.24)], tn, n=80, at=o)
    lathe("Bm", [(0.38, 0.22), (0.25, 0.26), (0.12, 0.24), (0.001, 0.29)], tn2, n=60, at=o)
    lathe("Tb", [(0.44, 0.08), (0.462, 0.09), (0.462, 0.20), (0.44, 0.21)], red("Tb"), n=80, at=o)
    R = toward(unit(A(-0.35, -0.80, 0.42)), A(1, 0, 0))
    l = A(-1.32, -0.72, 0.44)
    lathe("Ld", [(0.001, 0.05), (0.40, 0.05), (0.46, 0.03), (0.47, -0.08), (0.44, -0.08), (0.43, 0.0), (0.001, 0.0)], tn, n=80, at=l, R=R)
    lf = mat("Leaf", 0.16, 0.7, hd=True, sep=0.8, line=0.6)          # 뚜껑의 약초 잎 무늬
    for k, g in enumerate((90,)):
        t = np.linspace(0, 1, 16)
        w = 0.135 * np.sin(np.pi * t) ** 0.8
        p = np.vstack([np.stack([0.44 * t, w], -1), np.stack([0.44 * t, -w], -1)[::-1][1:-1]])
        cutout("Lf%d" % k, p, 0.012, lf, R @ rot((0, 0, 1), g - 90 + 90), l + R @ A(0, -0.16, 0.06), r=0.004, vox=0.010)
    tube("Ls", np.array([l + R @ A(0, -0.28, 0.065), l + R @ A(0, 0.0, 0.065)]), 0.018, lf, n=6)
