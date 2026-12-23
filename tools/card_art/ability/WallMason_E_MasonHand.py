# -*- coding: utf-8 -*-
"""석공의 손 — 엇갈려 붉은 끈으로 묶은 석공 망치와 정(게임 비율 그대로). 막는 벽 대신 치는 손"""
from workshop import *


def build():
    look(el=3, side=0.70, fill=0.95, ground=False)
    c = A(0, 0, 0)
    d = unit(A(0.62, 0, 0.80))                      # 망치: 왼쪽 아래 → 오른쪽 위
    R = aim(d, A(0.80, 0.25, -0.62))
    true_hammer(R, c - R @ A(0, 0, 0.72))
    e = unit(A(-0.70, -0.05, 0.72))                 # 정: 머리는 왼쪽 위, 날은 오른쪽 아래
    Q = aim(e, A(0.2, 1, 0.2))
    true_chisel(Q, c + A(0.0, -0.30, 0) - Q @ A(0, 0, -0.10))
    rd = red()
    for s, u in ((1, unit(d + e)), (-1, unit(d - e))):           # 엇갈린 자리를 두 쪽으로 감은 끈
        w = unit(np.cross(u, A(0, 1, 0)))
        for k in (-1, 0, 1):
            t = np.linspace(0, 2 * np.pi, 60, endpoint=False)[:, None]
            tube("Lc%d%d" % (s, k), c + A(0, -0.15, 0) + (0.30 * np.cos(t)) * w + 0.36 * np.sin(t) * A(0, 1, 0) + u * k * 0.085, 0.045, rd, closed=True, n=8)
    bow("Bw", c + A(0.02, -0.62, -0.02), 0.52, red("Bw"), tails=((-0.38, -1.15), (0.42, -1.05)))

    def draw(B):
        h = c + d * 1.60
        for g in (20, 44, 68):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [h + u * 0.98, h + u * 1.24], (9, 1), 8)
    room(c + d * 1.60 + A(0.75, 0, 0.80))
    return marks(draw)
