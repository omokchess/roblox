# -*- coding: utf-8 -*-
"""canyon_sand.py — 사막 모래를 삼각형 면으로 짓는다(2026-12-26 사용자: "모래 쌓인 건 다른 방식으로 다시").

층층이 겹친 판 대신 높이 함수 하나를 12 간격(모래가 쌓인 데는 6 간격) 그물로 떠서, 삼각형 하나를 쐐기 둘로 놓는다. 평평한 자리는 큰 상자로 묶는다.
자리와 높이는 여전히 손 표다(canyon_build.DUNES·TOPS, canyon_dress.SAND). 여기는 그 표를 모래 모양으로 바꾸는 법만 있다:
  벽에 기댄 모래 = 벽에서 가장 높고 바닥으로 오목하게 풀린다 · 홀로 선 언덕 = 바람 쪽은 길고 완만, 그늘 쪽은 짧고 가파르며 마루가 활처럼 휜다."""
import math

import numpy as np

import canyon_plan_draw as G
import geo_build as B

K, C, THICK = G.K, 10, 3.0
ease = lambda t: t * t * (3 - 2 * t)  # noqa: E731
clip = lambda t: min(1.0, max(0.0, t))  # noqa: E731
wave = lambda x, z: math.sin(x * .043 + math.sin(z * .031) * 1.7) * math.sin(z * .051 + 1.3 + math.sin(x * .027) * 1.4)  # noqa: E731   -1..1, 설계 단위


def lean(row):
    """협곡 바닥 모래(DUNES 한 줄) → f(x, z). 옆 글자: 소문자 = 기댄 벽, 대문자 = 가파른 그늘 쪽"""
    x0, x1, z0, z1, h, side = row
    out = []
    for lo, hi, a, b in ((x0, x1, "w", "e"), (z0, z1, "n", "s")):
        L, R, n = a in side, b in side, hi - lo
        lo, hi = lo - (0 if L else .3 * n), hi + (0 if R else .3 * n)
        top = .5 if L == R else 0 if L else 1
        if not L and not R:
            top = .3 if a.upper() in side else .7 if b.upper() in side else .5
        out.append((lo, hi, top, L and R))

    def f(x, z):
        v = h * 1.15
        for (lo, hi, top, both), q in zip(out, (x, z)):
            u = (q - lo) / (hi - lo)
            if both:
                v *= .8 + .4 * abs(clip(u) - .5)
            elif top in (0, 1):
                d = abs(clip(u) - top)
                v *= (1 - d) ** 1.7 if 0 <= u <= 1 or (u < 0) == (top == 0) else 0
            else:
                v *= ease(clip(u / top if u < top else (1 - u) / (1 - top)))
        return v * (1 + .18 * wave(x * 3, z * 3))
    return f, (out[0][0], out[0][1], out[1][0], out[1][1]), None


def dune(x0, x1, z0, z1, h, steep):
    """지상의 언덕 하나 → f, 상자, 마루로 끌어당기기"""
    along, sign = (0, 1 if steep == "E" else -1) if steep in "EW" else (1, 1 if steep == "S" else -1)
    (a0, a1), (c0, c1) = ((x0, x1), (z0, z1)) if along == 0 else ((z0, z1), (x0, x1))
    grow = .25 * (c1 - c0)
    c0, c1 = c0 - grow, c1 + grow

    def uv(x, z):
        a, c = (x, z) if along == 0 else (z, x)
        u = (a - a0) / (a1 - a0)
        return (u if sign > 0 else 1 - u), (2 * c - c0 - c1) / (c1 - c0)
    crest = lambda v: .58 + .2 * v * v + .05 * math.sin(v * 4 + x0)  # noqa: E731   마루가 바람 아래로 휜다

    def f(x, z):
        u, v = uv(x, z)
        if not (0 < u < 1 and -1 < v < 1):
            return 0.0
        c = crest(v)
        return h * (1 - v * v) ** 1.1 * ((u / c) ** 1.6 if u < c else (1 - u) / (1 - c))

    def snap(x, z, near):
        u, v = uv(x, z)
        if not -.85 < v < .85:
            return None
        d = (crest(v) - u) * (a1 - a0) * sign
        if abs(d) > near or not 0 < u < 1:
            return None
        return (x + d, z) if along == 0 else (x, z + d)
    return f, ((x0, x1, c0, c1) if along == 0 else (c0, c1, z0, z1)), snap


def swell(x0, x1, z0, z1, h):
    """너른 굴곡 하나(가장자리가 없다)"""
    mx, mz, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) * .85, (z1 - z0) * .85

    def f(x, z):
        d = ((x - mx) / rx) ** 2 + ((z - mz) / rz) ** 2
        return h * (1 - d) ** 2 if d < 1 else 0.0
    return f, (mx - rx, mx + rx, mz - rz, mz + rz), None


class Sheet:
    """모래 한 장: mask = 덮는 칸(nx, nz), base = 칸 모서리 높이(nx+1, nz+1), heaps = 위 함수들이 준 것, fixed = 건드리지 않는 모서리"""

    def __init__(self, mask, base, heaps, fixed=None, ripple=0.0, fine=True):
        self.mask, self.base, self.heaps, self.ripple, self.tri = mask, base, heaps, ripple, {}
        nx, nz = mask.shape
        fixed = np.zeros((nx + 1, nz + 1), bool) if fixed is None else fixed
        self.nodes, near = {}, [[[] for _ in range(nz + 1)] for _ in range(nx + 1)]
        for q in heaps:
            b = q[1]
            for i in range(max(0, int((b[0] - G.X0) // C)), min(nx, int((b[1] - G.X0) // C) + 1)):
                for j in range(max(0, int((b[2] - G.Z0) // C)), min(nz, int((b[3] - G.Z0) // C) + 1)):
                    near[i][j].append(q)
        self.near, self.fixed = near, fixed
        add = np.zeros((2 * nx + 1, 2 * nz + 1))
        for p in range(2 * nx + 1):
            for q in range(2 * nz + 1):
                if self._used(p, q) and not self._fix(p, q):
                    add[p, q] = self._heap(G.X0 + p * C / 2, G.Z0 + q * C / 2)
        self.add = add
        up = add > .03
        small = np.zeros_like(mask)
        for a in range(3):
            for b in range(3):
                small |= up[a:a + 2 * nx - 1:2, b:b + 2 * nz - 1:2] if a < 2 or b < 2 else up[2::2, 2::2]
        g = [[add[a:a + 2 * nx - 1:2, b:b + 2 * nz - 1:2] if a < 2 and b < 2 else add[a:, b:][::2, ::2][:nx, :nz] for b in range(3)] for a in range(3)]
        bend = np.max([abs(g[1][0] - (g[0][0] + g[2][0]) / 2), abs(g[1][2] - (g[0][2] + g[2][2]) / 2), abs(g[0][1] - (g[0][0] + g[0][2]) / 2), abs(g[2][1] - (g[2][0] + g[2][2]) / 2), abs(g[1][1] - (g[0][0] + g[0][2] + g[2][0] + g[2][2]) / 4)], 0)
        self.small = small & mask & fine & (bend > .3)                                         # 촘촘한 칸은 휘는 자리(마루·밑자락)만
        self.rough = small & mask
        c = [base[:-1, :-1], base[1:, :-1], base[:-1, 1:], base[1:, 1:]]
        self.flat = mask & ~self.rough & (np.max(c, 0) - np.min(c, 0) < .02)
        self.big = np.zeros_like(mask)                                                        # 언덕 없이 잔잔한 두 칸 × 두 칸은 한 장으로(부품을 줄인다)
        calm = mask & ~self.rough & ~self.flat
        for i in range(0, nx - 1, 2):
            for j in range(0, nz - 1, 2):
                b = base[i:i + 3, j:j + 3]
                mid = np.array([[b[0, 0], (b[0, 0] + b[0, 2]) / 2, b[0, 2]], [(b[0, 0] + b[2, 0]) / 2, b[::2, ::2].mean(), (b[0, 2] + b[2, 2]) / 2], [b[2, 0], (b[2, 0] + b[2, 2]) / 2, b[2, 2]]])
                if calm[i:i + 2, j:j + 2].all() and not fixed[i:i + 3, j:j + 3].any() and not self.flat[max(0, i - 1):i + 3, max(0, j - 1):j + 3].any() and abs(b - mid).max() < .45:
                    self.big[i:i + 2, j:j + 2] = True
        self.tris = []
        for i, j in np.argwhere(mask & ~self.flat):
            if self.big[i, j]:
                if i % 2 == j % 2 == 0:
                    self._cell(2 * i, 2 * j, 4)
                continue
            s = 1 if self.small[i, j] else 2
            for a in range(2 * i, 2 * i + 2, s):
                for b in range(2 * j, 2 * j + 2, s):
                    self._cell(a, b, s)
        for t in self.tris:
            v = np.array(t)
            for x in range(int(v[:, 0].min() // 12), int(v[:, 0].max() // 12) + 1):
                for z in range(int(v[:, 2].min() // 12), int(v[:, 2].max() // 12) + 1):
                    self.tri.setdefault((x, z), []).append(v)

    def _cells(self, p, q):
        nx, nz = self.mask.shape
        return [(i, j) for i in {(p - 1) // 2, p // 2} for j in {(q - 1) // 2, q // 2} if 0 <= i < nx and 0 <= j < nz]

    def _used(self, p, q):
        return any(self.mask[c] for c in self._cells(p, q))

    def _fix(self, p, q):
        return all(self.fixed[a, b] for a in {p // 2, (p + 1) // 2} for b in {q // 2, (q + 1) // 2})

    def _heap(self, x, z):
        i, j = int((x - G.X0) // C), int((z - G.Z0) // C)
        return max([f(x, z) for f, *_ in self.near[min(i, len(self.near) - 1)][min(j, len(self.near[0]) - 1)]] + [0.0])

    def _low(self, x, z):
        u, v = (x - G.X0) / C, (z - G.Z0) / C
        i, j = min(int(u), self.mask.shape[0] - 1), min(int(v), self.mask.shape[1] - 1)
        u, v, b = u - i, v - j, self.base
        return (b[i, j] * (1 - u) + b[i + 1, j] * u) * (1 - v) + (b[i, j + 1] * (1 - u) + b[i + 1, j + 1] * u) * v

    def node(self, p, q):
        if (p, q) in self.nodes:
            return self.nodes[p, q]
        x, z = G.X0 + p * C / 2, G.Z0 + q * C / 2
        cells = self._cells(p, q)
        if p % 2 == q % 2 == 0 and p % 4 + q % 4 == 2 and any(self.big[c] for c in cells):        # 큰 칸 변의 한가운데: 양 끝의 가운데여야 틈이 없다
            a, b = (self.node(p - p % 4, q - q % 4), self.node(p + p % 4, q + q % 4))
            self.nodes[p, q] = tuple((u + v) / 2 for u, v in zip(a, b))
            return self.nodes[p, q]
        free = len(cells) == (4 if p % 2 == 0 and q % 2 == 0 else 2 if p % 2 == 0 or q % 2 == 0 else 1) and all(self.mask[c] and not self.flat[c] for c in cells) and not self._fix(p, q)
        small = [bool(self.small[c]) for c in cells]
        y = None
        if free and all(small) == any(small):                                                 # 안쪽 모서리만 흔든다: 자로 그은 그물로 안 보이게
            g = C / 2 if small[0] else C
            to = next((r for r in (s(x, z, g * .55) for _, _, s in self.near[int((x - G.X0) // C)][int((z - G.Z0) // C)] if s) if r), None)
            if to:
                x, z = to
            else:
                e = math.sin(p * 12.9898 + q * 78.233) * 43758.5453
                x, z = x + (e % 1 - .5) * g * .44, z + (e * 7.13 % 1 - .5) * g * .44
            y = self._low(x, z) + self._heap(x, z) + self.ripple * wave(x * 2.1, z * 2.1)
        elif not self._fix(p, q):
            y = self._low(x, z) + self.add[p, q] + (self.ripple * wave(x * 2.1, z * 2.1) if free else 0)
            if p % 2 or q % 2:                                                                # 성긴 칸과 맞닿은 가운데 점: 양 끝의 한가운데여야 틈이 없다
                if any(not v and not self.flat[c] for v, c in zip(small, cells) if self.mask[c]):
                    a, b = self.node(p - p % 2, q - q % 2), self.node(p + p % 2, q + q % 2)
                    X, y, Z = ((s + t) / 2 for s, t in zip(a, b))
                    self.nodes[p, q] = (X, y, Z)
                    return self.nodes[p, q]
        else:
            y = self._low(x, z)
        X, Z = G.real(x, z)
        self.nodes[p, q] = (X, y, Z)
        return self.nodes[p, q]

    def _cell(self, a, b, s):
        n = [self.node(a, b), self.node(a + s, b), self.node(a + s, b + s), self.node(a, b + s)]
        cut = abs(n[0][1] - n[2][1]) <= abs(n[1][1] - n[3][1])                                # 덜 꺾이는 대각선 쪽으로 가른다
        self.tris += [(n[0], n[1], n[2]), (n[0], n[2], n[3])] if cut else [(n[0], n[1], n[3]), (n[1], n[2], n[3])]

    def at(self, X, Z):
        """그 자리 모래 높이(없으면 None)"""
        x, z = (X - G.AT[0]) / K + 1700, (Z - G.AT[1]) / K - 1400
        i, j = int((x - G.X0) // C), int((z - G.Z0) // C)
        if not (0 <= i < self.mask.shape[0] and 0 <= j < self.mask.shape[1]):
            return None
        for a, b, c in self.tri.get((int(X // 12), int(Z // 12)), ()):
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-6:
                continue
            u = ((X - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (Z - a[2])) / d
            v = ((b[0] - a[0]) * (Z - a[2]) - (X - a[0]) * (b[2] - a[2])) / d
            if u > -1e-3 and v > -1e-3 and u + v < 1.001:
                return float(a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1]))
        return float(self.base[i, j]) if self.flat[i, j] else None

    def tilt(self, X, Z, yaw, w, l):
        """그 자리에 납작한 것(폭 w, 길이 l)을 눕힐 (높이, rx, rz, 어긋남). 모래 밖이면 None"""
        s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        p = [self.at(X + s * f + c * r, Z + c * f - s * r) for f, r in ((l / 2, 0), (-l / 2, 0), (0, w / 2), (0, -w / 2), (0, 0))]
        if None in p:
            return None
        return p[4], -math.degrees(math.atan((p[0] - p[1]) / l)), math.degrees(math.atan((p[2] - p[3]) / w)), max(abs(p[0] + p[1] - 2 * p[4]), abs(p[2] + p[3] - 2 * p[4])) / 2

    def build(self, P, deep):
        """평평한 자리 = deep 까지 내려가는 상자, 나머지 = 두께 3 쐐기 짝"""
        lo = self.base[:-1, :-1]
        for q0, q1, r0, r1, y, _ in B.rects(np.round(lo, 2).T, self.flat.T.astype(int), self.flat.T):
            (a, c), (b, d) = G.real(G.X0 + q0 * C, G.Z0 + r0 * C), G.real(G.X0 + q1 * C, G.Z0 + r1 * C)
            wedge(P, "Block", [b - a, y - deep, d - c], [(a + b) / 2, (y + deep) / 2, (c + d) / 2], np.eye(3))
        for t in self.tris:
            tri(P, *(np.array(v, float) for v in t))


def wedge(P, shape, size, at, M):
    P.rows.append([P.zone + "/" + P.group, "모래", shape, "Sand", list(B.C["sand"]), [round(float(v), 3) for v in size], [round(float(v), 3) for v in at] + [round(float(v), 6) for v in np.asarray(M).reshape(9)], 0.0, True, None])


def tri(P, a, b, c):
    """삼각형 하나 = 쐐기 둘(가장 긴 변에 내린 수선으로 가른다). 두께는 아래로"""
    ab, ac, bc = b - a, c - a, c - b
    m = [ab @ ab, ac @ ac, bc @ bc]
    if m[0] >= max(m[1:]):
        a, c = c, a
    elif m[1] >= m[2]:
        a, b = b, a
    ab, ac, bc = b - a, c - a, c - b
    n = np.cross(ac, ab)
    if np.linalg.norm(n) < .05:
        return
    right = n / np.linalg.norm(n)
    back = bc / np.linalg.norm(bc)
    up = np.cross(back, right)
    down = right * (-1 if right[1] > 0 else 1) * THICK / 2
    h = abs(ab @ up)
    for q, l, s in ((b, abs(ab @ back), 1), (c, abs(ac @ back), -1)):
        if l > .05:
            wedge(P, "Wedge", [THICK, h + .04, l + .04], (a + q) / 2 + down, np.stack([right * s, up, back * s], 1))


if __name__ == "__main__":                                                                   # 자가 점검: 쐐기 둘의 윗면이 삼각형과 같은가, 틈이 없는가
    m = np.ones((8, 8), bool)
    S = Sheet(m, np.zeros((9, 9)) + np.arange(9)[:, None] * .5, [dune(G.X0 + 5, G.X0 + 55, G.Z0 + 10, G.Z0 + 50, 8, "E")], ripple=.2)
    P = B.Parts()
    S.build(P, -5)
    area = sum(np.linalg.norm(np.cross(np.array(b) - a, np.array(c) - a)) / 2 for a, b, c in (map(np.array, t) for t in S.tris))
    got = sum((r[5][1] - .04) * (r[5][2] - .04) / 2 for r in P.rows if r[2] == "Wedge")
    flat = sum(abs((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])) / 2 for a, b, c in S.tris) + S.flat.sum() * 144
    assert abs(area - got) < .02 * area, (area, got)
    assert abs(flat - 64 * 144) < 1 and S.big.any(), flat
    print("모래 점검 통과: 삼각형 %d, 쐐기 %d" % (len(S.tris), len(P.rows)))
