# -*- coding: utf-8 -*-
"""진 발도술 — 칼집에서 한 뼘 나온 대태도, 그 틈으로 새는 빛 한 줄"""
import numpy as np
from gear import A, basis, px, rays, shot, stroke, weapon
from lib import OPT, RH, RW, mat


def build():
    OPT.update(el=10, az=0, lens=80, sep=11.5, ground=False, fill=0.95, gamma=1.1, sky=0.9, amb=0.45, zj=0.02)
    d = A(0.86, 0.30, 0.40)
    R = basis(d, A(0.15, -1.0, 0.25))
    ax = R[:, 2]
    steel = mat("Steel", 1.0, 0.3, 0.2, axis=ax, hatch=False)
    iron = mat("Iron", 0.20, 0.35, 0.8, axis=R @ A(0.3, 1, 0.1), sep=0.85)
    fit = mat("Fit", 0.75, 0.28, 0.8, axis=ax, sep=0.8)
    wrap = mat("Wrap", 0.24, 0.7, axis=ax, sep=0.8)
    same = mat("Same", 0.92, 0.7, axis=ax, sep=0.8)
    lacq = mat("Lacquer", 0.17, 0.2, 0.75, axis=ax, sep=0.9, crease=False)
    cord = mat("Cord", 0.30, 0.6, axis=ax, red=True, sep=0.8)
    W = 1.55
    M0, MOUTH, SQ = -0.49, 1.36, 0.44                   # 칼집 입(본디 자리), 뽑힌 만큼 옮긴 자리, 길이 줄임

    def sword(V, key):
        V[:, 0] *= W * 1.1
        V[:, 1] *= W
        return V

    def saya(V, key):
        sori = -0.34 * 1.3 * np.clip((V[:, 2] / 1.3 + 0.79 - 0.44) / 4.01, 0, 1) ** 2
        V[:, 0] *= W * 1.1
        V[:, 1] = (V[:, 1] - sori) * W + sori * 0.8 - 0.03
        V[:, 2] = MOUTH + (V[:, 2] - M0) * np.where(V[:, 2] > 2.2, SQ, SQ + 0.10)
        return V
    weapon("Odachi_Main", dict(OdachiBlade=steel, OdachiEdge=steel, OdachiFittings=fit, OdachiIron=iron, OdachiSame=same, OdachiWrap=wrap), R, warp=sword,
           keep=lambda V, k: V[:, 2] < 1.50 if k in ("OdachiBlade", "OdachiEdge") else (V[:, 2] < 0.62))
    weapon("Odachi_Off", dict(OdachiFittings=fit, OdachiSaya=lacq, OdachiSageo=cord), R, warp=saya, name="O")
    f = shot()
    # 빛: 틈에서 칼에 직각으로 길게 한 줄, 곁에 짧은 빛살
    c = px(ax * 1.02)[0]
    u = px(ax * 1.3)[0] - px(ax * 0.8)[0]
    ang = np.degrees(np.arctan2(-u[1], u[0])) + 90
    B = np.zeros((RH, RW))
    for s in (0, 180):
        rays(B, c, [(ang + s, 0, 420), (ang + s - 9, 18, 170), (ang + s + 9, 18, 170), (ang + s - 19, 26, 110), (ang + s + 19, 26, 110), (ang + s - 30, 30, 78), (ang + s + 30, 30, 78)], 92, 7)
    f["black"] = B * (f["ob"] == 0)
    return f
