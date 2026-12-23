# -*- coding: utf-8 -*-
"""피로 물든 화원 — 장미 덩굴이 타고 오른 유리 온실. 붉은 것은 문에 건 띠뿐"""
import numpy as np
from bloom import flower, sheet
from greenery import greens
from lib import ball, grid, mat, mesh, spline, tube, unit
from props import A, beam, bow, board, iron, look, red, wood


def build():
    look(el=17, az=-32, side=0.66, fill=0.94)
    g = greens()
    gl = mat("Pane", 0.93, 0.25, 0.0, axis=(0, 0.2, 1), sep=1.5, crease=False)
    rf = mat("Roof", 0.74, 0.25, 0.0, axis=(0.2, 1, 0), sep=1.25, crease=False)
    fe = iron("Bar", 0.16, line=0.7)
    st = mat("Plinth", 0.62, 0.9, axis=(0, 0, 1), sep=0.95)
    W, D, Z0, Z1, Z2 = 1.15, 1.75, 0.34, 1.72, 2.78          # 반폭(x), 반길이(y), 주춧돌·처마·용마루 높이
    board("Pl", (2 * W + 0.16, 2 * D + 0.16, Z0), st, at=(0, 0, Z0 / 2), grain=0.0)
    q = lambda n, P, m: mesh(n, P, [tuple(range(len(P)))], m, smooth=False)
    q("Fr", [(-W, -D, Z0), (W, -D, Z0), (W, -D, Z1), (0, -D, Z2), (-W, -D, Z1)], gl)
    q("Sl", [(-W, D, Z0), (-W, -D, Z0), (-W, -D, Z1), (-W, D, Z1)], gl)
    q("Sr", [(W, -D, Z0), (W, D, Z0), (W, D, Z1), (W, -D, Z1)], gl)
    q("Rl", [(-W, D, Z1), (-W, -D, Z1), (0, -D, Z2), (0, D, Z2)], rf)
    q("Rr", [(W, -D, Z1), (W, D, Z1), (0, D, Z2), (0, -D, Z2)], rf)
    b = lambda n, p, r_, w=0.030: tube(n, np.linspace(p, r_, 6), w, fe, n=8)
    k = 0
    for y in np.linspace(-D, D, 7):                # 옆벽과 지붕의 살
        for s in (-1,):
            b("a%d" % k, A(s * W, y, Z0), A(s * W, y, Z1)), b("b%d" % k, A(s * W, y, Z1), A(0, y, Z2))
            k += 1
    b("e1", A(-W, -D, 1.10), A(-W, D, 1.10)); b("e2", A(-W, -D, Z1), A(-W, D, Z1), 0.045); b("e3", A(0, -D, Z2), A(0, D, Z2), 0.055)
    for t in (0.36, 0.70):
        b("r%g" % t, A(-W * (1 - t), -D, Z1 + (Z2 - Z1) * t), A(-W * (1 - t), D, Z1 + (Z2 - Z1) * t), 0.024)
    for x in (-W, -0.42, 0.42, W):                 # 앞벽
        b("f%g" % x, A(x, -D, Z0), A(x, -D, Z1 + (Z2 - Z1) * (1 - abs(x) / W)), 0.045 if abs(x) == W else 0.034)
    b("g1", A(-W, -D, Z1), A(W, -D, Z1), 0.040); b("g2", A(-W, -D, Z1), A(0, -D, Z2), 0.055); b("g3", A(W, -D, Z1), A(0, -D, Z2), 0.055)
    b("g4", A(-W, -D, 1.10), A(-0.42, -D, 1.10)); b("g5", A(0.42, -D, 1.10), A(W, -D, 1.10)); b("g6", A(0, -D, Z1), A(0, -D, Z2))
    for s in (-1, 1):                              # 여닫이문 두 짝
        b("d%d" % s, A(0.03 * s, -D - 0.03, Z0), A(0.03 * s, -D - 0.03, Z1), 0.024); b("h%d" % s, A(0.0, -D - 0.03, 0.80), A(0.42 * s, -D - 0.03, 0.80), 0.024)
        b("i%d" % s, A(0.0, -D - 0.03, 1.28), A(0.42 * s, -D - 0.03, 1.28), 0.024)
    for y in (-D, D):                              # 용마루 꼭지
        ball("Kn%g" % y, A(0, y, Z2 + 0.20), 0.085, fe, 14); b("kk%g" % y, A(0, y, Z2), A(0, y, Z2 + 0.2), 0.04)
    bow("Bow", A(0, -D - 0.12, 1.20), 0.62, red("Bow"), tails=((-0.42, -0.85), (0.50, -0.80)))
    # 덩굴장미: 앞 오른쪽 모서리에서 박공을 타고 용마루까지, 왼쪽 벽 아래에서도 한 줄기
    V = [spline([(1.38, -D - 0.10, 0.0), (1.20, -D - 0.12, 0.6), (1.28, -D - 0.10, 1.2), (1.12, -D - 0.12, 1.75), (0.66, -D - 0.12, 2.22), (0.30, -D - 0.12, 2.46), (0.0, -D - 0.06, 2.86), (-0.28, -D + 0.45, 2.62)], 160),
         spline([(-W - 0.12, 0.55, 0.0), (-W - 0.10, 0.35, 0.6), (-W - 0.10, 0.62, 1.2), (-W - 0.06, 0.30, 1.78), (-W * 0.72, 0.05, 2.08), (-W * 0.5, 0.45, 2.36)], 120)]
    rs = 0
    for v, c in enumerate(V):
        tube("Vn%d" % v, c, np.linspace(0.055, 0.022, len(c)), g.st, n=10)
        o = unit(A(0.1, -1, 0.25)) if v == 0 else unit(A(-0.85, -0.45, 0.4))
        for i in range(4, len(c) - 2, 11):
            for s in (-1, 1):
                d = unit(A(s * 0.8, 0, 0.35 * ((i % 3) - 0.6))) if v == 0 else unit(A(0, s * 0.8, 0.35 * ((i % 3) - 0.6)))
                sheet("Lf%d_%d_%d" % (v, i, s), [c[i], c[i] + d * 0.13 + o * 0.05, c[i] + d * 0.29 + o * 0.03], o, [0.01, 0.085, 0.07, 0.004], g.lf, vein=36, ridge=0.008, ns=20, nt=11)
        for i in np.linspace(12, len(c) - 4, 7 if v == 0 else 4).astype(int):
            p = c[i] + o * 0.12
            r = 0.30 if i % 2 else 0.25
            for j, (n, a, z, w) in enumerate(((5, 1.0, 0.0, 0.58), (3, 0.62, 0.26, 0.50))):
                flower("Ro%d_%d_%d" % (v, i, j), p, o, n, [(0.05, z), (a * 0.6, z + 0.12), (a, z + 0.20)], [w * 0.4, w, w * 0.8], g.w, k=r, phase=j * 25 + i, jit=0.4, seed=i + j, cup=0.4, blunt=0.3, ns=16, nt=11)
            ball("Rc%d_%d" % (v, i), p + o * 0.08, 0.06, g.eye, 10)
