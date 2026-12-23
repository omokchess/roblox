# -*- coding: utf-8 -*-
"""근성 — 금 간 자리를 거멀못으로 이어 붙이고도 꿋꿋이 선 큰 항아리"""
from workshop import *


def build():
    look(el=11, side=0.60, fill=0.96)
    cl, ink = mat("Cl", 0.86, 0.6, 0.1, axis=(0, 0, 1), sep=1.05, crease=False), black("In")
    ir, rd = iron("Ir", 0.18), red()
    prof = [(0.001, 0.0), (0.62, 0.0), (0.70, 0.10), (1.02, 0.62), (1.26, 1.22), (1.24, 1.78), (0.96, 2.28), (0.66, 2.52), (0.62, 2.66), (0.80, 2.80), (0.82, 2.88), (0.70, 2.90), (0.54, 2.70), (0.55, 2.4), (0.001, 2.3)]
    q = spline(np.array([(r, z, 0) for r, z in prof]), 260)
    o = lathe("Jr", q[:, :2], cl, n=220)
    i0 = int(np.argmax(q[:, 1]))
    rz = lambda z: np.interp(z, q[:i0, 1], q[:i0, 0])

    def on(x, z, up=0.0):
        r = rz(z) + up
        return A(x, -np.sqrt(max(r * r - x * x, 0.01)), z)
    # 금: 입전에서 번개처럼 내려온다
    crk = [(-0.10, 2.74), (0.10, 2.42), (-0.12, 2.12), (0.20, 1.82), (0.02, 1.50), (0.30, 1.18), (0.12, 0.88), (0.26, 0.62)]
    for k, (path, w0) in enumerate(((crk, 0.036), ([(0.20, 1.82), (0.52, 1.70), (0.66, 1.46), (0.88, 1.36)], 0.024), ([(0.02, 1.50), (-0.30, 1.36), (-0.42, 1.10)], 0.022))):
        p = np.array(path)
        s = np.linspace(0, len(p) - 1, 90)
        P = np.array([on(np.interp(t, range(len(p)), p[:, 0]), np.interp(t, range(len(p)), p[:, 1]), 0.004) for t in s])
        tube("Ck%d" % k, P, np.interp(np.linspace(0, 1, 90), [0, 0.3, 0.9, 1], [w0, w0, w0 * 0.6, 0.004]), ink, n=8)
    # 거멀못 다섯
    for k, (x, z, g) in enumerate(((0.0, 2.26, 10), (0.04, 1.97, -18), (0.12, 1.66, 22), (0.16, 1.34, -14), (0.21, 1.03, 16), (0.57, 1.60, 70))):
        d = np.array([np.cos(np.radians(g)), np.sin(np.radians(g))]) * 0.23
        P = np.array([on(x + d[0] * t, z + d[1] * t, u) for t, u in ((-1, -0.02), (-1, 0.05), (-0.5, 0.06), (0, 0.06), (0.5, 0.06), (1, 0.05), (1, -0.02))])
        tube("Sp%d" % k, P, 0.040, ir, n=10)
    # 목에 맨 붉은 끈
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    for z, r in ((2.52, 0.69), (2.59, 0.67)):
        tube("Rp%g" % z, np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1), 0.042, rd, closed=True, n=8)
    bow("Bw", (0.46, -0.58, 2.50), 0.34, red("Bw"), tails=((-0.35, -0.95), (0.45, -0.90)))
    for x, y in ((-1.05, -0.55), (0.98, -0.72)):
        shard("Sd%g" % x, A(x, y, 0.05), 0.13, cl, int(9 + x * 3), sq=(1, 0.8, 0.4))
