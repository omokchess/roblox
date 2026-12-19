# -*- coding: utf-8 -*-
"""던지기 — 바닥에 부딪혀 막 깨지는 약병, 튀는 액"""
import numpy as np
from carve import A, cap, chain, ell, sdf, smin
from lib import OPT, ball, grid_faces, lathe, mat, mesh, noise3, rot, seg_dist, spline, sstep, tube, unit

RB = 1.15
PROF = [(RB * np.sin(w), RB - RB * np.cos(w)) for w in np.linspace(0.03, 2.72, 60)] + [(0.40, 2.28), (0.33, 2.42), (0.31, 2.62), (0.31, 2.98)]


def build():
    OPT.update(el=15, az=0, lens=75, sep=11, fill=0.97, gamma=1.0, sky=0.95, amb=0.45, crease=0.15)
    glass = mat("Glass", 0.92, 0.12, 0.15, hd=True, sep=1.05, crease=False)
    rim = mat("Rim", 0.85, 0.2, 0.3, hd=True, sep=0.8)
    liq = mat("Liquid", 0.22, 0.18, 0.2, axis=unit([0.15, 0.2, 1]), sep=0.9, crease=False)
    cord = mat("Cord", 0.34, 0.75, hd=True, red=True, sep=0.75)
    cork = mat("Cork", 0.55, 0.9, axis=(0, 0, 1), sep=0.8)

    # 병: 왼쪽 위에서 날아와 오른쪽 아래로 부딪힌다
    R = rot((0, 1, 0), -24)
    at = A(0.42, 0, 0.12)
    p = np.asarray(PROF)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    u = np.linspace(0, s[-1], 760)
    q = np.stack([np.interp(u, s, p[:, k]) for k in (0, 1)], -1)
    for _ in range(40):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    n = 1300
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]
    P = np.stack([q[:, :1] * np.cos(a), q[:, :1] * np.sin(a), q[:, 1:] + 0 * a], -1)
    # 조각 나누기: 맞은 자리(바닥) 둘레로 촘촘한 씨앗
    rng = np.random.default_rng(7)
    seeds = []
    for zc, m, j in ((0.12, 3, 0.2), (0.42, 7, 0.6), (0.92, 8, 0.2), (1.45, 7, 0.9)):
        r = np.sqrt(max(RB ** 2 - (zc - RB) ** 2, 0))
        for k in range(m):
            w = 2 * np.pi * (k + j + rng.uniform(-0.22, 0.22)) / m
            seeds.append(A(r * np.cos(w), r * np.sin(w), zc + rng.uniform(-0.14, 0.14)))
    seeds = np.array(seeds + [A(0, 0, 2.7)])
    Q = P.reshape(-1, 3) + 0.05 * np.stack([noise3(P.reshape(-1, 3), 2.2, c) for c in (1, 2, 3)], -1)
    d = np.stack([np.linalg.norm(Q - c, axis=1) for c in seeds], -1)
    o = np.sort(d, 1)
    cell = d.argmin(1)
    gap = (o[:, 1] - o[:, 0])
    F = grid_faces(len(q), n, True)
    W0 = P.reshape(-1, 3)
    hd0 = (np.roll(P, -1, 1) - np.roll(P, 1, 1)).reshape(-1, 3)
    fc = cell[F]
    same = (fc == fc[:, :1]).all(1)
    imp = A(0.05, 0, 0.0)                                                         # 부딪힌 자리(병 좌표)
    last = len(seeds) - 1
    # 남은 병: 깨진 가장자리(손 좌표: 각, 높이)와 거기서 위로 뻗은 금 셋
    ea = np.radians([-180, -158, -140, -118, -101, -84, -66, -45, -28, -8, 20, 60, 100, 140, 180])
    eh = np.array([0.95, 1.35, 0.72, 1.22, 0.60, 1.05, 0.55, 1.30, 0.80, 1.25, 0.9, 1.2, 0.8, 1.2, 0.95])
    aw = np.broadcast_to((a + np.pi) % (2 * np.pi) - np.pi, P.shape[:2])
    body = P[..., 2] > np.interp(aw, ea, eh)
    U = np.stack([aw * 1.15, P[..., 2]], -1)
    for pts, w in (([(-1.69, 1.10), (-1.52, 1.38), (-1.70, 1.62), (-1.50, 1.95)], 0.045), ([(-0.90, 1.20), (-1.06, 1.50), (-0.88, 1.72)], 0.040), ([(-2.80, 1.25), (-2.62, 1.55), (-2.74, 1.80)], 0.040)):
        dd, tt = seg_dist(U, pts)
        body &= dd > w * (1 - 0.75 * tt)
    fb = F[body.ravel()[F].all(1)]
    mesh("Body", W0 @ R.T + at, fb, glass, hd=hd0 @ R.T, solid=0.05)
    for c in range(len(seeds)):
        S = seeds[c]
        wv = S @ R.T + at
        near = np.linalg.norm(S - imp)
        crack = 0.012 + 0.055 * sstep(1.9, 0.5, near)
        f = F[same & (fc[:, 0] == c) & (gap[F].min(1) > crack)]
        if not len(f) or S[2] > 1.1:
            continue
        out = unit(S - A(0, 0, 1.1))
        # 아래 조각은 튕겨 나가고, 위로 갈수록 제자리에 금만 간다
        k = sstep(1.35, 0.15, S[2])
        ow = out @ R.T
        mv = A(ow[0], ow[1] * 0.9, 0) * (0.5 + 1.25 * k) + A(0, 0, 0.05 + 0.42 * k * rng.uniform(0.3, 1.2))
        spin = rot(unit(rng.normal(size=3)), 62 * k * rng.choice([-1, 1]))
        V = (W0 - S) @ (spin @ R).T + wv + mv
        if c != last and k > 0.05 and wv[1] > 0.5:
            continue                                                              # 뒤쪽으로 간 조각은 물보라에 가린다
        used, inv = np.unique(f, return_inverse=True)
        mesh("Sh%02d" % c, V[used], inv.reshape(f.shape), glass, hd=(hd0 @ (spin @ R).T)[used], solid=0.045)
    top = A(0, 0, 2.98)
    t = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    for j, (zz, rr, w) in enumerate(((3.02, 0.36, 0.075), (2.62, 0.335, 0.045))):
        tube("Lip%d" % j, np.stack([rr * np.cos(t), rr * np.sin(t), 0 * t + zz], -1) @ R.T + at, w, rim, closed=True, n=20)

    # 튀는 액: 바닥에서 왕관처럼 솟은 혀와 떨어져 나간 방울(손 좌표)
    c0 = A(0.45, 0, 0.0)
    tongues = [((-1.0, -0.35), 2.05, 1.25, 0.16), ((-0.75, -0.8), 1.45, 0.55, 0.14), ((-0.25, -1.0), 1.35, 0.62, 0.15), ((0.35, -1.0), 1.40, 0.50, 0.14), ((0.85, -0.65), 1.65, 0.85, 0.15),
               ((1.0, -0.1), 2.05, 1.55, 0.17), ((0.85, 0.5), 1.70, 1.75, 0.14), ((-0.85, 0.45), 1.85, 1.70, 0.14), ((-1.0, 0.1), 2.6, 0.75, 0.10), ((1.0, -0.4), 2.75, 0.62, 0.10)]
    paths = []
    for (x, y), reach, h, w in tongues:
        dr = unit(A(x, y, 0))
        paths.append((spline([c0 + dr * 0.35 + A(0, 0, 0.10), c0 + dr * (0.35 + 0.45 * (reach - 0.35)) + A(0, 0, 0.18 + 0.34 * h), c0 + dr * (0.35 + 0.80 * (reach - 0.35)) + A(0, 0, 0.12 + 0.82 * h), c0 + dr * reach + A(0, 0, h)], 9), w))

    def f(P):
        r = np.hypot(P[:, 0] - c0[0], P[:, 1])
        ang = np.arctan2(P[:, 1], P[:, 0] - c0[0])
        edge = 1.45 + 0.22 * np.sin(ang * 3 + 1) + 0.16 * np.sin(ang * 7 + 2)
        g = np.maximum(np.abs(P[:, 2] - 0.05) - 0.06 - 0.05 * np.cos(r * 7) * sstep(1.5, 0.3, r), (r - edge) * 0.8)       # 고인 웅덩이
        for pts, w in paths:
            rs = np.interp(np.linspace(0, 1, 9), [0, 0.35, 0.75, 0.9, 1.0], [w * 1.9, w * 1.15, w * 0.55, w * 0.85, w * 0.75])
            g = smin(g, chain(P, pts, rs), 0.16)
        g = smin(g, ell(P, (c0[0] - 0.12, 0, 0.35), (0.80, 0.62, 0.95)), 0.2)
        return np.maximum(g, -P[:, 2])

    sdf("Splash", f, (-2.6, -1.9, -0.05), (3.5, 1.4, 2.2), 0.022, liq)
    for k, (x, y, z, r) in enumerate(((-1.95, -0.3, 1.62, 0.13), (-2.45, -0.3, 1.10, 0.10), (2.85, -0.2, 1.85, 0.13), (3.35, -0.4, 0.98, 0.11), (2.35, -0.3, 2.30, 0.09), (-1.50, -0.3, 2.10, 0.08),
                                      (-1.25, -1.6, 0.75, 0.10), (2.05, -1.5, 0.80, 0.10), (3.0, -0.9, 0.45, 0.08), (-2.35, -0.9, 0.45, 0.09))):
        dr = unit(A(x - c0[0], 0, 0.9 * z))
        tube("Drop%d" % k, np.array([A(x, y, z) + dr * r * v for v in np.linspace(1.0, -1.9, 16)]), np.interp(np.linspace(0, 1, 16), [0, 0.12, 0.32, 0.6, 1], [0.03, 0.7, 1.0, 0.55, 0.02]) * r, liq, n=20)

    # 튕겨 나간 코르크와 붉은 매듭 끈(한 곳만)
    up = R @ A(0, 0, 1)
    cp = R @ A(-0.10, 0, 3.62) + at
    Rk = rot((0, 1, 0), -58) @ rot((1, 0, 0), 20)
    lathe("CorkS", [(0.001, -0.26), (0.22, -0.26), (0.25, -0.22), (0.31, 0.20), (0.29, 0.26), (0.001, 0.26)], cork, n=60, R=Rk, at=cp)
    for j in range(3):
        tube("Cord%d" % j, np.stack([(0.37) * np.cos(t), 0.37 * np.sin(t), 0 * t + 2.40 + 0.085 * j], -1) @ R.T + at, 0.052, cord, closed=True, n=12)
    k0 = R @ A(0.10, -0.38, 2.48) + at
    for j, pts in enumerate(([k0, k0 + A(0.25, -0.12, 0.10), k0 + A(0.55, -0.1, 0.42), k0 + A(0.95, -0.05, 0.40), k0 + A(1.30, 0, 0.78)],
                             [k0, k0 + A(0.22, -0.14, -0.06), k0 + A(0.60, -0.1, 0.06), k0 + A(0.90, -0.05, -0.05), k0 + A(1.22, 0, 0.16)])):
        tube("Tail%d" % j, spline(pts, 60), np.interp(np.linspace(0, 1, 60), [0, 0.85, 1], [0.050, 0.045, 0.085]), cord, n=12)
    ball("Knot", k0, 0.10, cord, 20)
