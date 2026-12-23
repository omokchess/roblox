# -*- coding: utf-8 -*-
"""본보기 — 모두가 보라고 세운 지붕 달린 알림판. 빈 쪽지 위로 붉은 인장을 단 한 장이 크게 붙었다"""
from workshop import *


def build():
    look(el=6, az=-16, side=0.64, fill=0.96)
    oak, dk, bd = wood("Oak", 0.48, axis=(0.1, 0.3, 1)), mat("Rf", 0.30, 0.8, axis=(1, 0, 0), sep=0.85), wood("Bd", 0.70, axis=(0.1, 0.2, 1))
    pp, ir = paper("Pp", 1.0, sep=1.3), iron("Ir", 0.15)
    for s in (-1, 1):
        beam("Ps%d" % s, A(s * 1.28, 0, 0), A(s * 1.28, 0, 2.95), (0.20, 0.20), oak, seed=s + 3)
        beam("Br%d" % s, A(s * 1.28, -0.02, 2.30), A(s * 1.62, -0.02, 2.86), (0.10, 0.10), oak)
        rubble("Rb%d" % s, ((s * 1.28 - 0.18, -0.20, 0.08, 0.17), (s * 1.28 + 0.18, -0.16, 0.08, 0.16), (s * 1.28, -0.30, 0.06, 0.12)), stone("Rb%d" % s), 5 + s)
    for j in range(5):
        board("Bd%d" % j, (2.40, 0.32, 0.08), bd, STAND, (0, 0.02, 0.98 + 0.335 * j), seed=j)
    for z in (0.80, 2.50):
        beam("Rl%g" % z, A(-1.38, -0.06, z), A(1.38, -0.06, z), (0.11, 0.12), oak)
    # 널지붕
    g = 30
    for s in (-1, 1):
        sl = A(0, -s * np.cos(np.radians(g)), -np.sin(np.radians(g)))
        for k in range(3):
            c = A(0, 0, 3.40) + sl * (0.18 + 0.27 * k) + A(0, 0, 0.05 - 0.012 * k)
            board("Rf%d%d" % (s, k), (3.75, 0.34, 0.05), dk, np.stack([A(1, 0, 0), -sl, np.cross(A(1, 0, 0), -sl)], 1) @ rot((1, 0, 0), 7), at=c, seed=k)
    tube("Rg", np.array([(-1.95, 0, 3.50), (1.95, 0, 3.50)]), 0.065, oak, n=8)
    # 쪽지들: 가운데 큰 한 장과 둘레의 작은 것
    def note(nm, x, z, w, h, gg, curl, k):
        u, v = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(-1, 1, 30))
        y = -0.075 - 0.03 - curl * np.clip(-v, 0, 1) ** 2 * (0.4 + 0.6 * np.clip(u * k, 0, 1))
        P = np.stack([u * w / 2, y, v * h / 2], -1) @ rot((0, 1, 0), gg).T + A(x, 0, z)
        grid(nm, P, pp, solid=-0.012)
        ball(nm + "N", rot((0, 1, 0), gg) @ A(0, 0, h / 2 - 0.09) + A(x, -0.14, z), 0.042, ir, 10)
    note("N0", -0.08, 1.66, 0.92, 1.18, -3, 0.12, 1)
    note("N1", -0.86, 1.94, 0.50, 0.62, 7, 0.10, -1)
    note("N2", 0.82, 1.98, 0.54, 0.56, -6, 0.12, 1)
    note("N3", 0.80, 1.26, 0.46, 0.60, 8, 0.10, 1)
    note("N4", -0.86, 1.22, 0.44, 0.50, -8, 0.10, -1)
    strip("Rb", [(0.12, -0.17, 1.36), (0.16, -0.24, 1.12), (0.10, -0.22, 0.86)], (1, 0, 0.1), 0.07, red(), fork=0.10)
    lathe("Se", [(0.001, 0.07), (0.10, 0.075), (0.13, 0.05), (0.17, 0.05), (0.18, 0.0)], red("Se", hd=False, axis=(1, 0, 0)), n=50, at=(0.12, -0.19, 1.36), R=STAND)

    def over(O):                                   # 읽히지 않는 줄
        M = rot((0, 1, 0), -3)
        for i in range(5):
            z = 0.30 - 0.12 * i
            pen(O, [M @ A(x, 0, z) + A(-0.08, -0.13, 1.66) for x in np.linspace(-0.34, 0.34 - 0.3 * (i == 4), 4)], (4, 7, 7, 4), 20)
    return marks(lambda B: None, over)
