# -*- coding: utf-8 -*-
"""헤베스 — 되돌아 올라간 한 칼금에 윗동이 잘린 초 세 자루의 촛대. 잘린 윗동은 불이 켜진 채 미끄러진다"""
import numpy as np
from gear import A, back, black, px, shot, stroke
from lib import OPT, RH, RW, grid, lathe, mat, noise3, rot, spline, tube
from props import brass, shaft

K, Z0 = -0.36, 3.42                                                # 칼금: 오른쪽 아래 → 왼쪽 위(탈류의 반대 결)


def build():
    OPT.update(el=8, az=0, lens=90, sep=11.5, fill=0.95, gamma=1.1, sky=0.85, amb=0.5, zj=0.025, crease=0.14)
    br = brass("Brass", 0.56, axis=(0, 0, 1), sep=0.85)
    arm = brass("Arm", 0.56, hd=True, sep=0.85)
    wax = mat("Wax", 0.95, 0.75, axis=(0, 0, 1), sep=0.95, crease=False)
    cut = mat("Cut", 1.0, 0.9, hatch=False, crease=False)
    flame = mat("Flame", 1.0, 1.0, hatch=False, glow=2.0, line=1.0)
    core = mat("Core", 1.0, 1.0, hatch=False, glow=2.0, red=True, line=0.9)
    red = mat("Ring", 0.36, 0.6, axis=(0, 0, 1), red=True, sep=0.75)
    # 촛대: 넓은 받침, 마디진 기둥, 양팔
    shaft("Stem", [(0.001, 0), (1.02, 0), (1.08, 0.06), (1.04, 0.14), (0.70, 0.22), (0.34, 0.36), (0.20, 0.50), (0.28, 0.58), (0.28, 0.66), (0.15, 0.76), (0.13, 1.05), (0.24, 1.18), (0.26, 1.28), (0.15, 1.40), (0.13, 1.62), (0.22, 1.74), (0.14, 1.86), (0.13, 2.02)], br, n=120, smooth=0)
    lathe("RedR", [(0.27, 0.57), (0.31, 0.60), (0.31, 0.64), (0.27, 0.67)], red, n=60)
    X = (-1.62, 0.0, 1.62)
    top = (1.92, 2.14, 1.92)
    for s in (-1, 1):
        q = [(0, 0, 1.24), (s * 0.45, 0, 1.02), (s * 1.00, 0, 0.98), (s * 1.45, 0, 1.20), (s * 1.62, 0, 1.58), (s * 1.62, 0, 1.80)]
        tube("Arm%d" % s, spline(q, 120), 0.080, arm, n=18)
        a = np.linspace(0, 1.6 * np.pi, 50)
        r = np.linspace(0.24, 0.05, 50)
        tube("Curl%d" % s, np.stack([s * (0.62 + r * np.cos(a)), 0 * a, 1.28 + r * np.sin(a) - 0.02], -1), 0.045, arm, n=12)
    n = 160
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    plane = lambda x: Z0 + K * x
    for i, (x, z) in enumerate(zip(X, top)):
        shaft("Cup%d" % i, [(0.08, z - 0.16), (0.14, z - 0.10), (0.42, z - 0.04), (0.46, z + 0.02), (0.42, z + 0.05), (0.27, z + 0.02), (0.25, z + 0.16), (0.29, z + 0.20), (0.27, z + 0.24), (0.20, z + 0.22)], br, at=(x, 0, 0), n=70, smooth=0)
        r = 0.215
        X_, Y_ = r * np.cos(th), r * np.sin(th)
        wob = 1 + 0.02 * noise3(np.stack([np.cos(th) * 2, np.sin(th) * 2, 0 * th + i], -1), 1, 4)
        zc = plane(x + X_)
        t = np.linspace(0, 1, 60)[:, None]
        P = np.dstack([X_ * wob + x + 0 * t, Y_ * wob + 0 * t, z + 0.15 + t * (zc - z - 0.15)])
        grid("Low%d" % i, P, wax, cu=True)
        k = np.linspace(1, 0.01, 6)[:, None]
        grid("CapL%d" % i, np.dstack([X_ * wob * k + x, Y_ * wob * k, plane(x + X_ * k)]), cut, cu=True)
        # 잘린 윗동: 칼금을 따라 왼쪽 위로 밀려 오르며 조금 돈다
        h = (0.95, 1.10, 0.80)[i]
        Rk = rot((0, 1, 0), (-15, -10, -6)[i])
        mv = A((-0.46, -0.36, -0.26)[i], 0, (0.44, 0.34, 0.24)[i])
        c = A(x, 0, plane(x))
        f = lambda q, c=c, Rk=Rk, mv=mv: (np.asarray(q, np.float64) - c) @ Rk.T + c + mv
        zt = c[2] + h
        e = 1 - 0.12 * np.clip((t - 0.9) / 0.1, 0, 1)
        grid("Up%d" % i, f(np.dstack([X_ * wob * e + x, Y_ * wob * e + 0 * t, zc + t * (zt - zc)])), wax, cu=True)
        grid("CapT%d" % i, f(np.dstack([X_ * 0.88 * k + x, Y_ * 0.88 * k, zt - 0.05 * (1 - k ** 3) + 0 * X_])), wax, cu=True)
        grid("CapB%d" % i, f(np.dstack([X_ * wob * k + x, Y_ * wob * k, plane(x + X_ * k)])), cut, cu=True)
        tube("Wick%d" % i, f([(x, 0, zt - 0.05), (x, 0, zt + 0.05), (x + 0.02, 0, zt + 0.14)]), 0.022, black("Wick%d" % i), n=8)
        lean = lambda q, z0: np.asarray(q) + np.array([[0.32 * max(0, b - z0) ** 1.4, 0, 0] for _, _, b in q])      # 불꽃은 끌려 오른쪽으로 눕는다
        for nm, m, pr, y in (("Fl", flame, [(0.002, 0.06), (0.075, 0.10), (0.125, 0.22), (0.13, 0.34), (0.09, 0.52), (0.04, 0.70), (0.002, 0.84)], 0), ("Co", core, [(0.002, 0.13), (0.038, 0.17), (0.055, 0.26), (0.036, 0.38), (0.002, 0.48)], -0.2)):
            p = spline([(a, 0, b) for a, b in pr], 60)
            aa = np.linspace(0, 2 * np.pi, 40, endpoint=False)
            Q = np.stack([p[:, :1] * np.cos(aa) + 0.42 * np.clip(p[:, 2:] - 0.1, 0, 1) ** 1.5, p[:, :1] * np.sin(aa) + y, p[:, 2:] + 0 * aa], -1)
            grid("%s%d" % (nm, i), Q + f([(x, 0, zt)])[0], m, cu=True)
    fr = shot()
    B = np.zeros((RH, RW))
    p = lambda u, o=0.0: px(A(u, -0.25, plane(u) + o))[0]
    for u, o, w in (((2.75, 2.4, 1.98), 0.02, 9), ((1.26, 0.85, 0.38), 0.05, 8), ((-0.42, -0.85, -1.22), 0.10, 8), ((-2.28, -2.6, -3.0), 0.12, 9)):
        stroke(B, np.array([p(v, o) for v in u]), [1 if u[0] > 2 else w * 0.7, w, 1 if u[0] < -2 else w * 0.7])
    stroke(B, np.array([p(2.62, -0.20), p(2.35, -0.20), p(2.08, -0.20)]), [1, 6, 1])
    stroke(B, np.array([p(-2.35, 0.36), p(-2.6, 0.36), p(-2.85, 0.36)]), [1, 6, 1])
    fr["black"] = B * back(fr)
    return fr
