# -*- coding: utf-8 -*-
"""Cresc. al forte — 점점 커지는 소리의 물결에 줄이 모두 끊어지며 터져 나가는 바이올린(목·스크롤·줄감개는 게임 바이올린 그대로, 몸통은 같은 윤곽을 조각낸 것)"""
import numpy as np
from gear import A, back, black, compact, px, shot, stroke, weapon
from lib import OPT, RH, RW, grid, grid_faces, mat, mesh, noise3, rot, spline, sstep, tube, unit

# models/weapons/hq_Violin.py 의 몸통 윤곽(오른쪽 반) 그대로
HALF = [(0.0, -0.21), (0.12, -0.222), (0.22, -0.265), (0.29, -0.345), (0.318, -0.445), (0.312, -0.55), (0.294, -0.615), (0.282, -0.652), (0.288, -0.675),
        (0.258, -0.678), (0.228, -0.69), (0.21, -0.725), (0.203, -0.79), (0.207, -0.855), (0.222, -0.898), (0.25, -0.918), (0.290, -0.925),
        (0.30, -0.965), (0.34, -1.005), (0.368, -1.06), (0.386, -1.135), (0.386, -1.255), (0.356, -1.37), (0.29, -1.462), (0.19, -1.526), (0.08, -1.552), (0.0, -1.558)]
HY, HX = np.array([p[1] for p in HALF])[::-1], np.array([p[0] for p in HALF])[::-1]
# 조각의 씨(x, z)와 튄 만큼(dx, dy 앞으로, dz), 돌아간 각(축별)
BITS = [((0.20, -0.42), (0.022, 0.02, 0.016), (1.5, -2, 2)), ((-0.20, -0.42), (-0.022, 0.02, 0.014), (1.5, 2, -2)),
        ((0.01, -0.78), (0.012, 0.05, 0.012), (-3, 4, 4)), ((0.25, -0.80), (0.034, 0.03, 0.00), (1, -3, 2)),
        ((-0.25, -0.88), (-0.036, 0.03, -0.006), (-1, 3, -2)), ((0.02, -1.02), (-0.010, 0.05, -0.012), (3, -4, -4)),
        ((0.22, -1.32), (0.028, 0.02, -0.028), (-1.5, -2, -3)), ((-0.22, -1.32), (-0.026, 0.02, -0.030), (-1.5, 2, 3))]


def cell(x, z):
    """어느 조각인지: 나뭇결(z)을 따라 길게 찢긴 들쭉날쭉한 경계"""
    n = noise3(np.stack([x * 34, z * 3.0, 0 * x], -1), 1, 3)
    zz = z + 0.055 * n
    xx = x + 0.03 * noise3(np.stack([x * 6, z * 9, 0 * x + 5], -1), 1, 4)
    d = np.stack([np.hypot((xx - s[0][0]) * 1.15, (zz - s[0][1]) * 0.85) * (2.5 if i in (2, 5) else 1) for i, s in enumerate(BITS)], -1)
    return d.argmin(-1)


def build():
    OPT.update(el=6, az=0, lens=75, sep=11.0, ground=False, fill=0.95, gamma=0.95, sky=0.9, amb=0.45, zj=0.02, crease=0.12)
    RR = rot((0, 1, 0), 11) @ rot((0, 0, 1), 180)                       # 앞면이 보는 쪽으로, 목이 오른쪽 위로
    S = lambda p: np.asarray(p, np.float64) @ RR.T
    ax = RR @ A(0, 0, 1.0)
    top = mat("Top", 0.80, 0.4, 0.15, axis=RR @ A(1, 0.25, 0.12), sep=0.95)
    raw = mat("Raw", 0.35, 0.9, axis=RR @ A(1, 0, 0.1), sep=0.9)
    maple = mat("Maple", 0.46, 0.35, 0.2, axis=ax, sep=0.85)
    backm = black("Back", 1.0)                                       # 빈 울림통 속은 먹
    ebony = mat("Ebony", 0.07, 0.25, 0.3, axis=ax, sep=0.85, crease=False)
    silver = mat("Silver", 0.8, 0.3, 0.6, axis=ax, sep=0.8, line=0.6)
    pale = mat("Pale", 0.9, 0.6, axis=ax, sep=0.8)
    cord = black("String", 0.55)
    red = mat("RedString", 0.0, 1.0, red=True, crease=False, line=0.75)
    ink = black("FHole", 0.2)

    def move(i, P, k=1.0):
        c = A(BITS[i][0][0], 0.1, BITS[i][0][1])
        d, e = BITS[i][1:]
        Q = rot((0, 0, 1), e[2] * k * 0.5) @ rot((0, 1, 0), e[1] * k) @ rot((1, 0, 0), e[0] * k)
        return (P - c) @ Q.T + c + A(*d) * k

    # 앞판·뒤판: 같은 윤곽의 볼록한 판을 조각마다 따로 움직인다
    z = np.linspace(-1.556, -0.212, 520)[:, None]
    s = np.linspace(-1, 1, 260)[None]
    hw = np.interp(z, HY, HX)
    X, Z = s * hw, z + 0 * s
    rim = np.maximum(np.abs(s), np.maximum(sstep(-1.30, -1.56, z), sstep(-0.46, -0.20, z)) ** 1.5 + 0 * s)
    arch = np.cos(np.pi / 2 * np.minimum(1, rim) ** 1.6)
    F = grid_faces(*X.shape)
    for nm, Y, k, mt, sd in (("T", 0.085 + 0.045 * arch, 1.0, top, 0.016), ("B", -0.08 - 0.035 * arch, 0.8, backm, -0.016)):
        P = np.dstack([X, Y, Z]).reshape(-1, 3)
        c = cell(X, Z).ravel() if nm == "T" else (Z.ravel() > -0.80).astype(int) * 0 + np.where(Z.ravel() + 0.06 * noise3(np.stack([X.ravel() * 30, Z.ravel() * 2, 0 * X.ravel()], -1), 1, 8) > -0.86, np.where(X.ravel() > 0, 0, 1), np.where(X.ravel() > 0.02, 6, 7))
        for i in np.unique(c):
            V, G = compact(move(i, P, k), F[(c[F] == i).all(1)])
            o = mesh("%s%d" % (nm, i), S(V), G, mt, solid=sd)
            o.data.materials.append(raw)
            o.modifiers["S"].material_offset_rim = 1
    # 옆판: 둘레를 따라 도는 얇은 띠, 앞판 조각과 같이 튄다(가운데 둘은 옆판이 없다)
    ol = np.array(HALF + [(-x, y) for x, y in HALF[::-1][1:-1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([ol, ol[:1]]), axis=0), axis=1))])
    t = np.linspace(0, d[-1], 900)
    rx, rz = (np.interp(t, d, np.append(ol[:, j], ol[0, j])) * (0.975 if j == 0 else 1) for j in (0, 1))
    y = np.linspace(-0.076, 0.08, 24)[:, None]
    P = np.dstack([rx + 0 * y, y + 0 * rx, rz + 0 * y])
    side = np.where(rz > -0.66, np.where(rx > 0, 0, 1), np.where(rz > -1.04, np.where(rx > 0, 3, 4), np.where(rx > 0, 6, 7)))
    G = grid_faces(*P.shape[:2])
    ci = (side + 0 * y.astype(int)).ravel()
    for i in np.unique(side):
        V, H = compact(move(i, P.reshape(-1, 3), 0.95), G[(ci[G] == i).all(1)])
        mesh("Rib%d" % i, S(V), H, maple, solid=0.012)
    # 퍼플링(가장자리를 따라 도는 검은 줄)
    q = np.stack([rx * 0.90, 0 * rx, -0.88 + (rz + 0.88) * 0.945], -1)
    h = np.interp(q[:, 2], HY, HX)
    q[:, 1] = 0.085 + 0.045 * np.cos(np.pi / 2 * np.minimum(1, np.abs(q[:, 0]) / h) ** 1.6) + 0.003
    ci = cell(q[:, 0], q[:, 2])
    st = np.nonzero(np.diff(ci, prepend=-1, append=-1))[0]
    for a, b in zip(st[:-1], st[1:]):
        if b - a > 4:
            tube("Pu%d" % a, S(move(ci[a], q[a:b])), 0.006, ink, n=6)
    # f 구멍: 조각과 함께 갈라져 옮겨 간다
    FP = spline([(0.070, -0.742), (0.083, -0.722), (0.098, -0.742), (0.098, -0.775), (0.112, -0.845), (0.130, -0.905), (0.140, -0.960), (0.152, -0.998), (0.172, -0.998), (0.172, -0.972)], 120)
    for sx in (1, -1):
        q = np.stack([sx * FP[:, 0], 0 * FP[:, 0], FP[:, 1]], -1)
        h = np.interp(q[:, 2], HY, HX)
        q[:, 1] = 0.085 + 0.045 * np.cos(np.pi / 2 * np.minimum(1, np.abs(q[:, 0]) / h) ** 1.6) + 0.004
        ci = cell(q[:, 0], q[:, 2])
        w = np.interp(np.linspace(0, 1, 120), [0, 0.12, 0.25, 0.5, 0.75, 0.88, 1], [0.020, 0.013, 0.010, 0.017, 0.010, 0.013, 0.022])
        st = np.nonzero(np.diff(ci, prepend=-1, append=-1))[0]
        for a, b in zip(st[:-1], st[1:]):
            if b - a > 4:
                tube("F%d_%d" % (sx, a), S(move(ci[a], q[a:b])), w[a:b], ink, n=8)

    # 목·지판·줄감개·스크롤: 게임 모델 그대로, 몸통에서 뽑혀 조금 위로
    up = A(0.0, 0.03, 0.07)
    weapon("Violin_Off", dict(ViolinMaple=maple, ViolinEbony=ebony, ViolinSilver=silver), RR @ rot((0, 1, 0), 3), at=S(up), warp=lambda V, k: A(0, 0, -0.10) + V * A(1.12, 1, 0.86),
           keep=lambda V, k: (V[:, 2] > -0.23) & ((V[:, 1] > 0.0) | (V[:, 2] > -0.16)) if k == "ViolinMaple" else (V[:, 2] > 0.25) | ((V[:, 2] > -0.70) & (np.abs(V[:, 0]) < 0.072) & (V[:, 1] > 0.12) & (k == "ViolinEbony")))
    # 튕겨 나간 줄걸이판과 줄받침
    Rt = rot((0, 1, 0), -24) @ rot((1, 0, 0), 20)
    c0 = A(0, 0.16, -1.28)
    weapon("Violin_Off", dict(ViolinEbony=ebony), RR, warp=lambda V, k: (V - c0) @ Rt.T + c0 + A(0.03, 0.30, -0.10), name="Tail",
           keep=lambda V, k: (np.abs(V[:, 0]) < 0.075) & (V[:, 2] < -1.15) & (V[:, 2] > -1.40) & (V[:, 1] > 0.135))
    Rb = rot((0, 1, 0), 38) @ rot((1, 0, 0), 62)
    c1 = A(0, 0.17, -0.91)
    weapon("Violin_Off", dict(ViolinBridge=pale), RR, warp=lambda V, k: (V - c1) @ Rb.T * 1.25 + c1 + A(0.03, 0.45, 0.03), name="Br", keep=lambda V, k: V[:, 2] > -1.0)

    # 끊어진 줄 넷: 줄머리 쪽과 줄걸이판 쪽이 저마다 튕겨 말린다(손 좌표 x, y, z — 바이올린 자리)
    def whip(nm, pts, r0, turns, m, hand=1, r=0.009):
        p = spline(pts, 70)
        e, dr = p[-1], unit(p[-1] - p[-3])
        a0 = np.arctan2(dr[2], dr[0]) - hand * np.pi / 2
        t = np.linspace(0, turns * 2 * np.pi, 80)
        rr = r0 * (1 - 0.80 * t / t[-1])
        c = e - r0 * A(np.cos(a0), 0, np.sin(a0))
        cu = c + np.stack([rr * np.cos(a0 + hand * t), -0.03 * t / 6, rr * np.sin(a0 + hand * t)], -1)
        q = np.vstack([p, cu[1:]])
        tube(nm, S(q), np.interp(np.linspace(0, 1, len(q)), [0, 0.8, 1], [r, r, r * 0.6]), m, n=8)
    n0 = lambda x: (x, 0.25, 0.30)
    whip("U0", [n0(0.03), (0.07, 0.36, 0.10), (0.22, 0.46, 0.12), (0.38, 0.5, 0.14), (0.46, 0.5, 0.30)], 0.09, 1.6, red, 1, 0.012)
    whip("U1", [n0(0.01), (0.00, 0.40, 0.05), (0.10, 0.5, -0.06), (0.30, 0.5, -0.16), (0.50, 0.5, -0.10)], 0.085, 1.4, cord, 1)
    whip("U2", [n0(-0.01), (-0.06, 0.40, 0.10), (-0.24, 0.5, 0.02), (-0.40, 0.5, 0.10), (-0.44, 0.5, 0.26)], 0.09, 1.5, cord, -1)
    whip("U3", [n0(-0.03), (-0.10, 0.36, 0.24), (-0.26, 0.45, 0.28), (-0.36, 0.5, 0.46)], 0.085, 1.4, cord, -1)
    t0 = A(-0.01, 0.46, -1.24)
    whip("L0", [t0, t0 + A(-0.12, 0.06, 0.07), t0 + A(-0.32, 0.05, 0.06), t0 + A(-0.50, 0, -0.10)], 0.075, 1.5, cord, 1)
    whip("L1", [t0, t0 + A(0.10, 0.08, 0.06), t0 + A(0.28, 0.06, 0.05), t0 + A(0.48, 0, -0.12)], 0.075, 1.5, cord, -1)
    # 튀는 나뭇조각
    rng = np.random.default_rng(6)
    for k, (x, zz, ln, a) in enumerate(((0.36, -0.74, 0.12, 25), (-0.36, -0.80, 0.12, 160), (0.46, -0.34, 0.11, 35), (-0.62, -0.22, 0.12, 140))):
        d = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
        n = A(-d[2], 0, d[0])
        u = np.linspace(0, 1, 9)
        c = A(x, 0.3, zz) + np.outer(u * ln, d)
        ww = np.interp(u, [0, 0.15, 0.6, 1], [0.004, 0.020, 0.015, 0.001]) * (1 + 0.4 * rng.uniform(-1, 1, 9))
        grid("Chip%d" % k, S(np.stack([c + ww[:, None] * n, c - ww[:, None] * n])), top, smooth=False, solid=0.014)["noframe"] = 1
    f = shot()
    B = np.zeros((RH, RW))
    c = A(px(S(A(0, 0.2, -0.80)))[0][0], RH * 0.53)
    # 점점 커지는 소리: 안쪽은 짧고 가늘고 잔잔하게, 밖으로 갈수록 길고 굵고 거칠게 떤다
    for R, h, w, am in ((270, 13, 8, 0), (375, 21, 15, 3), (500, 29, 26, 8), (650, 36, 42, 14)):
        for sg in (1, -1):
            t = np.radians(np.linspace(-h, h, 160))
            q = R + am * np.sin(t * 26 + sg)
            stroke(B, c + np.stack([sg * q * np.cos(t), q * np.sin(t)], -1), w * np.sin(np.linspace(0.06, np.pi - 0.06, 50)) ** 0.7)
    f["black"] = B * back(f)
    return f
