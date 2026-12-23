# -*- coding: utf-8 -*-
"""쐐기돌 — 붉은 쐐기돌 하나가 온 무게를 물고 있는 홍예다리"""
from workshop import *


def build():
    look(el=10, az=-20, side=0.71, fill=0.90)
    m, dk, rb = stone(tone=0.92), stone("Dk", 0.62), red("Rb", hd=False, axis=(0.3, 1, 0.3), tone=0.55)
    c, r0, r1, D = A(0, 0, 0.20), 1.05, 1.45, 0.52
    n = 13
    w = 180 / n
    for i in range(n):                             # 홍예돌
        key = i == n // 2
        half = np.radians(w / 2) * 0.96 * (1.12 if key else 1)
        ro = r1 + (0.20 if key else 0)
        t = np.linspace(np.pi / 2 - half, np.pi / 2 + half, 7)
        p = np.vstack([np.stack([(r0 - 0.03 * key) * np.cos(t), (r0 - 0.03 * key) * np.sin(t)], -1)[::-1], np.stack([ro * np.cos(t), ro * np.sin(t)], -1)])
        cutout("V%d" % i, p, D + (0.09 if key else 0.03), rb if key else m, rot((0, 1, 0), 90 - w * (i + 0.5)) @ STAND, c, r=0.02, vox=0.014, disp=lambda V, s=i: 0.016 * fbm3(V + s * 3.1, 2.4, s, 3))

    def road(x):
        return 1.98 - 0.30 * (np.abs(x) / 1.0) ** 1.7 * 0.62
    # 몸(홍예 위를 채운 돌)과 난간
    def f(P):
        x, y, z = P.T
        rr = np.hypot(x, z - c[2])
        d = np.maximum(np.maximum(np.abs(y) - D, z - road(x)), np.maximum(np.abs(x) - 2.12, -z))
        return np.maximum(d, r1 - 0.02 - rr)
    sdf("Bd", f, A(-2.2, -0.7, 0), A(2.2, 0.7, 2.2), 0.017, dk, disp=masonry(0.20, 0.40, 0.018, 0.014))
    for s in (-1, 1):
        def g(P, s=s):
            x, y, z = P.T
            return np.maximum(np.maximum(np.abs(y - s * D) - 0.09, z - road(x) - 0.30), np.maximum(np.abs(x) - 2.16, road(x) - 0.06 - z))
        sdf("Pr%d" % s, g, A(-2.25, -0.75, 0.6), A(2.25, 0.75, 2.45), 0.017, m, disp=masonry(0.9, 0.42, 0.018, 0.014))
        for x in (-2.12, 2.12):                    # 다리 어귀의 기둥
            board("Ps%d%g" % (s, x), (0.24, 0.26, road(2.12) + 0.44), m, at=(x, s * D, (road(2.12) + 0.44) / 2), grain=0)
            ball("Pb%d%g" % (s, x), (x, s * D, road(2.12) + 0.55), 0.14, m, 14)

    def draw(B):                                   # 물결
        for y, z, xs in ((-0.95, 0, ((-0.95, -0.35), (-0.15, 0.55), (0.70, 1.0))), (-1.35, 0, ((-0.60, 0.05), (0.25, 0.80)))):
            for a, b in xs:
                pen(B, [(a, y, z), ((2 * a + b) / 3, y + 0.05, z), ((a + 2 * b) / 3, y - 0.05, z), (b, y, z)], (1, 7, 1))
    return marks(draw)
