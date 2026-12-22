# -*- coding: utf-8 -*-
"""진 발도술 — 칼집에서 한 뼘 나온 대태도(게임 비율 그대로), 그 틈으로 새는 빛 한 줄"""
import numpy as np
from gear import A, basis, px, rays, shot, whole
from lib import OPT, RH, RW, mat, rot


def build():
    OPT.update(el=6, az=0, lens=110, sep=11.0, ground=False, fill=0.95, gamma=1.1, sky=0.9, amb=0.45, zj=0.02)
    # 칼과 칼집은 게임 비율 그대로. 칼집은 칼날의 휨을 따라 미끄러져 GAP 만큼 벗겨졌다
    d = A(0.80, 0.10, 0.59)
    R = basis(d, A(0.10, -1.0, 0.10))
    ax = R[:, 2]
    steel = mat("Steel", 1.0, 0.3, 0.2, axis=ax, hatch=False)
    iron = mat("Iron", 0.20, 0.35, 0.8, axis=R @ A(0.3, 1, 0.1), sep=0.8)
    fit = mat("Fit", 0.75, 0.28, 0.8, axis=ax, sep=0.75)
    wrap = mat("Wrap", 0.24, 0.7, axis=ax, sep=0.75)
    same = mat("Same", 0.92, 0.7, axis=ax, sep=0.75)
    lacq = mat("Lacquer", 0.17, 0.2, 0.75, axis=ax, sep=0.85, crease=False)
    cord = mat("Cord", 0.30, 0.6, axis=ax, red=True, sep=0.75)
    GAP, TSUBA, M0 = 1.05, 0.50, -0.49                   # 뽑힌 길이, 코등이 자리, 칼집 입(본디 자리)
    sori = lambda z: -0.442 * np.clip((z / 1.3 - 0.44) / 4.01, 0, 1) ** 2           # 칼·칼집이 같이 쓰는 휨

    z1 = TSUBA + GAP
    tilt = rot((1, 0, 0), np.degrees(-(sori(z1 + 0.5) - sori(z1 - 0.5))))             # 입에서 칼과 칼집의 결을 맞춘다
    whole("Odachi_Main", dict(OdachiBlade=steel, OdachiEdge=steel, OdachiFittings=fit, OdachiIron=iron, OdachiSame=same, OdachiWrap=wrap), R,
          keep=lambda V, k: V[:, 2] < z1 + 0.25 if k in ("OdachiBlade", "OdachiEdge") else V[:, 2] < 0.75)
    whole("Odachi_Off", dict(OdachiFittings=fit, OdachiSaya=lacq, OdachiSageo=cord), R @ tilt, at=R @ (A(0, sori(z1), z1) - tilt @ A(0, 0, M0)), name="O")
    f = shot()
    # 빛: 틈에서 칼에 직각으로 길게 한 줄, 곁에 짧은 빛살
    c = px(ax * 1.00)[0]
    u = px(ax * 1.3)[0] - px(ax * 0.8)[0]
    ang = np.degrees(np.arctan2(-u[1], u[0])) + 90
    B = np.zeros((RH, RW))
    for s in (0, 180):
        rays(B, c, [(ang + s, 0, 290), (ang + s - 9, 18, 170), (ang + s + 9, 18, 170), (ang + s - 19, 26, 110), (ang + s + 19, 26, 110), (ang + s - 30, 30, 78), (ang + s + 30, 30, 78)], 62, 7)
    f["black"] = B * (f["ob"] == 0)
    return f
