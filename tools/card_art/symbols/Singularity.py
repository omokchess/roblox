# -*- coding: utf-8 -*-
"""특이점 — 검은 구와 휘어진 빛 고리. 블렌더 없이 슈바르츠실트 빛길을 풀어 강착 원반이 휘어 보이는 모습을 그대로 얻는다"""
import numpy as np
from lib import MATS, OPT, RH, RW, fbm3, sstep, unit

D, ELEV, ROLL = 26.0, 9.0, -17.0     # 카메라 거리(사건의 지평선 반지름 1), 원반을 내려다보는 각, 화면 기울기
R_IN, R_OUT = 2.6, 6.5


def build():
    OPT.update(sep=11.0, violet=True, smooth=2)
    MATS.append(dict(name="Disk", line=0.0))
    MATS.append(dict(name="Hole", line=0.0, hatch=False))
    hw = 7.25                                        # 화면 반폭(중심 거리에서의 크기)
    X, Y = np.meshgrid(((np.arange(RW) + 0.5) / RW * 2 - 1) * hw, (1 - (np.arange(RH) + 0.5) / RH * 2) * hw * RH / RW)
    a = np.radians(ROLL)
    X, Y = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
    e = np.radians(ELEV)
    e1 = np.array([0, -np.cos(e), np.sin(e)])
    upv = np.array([0, np.sin(e), np.cos(e)])
    e2 = X[..., None] * np.array([1.0, 0, 0]) + Y[..., None] * upv
    b = np.hypot(X, Y)
    e2 /= b[..., None] + 1e-9

    # u'' = -u + 1.5 u^2 를 충돌 변수마다 한 번만 풀어 표로 둔다
    nb, nph = 2400, 1500
    bs = np.linspace(1e-3, b.max() * 1.001, nb)
    ph = np.linspace(0, 3 * np.pi, nph)
    dp = ph[1]
    al = np.arctan2(bs, D)
    u, v = np.full(nb, 1 / D), 1 / D / np.tan(al)
    U = np.zeros((nph, nb))
    dead = np.zeros(nb, bool)
    for i in range(nph):
        U[i] = np.where(dead, np.nan, u)
        for _ in range(4):
            h = dp / 4
            v = v + h / 2 * (-u + 1.5 * u * u)
            u = u + h * v
            v = v + h / 2 * (-u + 1.5 * u * u)
        dead |= (u > 1) | (u < 0)
        u, v = np.where(dead, 0.5, u), np.where(dead, 0, v)
    rim = bs[np.nanmax(U, 0) > 0.95].max()           # 그림자 반지름
    hole = b < rim

    ob = np.zeros((RH, RW), np.int32)
    rr = np.full((RH, RW), np.nan)
    ph0 = np.arctan2(-e1[2], e2[..., 2]) % np.pi
    fb = b / bs[-1] * (nb - 1)
    ib = np.clip(fb.astype(int), 0, nb - 2)
    for k in range(3):                               # 앞 원반 → 뒤쪽이 휘어 올라온 고리 → 빛의 고리
        fp = (ph0 + k * np.pi) / dp
        ip = np.clip(fp.astype(int), 0, nph - 2)
        tb, tp = fb - ib, fp - ip
        uu = (U[ip, ib] * (1 - tb) + U[ip, ib + 1] * tb) * (1 - tp) + (U[ip + 1, ib] * (1 - tb) + U[ip + 1, ib + 1] * tb) * tp
        with np.errstate(all="ignore"):
            r = 1 / uu
        hit = (r > R_IN) & (r < R_OUT) & (ob == 0)
        ob[hit] = k + 1
        rr[hit] = r[hit]
    hole &= ob == 0
    r = np.nan_to_num(rr, nan=R_IN)
    gy, gx = np.gradient(r)
    d1 = unit(np.stack([-gy, gx], -1))
    d1 = np.where((np.hypot(gx, gy) < 1.0)[..., None], d1, 0)
    nrm = np.stack([gx, gy], -1)
    # 명암: 안쪽은 눈부시게 희고 바깥으로 짙어지며 흩어진다. 고리 사이 틈 몇 줄, 멀어지는 쪽(오른쪽)이 어둡다
    t = (r - R_IN) / (R_OUT - R_IN)
    P = np.stack([r * 2.1, 0 * r, 0 * r], -1)
    dark = 0.16 + 0.50 * t + 0.30 * fbm3(P, 1.0, 3, 3) + 0.16 * np.clip(X / hw, -1, 1)
    dark += 0.35 * np.exp(-((r - 3.9) / 0.10) ** 2) + 0.35 * np.exp(-((r - 5.2) / 0.13) ** 2)
    dark += 0.30 * (ob == 2)                       # 뒤에서 휘어 온 빛은 한 겹 어둡게
    q = np.stack([X * 0.9, Y * 2.5, 0 * X], -1)
    dark = np.clip(dark, 0.12, 0.86) * (1 - sstep(0.62, 1.0, t + 0.22 * fbm3(q, 1.0, 7, 3)))
    dark = np.where(ob > 0, dark, 0)
    ob2 = np.where(hole, 9, ob)
    halo = (np.abs(b - rim - 0.17) < 0.045 + 0.02 * np.sin(np.arctan2(Y, X) + 2.4)) & (ob == 0)      # 그림자 둘레의 빛 고리(보라)
    one = np.ones((RH, RW))
    N = np.dstack([0 * one, 0 * one, one])
    s, c = np.sin(np.radians(62)), np.cos(np.radians(62))
    nn = unit(nrm)
    return dict(lum=one, dark=dark, alpha=(ob2 > 0).astype(float), ob=ob2, ma=np.where(hole, 2, np.where(ob > 0, 1, 0)), z=one * 10, N=N,
                d1=d1, d2=d1 * c + nn * s, d3=d1 * c - nn * s, black=(hole | halo).astype(float), accent=halo.astype(float))
