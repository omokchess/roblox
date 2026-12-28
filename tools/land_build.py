# -*- coding: utf-8 -*-
"""land_build.py — 여덟 지역을 잇는 땅(2026-12-28)을 부품 표로 짓는다. 손 배치표 = land_plan.py, 글 = 회사/대륙_합치기_구상.md

  python tools/land_build.py 그림        → C:/claude/이음땅_설계도.png (높이만 셈해서 그린다)
  python tools/land_build.py            → tools/land_out/*.json + 검사
  GEO_DATA=tools/land_out GEO_TOP=이음땅 python tools/geo_studio.py push [구역 …]

땅 엔진 = green_build(층층 판·벼랑 바위·바위 턱). 넓어서 칸을 20 으로 키웠다. 좌표는 대륙 좌표.
지역이 이미 선 자리(continent_scan.py 가 잰 표)는 한 칸만 파고들어 밑으로 들어간다. 지역 가장자리 높이에서 시작해 멀어지며 제 높이로 풀리고(raster),
색과 재질도 지역 빛에서 이음 땅 빛으로 번진다(blend). 강은 땅을 다 붙인 뒤에 긋는다(carve)."""
import json
import math
import os
import sys
import warnings
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import canyon_build as CB  # noqa: E402
import continent  # noqa: E402
import continent_scan as CS  # noqa: E402
import geo_build as B  # noqa: E402
import green_build as GB  # noqa: E402
import land_plan as L  # noqa: E402
import mire_build as MB  # noqa: E402
import plain_dress as PD  # noqa: E402

CELL, E, X0, Z0, NX, NZ = 20, 10, -4000, -5000, 400, 500
MB.C = CELL
WARP = [(60, 0), (100, 20), (40, -20), (80, 40), (140, 0), (60, -40), (40, 20), (100, -20), (80, 60), (60, 20), (120, -20), (40, 0), (80, -40), (100, 40)]   # (띠 폭, 밀기): 표의 곧은 변을 들쭉날쭉하게
SLAB = [   # 판 나누기: 240 네모 하나를 넓은 네모 여덟로(잔칸 = 10). 손으로 짠 넷을 돌려 쓴다 — "작고 촘촘한 바위 대신 넓은 바위"
    [(0, 10, 0, 8), (10, 24, 0, 6), (10, 17, 6, 15), (17, 24, 6, 14), (0, 10, 8, 17), (10, 17, 15, 24), (17, 24, 14, 24), (0, 10, 17, 24)],
    [(0, 7, 0, 11), (7, 16, 0, 9), (16, 24, 0, 12), (7, 16, 9, 18), (0, 7, 11, 24), (16, 24, 12, 20), (7, 16, 18, 24), (16, 24, 20, 24)],
    [(0, 13, 0, 7), (13, 24, 0, 9), (0, 6, 7, 16), (6, 13, 7, 16), (13, 24, 9, 17), (0, 13, 16, 24), (13, 24, 17, 24)],
    [(0, 8, 0, 10), (8, 18, 0, 8), (18, 24, 0, 13), (8, 18, 8, 17), (0, 8, 10, 18), (18, 24, 13, 24), (0, 8, 18, 24), (8, 18, 17, 24)],
]
PEAK = [   # 돌산 본보기: 아래부터 (x0, x1, z0, z1, 높이 비) — 반폭의 배수
    [(-1, .94, -.9, 1, .15), (-.84, .72, -.8, .84, .33), (-.66, .6, -.5, .72, .52), (-.5, .34, -.42, .44, .71), (-.36, .16, -.3, .2, .87), (-.24, .02, -.24, .06, 1)],
    [(-.9, 1, -1, .86, .2), (-.6, .9, -.86, .6, .4), (-.44, .74, -.6, .5, .58), (-.1, .66, -.56, .22, .8), (.12, .5, -.44, .02, 1), (-.8, -.4, .1, .62, .3)],
    [(-1, 1, -.7, .9, .17), (-.9, .5, -.6, .8, .36), (-.8, .2, -.5, .56, .6), (-.66, -.1, -.4, .3, .84), (-.52, -.22, -.3, .1, 1), (.3, .86, -.4, .4, .42), (.44, .74, -.24, .14, .62)],
    [(-.86, .9, -1, 1, .18), (-.7, .8, -.7, .84, .38), (-.4, .7, -.6, .5, .55), (-.3, .3, -.5, .3, .78), (-.16, .14, -.3, .08, 1), (.34, .66, .0, .4, .7)],
]
ICE = {"gr0": (226, 233, 243), "gr1": (236, 240, 246), "gr2": (231, 237, 245), "gr3": (240, 244, 250), "gr4": (245, 248, 252), "gr5": (219, 228, 240), "wild": (212, 223, 237), "dirt": (98, 104, 114), "dirtD": (84, 90, 99), "roadS": (190, 201, 216), "roadD": (180, 192, 209), "roadL": (199, 209, 222),
       "rk0": (86, 95, 104), "rk1": (97, 106, 115), "rk2": (110, 118, 128), "rk3": (76, 84, 93), "rkW": (66, 73, 82), "moss": (236, 240, 246), "mossD": (226, 233, 243), "mossL": (244, 247, 252)}
TONE = {   # 구역마다 (색, 재질 바꾸기)
    "눈": (ICE, {"Grass": "Snow", "Limestone": "Snow", "Ground": "Snow"}),
    "초원": (GB.LOOK["평원"][3], {}), "숲": (GB.LOOK["숲"][3], {}),
    "고개": ({"gr0": (104, 112, 84), "gr1": (112, 118, 90), "gr2": (118, 124, 96), "gr3": (126, 130, 102), "gr4": (132, 136, 108), "gr5": (98, 106, 80), "wild": (138, 138, 112), "dirt": (96, 90, 78), "dirtD": (82, 77, 68), "roadS": (142, 134, 116), "roadD": (130, 123, 107), "roadL": (152, 144, 126),
            "rk0": (110, 109, 104), "rk1": (122, 120, 114), "rk2": (134, 131, 124), "rk3": (98, 98, 95), "rkW": (84, 85, 83), "moss": (110, 118, 88), "mossD": (100, 108, 80), "mossL": (122, 128, 98)}, {}),
    "마른들": ({"gr0": (150, 142, 84), "gr1": (158, 149, 90), "gr2": (164, 154, 95), "gr3": (170, 160, 102), "gr4": (176, 166, 110), "gr5": (142, 136, 80), "wild": (134, 138, 76), "dirt": (132, 108, 78), "dirtD": (114, 94, 69), "roadS": (172, 146, 106), "roadD": (160, 136, 99), "roadL": (182, 156, 116),
             "rk0": (138, 126, 106), "rk1": (150, 137, 115), "rk2": (161, 147, 124), "rk3": (125, 115, 97), "rkW": (108, 99, 84), "moss": (154, 146, 88), "mossD": (142, 135, 80), "mossL": (166, 156, 98)}, {}),
    "모래": ({"gr0": (200, 172, 120), "gr1": (206, 178, 124), "gr2": (211, 183, 130), "gr3": (215, 188, 136), "gr4": (219, 193, 142), "gr5": (194, 166, 115), "wild": (176, 160, 104), "dirt": (170, 140, 98), "dirtD": (152, 124, 87), "roadS": (188, 158, 112), "roadD": (177, 148, 105), "roadL": (198, 168, 122),
            "rk0": (178, 124, 84), "rk1": (190, 135, 92), "rk2": (201, 146, 101), "rk3": (164, 113, 77), "rkW": (142, 97, 68), "moss": (208, 180, 126), "mossD": (198, 170, 118), "mossL": (216, 189, 137)}, {"Grass": "Sand", "Ground": "Sand", "Limestone": "Sandstone", "Slate": "Sandstone"}),
    "재": ({"gr0": (98, 92, 84), "gr1": (106, 99, 90), "gr2": (113, 106, 96), "gr3": (121, 113, 102), "gr4": (128, 120, 108), "gr5": (90, 85, 78), "wild": (110, 112, 78), "dirt": (78, 70, 64), "dirtD": (66, 60, 56), "roadS": (142, 130, 116), "roadD": (130, 119, 106), "roadL": (152, 140, 125),
           "rk0": (74, 69, 68), "rk1": (84, 78, 76), "rk2": (95, 88, 85), "rk3": (64, 60, 60), "rkW": (54, 51, 52), "moss": (112, 105, 94), "mossD": (100, 94, 85), "mossL": (122, 114, 102)}, {"Grass": "Sand", "Ground": "Sand", "Slate": "Basalt"}),
    "갯벌": ({"gr0": (86, 84, 62), "gr1": (94, 92, 66), "gr2": (100, 98, 70), "gr3": (108, 106, 76), "gr4": (114, 114, 80), "gr5": (78, 76, 58), "wild": (112, 118, 74), "dirt": (76, 66, 54), "dirtD": (64, 56, 47), "roadS": (126, 112, 88), "roadD": (114, 101, 80), "roadL": (136, 122, 97),
            "rk0": (84, 84, 76), "rk1": (96, 95, 86), "rk2": (108, 106, 96), "rk3": (74, 75, 69), "rkW": (60, 62, 56), "moss": (92, 98, 62), "mossD": (80, 86, 55), "mossL": (104, 110, 70)}, {}),
    "펄": ({k: v for k, v in zip(("gr0", "gr1", "gr2", "gr3", "gr4", "gr5", "wild"), ((92, 84, 76), (98, 89, 80), (104, 94, 84), (110, 99, 88), (116, 105, 93), (86, 79, 72), (98, 98, 74)))}, {"Grass": "Mud", "Ground": "Mud"}),
}
TONE["눈녹이"] = TONE["초원"]
TONE["펄"][0].update({k: v for k, v in TONE["갯벌"][0].items() if k not in TONE["펄"][0]})
TONE.update({   # 지역 가장자리에서 배어 나오는 빛(continent_scan 으로 잰 값)
    "성역": ({"gr0": (152, 149, 137), "gr1": (160, 158, 145), "gr2": (168, 165, 152), "gr3": (176, 173, 159), "gr4": (184, 180, 166), "gr5": (146, 143, 132), "wild": (140, 148, 116), "rk0": (150, 147, 136), "rk1": (162, 158, 147), "rk2": (174, 170, 158), "rk3": (138, 135, 126), "rkW": (118, 116, 109), "moss": (140, 150, 116), "mossD": (128, 140, 104), "mossL": (152, 160, 126)}, {"Grass": "Limestone"}),
    "화산": ({"gr0": (82, 77, 76), "gr1": (88, 83, 82), "gr2": (94, 88, 86), "gr3": (102, 95, 92), "gr4": (112, 104, 99), "gr5": (76, 70, 69), "wild": (92, 78, 72), "rk0": (62, 58, 60), "rk1": (72, 67, 68), "rk2": (82, 76, 76), "rk3": (54, 51, 53), "rkW": (46, 44, 46), "moss": (92, 87, 84), "mossD": (82, 77, 75), "mossL": (104, 97, 93)}, {"Grass": "Basalt", "Slate": "Basalt", "Ground": "Basalt"}),
    "늪": ({"gr0": (78, 90, 50), "gr1": (86, 100, 54), "gr2": (92, 106, 57), "gr3": (100, 112, 62), "gr4": (108, 120, 68), "gr5": (70, 80, 46), "wild": (96, 100, 58), "rk0": (84, 84, 76), "rk1": (98, 97, 88), "rk2": (112, 110, 99), "rk3": (72, 73, 68), "rkW": (58, 60, 54), "moss": (82, 98, 54), "mossD": (66, 80, 46), "mossL": (100, 116, 66)}, {}),
    "광산": ({"gr0": (110, 102, 84), "gr1": (118, 110, 92), "gr2": (126, 117, 98), "gr3": (134, 123, 103), "gr4": (142, 130, 108), "gr5": (102, 95, 79), "wild": (122, 122, 88), "rk0": (112, 104, 88), "rk1": (124, 115, 97), "rk2": (136, 126, 106), "rk3": (100, 93, 79), "rkW": (84, 79, 68), "moss": (122, 118, 88), "mossD": (110, 107, 80), "mossL": (134, 128, 96)}, {"Grass": "Sand"}),
})
AREAS = list(TONE)
OWN = {2: "초원", 3: "성역", 4: "숲", 5: "모래", 6: "화산", 7: "늪", 8: "광산", 9: "눈"}          # continent_scan 의 지역 번호 → 빛
KEYS = sorted({k for t, _ in TONE.values() for k in t} | set(GB.LOOK["평원"][3]))
PAL = {n: np.array([{**GB.LOOK["평원"][3], **t}.get(k, (120, 110, 90)) for k in KEYS], float) for n, (t, _) in TONE.items()}
CROSS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def blend(a, r, own):
    """빛 섞임 W[구역, x, z]: 지역 자리는 제 빛으로 못박고 둘레로 번지게 풀어 둔다. 색은 이 비율로 섞고 재질은 이 비율로 갈아 놓는다"""
    W = np.stack([a == i for i in range(len(AREAS))]).astype(float)
    pin = np.zeros_like(r)
    for k, n in OWN.items():
        q = r & (own == k)
        W[:, q], pin = 0, pin | q
        W[AREAS.index(n), q] = 1
    keep = W[:, pin]
    for _ in range(110):
        W = (W * 2 + sum(np.roll(W, d, (1, 2)) for d in CROSS)) / 6
        W[:, pin] = keep
    return W / W.sum(0)


def spread(v, on, n):
    """on 자리의 값 v 를 둘레 n 칸까지 물결처럼 퍼뜨린다 → (값, 거리 칸)"""
    v, seen, far = np.where(on, v, 0.0), on.copy(), np.where(on, 0, 99)
    for k in range(1, n + 1):
        c = sum(np.roll(seen, d, (0, 1)) for d in CROSS)
        s = sum(np.roll(v * seen, d, (0, 1)) for d in CROSS)
        new = (c > 0) & ~seen
        v[new], far[new] = (s / np.maximum(c, 1))[new], k
        seen |= new
        s = sum(np.roll(v * seen, d, (0, 1)) for d in CROSS) + v
        c = sum(np.roll(seen, d, (0, 1)) for d in CROSS) + 1
        v = np.where(seen & ~on, s / c, v)
    return v, far


def near(a, n=1, all_=False):
    """둘레 n 칸까지 번지기(all_ = 깎기)"""
    for _ in range(n):
        b = [np.roll(a, d, (0, 1)) for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))]
        a = np.logical_and.reduce(b) if all_ else np.logical_or.reduce(b)
    return a


def shift(n):
    out, i = np.zeros(n), 0
    k = 0
    while i < n:
        w, d = WARP[k % len(WARP)]
        out[i:i + w // CELL] = d
        i, k = i + w // CELL, k + 1
    return out


NAME = {2: "평원", 3: "탑의성역", 4: "숲", 5: "사막", 6: "화산", 7: "늪지대", 8: "광산", 9: "설원"}     # continent_scan 의 지역 번호


def lifts(own, r, px, pz):
    """칸마다 들어 올린 높이: 지역과 그 어깨는 제 높이, 멀어지며 중턱(L.FALL)을 지나 강 골짜기로 떨어진다. 손으로 덮는 자리 = L.TIER"""
    lab = np.where(r, own, 0)
    while (r & (lab == 0)).any():                                                            # 갇힌 빈칸은 곁의 지역 것
        for d in CROSS:
            v = np.roll(lab, d, (0, 1))
            lab = np.where(r & (lab == 0), v, lab)
    T, best, ring = np.zeros(r.shape), np.full(r.shape, 99), np.zeros(r.shape)
    i, j = (np.clip(((p - o) // CELL).astype(int), 0, n - 1) for p, o, n in ((px, X0, NX), (pz, Z0, NZ)))
    for k, n in NAME.items():
        far, a = np.full(r.shape, 99), lab == k
        for s in range(18):
            far[a & (far == 99)] = s
            a = near(a, 1) if s % 3 else np.logical_or.reduce([np.roll(a, d, (0, 1)) for d in [(0, 0)] + CROSS])       # 모서리는 조금 깎는다
        w = far[i, j]
        for lo, hi, f in L.FALL[n]:
            q = (w >= lo) & (w < hi)
            T[q] = np.maximum(T, continent.LIFT[n] * f)[q]
        q = far < best
        best[q], ring[q] = far[q], continent.LIFT[n]
    for x0, x1, z0, z1, v in L.TIER:
        T[(x0 <= px) & (px < x1) & (z0 <= pz) & (pz < z1)] = v
    T = np.where(best <= 3, ring, T)
    sc = CS.load("region")
    cave = ((sc["r"] % 16 == 9) & (sc["y"] < 0) & (sc["y"] > -900))[::2, ::2]
    return np.where(near(cave, 2), np.maximum(T, L.CAVE), T), lab


# 비탈 산자락(2026-12-28 사용자: "이렇게 길로 대충 때운 것들 지형으로 다 바꿔줘"): 계단 띠를 깔지 않고 산자락 자체가 네 자씩 층층이 내려간다.
# 길을 따라 (토막 길이, 왼쪽 폭, 오른쪽 폭, 가운데가 옆으로 비킨 만큼). 폭과 가운데가 토막마다 달라 능선처럼 들쭉날쭉하다
SPUR = [(60, 50, 90, 0), (40, 70, 60, 10), (80, 44, 110, 20), (60, 90, 70, 10), (40, 60, 50, 0), (100, 50, 80, -20), (60, 80, 120, -10), (40, 40, 60, 0), (80, 100, 90, 20), (60, 60, 70, 0), (40, 90, 50, -10)]
BEND = [(40, 0), (60, 20), (20, 0), (40, -20), (60, 20), (40, 40), (20, 20), (60, 0), (40, -20), (80, 0)]      # 층 가장자리가 옆으로 가며 앞뒤로 어긋나는 만큼


def band(table, v):
    """표를 되풀이해 v 자리의 줄을 고른다"""
    v = v % sum(q[0] for q in table)
    for q in table:
        if v < q[0]:
            return q
        v -= q[0]


def spur(xs, zs, y, a, b, w, free, seq, mine, cell=CELL):
    """a → b 로 오르내리는 산자락을 y 에 새기고, 걸어 오르는 칸을 돌려준다. 가운데는 꼭 그 높이, 양옆은 제 높이보다 낮은 데만 메우고, 그 바깥은 반 높이 턱"""
    (x, z, u), (s, t, v), r_ = a, b, cell / CELL                                            # r_ = 칸이 잘면 산자락도 그만큼 좁게
    ew, l, n = z == t, math.dist(a[:2], b[:2]), math.ceil(abs(v - u) / 4)
    on, sign = np.zeros_like(y, bool), 1 if (s - x) + (t - z) > 0 else -1
    P, Q = (xs, zs) if ew else (zs, xs)
    p0, q0 = (x, z) if ew else (z, x)
    g_ = np.sort(sign * (P - p0))
    g_ = g_[(g_ >= w / 2 + 10) & (g_ <= l - w / 2 - 10)] if cell == CELL else g_[(g_ >= 0) & (g_ < l)]                                     # 평지 길이 덮지 않는 칸들: 칸마다 한 층을 넘지 않게 나눈다
    n = min(n, len(g_) + 1)
    for i in np.flatnonzero((sign * (P - p0) > -60 * r_) & (sign * (P - p0) < l + 60 * r_)):
        g = sign * (P[i] - p0)
        _, left, right, off = band(SPUR, g / r_ + seq * 130)
        left, right, off = left * r_, right * r_, off * r_
        off *= min(1, max(0, min(g, l - g)) / 80)
        for j in np.flatnonzero(abs(Q - q0) < 190 * r_):
            c, d = ((i, j) if ew else (j, i)), Q[j] - q0 - off
            if not free[c]:
                continue
            side, core = (right if d > 0 else left), abs(Q[j] - q0) < w / 2 + (12 if cell == CELL else 6)
            k = g + (0 if core else band(BEND, Q[j] / r_ + seq * 70)[1] * r_)
            if core and not 0 <= g < l or not core and not mine[c]:
                continue
            c_ = math.floor((k - g_[0]) / cell + .5)
            h = u if c_ < 0 else v if c_ >= len(g_) else u + (v - u) * (1 + int((c_ + .5) / len(g_) * (n - 1))) / n
            if core:
                y[c], on[c] = h, True
            elif abs(d) < side and h > y[c] - 3:
                y[c], on[c] = max(h, y[c]), True
            elif abs(d) < side + 34 * r_ and h > y[c]:
                y[c] += (h - y[c]) * .55
            elif abs(d) < side + 64 * r_ and h > y[c]:
                y[c] += (h - y[c]) * .24
    return on


def carve(xs, zs, land, y, T):
    """강을 긋는다: 물 높이 표(-1 = 물 없음)를 돌려주고 y 를 판다. 물가는 한 칸에 5 씩만 솟아 골짜기가 눕는다"""
    lv, wob = np.full(land.shape, -1.0), lambda v: 9 * math.sin(v / 47) + 6 * math.sin(v / 19)  # noqa: E731
    for _, pts in L.RIVERS:
        run = 0
        for (x0, z0, w0, a), (x1, z1, w1, _) in zip(pts, pts[1:]):
            n = int(math.dist((x0, z0), (x1, z1)) // 8) + 1
            for k in range(n + 1):
                x, z, w = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n, w0 + (w1 - w0) * k / n + wob(run + k * 8)
                q = (abs(xs[:, None] - x) < w / 2) & (abs(zs[None, :] - z) < w / 2) & land
                lv[q] = np.where(lv[q] < 0, a, np.minimum(lv[q], a))
            run += n * 8
    bank, far = spread(lv, lv > 0, 9)
    q = (far > 0) & (far < 90) & land & (T <= bank + 1)                                      # 고원은 깎지 않는다: 강이 벼랑 밑을 지난다
    y[q] = np.minimum(y, bank + 1 + 5 * far)[q]
    q = (far == 1) & land
    y[q] = np.maximum(y, bank + 1)[q]
    y[lv > 0] = lv[lv > 0] - 4
    return lv


def raster():
    """칸마다: 땅인가 m, 높이 y, 구역 a, 지역 자리 r"""
    xs, zs = X0 + (np.arange(NX) + .5) * CELL, Z0 + (np.arange(NZ) + .5) * CELL
    px, pz = xs[:, None] + shift(NZ)[None, :], zs[None, :] + shift(NX)[:, None]
    R = lambda b: (b[0] <= px) & (px < b[1]) & (b[2] <= pz) & (pz < b[3])                    # noqa: E731
    m, y, a = np.zeros((NX, NZ), bool), np.zeros((NX, NZ)), np.zeros((NX, NZ), int)
    for b in L.LAND:
        m |= R(b)
    # 지역 자리: 높이표에 뭐라도 있는 칸 + 그 안에 갇힌 빈칸
    sc = CS.load("region")
    hi = np.where((sc["y"] > 3) & (sc["y"] < 700), np.minimum(sc["y"], 130), np.nan).reshape(NX, 2, NZ, 2).transpose(0, 2, 1, 3).reshape(NX, NZ, 4)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        edge = np.nan_to_num(np.nanmedian(hi, 2), nan=-99.0)
    own = (sc["r"] % 16)[::2, ::2] * (edge > -90)
    r = near(near(edge > -90, 2), 2, True) | (edge > -90)
    free, sea = ~r, np.zeros_like(r)
    sea[0, :] = sea[:, 0] = True
    while True:
        s = near(sea) & free | sea
        if (s == sea).all():
            break
        sea = s
    r = ~sea
    river = np.zeros_like(m)
    for w, pts in L.GULLY:
        for p, q in zip(pts, pts[1:]):
            k = int(math.dist(p, q) // 8) + 1
            for t in range(k + 1):
                x, z = p[0] + (q[0] - p[0]) * t / k, p[1] + (q[1] - p[1]) * t / k
                river |= (abs(px - x) < w / 2) & (abs(pz - z) < w / 2)
    for b in L.SEA:
        river |= (b[0] <= xs[:, None]) & (xs[:, None] < b[1]) & (b[2] <= zs[None, :]) & (zs[None, :] < b[3])
        m &= ~((b[0] <= xs[:, None]) & (xs[:, None] < b[1]) & (b[2] <= zs[None, :]) & (zs[None, :] < b[3]))
    m &= ~(river & ~near(r, 2))
    m &= ~near(r, 1, True)
    gap = m & ~r                                                                             # 지역 가장자리에 파인 물틈(깊이 80 까지)은 메운다
    for _ in range(4):
        gap |= np.logical_or.reduce([np.roll(gap, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))]) & r & (edge < -90)
    m |= gap
    T, lab = lifts(own, r, px, pz)
    m |= near(np.isin(lab, [k for k, n in NAME.items() if continent.LIFT[n]]), 3) & ~r                    # 바다에 닿은 지역도 어깨는 두른다(지역 밑이 드러나지 않게)
    for n, *b in L.AREA:
        a[R(b)] = AREAS.index(n)
    for *b, v in L.BASE:
        y[R(b)] = v
    for x0, x1, z0, z1, lo, hi, side in L.HILLS:
        n = max(1, round((hi - lo) / 4))
        for k in range(n):
            i, o = 28 * k, 10 * k
            y[R((x0 + (i if "W" in side else o), x1 - (i if "E" in side else o), z0 + (i if "N" in side else o), z1 - (i if "S" in side else o)))] = lo + (hi - lo) * (k + 1) / n
    for x, z, s, lo, hi, k, flip in L.PEAKS:
        for a0, a1, b0, b1, f in PEAK[k]:
            if flip:
                a0, a1 = -a1, -a0
            q = R((x + a0 * s, x + a1 * s, z + b0 * s, z + b1 * s))
            y[q] = np.maximum(y[q], round(lo + (hi - lo) * f))
    y += np.where(y < 60, 3.4 * np.sin(px / 171 + np.sin(pz / 260) * 1.7) * np.cos(pz / 143), 0)      # 판판한 들도 조금씩 오르내린다
    # 지역 가장자리 높이에서 시작해 멀어지며 제 높이로 풀린다: 높이 차가 클수록 멀리까지
    low = np.where((edge > 3) & r, edge, 999.0)
    for _ in range(2):
        low = np.minimum.reduce([np.roll(low, d, (0, 1)) for d in [(0, 0)] + CROSS])
    rim = r & ~near(r, 1, True) & (edge > 3)
    he, far = spread(edge, rim, 16)
    for _ in range(3):
        he = np.where(far < 90, sum(np.where(np.roll(far, d, (0, 1)) < 90, np.roll(he, d, (0, 1)), he) for d in CROSS + [(0, 0)]) / 5, he)
    t = np.clip(far / np.clip(abs(he - y) / 4.2, 2, 13), 0, 1)
    t = t * t * (3 - 2 * t)
    q = (far < 90) & m & ~r
    y[q] = (he * (1 - t) + y * t)[q]
    gap, near_, wide = r & m & (edge <= 3) & (far < 90), [np.roll(edge, d, (0, 1)) for d in CROSS], r & (edge > 3)
    even = wide & (np.max(near_, 0) - edge < 5) & (edge - np.min(near_, 0) < 5)
    y[r & m] = np.minimum(np.where(gap, he + 2, y), np.where(gap, he - .5, np.where(even, edge - 1.2, low - 1)))[r & m]        # 지역 땅이 없는 틈은 가장자리 높이로 채우고, 겹치는 칸은 그 밑으로 들어간다
    y = np.where(m, np.maximum(y, 4), y)
    ridge = np.zeros_like(r)
    for x0, x1, z0, z1, v in L.RIDGE:
        q = (x0 < xs[:, None]) & (xs[:, None] < x1) & (z0 < zs[None, :]) & (zs[None, :] < z1)
        y[q], ridge[q] = np.maximum(np.where(ridge | ~r, y, 0), v)[q], True
    r, m = r & ~ridge, m | ridge
    y += T
    y = np.round(y / 2) * 2
    y[r & m] -= 1
    for n, w, pts in L.ROADS:                                                                # 문턱: 길 끝을 지역 밑으로 한 발(60) 더 밀어 넣어 틈을 메운다
        for (x, z, u), (s, t, _) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            l = math.dist((x, z), (s, t))
            dx, dz, h = (x - s) / l, (z - t) / l, w / 2 + 10
            q = (abs(xs[:, None] - x - dx * 30) < abs(dx) * 30 + abs(dz) * h) & (abs(zs[None, :] - z - dz * 30) < abs(dz) * 30 + abs(dx) * h) & r
            m[q], y[q] = True, u - 1
    ups, decks, paths, trails, lane, foot = [], [], [], [], np.zeros_like(m), np.zeros_like(m)
    riv = carve(xs, zs, m & ~r, y, T)
    legs = [(p, q) for _, _, pts in L.ROADS for p, q in zip(pts, pts[1:]) if abs(p[2] - q[2]) > 4]
    gap_ = lambda v, a, b: np.maximum(np.maximum(min(a, b) - v, v - max(a, b)), 0)           # noqa: E731
    owner = np.argmin([np.maximum(gap_(xs, p[0], q[0])[:, None], gap_(zs, p[1], q[1])[None, :]) for p, q in legs], 0)     # 나란한 벼랑길 둘은 가운데서 나눠 갖는다
    for n, w, pts, steep in [(*g, s) for s in (1, 0) for g in L.ROADS]:                       # 길 둘레는 길 높이, 오름 밑은 낮은 쪽 높이
        for (o, _, _), (x, z, u), (s, t, v), (c, *_) in zip([(None,) * 3] + pts, pts, pts[1:], pts[2:] + [(None,) * 3]):
            if u != v and any(p is not None and (p == g) != (x == s) for p, g in ((o, x), (c, s))):
                print("  ! 꺾이는 데서 바로 오름", n, (x, z), (s, t))
            if steep != (abs(u - v) > 4):                                                    # 비탈부터 새기고 평지 길을 그 위에
                continue
            if steep:
                assert x == s or z == t, (n, x, z)
                trails.append((n, w, [(x, z, u), (s, t, v)]))
                q = spur(xs, zs, y, (x, z, u), (s, t, v), w, ~r & (riv < 0) & ~river, len(trails), owner == len(trails) - 1)
                foot |= q
                m |= q
                continue
            h = w / 2 + 10
            b = (min(x, s) - h, max(x, s) + h, min(z, t) - h, max(z, t) + h)
            q = (xs[:, None] > b[0]) & (xs[:, None] < b[1]) & (zs[None, :] > b[2]) & (zs[None, :] < b[3])
            y[q & ~r & (riv < 0)] = min(u, v)
            lane |= q
            m |= q & ~r & ~river
            h += 44                                                                          # 길 곁의 낮은 땅은 길 높이까지 넉넉히 메워 띠가 아니라 턱이 되게
            e = band(SPUR, x + z)[1] - 50
            q = (abs(px - (x + s) / 2) < abs(x - s) / 2 + h + e) & (abs(pz - (z + t) / 2) < abs(z - t) / 2 + h + e) & ~r & (riv < 0) & ~lane & ~foot & m & (y < min(u, v)) & (y > min(u, v) - 400)
            y[q] = min(u, v)
    dry = m & (riv < 0)
    M = lambda x, z: dry[int((x - X0) // CELL), int((z - Z0) // CELL)]                          # noqa: E731
    for n, w, pts in L.ROADS:
        for (x, z, u), (s, t, v) in zip(pts, pts[1:]):
            if abs(u - v) > 4:                                                               # 4 까지는 길 판이 .7 씩 이어 오른다
                continue
            k = max(1, int(math.dist((x, z), (s, t)) // 5))
            run, wet = [], []
            for i in range(k + 1):
                p, q = x + (s - x) * i / k, z + (t - z) * i / k
                on = M(p, q)
                if on:
                    run.append((p, q, u + (v - u) * i / k))
                elif (river | (riv >= 0))[int((p - X0) // CELL), int((q - Z0) // CELL)] and not r[int((p - X0) // CELL), int((q - Z0) // CELL)]:
                    wet.append((p, q))
                if not on and run or i == k and run:
                    if len(run) > 1:
                        paths.append((n, w, run))
                    run = []
            if wet:
                a_, b_ = sorted((wet[0], wet[-1]))
                h = w / 2 + 1.6
                c = (a_[0] - 12, b_[0] + 12, z - h, z + h) if z == t else (x - h, x + h, a_[1] - 12, b_[1] + 12)
                decks.append((n, c[0] - X0, c[1] - X0, c[2] - Z0, c[3] - Z0, u))
    return SimpleNamespace(m=m, y=y, a=a, r=r, riv=riv, lane=lane, ridge=ridge, T=T, W=blend(a, r, own), river=river, ups=ups, decks=decks, paths=paths, trails=trails, foot=foot, xs=xs, zs=zs)


def steep(G):
    """산자락은 .21 보다 눕혀야 네 자 층마다 디딤 둘이 들어간다(2026-12-28 걸어 본 값)"""
    return [(n, p[:2], round(abs(p[2] - q[2]) / math.dist(p[:2], q[:2]), 2)) for n, _, (p, q) in G.trails if abs(p[2] - q[2]) / math.dist(p[:2], q[:2]) > .21]


def alley(G):
    """길 양쪽이 다 높은 벽인 골목(2026-12-28 사용자: "가는 내내 심심한 요런 길들은 삭제"): 양옆 70 안이 모두 25 넘게 솟은 토막이 60 넘게 이어지면 적는다"""
    at = lambda x, z: G.y[min(NX - 1, max(0, int((x - X0) // CELL))), min(NZ - 1, max(0, int((z - Z0) // CELL)))]      # noqa: E731
    out = []
    for n, w, pts in L.ROADS:
        for (x, z, u), (s, t, v) in zip(pts, pts[1:]):
            l, run = math.dist((x, z), (s, t)), 0
            for k in range(0, int(l) + 11, 10):
                f = min(1, k / l)
                p, q, h = x + (s - x) * f, z + (t - z) * f, u + (v - u) * f
                if G.r[min(NX - 1, int((p - X0) // CELL)), min(NZ - 1, int((q - Z0) // CELL))]:
                    side = (0, 0)
                else:
                    side = [max(at(*((p, q + e * o) if z == t else (p + e * o, q))) for o in (30, 50, 70)) - h for e in (1, -1)]
                if min(side) > 25 and k < l:
                    run += 10
                    continue
                if run > 60:
                    out.append((n, (round(p), round(q)), run))
                run = 0
    return out


def draw(G):
    from PIL import Image, ImageDraw, ImageFont
    k = 4
    sc = CS.load("region")
    im = np.zeros((NX, NZ, 3))
    im[:] = (52, 92, 116)
    im[G.m] = np.tensordot(PAL_GR, G.W, (0, 0)).transpose(1, 2, 0)[G.m]
    im[G.riv > 0] = (70, 150, 190)
    y, own = np.where(G.m, G.y, 0), sc["y"][::2, ::2] > 3
    im[own], y[own] = sc["c"][::2, ::2][own], (np.minimum(sc["y"][::2, ::2], 200) + G.T)[own]
    im *= np.clip(1 + (y - np.roll(y, 1, 0)) * .02 + (y - np.roll(y, 1, 1)) * .02, .5, 1.4)[..., None]
    pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((NX * k, NZ * k), 0)
    d = ImageDraw.Draw(pic)
    F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
    f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 13)
    P = lambda x, z: ((x - X0) / CELL * k, (z - Z0) / CELL * k)                              # noqa: E731
    for n, w, pts in L.ROADS:
        d.line([P(*p[:2]) for p in pts], fill=(250, 226, 150), width=4)
    for _, _, ((x, z, _), (s, t, _)) in G.trails:
        d.line((*P(x, z), *P(s, t)), fill=(230, 90, 60), width=5)
    for u in G.decks:
        d.rectangle((*P(u[1] + X0, u[3] + Z0), *P(u[2] + X0, u[4] + Z0)), fill=(255, 255, 255))
    for x, z, s, lo, hi, *_ in L.PEAKS:
        d.text(P(x, z), str(hi), font=F, fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(20, 20, 20))
    for n, x, z, _ in L.SPOTS:
        d.text(P(x, z), n, font=F, fill=(255, 230, 120), anchor="mm", stroke_width=3, stroke_fill=(20, 20, 20))
    for v in range(-3500, 4000, 500):
        d.text((P(v, 0)[0], 4), str(v), font=f, fill=(255, 255, 255))
    for v in range(-4500, 5000, 500):
        d.text((4, P(0, v)[1]), str(v), font=f, fill=(255, 255, 255))
    pic.save("C:/claude/이음땅_설계도.png")
    print("이음 땅 %.1f백만 · 오름 %d · 다리 %d · 가파른 오름(걷다 걸린다) %s · 골목 %s" % (G.m.sum() * 400 / 1e6, len(G.trails), len(G.decks), steep(G), alley(G)))


# 100 칸 하나에 놓는 무리: (틀, 동, 남, 배율). 구역 무늬마다 둘셋을 돌려 쓴다. "바위" = 넓은 덩이
CLUMP = {
    "s": [[("Snow_Pine_B", -22, 14, 1.0), ("바위", 26, -20, 1.4)], [("Snow_Pine_A", 18, 10, 1.0), ("Snow_Pine_B", 32, -12, .8)], [("바위", -10, 6, 1.8)], [("Snow_Birch_A", -26, -18, 1), ("바위", 22, 24, 1.2)]],
    "S": [[("Snow_Pine_A", -30, -24, 1.2), ("Snow_Pine_B", -8, -34, 1.1), ("Snow_Pine_A", 24, -14, 1.0), ("Snow_Pine_B", -20, 10, .9), ("Snow_Pine_A", 8, 26, 1.3), ("Snow_Pine_B", 36, 30, 1.0)], [("Snow_Pine_A", 0, 0, 1.4), ("Snow_Pine_B", 28, 14, 1.0), ("Snow_Pine_B", -26, 22, 1.1), ("바위", -28, -24, 1.6), ("Snow_Birch_A", 22, -28, 1)]],
    "i": [[("바위", -16, 10, 2.2), ("바위", 28, -22, 1.4)], [("바위", 14, 0, 1.8)], []],
    "t": [[("Birch_A", -24, 12, 1), ("V_Tuft_A", 10, -14, 1.2), ("V_Tuft_C", 26, 22, 1.2), ("V_Tuft_B", -8, -34, 1.1)], [("V_Tuft_C", -20, -20, 1.2), ("V_Tuft_A", 18, 8, 1.2), ("Bush_A", 30, -26, 1)], [("Pine_B", 14, 16, 1), ("V_Tuft_B", -24, 4, 1.2), ("바위", -14, -30, 1.3)]],
    "T": [[("Pine_A", -26, -20, 1.1), ("Pine_B", 6, -30, 1), ("Birch_A", 28, -8, 1.1), ("Pine_A", 14, 22, 1), ("Birch_A", -18, 18, 1), ("V_Tuft_A", 0, 0, 1.2), ("V_Tuft_C", -36, 34, 1.2)], [("Birch_A", -20, 0, 1.1), ("Birch_A", 2, 20, 1), ("Pine_B", 26, 10, 1.1), ("Pine_A", 10, -26, 1.2), ("Bush_B", -30, 28, 1.1)]],
    "r": [[("바위", -20, 12, 1.6), ("V_Tuft_B", 18, -16, 1.2), ("V_Tuft_C", 30, 24, 1.1)], [("V_Tuft_B", -26, -10, 1.2), ("V_Tuft_A", 12, 26, 1.1), ("바위", 28, -24, 1.2)], [("Pine_B", -12, -20, 1), ("바위", 20, 18, 2.0), ("V_Tuft_B", -28, 26, 1.2)]],
    "R": [[("Pine_A", -22, -18, 1.2), ("Pine_B", 8, -28, 1.1), ("Pine_A", 26, 10, 1.0), ("바위", -14, 22, 1.8), ("V_Tuft_B", 30, 34, 1.2)], [("Pine_A", 4, 4, 1.4), ("Pine_B", -28, 18, 1), ("Pine_B", 30, -20, 1.1), ("V_Tuft_B", -20, -28, 1.3)]],
    "m": [[("V_Pampas_A", -26, -18, 1.2), ("V_Tuft_C", -4, 6, 1.2), ("V_Tuft_A", 22, -24, 1.2), ("V_Flower_W", 30, 18, 1.1), ("V_Tuft_B", -22, 30, 1.1)], [("V_Tuft_A", -28, 8, 1.2), ("V_Tuft_C", 10, -30, 1.3), ("V_Pampas_B", 26, 12, 1.2), ("V_Flower_W", -6, 28, 1.1), ("Birch_A", -20, -28, 1)], [("Oak_A", 6, 0, 1.2), ("V_Tuft_A", -30, -14, 1.2), ("V_Tuft_C", 30, 30, 1.2), ("바위", -26, 26, 1.3)]],
    "M": [[("Oak_A", -18, -16, 1.4), ("Oak_B", 22, 14, 1.3), ("Birch_A", 24, -26, 1.1), ("Bush_A", -30, 24, 1.1), ("V_Tuft_C", 0, 34, 1.2), ("V_Pampas_A", -38, -38, 1.1)], [("Oak_B", 0, 4, 1.5), ("Birch_A", -30, -22, 1), ("Birch_A", -20, 28, 1.1), ("Bush_B", 30, -28, 1.2), ("V_Tuft_A", 34, 26, 1.2)]],
    "B": [[("Birch_A", -28, -20, 1.1), ("Birch_A", -8, 4, 1), ("Birch_A", 14, -26, 1.2), ("Birch_A", 28, 12, 1), ("V_Flower_W", 0, 28, 1.1), ("V_Tuft_A", -30, 26, 1.2)], [("Birch_A", 0, -14, 1.2), ("Birch_A", 22, 20, 1), ("Birch_A", -24, 14, 1.1), ("V_Tuft_C", 28, -26, 1.2), ("Bush_A", -26, -28, 1)]],
    "F": [[("Giant_A", -12, -10, 1.3), ("Oak_B", 28, 20, 1.3), ("V_Fern_A", 20, -26, 1.3), ("V_Fern_B", -30, 26, 1.4), ("V_Fern_A", 4, 30, 1.2)], [("Oak_A", 14, 8, 1.5), ("Pine_A", -26, -18, 1.4), ("V_Fern_A", -14, 22, 1.4), ("Bush_A", 32, -28, 1.2), ("V_Fern_B", 0, -34, 1.2)], [("Giant_A", 10, 14, 1.15), ("Birch_A", -28, -26, 1.2), ("Birch_A", -30, 12, 1), ("V_Fern_A", 24, -20, 1.3), ("V_Tuft_B", -4, -20, 1.3)]],
    "f": [[("V_Fern_A", -22, -14, 1.3), ("Birch_A", 20, 16, 1.1), ("V_Tuft_B", 8, -30, 1.2), ("V_Fern_B", -10, 28, 1.2)], [("V_Fern_B", 14, -8, 1.3), ("Bush_A", -26, 18, 1.1), ("V_Tuft_B", 28, 28, 1.2)]],
    "d": [[("V_Pampas_A", -26, -16, 1.3), ("V_Pampas_B", 8, 22, 1.2), ("V_Tuft_C", 26, -22, 1.2), ("V_Pampas_A", 32, 8, 1.1)], [("V_Pampas_B", -20, 14, 1.3), ("바위", 22, -10, 1.5), ("V_Pampas_A", 0, -30, 1.2)], [("Oak_A", -8, 6, 1.1), ("V_Pampas_B", 24, 24, 1.2), ("V_Pampas_A", -30, -26, 1.2), ("V_Stubble", 20, -20, 1.3)], [("V_Pampas_A", 16, -4, 1.3), ("V_Tuft_C", -22, -24, 1.2), ("V_Pampas_B", -14, 28, 1.2)]],
    "D": [[("Oak_A", -14, -8, 1.4), ("Oak_B", 26, 20, 1.1), ("V_Pampas_A", 18, -26, 1.3), ("V_Pampas_B", -28, 24, 1.3), ("Bush_B", 0, 32, 1.1)], [("Oak_B", 6, 0, 1.3), ("V_Pampas_A", -26, -20, 1.3), ("V_Pampas_B", 30, -26, 1.2), ("바위", -20, 26, 1.6)]],
    "x": [[("Z_Bush", -20, 12, 1.4), ("바위", 24, -18, 1.6)], [("Z_Bush", 16, -20, 1.3), ("V_Stubble", -24, 18, 1.3), ("V_Stubble", 26, 26, 1.2)], [("바위", -8, 6, 1.9), ("Z_Bush", 28, 22, 1.2)], [("V_Stubble", 6, -12, 1.3)]],
    "X": [[("Oak_B", -14, -10, 1.1), ("V_Pampas_A", 18, 14, 1.3), ("V_Pampas_B", 30, -24, 1.2), ("Z_Bush", -28, 26, 1.4)], [("바위", 10, 4, 2.2), ("V_Pampas_B", -26, -14, 1.3), ("Z_Bush", 28, 28, 1.3), ("Bush_B", -14, 28, 1.1)]],
    "a": [[("D_Bush_Burnt", -22, 10, 1.6), ("D_Grass_A", 16, -20, 1.8), ("바위", 26, 22, 1.5)], [("D_Grass_B", -16, -22, 1.8), ("D_Bush_Ash", 20, 12, 1.6), ("D_Grass_A", 32, -28, 1.6)], [("Log_A", 6, 8, 1.6), ("D_Bush_Burnt", -26, -16, 1.6), ("D_Grass_B", 28, 26, 1.6)]],
    "A": [[("Birch_A", -20, -14, 1.1), ("Log_A", 14, 18, 1.8), ("D_Bush_Ash", 28, -20, 1.7), ("D_Grass_A", -28, 26, 1.8), ("D_Bush_Burnt", 0, -34, 1.7)], [("Oak_B", 8, -6, 1.1), ("D_Bush_Burnt", -24, 18, 1.8), ("바위", 26, 26, 1.9), ("D_Grass_B", -20, -28, 1.8)]],
    "w": [[("Y_Bush_A", -22, 14, 1.4), ("V_Tuft_B", 14, -18, 1.4), ("Y_Reed_A", 28, 24, 1.3)], [("Y_Reed_B", -12, -20, 1.4), ("Y_Bush_B", 22, 10, 1.3), ("V_Tuft_B", -28, 28, 1.3)], [("Y_Bush_C", 10, 4, 1.4), ("바위", -24, -16, 1.6), ("Y_Reed_A", 24, -28, 1.3)]],
    "W": [[("Y_Cyp_A", -18, -12, 1.1), ("Y_Cyp_C", 20, 18, 1), ("Y_Bush_A", 26, -22, 1.4), ("Y_Reed_A", -28, 26, 1.3)], [("Y_Cyp_B", 8, 2, 1.15), ("Y_Bush_B", -26, 16, 1.4), ("Y_Dead_A", -22, -26, 1.1), ("V_Tuft_B", 30, 28, 1.4)]],
    "g": [[("Y_Reed_A", -18, 12, 1.4), ("Y_Log_A", 20, -14, 1.4)], [("Y_Dead_B", 10, 8, 1), ("Y_Reed_B", -26, -20, 1.4)], [("Y_Reed_A", 26, 22, 1.4), ("바위", -14, -10, 1.3)], []],
}
WOOD = ("Snow_", "Birch", "Pine", "Oak", "Giant", "Y_Cyp", "Y_Dead")


class Land(GB.Green):
    """이음 땅: 빛이 바뀌는 데서는 판을 잘게 갈라 색이 번지게 한다"""
    FLAT = ("물", "섬")                                                                      # 강바닥과 길 둘레만 표 높이 그대로, 나머지는 넓은 판의 가운데 높이

    def build(self, P):
        w = self.G.W_.repeat(2, 1).repeat(2, 2)
        c = np.tensordot(PAL_GR, w, (0, 0))                                                  # 풀빛 [rgb, x, z]
        key, old = np.zeros(self.y.shape, int), self.kind
        for I in range(0, key.shape[0], 24):                                                 # 땅 엔진과 같은 판 나누기(canyon_sand.TILE): 판마다 한 빛
            for J in range(0, key.shape[1], 24):
                t, flip = MB.N.TURN[(I // 24 * 3 + J // 24 * 5) % len(MB.N.TURN)]
                for a, b, e, d in MB.N.TILE[t]:
                    if flip & 1:
                        a, b = 24 - b, 24 - a
                    if flip & 2:
                        e, d = 24 - d, 24 - e
                    q = (slice(I + a, I + b), slice(J + e, J + d))
                    if c[(slice(None), *q)].size:
                        v = (c[(slice(None), *q)].mean((1, 2)) // 12).astype(int)
                        key[q] = v[0] * 1600 + v[1] * 40 + v[2] + 1
        self.kind = old + 8 * key
        super().build(P)
        self.kind = old

    def skin(self, kind, y, n):
        return super().skin(kind % 8, y, n)


PAL_GR = np.array([PAL[n][KEYS.index("gr2")] for n in AREAS])


def way(x, z):
    """그 자리 물이 가는 쪽"""
    d, u, v = min((math.dist((x, z), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) - math.dist(p[:2], q[:2]) / 2, q[0] - p[0], q[1] - p[1]) for _, pts in L.RIVERS for p, q in zip(pts, pts[1:]))
    n = math.hypot(u, v)
    return round(u / n, 2), round(v / n, 2)


PATCH = [(30, 0, 0, 1), (20, 0, 1, 1), (20, -1, 0, 1), (10, 0, 0, 0), (30, -1, 1, 1), (20, 0, 0, 1), (20, 1, 1, 1), (10, 0, 0, 1), (30, 0, 1, 1), (20, -1, -1, 1), (10, 0, 0, 0)]      # 닳은 자국: (길이, 왼쪽 · 오른쪽으로 몇 잔칸 더, 있나)


def worn(S, G):
    """흙길 칠: 높이는 그대로 두고 빛깔만. 가장자리가 들쭉날쭉하고 비탈에서는 끊겼다 이어진다"""
    road = S.kind == 5
    S.kind[road] = 2
    for k, (_, w, pts) in enumerate(G.paths + G.trails):
        hill = k >= len(G.paths)
        for (x, z, *_), (s, t, *_) in zip(pts, pts[1:]):
            l = math.dist((x, z), (s, t))
            for g in range(0, int(l) + 1, 5):
                p, q = x + (s - x) * g / l, z + (t - z) * g / l
                _, a, b, on = band(PATCH, p + q if z == t else p - q)
                if hill and not on:
                    continue
                o = band(BEND, p + q)[1] / 20 * 6 if hill else 0
                i, j = (p, q + o) if z == t else (p + o, q)
                a, b = -w / 2 + 4 - a * 6, w / 2 - 4 + b * 6
                c = (i - 5, i + 5, j + a, j + b) if z == t else (i + a, i + b, j - 5, j + 5)
                n = (slice(int((c[0] - X0) // E), int((c[1] - X0) // E) + 1), slice(int((c[2] - Z0) // E), int((c[3] - Z0) // E) + 1))
                S.kind[n][S.m[n]] = 5


def falls(lv):
    """20 넘게 떨어지는 폭포 앞 자리(월드 네모): 벼랑 바위가 물을 가리지 않게 비운다"""
    out = []
    for ax in (0, 1):
        A = lv if ax == 0 else lv.T
        for s in (1, -1):
            nb = np.roll(A, -s, 0)
            for i, j in zip(*np.nonzero((A > 0) & (nb > 0) & (A - nb > 20))):
                u = sorted(((i + (s > 0)) * CELL - s * 6, (i + (s > 0)) * CELL + s * 44))
                v = (j * CELL - 1, (j + 1) * CELL + 1)
                out.append((X0 + u[0], X0 + u[1], Z0 + v[0], Z0 + v[1]) if ax == 0 else (X0 + v[0], X0 + v[1], Z0 + u[0], Z0 + u[1]))
    return out


def seacliff(P, S, G):
    """바다로 떨어지는 높은 벼랑: 벼랑 바위 세 줄(green_build.CLIFF)을 물속까지 세운다. 뒤에 통벽 하나를 받쳐 속이 비치지 않게"""
    P.zone, P.group, seq = "땅", "물가", 0
    m, full, y = G.m & ~G.r, G.m | G.r, np.where(S.m, S.y, 0)[::2, ::2]
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):                                         # ax 0 = x 쪽으로 바다
        A, F, Y, o0, u0 = (m, full, y, Z0, X0) if ax == 1 else (m.T, full.T, y.T, X0, Z0)
        for j in range(1, A.shape[1] - 1):
            on, i = A[:, j] & ~F[:, j + d] & (Y[:, j] > 40), 0
            while i < len(on):
                if not on[i]:
                    i += 1
                    continue
                a = i
                while i < len(on) and on[i] and abs(Y[i, j] - Y[a, j]) < 14:
                    i += 1
                s, e, edge, top = a * CELL + u0, i * CELL + u0, (j + (d > 0)) * CELL + o0, float(Y[a:i, j].min())

                def box(nm, p, q, back, dep, y0, y1, col, mat):
                    f = sorted((edge - d * back, edge + d * dep))
                    P.box(nm, *((p, q, y0, y1, *f) if ax == 1 else (*f, y0, y1, p, q)), col, mat)
                box("물가 벽", s + .1, e - .1, 5, .5, MB.BED, float(Y[a:i, j].min()) - 1.2, "rk3", "Slate")
                seq += 1
                for z, table in enumerate(GB.CLIFF):
                    L, row = table[(seq + z) % 3]
                    u = s - seq * 37.3 % L
                    while u < e:
                        for k, (p, q, dep, f, cap) in enumerate(row):
                            if seq % 2:
                                p, q = L - q, L - p
                            p, q = max(s - 1.4, u + p), min(e + 1.4, u + q)
                            if q - p < 5:
                                continue
                            h, n = top * f + (seq * 7 + k * 3) % 17 * .02 - .4, seq * 5 + k * 3 + z
                            t = 1.1 if cap else 0
                            box("층 돌", p, q, 1, dep, MB.BED, h - t, ("rk1", "rk0", "rk2", "rk3", "rk0", "rk1", "rk2")[n % 7], "Slate")
                            if cap:
                                box("이끼", p - .25, q + .25, .9, dep + .25, h - t, h, ("moss", "mossL", "mossD", "moss")[n % 4], "Grass")
                        u += L


def flow(P, S, G):
    """강물: 높이마다 물 한 장, 낮아지는 데는 떨어지는 물과 여울 바위"""
    P.zone, P.group = "강", "강물"
    lv, e = G.riv, CELL
    for a, b, c, d, v, _ in B.rects(lv.T, (lv > 0).T.astype(int), (lv > 0).T):
        P.box("강물", X0 + a * e, X0 + b * e, v - .7, v, Z0 + c * e, Z0 + d * e, (84, 140, 150), "Glass", t=.34, hit=False, attr=dict(zip(("FlowX", "FlowZ"), way(X0 + (a + b) / 2 * e, Z0 + (c + d) / 2 * e))))
    n = 0
    for ax in (0, 1):
        A = lv if ax == 0 else lv.T
        for s in (1, -1):
            nb = np.roll(A, -s, 0)
            q = (A > 0) & (nb > 0) & (A - nb > 1.5)
            for i in range(A.shape[0]):
                j = 0
                while j < A.shape[1]:
                    if not q[i, j]:
                        j += 1
                        continue
                    k = j
                    while k < A.shape[1] and q[i, k] and A[i, k] == A[i, j] and nb[i, k] == nb[i, j]:
                        k += 1
                    f, hi, lo = (i + (s > 0)) * e, A[i, j], nb[i, j]
                    W = lambda u0, u1, v0, v1: (X0 + min(u0, u1), X0 + max(u0, u1), Z0 + v0, Z0 + v1) if ax == 0 else (X0 + v0, X0 + v1, Z0 + min(u0, u1), Z0 + max(u0, u1))      # noqa: E731,B023
                    x = W(f, f + s * 1.2, j * e, k * e)
                    P.box("강 폭포", x[0], x[1], lo - .6, hi - .1, x[2], x[3], (150, 196, 204), "Glass", t=.3, hit=False)
                    u = j * e
                    while u < k * e - 4:                                                     # 여울 바위: 폭포 밑과 턱에 듬성듬성
                        n += 1
                        l, o, up = ((9, 7, .9), (14, 12, -.8), (7, 5, 1.6), (12, 9, .2))[n % 4]
                        if n % 3:
                            x = W(f - s * 2, f + s * o, u + 1, min(u + l, k * e))
                            P.box("여울 바위", x[0], x[1], lo - 4.4, (hi if n % 2 and hi - lo < 20 else lo) + up, x[2], x[3], ("rk0", "rk1", "rk3", "rk2")[n % 4], "Slate")
                        u += l + 3
                    j = k
    print("  강 물 %d장 · 여울 %d" % (sum(r[1] == "강물" for r in P.rows), sum(r[1] == "강 폭포" for r in P.rows)))


def dress(P, S, G, bad):
    import canyon_town as T
    e = lambda x, z: (int((x - X0) // E), int((z - Z0) // E))                                # noqa: E731
    ups = [(u[1] + X0 - 9, u[2] + X0 + 9, u[3] + Z0 - 9, u[4] + Z0 + 9) for u in G.ups] + [(u[1] + X0 - 6, u[2] + X0 + 6, u[3] + Z0 - 6, u[4] + Z0 + 6) for u in G.decks]
    held = [(x, z) for _, x, z, *_ in L.THINGS]

    def free(x, z, r, flat=1.0, road=True):
        i, j = e(x, z)
        k = math.ceil(r / E)
        if not (k <= i < NX * 2 - k and k <= j < NZ * 2 - k):
            return None
        q = (slice(i - k, i + k + 1), slice(j - k, j + k + 1))
        if not S.m[q].all() or fat_r[q].any() or np.ptp(S.y[q]) > flat or (S.kind[q] == 5 if road else S.kind[i:i + 1, j:j + 1] == 5).any() or any(b[0] - r < x < b[1] + r and b[2] - r < z < b[3] + r for b in ups):
            return None
        return S.at(x, z)
    fat_r = (G.r | near(G.riv > 0)).repeat(2, 0).repeat(2, 1)

    def put(n, x, y, z, yaw, s):
        if n[0] == "Z":
            P.push(x, y, z)
            T.jars(P, (n, 0, 0, yaw, s))
            return P.pop()
        P.kit(n, x, round(y, 3), z, yaw, round(s, 3))
        P.kits[-1] += [False, P.group]
    P.zone, count = "나무", 0
    for i, j, half in [(i, j, h) for h in (0, 1) for i in range(80) for j in range(100)]:       # 둘째 바퀴는 반 칸 비켜 풀과 바위만: 무리 사이가 비지 않게
        for _ in (0,):
            cx, cz = X0 + i * 100 + 50 + half * 50, Z0 + j * 100 + 50 + half * 50
            k = next((g[0] for g in reversed(L.GREEN) if g[1] <= cx < g[2] and g[3] <= cz < g[4]), ".")
            if k == ".":
                continue
            v = (i * 5 + j * 3 + i // 3 + half * 3) % 8
            for m, (n, a, b, s) in enumerate(CLUMP[k][(i * 2 + j + j // 4 + half) % len(CLUMP[k])]):
                for _ in range(v & 3):
                    a, b = -b, a
                x, z = cx + (-a if v & 4 else a), cz + b
                tree = n.startswith(WOOD)
                if half and tree:
                    continue
                y = free(x, z, 12 if tree or n == "바위" else 5)
                if y is None or any(abs(x - p) < 34 and abs(z - q) < 34 for p, q in held):
                    continue
                count += 1
                P.group = "나무" if tree else "풀숲"
                yaw = (i * 67 + j * 41 + m * 83) % 360
                s *= (.94, 1.06, 1.0, 1.12)[(i + j * 3 + m) % 4]
                if n != "바위":
                    put(n, x, y - (.4 if tree else .1), z, yaw, s)
                    continue
                for w, (x0, x1, z0, z1, h, cap) in enumerate(PD.BOULDER[(i + j + m) % 4]):
                    r = (x + x0 * s, x + x1 * s, z + z0 * s, z + z1 * s)
                    P.box("들 바위", r[0], r[1], y - 3, y + h * s - (.9 if cap else 0), r[2], r[3], ("rk0", "rk1", "rk3", "rk2")[(i + w) % 4], "Slate")
                    if cap:
                        P.box("들 바위 풀", r[0] - .3, r[1] + .3, y + h * s - .9, y + h * s, r[2] - .3, r[3] + .3, ("moss", "mossL", "mossD")[(j + w) % 3], "Grass")
    P.zone, P.group, lamps = "길가", "등불", 0
    for n, w, pts in L.ROADS:                                                                # 길 등불: 걸어서 여덟 걸음 참마다, 길 양쪽 번갈아
        gone, side = 60, 1
        for (x, z, u), (s, t, v) in zip(pts, pts[1:]):
            l = math.dist((x, z), (s, t))
            while gone < l:
                p, q = x + (s - x) * gone / l, z + (t - z) * gone / l
                o = side * (w / 2 + 4)
                p, q = (p, q + o) if z == t else (p + o, q)
                y = free(p, q, 1, 3, False) if u == v else None
                if y is not None and not any(abs(p - a) < 12 and abs(q - b) < 12 for a, b in held):
                    put(L.LAMP[AREAS[G.a[int((p - X0) // CELL), int((q - Z0) // CELL)]]], p, y - .2, q, (90 if side > 0 else -90) if z != t else (0 if side > 0 else 180), 1)
                    held.append((p, q))
                    lamps, side = lamps + 1, -side
                gone += 170 if y is not None else 20
            gone -= l
    P.group = "물건"
    for n, x, z, yaw, s in L.THINGS:
        y = S.at(x, z)
        if y is None:
            bad.append("바다 위 물건 %s (%d, %d)" % (n, x, z))
            continue
        put(n, x, y, z, yaw, s)
    print("  나무·풀 %d · 등불 %d" % (count, lamps))


def main():
    G = raster()
    B.C.update(GB.LOOK["평원"][3])
    B.C.update({"mudD": B.C["dirtD"], "mud": B.C["dirt"]})
    TINT = np.stack([PAL[n] for n in AREAS]).transpose(1, 0, 2)                              # [색 이름, 구역, rgb]
    G.W_, G.tall, G.falls = G.W, True, falls(G.riv)
    P = B.Parts()
    raw = P.put

    def put(name, size, at, color, mat="Basalt", **kw):                                     # 색 이름을 그 자리 구역 빛으로 갈아입힌다
        if name == "턱 풀":                                                                   # 오름 위 덮개는 길 빛
            color, mat = "roadD", "Limestone"
        if len(P.frames) == 1:
            x, z = at[0], at[2]
            i, j = min(NX - 1, max(0, int((x - X0) // CELL))), min(NZ - 1, max(0, int((z - Z0) // CELL)))
            if color in KEYS:
                w = G.W_[:, i, j]
                c = w @ TINT[KEYS.index(color)]
                h = ((int(x // 36) * 7 + int(z // 36) * 11 + int(x // 90) * 5) % 23 + .5) / 23
                stone = w[AREAS.index("성역")] > .22 and mat == "Grass"                          # 희끗한 풀은 형광으로 뜬다: 성역 가는 흙은 돌로
                k = min(len(AREAS) - 1, int(np.searchsorted(np.cumsum(w), h)))
                mat = "Limestone" if stone else TONE[AREAS[k]][1].get(mat, mat)
                c = c + (TINT[KEYS.index(color)][k] - c) * (.75 if AREAS[k] == "눈" or w[AREAS.index("눈")] > .1 else .3)      # 눈은 섞인 색(민트)이 아니라 녹다 만 조각으로 번진다
                color = tuple(int(round(min(255, max(0, v)))) for v in c)
        for ax in (0, 2):                                                                    # 로블록스 부품은 한 변 2,048 까지: 넘으면 나눈다
            if size[ax] > 2000:
                for s in (-.25, .25):
                    q, z_ = list(at), list(size)
                    q[ax], z_[ax] = at[ax] + size[ax] * s, size[ax] / 2
                    put(name, z_, q, color, mat, **kw)
                return
        return raw(name, size, at, color, mat, **kw)
    P.put = put
    W = lambda b: (X0 + b[0], X0 + b[1], Z0 + b[2], Z0 + b[3])                               # noqa: E731
    land = SimpleNamespace(X0=X0, X1=X0 + NX * CELL, Z0=Z0, Z1=Z0 + NZ * CELL, HOLE=(X0, X0, Z0, Z0), ROCK=[], WATER=[], PATHS=G.paths, ins=MB.M.ins, steps=MB.M.steps)
    G.D = dict(ups=G.ups, decks=G.decks, ground=[], at=(X0, Z0))
    G.flat, G.W, G.Land, G.X, G.Z = (), W, land, lambda p: X0 + p, lambda q: Z0 + q
    MB.M = land
    for k in ("X0", "X1", "Z0", "Z1"):
        setattr(MB.Same, k, getattr(land, k))
    MB.Same.AT = (0, 0)
    n = MB.N.F
    road, val = np.zeros((NX * n, NZ * n), bool), np.full((NX * n, NZ * n), np.nan)
    for _, w, pts in G.paths:
        for x, z, y in land.steps(pts, 3):
            q = (slice(round((x - w / 2 - X0) / E), round((x + w / 2 - X0) / E)), slice(round((z - w / 2 - Z0) / E), round((z + w / 2 - Z0) / E)))
            road[q], val[q] = True, y
    G.keep = np.zeros_like(road)
    for _, w, ((x, z, _), (s, t, _)) in G.trails:
        h = w / 2 + 16
        G.keep[int((min(x, s) - h - X0) // E):int((max(x, s) + h - X0) // E) + 1, int((min(z, t) - h - Z0) // E):int((max(z, t) + h - Z0) // E) + 1] = True
        for p, o in ((x, s), (s, x)) if z == t else ((z, t), (t, z)):                         # 비탈이 끝나는 데 한 발은 길 판을 거둔다: 마지막 층에도 디딤이 놓이게
            f = sorted((p - (14 if p > o else -14), p + (24 if p > o else -24)))
            c = (*f, z - h, z + h) if z == t else (x - h, x + h, *f)
            road[int((c[0] - X0) // E):int((c[1] - X0) // E) + 1, int((c[2] - Z0) // E):int((c[3] - Z0) // E) + 1] = False
    for u in G.decks:                                                                        # 다리 위와 어귀도
        G.keep[int((u[1] - 14) // E):int((u[2] + 14) // E) + 1, int((u[3] - 14) // E):int((u[4] + 14) // E) + 1] = True
    MB.grids = lambda: (G.m, G.y, np.where(G.riv > 0, 1, np.where(near(G.lane, 1) | G.r | G.ridge | G.foot, 2, 0)), road, val)
    GB.Green.SAME, Land.ZERO, MB.N.STEP, MB.N.TILE, MB.N.OFF = .8, 2.0, 4.0, SLAB, (0, .3, 0, .5, 0, .2, .3, 0, .5, 0, .4)      # 넓은 들이라 층 하나를 4 로(잔 단이 온 들에 깔리지 않게)
    wide = lambda table, k: [(round(l * k), [(p * k, q * k, *r) for p, q, *r in row]) for l, row in table]              # 넓은 들이라 벼랑 바위도 넓은 것으로  # noqa: E731
    GB.BACK, GB.FRONT, GB.STEPS, MB.LIPS = wide(GB.BACK, 1.8), wide(GB.FRONT, 1.7), wide(GB.STEPS, 1.8), wide(MB.LIPS, 1.7)
    Land.JUMP = 9.0
    S = Land(G)
    print("층 %d" % len(S.edges), flush=True)
    lane = lambda b: G.keep[int(((b[0] + b[1]) / 2 - X0) // E), int(((b[4] + b[5]) / 2 - Z0) // E)]      # noqa: E731
    low = lambda b: min([u[5] - 2.4 for u in G.decks if b[0] < u[2] + X0 + 3 and b[1] > u[1] + X0 - 3 and b[4] < u[4] + Z0 + 3 and b[5] > u[3] + Z0 - 3] or [b[3]])      # noqa: E731
    S.rows = [(*b[:3], min(b[3], low(b)), *b[4:]) for b in S.rows]                            # 다리에 닿는 벼랑 바위는 다리 판 밑으로
    S.lips = [b for b in S.lips if not lane(b)]                                              # 디딤 위로 겹쳐 나온 풀 자락은 발에 걸린다(2026-12-28 걸어 봄)
    P.zone, P.group, bad = "땅", "땅", ["가파름 %s" % (v,) for v in steep(G)] + ["골목 %s" % (v,) for v in alley(G)]
    worn(S, G)
    if "줄" in sys.argv:                                                                     # 산자락 따라 층 높이를 찍어 본다
        for a, w, ((x, z, u), (s, t, v)) in G.trails:
            print(a, (x, z, u), [round(float(S.y[int((x + (s - x) * k - X0) // E), int((z + (t - z) * k - Z0) // E)]), 1) for k in np.arange(0, 1, 10 / math.dist((x, z), (s, t)))])
        sys.exit()
    S.build(P)
    flow(P, S, G)
    fat = lambda a: a.repeat(n, 0).repeat(n, 1)                                              # noqa: E731
    k = len(P.rows)
    MB.shore(P, SimpleNamespace(m=S.m | fat(G.r), y=np.where(S.m, np.where(S.y > 40, 5.0, S.y), 14.0)))                # 지역이 선 자리도 뭍으로 보고 물가를 두른 뒤, 지역 쪽 것과 밑바위는 뺀다
    mine = near(G.m & ~G.r, 1)
    on = lambda r: any(abs(r[6][0] - X0 - (u[1] + u[2]) / 2) < (r[5][0] + u[2] - u[1]) / 2 + 4 and abs(r[6][2] - Z0 - (u[3] + u[4]) / 2) < (r[5][2] + u[4] - u[3]) / 2 and r[6][1] + r[5][1] / 2 > u[5] - 2.6 for u in G.decks)      # noqa: E731
    P.rows[k:] = [r for r in P.rows[k:] if r[1] != "밑바위" and not on(r) and mine[min(NX - 1, int((r[6][0] - X0) // CELL)), min(NZ - 1, int((r[6][2] - Z0) // CELL))]]
    seacliff(P, S, G)
    P.group = "밑바위"
    for a, b, c, d, *_ in B.rects(G.m.T.astype(float), G.m.T.astype(int), G.m.T):
        P.box("밑바위", X0 + a * CELL + .05, X0 + b * CELL - .05, MB.BED, -5.5, Z0 + c * CELL + .05, Z0 + d * CELL - .05, "rkW", "Slate")
    GB.ledges(P, S, G)
    P.zone = "길가"
    PD.bridge(P, G, S)
    dress(P, S, G, bad)
    B.unflicker(P.rows, rounds=12)
    spots = [dict(zone="길가", name=a, tag="TeleportSpot", at=[x, (S.at(x, z) or 20) + 3.2, z], yaw=yaw, attributes=dict(SpotName=a, Region="이음 땅")) for a, x, z, yaw in L.SPOTS]
    views = [(a, x, z, S.at(x, z) or 20, c, d, y, True) for a, x, z, c, d, y in L.VIEWS]
    out = os.path.join(HERE, "land_out")
    os.makedirs(out, exist_ok=True)
    for a, v in (("carve", []), ("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models), ("doors", [])):
        with open(os.path.join(out, a + ".json"), "w", encoding="utf-8") as h:
            json.dump(v, h, ensure_ascii=False, separators=(",", ":"))
    c = {}
    for r in P.rows:
        c[r[1]] = c.get(r[1], 0) + 1
    print("부품 %d · 틀 %d" % (len(P.rows), len(P.kits)), dict(sorted(c.items(), key=lambda v: -v[1])[:16]))
    bad += ["반짝임 %s ↔ %s %s" % (P.rows[a][1], P.rows[b][1], P.rows[a][6][:3]) for a, b, *_ in B.flicker(P.rows)]
    soft = ("땅", "땅 밑", "층 돌", "이끼", "땅 자락", "턱 돌", "물가 바위", "물가 이끼", "밑바위", "턱 바위", "턱 풀", "다리 판")
    lo, hi, _ = B.world_boxes([r for r in P.rows if r[8] and r[1] not in soft])
    at = lambda x, z: -99 if S.at(x, z) is None else S.at(x, z)                              # noqa: E731
    for a, w, pts in G.paths + G.trails:
        dots = [(x, z, at(x, z)) for x, z, _ in land.steps(pts, 2)]
        bad += ["길 %s 땅 없음 %s" % (a, p[:2]) for p in dots if p[2] < -90 and not G.r[int((p[0] - X0) // CELL), int((p[1] - Z0) // CELL)]]
        bad += ["길 %s %s" % (a, v) for v in CB.walk_check(lo, hi, [p for p in dots if p[2] > -90], at, *(() if (a, w, pts) in G.paths else ())) if not ("단차" in str(v) and abs(float(str(v).split()[-1])) < 1.9)]
    for b in bad if "전부" in sys.argv else bad[:30]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "그림" in sys.argv:
        draw(raster())
        sys.exit()
    sys.exit(1 if main() else 0)
