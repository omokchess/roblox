# -*- coding: utf-8 -*-
"""green_build.py — 평원 2판 · 숲 2판을 부품 표로 짓는다(2026-12-28). 자리 표 = green_plan.py, 글 = 회사/평원_숲_설계.md

  python tools/green_build.py 평원|숲      → tools/plain_out · wood_out/*.json + 검사
  GEO_DATA=tools/plain_out GEO_TOP=평원2 python tools/geo_studio.py push [구역 …]     (숲 = wood_out · 숲3)

땅 = 늪 3판과 같은 층층 판(mire_build), 오름 = 넓은 바위 턱을 어긋나게 쌓은 것(ledges), 다듬은 돌단·축대·돌계단 = sanc_build 의 것.
꾸밈 = plain_dress.py · wood_dress.py 의 build(P, S, G). 좌표 = 설계도 (p, q), 세계 = AT + (p, q)."""
import json
import math
import os
import sys
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import canyon_build as CB  # noqa: E402
import geo_build as B  # noqa: E402
import green_plan as GP  # noqa: E402
import mine_town  # noqa: E402,F401
import mire_build as MB  # noqa: E402
import sanc_build as SB  # noqa: E402

ins = GP.ins
LOOK = {   # 지역: (저장 폴더, 구역 묶음, 꾸밈 파일, 색)
    "평원": ("plain_out", "평원2", "plain_dress", {
        "gr0": (92, 122, 58), "gr1": (99, 130, 62), "gr2": (106, 137, 66), "gr3": (114, 144, 71), "gr4": (122, 150, 77), "gr5": (85, 113, 55), "wild": (138, 152, 82),
        "court": (196, 180, 148), "courtD": (186, 170, 138), "courtL": (206, 191, 160), "dirt": (122, 98, 72), "dirtD": (104, 84, 64), "roadS": (158, 136, 102), "roadD": (148, 127, 95), "roadL": (168, 146, 112), "bed": (112, 104, 86), "bedD": (98, 92, 78), "pool": (92, 158, 172), "poolD": (80, 146, 162),
        "rk0": (126, 126, 118), "rk1": (138, 137, 127), "rk2": (150, 148, 137), "rk3": (114, 115, 109), "rkW": (100, 102, 97), "moss": (102, 133, 64), "mossD": (92, 122, 58), "mossL": (114, 144, 71)}),
    "숲": ("wood_out", "숲3", "wood_dress", {
        "gr0": (62, 88, 46), "gr1": (68, 95, 49), "gr2": (74, 102, 53), "gr3": (82, 110, 58), "gr4": (90, 118, 64), "gr5": (56, 80, 43), "wild": (96, 110, 62),
        "dirt": (86, 70, 52), "dirtD": (72, 59, 46), "roadS": (120, 100, 74), "roadD": (106, 88, 66), "roadL": (132, 112, 84), "bed": (74, 70, 56), "bedD": (62, 60, 50), "pool": (58, 112, 108), "poolD": (50, 100, 98),
        "rk0": (92, 96, 88), "rk1": (104, 107, 97), "rk2": (116, 118, 106), "rk3": (80, 84, 78), "rkW": (68, 72, 67), "moss": (76, 106, 52), "mossD": (64, 92, 46), "mossL": (88, 118, 60)}),
    "설원": ("snow_out", "설원4", "snow_dress", {
        "gr0": (226, 233, 243), "gr1": (236, 240, 246), "gr2": (231, 237, 245), "gr3": (240, 244, 250), "gr4": (245, 248, 252), "gr5": (219, 228, 240), "wild": (212, 223, 237),
        "dirt": (98, 104, 114), "dirtD": (84, 90, 99), "roadS": (190, 201, 216), "roadD": (180, 192, 209), "roadL": (199, 209, 222), "bed": (98, 104, 116), "bedD": (84, 90, 101),
        "rk0": (86, 95, 104), "rk1": (97, 106, 115), "rk2": (110, 118, 128), "rk3": (76, 84, 93), "rkW": (66, 73, 82), "moss": (236, 240, 246), "mossD": (226, 233, 243), "mossL": (244, 247, 252)}),
}


def region(name):
    """설계 표 하나를 mire_build 가 보는 땅 모양으로"""
    D = getattr(GP, {"평원": "PLAIN", "숲": "WOOD", "설원": "SNOW"}[name])
    ax, az = D["at"]
    W = lambda b: (ax + b[0], ax + b[1], az + b[2], az + b[3])  # noqa: E731
    flat = D.get("flat", ())                                                                 # 다듬은 돌단(이름)
    top = {g[5]: g[4] for g in D["ground"]}

    def base(p, q):
        """바위·오름·다리를 뺀 맨땅: (높이, 이름)"""
        g = next(g for g in reversed(D["ground"]) if ins(g, p, q))
        return g[4], g[5]

    class Land:
        X0, X1, Z0, Z1 = W((0, D["size"][0], 0, D["size"][1]))
        HOLE = W(D["hole"][0]) if D.get("hole") else (-99999, -99998, -99999, -99998)
        DEN, WIND = [], []
        ROCK = [(*W(b), b[4]) for b in D["rock"]]
        WATER = [(k, W(g), g[4], g[4] - D["wet"].get(g[5], 0)) for k, g in enumerate(D["ground"]) if g[5] in D["wet"]]
        GROUND = [(*W(g), g[4]) for g in D["ground"]] + [(*W(g), g[4]) for g in D.get("swell", ())]
        PATHS = []
        ins, steps = staticmethod(MB.M.ins), staticmethod(MB.M.steps)

        @staticmethod
        def surface(x, z):
            p, q = x - ax, z - az
            if not any(ins(b, p, q) for b in D["land"]) or any(ins(b, p, q) for b in D["cuts"]):
                return -20, "바다"
            if any(ins(b, p, q) for b in D.get("hole", ())):
                return -20, "구멍"
            u = next((s for s in D["ups"] if ins(s[1:5], p, q)), None)
            if u:
                return u[6], "섬"
            if any(ins(b, p, q) for b in D["rock"]):
                return 0, "바위"
            y, n = base(p, q)
            if n in D["wet"]:
                return y, "물"
            s = next((g for g in reversed(D.get("swell", ())) if ins(g, p, q)), None)
            return (s[4], "땅") if s and n not in flat else (y, "터" if n in flat else "땅")

    # 길: 오름·돌단·다리 위는 따로 짓는다
    skip = [s[1:5] for s in D["ups"]] + [s[1:5] for s in D["decks"]] + [g[:4] for g in D["ground"] if g[5] in flat]
    for n, w, pts in D["roads"]:
        run = []
        for p, q in [(a + (c - a) * i / 200, b + (d - b) * i / 200) for (a, b), (c, d) in zip(pts, pts[1:]) for i in range(201)]:
            m = w / 2 + 3
            p, q = min(D["size"][0] - m, max(m, p)), min(D["size"][1] - m, max(m, q))
            if any(ins(b, p, q) for b in skip) or base(p, q)[1] in D["wet"]:
                if len(run) > 1:
                    Land.PATHS.append((n, w, run))
                run = []
                continue
            s = next((g for g in reversed(D.get("swell", ())) if ins(g, p, q)), None)
            pt = (ax + p, az + q, s[4] if s else base(p, q)[0])
            if not run or math.dist(run[-1], pt) > 6:
                run.append(pt)
        if len(run) > 1:
            Land.PATHS.append((n, w, run))
    return SimpleNamespace(D=D, name=name, Land=Land, W=W, base=base, top=top, flat=flat, X=lambda p: ax + p, Z=lambda q: az + q, ins=ins)


# 벼랑 바위 줄: (어디서, 어디까지, 내민 깊이, 높이 비율, 풀). 뒤 줄은 벼랑 면을 덮고 앞 줄은 앞에 기대선다. 토막마다 다른 줄을 쓴다
BACK = [(118, [(0, 26, 3.6, 1.0, 0), (24, 41, 5.4, .82, 1), (40, 71, 2.8, 1.06, 1), (69, 84, 6.4, .9, 0), (83, 118, 4.2, 1.0, 1)]),
        (131, [(0, 19, 5.8, .88, 1), (18, 52, 3.2, 1.0, 0), (50, 66, 4.8, 1.1, 1), (65, 98, 2.6, .96, 0), (96, 131, 5, 1.04, 1)]),
        (107, [(0, 33, 4.4, 1.04, 1), (31, 47, 2.8, .92, 0), (45, 78, 5.6, 1.0, 1), (77, 107, 3.4, .86, 0)])]
FRONT = [(118, [(6, 27, 12, .46, 1), (24, 38, 8.6, .7, 1), (58, 76, 14, .34, 1), (73, 90, 9.4, .6, 0)]),
         (131, [(0, 14, 9, .58, 1), (30, 54, 13, .4, 1), (50, 63, 8.8, .72, 0), (88, 108, 11, .5, 1), (104, 117, 15, .24, 1)]),
         (107, [(10, 24, 9.6, .64, 1), (20, 43, 13.6, .36, 1), (70, 86, 10.4, .52, 0), (83, 99, 15, .22, 1)])]
STEPS = [(74, [(0, 21, .3), (20, 33, -.4), (32, 58, .15), (57, 74, .6)]), (87, [(0, 14, -.2), (13, 40, .5), (39, 55, 0), (54, 87, .25)])]   # 걸어 오르는 낮은 턱


class Green(MB.Mire):
    FLAT = ("섬", "구덩이", "터", "땅", "물")

    def __init__(self, G):
        self.G = G
        g, e = MB.grids(), MB.C / MB.N.F
        for u in G.D["ups"]:                                                                 # 길 판이 오르막 끝을 덮으면 마지막에 높은 턱이 생긴다
            i0, i1, j0, j1 = (round(v / e) for v in u[1:5])
            g[3][i0:i1, j0:j1] = False
        super().__init__(*g)
        bare = [G.W((s[1] - 1, s[2] + 1, s[3] - 1, s[4] + 1)) for s in G.D["ups"]]
        ring = [G.W((g[0] - 34, g[1] + 34, g[2] - 34, g[3] + 34)) for g in G.D["ground"] if g[5] in G.flat]
        bare += [G.W((h[0] - 8, h[1] + 8, h[2] - 8, h[3] + 8)) for h in G.D.get("hole", ())]
        ok = lambda b: not any(o[0] < (b[0] + b[1]) / 2 < o[1] and o[2] < (b[4] + b[5]) / 2 < o[3] for o in bare) and not self._wall(b, ring)      # noqa: E731
        self.rows = [b for b in self.rows if ok(b)]
        self.lips = [b for b in self.lips if ok(b)]
        self.near = {k: [b for b in v if ok(b)] for k, v in self.near.items()}

    def _stones(self):
        """층이 바뀌는 자리: 낮으면 걸어 오르는 넓은 턱, 높으면 벼랑 바위 두 줄. 오름과 길은 비켜 간다"""
        super()._stones()
        self.rows, self.near, e, seq, edges = [], {}, MB.C / MB.N.F, 0, []
        ox, oz = MB.M.X0, MB.M.Z0
        free = [self.G.W(s[1:5]) for s in self.G.D["ups"]]
        for n, (ax, d, j, edge, a, i, hi, lo, _) in enumerate(self.edges):
            Y, M, R = (self.y, self.m, self.road) if ax == 1 else (self.y.T, self.m.T, self.road.T)
            H, room = hi - lo, 0
            while room < 4 and 0 <= j + d * (room + 1) < Y.shape[1] and (M[a:i, j + d * (room + 1)] & (abs(Y[a:i, j + d * (room + 1)] - lo) < .9)).all():
                room += 1
            room = max(room * e - .8, 2.2)
            s, end = a * e, i * e

            def put(p, q, dep, top, cap, k):
                p, q = max(s - 1.6, p), min(end + 1.6, q)
                if q - p < 3:
                    return
                dep = min(dep, room)
                for _ in range(3):                                                           # 길에 닿으면 얕게
                    c = sorted((j + d, j + d * int(math.ceil(dep / e))))
                    if not R[max(0, int(p // e)):int(q // e) + 1, max(0, c[0]):c[1] + 1].any():
                        break
                    dep = max(1.6, dep - e)
                lane = sorted((edge + d * .5, edge + d * dep))
                for f in free:                                                               # 오름에 걸치면 자른다
                    g = (f[0] - ox, f[1] - ox, f[2] - oz, f[3] - oz) if ax == 1 else (f[2] - oz, f[3] - oz, f[0] - ox, f[1] - ox)
                    if g[2] < lane[1] and lane[0] < g[3] and g[0] < q and p < g[1]:
                        p, q = (p, g[0] - .2) if g[0] - p > q - g[1] else (g[1] + .2, q)
                if q - p < 3:
                    return
                r = (edge - .2, edge + dep) if d > 0 else (edge - dep, edge + .2)
                self._put(ax, p, q, r[0], r[1], lo, top + (seq * 7 % 17) * .02 - .03 * ax, cap, k)
            if H < 5.2:                                                                      # 낮은 턱
                c = max(1, math.ceil(H / 1.4) - 1)
                for t in range(1, c + 1):
                    L, row = STEPS[(n + t) % 2]
                    u = s - (n * 23.7 + t * 31) % L
                    while u < end:
                        for k, (p, q, o) in enumerate(row):
                            seq += 1
                            put(u + p, u + q, (c + 1 - t) * min(4.4, room / c) + o, lo + H * t / (c + 1) + o * .2, (k + t + n) % 3 != 1, n + k + t)
                        u += L
                reach = c * 4.4
            else:
                for z, table in enumerate((BACK, FRONT)):
                    L, row = table[n % 3]
                    u = s - n * 37.3 % L
                    while u < end:
                        for k, (p, q, dep, f, cap) in enumerate(row):
                            seq += 1
                            if n % 2:
                                p, q = L - q, L - p
                            put(u + p, u + q, dep + (H > 16) * z * 2, lo + H * f, cap, n * 2 + k + z)
                        u += L
                reach = 4
            edges.append((ax, d, j, edge, a, i, hi, lo, reach))
        self.edges = edges

    def lay(self, P, rows):
        for n, (x0, x1, y0, y1, z0, z1, cap, _) in enumerate(rows):
            t = min(1.1, (y1 - y0) * .4) if cap else 0
            P.box("층 돌", x0, x1, y0, y1 - t, z0, z1, ("rk1", "rk0", "rk2", "rk3", "rk0", "rk1", "rk2")[n * 5 % 7], "Slate")
            if cap:
                P.box("이끼", x0 - .25, x1 + .25, y1 - t, y1, z0 - .25, z1 + .25, ("moss", "mossL", "mossD", "moss")[n % 4], "Grass")

    def _wall(self, b, ring):
        """돌단 둘레의 돌 겹은 축대가 대신한다: 돌단 높이로 올라가는 겹만 뺀다"""
        x, z = (b[0] + b[1]) / 2, (b[4] + b[5]) / 2
        return any(o[0] < x < o[1] and o[2] < z < o[3] for o in ring) and any(abs(x - q) < 40 or abs(z - q) < 40 for o in ring for q in o) and self._by_flat(x, z)

    def _by_flat(self, x, z):
        p, q = x - self.G.D["at"][0], z - self.G.D["at"][1]
        return any(g[0] - 34 < p < g[1] + 34 and g[2] - 34 < q < g[3] + 34 and not (g[0] + 34 < p < g[1] - 34 and g[2] + 34 < q < g[3] - 34) for g in self.G.D["ground"] if g[5] in self.G.flat)

    def skin(self, kind, y, n):
        if kind == 4:
            return ("court", "courtD", "courtL")[n % 3], "Limestone"
        if kind == 3:
            return "dirtD", "Ground"
        if kind == 5:
            return ("roadS", "roadD", "roadL", "roadS")[n % 4], "Limestone"
        if kind == 1:
            return ("bed", "bedD")[n % 2], "Slate"
        if n % 23 == 7:
            return "wild", "Grass"
        return ("gr1", "gr2", "gr0", "gr3", "gr1", "gr2", "gr5", "gr3", "gr0", "gr4", "gr2")[(n * 3 + int(y / 4)) % 11], "Grass"


# 바위 턱 한 단의 가로 나눔(비율)과 앞으로 내민 정도·높낮이. 단마다 돌려 쓴다
LEDGE = [[(0, .36, .5, .1), (.36, .71, -.3, -.12), (.71, 1, .2, .04)], [(0, .22, -.2, -.06), (.22, .63, .45, .12), (.63, 1, -.1, -.1)], [(0, .48, .1, .02), (.48, .8, .55, .14), (.8, 1, -.35, -.08)],
         [(0, .3, .35, .08), (.3, .56, -.25, -.1), (.56, 1, .4, .05)], [(0, .55, -.15, -.04), (.55, 1, .5, .1)]]
FLANK = [(.06, 9, 1.8), (.3, 12, 4.4), (.58, 8, 2.6), (.82, 11, 5.6)]                       # 옆 바위: (어디쯤, 길이, 턱보다 솟음)


def ledges(P, S, G):
    """오름: 넓은 바위 턱"""
    P.zone, P.group = "땅", "바위 턱"
    for k, (name, a, b, c, d, way, lo, hi) in enumerate(G.D["ups"]):
        if name in G.D.get("stairs", ()):
            continue
        run, wide = (b - a, (c, d)) if way in "EW" else (d - c, (a, b))
        n = max(2, math.ceil((hi - lo) / 1.4))

        def box(nm, s, e, y0, y1, u, v, col, mat):
            t = sorted((a + s, a + e)) if way == "E" else sorted((b - s, b - e)) if way == "W" else sorted((c + s, c + e)) if way == "S" else sorted((d - s, d - e))
            q = G.W((*t, u, v) if way in "EW" else (u, v, *t))
            P.box(nm, q[0], q[1], y0, y1, q[2], q[3], col, mat)
            row = (q[0], q[1], y0, y1, q[2], q[3])
            for i in range(int(q[0] // 12), int(q[1] // 12) + 1):
                for j in range(int(q[2] // 12), int(q[3] // 12) + 1):
                    S.near.setdefault((i, j), []).append(row)
        tread, w = run / n, wide[1] - wide[0]
        for i in range(n):
            y = lo + (hi - lo) * (i + 1) / n
            for j, (u, v, f, dy) in enumerate(LEDGE[(i * 2 + k) % 5]):
                if (i + k) % 3 == 1:
                    u, v = 1 - v, 1 - u
                s = max(0, tread * (i - f * .8))
                e = min(run + 1.5, tread * (i + 2.2))
                y1 = y + (dy if i < n - 1 else -.05 - .04 * j)
                cap = (i * 3 + j + k) % 5 < 2
                q = (wide[0] + w * u, wide[0] + w * v)
                box("턱 바위", s, e, lo - 2, y1 - (.8 if cap else 0), *q, ("rk1", "rk2", "rk0", "rk3", "rk1")[(i * 2 + j) % 5], "Slate")
                if cap:
                    box("턱 풀", s - .15, e, y1 - .8, y1, q[0] - .1, q[1] + .1, ("moss", "mossL", "mossD")[(i + j) % 3], "Grass")
        for side in (0, 1):
            for m, (u, l, up) in enumerate(FLANK):
                s = run * (u + .07 * side)
                e = min(run + 2, s + l * min(1, run / 40) + 4)
                y = lo + (hi - lo) * min(1, (s + e) / 2 / run) + up * (.6 + .4 * ((k + m + side) % 2))
                q = (wide[0] - 7 + m % 2 * 2, wide[0] + 2.4 - m % 2) if side == 0 else (wide[1] - 2.4 + m % 2, wide[1] + 7 - m % 2 * 2)
                box("옆 바위", s, e, lo - 3, y, *q, ("rk0", "rk3", "rk2", "rk1")[(m + k + side) % 4], "Slate")
                box("옆 풀", s - .3, e + .3, y, y + 1, q[0] - .3, q[1] + .3, ("mossD", "moss", "mossL")[(m + k) % 3], "Grass")


def terrace(P, G):
    """다듬은 돌단: 축대와 돌계단(sanc_build 의 쌓기)"""
    SB.X, SB.Z = G.X, G.Z
    SB.M = SimpleNamespace(STAIRS=[s for s in G.D["ups"] if s[0] in G.D.get("stairs", ())], ROADS=[], STREET=[])
    P.zone, P.group, seed = "땅", "축대", 0
    for i, g in enumerate(G.D["ground"]):
        if g[5] not in G.flat:
            continue
        a, b, c, d, y, _ = g
        for ax, u0, u1, f, s in (("p", a, b, c, -1), ("p", a, b, d, 1), ("q", c, d, a, -1), ("q", c, d, b, 1)):
            t = u0
            while t < u1:                                                                    # 바깥 땅 높이가 같은 토막마다
                low = lambda v: G.base(*((v, f + s * 3) if ax == "p" else (f + s * 3, v)))    # noqa: E731,B023
                e, h = t + 10, low(t + 5)
                while e < u1 and low(e + 5)[0] == h[0]:
                    e += 10
                if h[0] < y - 1:
                    seed += 1
                    SB.wall(P, ax, t, min(e, u1), f, s, h[0], y, seed)
                t = e
    SB.stairs(P)


def main(name):
    out, top, dress, tone = LOOK[name]
    B.C.update(tone)
    B.C.update({"mudD": tone["dirtD"], "mud": tone["dirt"]})
    G = region(name)
    MB.M = G.Land
    for k in ("X0", "X1", "Z0", "Z1"):
        setattr(MB.Same, k, getattr(G.Land, k))
    MB.Same.AT = (0, 0)
    P = B.Parts()
    S = Green(G)
    P.zone, P.group = "땅", "땅"
    S.build(P)
    MB.rocks(P, S)
    MB.shore(P, S)
    MB.water(P, S)
    ledges(P, S, G)
    terrace(P, G)
    views, spots, doors, bad = [], [], P.__dict__.setdefault("doors", []), []
    if os.path.exists(os.path.join(HERE, dress + ".py")) and "땅만" not in sys.argv:
        bad += __import__(dress).build(P, S, G, views, spots) or []
    B.unflicker(P.rows, rounds=12)
    folder = os.path.join(HERE, out)
    os.makedirs(folder, exist_ok=True)
    e = S.m[::2, ::2]
    for h in G.D.get("hole", ()) if G.D.get("under") else ():                                   # 지하 방 자리의 바다 지형도 판다
        e[h[0] // 10:h[1] // 10, h[2] // 10:h[3] // 10] = True
    f = e.copy()
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        f &= np.roll(e, d, (0, 1))
    L = G.Land
    carve = [(L.X0 + a * 10, L.X0 + b * 10, L.Z0 + c * 10, L.Z0 + d * 10) for a, b, c, d, *_ in B.rects(f.T.astype(float), f.T.astype(int), f.T)] if G.D.get("under") else []
    for n, v in (("carve", carve), ("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models), ("doors", doors)):
        with open(os.path.join(folder, n + ".json"), "w", encoding="utf-8") as h:
            json.dump(v, h, ensure_ascii=False, separators=(",", ":"))
    k = {}
    for r in P.rows:
        k[r[0].split("/")[0]] = k.get(r[0].split("/")[0], 0) + 1
    print("부품 %d · 틀 %d · 문 %d" % (len(P.rows), len(P.kits), len(doors)), k)
    bad += ["반짝임 %s ↔ %s %s" % (P.rows[a][1], P.rows[b][1], P.rows[a][6][:3]) for a, b, *_ in B.flicker(P.rows)]
    soft = ("땅", "땅 밑", "층 돌", "이끼", "땅 자락", "턱 돌", "물가 바위", "물가 이끼", "밑바위", "턱 바위", "턱 풀")
    rows = [r for r in P.rows if r[8] and r[1] not in soft and r[0] not in ("땅/축대", "땅/돌계단")]
    lo, hi, _ = B.world_boxes(rows)
    for n, w, pts in L.PATHS:
        bad += ["길 %s %s" % (n, v) for v in CB.walk_check(lo, hi, [(x, z, S.at(x, z)) for x, z, _ in L.steps(pts, 4)], lambda x, z: S.at(x, z) if S.at(x, z) is not None else -99)]
    for b in bad if "전부" in sys.argv else bad[:40]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main(sys.argv[1]) else 0)
