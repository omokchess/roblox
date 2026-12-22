# -*- coding: utf-8 -*-
"""방출 — 필라멘트가 달아올라 빛을 쏟는 유리 전구"""
import numpy as np
from gear import px, rays, stroke
from lib import lathe, mat, spline, tube
from props import A, brass, look, marks, red, wood, shaft, room


def build():
    look(el=8, side=0.50, fill=0.84)
    br = brass("Cap", 0.60, sep=0.8)
    oak = wood("Base", 0.42, axis=(0, 0, 1))
    st = mat("Wire", 0.25, 0.4, 0.6, hd=True, sep=0.75, line=0.8)
    gl = mat("Stem", 0.95, 0.2, axis=(0, 0, 1), sep=1.0)
    shaft("Base", [(0.001, 0), (0.95, 0), (1.0, 0.06), (0.98, 0.20), (0.70, 0.30), (0.50, 0.36), (0.001, 0.36)], oak, n=100, smooth=0)
    z = np.linspace(0.36, 0.98, 160)
    lathe("Cap", np.stack([0.40 + 0.035 * np.sin(z * 2 * np.pi * 7), z], -1), br, n=80)
    lathe("Neck", [(0.42, 0.98), (0.44, 1.02), (0.42, 1.08), (0.36, 1.10)], br, n=80)
    shaft("Stem", [(0.24, 1.08), (0.17, 1.30), (0.12, 1.62), (0.16, 1.72), (0.001, 1.76)], gl)
    prof = spline([(0.38, 1.08, 0), (0.46, 1.30, 0), (0.78, 1.72, 0), (1.10, 2.25, 0), (1.12, 2.80, 0), (0.78, 3.28, 0), (0.30, 3.46, 0), (0.06, 3.56, 0), (0.0, 3.66, 0)], 120)[:, :2]
    room(*[(s * r, 0, z) for r, z in prof[::8] for s in (-1, 1)], (-1.75, 0, 2.5), (1.75, 0, 2.5), (0, 0, 4.1))
    for s in (-1, 1):
        tube("Ld%d" % s, spline([(s * 0.08, 0, 1.70), (s * 0.22, 0, 2.0), (s * 0.44, 0, 2.62)], 20), 0.026, st, n=8)
    t = np.linspace(0, 1, 260)                     # 붉게 단 필라멘트: 촘촘한 물결 고리
    x = 0.44 - 0.88 * t
    a = 2 * np.pi * 6 * t
    tube("Fil", np.stack([x + 0.045 * np.cos(a), 0.12 * np.sin(a), 2.62 + 0.24 * np.sin(np.pi * t) + 0.11 * np.cos(a)], -1), 0.021, red("Fil"), n=8)
    f = marks(lambda B: rays(B, px(A(0, 0, 2.5))[0], [(b, 0, L) for b, L in ((0, 120), (22, 80), (44, 120), (68, 80), (90, 110), (112, 80), (136, 120), (158, 80), (180, 120), (-22, 80), (202, 80), (-42, 95), (222, 95))], px(A(1.12, 0, 2.5))[0][0] - px(A(0, 0, 2.5))[0][0] + 34, 11))
    B = f["black"]
    for s in (-1, 1):                              # 유리는 펜 선으로만
        stroke(B, px(np.stack([s * prof[:, 0], 0 * prof[:, 0], prof[:, 1]], -1)), [8, 10, 12 if s > 0 else 9, 10, 8])
    k = prof[(prof[:, 1] > 1.9) & (prof[:, 1] < 3.1)]
    for m, w, n in ((-0.84, 9, 1.0), (-0.70, 6, 0.55), (0.86, 7, 0.7)):
        q = k[: max(4, int(len(k) * n))]
        stroke(B, px(np.stack([m * q[:, 0], 0 * q[:, 0], q[:, 1]], -1)), [1, w, w, 1])
    f["black"] = B
    return f
