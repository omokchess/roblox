# -*- coding: utf-8 -*-
"""제 살 깎기 — 한 돌덩이에서 솟은 두 돌 팔. 오른손이 쥔 정이 왼 손목을 깎아 낸다"""
import numpy as np
from carve import A, box, cap, chain, chisel, chisel_mats, ell, planes, rough, scoops, sdf, shard, smax, smin, stone_mats
from lib import OPT, fbm3, mat, rot, spline, sstep, tube, unit


def finger(base, dirs, L, curl, splay=0.0):
    """손가락 마디 자리(국소: x 손끝, y 검지 쪽, z 손등). curl 마디마다 굽힘"""
    p = [np.asarray(base, np.float64)]
    a = 0.0
    for l, c in zip(L, curl):
        a += np.radians(c)
        p.append(p[-1] + l * A(np.cos(a) * np.cos(splay), np.cos(a) * np.sin(splay), -np.sin(a)))
    return p


def digit(P, pts, s, rs):
    return chain(P, pts, [r * s for r in rs], 0.03)


def hand(P, fingers, thumb, rs=(0.150, 0.138, 0.122, 0.104)):
    """손 하나(국소 좌표): 손목(원점) → 손바닥 → 네 손가락 + 엄지"""
    palm = box(P, (0.54, 0.46, 0.17), 0.15, at=(0.56, 0.0, 0.0))
    palm = smin(palm, ell(P, (0.42, 0.30, -0.14), (0.42, 0.22, 0.18)), 0.12)      # 엄지 두덩
    palm = smin(palm, ell(P, (0.42, -0.28, -0.12), (0.46, 0.19, 0.16)), 0.12)      # 새끼 두덩
    palm = smin(palm, cap(P, (-0.12, 0, 0), (0.22, 0, 0), 0.30, 0.30), 0.22)
    f = palm
    for k, pts in enumerate(fingers):
        s = (1.0, 1.04, 0.98, 0.84)[k]
        g = chain(P, pts, [r * s for r in rs], 0.03)
        for j in (1, 2):                                                          # 마디 뼈
            g = smin(g, np.linalg.norm(P - pts[j], axis=-1) - rs[j] * s * 1.05, 0.04)
        f = smin(f, g, 0.045)
    f = smin(f, chain(P, thumb, (0.20, 0.17, 0.15, 0.115), 0.04), 0.06)
    return f


KN = [(1.02, 0.345, 0.0), (1.08, 0.115, 0.03), (1.04, -0.115, 0.02), (0.96, -0.335, -0.02)]
LEN = [(0.52, 0.34, 0.25), (0.58, 0.38, 0.26), (0.54, 0.35, 0.25), (0.42, 0.27, 0.21)]


def build():
    OPT.update(el=12, az=6, lens=85, sep=11.5, fill=0.97, gamma=1.0, sky=0.7, amb=0.42, crease=0.12)
    stone, broken, black = stone_mats()
    blood = mat("Blood", 0.12, 0.3, red=True, sep=0.7, crease=False)
    irons = chisel_mats()

    # 깎이는 왼팔: 손바닥이 이쪽, 손가락은 힘없이 벌어져 굽었다
    RL = np.stack([unit([-0.10, -0.06, 1]), unit([-1, 0, -0.10]), [0, 1.0, 0]], 1)
    RL[:, 2] = unit(np.cross(RL[:, 1], RL[:, 0]))
    WL = A(-0.72, 0.0, 2.62)
    S = 1.18
    fl = [finger(KN[0], 0, LEN[0], (20, 26, 18), 0.16), finger(KN[1], 0, LEN[1], (14, 20, 14), 0.04),
          finger(KN[2], 0, LEN[2], (26, 34, 22), -0.06), finger(KN[3], 0, LEN[3], (40, 44, 26), -0.18)]
    tl = [A(0.22, 0.30, -0.06), A(0.52, 0.66, -0.16), A(0.80, 0.86, -0.26), A(1.04, 0.96, -0.40)]

    # 깎는 오른팔: 새끼 쪽으로 정 끝이 나온다
    d = unit([-0.80, 0.04, -0.50])                                                # 정이 나아가는 쪽
    tip = WL + A(0.02, -0.12, -0.02)
    yr = -d
    xr = unit(np.cross(yr, [0, 1.0, 0]))
    zr = np.cross(xr, yr)
    RR = np.stack([xr, yr, zr], 1)
    grip = tip - d * 1.62                                                          # 주먹 가운데(자루 위)
    loc = A(1.02, 0.0, -0.33)                                                      # 국소에서 자루가 지나는 곳
    WR = grip - RR @ loc * S
    fr = [finger(KN[k], 0, [l * (1.0, 0.95, 0.96, 1.0)[k] for l in LEN[k]], (62, 92, 58)) for k in range(4)]
    tr = [A(0.24, 0.32, -0.10), A(0.52, 0.58, -0.34), A(0.86, 0.52, -0.62), A(1.06, 0.26, -0.74)]

    base_r = A(2.30, 0.10, 0.6)
    base_l = A(-0.66, 0.05, 0.5)

    def fleft(P):
        Q = (P - WL) @ RL / S
        h = hand(Q, fl, tl) * S
        arm = chain(P, [WL + A(0, 0, 0.1), WL + A(0.02, 0, -0.55), WL + A(0.04, 0.03, -1.25), base_l], (0.33, 0.37, 0.50, 0.60), 0.1)
        return smin(h, arm, 0.16)

    def fright(P):
        Q = (P - WR) @ RR / S
        h = hand(Q, (), tr) * S
        el = WR - RR[:, 0] * 1.0
        arm = chain(P, [WR + RR[:, 0] * 0.1, WR - RR[:, 0] * 0.4, el, base_r], (0.34, 0.37, 0.50, 0.62), 0.1)
        return smin(h, arm, 0.16)

    def fbase(P):
        b = box(P, (2.30, 1.0, 0.62), 0.04, at=(0.75, 0.15, 0.55))
        b = planes(P, b, [((-1, -0.25, 0.75), 1.42), ((1, -0.35, 0.55), 2.85), ((0.1, -1, 0.5), 1.0), ((-0.5, -1, 0.1), 1.25),
                          ((0.7, -1, 0.05), 2.02), ((0.25, -0.5, 1), 1.36), ((-0.2, 0.2, 1), 1.02)])
        return b

    # 손목의 깎인 자리: 위는 평평하게 잘리고 아래는 비스듬히 파인 쐐기
    nc = WL + A(0.06, -0.15, 0.0)

    def wedge(P):
        """오른쪽 앞으로 벌어지는 쐐기(꼭짓점이 손목 속)"""
        q = P - nc
        up = q @ unit([-0.28, 0.10, 1.0]) - 0.16
        dn = q @ unit([-0.42, 0.22, -1.0]) - 0.10
        return np.maximum(up, dn) + 0.05 * fbm3(P, 3.0, 8, 3)

    def f(P):
        b = fbase(P) + 0.06 * fbm3(P, 1.4, 4, 3)
        return np.minimum(np.maximum(smin(fleft(P), b, 0.30), -wedge(P)), smin(fright(P), b, 0.30))

    def pick(V):
        return (np.abs(wedge(V)) < 0.035) & (V[:, 0] < -0.1) & (V[:, 2] > 1.6)

    def disp(V):
        low = 1 - sstep(0.9, 2.3, V[:, 2])                                         # 밑동은 거칠게 남은 정 자국, 손은 곱게
        low = np.maximum(low, np.where(pick(V), 0.8, 0))
        return scoops(V, 0.42, 0.10, 3) * low + scoops(V, 0.24, 0.014, 9) * (1 - low) + 0.008 * fbm3(V, 5.0, 2, 3)

    sdf("Statue", f, (-2.4, -1.3, -0.1), (3.4, 1.5, 5.3), 0.020, stone, disp=disp, m2=broken, pick=pick)
    # 주먹 쥔 손가락은 하나씩 따로 빚어 사이 선이 또렷하게
    for k, pts in enumerate(fr):
        pts = [p + A(0, (0.03, 0.01, -0.01, -0.03)[k], 0) for p in pts]
        sdf("Grip%d" % k, lambda P: digit(P, pts, (1.0, 1.04, 0.98, 0.86)[k], (0.140, 0.128, 0.124, 0.112)) * S, (0.6, -0.8, -1.2), (2.2, 0.8, 0.5), 0.018, stone,
            disp=lambda V: scoops(V, 0.3, 0.012, k), R=RR * S, at=WR)
    chisel(tip, -d, 3.35, irons[:2] + (irons[0],), w=0.155, side=(0, 1, 0))

    # 깎인 자리에서 배어 흐르는 붉은 줄기 하나
    q = spline([(-0.66, -0.36, 2.50), (-0.62, -0.42, 2.36), (-0.60, -0.43, 2.10), (-0.64, -0.46, 1.84), (-0.60, -0.50, 1.60), (-0.62, -0.54, 1.40)], 70)
    tube("Blood", q, np.interp(np.linspace(0, 1, 70), [0, 0.1, 0.5, 0.82, 0.94, 1], [0.04, 0.075, 0.045, 0.06, 0.085, 0.02]), blood, n=14)
    for k, (x, y, z, r) in enumerate(((0.30, -0.5, 2.25, 0.15), (0.02, -0.75, 1.92, 0.10), (0.52, -0.6, 1.72, 0.10), (0.25, -1.0, 1.36, 0.17), (0.85, -0.9, 1.30, 0.13),
                                      (-1.75, -0.9, 0.12, 0.24), (3.05, -0.7, 0.12, 0.20), (-1.35, -1.25, 0.08, 0.14))):
        shard("Chip%d" % k, (x, y, z), r, stone, 40 + k)
