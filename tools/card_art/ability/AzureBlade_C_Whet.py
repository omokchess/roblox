# -*- coding: utf-8 -*-
"""칼날 벼리기 — 나무 받침에 물린 숫돌(가운데가 닳아 오목) 위에 날을 눕혀 걸친 대태도, 갓 간 칼끝에서 튀는 빛.
칼은 화면 대각선(왼쪽 아래 자루 → 오른쪽 위 칼끝)으로 놓아 양옆이 잘리지 않게 한다."""
import numpy as np
from carve import box, planes, sdf
from gear import back, px, rays, shot
from lib import OPT, RH, RW, fbm3, mat, rot
from props import A, odachi, toward, unit, wood


def build():
    OPT.update(el=48, az=0, lens=75, sep=11.5, fill=0.76, gamma=1.1, sky=0.9, amb=0.6, zj=0.02, crease=0.12)
    stone = mat("Stone", 0.62, 0.9, axis=unit([0.25, 0.9, 0.55]))
    oak = wood("Holder", 0.42, axis=(0.1, 1, 0.2))
    wedge = wood("Wedge", 0.26, axis=(1, 0.1, 0.3), sep=0.85)
    Rs = rot((0, 0, 1), 35)                    # 숫돌 길이는 칼과 엇갈린다(오른쪽 아래로)
    at = A(0.62, 0.30, 0)
    sdf("Base", lambda P: box(P, A(0.62, 1.42, 0.075), 0.02, at=(0, 0, 0.075)) + 0.004 * fbm3(P * A(3, 0.3, 3), 6, 2, 2), A(-0.7, -1.5, -0.01), A(0.7, 1.5, 0.17), 0.012, oak, R=Rs, at=at)
    for s in (-1, 1):
        sdf("Wedge%d" % s, lambda P, s=s: planes(P - A(0, s * 1.24, 0.15), box(P, A(0.45, 0.13, 0.13), 0.01, at=(0, s * 1.24, 0.27)), [((0, -s, 1.3), 0.0)]),
            A(-0.5, s * 1.24 - 0.18, 0.1), A(0.5, s * 1.24 + 0.18, 0.45), 0.01, wedge, R=Rs, at=at)

    def whet(P):
        x, y, z = P.T
        d = box(P, A(0.42, 1.08, 0.20), 0.03, at=(0, 0, 0.34))
        d = np.maximum(d, z - (0.54 - 0.07 * (1 - (y / 1.08) ** 2)))
        return d + 0.006 * fbm3(P, 8.0, 3, 3)
    sdf("Stone", whet, A(-0.5, -1.15, 0.1), A(0.5, 1.15, 0.58), 0.009, stone, R=Rs, at=at)

    d = unit(A(0.80, 0.78, 0.04))
    R = toward(d, A(0, 0, 1))
    odachi(R, at + A(0, 0, 0.56) - d * 1.95, short=0.72, wide=1.35)
    f = shot()
    import bpy
    V = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in bpy.data.objects if o.name.startswith("OdOdachiBlade") or o.name.startswith("OdOdachiEdge")])
    tip = V[np.argmax(V @ d)]
    B = np.zeros((RH, RW))
    rays(B, px(tip)[0], [(100, 0, 80), (55, 0, 50), (10, 0, 80), (-35, 0, 50), (145, 0, 50)], 26, 9)
    f["black"] = B * back(f)
    return f
