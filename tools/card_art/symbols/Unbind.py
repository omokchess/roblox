# -*- coding: utf-8 -*-
"""풀기 — 실을 막 끊은 가위, 양쪽으로 튀는 실 끝"""
import numpy as np
from bloom import A
from carve import sdf, smin
from gear import px, shot, stroke
from lib import OPT, RH, RW, lathe, mat, rot, seg_dist, spline, tube, unit


def build():
    OPT.update(el=6, az=0, lens=90, sep=11.5, ground=False, fill=0.95, gamma=1.0, sky=0.95, amb=0.42, zj=0.015, crease=0.12)
    steel = mat("Steel", 0.72, 0.25, 0.6, axis=unit([0.25, 0.2, 1]), sep=0.9)
    bows = mat("Bow", 0.16, 0.3, 0.5, axis=unit([0.6, 0.3, 1]), sep=0.85, crease=False)
    brass = mat("Screw", 0.85, 0.3, 0.6, hd=True, sep=0.75)
    slot = mat("Slot", 0.0, 1.0, hatch=False, line=0.4)
    rope = mat("Rope", 0.95, 0.8, hd=True, sep=0.8, crease=False)
    red = mat("Red", 0.34, 0.7, hd=True, red=True, sep=0.75, crease=False)
    # 한 짝(국소): 사북이 원점, 날은 +z, 손잡이는 -z. 날은 안쪽(x=0)이 곧고 등이 휜다
    BL = 2.65
    bowc = spline([(0.60, -1.35, 0), (0.98, -1.62, 0), (1.10, -2.08, 0), (0.92, -2.56, 0), (0.56, -2.72, 0), (0.28, -2.46, 0), (0.24, -1.98, 0), (0.36, -1.58, 0)], 60, closed=True)[:, :2]
    bowc = np.vstack([bowc, bowc[:1]])
    shank = spline([(0.02, 0.25, 0), (0.05, -0.20, 0), (0.20, -0.75, 0), (0.46, -1.32, 0)], 30)[:, :2]

    def half(y0, thumb):
        def f(P):
            x, y, z = P.T
            Q = np.stack([x, z], -1)
            t = np.clip(z / BL, -0.2, 1)
            back = np.interp(t, [-0.2, -0.05, 0.1, 0.4, 0.75, 0.95, 1.0], [0.22, 0.30, 0.33, 0.29, 0.19, 0.08, 0.015])        # 등
            d2 = np.maximum(np.maximum(x - back * 0.62, -(x + back * 0.62 * np.clip(1 - t * 0.55, 0, 1))), np.maximum(z - BL, -0.30 - z)) * 0.93
            th = np.interp(x + 0.2, [0, 0.14, 0.5], [0.035, 0.085, 0.075])                # 안날 쪽은 벼려 얇다
            blade = np.maximum(d2, np.abs(y) - th)
            ds, s = seg_dist(Q, shank)
            w = np.interp(s, [0, 0.3, 1], [0.24, 0.16, 0.145])
            sh = np.hypot(np.maximum(ds - w * 0.45, 0), y * 1.1) - w * 0.55
            db, _ = seg_dist(Q, bowc)
            rb = 0.125
            bow = np.hypot(db, y * 0.85) - rb
            return smin(smin(blade, sh, 0.05), bow, 0.10)
        return f

    op = 15.0                                                                          # 막 다물린 만큼 벌어짐
    for nm, sg, y0 in (("A", 1, -0.10), ("B", -1, 0.10)):
        M = np.diag([sg, 1.0, 1.0])
        R = rot((0, 1, 0), -sg * op / 2 * 1.0)
        ob = sdf("Half" + nm, half(y0, sg > 0), A(-0.45, -0.26, -2.95), A(1.35, 0.26, 2.75), 0.0135, steel, m2=bows, pick=lambda V: V[:, 2] < -0.62 - 0.12 * V[:, 0],
                 R=R @ M, at=(0, y0, 0))
        if sg < 0:
            ob.data.flip_normals()
    lathe("Pin", [(0.20, 0), (0.20, 0.05), (0.15, 0.10), (0.001, 0.12)], brass, at=(0, -0.17, 0), R=rot((1, 0, 0), 90), n=48)
    Rs = rot((0, 1, 0), 35)
    tube("Slot", np.array([(-0.13, -0.30, 0), (0, -0.305, 0), (0.13, -0.30, 0)]) @ Rs.T, 0.022, slot, n=8)

    # 실: 두 올 꼰 붉은 실이 날 사이(z=1.55)에서 끊겨 양쪽으로 되감기며 튄다
    def yarn(nm, pts, r):
        p = spline(pts, 500)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        q = np.stack([np.interp(np.linspace(0, s[-1], int(s[-1] / 0.03)), s, p[:, i]) for i in range(3)], -1)
        T = unit(np.gradient(q, axis=0))
        U = unit(np.cross(T, [0.1, 1.0, 0.05]))
        V_ = np.cross(T, U)
        w = np.linspace(0, s[-1], len(q)) * 2 * np.pi / 0.46
        end = np.linspace(0, 1, len(q))
        for k in (0, 1):                                                               # 두 올
            o = r * 0.72 * (np.cos(w + np.pi * k)[:, None] * U + np.sin(w + np.pi * k)[:, None] * V_)
            tube("%s%d" % (nm, k), q + o, r * np.interp(end, [0, 1], [0.95, 0.95]), rope, n=10)
        e, t0 = q[0], -T[0]
        for k in range(9):                                                             # 풀어진 올 끝
            a = k * 2.4 + 0.4
            dr = t0 + (0.25 + 0.10 * (k % 4)) * (np.cos(a) * U[0] + np.sin(a) * V_[0])
            g = 1.15
            tube("%sF%d" % (nm, k), spline([e, e + dr * 0.10 * g, e + dr * 0.20 * g + t0 * 0.06, e + dr * 0.22 * g + t0 * (0.16 + 0.05 * (k % 3))], 16), [0.026] * 12 + [0.022, 0.017, 0.012, 0.005], red, n=6)
    yarn("L", [(-0.62, -0.28, 1.98), (-0.98, -0.30, 1.52), (-1.42, -0.30, 1.36), (-1.80, -0.28, 1.72), (-1.60, -0.22, 2.14), (-1.22, -0.16, 1.98), (-1.36, -0.10, 1.42), (-1.95, -0.05, 1.02), (-2.75, 0, 1.06), (-3.75, 0, 1.36)], 0.066)
    yarn("R", [(0.66, -0.28, 2.06), (1.00, -0.30, 1.66), (1.42, -0.30, 1.34), (1.86, -0.28, 1.52), (1.84, -0.22, 2.00), (1.42, -0.16, 2.06), (1.40, -0.10, 1.52), (1.98, -0.05, 1.04), (2.80, 0, 1.02), (3.75, 0, 1.22)], 0.066)
    f = shot()
    # 끊기는 순간의 짧은 획
    B = np.zeros((RH, RW))
    c = px(A(0, 0, 2.95))[0]
    for a, i, o in ((90, 10, 66), (58, 22, 70), (122, 22, 70), (30, 52, 92), (150, 52, 92)):
        d = A(np.cos(np.radians(a)), -np.sin(np.radians(a)))
        stroke(B, np.array([c + d * i, c + d * (i + o) / 2, c + d * o]), [4, 8, 2])
    f["black"] = B * (f["ob"] == 0)
    return f
