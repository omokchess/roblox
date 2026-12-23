# -*- coding: utf-8 -*-
"""완성된 벽 — 네 탑과 성벽이 빠짐없이 둘러선 작은 성. 한 곳도 비지 않은 벽"""
from workshop import *


def build():
    look(el=27, az=-30, side=0.70, fill=0.95)
    st, rf = stone(tone=0.92), mat("Rf", 0.26, 0.6, hd=True, sep=0.85, crease=False)
    ink, rd = black("In"), red(hd=False, axis=(1, 0, 0))
    S, r, h, ht = 1.32, 0.40, 1.02, 1.55

    def f(P):
        x, y, z = P.T
        d = np.full(len(P), 9.0)
        for s in (-1, 1):
            for a, b in ((x, y), (y, x)):                                         # 네 성벽과 성가퀴
                q = np.stack([a, b - s * S, z], -1)
                w = box(q, A(S, 0.17, h / 2), 0.01, at=(0, 0, h / 2))
                m = np.maximum(np.abs((a / 0.33 + 0.5) % 1 - 0.5) * 0.33 - 0.095, box(q, A(S, 0.17, 0.12), 0.0, at=(0, 0, h + 0.09)))
                d = np.minimum(d, np.minimum(w, m))
            for t in (-1, 1):                                                     # 네 둥근 탑
                q = np.hypot(x - s * S, y - t * S)
                e = np.maximum(np.maximum(q - r - 0.05 * (z > ht - 0.22) - 0.06 * np.clip(0.25 - z, 0, 1), z - ht), -z)
                d = np.minimum(d, e)
        g = np.hypot(x, np.maximum(z - 0.45, 0)) - 0.27                           # 성문
        gate = box(P, A(0.42, 0.26, 0.66), 0.01, at=(0, -S, 0.66))
        d = np.minimum(d, gate)
        return np.maximum(d, -np.maximum(g, np.abs(y + S + 0.2) - 0.14))
    sdf("Cs", f, A(-1.9, -1.9, 0), A(1.9, 1.9, 1.7), 0.016, st, disp=masonry(0.17, 0.34, 0.016, 0.014))
    for s in (-1, 1):
        for t in (-1, 1):
            o = A(s * S, t * S, ht)
            a = np.linspace(0, 2 * np.pi, 100, endpoint=False)
            z = np.linspace(0, 1, 30)[:, None]
            k = (0.56 * (1 - z) ** 1.08 + 0.004) * (1 + 0.025 * np.cos(a * 14))
            grid("Rf%d%d" % (s, t), np.stack([k * np.cos(a), k * np.sin(a), 0.98 * z + 0 * a - 0.02], -1) + o, rf, cu=True, hd="v")
            ball("Tp%d%d" % (s, t), o + A(0, 0, 1.0), 0.055, brass("Tp%d%d" % (s, t)), 10)
            if t < 0:
                p = o + A(0, -r - 0.012, -0.55)
                cutout("Sl%d%d" % (s, t), np.vstack([[(-0.05, -0.16), (0.05, -0.16)], oval((0, 0.12), 0.05, 0.07, 8, 0, 180)]), 0.02, ink, STAND, p, r=0.004, vox=0.01)
    p = np.vstack([[(-0.26, 0.02), (0.26, 0.02)], oval((0, 0.45), 0.26, 0.26, 20, 0, 180)])
    cutout("Dr", p, 0.02, rd, STAND, (0, -S - 0.08, 0), r=0.005, vox=0.012)
    cutout("Yd", [(-S, -S), (S, -S), (S, S), (-S, S)], 0.02, stone("Yd", 0.42), FLAT, (0, 0, 0.03))
    # 안뜰의 본채
    board("Kp", (0.95, 0.80, 1.35), st, at=(0.10, 0.25, 0.68), grain=0)
    k = 1.36
    for s in (-1, 1):
        mesh("Kr%d" % s, [(-0.45, 0.25, k + 0.55), (0.65, 0.25, k + 0.55), (0.65, 0.25 + s * 0.50, k - 0.05), (-0.45, 0.25 + s * 0.50, k - 0.05)], [(0, 1, 2, 3)], mat("Kr%d" % s, 0.30, 0.7, axis=(1, 0, 0), sep=0.85), smooth=False, solid=0.03)
    for x in (-0.375, 0.575):
        mesh("Kg%g" % x, [(x, -0.15, k), (x, 0.65, k), (x, 0.25, k + 0.5)], [(0, 1, 2)], st, smooth=False)

    def over(O):
        for x in (-0.15, 0.0, 0.15):
            pen(O, [A(x, -S - 0.115, 0.05), A(x, -S - 0.115, 0.60)], (5, 5), 6)
    return marks(lambda B: None, over)
