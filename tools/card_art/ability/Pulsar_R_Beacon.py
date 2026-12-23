# -*- coding: utf-8 -*-
"""등대 증폭 — 물결 위에서 등을 켠 바다 부표"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, tube, rot
from props import A, brass, hoop, iron, look, marks, pen, red, room


def build():
    look(el=7, side=0.70, fill=0.95, ground=False, violet=True)
    T = rot((0, 1, 0), 7)                          # 물결에 살짝 기울었다
    ir = iron("Float", 0.44, axis=T @ A(0, 0, 1), sep=0.9)
    wh = mat("White", 0.95, 0.6, axis=T @ A(0, 0, 1), sep=1.0)
    dk = iron("Bar", 0.24, hd=True)
    lamp = mat("Lamp", 1.0, 1.0, hatch=False, glow=2.5, line=1.0)
    L = lambda nm, p, m, n=110: lathe(nm, p, m, n=n, R=T)
    L("Bot", [(0.55, -0.85), (1.05, -0.45), (1.25, -0.05), (1.25, 0.10)], ir)
    L("Rim", [(1.25, 0.08), (1.34, 0.12), (1.34, 0.26), (1.22, 0.30)], dk)
    L("Top", [(1.22, 0.28), (1.10, 0.48), (0.78, 0.66), (0.001, 0.70)], ir)
    P = lambda x, y, z: T @ A(x, y, z)
    for k in range(4):                             # 네 다리 탑
        g = np.radians(45 + 90 * k)
        c, s = np.cos(g), np.sin(g)
        tube("Lg%d" % k, np.array([P(0.80 * c, 0.80 * s, 0.60), P(0.40 * c, 0.40 * s, 2.15)]), 0.062, dk, n=10)
        g2 = g + np.pi / 2
        tube("Xa%d" % k, np.array([P(0.70 * c, 0.70 * s, 0.98), P(0.50 * np.cos(g2), 0.50 * np.sin(g2), 1.75)]), 0.035, dk, n=8)
    for z, r in ((0.98, 0.70), (1.75, 0.51)):
        hoop("Hp%g" % z, P(0, 0, z), T, r, 0.045, dk)
    L("Ban", [(0.62, 1.22), (0.68, 1.24), (0.62, 1.52), (0.56, 1.50)], red("Ban", hd=False, axis=(0, 0, 1)))
    L("Deck", [(0.001, 2.12), (0.52, 2.12), (0.56, 2.18), (0.52, 2.26), (0.001, 2.26)], dk, 70)
    L("Lamp", [(0.32, 2.26), (0.35, 2.40), (0.35, 2.72), (0.31, 2.84)], lamp, 60)
    for k in range(6):
        g = np.radians(60 * k)
        tube("Cg%d" % k, np.array([P(0.40 * np.cos(g), 0.40 * np.sin(g), 2.24), P(0.42 * np.cos(g), 0.42 * np.sin(g), 2.55), P(0.40 * np.cos(g), 0.40 * np.sin(g), 2.86)]), 0.030, dk, n=8)
    L("Roof", [(0.001, 3.18), (0.10, 3.14), (0.46, 2.94), (0.50, 2.86), (0.40, 2.82), (0.001, 2.82)], ir, 70)
    ball("Kn", P(0, 0, 3.24), 0.09, dk, n=14)
    c = P(0, 0, 2.55)
    room(c + A(-1.75, 0, 0), c + A(1.75, 0, 0), A(-1.9, 0, -1.25), A(1.9, 0, -1.25))

    def draw(B):
        r0 = np.linalg.norm(px(c + A(0.55, 0, 0))[0] - px(c)[0])
        rays(B, px(c)[0], [(s + b, 0, L_) for s in (0, 180) for b, L_ in ((0, 190), (16, 120), (-16, 120), (32, 150), (-32, 110))], r0, 12)

    def over(O):                                   # 물결: 몸통 아래를 덮는 흰 틈 + 획
        for x0, x1, z, w, a in ((-1.75, 1.80, -0.30, 11, 0.10), (-1.45, 1.35, -0.55, 9, 0.09), (-0.85, 1.75, -0.78, 8, 0.07)):
            x = np.linspace(x0, x1, 80)
            pen(O, np.stack([x, 0 * x - 1.3, z + a * np.sin(x * 5.2 + z * 7)], -1), (1, w, w, 1), 120)
    f = marks(draw, over)
    y = np.linspace(0, 1, 1)
    from gear import stroke
    from lib import RH, RW
    import lib
    W = np.zeros_like(f["black"])
    x = np.linspace(-1.8, 1.8, 80)
    q = px(np.stack([x, 0 * x - 1.3, -0.30 + 0.10 * np.sin(x * 5.2 - 2.1)], -1))
    for i in range(W.shape[1]):                    # 물 밑은 비운다
        yy = np.interp(i, q[:, 0], q[:, 1])
        W[int(yy) + 5:, i] = 1
    f["white"] = W * (f["black"] == 0)
    return f
