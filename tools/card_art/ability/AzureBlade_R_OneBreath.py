# -*- coding: utf-8 -*-
"""한 호흡 — 한숨으로 끝까지 부는 대나무 퉁소. 뿌리 쪽이 굵고, 취구에서 숨 한 줄기가 나온다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube, unit
from props import A, basis, coil, look, marks, pen, room, red, strip


def build():
    look(el=8, side=0.74, fill=0.92, ground=False)
    d = unit(A(0.78, -0.10, 0.62))
    bam = mat("Bamboo", 0.70, 0.4, hd=True, sep=0.95)
    root = mat("Root", 0.40, 0.6, hd=True, sep=0.85)
    ink = mat("Hole", 0.0, 1.0, axis=(0, 0, 1), crease=False)
    R = basis(d, A(0.1, -1, 0.1))
    r = lambda z: np.interp(z, [-2.4, -1.9, -1.2, 0.5, 2.3], [0.42, 0.34, 0.27, 0.235, 0.225])
    z = np.linspace(-1.75, 2.25, 260)
    q = r(z)
    for n in (-1.45, -0.55, 0.62, 1.62):
        q = q + 0.050 * np.exp(-((z - n) / 0.035) ** 2) - 0.014 * np.exp(-((z - n - 0.09) / 0.04) ** 2)
    lathe("Tube", np.column_stack([q, z]), bam, n=70, R=R)
    lathe("Root", [(0.001, -2.42), (0.24, -2.42), (0.40, -2.38), (0.44, -2.26), (0.39, -2.18), (0.41, -2.08), (0.36, -2.0), (0.37, -1.90), (0.32, -1.82), (0.33, -1.74)], root, n=70, R=R)
    lathe("Bore", [(0.22, -2.425), (0.001, -2.43)], ink, n=40, R=R)
    rng = np.random.default_rng(3)
    for i in range(22):                           # 뿌리 잔털 자리
        a, zz = rng.uniform(-2.2, 2.2), -2.34 + 0.5 * rng.random()
        p = R @ A(r(zz) * np.cos(a), r(zz) * np.sin(a), zz)
        ball("Nb%d" % i, p, 0.045, root, n=8)
    for i, h in enumerate((-0.98, -0.18, 0.22, 1.02)):
        ball("Ho%d" % i, R @ A(r(h) - 0.02, 0, h), 0.085, ink, n=14)
    # 취구: 비스듬히 깎인 입
    lathe("Lip", [(0.225, 2.25), (0.22, 2.36), (0.15, 2.36), (0.14, 2.28)], root, n=50, R=R)
    lathe("In", [(0.15, 2.34), (0.001, 2.34)], ink, n=40, R=R)
    rd = red()
    tube("Wrap", coil(R, A(0, 0, 0), 0.265, -1.30, -1.05, 5), 0.030, rd, n=8)
    k = R @ A(0.20, -0.10, -1.18)
    tube("Str", spline([k, k + A(0.15, -0.15, -0.35), k + A(0.42, -0.15, -0.55), k + A(0.52, -0.15, -0.9)], 40), 0.030, rd, n=8)
    e = k + A(0.52, -0.15, -0.9)
    ball("Kn", e, 0.09, rd, n=14)
    for i in range(7):
        x = (i - 3) * 0.035
        tube("Ta%d" % i, np.array([e + A(x * 0.5, 0, -0.05), e + A(x * 1.4, -0.02, -0.32), e + A(x * 2.2, 0, -0.62)]), 0.022, rd, n=6)

    room(R @ A(0.1, 0, 2.45) + A(-1.4, 0, 0.9))

    def draw(B):
        o = R @ A(0.1, 0, 2.45)
        s = unit(A(-0.78, 0, 0.55))
        n = A(s[2], 0, -s[0])
        for q, w in (([(0.05, 0.0), (0.45, 0.10), (0.95, -0.06), (1.40, 0.12), (1.62, 0.38), (1.42, 0.56), (1.24, 0.40)], (2, 11, 10, 9, 7, 4, 1)), ([(0.12, -0.12), (0.55, -0.06), (1.0, -0.22), (1.5, -0.10)], (1, 7, 6, 1)), ([(0.10, 0.14), (0.42, 0.28), (0.85, 0.16)], (1, 7, 1))):
            pen(B, [o + s * a + n * -b for a, b in q], w, 80)
    return marks(draw)
