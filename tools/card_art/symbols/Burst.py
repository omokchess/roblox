# -*- coding: utf-8 -*-
"""종베기 — 위에서 아래로 둘로 쪼개진 통나무 그루터기와 땅의 금"""
import numpy as np
from carve import A, cells, ink_mat, sdf, shard, stone_mats
from lib import OPT, grid, fbm3, mat, mesh, noise3, rot, spline, sstep, tube, unit

H = 2.35


def jag(P):
    """쪼개진 면의 좌우 자리: 결을 따라 세로로 길게 찢긴다"""
    y, z = P[:, 1], P[:, 2]
    return 0.13 * noise3(np.stack([y * 2.4, z * 0.35, y * 0], -1), 1, 3) + 0.08 * noise3(np.stack([y * 7.0, z * 0.7, y * 0], -1), 1, 6) + 0.06 * noise3(np.stack([y * 0.5, z * 1.6, y * 0], -1), 1, 9)


def build():
    OPT.update(el=25, az=-12, lens=75, sep=11.5, fill=0.97, gamma=1.0, sky=0.75, amb=0.42, crease=0.12)
    bark = mat("Bark", 0.40, 0.9, hd=True, sep=0.95)
    wood = mat("Wood", 0.80, 0.85, hd=True, sep=0.9)
    sap = mat("Band", 0.36, 0.8, hd=True, red=True, sep=0.8, crease=False)
    black = ink_mat()
    stone = stone_mats()[0]

    def rad(P):
        a = np.arctan2(P[:, 1], P[:, 0])
        z = P[:, 2]
        root = sstep(0.95, 0.0, z) ** 1.6
        lobes = 0.62 * np.clip(np.cos(a * 5 + 0.7 + 0.5 * np.sin(a * 2)), 0, 1) ** 1.6 + 0.16
        c = np.stack([np.cos(a), np.sin(a), a * 0], -1)
        ridge = np.abs(noise3(np.stack([c[:, 0] * 6.5, c[:, 1] * 6.5, z * 0.9], -1), 1, 5))       # 세로로 갈라진 껍질 골
        ridge = 0.14 * np.minimum(ridge * 2.2, 1) + 0.05 * np.abs(noise3(np.stack([c[:, 0] * 14, c[:, 1] * 14, z * 2.6], -1), 1, 8))
        return 1.18 + 0.07 * noise3(c, 1.5, 2) + root * lobes + ridge

    top = lambda P: H + 0.05 * noise3(P * [1, 1, 0], 1.3, 4) + 0.10 * P[:, 0]

    for s, nm, tl, dx in ((-1, "L", -11, -0.12), (1, "R", 13, 0.14)):
        def f(P):
            r = np.hypot(P[:, 0], P[:, 1])
            g = np.maximum((r - rad(P)) * 0.75, P[:, 2] - top(P))
            g = np.maximum(g, -P[:, 2] - 0.02)
            return np.maximum(g, -s * (P[:, 0] - jag(P)))

        def pick(V):
            r = np.hypot(V[:, 0], V[:, 1])
            return (V[:, 2] > top(V) - 0.03) | ((np.abs(V[:, 0] - jag(V)) < 0.03) & (r < 1.12))

        def disp(V):
            r = np.hypot(V[:, 0] - 0.05, V[:, 1] + 0.08)
            on = V[:, 2] > top(V) - 0.03
            ring = np.abs(np.sin(r * 15 + 1.6 * noise3(V * [1, 1, 0], 1.4, 7))) ** 4
            return np.where(on & (r < 1.15), 0.045 * ring, 0)

        def hd(V, N):
            """껍질·쪼개진 면은 결 따라 위아래로, 마구리는 나이테 따라 둥글게"""
            up = np.abs(N[:, 2:3]) > 0.7
            c = np.stack([-(V[:, 1] + 0.08), V[:, 0] - 0.05, V[:, 0] * 0], -1)
            return np.where(up, c, A(0, 0, 1) + 0.12 * np.stack([noise3(V, 1.5, 3), noise3(V, 1.5, 6), V[:, 0] * 0], -1))

        R = rot((0, 1, 0), tl)
        piv = A(s * 1.25, 0, 0)
        at = piv - R @ piv + A(dx, 0, 0)
        lo, hi = ((-2.2, -2.2, -0.1), (0.35, 2.2, 2.7)) if s < 0 else ((-0.35, -2.2, -0.1), (2.2, 2.2, 2.7))
        sdf("Half" + nm, f, lo, hi, 0.0195, bark, disp=disp, m2=wood, pick=pick, hd=hd, R=R, at=at)
        # 쪼개진 면에서 일어난 나뭇가시(y, z, 길이, 바깥으로)
        for k, (y, z, l, o) in enumerate(((-0.75, 1.9, 0.62, 0.30), (-0.30, 2.15, 0.55, 0.22), (-0.95, 1.2, 0.60, 0.26)) if s < 0 else ((-0.60, 2.1, 0.60, 0.25), (-0.95, 1.55, 0.62, 0.32), (-0.2, 1.8, 0.5, 0.25))):
            b = A(jag(A(0, y, z)[None])[0], y, z)
            d = unit(A(-s * o, -0.25, 1.0))
            tube("Sp%s%d" % (nm, k), np.array([b + d * l * u - A(-s * 0.06, 0, 0) * np.sin(np.pi * u) for u in np.linspace(-0.25, 1, 12)]) @ R.T + at, np.linspace(0.075, 0.005, 12), wood, n=6, hd="v", flat=0.5)
        th = np.linspace(-np.pi, np.pi, 420)[None]
        zb = 1.42 + np.linspace(-0.17, 0.17, 16)[:, None] + 0.04 * np.sin(th * 3)
        u = np.stack([np.cos(th) + 0 * zb, np.sin(th) + 0 * zb, zb], -1)
        rb = rad(u.reshape(-1, 3)).reshape(zb.shape)
        rb = np.maximum(rb, sum(np.roll(rb, i, 1) for i in range(-6, 7)) / 13) + 0.05
        B = np.stack([rb * np.cos(th), rb * np.sin(th), zb], -1)
        grid("Band" + nm, B @ R.T + at, sap, hd="u", solid=0.03, keep=s * (B[..., 0] - jag(B.reshape(-1, 3)).reshape(zb.shape)) > 0.02)
    # 땅의 금: 그루터기 밑에서 앞뒤로 갈라진다(손 좌표, 폭)
    for k, (pts, w) in enumerate((([(0.0, 1.6), (0.02, -0.4), (0.10, -1.35), (-0.10, -1.75), (0.16, -2.15), (0.02, -2.60), (0.20, -3.05)], 0.24),
                                  ([(0.12, -2.12), (0.55, -2.30), (0.72, -2.58), (1.15, -2.72)], 0.10), ([(-0.08, -1.75), (-0.52, -1.98), (-0.70, -2.30), (-1.15, -2.42)], 0.11),
                                  ([(0.03, -2.58), (-0.30, -2.78), (-0.42, -3.0)], 0.07))):
        p = np.asarray(pts, np.float64)
        t = np.linspace(0, len(p) - 1, (len(p) - 1) * 8 + 1)
        q = np.stack([np.interp(t, range(len(p)), p[:, c]) for c in (0, 1)], -1)
        q += 0.03 * np.stack([noise3(np.stack([t * 2, t * 0 + k, t * 0], -1), 1, c) for c in (1, 2)], -1)
        d = unit(np.gradient(q, axis=0))
        ww = w * 0.5 * np.linspace(1, 0.03, len(t)) * (1 + 0.35 * noise3(np.stack([t * 3, t * 0, t * 0 + k], -1), 1, 5))
        a, b = (np.column_stack([q + g * ww[:, None] * np.stack([-d[:, 1], d[:, 0]], -1), 0 * t + 0.006 + 0.001 * k]) for g in (1, -1))
        mesh("Crack%d" % k, np.vstack([a, b]), [(i, i + 1, len(t) + i + 1, len(t) + i) for i in range(len(t) - 1)], black, smooth=False)
    for k, (x, y, z, r, m) in enumerate(((0.62, -2.0, 0.08, 0.14, stone), (-0.45, -2.6, 0.07, 0.11, stone), (-1.75, -1.6, 0.06, 0.12, wood), (1.75, -1.7, 0.06, 0.12, wood), (0.05, -0.6, 3.15, 0.10, wood), (0.32, -0.6, 2.95, 0.07, wood), (-0.22, -0.5, 3.35, 0.07, wood))):
        if m is stone:
            shard("Chip%d" % k, (x, y, z), r, m, 60 + k)
        else:
            u = unit(A(0.6, -0.4, 0.5 if z > 1 else 0.05) * A((-1) ** k, 1, 1))
            tube("Chip%d" % k, np.array([A(x, y, z) + u * r * 2.2 * v for v in np.linspace(-1, 1, 8)]), np.array([0.1, 0.5, 0.8, 1, 0.9, 0.7, 0.4, 0.05]) * r * 0.6, m, n=6, hd="v", flat=0.6)
