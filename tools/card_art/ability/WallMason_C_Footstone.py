# -*- coding: utf-8 -*-
"""밑돌 — 굵은 나무 기둥을 받쳐 든 주춧돌. 처음부터 밑에 있어 준 돌"""
from workshop import *


def build():
    look(el=17, az=-28, side=0.60, fill=0.96)
    m, dk = stone(tone=0.92), stone("Dk", 0.68)
    oak, end, rd = wood("Oak", 0.62, hd=True), wood("En", 0.94, axis=(1, 0.3, 0.3)), red()
    block("B0", (0, 0, 0.15), (2.5, 2.5, 0.30), dk, 3, margin=0.08)
    # 네모 받침이 둥근 주좌로 오므라드는 주춧돌
    def f(P):
        x, y, z = P.T
        s = np.maximum(np.abs(x), np.abs(y))
        q = np.hypot(x, y)
        t = sstep(0.30, 0.62, z)
        d = np.maximum((s - 0.95) * (1 - t) + (q - 0.86) * t, np.abs(z - 0.40) - 0.40)
        return np.minimum(d, np.maximum(q - 0.92, np.abs(z - 0.68) - 0.07))
    sdf("Bs", f, A(-1.1, -1.1, -0.05), A(1.1, 1.1, 0.9), 0.015, m, disp=lambda V: scoops(V, 0.20, 0.028, 5) + 0.010 * fbm3(V, 5, 2, 3), at=(0, 0, 0.30))
    # 기둥: 결과 마른 틈, 위는 도끼로 끊은 나이테
    a = np.linspace(0, 2 * np.pi, 400, endpoint=False)[None]
    z = np.linspace(0, 2.05, 120)[:, None]
    g = np.stack([np.cos(a) * 5 + 0 * z, np.sin(a) * 5 + 0 * z, 0.35 * z + 0 * a], -1)
    split = np.exp(-(((a - np.radians(262) - 0.05 * noise3(g * 0.4 + z[..., None] * 2, 1, 3)) / 0.022) ** 2)) * sstep(0.35, 0.8, z)
    r = 0.68 - 0.02 * z - 0.030 * np.abs(noise3(g, 1.3, 4)) - 0.09 * split
    o = A(0, 0, 1.10)
    grid("Ps", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) + o, oak, cu=True, hd="v")
    q = np.linspace(0.001, 1, 60)[:, None]
    grid("Tp", np.stack([r[-1:] * q * np.cos(a), r[-1:] * q * np.sin(a), 2.05 + 0.013 * np.sin(q * 46 + np.sin(a * 2)) + 0 * a], -1) + o, end, cu=True, hd="u")
    for z0 in (0.95, 1.05, 1.15):                  # 붉은 새끼줄
        t = np.linspace(0, 2 * np.pi, 160)
        rope("Rp%g" % z0, np.stack([0.715 * np.cos(t), 0.715 * np.sin(t), 0 * t + z0], -1) + o, 0.062, rd)
    for i, (x, y) in enumerate(((-1.45, -0.55), (1.35, -0.95), (0.35, -1.55))):
        for s in (-1, 0, 1):
            tube("Gs%d%d" % (i, s), spline([(x + 0.03 * s, y, 0), (x + 0.07 * s, y, 0.16), (x + 0.16 * s, y, 0.28)], 14), np.linspace(0.026, 0.004, 14), black("Gs%d%d" % (i, s)), n=5)
