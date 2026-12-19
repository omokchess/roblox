# -*- coding: utf-8 -*-
"""발도술의 절정 — 한 번의 칼금에 공중에서 둘로 갈라진 빗방울들"""
import numpy as np
from bloom import A
from carve import sdf
from gear import px, shot, stroke
from lib import OPT, RH, RW, ball, mat, spline, unit


def build():
    OPT.update(el=8, az=0, lens=90, sep=11.5, ground=False, gamma=1.15, sky=1.1, amb=0.35, zj=0.03, line=1.1, frame=[(-3.3, 0, -2.36), (3.3, 0, 2.74)])
    water = mat("Water", 0.50, 0.08, 0.35, axis=unit([0.25, 0.2, 1]), crease=False)
    face = mat("Face", 1.0, 0.5, axis=unit([0.3, 1, 0.2]), sep=1.0, crease=False)
    n = unit([-0.40, -0.62, 0.85])                                                  # 칼금 면(오른쪽 위로 오르는 금)
    along = unit(np.cross(A(0, 1.0, 0), n))
    prof = spline([(0.0, -1.0, 0), (0.52, -0.86, 0), (0.93, -0.38, 0), (0.98, 0.10, 0), (0.74, 0.72, 0), (0.40, 1.34, 0), (0.13, 1.80, 0), (0.02, 2.18, 0)], 200)

    def drop(name, at, r, cut, gap, slip, vox=0.022, sq=1.0):
        """cut 은 방울 안에서 금이 지나는 높이"""
        def body(P):
            q = P / r
            z = q[:, 2] / sq
            rr = np.interp(z, prof[:, 1], prof[:, 0])
            out = np.maximum(np.maximum(-1.0 - z, z - 2.18), 0)
            return (np.hypot(np.hypot(q[:, 0], q[:, 1]), out) - rr) * r * 0.62
        lo, hi = A(-1.1, -1.1, -1.15) * r, A(1.1, 1.1, 2.6 * sq) * r
        c = cut * r
        for s, nm in ((1, "Up"), (-1, "Dn")):
            side = lambda P: np.maximum(body(P), -s * (P @ n - c))
            sdf(name + nm, side, lo, hi, vox * max(r, 0.5), water, at=np.asarray(at) + s * (gap / 2 * n + slip / 2 * along), m2=face, pick=lambda V: np.abs(V @ n - c) < 0.02 * r)

    # 한 줄로 베인 셋(왼쪽 아래 → 가운데 → 오른쪽 위) : 금이 셋을 똑바로 지난다
    line = lambda t: along * t
    drop("Big", A(0, 0, -0.35), 1.10, 0.05, 1.05, 0.50)
    drop("Lf", line(-2.45) + A(0, 0.3, -0.10), 0.50, 0.05, 0.46, 0.22, vox=0.026)
    drop("Rt", line(2.42) + A(0, 0.3, -0.12), 0.52, 0.05, 0.48, 0.22, vox=0.026)
    # 아직 안 베인 작은 빗방울
    small = ((-1.85, 1.22, 0.22), (2.32, -1.42, 0.25), (-1.62, -1.86, 0.18), (1.50, 1.75, 0.14))
    for k, (x, z, r) in enumerate(small):
        sdf("Sm%d" % k, lambda P: (np.hypot(np.hypot(P[:, 0], P[:, 1]), np.maximum(np.maximum(-r - P[:, 2], P[:, 2] - 2.18 * r), 0)) - r * np.interp(P[:, 2] / r, prof[:, 1], prof[:, 0])) * 0.62,
            A(-1.1, -1.1, -1.15) * r, A(1.1, 1.1, 2.6) * r, 0.012, water, at=(x, 0, z))
    # 금에서 튄 물알
    for k, (t, u, r) in enumerate(((1.42, 0.16, 0.085), (1.66, -0.10, 0.055), (-1.40, -0.14, 0.075), (-1.62, 0.10, 0.045), (1.30, -0.22, 0.04), (-1.26, 0.20, 0.04))):
        ball("Bd%d" % k, line(t) + n * u * 1.2 + A(0, -0.4, 0), r, water, 16)
    f = shot()
    # 칼금: 방울 틈으로만 보이는 붉은 한 줄 / 방울 위로 빗줄기
    R_, B = np.zeros((RH, RW)), np.zeros((RH, RW))
    a, b = px(along * -3.35)[0], px(along * 3.4)[0]
    u = np.linspace(0, 1, 60)[:, None]
    bow = np.array([b[1] - a[1], a[0] - b[0]]) / np.hypot(*(b - a))
    stroke(R_, a + (b - a) * u, np.interp(np.linspace(0, 1, 50), [0, 0.12, 0.5, 0.9, 1], [1, 7, 14, 8, 1]))
    R_ *= f["ob"] == 0
    for x, z, L in ((0.0, 3.1, 0), (-1.85, 1.80, 0.5), (2.32, -0.64, 0.6), (-1.62, -1.30, 0.5), (1.50, 2.10, 0.22), (-2.75, 0.75, 0.8), (-1.15, 1.55, 0.6), (2.95, -0.2, 0.75), (-2.95, -1.0, 0.9), (1.62, -0.55, 0.45), (0.85, 1.75, 0.45), (-0.95, -1.55, 0.5)):
        if L:
            stroke(B, np.array([px(A(x, 0, z + L * q))[0] for q in (0, 0.5, 1)]), [5, 4, 1])
    f["black"] = np.maximum(R_, B * (f["ob"] == 0))
    f["accent"] = R_
    return f
