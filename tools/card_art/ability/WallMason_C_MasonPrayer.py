# -*- coding: utf-8 -*-
"""석공의 기도 — 일을 멈추고 못에 걸어 둔 석공의 가죽 앞치마, 주머니에 꽂힌 접자와 붉은 연필"""
from workshop import *


def build():
    look(el=5, az=-8, side=0.60, fill=0.96, ground=False)
    lt = mat("Lt", 0.46, 0.75, hd=True, sep=0.95, crease=False)
    pk = mat("Pk", 0.66, 0.75, hd=True, sep=1.0, crease=False)
    th = mat("Th", 0.98, 0.9, hatch=False, line=0.6)
    oak, ir, rd = wood("Oak", 0.62, axis=(0.1, 0.3, 1)), iron("Ir", 0.25), red()
    board("Rl", (2.2, 0.14, 0.34), oak, at=(0, 0.35, 3.52), seed=2)
    small_nail("Nl", (0, 0.35, 3.50), (0, -1, 0.22), 0.50, ir, r=0.055)

    def surf(u, v, d=0.0):
        """u -1~1 폭, v 0(위)~1(아래)"""
        w = np.interp(v, [0, 0.30, 0.40, 0.52, 1.0], [0.48, 0.52, 0.92, 1.12, 1.22])
        fold = np.interp(v, [0, 0.35, 1], [0.03, 0.06, 0.15])
        y = -0.02 - fold * np.sin(u * 7.5 + 0.6) - 0.05 * v - d
        sag = 0.05 * np.cos(u * 3) * v
        return np.stack([u * w, y, 2.62 - 2.55 * v - sag], -1)
    u, v = np.meshgrid(np.linspace(-1, 1, 160), np.linspace(0, 1, 120))
    grid("Ap", surf(u, v), lt, hd="v", solid=0.04)
    # 가장자리 땀
    t = np.linspace(0.02, 0.985, 120)
    for s in (-1, 1):
        stitches("Se%d" % s, surf(s * 0.93 + 0 * t, t, 0.02), th, r=0.017, on=0.08, off=0.06)
    s_ = np.linspace(-0.93, 0.93, 100)
    stitches("Sb", surf(s_, 0 * s_ + 0.965, 0.02), th, r=0.017, on=0.08, off=0.06)
    # 목끈과 허리끈
    for s in (-1, 1):
        strip("Nk%d" % s, [(s * 0.42, -0.04, 2.60), (s * 0.40, -0.02, 2.95), (s * 0.20, -0.02, 3.40), (0, -0.02, 3.60)], (1, 0, 0.15 * s), 0.055, rd, solid=0.03)
        strip("Ws%d" % s, [surf(A(s * 0.97), A(0.45), 0)[0], A(s * 1.22, -0.10, 1.30), A(s * 1.34, -0.12, 0.90), A(s * 1.24, -0.12, 0.42)], (1, 0, 0.3), 0.055, red("Ws%d" % s), solid=0.03, fork=0.05)
        ball("Rv%d" % s, surf(A(s * 0.82), A(0.045), 0.05)[0], 0.055, brass("Rv%d" % s), 10)
    # 주머니와 연장
    U, V = np.meshgrid(np.linspace(-0.62, 0.62, 80), np.linspace(0.52, 0.80, 40))
    P = surf(U, V, 0.0)
    P[..., 1] = -0.20 - 0.10 * np.cos(U * 2.2) - 0.04 * V
    for x, w, h, mt in ((-0.42, 0.075, 0.62, wood("Ru", 0.95, axis=(0, 0.2, 1))), (0.42, 0.10, 0.52, ir)):
        cutout("Tl%g" % x, [(-w, -0.5), (w, -0.5), (w, h - 0.10), (w * 0.6, h), (-w * 0.6, h), (-w, h - 0.10)], 0.035, mt, rot((0, 1, 0), x * 18) @ STAND, (x, -0.17, 1.28), r=0.015)
    tube("Pc", np.array([(0.02, -0.20, 0.9), (0.06, -0.20, 1.66)]), 0.062, red("Pc", hd=False, axis=(0, 0, 1)), n=6)
    tube("Pt", np.array([(0.06, -0.20, 1.66), (0.069, -0.20, 1.84)]), [0.062, 0.006], wood("Pt", 0.96), n=10)
    grid("Pk", P, pk, hd="v", solid=0.04)
    for a, b, c, d in ((-0.58, 0.79, 0.58, 0.79), (-0.58, 0.54, -0.58, 0.79), (0.58, 0.54, 0.58, 0.79), (0.0, 0.54, 0.0, 0.79)):
        q = np.linspace(0, 1, 40)
        uu, vv = a + (c - a) * q, b + (d - b) * q
        L = surf(uu, vv)
        L[:, 1] = -0.20 - 0.10 * np.cos(uu * 2.2) - 0.04 * vv - 0.03
        stitches("Sp%g%g" % (a, d + c), L, th, r=0.016, on=0.07, off=0.055)
