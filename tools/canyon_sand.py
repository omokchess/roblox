# -*- coding: utf-8 -*-
"""canyon_sand.py — 사막 모래를 이 맵의 양식(축에 맞춘 납작한 판 + 층 가장자리 돌 겹)으로 쌓는다.
2026-12-26 사용자: "사막 모래 쌓는 방식이 내 맵의 전체적인 느낌이랑 완전 딴판이야" → 삼각형 물결 면을 버리고 광산(흙 판)·설원 필드 4판(층층 판 + 돌 겹)과 같은 짜임으로.

기울어진 면 없음. 높이 함수(손 표: canyon_build.DUNES·TOPS, canyon_dress.SAND)를 크기가 섞인 네모 판마다 재서 STEP 씩 층을 내고, 층 사이는 손으로 짠 돌 차례(ROW)를 한 겹 1 안쪽으로 물려
어디로든 걸어 오를 수 있게 한다. 모래는 벽에 붙어 벽 쪽으로 높아진다."""
import math

import numpy as np

import canyon_plan_draw as G
import geo_build as B

K, C = G.K, 10
F, STEP, RISE, TREAD, LIP = 2, 4.0, 1.0, 2.5, 1.3                     # 한 칸을 몇으로 쪼개나 · 층 높이 · 돌 한 겹 높이 · 돌 한 겹 폭 · 이보다 낮은 턱은 그냥 둔다
ease = lambda t: t * t * (3 - 2 * t)  # noqa: E731
clip = lambda t: min(1.0, max(0.0, t))  # noqa: E731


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
        return v
    return f, (out[0][0], out[0][1], out[1][0], out[1][1])


def dune(x0, x1, z0, z1, h, steep):
    """지상의 언덕 하나 → f, 상자"""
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

    return f, ((x0, x1, c0, c1) if along == 0 else (c0, c1, z0, z1))


def swell(x0, x1, z0, z1, h):
    """너른 굴곡 하나(가장자리가 없다)"""
    mx, mz, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) * .85, (z1 - z0) * .85

    def f(x, z):
        d = ((x - mx) / rx) ** 2 + ((z - mz) / rz) ** 2
        return h * (1 - d) ** 2 if d < 1 else 0.0
    return f, (mx - rx, mx + rx, mz - rz, mz + rz)


# 판 나누기(잔칸 = 6 스터드): 묶음 24×24 잔칸 하나를 네모 여럿으로. (x0, x1, z0, z1) — 손으로 짠 넷을 돌려 쓴다
TILE = [
    [(0, 7, 0, 5), (7, 12, 0, 8), (12, 20, 0, 4), (20, 24, 0, 7), (0, 4, 5, 13), (4, 7, 5, 10), (12, 16, 4, 11), (16, 20, 4, 9), (7, 12, 8, 13), (20, 24, 7, 15), (16, 20, 9, 15), (4, 7, 10, 18), (12, 16, 11, 16), (0, 4, 13, 19), (7, 12, 13, 20), (16, 24, 15, 20), (12, 16, 16, 24), (4, 7, 18, 24), (0, 4, 19, 24), (7, 12, 20, 24), (16, 21, 20, 24), (21, 24, 20, 24)],
    [(0, 5, 0, 8), (5, 13, 0, 5), (13, 17, 0, 9), (17, 24, 0, 4), (5, 9, 5, 12), (9, 13, 5, 10), (17, 21, 4, 12), (21, 24, 4, 10), (0, 5, 8, 14), (13, 17, 9, 14), (9, 13, 10, 17), (21, 24, 10, 18), (5, 9, 12, 19), (17, 21, 12, 17), (0, 5, 14, 20), (13, 17, 14, 21), (9, 13, 17, 24), (17, 24, 18, 24), (17, 21, 17, 18), (5, 9, 19, 24), (0, 5, 20, 24), (13, 17, 21, 24)],
    [(0, 9, 0, 4), (9, 13, 0, 7), (13, 19, 0, 5), (19, 24, 0, 9), (0, 4, 4, 11), (4, 9, 4, 9), (13, 19, 5, 11), (9, 13, 7, 15), (4, 9, 9, 16), (19, 24, 9, 14), (0, 4, 11, 18), (13, 16, 11, 19), (16, 19, 11, 17), (19, 24, 14, 21), (9, 13, 15, 20), (4, 9, 16, 21), (16, 19, 17, 24), (0, 4, 18, 24), (13, 16, 19, 24), (9, 13, 20, 24), (4, 9, 21, 24), (19, 24, 21, 24)],
    [(0, 4, 0, 6), (4, 11, 0, 6), (11, 15, 0, 5), (15, 21, 0, 7), (21, 24, 0, 8), (11, 15, 5, 13), (0, 6, 6, 11), (6, 11, 6, 14), (15, 18, 7, 14), (18, 21, 7, 13), (21, 24, 8, 16), (0, 3, 11, 19), (3, 6, 11, 16), (11, 15, 13, 18), (18, 21, 13, 20), (6, 11, 14, 19), (15, 18, 14, 21), (3, 6, 16, 24), (21, 24, 16, 24), (11, 15, 18, 24), (0, 3, 19, 24), (6, 11, 19, 24), (18, 21, 20, 24), (15, 18, 21, 24)],
]
TURN = [(0, 1), (2, 0), (1, 3), (3, 2), (0, 2), (1, 0), (3, 1)]                    # (판 묶음, 뒤집기) 차례
OFF = (0, .35, 0, .7, 0, .2, .5, 0, .35, 0, .6)                                     # 판마다 조금씩 다른 높이(광산 흙 판처럼 얇은 턱)
# 층 가장자리 돌 한 줄: (시작, 끝, 앞으로, 높낮이, 모래 덮임). 설원 snow_plan4.STONE_T 와 같은 생각, 크기는 사막 것
ROW = [
    (38, [(0, 9.5, .5, 0, 1), (9.2, 14, 1.9, -.16, 0), (14.4, 27.6, .2, .06, 1), (27.3, 32, 1.4, -.10, 0), (31.8, 38.2, .8, -.03, 0)]),
    (33, [(0, 5.4, 1.5, -.12, 0), (5.1, 17.6, .4, .03, 1), (18, 24.2, 2.2, -.19, 0), (24, 33.2, .9, -.02, 1)]),
    (41, [(0, 7.2, .3, .05, 0), (7, 11.6, 1.2, -.15, 0), (12, 26, .7, .06, 1), (25.8, 33, 2.4, -.2, 0), (33.4, 41.2, .2, -.05, 1)]),
    (30, [(0, 10.8, 1.1, -.08, 1), (10.5, 15.1, .1, .06, 0), (15, 20, 1.8, -.18, 0), (19.8, 30.2, .5, .02, 1)]),
    (39, [(0, 14.4, .6, .03, 1), (14.1, 19, 2, -.14, 0), (19.4, 26.4, .3, -.03, 0), (26.2, 31, 1.3, -.19, 1), (30.8, 39.2, 0, .06, 0)]),
    (36, [(0, 12.3, .9, -.05, 1), (12, 19.4, .1, .06, 0), (19.8, 27.9, 2.3, -.18, 0), (27.7, 36.2, .5, .06, 1)]),
]
ROCK = ("mesa", "cy3", "mesaL", "cy2", "mesa", "cyT", "cy3")


class Sheet:
    """모래 한 장. mask·val = 칸(nx, nz)마다 덮나·높이, flat = 이 높이 그대로(집터·길 끝), heaps = 위 함수들. top = 이보다 위는 top 으로 맞춘다. road = 길(잔칸): 층 대신 .7 씩 낮은 단으로 이어 걸어 오른다"""

    SAME = .01                                                                               # 아래 판 높이가 이만큼 안에서 같으면 한 줄로 잇는다
    JUMP = 1e9                                                                               # 이보다 큰 벼랑은 넘어서 고르지 않는다(이음 땅의 고원)
    INSET = .14                                                                              # 돌 겹 끝을 겹마다 들이는 폭(늪은 .04: 넓으면 겹마다 벌어져 세로 틈이 보인다)

    def __init__(self, mask, val, heaps, flat=None, lock=None, top=None, zero=10.0, road=None):
        self.mask = mask
        fat = lambda a: a.repeat(F, 0).repeat(F, 1)  # noqa: E731
        m, v = fat(mask), fat(val).astype(float)
        fl, lk = (fat(np.zeros_like(mask) if a is None else a) for a in (flat, lock))
        for _ in range(3):
            s, n = np.zeros_like(v), np.zeros_like(v)
            for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                w = np.roll(m, d, (0, 1)) & (abs(np.roll(v, d, (0, 1)) - v) < self.JUMP)
                s, n = s + np.where(w, np.roll(v, d, (0, 1)), 0), n + w
            v = np.where(m & ~fl, s / np.maximum(n, 1), v)
        e = C / F
        up = np.zeros_like(v)
        for f, b, *_ in heaps:
            for i in range(max(0, int((b[0] - G.X0) // e)), min(m.shape[0], int((b[1] - G.X0) // e) + 1)):
                for j in range(max(0, int((b[2] - G.Z0) // e)), min(m.shape[1], int((b[3] - G.Z0) // e) + 1)):
                    if m[i, j] and not lk[i, j]:
                        up[i, j] = max(up[i, j], f(G.X0 + (i + .5) * e, G.Z0 + (j + .5) * e))
        self.up, y = up, np.full(v.shape, -999.0)
        for I in range(0, m.shape[0], 24):
            for J in range(0, m.shape[1], 24):
                t, flip = TURN[(I // 24 * 3 + J // 24 * 5) % len(TURN)]
                for n, (a, b, c, d) in enumerate(TILE[t]):
                    if flip & 1:
                        a, b = 24 - b, 24 - a
                    if flip & 2:
                        c, d = 24 - d, 24 - c
                    q = (slice(I + a, min(I + b, m.shape[0])), slice(J + c, min(J + d, m.shape[1])))
                    mm, off = m[q], OFF[(n * 3 + I // 24 * 7 + J // 24 * 4) % len(OFF)]
                    if not mm.any():
                        continue
                    pile = up[q][mm].mean()
                    w, z = mm & (~fl[q] | (pile > 1.6)) & ~lk[q], mm & fl[q] & (pile <= 1.6) & ~lk[q]
                    for w in self.split(v[q] + up[q], w) if w.any() else ():
                        h = (v[q] + up[q])[w].mean()
                        h = zero + STEP * round((h - zero) / STEP) + off
                        y[q][w] = h if top is None or h < top - 2 else top
                    y[q][z] = v[q][z] + off * .45
                    y[q][mm & lk[q]] = v[q][mm & lk[q]]
        if road is not None:
            r = road & m & ~fl
            y[r] = np.minimum(zero + np.round((v[r] - zero) / .7) * .7, 1e9 if top is None else top)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):                                      # 길가 한 줄은 반 높이로: 돌이 길로 넘치지 않으면서 옆으로도 오를 수 있게
                a, b = np.roll(y, d, (0, 1)), np.roll(r, d, (0, 1))
                w = b & m & ~r & ~lk & (y > a + 2.4)
                y[w] = ((y + a) / 2)[w]
        self.road = np.zeros_like(m) if road is None else road & m
        self.y, self.m = np.round(y, 3), m
        self.rows, self.near = [], {}
        self._stones()

    def split(self, v, w):
        """판 하나가 벼랑에 걸치면 벼랑 위와 아래로 가른다"""
        s = np.sort(v[w])
        cut = np.flatnonzero(np.diff(s) > self.JUMP)
        k = np.digitize(v, (s[cut] + s[cut + 1]) / 2)
        return [w & (k == i) for i in range(len(cut) + 1)]

    def _stones(self):
        """층 가장자리마다 낮은 쪽에 돌 겹"""
        self.edges = []
        y, m, e, seq = self.y, self.m, C / F * K, 0
        for ax, d in ((1, 1), (1, -1), (0, 1), (0, -1)):                                      # ax = 낮은 쪽을 바라보는 축
            Y, M, W = (y, m, self.road) if ax == 1 else (y.T, m.T, self.road.T)                                          # Y[줄을 따라, 바깥]
            for j in range(Y.shape[1]):
                k = j + d
                if not 0 <= k < Y.shape[1]:
                    continue
                on = M[:, j] & M[:, k] & ~W[:, k] & (Y[:, j] - Y[:, k] > LIP)
                i = 0
                while i < len(on):
                    if not on[i]:
                        i += 1
                        continue
                    a = i
                    while i + 1 < len(on) and on[i + 1] and abs(Y[i + 1, k] - Y[a, k]) < self.SAME and abs(Y[i + 1, j] - Y[a, j]) < .8:
                        i += 1
                    i += 1
                    hi, lo = Y[a:i, j].min(), Y[a, k]
                    n, room = math.ceil((hi - lo) / RISE), 1
                    while room < 8 and 0 <= k + d * room < Y.shape[1] and (M[a:i, k + d * room] & ~W[a:i, k + d * room] & (abs(Y[a:i, k + d * room] - lo) < .8)).all():
                        room += 1                                                                # 바로 아래 판이 좁으면 돌 겹도 좁게(그 아래 층 위로 넘치지 않게)
                    n = min(n, max(2, int((room * e - .6) / 1.7)))                              # 자리가 좁으면 겹 수를 줄이고 한 겹을 두껍게
                    tread = min(TREAD, (room * e - .6) / n)
                    edge = (j + (d > 0)) * e
                    grow = [ax == 1 and (not 0 <= q < len(on) or not M[q, j] or Y[q, j] < hi - LIP) for q in (a - 1, i)]   # 볼록한 모서리는 한쪽 축만 감싼다
                    self.edges.append((ax, d, j, edge, a, i, hi, lo, (n - 1) * tread))
                    for t in range(1, n):
                        dep = (n - t) * tread
                        s, z1 = a * e - dep * grow[0] + self.INSET * t, i * e + dep * grow[1] - self.INSET * t     # 겹마다 끝을 조금씩 들여 반짝이지 않게
                        seq += 1
                        L, row = ROW[(seq * 5 + t) % len(ROW)]
                        s0 = s - (seq * 7.3 + t * 11.9) % L
                        while s0 < z1:
                            for p, q, f, dh, cap in row:
                                if seq % 2:
                                    p, q = L - q, L - p
                                p, q = max(s, s0 + p), min(z1, s0 + q)
                                if self.INSET < .1:                                          # 끝에 남는 토막은 옆 돌이 마저 덮는다
                                    p, q = s if p < s + 1.7 else p, z1 if q > z1 - 1.7 else q
                                if q - p < 1.6:
                                    continue
                                r = (edge - .14 * t, edge + dep + f * tread * .28) if d > 0 else (edge - dep - f * tread * .28, edge + .14 * t)
                                self._put(ax, p, q, r[0], r[1], lo, lo + (hi - lo) * t / n + dh + (seq * 7 % 17) * .016 - .013 * ax, cap, seq + int(p))
                            s0 += L

    def _put(self, ax, p, q, r0, r1, lo, top, cap, n):
        X0, Z0 = G.real(G.X0, G.Z0)
        x0, x1, z0, z1 = (p + X0, q + X0, r0 + Z0, r1 + Z0) if ax == 1 else (r0 + X0, r1 + X0, p + Z0, q + Z0)
        b = (x0, x1, lo - 1.2, top, z0, z1, cap, ROCK[n % len(ROCK)])
        self.rows.append(b)
        for i in range(int(x0 // 12), int(x1 // 12) + 1):
            for j in range(int(z0 // 12), int(z1 // 12) + 1):
                self.near.setdefault((i, j), []).append(b)

    def ease_steps(self, pts, most=1.35):
        """돌층 비탈을 걸어 오르게: 길을 따라 세 줄로 걸으며 높은 턱 밑에 낮은 돌단을 덧댄다(폭은 줄마다 다르게). pts = 월드 점들"""
        n, old = 0, len(self.rows)
        for sweep in range(8):
            new = 0
            for lane in (0, -5.2, 5.2):
                last = None
                for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                    l = math.hypot(bx - ax, bz - az)
                    for i in range(int(l)):
                        X, Z = ax + (bx - ax) * i / l, az + (bz - az) * i / l + lane                    # 두 골 모두 동서로 뻗었다
                        y = self.at(X, Z)
                        if y is None:
                            last = None
                            continue
                        if last is not None and abs(y - last[1]) > most and abs(bx - ax) > abs(bz - az):
                            up = (y > last[1]) == (bx > ax)                                            # 동쪽이 높은가
                            lo, hi = sorted((y, last[1]))
                            k = math.ceil((hi - lo) / 1.25)
                            e = max(X, last[0]) if up else min(X, last[0])
                            for t in range(1, k):
                                n, new = n + 1, new + 1
                                d, w = (k - t) * 3.2 + n * 7 % 5 * .12, (3.2, 4.4, 3.7, 5.2, 4.0)[n % 5]
                                x0, x1 = (e - d, e + .3) if up else (e - .3, e + d)
                                z = Z + (n * 3 % 5 - 2) * .35
                                low = min(v for v in (self.at(a, b) for a in (x0, x1) for b in (z - w, Z, z + w)) if v is not None) if None not in (self.at(x0, Z), self.at(x1, Z)) else lo
                                b = (x0, x1, min(low, lo) - 1.2, lo + (hi - lo) * t / k + n * 7 % 17 * .012, z - w, z + w, n % 3 == 0, ROCK[n % len(ROCK)])
                                self.rows.append(b)
                                for p in range(int(x0 // 12), int(x1 // 12) + 1):
                                    for q in range(int((z - w) // 12), int((z + w) // 12) + 1):
                                        self.near.setdefault((p, q), []).append(b)
                            y = self.at(X, Z)
                        last = (X, y)
            if not new:
                break
        return self.rows[old:]

    def forget(self, gone):
        """지운 돌 {(가운데 x, z)} 을 표에서도 뺀다"""
        keep = lambda b: (round((b[0] + b[1]) / 2, 1), round((b[4] + b[5]) / 2, 1)) not in gone  # noqa: E731
        self.rows = [b for b in self.rows if keep(b)]
        self.near = {k: [b for b in v if keep(b)] for k, v in self.near.items()}

    def at(self, X, Z):
        """그 자리 모래·돌 윗면(없으면 None)"""
        e = C / F
        i, j = int(((X - G.AT[0]) / K + 1700 - G.X0) // e), int(((Z - G.AT[1]) / K - 1400 - G.Z0) // e)
        if not (0 <= i < self.m.shape[0] and 0 <= j < self.m.shape[1] and self.m[i, j]):
            return None
        return float(max([self.y[i, j]] + [b[3] for b in self.near.get((int(X // 12), int(Z // 12)), ()) if b[0] <= X <= b[1] and b[4] <= Z <= b[5]]))

    def tilt(self, X, Z, yaw, w, l):
        """그 자리에 납작한 것(폭 w, 길이 l)을 놓을 (높이, 0, 0, 높낮이 차). 모래 밖이면 None"""
        s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        p = [self.at(X + s * f * l / 2 + c * r * w / 2, Z + c * f * l / 2 - s * r * w / 2) for f, r in ((1, 1), (1, -1), (-1, 1), (-1, -1), (0, 0))]
        return None if None in p else (max(p), 0, 0, max(p) - min(p))

    def build(self, P):
        """판 = 모래 윗판 1 + 바위 몸(둘레 가장 낮은 이웃 밑까지), 돌 = 바위(모래 덮인 것은 얇은 모래 한 장 더)"""
        low = np.where(self.m, self.y, 999)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            low = np.minimum(low, np.roll(np.where(self.m, self.y, 999), d, (0, 1)))
        e, box = C / F, []
        for q0, q1, r0, r1, y, _ in B.rects(self.y.T, self.m.T.astype(int), self.m.T):
            (a, c), (b, d) = G.real(G.X0 + q0 * e, G.Z0 + r0 * e), G.real(G.X0 + q1 * e, G.Z0 + r1 * e)
            g = float(low[q0:q1, r0:r1].min())
            P.box("모래", a, b, y - 1, y, c, d, "sand", "Sand")
            P.box("모래 밑 바위", a, b, min(g - 1.5, y - 3), y - 1, c, d, "cyM" if g < y - LIP else "sandD", "Sandstone")
        self.lay(P, self.rows)

    def lay(self, P, rows):
        for x0, x1, y0, y1, z0, z1, cap, rock in rows:
            if cap:
                P.box("모래", x0, x1, y1 - .45, y1, z0, z1, "sandR", "Sand")
            P.box("층 돌", x0, x1, y0, y1 - (.45 if cap else 0), z0, z1, rock, "Sandstone")


if __name__ == "__main__":                                                                   # 자가 점검: 어디서 어디로 걸어도 한 걸음 턱이 1.45 안인가, 판이 빠짐없이 덮나
    m = np.ones((24, 24), bool)
    S = Sheet(m, np.full((24, 24), 10.0) + np.arange(24)[:, None] * 1.2, [dune(G.X0 + 60, G.X0 + 170, G.Z0 + 60, G.Z0 + 170, 14, "E")])
    B.C.update(cyM=(170, 98, 66), sandD=(194, 164, 112), sandR=(206, 178, 124), mesa=(214, 160, 112), mesaL=(222, 176, 128), cy2=(206, 130, 86), cy3=(222, 152, 102), cyT=(230, 176, 126))
    P = B.Parts()
    S.build(P)
    X, Z = G.real(G.X0, G.Z0)
    h = np.array([[S.at(X + a, Z + b) for b in np.arange(.5, 287, 1.0)] for a in np.arange(.5, 287, 1.0)])
    bad = (abs(np.diff(h, axis=0)) > 1.45).mean() + (abs(np.diff(h, axis=1)) > 1.45).mean()
    assert h.max() - h.min() > 20 and bad < .02, bad                                         # 돌 이음매 틈의 턱은 남을 수 있다(옆으로 돌면 된다)
    area = sum(r[5][0] * r[5][2] for r in P.rows if r[1] == "모래 밑 바위")
    assert abs(area / 288 ** 2 - 1) < .01, (area, (S.y < -900).sum(), S.m.shape)
    print("모래 점검 통과: 판·돌 %d, 높은 턱 %.2f%%" % (len(P.rows), bad * 100))
