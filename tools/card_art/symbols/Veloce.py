# -*- coding: utf-8 -*-
"""벨로체 — 바람에 휘말려 날아가는 악보 낱장들, 떨어져 나오는 음표"""
import numpy as np
from gear import A, back, basis, black, px, shot, stroke
from lib import OPT, RH, RW, ball, grid, mat, rot, spline, tube


class Sheet:
    """말리는 종이 한 장. phi = [(자리 0~1, 기운 각)] 을 잇는 휨(펼 수 있는 면이라 종이처럼 휜다), turn = 휘는 방향"""

    def __init__(self, c, R, w, h, phi, turn):
        self.c, self.R, self.w, self.h = A(*c), np.asarray(R), w, h
        a = np.radians(turn)
        self.ca, self.sa = np.cos(a), np.sin(a)
        e = (w * abs(self.ca) + h * abs(self.sa)) / 2
        self.t = np.linspace(-e, e, 400)
        p = np.radians(spline([(x, y) for x, y in phi], 400))
        q = np.interp(np.linspace(0, 1, 400), np.degrees(p[:, 0]), p[:, 1])
        dt = self.t[1] - self.t[0]
        self.T, self.N = np.cumsum(np.cos(q)) * dt, np.cumsum(np.sin(q)) * dt
        self.T -= self.T[200]
        self.N -= self.N[200]
        self.q = q

    def at(self, u, v, up=0.0):
        """u, v 는 종이 위 -0.5~0.5 → 장면"""
        x, y = np.asarray(u) * self.w, np.asarray(v) * self.h
        t, s = x * self.ca + y * self.sa, -x * self.sa + y * self.ca
        T, N, q = (np.interp(t, self.t, k) for k in (self.T, self.N, self.q))
        T, N = T - up * np.sin(q), N + up * np.cos(q)
        return np.stack([T * self.ca - s * self.sa, T * self.sa + s * self.ca, N], -1) @ self.R.T + self.c


def page(name, S, paper, ink, rows, seed, up):
    """종이 한 장과 그 위 오선·음표(앞면에만)"""
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 110), np.linspace(-0.5, 0.5, 140))
    wob = 0.006 * np.sin(v * 23 + seed) * (np.abs(u) > 0.49) + 0
    grid(name, S.at(u + wob, v), paper, solid=0.008)
    rng = np.random.default_rng(seed)
    lw, gap = 0.011 / S.h, 0.060 / S.h                        # 줄 굵기, 줄 사이
    uu = np.linspace(-0.43, 0.43, 90)
    n = 0

    def patch(U, V):
        nonlocal n
        grid("%sI%d" % (name, n), S.at(U, V, up), ink, smooth=False)
        n += 1

    def bar(u0, v0, u1, v1, du, dv):
        """가는 막대(끝점 둘, 반폭)"""
        k = np.linspace(0, 1, 14)
        patch(np.stack([u0 + (u1 - u0) * k - du, u0 + (u1 - u0) * k + du]), np.stack([v0 + (v1 - v0) * k - dv, v0 + (v1 - v0) * k + dv]))
    for r in range(rows):
        vc = 0.5 - (r + 0.62) / (rows + 0.25)
        for j in range(-2, 3):
            patch(np.stack([uu, uu]), vc + j * gap + np.stack([0 * uu - lw, 0 * uu + lw]))
        for x in (-0.43, 0.0, 0.43):
            bar(x, vc - 2 * gap, x, vc + 2 * gap, 0.007 / S.w, 0)
        xs = np.array([-0.33, -0.22, -0.11, 0.10, 0.21, 0.32]) + rng.uniform(-0.012, 0.012, 6)
        ys = vc + gap * rng.integers(-3, 3, 6) * 0.5
        a = np.linspace(0, 2 * np.pi, 26)
        for x, y in zip(xs, ys):
            k = np.linspace(0.02, 1, 4)[:, None]
            patch(x + k * (0.046 * np.cos(a) + 0.008 * np.sin(a)) / S.w, y + k * (0.034 * np.sin(a) + 0.010 * np.cos(a)) / S.h)
            bar(x + 0.042 / S.w, y, x + 0.042 / S.w, y + 0.20 / S.h, 0.009 / S.w, 0)
        for i in ((0, 1, 2), (3, 4, 5)) if r % 2 == 0 else ((0, 1), (3, 4, 5)):
            p, q = i[0], i[-1]
            bar(xs[p] + 0.034 / S.w, ys[p] + 0.205 / S.h, xs[q] + 0.052 / S.w, ys[q] + 0.205 / S.h, 0, 0.021 / S.h)


def note(name, at, s, tilt, m, kind):
    """날아가는 음표: 기운 타원 머리, 기둥, 꼬리(또는 이은 들보)"""
    R = rot((0, 1, 0), tilt) @ rot((0, 0, 1), 12)
    w = lambda p: np.asarray(p, np.float64) * s @ R.T + A(*at)
    heads = [0.0] if kind != "pair" else [0.0, 0.92]
    for k, x in enumerate(heads):
        dz = 0.16 * k
        o = ball("%sH%d" % (name, k), (0, 0, 0), 1.0, m, 18, sq=(0.25, 0.13, 0.175))
        V = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3) @ rot((0, 1, 0), -22).T + A(x, 0, dz)
        o.data.vertices.foreach_set("co", w(V).astype(np.float32).ravel())
        tube("%sS%d" % (name, k), w([(x + 0.215, 0, dz + 0.05), (x + 0.215, 0, dz + 0.5), (x + 0.215, 0, dz + 1.02)]), 0.036 * s, m, n=8)
    if kind == "pair":
        k = np.linspace(0, 1, 12)
        for dz in (0.0, -0.22):
            top = np.stack([0.18 + 0.99 * k, 0 * k, 1.05 + dz + 0.16 * k], -1)
            grid("%sB%g" % (name, dz), np.stack([w(top), w(top - A(0, 0, 0.13))]), m, smooth=False, solid=0.03)
    elif kind == "flag":
        c = spline([(0.215, 0, 1.02), (0.26, 0, 0.80), (0.46, 0, 0.62), (0.56, 0, 0.40), (0.47, 0, 0.14)], 40)
        wd = np.interp(np.linspace(0, 1, 40), [0, 0.2, 0.6, 1], [0.16, 0.13, 0.085, 0.006])
        grid(name + "F", np.stack([w(c), w(c - np.stack([0 * wd, 0 * wd, wd], -1))]), m, smooth=False, solid=0.03)


def build():
    OPT.update(el=8, az=0, lens=75, sep=11.5, ground=False, fill=0.93, gamma=1.25, amb=0.6, sky=0.5, sun=2.6, zj=0.03, crease=0.2)
    ink = black("Ink", 0.15)
    paper = mat("Paper", 0.92, 0.85, axis=(0.5, 0.1, 1), sep=1.0)
    paper2 = mat("Paper2", 0.80, 0.85, axis=(1, 0.1, 0.4), sep=1.0)
    nt = black("Note", 0.5)
    red = mat("Red", 0.0, 1.0, red=True, crease=False, line=0.5)
    # 가운데 큰 장: 왼아래에서 감아 올라가며 오른위 귀가 뒤로 말림
    R0 = basis(A(-0.10, -1.0, 0.22), A(0.96, -0.10, 0.34))
    page("P0", Sheet((-0.12, 0, 0.05), R0, 1.75, 2.15, [(0, 62), (0.18, 30), (0.42, -22), (0.62, -20), (0.80, 28), (0.92, 80), (1, 128)], 38), paper, ink, 4, 1, 0.012)
    # 왼쪽 위로 젖혀진 작은 장, 오른쪽 아래에서 말려 오르는 장(둘 다 뒤)
    R1 = basis(A(0.30, -1.0, 0.10), A(0.86, 0.30, -0.42))
    page("P1", Sheet((-1.40, 0.9, 0.62), R1, 1.15, 1.45, [(0, -60), (0.25, -22), (0.55, 20), (0.8, 24), (1, -40)], 70), paper2, ink, 3, 2, 0.012)
    R2 = basis(A(-0.35, -1.0, -0.05), A(0.80, -0.20, 0.56))
    page("P2", Sheet((1.30, 0.8, -0.62), R2, 1.20, 1.50, [(0, -95), (0.2, -40), (0.45, 6), (0.75, 26), (1, 50)], 25), paper2, ink, 3, 3, 0.012)
    # 종이에서 떨어져 오른위로 흩날리는 음표(손 좌표)
    note("N0", (0.98, -0.6, 0.52), 0.62, 16, nt, "flag")
    note("N1", (1.62, -0.5, 1.10), 0.50, -14, red, "pair")
    note("N2", (0.62, -0.6, 1.28), 0.42, 24, nt, "flag")
    note("N3", (-1.62, -0.5, -0.92), 0.50, -18, nt, "flag")
    note("N4", (-0.82, -0.5, -1.22), 0.36, 14, nt, "pair")
    f = shot()
    B = np.zeros((RH, RW))
    # 바람: 종이 사이를 감아 도는 긴 획
    for p, w in (([(-2.30, -0.45), (-1.7, -0.30), (-1.1, -0.45), (-0.6, -0.85), (0.1, -1.20), (0.9, -1.35), (1.7, -1.25)], 8),
                 ([(-2.2, -0.62), (-1.7, -0.50), (-1.2, -0.66), (-0.75, -1.02), (-0.1, -1.36), (0.5, -1.48)], 5),
                 ([(-0.75, 1.22), (-0.2, 1.42), (0.3, 1.36), (0.9, 1.52), (1.5, 1.62), (2.1, 1.48)], 8), ([(-0.35, 1.55), (0.2, 1.58), (0.8, 1.72), (1.3, 1.78)], 5),
                 ([(1.15, 0.30), (1.6, 0.45), (2.05, 0.35), (2.35, 0.05)], 7), ([(1.5, 0.22), (1.85, 0.26), (2.15, 0.05)], 4)):
        stroke(B, spline(px(A(*[0] * 3) + np.array([(a, 0, b) for a, b in p])), 60), [1, w, w * 0.8, w, 1])
    f["black"] = B * back(f)
    return f
