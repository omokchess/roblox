# -*- coding: utf-8 -*-
"""
canyon_plan_draw.py — 사막 협곡 설계도(2026-12-25). 설계서: 회사/사막_협곡_설계.md (표의 숫자가 같다).

바탕 = 사용자 구상도(손그림)를 10 단위 네모로 다듬었다. 벽은 전부 같은 높이(WALL).
**표의 x·z 는 설계 단위다. 1 단위 = K(1.2) 스터드**, 월드 자리는 real(x, z) — 2026-12-25 사용자: "사막 … 크기가 조금 더 커야".
길 폭·건물·싸움터 크기와 높이는 처음부터 스터드라 K 를 곱하지 않는다(벽 사이만 넓어진다).
모든 자리는 아래 손 표다. 스크립트는 표를 재고(길이 벽·건물에 막히나, 기울기, 싸움터, 너무 길게 트인 곳, 지하 겹침) 그림 세 장을 그린다.
좌표: x 동쪽 +, z 남쪽 +(북 = -z), 높이 = y 스터드. 상자 = (x0, x1, z0, z1).

돌리기: python tools/canyon_plan_draw.py          (검사 + 그림)
        python tools/canyon_plan_draw.py check    (검사만)
"""
import math
import os
import sys

import numpy as np

OUT = "C:/claude/사막_설계도.png"
OVER = "C:/claude/사막_구상도_겹쳐보기.png"
SKETCH = r"C:\Users\hhksh\.claude\projects\C--claude\ef1209d4-78b5-4d4f-b9bb-791a7292cd02\tool-results\image-da16fe4917d40e59867a8af8bb2f639a4835bc02c55d15cdcd1f223c317f4054.webp"
SEA, WALL, WALK, RUN, CELL = -3.5, 170, 16, 30, 10
K, AT = 1.2, (1700, -1560)  # 설계 (1700, -1400) → 월드 AT. 남쪽 끝 360 은 늪(z 468)과 닿지 않는다
X0, X1, Z0, Z1 = 1660, 3390, -1440, 240

# ================================================================ 섬 바닥(바깥 윤곽). 바깥 돌벽(보라)이 이 위에 선다
LAND = [(1700, 3350, -1250, 60), (1810, 2620, -1400, -1250), (2620, 3250, -1250, -1190), (1770, 3160, 60, 200)]
CUTS = [(1700, 1730, -1290, -1160), (2890, 3350, -1250, -1190), (3310, 3350, -1190, -950), (3250, 3310, -1190, -1090), (3160, 3350, -60, 60), (1700, 1770, 40, 60), (1770, 1840, 110, 200), (3100, 3160, 110, 200)]
# ================================================================ 바깥 돌벽(구상도의 보라)
OUTER = [
    (1810, 2620, -1400, -1320), (1730, 1890, -1320, -1230), (2010, 2540, -1330, -1320), (2530, 2620, -1320, -1250), (2580, 2620, -1250, -1190), (2620, 2890, -1250, -1190),
    (2870, 3250, -1190, -1130), (3220, 3310, -1130, -1000), (3260, 3350, -1000, -60), (3080, 3260, -110, -60), (3080, 3160, -60, 110), (1840, 3100, 100, 200),
    (1770, 1930, 40, 110), (1700, 1770, -1230, 40), (1700, 1790, -650, 40),
]
# ================================================================ 안쪽 돌벽(구상도의 노랑). (이름, 상자)
INNER = [
    ("W1 서북 벽", (1770, 1890, -1230, -930)), ("W2 북쪽 띠", (2010, 2530, -1320, -1250)), ("W3 큰 바위", (2000, 2510, -1160, -930)), ("W4 긴 바위", (1770, 2160, -880, -750)), ("W4 긴 바위", (2160, 2510, -880, -790)),
    ("W5 동북 바위", (2580, 2870, -1190, -1070)), ("W6 동북 바위", (2870, 3220, -1130, -1000)), ("W7 가운데 바위", (2570, 2840, -1000, -800)), ("W7 가운데 바위", (2840, 3260, -940, -800)),
    ("W8 얇은 벽", (2780, 3260, -710, -650)), ("마을 북벽", (1770, 2180, -700, -650)), ("W9 마을 앞 바위", (2180, 2440, -700, -320)), ("W10 유적 앞 바위", (2530, 2700, -710, -200)), ("W10 유적 앞 바위", (2700, 2790, -570, -200)),
    ("W11 남쪽 바위", (2180, 2440, -260, 100)), ("W11 남쪽 바위", (2440, 3080, -110, 100)),
    ("유적 테", (2850, 3230, -580, -550)), ("유적 테", (2850, 2880, -550, -190)), ("유적 테", (2880, 3260, -220, -190)),
]
# ================================================================ 벽에서 튀어나온 큰 바위(벽과 같은 높이). 긴 길을 끊어 한눈에 안 보이게 한다. 남는 폭 24 이상
JUT = [
    (2160, 2200, -1250, -1190), (2420, 2460, -1220, -1160),                                    # 북쪽 길
    (1890, 1940, -1090, -1040),                                                                # 서북 비탈
    (2060, 2090, -930, -904), (2300, 2330, -906, -880),                                        # 뒷길
    (2010, 2050, -750, -724), (2200, 2240, -790, -730), (2440, 2480, -760, -700), (2570, 2610, -800, -740), (2840, 2880, -758, -710), (3120, 3160, -800, -740),     # 큰길(동서로 1,490 이 곧게 트인 곳)
    (2510, 2546, -1120, -1080), (2536, 2570, -870, -830),                                       # 가운데 내림길
    (2486, 2530, -655, -615), (2440, 2490, -545, -495), (2480, 2530, -420, -370),                                         # 남북 길
    (2370, 2400, -320, -284), (2250, 2280, -296, -260),                                         # 마을 어귀: 갈지자로 돌아야 오아시스가 열린다
    (2580, 2620, -170, -110), (2900, 2940, -190, -140), (3040, 3070, -150, -110),                                         # 남쪽 길
    (2790, 2822, -480, -440), (2818, 2850, -340, -300),                                         # 유적 서쪽 좁은 길
    (2960, 3000, -650, -616), (3110, 3140, -620, -580), (2700, 2726, -670, -630), (2790, 2820, -1040, -1000), (2940, 2970, -970, -940),
]
THIN = 3   # 2026-12-26 사용자: "크기가 너무 크고 뜬금없이 튀어나와 이동에 불편 … 얇게" → 벽에 닿은 쪽에서 이만큼만(설계 단위) 나온다


def thin(b):
    x0, x1, z0, z1 = b
    on = lambda lo, hi, side: sum(max(0, min(hi, w[2 * (1 - side) + 1]) - max(lo, w[2 * (1 - side)])) for w in OUTER + [v for _, v in INNER]  # noqa: E731
                                  if (w[2 * side] - 1 <= at <= w[2 * side + 1] + 1))
    best = []
    for side, at, box in ((0, x0, (x0, x0 + THIN, z0, z1)), (0, x1, (x1 - THIN, x1, z0, z1)), (1, z0, (x0, x1, z0, z0 + THIN)), (1, z1, (x0, x1, z1 - THIN, z1))):
        best.append((on(*((z0, z1) if side == 0 else (x0, x1)), side), box))
    return max(best)[1]


JUT = [thin(b) for b in JUT]
# 머리 위 돌다리(벽과 벽 사이에 걸친 자연 아치). (이름, 상자, 밑면 높이, 윗면 높이)
ARCH = [("하늘다리", (2440, 2530, -485, -445), 96, 118), ("뒷길 아치", (2160, 2190, -930, -880), 84, 104), ("좁은 길 아치", (2790, 2850, -400, -376), 72, 96), ("낙타 문", (2590, 2620, -1070, -1000), 90, 112)]
# ================================================================ 길 (이름, 폭, 점 x z 높이)
PATHS = [
    ("순례 내림길", 16, [(1950, -1290, 44), (1950, -1225, 44), (1962, -1060, 38), (1945, -905, 32)]),
    ("북쪽 길", 14, [(1950, -1205, 43), (2180, -1175, 40), (2300, -1205, 36), (2440, -1235, 32), (2545, -1205, 28)]),
    ("뒷길", 14, [(1800, -905, 34), (1945, -905, 32), (2075, -892, 29), (2200, -905, 27), (2315, -918, 25), (2540, -905, 22)]),
    ("가운데 내림길", 14, [(2545, -1205, 28), (2562, -1100, 27), (2552, -1035, 26), (2540, -905, 22), (2523, -880, 21), (2523, -820, 20), (2535, -765, 18)]),
    ("큰길", 16, [(1800, -725, 22), (2030, -712, 21), (2220, -715, 20), (2320, -735, 19), (2460, -775, 18), (2535, -765, 18), (2560, -728, 17), (2612, -725, 17), (2740, -755, 16), (2860, -778, 15), (3140, -725, 14), (3230, -755, 14)]),
    ("바람굴 길", 14, [(2552, -1035, 26), (2700, -1035, 28), (2805, -1055, 29), (2855, -1035, 30), (2855, -980, 31), (2955, -985, 32), (3040, -970, 33), (3230, -970, 36)]),
    ("남북 길", 16, [(2505, -765, 18), (2500, -694, 17), (2462, -640, 16), (2465, -600, 16), (2505, -556, 15), (2510, -470, 15), (2458, -430, 14), (2458, -395, 14), (2485, -290, 13), (2485, -155, 12)]),
    ("마을 어귀 길", 16, [(2485, -290, 13), (2385, -272, 12), (2265, -308, 11), (2130, -290, 10)]),
    ("남쪽 길", 16, [(2485, -155, 12), (2600, -185, 11), (2740, -155, 11), (2820, -155, 10), (2920, -125, 10), (3055, -170, 10), (3230, -155, 10)]),
    ("유적 서쪽 좁은 길", 12, [(2820, -155, 10), (2804, -320, 10), (2836, -460, 10), (2820, -615, 10)]),
    ("유적 뒷길", 14, [(2750, -755, 16), (2752, -650, 13), (2820, -615, 10), (2980, -598, 9), (3125, -635, 8), (3245, -615, 7)]),
    ("입장 샛길", 12, [(3245, -615, 7), (3245, -530, 4), (3180, -480, 4), (2990, -430, 4)]),
]
# ================================================================ 싸움터 평지 (이름, 가운데 x z, 폭, 깊이, 높이, 급)
FLATS = [
    ("북쪽 길", 2310, -1205, 110, 60, 36, "보통"), ("바람굴 어귀", 2700, -1035, 110, 60, 28, "보통"), ("큰길 서", 2340, -745, 110, 60, 19, "보통"), ("큰길 동", 3000, -755, 110, 60, 14, "보통"),
    ("남쪽 길", 2690, -155, 110, 60, 11, "보통"), ("막다른 남동", 3150, -155, 110, 60, 10, "정예"), ("바람굴 끝", 3180, -970, 110, 56, 35, "정예"), ("유적 앞마당", 3080, -470, 150, 80, 4, "정예"),
]
# ================================================================ 마을(제니스 품의 오아시스) (이름, 가운데 x z, 폭, 깊이, 높이)
TOWN = (1790, 2180, -650, 40)
OASIS = (1915, 2035, -355, -225)
BUILD = [
    ("여관", 1880, -560, 60, 48, 26), ("대장간", 2110, -550, 50, 46, 24), ("금고", 1835, -420, 46, 46, 24), ("약방", 1835, -190, 46, 42, 22), ("잡화점", 2110, -170, 50, 42, 22),
    ("마구간", 2120, -400, 50, 38, 18), ("길드 본부(자리)", 2060, -30, 100, 64, 34), ("그늘 시장", 1960, -120, 90, 40, 14),
]
CAVES = [("굴집", 1790, -600), ("굴집", 1790, -500), ("굴집", 1790, -320), ("굴집", 1790, -110), ("굴집", 1900, -650), ("굴집", 2040, -650), ("굴집", 2180, -480), ("굴집", 2180, -90)]
REST = (1890, 2010, -1320, -1250)
TEMPLE = ("제니스 신전", 2985, -330, 130, 130, 60)
# 길 끝마다 놓는 눈길 끄는 것 (이름, x, z, 무엇)
VISTAS = [
    ("①", 1950, -1290, "순례자의 휴식처: 평원에서 들어오는 첫 문, 등불"), ("②", 2570, -1225, "모래 폭포: 벽 위에서 쏟아지는 모래"), ("③", 1785, -905, "막힌 서문: 나중에 바다 포구로 나가는 문"),
    ("④", 3235, -970, "바람굴: 울리는 구멍 난 벽, 보물"), ("⑤", 2550, -698, "네거리: 벽 모서리에 새긴 이정표"), ("⑥", 1785, -725, "무너진 물길 다리"),
    ("⑦", 3245, -755, "벽에 새긴 해시계"), ("⑧", 2195, -298, "마을 어귀: 벽 틈과 빨랫줄 천"), ("⑨", 3245, -155, "버려진 상단 짐수레"), ("⑩", 3245, -565, "입장 샛길: 폭 36 벽 틈"),
]
# ================================================================ 지하 던전 (번호, 이름, 상자, 바닥, 천장)
ROOMS = [
    ("가", "밀린 서고", (2890, 3050, -540, -420), -80, -44), ("나", "모래시계 방", (3090, 3250, -540, -420), -80, -44), ("다", "빛길 방", (3090, 3250, -380, -240), -80, -44),
    ("라", "마른 물길", (2890, 3050, -380, -240), -80, -44), ("마", "알현실(보스룸)", (2950, 3190, -500, -270), -190, -104),
]
UPATHS = [
    ("신전 계단", [(2985, -395, 4), (3070, -395, -44), (3070, -480, -80), (3030, -480, -80)]), ("가 → 나", [(2970, -520, -80), (3170, -520, -80)]), ("나 → 다", [(3230, -480, -80), (3230, -310, -80)]),
    ("다 → 라", [(3170, -260, -80), (2970, -260, -80)]), ("라 → 마", [(2905, -300, -80), (2905, -480, -160), (2960, -480, -190)]),
]
ROUTES = [
    ("처음 오는 길: 휴식처 → 마을", [(1950, -1290), (1950, -1225), (1945, -905), (2075, -892), (2315, -918), (2540, -905), (2523, -880), (2523, -820), (2535, -765), (2505, -745), (2500, -694), (2462, -640), (2465, -600), (2505, -556), (2510, -470), (2458, -430), (2458, -395), (2485, -290), (2385, -272), (2265, -308), (2130, -290)]),
    ("던전 가는 길: 마을 → 유적", [(2130, -290), (2265, -308), (2385, -272), (2485, -290), (2485, -155), (2600, -185), (2820, -155), (2804, -320), (2836, -460), (2820, -615), (2980, -598), (3125, -635), (3245, -615), (3245, -530), (3180, -480), (2990, -430)]),
]


def real(x, z):
    return AT[0] + (x - 1700) * K, AT[1] + (z + 1400) * K


def walls():
    return OUTER + [b for _, b in INNER] + JUT


def foot_of(x, z, w, d):
    return (x - w / 2 / K, x + w / 2 / K, z - d / 2 / K, z + d / 2 / K)


def grid():
    """종류: 0 바다 1 걷는 땅 2 벽 3 건물 4 물"""
    xs, zs = np.arange(X0 + CELL / 2, X1, CELL), np.arange(Z0 + CELL / 2, Z1, CELL)
    gx, gz = np.meshgrid(xs, zs)
    k = np.zeros(gx.shape, int)

    def put(b, v):
        k[(gx > b[0]) & (gx < b[1]) & (gz > b[2]) & (gz < b[3])] = v
    for b in LAND:
        put(b, 1)
    for b in CUTS:
        put(b, 0)
    for b in walls():
        put(b, 2)
    put(OASIS, 4)
    for n, x, z, w, d, *_ in BUILD + [TEMPLE]:
        put(foot_of(x, z, w, d), 3)
    return k


def hit(x, z, pad=0.0, boxes=None):
    return [b for b in (boxes or walls()) if b[0] - pad < x < b[1] + pad and b[2] - pad < z < b[3] + pad]


def steps(pts, step=5.0):
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a[:2], b[:2]) // step))
        for i in range(n + 1):
            yield tuple(p + (q - p) * i / n for p, q in zip(a, b))


def length(pts):
    return K * sum(math.dist(a[:2], b[:2]) for a, b in zip(pts, pts[1:]))


def lap(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


def check():
    bad, k = [], grid()
    at = lambda x, z: k[int((z - Z0) // CELL), int((x - X0) // CELL)]  # noqa: E731
    foot = [(n, foot_of(x, z, w, d)) for n, x, z, w, d, *_ in BUILD + [TEMPLE]]
    for name, w, pts in PATHS:
        for a, b in zip(pts, pts[1:]):
            s = abs(a[2] - b[2]) / math.dist(a[:2], b[:2]) / K
            if s > 0.27:
                bad.append("길 %s 기울기 %.2f" % (name, s))
        hits = {b for p in steps(pts) for b in hit(p[0], p[1], 6)}  # 길 가운데에서 좌우 6(폭 12)은 늘 비어 있다
        if hits:
            bad.append("길 %s 가 벽에 막힘 %s" % (name, sorted(hits)))
        if any(at(p[0], p[1]) in (0, 3, 4) and name != "입장 샛길" for p in steps(pts)):
            bad.append("길 %s 가 바다·건물·물 위" % name)
    for n, x, z, w, d, y, _ in FLATS:
        b = foot_of(x, z, w, d)
        for o in walls() + [f for _, f in foot]:
            if lap(b, o):
                bad.append("싸움터 %s 가 %s 와 겹침" % (n, o))
    gap = min((K * math.dist(a[1:3], b[1:3]), a[0], b[0]) for i, a in enumerate(FLATS) for b in FLATS[i + 1:])
    if gap[0] < 240:
        bad.append("싸움터가 가깝다 %s" % (gap,))
    for i, (n, a) in enumerate(foot):
        for m, b in foot[i + 1:]:
            if lap((a[0] - 10, a[1] + 10, a[2] - 10, a[3] + 10), b):
                bad.append("건물 사이 10 안 됨 %s ↔ %s" % (n, m))
        if any(lap(a, o) for o in walls()) or lap(a, OASIS):
            bad.append("건물 %s 가 벽·물에 걸림" % n)
    for i, (_, n, a, lo, hi) in enumerate(ROOMS):
        if hi > -36:
            bad.append("지하 %s 가 바다 층에 걸림" % n)
        for _, m, b, lo2, hi2 in ROOMS[i + 1:]:
            if lap(a, b) and lo < hi2 and lo2 < hi:
                bad.append("지하 겹침 %s ↔ %s" % (n, m))
    # 바깥이 벽으로 다 막혔나: 걷는 땅에서 번져 바다에 닿으면 구멍
    seen, stack = set(), [(int((-905 - Z0) // CELL), int((2540 - X0) // CELL))]
    while stack:
        r, c = stack.pop()
        if (r, c) in seen or not (0 <= r < k.shape[0] and 0 <= c < k.shape[1]) or k[r, c] in (2, 3):
            continue
        seen.add((r, c))
        if k[r, c] == 0:
            bad.append("바깥 벽에 구멍 (%d, %d)" % (X0 + c * CELL, Z0 + r * CELL))
            break
        stack += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    lost = [(r, c) for r, c in zip(*np.where(k == 1)) if (r, c) not in seen]
    if lost:
        bad.append("못 가는 땅 %d칸 예 (%d, %d)" % (len(lost), X0 + lost[0][1] * CELL, Z0 + lost[0][0] * CELL))
    # 가장 길게 트인 눈길
    far = []
    for name, _, pts in PATHS:
        for x, z, _ in steps(pts, 40):
            for a in range(0, 360, 4):
                dx, dz, t = math.cos(math.radians(a)) * 10, math.sin(math.radians(a)) * 10, 0
                while at(x + dx * t, z + dz * t) not in (0, 2, 3):
                    t += 1
                far.append((round(t * 10 * K), name, round(x), round(z)))
    top = {}
    for f in far:
        top[f[1]] = max(top.get(f[1], (0,)), f)
    print("가장 길게 트인 눈길:", " · ".join("%s %d" % (n, v[0]) for n, v in top.items()))
    for v in top.values():
        if v[0] > 660:
            bad.append("너무 길게 트임 %s" % (v,))
    land = (k > 0).sum()
    big = [b for _, b in INNER]
    print("섬 %d×%d, 넓이 %.0f만 · 걷는 땅 %.0f%% · 벽 %.0f%% · 건물 %.1f%%" % (1650 * K, 1600 * K, land * (CELL * K) ** 2 / 1e4, 100 * ((k == 1) | (k == 4)).sum() / land, 100 * (k == 2).sum() / land, 100 * (k == 3).sum() / land))
    edge = sum(((k[1:] == 2) & (k[:-1] == 1)).sum() + ((k[:-1] == 2) & (k[1:] == 1)).sum() for k in (k, k.T))
    print("안쪽 벽 덩어리 %d · 튀어나온 바위 %d · 길가 벽면 길이 %d" % (len(big), len(JUT), edge * CELL * K))
    for n, w, pts in PATHS:
        print("  %-10s 폭 %d 길이 %4d 걷기 %2d초" % (n, w, length(pts), length(pts) / WALK))
    for n, pts in ROUTES:
        print("  %s %d: 걷기 %d초 달리기 %d초" % (n, length(pts), length(pts) / WALK, length(pts) / RUN))
    print("싸움터 가장 가까운 사이 %d (%s·%s)" % gap)
    for b in dict.fromkeys(bad):
        print("  !", b)
    print("문제 %d" % len(set(bad)))
    return bad


def overlay():
    """구상도 위에 벽 표를 겹쳐 본다(옮긴 자리가 맞는지)"""
    from PIL import Image, ImageDraw
    if not os.path.exists(SKETCH):
        return
    im = Image.open(SKETCH).convert("RGB").crop((0, 250, 1200, 1380))
    d = ImageDraw.Draw(im, "RGBA")
    P = lambda x, z: ((x - 1692.5) / 1.5, (z + 1820) / 1.5 - 250)  # noqa: E731
    for bs, c in ((OUTER, (120, 60, 200)), ([b for _, b in INNER], (200, 120, 20)), (JUT, (200, 40, 40))):
        for b in bs:
            d.rectangle([P(b[0], b[2]), P(b[1], b[3])], fill=c + (70,), outline=c, width=2)
    im.save(OVER)


def draw():
    from PIL import Image, ImageDraw, ImageFont
    S, MX, MY = 1.3, 90, 150
    mw, mh = int((X1 - X0) * S), int((Z1 - Z0) * S)
    PANEL, W = MX * 2 + mw, mw + MX * 2 + 800
    SEC = 1180
    H = MY + mh + 60 + SEC
    im = Image.new("RGB", (W, H), (26, 22, 20))
    d = ImageDraw.Draw(im, "RGBA")
    F = lambda n, b=False: ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf" if b else "C:/Windows/Fonts/malgun.ttf", n)  # noqa: E731
    P = lambda x, z: (MX + (x - X0) * S, MY + (z - Z0) * S)  # noqa: E731

    def box(b, fill=None, outline=None, width=1):
        d.rectangle([P(b[0], b[2]), P(b[1], b[3])], fill=fill, outline=outline, width=width)

    def text(x, y, s, f, fill=(255, 255, 255), anchor="mm", halo=3, hc=(30, 20, 14)):
        d.multiline_text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=halo, stroke_fill=hc, align="center", spacing=3)

    sea, OUT_C, IN_C, JUT_C, EDGE = (44, 74, 86), (150, 84, 58), (190, 112, 70), (208, 132, 88), (62, 34, 24)
    d.rectangle([MX, MY, MX + mw, MY + mh], fill=sea)
    ramp = [(4, (176, 148, 104)), (14, (204, 176, 126)), (26, (222, 198, 148)), (44, (240, 224, 184))]

    def hc(v):
        for (a, ca), (b, cb) in zip(ramp, ramp[1:]):
            if v <= b:
                t = max(0.0, (v - a) / (b - a))
                return tuple(int(p + (q - p) * t) for p, q in zip(ca, cb))
        return ramp[-1][1]
    # 바닥 색 = 가장 가까운 길의 높이
    px = np.array([p for _, _, pts in PATHS for p in steps(pts, 20)])
    for x in range(1700, 3350, 20):
        for z in range(-1400, 200, 20):
            if any(b[0] <= x < b[1] and b[2] <= z < b[3] for b in LAND):
                v = px[((px[:, 0] - x - 10) ** 2 + (px[:, 1] - z - 10) ** 2).argmin()][2]
                v = 10 if TOWN[0] <= x < TOWN[1] and TOWN[2] <= z < TOWN[3] else 4 if x >= 2880 and -550 <= z < -220 else v
                box((x, min(x + 20, 3350), z, z + 20), hc(v))
    for b in CUTS:
        box(b, sea)
    for bs, c in ((OUTER, OUT_C), ([b for _, b in INNER], IN_C), (JUT, JUT_C)):
        for b in bs:
            box(b, c)
            x0, y1 = P(b[0], b[3])
            d.rectangle([x0, y1 - 7, P(b[1], 0)[0], y1], fill=(50, 26, 18, 150))
    for g in range(1800, 3700, 200):
        x, _ = P(1700 + (g - AT[0]) / K, 0)
        d.line([x, MY, x, MY + mh], fill=(255, 255, 255, 26))
        text(x, MY - 16, "x %d" % g, F(17), (190, 180, 170), halo=0)
    for g in range(-1400, 400, 200):
        _, y = P(0, (g - AT[1]) / K - 1400)
        d.line([MX, y, MX + mw, y], fill=(255, 255, 255, 26))
        text(MX - 44, y, "z %d" % g, F(16), (190, 180, 170), halo=0)
    for n, w, pts in PATHS:
        d.line([P(p[0], p[1]) for p in pts], fill=(90, 58, 36, 150), width=int(w * S / K) + 4, joint="curve")
    for n, w, pts in PATHS:
        d.line([P(p[0], p[1]) for p in pts], fill=(250, 240, 214), width=int(w * S / K), joint="curve")
    for n, x, z, w, dd, y, g in FLATS:
        c = (214, 62, 44) if g == "정예" else (232, 168, 40)
        box(foot_of(x, z, w, dd), c + (60,), c, 3)
    box(OASIS, (54, 150, 168), (24, 70, 80), 3)
    box((REST[0], REST[1], REST[2], REST[3]), (86, 164, 220), (20, 50, 70), 3)
    for n, x, z, w, dd, t in BUILD + [TEMPLE]:
        c = (196, 70, 58) if n == "제니스 신전" else (120, 112, 104) if "자리" in n else (92, 146, 186)
        box(foot_of(x, z, w, dd), c, (24, 18, 16), 2)
    for _, x, z in CAVES:
        cx, cy = P(x, z)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(60, 40, 32), outline=(255, 226, 170), width=2)
    for n, b, lo, hi in ARCH:
        box(b, (208, 132, 88, 210), (255, 236, 200), 2)

    def dash(a, b, col, w=3, on=10, off=7):
        L = math.dist(a, b)
        for i in range(int(L // (on + off)) + 1):
            s, e = i * (on + off), min(L, i * (on + off) + on)
            if s < L:
                d.line([a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L, a[0] + (b[0] - a[0]) * e / L, a[1] + (b[1] - a[1]) * e / L], fill=col, width=w)
    cyan = (20, 120, 140)
    for no, n, b, lo, hi in ROOMS:
        c = [P(b[0], b[2]), P(b[1], b[2]), P(b[1], b[3]), P(b[0], b[3])]
        for p, q in zip(c, c[1:] + c[:1]):
            dash(p, q, (190, 40, 60) if no == "마" else cyan, 4 if no == "마" else 3)
    # 이름표
    names = {"W1 서북 벽": None, "마을 북벽": None, "유적 테": None}
    done = set()
    for n, b in INNER:
        if n in names or n in done:
            continue
        done.add(n)
        same = [c for m, c in INNER if m == n]
        b = max(same, key=lambda q: (q[1] - q[0]) * (q[3] - q[2]))
        text(*P((b[0] + b[1]) / 2, (b[2] + b[3]) / 2), n.split(" ", 1)[1], F(19, True), (255, 232, 206), halo=2)
    for n, x, z, w, dd, t in BUILD:
        text(*P(x, z), n.replace("(", "\n("), F(17, True), halo=2)
    text(*P(1975, -290), "오아시스", F(20, True), (220, 250, 255), halo=2)
    text(*P(2060, -470), "마을\n높이 10", F(34, True), (255, 246, 222), halo=4)
    text(*P(1950, -1345), "순례자의 휴식처 44", F(20, True), halo=2)
    text(*P(2985, -330), "제니스\n신전", F(24, True), halo=3)
    text(*P(3080, -470), "앞마당 4", F(20, True), (255, 226, 200), halo=2)
    text(*P(3165, -300), "고대 유적\n지하 던전", F(24, True), (255, 210, 200), halo=3)
    for n, dx, dz in (("북쪽 길", 40, -32), ("바람굴 길", 40, -30), ("뒷길", -60, 18), ("큰길", -70, 24), ("남북 길", -118, 60), ("남쪽 길", 60, 26), ("유적 뒷길", 30, 26)):
        pts = next(p for m, _, p in PATHS if m == n)
        q = pts[len(pts) // 2]
        text(*P(q[0] + dx, q[1] + dz), "%s %d" % (n, q[2]), F(18, True), (255, 244, 214), halo=3)
    for no, x, z, _ in VISTAS:
        cx, cy = P(x, z)
        cx = min(cx, P(3262, 0)[0])
        d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(255, 214, 96), outline=(40, 24, 16), width=3)
        text(cx, cy, str("①②③④⑤⑥⑦⑧⑨⑩".index(no) + 1), F(18, True), (40, 24, 16), halo=0)
    text(MX, 62, "사막 설계도 — 제니스의 협곡", F(42, True), (255, 232, 196), "lm", 0)
    text(MX, 108, "위에서 본 그림. 북쪽이 위. 사용자 구상도의 벽과 길을 1px = 1.8 스터드로 옮김. 2026-12-25", F(21), (206, 192, 176), "lm", 0)

    x, y = PANEL - 40, MY
    nx, ny = x + 690, 80
    d.polygon([(nx, ny - 48), (nx - 18, ny + 22), (nx, ny + 8), (nx + 18, ny + 22)], fill=(255, 232, 196))
    text(nx, ny + 44, "북 (-z)", F(19, True), halo=0)

    def head(s):
        nonlocal y
        y += 12
        text(x, y, s, F(27, True), (255, 206, 140), "lm", 0)
        y += 37

    def line(s, sw=None, dy=32):
        nonlocal y
        if sw:
            sw(x, y)
        text(x + (54 if sw else 0), y, s, F(22), (234, 226, 214), "lm", 0)
        y += dy
    R = lambda c, o=None: (lambda a, b: d.rectangle([a, b - 11, a + 40, b + 11], fill=c, outline=o, width=2))  # noqa: E731
    d.line([x, y, x + 200 * S / K, y], fill=(255, 255, 255), width=5)
    text(x + 200 * S / K + 16, y, "200 스터드 (걸어서 12초)", F(20), anchor="lm", halo=0)
    y += 24
    head("벽")
    line("바깥 돌벽(구상도 보라) — 윗면 %d" % WALL, R(OUT_C))
    line("안쪽 돌벽(구상도 노랑) — 윗면 %d, 같은 높이" % WALL, R(IN_C))
    line("벽에서 튀어나온 바위 — 긴 길을 끊는다", R(JUT_C))
    line("머리 위 돌다리(자연 아치) 넷", R(JUT_C, (255, 236, 200)))
    line("사람 키 5. 벽은 길에서 126~166 솟는다")
    head("바닥 높이")
    for i, v in enumerate((4, 10, 18, 26, 34, 44)):
        d.rectangle([x + i * 84, y - 14, x + i * 84 + 80, y + 16], fill=hc(v), outline=(30, 20, 14))
        text(x + i * 84 + 40, y + 1, str(v), F(19, True), (40, 24, 16), halo=0)
    y += 38
    line("휴식처가 가장 높고 유적이 가장 낮다")
    head("표시")
    line("길(폭 12~16)", R((250, 240, 214)))
    line("싸움터 보통 다섯", R((120, 92, 40), (232, 168, 40)))
    line("싸움터 정예 셋", R((110, 50, 40), (214, 62, 44)))
    line("새 건물(문·1층은 쓰는 곳)", R((92, 146, 186), (24, 18, 16)))
    line("벽을 파서 만든 굴집 여덟", lambda a, b: d.ellipse([a + 11, b - 9, a + 29, b + 9], fill=(60, 40, 32), outline=(255, 226, 170), width=2))
    line("지하 방(점선, 빨강 = 보스룸)", R(None, cyan))
    head("길 끝마다 보이는 것")
    for no, _, _, s in VISTAS:
        line("%d  %s" % ("①②③④⑤⑥⑦⑧⑨⑩".index(no) + 1, s))
    head("동선")
    for n, pts in ROUTES:
        line("%s" % n, dy=28)
        line("    %d 스터드 · 걷기 %d초 · 달리기 %d초" % (length(pts), length(pts) / WALK, length(pts) / RUN))
    head("지하 던전")
    for no, n, b, lo, hi in ROOMS:
        line("%s  %s — 바닥 %d, %d×%d, 천장 높이 %d" % (no, n, lo, (b[1] - b[0]) * K, (b[3] - b[2]) * K, hi - lo))

    # ------------------------------------------------ 펼친 단면도: 휴식처에서 보스룸까지 걷는 순서대로 편다
    top = MY + mh + 60
    d.rectangle([0, top - 20, W, H], fill=(17, 14, 14))
    text(MX, top + 14, "펼친 단면도 — 휴식처에서 유적까지 걷는 순서대로 왼쪽에서 오른쪽으로 편 그림. 가로보다 세로를 2배 늘림", F(26, True), (255, 232, 196), "lm", 0)
    route = []
    for _, pts in ROUTES:
        for p in steps([(a, b, 0) for a, b in pts], 20):
            q = px[((px[:, 0] - p[0]) ** 2 + (px[:, 1] - p[1]) ** 2).argmin()][2]
            v = 10 if p[0] < 2180 and p[1] > -650 else q
            if not route or math.dist(route[-1][:2], p[:2]) > 1:
                route.append((p[0], p[1], v))
    L = length(route) + 420
    SX = (W - MX * 2 - 60) / L
    SV = SX / K * 2
    base = top + 90 + WALL * SV
    Q = lambda s, v: (MX + 60 + s * SX, base - v * SV)  # noqa: E731
    acc, prof = 0.0, []
    for i, p in enumerate(route):
        acc += math.dist(route[i - 1][:2], p[:2]) if i else 0
        prof.append((acc, p[2], p[0], p[1]))
    end = prof[-1][0]
    d.rectangle([Q(0, WALL), Q(end, 0)], fill=(150, 86, 58))
    for b0, b1 in ((20, 34), (56, 62), (84, 100), (122, 130), (146, 154)):  # 지층 띠
        d.rectangle([Q(0, b1), Q(end, b0)], fill=(172, 102, 68))
    d.polygon([Q(0, -215)] + [Q(s, v) for s, v, *_ in prof] + [Q(L, 4), Q(L, -215)], fill=(98, 72, 56))
    d.line([Q(s, v) for s, v, *_ in prof], fill=(250, 226, 170), width=6)
    d.rectangle([Q(0, SEA), Q(L, -36)], fill=(60, 90, 104, 110))
    text(*Q(30, -20), "바다 층(-3.5 ~ -36): 방을 두지 않는다", F(19, True), (190, 220, 232), "lm", 2)
    for name, (tx, tz), hh in (("순례자의 휴식처 44", (1950, -1290), 22), ("뒷길", (2075, -892), 22), ("네거리", (2485, -745), 22), ("하늘다리 밑", (2510, -465), 22), ("마을과 오아시스 10", (2130, -290), 22),
                               ("남쪽 길", (2700, -155), 22), ("좁은 길", (2820, -400), 22), ("입장 샛길", (3245, -590), 22), ("앞마당 4", (3080, -455), 22)):
        s = min(prof, key=lambda q: math.dist(q[2:], (tx, tz)))
        a, b = Q(s[0], s[1])
        d.line([a, b, a, b - 34], fill=(255, 236, 200), width=2)
        text(max(a, MX + 150), b - 48, name, F(20, True), (255, 240, 214), halo=3)
    for v in (WALL, 44, 4, -80, -190):
        a = Q(0, v)
        text(a[0] - 10, a[1], str(v), F(18), (226, 214, 200), "rm", 0)
    text(*Q(end * 0.5, WALL + 9), "벽 윗면은 어디서나 %d" % WALL, F(21, True), (255, 220, 180))
    # 유적 지하(앞마당 너머 420 스터드 자리에 실제 크기로)
    ex = end + 20
    d.polygon([Q(ex, 4), Q(ex, 64), Q(ex + 130, 64), Q(ex + 130, 4)], fill=(196, 70, 58), outline=(30, 20, 16))
    text(*Q(ex + 65, 76), "제니스 신전", F(21, True), (255, 226, 214))
    dark, rim = (34, 24, 24), (90, 200, 214)
    d.line([Q(ex + 60, 4), Q(ex + 60, -80)], fill=rim, width=20)
    d.line([Q(ex + 60, 4), Q(ex + 60, -80)], fill=dark, width=14)
    d.rectangle([Q(ex - 40, -44), Q(ex + 320, -80)], fill=dark, outline=rim, width=3)
    text(*Q(ex + 140, -62), "가·나·다·라 방\n바닥 -80", F(18, True), (222, 246, 250), halo=2)
    d.line([Q(ex + 300, -78), Q(ex + 300, -150)], fill=rim, width=20)
    d.line([Q(ex + 300, -76), Q(ex + 300, -152)], fill=dark, width=14)
    d.rectangle([Q(ex + 60, -104), Q(ex + 320, -190)], fill=dark, outline=(214, 62, 80), width=4)
    text(*Q(ex + 180, -147), "마 알현실(보스룸)\n바닥 -190\n288×276", F(18, True), (255, 214, 214))
    im = im.crop((0, 0, W, int(base + 215 * SV + 30)))
    im.save(OUT)
    print(OUT, im.size)


if __name__ == "__main__":
    problems = check()
    if "check" not in sys.argv:
        overlay()
        draw()
    sys.exit(1 if problems else 0)
