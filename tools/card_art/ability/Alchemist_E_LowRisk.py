# -*- coding: utf-8 -*-
"""로우리스크 로우리턴 — 유리 눈을 단 새 부리 역병 의사 가면. 부리에 약초를 채워 독한 기운을 막는다"""
import numpy as np
from carve import chain, ell, sdf, smin
from gear import black, caster, stitches
from lib import ball, lathe, mat, spline, tube
from props import A, basis, brass, look, red, strip


def build():
    look(el=6, az=0, side=0.70, fill=0.92, ground=False, crease=0.2)
    lea = mat("Leather", 0.56, 0.6, 0.05, axis=(0.8, 0.1, 0.6), sep=0.95, crease=False)
    br = brass("Rim", 0.72, sep=0.75)
    gl = mat("Glass", 0.03, 0.12, 0.1, axis=(0, 0, 1), crease=False)
    B = spline([(0.05, -0.20, 0.10), (-0.75, -0.62, 0.02), (-1.50, -0.92, -0.38), (-2.05, -1.05, -0.98), (-2.22, -1.05, -1.42)], 26)
    W = np.interp(np.linspace(0, 1, 26), [0, 0.2, 0.5, 0.8, 1], [0.80, 0.56, 0.36, 0.19, 0.055])

    def f(P):
        d = ell(P, (0.62, 0.15, 0.22), (1.08, 0.92, 1.28))
        d = smin(d, ell(P, (0.55, 0.0, -0.75), (0.72, 0.66, 0.62)), 0.25)
        return smin(d, chain(P, B, W), 0.22)
    from lib import fbm3
    dsp = lambda V: 0.012 * fbm3(V, 3.0, 2, 3)
    ob = sdf("Mask", f, A(-2.5, -1.9, -1.7), A(1.9, 1.3, 1.7), 0.022, lea, disp=dsp)
    hit = caster(ob)
    bk = black("Hole")
    # 솔기: 부리 등을 타고 이마까지, 부리 옆줄
    top = [hit(A(x, y, 3), A(0, 0, -1), 0.01)[0] for x, y in ((-2.05, -1.05), (-1.6, -0.94), (-1.1, -0.78), (-0.6, -0.56), (-0.1, -0.36))]
    side = [hit(A(x, -4, z), A(0, 1, 0), 0.012)[0] for x, z in ((-2.02, -1.08), (-1.6, -0.62), (-1.1, -0.30), (-0.62, -0.20), (-0.18, -0.36), (0.06, -0.74), (0.12, -1.1))]
    tube("Seam", spline(side, 60), 0.022, mat("Seam", 0.18, 0.7, hd=True, sep=0.7), n=8)
    stitches("Sa", spline(np.array(side) + A(0, -0.02, 0.10), 60), bk, r=0.018, on=0.07, off=0.09)
    stitches("Sb", spline(np.array(side) + A(0, -0.02, -0.10), 60), bk, r=0.018, on=0.07, off=0.09)
    for i, (x, z) in enumerate(((-1.42, -0.72), (-1.20, -0.62), (-0.98, -0.55))):      # 숨구멍
        p = hit(A(x, -4, z), A(0, 1, 0), 0.0)[0]
        ball("Br%d" % i, p, 0.045, bk, 12)
    # 유리 눈: 놋쇠 테
    for i, (x, z, r) in enumerate(((0.42, 0.42, 0.36), (-0.36, 0.46, 0.24))):
        p = hit(A(x, -4, z), A(0, 1, 0), 0.0)[0]
        n = A(-0.25, -1, 0.05) if i == 0 else A(-0.85, -0.75, 0.10)
        R = basis(n, A(0, 0, 1))
        lathe("Ri%d" % i, [(r * 0.80, 0.16), (r * 0.98, 0.19), (r * 1.18, 0.12), (r * 1.24, -0.12), (r * 0.80, -0.12)], br, n=70, at=p, R=R)
        lathe("Gl%d" % i, [(0.001, 0.19), (r * 0.45, 0.17), (r * 0.84, 0.10)], gl, n=50, at=p, R=R)
        ball("Hi%d" % i, p + R @ A(0.12, 0.10, 0.20) * (r / 0.36), 0.05 * r / 0.36, mat("Hi%d" % i, 1, 1, hatch=False, line=0.2), 10)
    # 뒤로 넘기는 띠
    for i, (z, zz) in enumerate(((0.72, 0.92), (-0.60, -0.86))):
        q = [hit(A(x, -4, z + (zz - z) * (x - 0.75) * 0.6), A(0, 1, 0), 0.03) for x in (0.85, 1.1, 1.35, 1.52)]
        q = [v[0] for v in q if len(v)] + [A(1.72, 0.30, zz), A(1.95, 0.62, zz + 0.02)]
        strip("Sp%d" % i, q, (0, 0.05, 1), 0.10, red("Sp%d" % i), solid=0.03)
