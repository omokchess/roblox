# -*- coding: utf-8 -*-
"""폐허의 기도 — 벽은 무너지고 홀로 남은 뾰족창 돌틀, 그 앞의 낮은 돌과 촛불"""
from workshop import *


def build():
    look(el=8, az=-16, side=0.62, fill=0.95)
    st, st2, b = stone("St", 0.82, axis=(0.2, 0.3, 1)), stone("S2", 0.88), broke()
    # 뾰족 아치 바깥·안쪽 윤곽
    def gothic(w, h, n=26):
        """폭 2w, 밑에서 어깨 h 까지 곧고 그 위는 두 원호가 만나는 뾰족 아치"""
        R = 2 * w * 0.98
        cx = R - w
        t = np.linspace(0, np.arccos(cx / R), n)
        right = np.stack([-cx + R * np.cos(t), h + R * np.sin(t)], -1)
        return np.vstack([[(-w, 0), (w, 0)], right, (right * [-1, 1])[::-1][1:]])
    outer, l_, r_ = gothic(1.18, 1.55), None, None
    lanc = lambda x, w, h, z: gothic(w, h) + [x, z]
    holes = (lanc(-0.47, 0.36, 0.95, 0.28), lanc(0.47, 0.36, 0.95, 0.28), oval((0, 2.42), 0.44, 0.44, 40))

    def extra(P, d):
        # 네 잎 무늬가 남도록 둥근 창 안에 돌 살을 도로 넣는다
        q = P[:, :2] - A(0, 2.42)
        foil = np.min([np.linalg.norm(q - 0.215 * A(np.cos(g), np.sin(g)), axis=-1) - 0.195 for g in np.radians((45, 135, 225, 315))], 0)
        fill_ = np.maximum(np.maximum(np.linalg.norm(q, axis=-1) - 0.46, -foil), np.abs(P[:, 2]) - 0.10)
        d = np.minimum(d, fill_)
        # 오른쪽 위 어깨는 떨어져 나갔다
        x, y = P[:, 0], P[:, 1]
        cut = (x - 0.72) * 0.88 + (y - 2.62) * 0.47 + 0.09 * noise3(P * A(1, 1, 0.4), 3.2, 5) + 0.05 * noise3(P, 8.0, 2)
        return np.maximum(d, cut)
    j = masonry(0.36, 9.0, 0.020, 0.018)
    cutout("Wd", outer, 0.23, st, STAND, (0, 0, 0.20), r=0.03, vox=0.0155, holes=holes, extra=extra, disp=lambda V: 0.012 * fbm3(V, 3.5, 3, 3))
    for i, (x, w) in enumerate(((-1.06, 0.62), (-0.36, 0.72), (0.38, 0.70), (1.06, 0.60))):
        brick("Bs%d" % i, (x, -0.02, 0.11), (w, 0.74, 0.24), st2, 30 + i, chip=0.08)
    wall("L", ["##", "=#", "#"], st2, L=0.46, H=0.28, D=0.42, at=A(-2.02, 0.05, 0), seed=22)
    rubble("Rb", ((1.50, -0.25, 0.20, 0.32), (1.88, 0.05, 0.16, 0.26), (1.55, -0.70, 0.12, 0.20), (2.10, -0.42, 0.10, 0.17), (1.10, -0.80, 0.09, 0.15), (1.72, -0.1, 0.45, 0.22), (-1.35, -0.62, 0.09, 0.15), (-1.75, -0.50, 0.12, 0.19)), (st2, b), 50)
    # 바닥의 촛불 셋
    wx, fl = mat("Wx", 0.96, 0.7), mat("Fire", 1.0, 0.6, hatch=False, glow=2.0, line=0.8)
    for i, (x, h) in enumerate(((-0.34, 0.42), (0.04, 0.66), (0.42, 0.34))):
        o = A(x, -0.78, 0)
        lathe("Cd%d" % i, [(0.001, 0), (0.125, 0), (0.122, h - 0.02), (0.09, h), (0.001, h - 0.02)], wx, n=24, at=o)
        lathe("Cb%d" % i, [(0.126, h * 0.30), (0.142, h * 0.32), (0.142, h * 0.32 + 0.08), (0.124, h * 0.32 + 0.10)], red("Cb%d" % i), n=24, at=o)
        flame("Fm%d" % i, o + A(0, 0, h + 0.02), 0.40, 0.10, fl)
