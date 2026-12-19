# -*- coding: utf-8 -*-
"""못질 — 나무 기둥에 비스듬히 박힌 굵은 못, 벌어진 나뭇결"""
import numpy as np
from carve import A, frame_to, ink_mat
from Chorale import ribbon
from lib import OPT, fbm3, grid, grid_faces, mat, mesh, noise3, seg_dist, spline, tube, unit

W, D, H = 1.50, 1.0, 2.05      # 기둥 반폭·반깊이·반높이


def build():
    OPT.update(el=10, az=-14, lens=75, sep=11.5, ground=False, fill=0.97, gamma=1.0, sky=0.8, amb=0.45, crease=0.13)
    wood = mat("Wood", 0.86, 0.85, hd=True, sep=1.25)
    end = mat("End", 0.80, 0.85, hd=True, sep=0.9)
    iron = mat("Iron", 0.10, 0.36, 0.5, hd=True, sep=0.85)
    head = mat("Head", 0.20, 0.40, 0.5, axis=(0.3, 0.2, 1), sep=0.8)
    sap = mat("Rag", 0.34, 0.8, hd=True, red=True, sep=0.8, crease=False)
    black = ink_mat()

    # 옆면: 모를 조금 죽인 네모 기둥. 자리마다 세로로 결이 흐른다
    nu, nv = 1500, 900
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False)[None]                      # 0 = 앞(-y)
    t = np.linspace(0, 1, nv)[:, None]
    sx, cy = np.sin(th), -np.cos(th)
    e = 0.11
    r = (np.abs(sx / W) ** (1 / e) + np.abs(cy / D) ** (1 / e)) ** (-e)
    X, Y = r * sx, r * cy
    x0, y0 = X[0], Y[0]
    top = H + 0.16 * noise3(np.stack([x0 * 2.2, y0 * 2.2, x0 * 0], -1), 1, 3) - 0.10 * x0
    bot = -H + 0.22 * noise3(np.stack([x0 * 2.5, y0 * 2.5, x0 * 0 + 4], -1), 1, 5) + 0.18 * np.abs(noise3(np.stack([x0 * 9, y0 * 9, x0 * 0], -1), 1, 9))
    Z = bot + (top - bot) * t
    X, Y = np.broadcast_to(X, Z.shape).copy(), np.broadcast_to(Y, Z.shape).copy()
    T = np.broadcast_to(th, Z.shape)
    front = (np.abs(T) < 0.86) & (Y < -0.8 * D)
    # 벌어진 금: 못 자리에서 위아래로 잎새꼴(손 좌표: 높이, 가운데 x, 반폭)
    crk = np.array([(-2.6, 0.22, 0.10), (-1.75, 0.12, 0.10), (-1.20, 0.20, 0.13), (-0.70, 0.10, 0.20), (-0.25, 0.17, 0.30), (0.05, 0.16, 0.34), (0.40, 0.18, 0.28),
                    (0.95, 0.08, 0.15), (1.45, 0.18, 0.08), (1.95, 0.08, 0.030), (2.45, 0.1, 0.0)])
    c1, c2 = (spline(crk[:, [0, k]], 400) for k in (1, 2))
    cx = np.interp(Z, c1[:, 0], c1[:, 1]) + 0.035 * noise3(np.stack([0 * Z, 0 * Z, Z * 3.2], -1), 1, 12)
    cw = np.maximum(np.interp(Z, c2[:, 0], c2[:, 1], left=0, right=0), 0)
    # 결 좌표: 금이 벌어진 만큼 옆으로 밀려 휜다 + 옹이 하나
    g = np.where(front, X - cx, 9)
    grain = np.where(front, X - cw * np.exp(-np.abs(g) / 0.42) * np.sign(g) * 1.4, T * 1.22 + 5)
    knot = np.hypot((X - 1.0) / 0.8, (Z + 1.15) / 1.5)
    grain = grain + np.where(front, 0.16 * np.exp(-(knot / 0.35) ** 2) * np.sign(X - 1.0), 0)
    q = np.stack([grain * 7.0, Z * 0.35, Z * 0 + 2], -1)
    rib = np.abs(noise3(q, 1.0, 4)) * 0.6 + np.abs(noise3(q * [2.3, 1.4, 1], 1.0, 7)) * 0.4
    off = 0.055 * rib + 0.02 * fbm3(np.stack([X, Y, Z], -1), 1.2, 6)
    lip = np.where(front, 0.13 * np.exp(-((np.abs(g) - cw) / 0.13) ** 2) * np.clip(cw / 0.2, 0, 1), 0)   # 들린 가장자리
    n = unit(np.stack([np.sign(sx) * np.abs(sx) ** 5, np.sign(cy) * np.abs(cy) ** 5, sx * 0], -1))
    P = np.stack([X, Y, Z], -1) + n * (lip - off)[..., None]
    keep = ~(front & (np.abs(g) < cw))
    U = np.stack([X, Z], -1)
    for pts, w in (([(-0.62, 2.3), (-0.60, 1.8), (-0.68, 1.3), (-0.64, 0.8)], 0.050), ([(0.80, 2.3), (0.76, 1.7), (0.82, 1.2)], 0.045),
                   ([(-0.88, -2.4), (-0.84, -1.6), (-0.92, -1.1), (-0.85, -0.5)], 0.055)):
        dd, at = seg_dist(U, pts)
        keep &= ~(front & (dd < w * (1 - 0.9 * at)))
    # 빗금은 결을 따라 휘어 흐른다
    gx = np.gradient(grain, axis=1) / (np.gradient(X, axis=1) + 1e-6)
    gz = np.gradient(grain, axis=0) / (np.gradient(Z, axis=0) + 1e-6)
    slope = np.where(front, np.clip(-gz / np.where(np.abs(gx) < 0.2, 0.2, gx), -1.2, 1.2), 0)
    F = grid_faces(nv, nu, True)
    mesh("Post", P, F[keep.ravel()[F].all(1)], wood, hd=np.stack([slope, 0 * slope, 1 + 0 * slope], -1))
    grid("Core", (P * [0.90, 0.90, 0.97])[::30, ::15], black, cu=True)
    # 윗마구리: 나이테
    rr = np.linspace(0.001, 1, 90)[:, None]
    Q = np.stack([P[-1, :, 0] * rr, P[-1, :, 1] * rr, P[-1, :, 2] * rr + (1 - rr) * H], -1)
    rad = np.hypot(Q[..., 0] - 0.25, Q[..., 1] - 0.2)
    Q[..., 2] += 0.02 * np.sin(rad * 26 + 2 * noise3(Q, 1.5, 3)) + 0.03 * noise3(Q, 3.0, 8)
    grid("TopEnd", Q[:, ::3], end, cu=True, hd="u")

    # 못: 네모로 두들긴 대장간 못. 앞면 가운데에서 왼쪽 위로 비스듬히 나온다
    hole = A(0.12, -D * 0.80, 0.06)
    up = unit([-0.80, -0.30, 0.52])
    R = frame_to(up, (0.2, -1, 0.3))
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    sq = np.minimum(1 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))), 1.27)
    L = 2.60
    v = np.linspace(0, 1, 90)[:, None]
    ham = 1 + 0.07 * noise3(np.stack([np.cos(a) * 1.5 + 0 * v, np.sin(a) * 1.5 + 0 * v, v * 7 + 0 * a], -1), 1, 3)
    w = (0.14 + 0.10 * v) * sq * ham
    grid("Nail", np.stack([w * np.cos(a), w * np.sin(a), v * L + 0 * a], -1) @ R.T + hole, iron, cu=True, hd="u")
    # 못대가리: 망치 면 다섯이 남은 두툼한 장미 머리
    av = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    edge = 0.56 * (1 + 0.07 * np.sin(av * 5 + 0.4) + 0.05 * np.sin(av * 2))
    fac = [unit([0.30 * np.cos(b), 0.30 * np.sin(b), 1]) for b in np.radians([20, 95, 165, 235, 305])]
    rows = []
    for k in np.linspace(0, 1, 60):                                                # 밑면 → 옆 → 윗면
        s = 0.3 + 0.7 * k / 0.3 if k < 0.3 else (1.0 + 0.04 * np.sin((k - 0.3) / 0.15 * np.pi) if k < 0.45 else 1 - (k - 0.45) / 0.55)
        x, y = s * edge * np.cos(av), s * edge * np.sin(av)
        z = 0 * x - 0.02 + 0.10 * np.clip((k - 0.3) / 0.15, 0, 1)
        if k >= 0.45:
            z = np.maximum(np.min([(0.25 - f[0] * x - f[1] * y) / f[2] for f in fac], 0), 0.08)
        rows.append(np.stack([x, y, z], -1))
    grid("NailHead", np.array(rows) @ R.T + hole + up * (L - 0.04), head, cu=True)

    # 못대에 감아 묶은 붉은 헝겊
    t = np.linspace(0, 3.2 * 2 * np.pi, 220)
    tube("Wrap", np.stack([0.30 * np.cos(t), 0.30 * np.sin(t), 1.62 + 0.13 * t / (2 * np.pi)], -1) @ R.T + hole, 0.075, sap, n=12)
    e = hole + up * 1.80 + A(0.05, -0.34, -0.22)
    for k, p in enumerate((((-0.10, -0.08, -0.45), (0.04, -0.10, -0.95), (-0.14, -0.08, -1.45)), ((0.20, -0.06, -0.38), (0.12, -0.08, -0.76), (0.30, -0.06, -1.08)))):
        ribbon("Tail%d" % k, [e] + [e + A(*q) for q in p], 0.12, sap, tw=1.0 - 2.0 * k)
    # 튀어 오른 가시 셋
    for k, (x, z, dx, dz, l) in enumerate(((-0.16, 0.62, -0.45, 1, 0.75), (0.52, 0.40, 0.65, 1, 0.95), (0.46, -0.50, 0.7, -1, 0.8))):
        u = unit([dx, -0.55, dz])
        tube("Splint%d" % k, np.array([A(x, -D, z) + u * l * s_ + A(0, -0.10 * np.sin(np.pi * s_), 0) for s_ in np.linspace(0, 1, 12)]),
             np.linspace(0.085, 0.006, 12), wood, n=5, flat=0.4, hd="v")
