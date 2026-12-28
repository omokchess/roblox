# -*- coding: utf-8 -*-
"""
mire_build.py — 늪지대 3판을 부품 표로 짓는다(2026-12-27). 배치표 = mire_plan_draw.py(월드 스터드), 설계서 = 회사/늪_설계.md.

  python tools/mire_build.py            → tools/mire_out/*.json + 검사
  GEO_DATA=tools/mire_out GEO_TOP=늪지대3 GEO_DIM=0.6 python tools/geo_studio.py push [구역 …]

땅 = canyon_sand.Sheet(축에 맞춘 납작한 판 + 층 가장자리 돌 겹)를 늪 색·늪 재질로. 바위 = 손으로 짠 본보기 여덟(SHAPE).
지하 = mire_deep.py, 꾸밈(나무·풀·물건) = mire_dress.py."""
import json
import math
import os
import sys
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "mire_out")
os.environ["GEO_DATA"] = OUT
import canyon_build as CB  # noqa: E402
import canyon_sand as N  # noqa: E402
import geo_build as B  # noqa: E402
import mire_plan_draw as M  # noqa: E402


class Same:
    """Sheet 가 보는 배치표 대신: 설계 단위 = 월드"""
    X0, X1, Z0, Z1, AT = M.X0, M.X1, M.Z0, M.Z1, (1700, -1400)
    real = staticmethod(lambda x, z: (x, z))


N.G, N.K, N.STEP, N.RISE = Same, 1.0, 2.0, 1.0
C, BED = 10, -28.0
B.C.update({
    "gr0": (66, 71, 42), "gr1": (73, 78, 45), "gr2": (81, 85, 50), "gr3": (90, 92, 55), "gr4": (99, 99, 62), "gr5": (57, 60, 38),
    "mud": (74, 60, 43), "mudD": (58, 48, 36), "mudL": (90, 75, 54), "bed": (52, 48, 38), "bedD": (42, 40, 34), "pit0": (62, 50, 52), "pit1": (52, 41, 50), "pit2": (42, 32, 46), "pit3": (32, 24, 40),
    "rk0": (72, 71, 56), "rk1": (81, 79, 62), "rk2": (91, 88, 68), "rk3": (62, 62, 50), "rkW": (50, 51, 41), "moss": (72, 80, 42), "mossD": (60, 67, 38), "mossL": (85, 92, 50), "roadS": (102, 87, 64), "roadD": (87, 74, 55), "roadL": (116, 100, 74), "pool": (40, 40, 25), "poolD": (33, 34, 22),
})
N.ROCK = ("rk0", "rk1", "rk3", "rk2", "rk0", "rk3", "rk1")
KIND = ["땅", "물", "섬", "구덩이", "터", "길"]

# ================================================================ 바위 본보기: (x0, x1, z0, z1, 높이 비, 이끼 덮개) — 상자를 0~1 로. 가장 큰 덩이가 먼저, 낮은 것이 옆에 붙는다
SHAPE = [
    [(0, .64, 0, .72, 1.0, 1), (.5, 1, .12, .9, .76, 1), (.08, .56, .56, 1, .54, 1), (.68, 1, .58, 1, .36, 0), (0, .24, .6, .92, .27, 1)],
    [(.18, .82, .1, .84, 1.0, 1), (0, .4, .3, 1, .62, 1), (.62, 1, 0, .58, .7, 0), (.5, .94, .62, 1, .44, 1), (0, .28, 0, .4, .33, 1)],
    [(0, .5, .2, 1, .86, 1), (.38, 1, 0, .66, 1.0, 1), (.56, .96, .5, 1, .5, 1), (0, .44, 0, .34, .42, 0), (.84, 1, .54, .8, .24, 1)],
    [(.26, 1, 0, .6, .94, 1), (0, .56, .26, .86, 1.0, 1), (.42, .9, .48, 1, .66, 0), (0, .3, 0, .36, .5, 1), (.1, .46, .78, 1, .3, 1)],
    [(0, .72, .32, 1, 1.0, 1), (.3, 1, 0, .5, .72, 1), (.64, 1, .42, .88, .82, 1), (0, .36, .04, .44, .46, 0)],
    [(.1, .9, .06, .66, 1.0, 1), (0, .52, .44, 1, .7, 1), (.46, 1, .52, .94, .56, 1), (.74, 1, .2, .6, .8, 0), (0, .2, .1, .4, .38, 1)],
    [(.34, 1, .24, 1, 1.0, 1), (0, .5, 0, .74, .8, 1), (.48, .92, 0, .36, .58, 1), (0, .38, .62, 1, .4, 0), (.2, .44, .8, 1, .22, 1)],
    [(0, .58, 0, .6, .9, 1), (.24, .86, .34, 1, 1.0, 1), (.7, 1, .08, .62, .6, 1), (0, .32, .5, .9, .48, 1), (.52, .8, 0, .3, .34, 0)],
]
# 물가 바위 한 줄: (시작, 끝, 바다 쪽으로, 윗면이 땅보다 얼마나) — 되풀이가 안 보이게 네 줄을 돌려 쓴다
SHORE = [(97, [(0, 22, 5, -2.4), (21, 34, 9, -5.6), (33, 58, 3.4, .6), (57, 66, 11, -7), (65, 84, 6, -3.4), (83, 97.4, 2.6, -1)]),
         (118, [(0, 31, 3, .4), (30, 41, 8, -4.4), (40, 52, 12, -7.6), (51, 80, 4.6, -1.8), (79, 96, 9.6, -5), (95, 118.4, 3.8, -.6)]),
         (83, [(0, 14, 10, -6), (13, 40, 4, -1.4), (39, 53, 7.4, -3.8), (52, 83.4, 2.8, .8)]),
         (131, [(0, 26, 6.6, -3), (25, 37, 12.4, -7.2), (36, 70, 3.2, -.2), (69, 88, 8.8, -4.6), (87, 101, 5, -2), (100, 131.4, 3.6, .5)])]


# 층 위 가장자리 한 줄: (시작, 끝, 안쪽으로, 바깥으로, 솟음, 돌인가) — 폭과 내민 길이가 다 다르게
LIPS = [(52, [(0, 11, 3.2, 2.4, .1, 0), (9.6, 14.2, 5.4, 3.6, .42, 1), (17, 21, 2.2, 4.8, .16, 0), (24.4, 37, 6.4, 1.5, .24, 0), (35.6, 39.6, 2.6, 4.2, .5, 1), (43, 50, 4.4, 3.3, .12, 0)]),
        (61, [(0, 5.4, 6.2, 2.8, .46, 1), (4.6, 18, 2.8, 1.8, .14, 0), (16.4, 24, 5.2, 4.4, .22, 0), (27.6, 32, 3.4, 3, .38, 1), (35, 48, 4.4, 2.2, .1, 0), (46.8, 53, 6.8, 5, .28, 0), (56, 60, 2.4, 3.6, .5, 1)]),
        (45, [(0, 8, 4.8, 4.2, .2, 0), (6.6, 11.4, 2.4, 2, .44, 1), (15, 29, 5.6, 2.7, .12, 0), (27.4, 32.6, 3, 5.2, .26, 0), (35.6, 41, 6, 3.2, .4, 1)]),
        (57, [(0, 13.4, 4, 1.7, .16, 0), (12, 16.6, 6.6, 4, .48, 1), (20, 26.4, 3, 3.8, .1, 0), (25, 34, 5, 2, .3, 0), (38, 42.4, 2.8, 4.8, .36, 1), (41.2, 54, 3.8, 2.6, .2, 0)])]


def grids():
    """칸마다 (땅인가, 높이, 종류) · 길 잔칸"""
    nx, nz = (M.X1 - M.X0) // C, (M.Z1 - M.Z0) // C
    m, h, k = np.zeros((nx, nz), bool), np.zeros((nx, nz)), np.zeros((nx, nz), int)
    for i in range(nx):
        for j in range(nz):
            x, z = M.X0 + i * C + 5, M.Z0 + j * C + 5
            y, kind = M.surface(x, z)
            if kind in ("바다", "구멍"):
                continue
            m[i, j] = True
            if kind == "바위":                                                               # 바위 밑 땅은 둘레 높이로
                y, kind = next((q[4] for q in reversed(M.GROUND) if M.ins(q[:4], x, z)), 8), "땅"
            if kind == "물":
                y = next(b for _, q, _, b in M.WATER if M.ins(q, x, z))
            h[i, j], k[i, j] = y, KIND.index(kind)
    F = N.F
    e = C / F
    road = np.zeros((nx * F, nz * F), bool)
    val = np.full(road.shape, np.nan)
    for _, w, pts in M.PATHS:
        for x, z, y in M.steps(pts, 3):
            for i in range(int((x - w / 2 - M.X0) // e), int((x + w / 2 - M.X0) // e) + 1):
                for j in range(int((z - w / 2 - M.Z0) // e), int((z + w / 2 - M.Z0) // e) + 1):
                    road[i, j], val[i, j] = True, y
    return m, h, k, road, val


class Mire(N.Sheet):
    """늪 땅: 길은 표에 적은 높이 그대로(물·낮은 땅 위로는 둑이 된다)"""

    INSET, ZERO = .04, 0.0
    FLAT = ("섬", "구덩이", "터")                                                              # 높이를 뭉개지 않고 표에 적은 그대로 두는 땅

    def __init__(self, m, h, k, road, val, heaps=()):
        near = val.copy()                                                                    # 길 옆 두 잔칸은 길 높이로 당겨 비탈을 눕힌다
        N.C = C
        self.kind = k.repeat(N.F, 0).repeat(N.F, 1)
        self.kind[road] = KIND.index("길")
        flat = np.isin(k, [KIND.index(q) for q in self.FLAT])
        super().__init__(m, h, heaps, flat=flat, zero=self.ZERO, road=None)
        y, r = self.y, road & self.m
        y[r] = np.round(near[r] / .7) * .7
        for _ in range(2):                                                                   # 길 높이를 한 번 고른다(꺾이는 데)
            s, n = np.zeros_like(y), np.zeros_like(y)
            for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                w = np.roll(r, d, (0, 1))
                s, n = s + np.where(w, np.roll(y, d, (0, 1)), 0), n + w
            y[r] = (s / np.maximum(n, 1))[r]
        y[r] = np.round(y[r] / .7) * .7
        self.y, self.road = np.round(y, 3), r
        self.rows, self.near = [], {}
        self._stones()
        self._lips()

    TOPS = {0: None, 1: ("bed", "Mud"), 2: ("gr3", "Grass"), 3: None, 4: ("mud", "Mud"), 5: ("roadS", "Ground")}

    def skin(self, kind, y, n):
        if kind == 0:
            if y < 6.5 and n % 3:
                return ("mudL", "mud", "gr5")[n % 3], "Ground" if n % 3 != 2 else "Grass"
            return ("gr5", "gr0", "gr1", "gr2", "gr3", "gr4")[min(5, max(0, int(y / 4) + (n % 4 == 1)))], "Grass"
        if kind == 3:
            return ("pit0", "pit1", "pit2", "pit3")[0 if y > 0 else 1 if y > -8 else 2 if y > -17 else 3], "Mud"
        if kind == 2:
            return ("gr3", "gr2", "gr2", "gr1")[n % 4], "Grass"
        if kind == 4:
            return ("mud", "mudD", "mudL", "mud", "mudD")[n % 5], "Mud"
        if kind == 5:
            return ("roadS", "roadD", "roadL", "roadS")[n % 4], "Ground"
        return ("bed", "bedD")[n % 2], "Mud"

    def build(self, P):
        low = np.where(self.m, self.y, 999)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            low = np.minimum(low, np.roll(np.where(self.m, self.y, 999), d, (0, 1)))
        e, self.paint, skins = C / N.F, np.zeros(self.y.shape, int), []
        for n, (q0, q1, r0, r1, y, kind) in enumerate(B.rects(self.y.T, (self.kind + 1).T, self.m.T)):
            a, b, c, d = M.X0 + q0 * e, M.X0 + q1 * e, M.Z0 + r0 * e, M.Z0 + r1 * e
            g = float(low[q0:q1, r0:r1].min())
            col, mat = self.skin(kind - 1, y, n)
            P.box("땅", a, b, y - 1, y, c, d, col, mat)
            P.box("땅 밑", a, b, min(g - 1.5, y - 3), y - 1, c, d, ("mudD", "rkW")[n % 2 or y - g > 26] if kind != 4 else "pit3", "Slate" if n % 2 or y - g > 26 else "Mud")      # 높은 벼랑 틈으로 진흙판이 비치지 않게
            self.paint[q0:q1, r0:r1] = n
            skins.append((col, mat))
        self.lay(P, self.rows)
        for x0, x1, y0, y1, z0, z1, rock, i, j in self.lips:                                 # 윗땅과 같은 색 풀 자락, 사이사이 반쯤 묻힌 돌
            c, mat = (rock, "Slate") if rock else skins[self.paint[i, j]]
            P.box("턱 돌" if rock else "땅 자락", x0, x1, y0, y1, z0, z1, c, mat)

    def _lips(self):
        """층 위 가장자리를 들쭉날쭉하게(2026-12-27 사용자: "땅이 위쪽에 딱 1자로 잘려있어서 부자연스러운 느낌"): 풀 자락은 돌 겹 위로 내밀고, 돌은 윗땅에 반쯤 묻는다"""
        e, self.lips = C / N.F, []
        for n, (ax, d, j, edge, a, b, hi, lo, reach) in enumerate(self.edges):
            Y, M_, W = (self.y, self.m, self.road) if ax == 1 else (self.y.T, self.m.T, self.road.T)
            L, row = LIPS[n * 3 % len(LIPS)]
            s, end = a * e, b * e
            u = s - n * 13.7 % L
            while u < end:
                for k, (p, q, back, out, dh, rock) in enumerate(row):
                    if n % 2:
                        p, q = L - q, L - p
                    p, q = max(s + .3, u + p), min(end - .3, u + q)
                    if q - p < 2:
                        continue
                    i0, i1 = int(p // e), min(b, int(q // e) + 1)
                    if W[i0:i1, j].any():
                        continue
                    top = float(Y[i0:i1, j].max())
                    o = j - d
                    deep = 0 <= o < Y.shape[1] and (M_[i0:i1, o] & ~W[i0:i1, o] & (abs(Y[i0:i1, o] - top) < .9)).all()
                    back, out = back if deep else min(back, 3.6), min(out, max(1.0, reach - .5))
                    r = sorted((edge - d * back, edge + d * out))
                    i = min(i1 - 1, int((p + q) / 2 // e))
                    x = (p + M.X0, q + M.X0, r[0] + M.Z0, r[1] + M.Z0) if ax == 1 else (r[0] + M.X0, r[1] + M.X0, p + M.Z0, q + M.Z0)
                    box = (x[0], x[1], max(min(top - 1.7, lo + .4), top - (11 if rock else 4.5)), top + dh + (n * 7 + k * 3) % 11 * .013, x[2], x[3])
                    self.lips.append((*box, ("rk0", "rk1", "rk3", "rk2")[(n + k) % 4] if rock else None, *((i, j) if ax == 1 else (j, i))))
                    for g in range(int(x[0] // 12), int(x[1] // 12) + 1):
                        for h in range(int(x[2] // 12), int(x[3] // 12) + 1):
                            self.near.setdefault((g, h), []).append(box)
                u += L

    def lay(self, P, rows):
        for x0, x1, y0, y1, z0, z1, cap, rock in rows:
            kind = self.kind[min(self.kind.shape[0] - 1, int(((x0 + x1) / 2 - M.X0) // 5)), min(self.kind.shape[1] - 1, int(((z0 + z1) / 2 - M.Z0) // 5))]
            if kind == 3:
                rock = ("pit1", "pit2", "pit0")[int(x0 + z0) % 3] if y1 > -10 else ("pit2", "pit3")[int(x0) % 2]
            elif cap:
                P.box("이끼", x0, x1, y1 - .4, y1, z0, z1, ("moss", "mossD")[int(x0) % 2], "Grass")
            P.box("층 돌", x0, x1, y0, y1 - (.4 if cap and kind != 3 else 0), z0, z1, rock, "Slate")

    def at(self, X, Z):
        e = C / N.F
        i, j = int((X - M.X0) // e), int((Z - M.Z0) // e)
        if not (0 <= i < self.m.shape[0] and 0 <= j < self.m.shape[1] and self.m[i, j]):
            return None
        return float(max([self.y[i, j]] + [b[3] for b in self.near.get((int(X // 12), int(Z // 12)), ()) if b[0] <= X <= b[1] and b[4] <= Z <= b[5]]))


def rocks(P, S):
    P.zone, P.group = "바위", "바위"
    for n, (x0, x1, z0, z1, top) in enumerate(M.ROCK):
        w, d = x1 - x0, z1 - z0
        base = [S.at(x0 + w * a, z0 + d * b) for a in (.02, .5, .98) for b in (.02, .5, .98)]
        g = min([v for v in base if v is not None] or [0])
        for i, (a, b, c, e, f, cap) in enumerate(SHAPE[n % len(SHAPE)]):
            if n // len(SHAPE) % 2:
                a, b = 1 - b, 1 - a
            if n // len(SHAPE) // 2 % 2:
                c, e = 1 - e, 1 - c
            q = (x0 + w * a, x1 - w * (1 - b), z0 + d * c, z1 - d * (1 - e))
            y = g + (top - g) * f + (n * .37 + i * .61) % 1
            band = g + (y - g) * (.3 + .06 * ((n + i) % 4))
            tone = ("rk0", "rk1", "rk2", "rk0", "rk3")[(n + i * 2) % 5]
            P.box("바위 밑동", *(q[0] - .7, q[1] + .7), min(g - 6, BED if i == 0 else g - 6), band, q[2] - .7, q[3] + .7, "rkW" if i % 2 else "rk3", "Slate")
            P.box("바위", q[0], q[1], band, y - (1.6 if cap else 0), q[2], q[3], tone, "Slate")
            if cap:
                P.box("바위 이끼", q[0] - .5, q[1] + .5, y - 1.6, y, q[2] - .5, q[3] + .5, ("moss", "mossL", "mossD")[(n + i) % 3], "Grass")


def den(P, S):
    """수렁 어귀를 품은 바위 무더기(M.DEN)"""
    P.zone, P.group = "바위", "수렁 어귀"
    for i, (a, b, c, d, y0, y1, cap) in enumerate(M.DEN):
        tone = ("rk0", "rk1", "rk3", "rk0", "rk2")[i * 2 % 5]
        if y0 is None:                                                                        # 땅에 박힌 덩이는 밑동을 한 단 굵게
            g = min(v for v in (S.at(x, z) for x in (a, b) for z in (c, d)) if v is not None)
            P.box("바위 밑동", a - .7, b + .7, BED, g + (y1 - g) * (.2 + .05 * (i % 3)), c - .7, d + .7, ("rkW", "rk3")[i % 2], "Slate")
            y0 = BED
        P.box("바위", a, b, y0, y1 - (1.6 if cap else 0), c, d, tone, "Slate")
        if cap:
            P.box("바위 이끼", a - .5, b + .5, y1 - 1.6, y1, c - .5, d + .5, ("moss", "mossL", "mossD")[i % 3], "Grass")


def shore(P, S):
    """섬 둘레: 물가 바위와 밑바위"""
    P.zone, P.group = "땅", "물가"
    m = S.m[::N.F, ::N.F]
    seq = 0
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):                                         # ax 0 = x 쪽으로 바다
        A = m if ax == 1 else m.T                                                            # A[줄 따라, 바깥]
        Y = (S.y if ax == 1 else S.y.T)[::N.F, ::N.F]
        for j in range(1, A.shape[1] - 1):
            on = A[:, j] & ~A[:, j + d]
            i = 0
            while i < len(on):
                if not on[i]:
                    i += 1
                    continue
                a = i
                while i < len(on) and on[i]:
                    i += 1
                u0, u1 = a * C + (M.X0 if ax == 1 else M.Z0), i * C + (M.X0 if ax == 1 else M.Z0)
                edge = (j + (d > 0)) * C + (M.Z0 if ax == 1 else M.X0)
                x, z = ((u0 + u1) / 2, edge) if ax == 1 else (edge, (u0 + u1) / 2)
                if M.ins(M.HOLE, x, z):
                    continue
                seq += 1
                L, row = SHORE[seq % 4]
                s = u0 - seq * 17 % 40
                while s < u1:
                    for p, q, o, dy in row:
                        p, q = max(u0 - 2, s + p), min(u1 + 2, s + q)
                        if q - p < 4:
                            continue
                        y = max(-1.5, float(Y[min(len(on) - 1, max(0, int((p + q) / 2 - (M.X0 if ax == 1 else M.Z0)) // C)), j]) + dy)
                        f = sorted((edge - d * 5, edge + d * o))
                        b = (p, q, *f) if ax == 1 else (*f, p, q)
                        seq += 1
                        P.box("물가 바위", b[0], b[1], BED, y, b[2], b[3], ("rk3", "rk0", "rkW", "rk1")[seq % 4], "Slate")
                        if dy > -2:
                            P.box("물가 이끼", b[0] - .3, b[1] + .3, y, y + .9, b[2] - .3, b[3] + .3, ("moss", "mossD")[seq % 2], "Grass")
                    s += L
    P.group = "밑바위"
    solid = m.copy()
    x0, x1, z0, z1 = M.HOLE
    solid[(x0 - M.X0) // C:(x1 - M.X0) // C, (z0 - M.Z0) // C:(z1 - M.Z0) // C] = False
    for q0, q1, r0, r1, *_ in B.rects(solid.T.astype(float), solid.T.astype(int), solid.T):
        P.box("밑바위", M.X0 + q0 * C + .05, M.X0 + q1 * C - .05, BED, -5.5, M.Z0 + r0 * C + .05, M.Z0 + r1 * C - .05, "rkW", "Slate")


def water(P, S):
    """못마다 물 한 장(네모로 나눔). 섬·둑·길이 있는 자리는 비운다"""
    P.zone, P.group = "땅", "물"
    e = C / N.F
    for n, (name, b, y, _) in enumerate(M.WATER):
        i0, i1, j0, j1 = (int((v - o) / e) for v, o in ((b[0] - 5, M.X0), (b[1] + 5, M.X0), (b[2] - 5, M.Z0), (b[3] + 5, M.Z0)))
        ok = np.zeros_like(S.m)
        ok[i0:i1, j0:j1] = S.m[i0:i1, j0:j1] & (S.y[i0:i1, j0:j1] < y - .15)
        for q0, q1, r0, r1, *_ in B.rects(ok.T.astype(float), ok.T.astype(int), ok.T):
            P.box("늪물", M.X0 + q0 * e, M.X0 + q1 * e, y - .5, y, M.Z0 + r0 * e, M.Z0 + r1 * e, ("pool", "poolD")[n % 5 == 2], "SmoothPlastic", t=.08, hit=False)


VIEWS = [   # (이름, 선 자리 x z, 볼 자리 x z, 볼 높이, 사람)
    ("휴식처에서", 2265, 660, 2180, 900, 14, True), ("큰나무 쪽", 2170, 1060, 1960, 1300, 8, True), ("수렁 바위 앞", 2110, 1320, 1950, 1320, 20, True), ("수렁 어귀", 1852, 1312, 1880, 1358, 12, True), ("수렁 굴 안", 1888, 1354, 1944, 1318, 5, True), ("제단 길", 2040, 902, 1710, 930, 16, True), ("마녀 섬", 2380, 1196, 2660, 1214, 14, True),
    ("큰길", 2300, 1480, 2560, 1640, 10, True), ("마을 북문", 2740, 1650, 2740, 1900, 12, True), ("서브보스", 2060, 1905, 1800, 1900, 4, True), ("서쪽 물가", 1560, 1180, 1640, 1400, 14, True), ("논", 2740, 2270, 2500, 2380, 5, True), ("동쪽 언덕", 3150, 1440, 2980, 1700, 14, True), ("북 언덕", 2010, 700, 1760, 600, 20, True),
]


def main():
    tone = dict(B.C)                                                                         # green_build 는 부르기만 해도 색표를 성역 돌색으로 덮는다(2026-12-28 "늪 본연의 탁한 색을 잃었어")
    import blocks as BL
    import green_build as GB
    B.C.update(tone)
    M.PATHS[:] = BL.roads("늪", M.PATHS)                                                     # 마을과 마른 등을 덩이째 올린다(2026-12-28)
    P, g = B.Parts(), grids()
    S = Mire(*g)
    g1, dcell, trails, box = BL.lift("늪", g, M.X0, M.Z0, C, N.F, (0, 0), np.isin(g[2], [KIND.index(q) for q in ("물", "구덩이", "터")]))
    N.Sheet.JUMP, was = 9.0, N.Sheet.JUMP
    S1 = Mire(*g1)
    N.Sheet.JUMP = was
    high = GB.raised(SimpleNamespace(D=dict(ups=[], ground=[]), flat=(), W=lambda b: b), g1, trails, 9)      # 높은 벼랑만 이음 땅과 같은 바위로
    tall = [(ax, *sorted((edge, edge + d * (reach + 6))), a * C / N.F - ax * (reach + 6), i * C / N.F + ax * (reach + 6)) for ax, d, j, edge, a, i, hi, lo, reach in S1.edges if hi - lo >= 9]
    inside = lambda b: any((lambda p, q: s - 2 < p < e + 2 and u - 1 < q < v + 1)(*((lambda x, z: (x, z) if ax == 1 else (z, x))((b[0] + b[1]) / 2 - M.X0, (b[4] + b[5]) / 2 - M.Z0))) for ax, u, v, s, e in tall)      # noqa: E731
    S1.rows, S1.lips = [b for b in S1.rows if not inside(b)], [b for b in S1.lips if not inside(b)] + high.lips
    S1.near = {k: [b for b in v if not inside(b)] for k, v in S1.near.items()}
    for k, v in high.near.items():
        S1.near.setdefault(k, []).extend(v)
    P.zone, P.group = "땅", "땅"
    S1.build(P)
    high.lay(P, high.rows)
    rough = CB.settle(P) if False else []
    shore(P, S)
    first = len(P.rows)
    rocks(P, S)
    den(P, S)
    water(P, S)
    lo, hi, _ = B.world_boxes(P.rows)                                                        # 바람 구멍과 수렁 안으로 나온 층 돌·물가 바위는 뺀다
    clog = np.zeros(len(P.rows), bool)
    for a, b, c, d in [w[1] for w in M.WIND] + [M.HOLE]:
        clog |= (lo[:, 0] < b - 1) & (hi[:, 0] > a + 1) & (lo[:, 2] < d - 1) & (hi[:, 2] > c + 1) & (hi[:, 1] > -60)
    first -= sum(1 for r, x in zip(P.rows[:first], clog) if x and r[0].startswith("땅/"))
    P.rows[:] = [r for r, x in zip(P.rows, clog) if not (x and r[0].startswith("땅/"))]
    views = [[n, x, z, S.at(x, z), tx, tz, ty, w] for n, x, z, tx, tz, ty, w in VIEWS]
    spots, doors = [], []
    for name in ("mire_dress", "mire_town", "mire_deep"):
        if os.path.exists(os.path.join(HERE, name + ".py")):
            rough += __import__(name).build(P, S, views, spots, doors) or []
    rough += BL.carry(P, first, S, S1, dcell, M.X0, M.Z0, C, box, spots, views, doors, lanes=M.PATHS)
    S = S1
    P.zone, P.group = "땅", "땅"
    print("덧댄 디딤돌", BL.ease(P, "늪", (0, 0)))
    B.unflicker(P.rows, rounds=12)
    os.makedirs(OUT, exist_ok=True)
    e = S.m[::N.F, ::N.F].copy()
    e[(M.HOLE[0] - M.X0) // C:(M.HOLE[1] - M.X0) // C, (M.HOLE[2] - M.Z0) // C:(M.HOLE[3] - M.Z0) // C] = True
    for _, (a, b, c, d), *_ in M.WIND:                                                        # 바람 굴 자리의 바다 지형도 판다
        e[(a - M.X0) // C:(b - M.X0) // C, (c - M.Z0) // C:(d - M.Z0) // C] = True
    f = e.copy()
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        f &= np.roll(e, d, (0, 1))
    carve = [(M.X0 + a * C, M.X0 + b * C, M.Z0 + c * C, M.Z0 + d * C) for a, b, c, d, *_ in B.rects(f.T.astype(float), f.T.astype(int), f.T)]
    for name, v in (("carve", carve), ("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models), ("doors", doors)):
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as g:
            json.dump(v, g, ensure_ascii=False, separators=(",", ":"))
    n = {}
    for r in P.rows:
        n[r[0].split("/")[0]] = n.get(r[0].split("/")[0], 0) + 1
    print("부품 %d" % len(P.rows), n)
    bad = rough + ["반짝임 %s ↔ %s %s" % (P.rows[a][1], P.rows[b][1], P.rows[a][6][:3]) for a, b, *_ in B.flicker(P.rows)]
    lo, hi, _ = B.world_boxes([r for r in P.rows if r[0].split("/")[0] in ("땅", "바위") and r[1] not in ("땅", "땅 밑", "층 돌", "이끼", "늪물", "땅 자락", "턱 돌") or r[0].split("/")[0] in ("꾸밈", "마을")])
    for name, _, pts in M.PATHS:
        bad += ["길 %s %s" % (name, v) for v in CB.walk_check(lo, hi, [(x, z, S.at(x, z)) for x, z, _ in M.steps(pts, 4)], lambda x, z: S.at(x, z) if S.at(x, z) is not None else -99)]
    lo, hi, _ = B.world_boxes([r for r in P.rows if r[8] and r[0].split("/")[0] in ("바위", "꾸밈", "나무")])          # 숨은 어귀는 늘 걸어 들어갈 수 있어야 한다
    bad += ["수렁 어귀 %s" % v for v in CB.walk_check(lo, hi, [(x, z, S.at(x, z)) for x, z, _ in M.steps(M.DEN_WAY, 3)], lambda x, z: S.at(x, z) if S.at(x, z) is not None else -99)]
    for b in bad[:50]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main() else 0)
