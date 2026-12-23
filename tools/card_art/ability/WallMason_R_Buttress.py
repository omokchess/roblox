# -*- coding: utf-8 -*-
"""버팀벽 — 작은 뾰족탑을 인 굵은 기둥이 두 줄 반 아치로 높은 벽을 떠받친다(공중 버팀벽)"""
from workshop import *


def build():
    look(el=6, az=-16, side=0.64, fill=0.96)
    m, dk, ink = stone(tone=0.92), mat("Dk", 0.30, 0.7, hd=True, sep=0.85, crease=False), black("In")
    rd = red(hd=False, axis=(0, 0, 1))

    def f(P):
        x, y, z = P.T
        d = box(P, A(0.30, 0.55, 1.72), 0.01, at=(-1.20, 0, 1.72))                               # 받쳐지는 벽
        d = np.minimum(d, box(P, A(0.36, 0.60, 0.07), 0.01, at=(-1.20, 0, 2.55)))
        d = np.minimum(d, box(P, A(0.38, 0.62, 0.08), 0.01, at=(-1.20, 0, 3.42)))
        for cx, hw, zt in ((1.15, 0.36, 1.05), (1.18, 0.29, 1.95), (1.20, 0.23, 2.45)):            # 물러나는 기둥 셋 단
            b = box(P, A(hw, 0.40 if hw > 0.3 else 0.34, zt / 2), 0.01, at=(cx, 0, zt / 2))
            d = np.minimum(d, b)
        d = np.minimum(d, box(P, A(0.46, 0.50, 0.10), 0.02, at=(1.15, 0, 0.10)))
        d = np.minimum(d, box(P, A(0.42, 0.66, 0.10), 0.02, at=(-1.20, 0, 0.10)))
        for zs, th in ((1.22, 0.19), (0.20, 0.17)):                                                # 반 아치 둘: 기둥에서 벽으로 오른다
            q = np.clip(1 - ((x + 0.92) / 1.80) ** 2, 0, 1)
            a = np.maximum(zs + 1.08 * np.sqrt(q) - z, (z - zs - 0.98 + 0.61 * (x - 0.37)) * 0.85)
            d = np.minimum(d, np.maximum(np.maximum(a, np.abs(y) - th), np.abs(x) - 0.95))
        return d
    sdf("Bt", f, A(-1.75, -0.75, 0), A(1.75, 0.75, 3.6), 0.017, m, disp=masonry(0.24, 0.46, 0.018, 0.015))
    for z0 in (2.05,):                             # 벽의 뾰족창
        p = np.vstack([[(-0.17, -0.45), (0.17, -0.45), (0.17, 0.25)], [(0.12, 0.42), (0.0, 0.60), (-0.12, 0.42)], [(-0.17, 0.25)]])
        for zz in (1.55, 2.92):
            cutout("Wn%g" % zz, p * (1.0 if zz < 2 else 0.62), 0.02, ink, STAND, (-1.20, -0.565, zz), r=0.005, vox=0.012)
    # 뾰족탑
    o = A(1.20, 0, 2.45)
    board("Pb", (0.60, 0.80, 0.10), m, at=o + A(0, 0, 0.05), grain=0)
    board("Pc", (0.40, 0.52, 0.34), m, at=o + A(0, 0, 0.26), grain=0)
    k = 0.30
    V = [(-k, -k * 1.2, 0), (k, -k * 1.2, 0), (k, k * 1.2, 0), (-k, k * 1.2, 0), (0, 0, 0.95)]
    mesh("Pp", np.array(V) + o + A(0, 0, 0.43), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], mat("Pp", 0.34, 0.7, axis=(0, 0, 1), sep=0.85), smooth=False)
    ball("Pf", o + A(0, 0, 1.42), 0.10, rd, 14)

    return marks(lambda B: None)
