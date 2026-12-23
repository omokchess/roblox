# -*- coding: utf-8 -*-
"""순교자 — 사슬 셋에 매단 꺼지지 않는 등잔. 붉은 유리잔 속에 작은 불이 산다"""
from workshop import *


def build():
    look(el=7, side=0.54, fill=0.97, ground=False)
    br, dk, ch = brass("Br", 0.82, crease=False), brass("Dk", 0.36), iron("Ch", 0.24)
    fl = mat("Fl", 1.0, 0.9, hatch=False, glow=0.9)
    gl = red("Gl", hd=False, axis=(0, 0, 1), tone=0.62)
    # 밑으로 늘어진 놋 몸
    prof = [(0.001, -1.10), (0.09, -1.06), (0.12, -0.96), (0.06, -0.86), (0.10, -0.76), (0.34, -0.56), (0.62, -0.22), (0.72, 0.06), (0.68, 0.24), (0.78, 0.30), (0.80, 0.40), (0.60, 0.42)]
    lathe("Bd", spline(np.array([(a, b, 0) for a, b in prof]), 130)[:, :2], br, n=150)
    lathe("Bn", [(0.70, -0.04), (0.755, 0.0), (0.745, 0.14), (0.70, 0.18)], dk, n=150)
    for i in range(14):
        g = 2 * np.pi * i / 14
        ball("Pb%d" % i, (0.755 * np.cos(g), 0.755 * np.sin(g), 0.07), 0.050, br, 10)
    # 유리잔(위가 벌어진다)과 불꽃
    lathe("Gl", [(0.42, 0.40), (0.47, 0.60), (0.50, 0.90), (0.58, 1.18), (0.55, 1.18), (0.47, 0.92), (0.001, 0.80)], gl, n=130)
    hoop("Gh", (0, 0, 1.18), FLAT, 0.565, 0.030, br, 90)
    flame("Fm", (0, -0.05, 1.05), 0.88, 0.20, fl, red("Fc", hatch=False, glow=0.3), bend=0.08)
    top = A(0, 0, 3.55)
    for i in range(3):                             # 날개 고리와 사슬
        g = np.radians(-90 + 120 * i + 60)
        u = A(np.cos(g), np.sin(g), 0)
        tube("Ar%d" % i, spline([u * 0.74 + A(0, 0, 0.20), u * 0.98 + A(0, 0, 0.12), u * 1.08 + A(0, 0, 0.34), u * 0.98 + A(0, 0, 0.52)], 30), 0.050, br, n=10)
        links("Ch%d" % i, np.array([u * 0.97 + A(0, 0, 0.58), top + u * 0.24]), ch, L=0.235, W=0.15, r=0.029)
    shaft("Tp", [(0.001, -0.10), (0.10, -0.06), (0.34, 0.0), (0.36, 0.08), (0.20, 0.18), (0.10, 0.30), (0.001, 0.34)], dk, at=top, n=60)
    hoop("Rn", top + A(0, 0, 0.50), STAND, 0.17, 0.042, br, 40)
    tassel("Ts", (0, 0, -1.12), 0.62, red("Ts"))

    def draw(B):
        c = A(0, 0, 1.42)
        for i, a in enumerate((-8, 12, 32, 148, 168, 188)):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [c + u * 1.05, c + u * (1.42 if i % 3 == 1 else 1.28)], (10, 1), 8)
    room((-1.5, 0, 1.4), (1.5, 0, 1.4))
    return marks(draw)
