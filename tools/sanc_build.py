# -*- coding: utf-8 -*-
"""sanc_build.py — 탑의 성역 3판을 부품 표로 짓는다(2026-12-28). 자리 표 = sanc_plan.py, 글 = 회사/성역_설계.md

  python tools/sanc_build.py            → tools/sanc_out/*.json + 검사
  GEO_DATA=tools/sanc_out GEO_TOP=탑의성역3 GEO_DIM=0.6 python tools/geo_studio.py push [구역 …]     탑은 python tools/sanc_tower.py (옛 탑을 20도 돌려 옮김)

땅 = 다듬은 돌단(깔판 + 축대 + 돌계단), 바깥 띠와 바위 = 늪 3판과 같은 층층 판(mire_build)을 회백색으로. 좌표 = 설계도 (p, q)."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import canyon_build as CB  # noqa: E402
import geo_build as B  # noqa: E402
import mine_town  # noqa: E402,F401  (색 이름을 먼저 싣는다)
import mire_build as MB  # noqa: E402
import sanc_plan as M  # noqa: E402

OUT = os.environ["GEO_DATA"] = os.path.join(HERE, "sanc_out")
LI, SL, SA = "Limestone", "Slate", "Sandstone"
B.C.update({
    "st0": (206, 202, 186), "st1": (190, 186, 171), "st2": (170, 167, 154), "st3": (146, 145, 134), "st4": (122, 123, 115), "st5": (98, 99, 94), "stW": (218, 214, 200), "stK": (74, 75, 74),
    "du0": (152, 149, 137), "du1": (145, 143, 132), "du2": (159, 156, 144), "du3": (139, 137, 127), "du4": (164, 161, 149), "grv": (132, 131, 122),
    "rk0": (156, 154, 143), "rk1": (166, 163, 151), "rk2": (176, 173, 160), "rk3": (145, 143, 133), "rkW": (126, 125, 117), "moss": (170, 167, 154), "mossD": (156, 154, 142), "mossL": (184, 180, 166),
    "mr0": (190, 186, 171), "mr1": (176, 173, 159), "mr2": (206, 202, 186), "mr3": (160, 158, 146), "mrW": (182, 178, 164), "mrK": (122, 123, 115), "kao": (218, 214, 200), "kaoD": (196, 192, 177),           # 집(mine_town.shell)의 색을 성역 돌로
    "wd": (128, 116, 98), "wdD": (92, 84, 72), "wdL": (150, 138, 118), "wf0": (136, 124, 105), "wf1": (122, 111, 94), "wf2": (146, 133, 113), "wf3": (112, 102, 87), "winL": (226, 190, 132), "linen": (206, 196, 172), "linenD": (182, 172, 150),
    "blu": (122, 202, 255), "ochreD": (150, 140, 118), "copD": (128, 132, 124),
    "pv0": (184, 180, 166), "pv1": (177, 173, 159), "pv2": (170, 167, 154), "pv3": (164, 161, 148),                                    # 깔판: 서로 가깝게(얼룩져 보이지 않게)
    "ir": (62, 64, 68), "irD": (44, 46, 50), "irR": (92, 78, 70), "amber": (255, 190, 104), "ochI": (150, 140, 118), "ochJ": (132, 124, 106), "rustD": (92, 78, 70),
    "blk": (22, 30, 40), "blkD": (17, 24, 33),
})
X, Z = (lambda p: M.AT[0] + p), (lambda q: M.AT[1] + q)
OUTER = M.GROUND[0][5]
# 바깥 띠의 낮은 굴곡: (서, 동, 북, 남, 높이)
SWELL = [(110, 500, 124, 146, 15.6), (426, 500, 334, 378, 15.4), (140, 168, 150, 330, 16.2), (846, 976, 264, 276, 15.4), (846, 936, 374, 380, 12.8), (124, 158, 780, 940, 15.6), (142, 160, 1080, 1250, 16.4), (440, 540, 1000, 1030, 12.6), (440, 556, 1200, 1284, 15.4),
         (850, 936, 1250, 1284, 15.8), (1244, 1270, 860, 930, 15.6), (1250, 1294, 540, 640, 15.2), (1262, 1284, 760, 900, 16), (1264, 1270, 200, 360, 15.6), (700, 1030, 124, 148, 15.2), (170, 420, 434, 446, 15.4), (30, 56, 600, 650, 15.8), (1346, 1390, 610, 650, 15.4), (1346, 1392, 746, 790, 12.8), (600, 640, 1346, 1390, 15.6), (770, 840, 1346, 1390, 13)]


def cells():
    """1 스터드 = 반 칸인 2 스터드 표: (높이, 종류 번호). 바위는 뺀 맨땅"""
    n = M.SIZE[0] // 2
    y, k = np.full((n, n), float(M.SEA)), np.zeros((n, n), int)
    put = lambda b, v, i, on=None: (y.__setitem__(np.s_[b[0] // 2:b[1] // 2, b[2] // 2:b[3] // 2], v), k.__setitem__(np.s_[b[0] // 2:b[1] // 2, b[2] // 2:b[3] // 2], i))  # noqa: E731
    for b in M.LAND:
        put(b, 14, 1)
    for i, g in enumerate(M.GROUND[1:]):
        put(g[:4], g[4], i + 2)
    for i, b in enumerate(M.ISLES):
        put(b, 13, 60)
    for i, s in enumerate(M.STAIRS):
        put(s[1:5], min(s[6:8]), 100 + i)
    for b in M.CUTS:
        put(b, M.SEA, 0)
    return y, k


# ================================================================ 깔판
# 깔판 무늬 둘: (줄 깊이, 줄 안에서 끊는 자리). 줄마다 다르게 손으로 끊었다
PAVE = {
    "큰": (128, [(18, (0, 26, 44, 74, 92, 128)), (13, (0, 14, 48, 66, 98, 114)), (22, (0, 30, 52, 86, 128)), (15, (0, 20, 38, 60, 94, 110)), (19, (0, 12, 42, 78, 100, 128)), (12, (0, 24, 56, 70, 104, 120)), (21, (0, 34, 62, 82, 116))]),
    "잔": (96, [(9, (0, 11, 24, 34, 50, 60, 76, 86)), (12, (0, 16, 28, 44, 54, 70, 82)), (8, (0, 9, 20, 36, 46, 62, 72, 88)), (11, (0, 14, 32, 42, 58, 68, 84)), (10, (0, 7, 22, 38, 52, 64, 80, 90)), (13, (0, 18, 30, 48, 66, 78))]),
}


def on_road(p, q, grow=0.0):
    for _, w, pts in M.ROADS:
        for (a, b), (c, d) in zip(pts, pts[1:]):
            L = math.dist((a, b), (c, d)) or 1
            t = min(1, max(0, ((p - a) * (c - a) + (q - b) * (d - b)) / L / L))
            if math.dist((p, q), (a + (c - a) * t, b + (d - b) * t)) < w / 2 + grow:
                return True
    return any(b[0] - grow < p < b[1] + grow and b[2] - grow < q < b[3] + grow for b in M.STREET)


def pave(P, a, b, c, d, y, kind, seed, tone=("pv1", "pv2", "pv0", "pv1", "pv3", "pv2")):
    """네모 [a, b] × [c, d] 에 돌판을 깐다. 길 위의 판은 밝고 닳아 매끈하다"""
    L, rows = PAVE[kind]
    span = sum(r[0] for r in rows)
    v, i = c - (c + seed * 7) % span, 0
    while v < d:
        h, cuts = rows[i % len(rows)]
        if v + h > c:
            u = a - (a + seed * 13 + i // len(rows) * 29) % L
            while u < b:
                for j, (s, e) in enumerate(zip(cuts, (*cuts[1:], L))):
                    p0, p1, q0, q1 = max(a, u + s), min(b, u + e), max(c, v), min(d, v + h)
                    if p1 - p0 < .5 or q1 - q0 < .5:
                        continue
                    n = (i * 5 + j * 3 + seed + int(u // L) * 2) % 11
                    road = on_road((p0 + p1) / 2, (q0 + q1) / 2, 1.5)
                    P.box("길돌" if road else "깔판", X(p0) + .1, X(p1) - .1, y - 1.5, y + (.04 * (n % 3) if road else .035 * n), Z(q0) + .1, Z(q1) - .1, (("st0", "stW", "st1")[n % 3] if road else tone[n % len(tone)]), LI)
                u += L
        v, i = v + h, i + 1


def ground(P, Y, K):
    P.zone, P.group = "땅", "돌단"
    low = Y.copy()
    for ax in (0, 1):
        for s in (1, -1):
            low = np.minimum(low, np.roll(Y, s, ax))
    ok = (K >= 2) & (K < 100)
    for n, (q0, q1, r0, r1, y, k) in enumerate(B.rects(Y.T, K.T, ok.T)):
        a, b, c, d = q0 * 2, q1 * 2, r0 * 2, r1 * 2
        g = float(low[q0:q1, r0:r1].min())
        name = "못 돌판" if k == 60 else M.GROUND[k - 1][5]
        P.box("돌단 속", X(a), X(b), min(g - 3, y - 6), y - .7, Z(c), Z(d), "st5" if y > 10 else "stK", SL)
        if y < 10:                                                                           # 물 밑바닥
            continue
        pave(P, a, b, c, d, y, "잔" if name in ("고리 마을", "탑 기단", "못 돌판") else "큰", k * 3)


# ================================================================ 축대
COURSE, BLOCK, JUT = (4.2, 3.4, 5.0, 3.8, 4.6), (9.0, 14.4, 7.4, 11.6, 16.2, 8.2, 12.4), (.5, 1.0, .7, 1.5, .4, .9)


def wall(P, ax, a, b, f, d, lo, hi, seed):
    """a~b 를 따라 선 축대. f = 땅 가장자리, d = 바깥 쪽. 줄눈이 어긋난 큰 돌, 위에는 갓돌(군데군데 빠졌다)"""
    def box(name, s, e, y0, y1, i, o, c, m):
        q = sorted((f - d * i, f + d * o))
        P.box(name, *((X(s) + .06, X(e) - .06, y0 + .05, y1 - .05, Z(q[0]), Z(q[1])) if ax == "p" else (X(q[0]), X(q[1]), y0 + .05, y1 - .05, Z(s) + .06, Z(e) - .06)), c, m)
    n = max(1, math.ceil((b - a) / 200))                                                     # 뒷판: 뒤가 빈 자리에서 줄눈으로 하늘빛이 새지 않게
    for k in range(n):
        box("축대 속", a + (b - a) * k / n - .06, a + (b - a) * (k + 1) / n + .06, lo - 1.4, hi - .5, 3.7 + .05 * (k % 2), -1.4 - .05 * (k % 2), "st4", SL)
    y, i, top = lo - 1.5, 0, hi - 2.4
    while y < top - .3:
        h = COURSE[(i + seed) % 5]
        h = top - y if top - y - h < 1.8 else h
        s, j = a, i * 3 + seed
        while s < b - .2:
            L = BLOCK[j % 7]
            e = b if b - s < L + 4 else s + L
            n = (j * 5 + i) % 6
            box("축대", s, e, y, y + h, 3.4, JUT[n], ("st2", "st3", "st1", "st4", "st2", "st3")[n], LI if n % 2 else SL)
            s, j = e, j + 1
        y, i = y + h, i + 1
    s, j = a, seed * 2
    while s < b - .2:
        L = BLOCK[(j + 3) % 7] + 3
        e = b if b - s < L + 5 else s + L
        if (j * 7 + seed) % 9:                                                               # 아홉에 하나는 갓돌이 빠진 자리
            box("갓돌", s, e, hi - 2.4, hi + .42 + .1 * (j % 3), 4.2, 1.9, ("st0", "st1", "stW")[j % 3], LI)
        else:
            box("갓돌 빠진 자리", s, e, hi - 2.4, hi - .1, 2.6, .5, "st4", SL)
        s, j = e, j + 1


def walls(P, Y, K):
    P.group = "축대"
    seed = 0
    for ax, y, k in (("q", Y, K), ("p", Y.T, K.T)):                                          # y[가로지르는, 따라가는]
        for i in range(1, y.shape[0]):
            A, B_ = y[i - 1], y[i]
            for d, hi, lo, kh, kl in ((1, A, B_, k[i - 1], k[i]), (-1, B_, A, k[i], k[i - 1])):
                on = (hi - lo >= 2) & (kh >= 2) & (kh < 100) & (hi > 10) & (kl > 0)
                j = 0
                while j < len(on):
                    if not on[j]:
                        j += 1
                        continue
                    e = j
                    while e < len(on) and on[e] and hi[e] == hi[j] and (kl[e] >= 100) == (kl[j] >= 100):
                        e += 1
                    if kl[j] < 100 and e - j >= 1:
                        seed += 1
                        wall(P, ax, j * 2, e * 2, i * 2, d, float(lo[j:e].min()), float(hi[j]), seed)
                    j = e


# ================================================================ 돌계단
def stairs(P):
    P.group = "돌계단"
    for n, (name, a, b, c, d, way, lo, hi) in enumerate(M.STAIRS):
        along = (a, b) if way in "EW" else (c, d)
        wide = (c, d) if way in "EW" else (a, b)
        run, k = along[1] - along[0], max(2, math.ceil((hi - lo) / 1.0))
        side = 4.2 if wide[1] - wide[0] >= 60 else 3 if wide[1] - wide[0] >= 40 else 0
        up = way in "ES"

        def box(nm, s, e, y0, y1, u, v, col, mat):                                           # s, e = 아래에서부터 잰 거리
            t = sorted((along[0] + s, along[0] + e)) if up else sorted((along[1] - s, along[1] - e))
            P.box(nm, *((X(t[0]), X(t[1]), y0, y1, Z(u), Z(v)) if way in "EW" else (X(u), X(v), y0, y1, Z(t[0]), Z(t[1]))), col, mat)
        u0, u1 = wide[0] + side, wide[1] - side
        for i in range(k):
            s, y = run * i / k, lo + (hi - lo) * (i + 1) / k
            y = y - .06 if i == k - 1 else y
            w, m, p = u1 - u0, 1 + int((u1 - u0) // 15), u0
            for j in range(m):                                                               # 단마다 돌 서넛
                q = u1 if j == m - 1 else u0 + w * (j + 1) / m + ((i * 5 + j * 3) % 7 - 3) * .8
                r = (i * 3 + j * 2 + n) % 5
                box("디딤돌", s - .1 * (r % 3), min(run, s + run / k * 3), y - (hi - lo) / k - 1.2, y - .02 * (r % 2), p + .05, q - .05, ("st0", "st1", "stW", "st2", "st1")[r], LI)
                p = q
        for i in range(0, k, 3):                                                             # 속
            box("계단 속", run * i / k + 1, run, lo - 3, lo + (hi - lo) * i / k - .3, u0 + .1, u1 - .1, "st4", SL)
        if side:                                                                             # 양옆 소맷돌: 층층이 물린 큰 돌
            t = max(3, round(run / 14))
            for sd in (0, 1):
                u, v = (wide[0], u0) if sd == 0 else (u1, wide[1])
                for i in range(t):
                    y = lo + (hi - lo) * (i + 1) / t
                    r = (i + sd * 2 + n) % 4
                    box("소맷돌", run * i / t + .08, run * (i + 1) / t - .08, lo - 2, y + 1.7 + .2 * (r % 2), u + (.0 if sd == 0 else .06), v - (.06 if sd == 0 else 0), ("st1", "st2", "st0", "st3")[r], LI)
                    box("소맷돌 갓", run * i / t - .3, run * (i + 1) / t + .3, y + 1.7, y + 2.7 + .1 * r, u - .5, v + .5, ("stW", "st0", "st1", "st0")[r], LI)


# ================================================================ 바깥 띠 · 바위
class Land:
    X0, X1, Z0, Z1 = M.AT[0], M.AT[0] + M.SIZE[0], M.AT[1], M.AT[1] + M.SIZE[1]
    HOLE = (-9999, -9998, -9999, -9998)
    ROCK = [(X(a), X(b), Z(c), Z(d), y) for a, b, c, d, y in M.ROCK]
    GROUND = [(X(0), X(1400), Z(0), Z(1400), 14)] + [(X(a), X(b), Z(c), Z(d), y) for a, b, c, d, y in SWELL]
    WATER, WIND, DEN = [], [], []
    PATHS = [(n, w, [(X(p), Z(q), 14) for p, q in pts]) for n, w, pts in (("서", 24, [(14, 700), (126, 700)]), ("북", 16, [(600, 14), (600, 100)]), ("광산", 16, [(1060, 14), (1060, 174)]), ("동", 16, [(1384, 700), (1268, 700)]), ("남", 16, [(700, 1384), (700, 1268)]))]
    ins, steps = staticmethod(MB.M.ins), staticmethod(MB.M.steps)

    @staticmethod
    def surface(x, z):
        p, q = x - M.AT[0], z - M.AT[1]
        y, k = M.ground(p, q)
        if k == "바다":
            return y, k
        if k == "계단" or any(M.ins(g, p, q) for g in M.GROUND[1:]):
            return 14, "터"
        y = next((s[4] for s in reversed(SWELL) if M.ins(s, p, q)), 14)
        return y, "바위" if k == "바위" else "땅"


class Ash(MB.Mire):
    def skin(self, kind, y, n):
        if kind == 5:
            return ("st1", "st2", "st0", "st1")[n % 4], LI
        return ("du1", "du0", "du2", "du3", "du0", "du4", "grv")[(n * 3 + int(y)) % 7], LI


def outer(P, K):
    MB.M = Land
    for k in ("X0", "X1", "Z0", "Z1"):
        setattr(MB.Same, k, getattr(Land, k))
    MB.Same.AT = (0, 0)
    S = Ash(*MB.grids())
    P.zone, P.group = "땅", "바깥 띠"
    first = len(P.rows)
    S.build(P)
    own = K >= 2                                                                            # 돌단·계단 밑에 깔린 것은 뺀다(안 보인다)
    keep = []
    for r in P.rows[first:]:
        (x, y, z), (w, _, d) = r[6][:3], r[5]
        i0, i1, j0, j1 = (int(v) for v in ((x - w / 2 - X(0)) // 2, (x + w / 2 - X(0)) // 2 + 1, (z - d / 2 - Z(0)) // 2, (z + d / 2 - Z(0)) // 2 + 1))
        if not own[max(0, i0):i1, max(0, j0):j1].mean() > .92:
            keep.append(r)
    P.rows[first:] = keep
    MB.rocks(P, S)
    facing(P, S)
    MB.shore(P, S)
    for r in P.rows:
        if r[0].split("/")[0] == "바위" or r[0] in ("땅/바깥 띠", "땅/물가", "땅/밑바위"):
            r[3] = {"Grass": LI, "Mud": LI, "Ground": LI, SA: LI, SL: LI}.get(r[3], r[3])
            r[1] = r[1].replace("이끼", "마루")
    return S


# 큰 바위 옆면: 땅에서 솟은 얇은 돌판이 겹겹이 기대 섰다. (왼, 오른, 꼭대기 비율, 두께, 색) — 면마다 돌려 쓰는 네 벌
FACE = [
    [(.02, .30, .74, 1.6, "rk2"), (.34, .52, .46, 3.0, "rk1"), (.56, .84, .88, 1.2, "rk1"), (.70, .96, .30, 3.6, "rk0")],
    [(.05, .22, .38, 3.2, "rk0"), (.20, .58, .82, 1.0, "rk1"), (.42, .66, .24, 4.0, "rk3"), (.74, .97, .60, 2.2, "rk2")],
    [(.00, .42, .56, 1.8, "rk1"), (.10, .28, .28, 3.8, "rk3"), (.48, .70, .92, 1.4, "rk2"), (.66, .94, .42, 2.8, "rk0")],
    [(.03, .36, .90, 1.3, "rk2"), (.30, .48, .34, 3.4, "rk0"), (.55, .78, .52, 2.4, "rk3"), (.82, .99, .78, 1.0, "rk1")],
]


def facing(P, S):
    """맨 상자 같던 큰 바위 옆면에 결을 준다. 다른 바위에 묻히는 면·바다 쪽·길을 막는 면은 뺀다"""
    P.zone, P.group = "바위", "바위 결"
    rows = [r for r in P.rows if r[0] == "바위/바위"]
    body = [r for r in rows if r[1] == "바위"]
    box = lambda r: [r[6][i] + s * r[5][i] / 2 for i in range(3) for s in (-1, 1)]           # noqa: E731
    al = [box(r) for r in body]
    low = {tuple(round(v, 1) for v in (r[6][0], r[6][2])): box(r) for r in rows if r[1] == "바위 밑동"}
    for n, b in enumerate(al):
        top, f = b[3], low.get((round((b[0] + b[1]) / 2, 1), round((b[4] + b[5]) / 2, 1)))
        for k, (ax, d) in enumerate((("x", -1), ("x", 1), ("z", -1), ("z", 1))):              # ax = 면이 바라보는 축
            s, e = (b[4], b[5]) if ax == "x" else (b[0], b[1])
            w = e - s
            if w < 22 or f is None:
                continue
            at0 = (b[0] if d < 0 else b[1]) if ax == "x" else (b[4] if d < 0 else b[5])
            for u, v, h, t, c in FACE[(n * 3 + k) % 4]:
                u, v = s + w * u, s + w * v
                pts = [(at0 + d * o, m) if ax == "x" else (m, at0 + d * o) for o in (1, 6.5) for m in (u, (u + v) / 2, v)]
                gs = [S.at(x, z) for x, z in pts]
                if None in gs or min(gs) < 5 or max(gs) - min(gs) > 4 or any(on_road(x - M.AT[0], z - M.AT[1], 1) or M.ground(x - M.AT[0], z - M.AT[1])[1] == "계단" for x, z in pts):
                    continue
                g = min(gs)                                                                 # 맨땅 높이(M.ground 는 바위 꼭대기를 준다)
                y1 = g + (top - g) * h
                x, z = pts[1]
                if any(o is not b and o[0] < x < o[1] and o[4] < z < o[5] and o[3] > y1 for o in al):
                    continue
                q = sorted((at0 - d * 1, at0 + d * (t + .7)))
                a = (q[0], q[1], g - 4, y1, u, v) if ax == "x" else (u, v, g - 4, y1, q[0], q[1])
                P.box("바위 결", *a, c, LI)
                P.box("바위 결 마루", a[0] - .3, a[1] + .3, y1, y1 + 1.1, a[4] - .3, a[5] + .3, "moss", LI)


def water(P):
    P.zone, P.group = "땅", "검은 물"
    for (a, b, c, d), y in M.WATER:
        holes = [g[:4] for g in M.GROUND if g[5] == "탑 기단"] if a < 900 else M.ISLES
        us = sorted({a, b} | {min(b, max(a, v)) for h in holes for v in h[:2]})
        vs = sorted({c, d} | {min(d, max(c, v)) for h in holes for v in h[2:4]})
        ok = np.array([[not any(M.ins(h, (u0 + u1) / 2, (v0 + v1) / 2) for h in holes) for u0, u1 in zip(us, us[1:])] for v0, v1 in zip(vs, vs[1:])])
        for q0, q1, r0, r1, *_ in B.rects(ok.astype(float), ok.astype(int), ok):
            P.box("검은 물", X(us[q0]), X(us[q1]), y - .5, y, Z(vs[r0]), Z(vs[r1]), "blk", "SmoothPlastic", t=.06, hit=False)


VIEWS = [   # (이름, 선 자리 p q, 볼 자리 p q, 볼 높이, 사람)
    ("버림", 60, 700, 700, 700, 200, 0), ("서문_밖", 60, 700, 700, 700, 220, 1), ("서문_위", 190, 700, 700, 700, 150, 1), ("참배로", 300, 690, 700, 700, 130, 1), ("마을_서쪽", 452, 760, 450, 500, 46, 1), ("해자_남서", 470, 930, 700, 700, 110, 1), ("탑_남쪽계단", 700, 940, 700, 700, 130, 1),
    ("광산문", 1060, 60, 1060, 320, 60, 1), ("토막_안", 1060, 300, 1060, 460, 40, 1), ("토막_뒤", 1060, 456, 700, 700, 180, 1), ("회랑", 400, 330, 260, 230, 60, 1), ("회랑_윗단", 330, 220, 240, 240, 62, 1), ("동문", 1360, 700, 1000, 700, 60, 1), ("동쪽_마당", 1200, 600, 1060, 760, 34, 1),
    ("못", 1262, 1000, 1080, 1140, 16, 1), ("못_가운데", 1115, 1090, 1000, 1010, 26, 1), ("남문", 700, 1370, 700, 1000, 90, 1), ("남쪽_마당", 760, 1220, 620, 1040, 40, 1), ("야영지", 420, 990, 240, 1140, 44, 1), ("야영지_윗단", 200, 1090, 280, 1180, 48, 1), ("북문", 600, 60, 620, 400, 90, 1),
    ("하늘_남서", -200, 1700, 700, 700, 60, 0), ("하늘_북동", 1700, -300, 700, 700, 60, 0), ("허무는_자리", 900, 560, 800, 640, 60, 1), ("동쪽_둘레", 1262, 860, 1262, 400, 40, 1),
    ("안_여관", 429, 556, 396, 566, 42, 0), ("안_잡화점", 429, 852, 396, 848, 42, 0), ("안_약방", 552, 970, 545, 1004, 42, 0), ("안_금고", 852, 970, 852, 1004, 43, 0), ("안_대장간", 970, 838, 1004, 856, 42, 0), ("안_교당", 970, 550, 1006, 550, 46, 0), ("안_기록소", 804, 430, 797, 396, 45, 0),
    ("여관_앞", 480, 580, 412, 560, 56, 1), ("금고_앞", 830, 930, 852, 988, 56, 1), ("대장간_앞", 925, 830, 988, 850, 60, 1), ("교당_앞", 925, 580, 988, 550, 60, 1), ("기록소_앞", 770, 470, 800, 412, 64, 1), ("잡화점_앞", 478, 880, 412, 850, 54, 1), ("약방_앞", 520, 930, 548, 988, 54, 1),
    ("탑_문앞", 700, 866, 700, 700, 90, 1), ("탑_속_위", 690, 728, 702, 702, 560, 0), ("탑_속", 700, 764, 700, 660, 26, 1), ("탑_기단", 838, 850, 730, 730, 90, 1), ("탑_북동", 1010, 430, 700, 700, 300, 0), ("탑_북동_하늘", 1000, 380, 700, 700, 470, 0),
]


def main():
    P = B.Parts()
    Y, K = cells()
    ground(P, Y, K)
    walls(P, Y, K)
    stairs(P)
    water(P)
    S = outer(P, K)

    def at(p, q):
        y, k = M.ground(p, q)
        return y if k == "계단" or any(M.ins(g, p, q) for g in M.GROUND[1:]) else S.at(X(p), Z(q))
    bad = []
    if os.path.exists(os.path.join(HERE, "sanc_dress.py")):
        bad += __import__("sanc_dress").build(P, at, sys.modules[__name__]) or []
    B.unflicker(P.rows, rounds=20)
    os.makedirs(OUT, exist_ok=True)
    views = [[n, X(p), Z(q), at(p, q) if at(p, q) is not None else (14 if who else 900), X(u), Z(v), y, bool(who)] for n, p, q, u, v, y, who in VIEWS]
    spots = [dict(zone="땅", name=n, tag="TeleportSpot", at=[X(p), at(p, q) + 3, Z(q)], yaw=yaw, attributes=dict(SpotName=n, Region="탑의 성역")) for n, p, q, yaw in (("서문", 90, 700, -90), ("고리 마을", 450, 700, -90), ("떨어진 탑", 1060, 160, 180), ("가라앉은 열주", 950, 1090, -90), ("야영지", 400, 986, 90))]
    for name, v in (("carve", []), ("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models), ("doors", P.__dict__.get("doors", []))):
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as g:
            json.dump(v, g, ensure_ascii=False, separators=(",", ":"))
    k = {}
    for r in P.rows:
        k[r[0]] = k.get(r[0], 0) + 1
    print("부품 %d · 틀 %d" % (len(P.rows), len(P.kits)), k)
    bad += ["반짝임 %s ↔ %s %s" % (P.rows[a][1], P.rows[b][1], P.rows[a][6][:3]) for a, b, *_ in B.flicker(P.rows)]
    lo, hi, _ = B.world_boxes([r for r in P.rows if r[8]])
    for name, w, pts in M.ROADS:
        way = []
        for (a, b), (c, d) in zip(pts, pts[1:]):
            n = int(math.dist((a, b), (c, d)) // 4)
            way += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n + 1)]
        way = [v for v in way if math.dist(v, (700, 700)) > 134]
        bad += ["길 %s %s" % (name, v) for v in CB.walk_check(lo, hi, [(X(p), Z(q), at(p, q)) for p, q in way], lambda x, z: at(x - X(0), z - Z(0)) or -99) if not v.endswith("단차 -2.0")]          # 디딤돌은 높이 1 씩: 2 스터드를 내려가면 두 단
    for b in bad if "전부" in sys.argv else bad[:40]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main() else 0)
