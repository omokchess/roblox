# -*- coding: utf-8 -*-
"""무너지는 꼭두각시 — 한 귀퉁이부터 무너지는 카드 집"""
from workshop import *


def build():
    look(el=13, az=-30, side=0.72, fill=0.94, line=0.8)
    pp, bk = paper("Pp", 0.97, axis=(1, 0.3, 0.2), sep=1.2), paper("Bk", 0.60, axis=(1, 0.3, 0.2))
    pip, dk = red("Pip", hd=False, axis=(1, 0, 0.4)), mat("Dk", 0.05, 0.6, sep=0.8)
    w, h = 0.86, 1.26                              # y 폭, 높이
    y = A(0, 1, 0)
    g = np.radians(21)
    n = [0]

    def lean(x, z, s, t=0.0, m=None):
        u = A(s * np.sin(g + t), 0, np.cos(g + t))
        n[0] += 1
        card("Cd%d" % n[0], A(x, 0, z) + u * h / 2, y, u, w, h, m or pp, pip if n[0] % 2 else dk)

    dx = h * np.sin(g)
    for x0 in (-1.45, -0.38):                      # 아래 두 칸
        t = 0.0 if x0 < 0.5 else 0.12
        lean(x0, 0.02, 1, 0.0)
        lean(x0 + 2 * dx + 0.02, 0.02, -1, -t)
    zt = h * np.cos(g) + 0.04
    flat = lambda c, a, k, m=pp: card("Fl%d" % k, A(*c), y, A(np.cos(a), 0, np.sin(a)), w, h * 0.95, m, pip if k % 2 else dk)
    flat((-0.52, 0, zt), 0.0, 1)
    lean(0.72, 0.02, 1, 0.55, bk)                  # 오른쪽 끝은 이미 눕고 있다
    lean(-1.0, zt + 0.03, 1)
    lean(-1.0 + 2 * dx + 0.02, zt + 0.03, -1)
    # 떨어지는 카드 셋
    for k, (c, ax, ang) in enumerate((((0.62, -0.1, 2.35), (0.3, 1, 0.2), 66), ((1.45, -0.2, 1.75), (0.5, 0.8, 0.5), 112), ((2.15, -0.3, 1.02), (0.2, 1, 0.5), 60))):
        R = rot(unit(A(*ax)), ang)
        card("Fa%d" % k, A(*c), R @ y, R @ A(1, 0, 0), w * 0.92, h * 0.92, pp if k != 1 else bk, pip if k != 1 else dk)
    card("Gd", A(2.15, -0.75, 0.03), A(0.4, 0.9, 0), A(1, -0.4, 0), w * 0.9, h * 0.9, pp, dk)

    def draw(B):
        for p in ([(0.45, 0, 2.95), (0.85, 0, 2.90), (1.15, 0, 2.62)], [(1.15, 0, 2.60), (1.62, 0, 2.48), (1.92, 0, 2.12)], [(2.15, 0, 1.75), (2.38, 0, 1.45), (2.44, 0, 1.10)]):
            pen(B, p, (2, 9, 1))
    return marks(draw)
