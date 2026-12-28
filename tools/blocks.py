# -*- coding: utf-8 -*-
"""blocks.py — 평평한 지역(평원 · 숲 · 늪)을 두세 덩이로 갈라 높낮이를 준다(2026-12-28 사용자: "각 바이옴 자체도 대충 2~3블록 즈음으로 나눠서 높낮이를 주는 게 어떨까? …
평원이나 숲, 늪같이 평평한 지형은 여전히 심심해").

지역은 예전 표 그대로 짓고, 땅만 올린 높이로 다시 굽는다. 그 위에 놓인 것(집 · 나무 · 문 · 표지 · 물)은 밑땅이 올라간 만큼 같이 올린다.
덩이는 지역 가장자리 · 구덩이에서 40 물러선다: 이음 땅과 이은 길, 땅속 방은 그대로다. 덩이 사이는 벼랑(green_build.CLIFF)과 산자락(land_build.spur)."""
import math

import numpy as np

from mire_plan_draw import steps

# 덩이 = (x0, x1, z0, z1, 올릴 높이). 산자락 = (폭, 아래 길, 낮은 끝, 높은 끝, 위 길): 자리마다 (x, z, 다 올린 뒤의 높이). 길 = 바꿔 낄 길(없으면 뺀다)
TABLE = {
    "평원": dict(
        blocks=[(1116, 1356, 44, 300, 44), (1156, 1360, 700, 970, 44), (160, 362, 705, 912, 40)],
        trails=[(16, [(710, 76, 22), (776, 76, 22)], (776, 76, 22), (1100, 76, 90), [(1100, 76, 90), (1126, 76, 90)]),
                (16, [(1080, 340, 40), (1105, 340, 40)], (1105, 340, 40), (1343, 340, 90), [(1343, 340, 90), (1343, 290, 90)]),
                (16, [(1080, 460, 22), (1165, 462, 22)], (1080, 455, 22), (1080, 365, 40), [(1080, 365, 40), (1080, 340, 40)]),
                (14, [(1115, 640, 22), (1115, 664, 22)], (1115, 664, 22), (1115, 940, 80), [(1115, 940, 80), (1115, 952, 80), (1170, 952, 80)]),
                (12, [(392, 986, 23), (392, 950, 23)], (392, 950, 23), (392, 745, 66), [(392, 745, 66), (392, 730, 66), (350, 730, 66)])],
        drop=("활 언덕 서", "활 언덕 남", "북동 들 서", "남동 언덕 서", "남동 윗단", "휴식처 동", "서쪽 물가"),
        ups=[("남동 윗단 서", 1180, 1220, 800, 860, "E", 36, 52)],
        roads={"설원에서": [(710, 4), (710, 76)], "설원에서 위": (16, [(1126, 76), (1160, 80), (1160, 290), (1343, 290)]), "설원에서 끝": (16, [(1165, 462), (1175, 498)]),
               "사막에서": [(400, 996), (440, 930), (475, 880), (475, 850), (624, 850)], "휴식처 길": [(350, 730), (350, 830), (230, 830)],
               "남동 언덕 길": (12, [(1185, 508), (1185, 545), (1115, 600), (1115, 640)]), "남동 언덕 위": (12, [(1170, 945), (1180, 830), (1290, 830)])}),
    "숲": dict(
        blocks=[(160, 770, 200, 850, 66), (1940, 2750, 220, 664, 70), (2030, 2530, 1920, 2440, 46)],
        trails=[(16, [(480, 1262, 20), (480, 1242, 20)], (480, 1242, 20), (480, 862, 100), [(480, 862, 100), (480, 840, 100)]),
                (16, [(890, 655, 14), (815, 690, 14), (815, 674, 14)], (815, 674, 14), (815, 262, 100), [(815, 262, 100), (815, 245, 100), (750, 245, 100)]),
                (14, [(1440, 480, 14), (1468, 480, 14)], (1468, 480, 14), (1925, 480, 110), [(1925, 480, 110), (1960, 480, 110)]),
                (14, [(2640, 730, 14), (2640, 704, 14)], (2640, 704, 14), (2184, 704, 110), [(2184, 704, 110), (2170, 704, 110), (2170, 640, 110)]),
                (16, [(2640, 1840, 14), (2640, 1870, 14), (2620, 1870, 14)], (2620, 1870, 14), (2335, 1870, 74), [(2335, 1870, 74), (2320, 1870, 74), (2320, 1950, 74)]),
                (16, [(2790, 2220, 28), (2765, 2220, 28)], (2765, 2220, 28), (2545, 2220, 74), [(2545, 2220, 74), (2510, 2220, 74)])],
        drop=("북서 턱 남", "북서 턱 동", "하이우드 북", "북동 턱 서", "북동 턱 남", "가지 무덤 북"), ups=[("빈터 북", 2580, 2680, 860, 890, "N", 6, 14)],
        roads={"맥동 길": [(480, 1640), (480, 1262)], "맥동 길 끝": (16, [(890, 655), (1070, 560), (1070, 400), (1200, 360)]),
               "휴식처 길": [(480, 840), (490, 520), (545, 480), (545, 420), (400, 420)], "북서 위 길": (12, [(750, 245), (600, 245), (600, 420), (545, 420)]),
               "동쪽 포구 길": [(2160, 1660), (2300, 1760), (2620, 1790), (2640, 1840)], "포구 위 길": (16, [(2320, 1950), (2320, 2220), (2510, 2220)]), "포구 끝": (16, [(2790, 2220), (2846, 2220)]),
               "북동 고리 길": [(1070, 525), (1180, 525), (1310, 515), (1440, 480)], "북동 위 길": (12, [(1960, 480), (2170, 560), (2380, 630), (2620, 630)]), "북동 위 갈래": (12, [(2170, 560), (2170, 640)]),
               "북동 고리 끝": (12, [(2640, 730), (2620, 900), (2125, 1100), (2125, 1178)])}),
    "늪": dict(                                                                              # 옛 늪 좌표 그대로. 길 높이는 올리기 전 값
        blocks=[(2440, 3060, 1680, 2226, 38), (1700, 2036, 520, 716, 42), (1650, 1700, 566, 700, 42)],
        trails=[(16, [(2440, 1580, 8), (2470, 1630, 8), (2505, 1630, 8)], (2505, 1630, 8), (2690, 1630, 46), [(2690, 1630, 46), (2740, 1630, 46), (2740, 1700, 46)]),
                (14, [(3150, 1660, 8), (3095, 1730, 7), (3095, 1762, 7)], (3095, 1762, 7), (3095, 1948, 45), [(3095, 1948, 45), (3095, 1964, 45), (3040, 1964, 45)]),
                (14, [(2490, 2256, 6), (2530, 2256, 6)], (2530, 2256, 6), (2715, 2256, 45), [(2715, 2256, 45), (2740, 2256, 45), (2740, 2200, 45)]),
                (14, [(2230, 1966, 9), (2250, 1966, 9)], (2250, 1966, 9), (2432, 1966, 46), [(2432, 1966, 46), (2460, 1964, 46)]),
                (14, [(2230, 610, 24), (2200, 610, 24)], (2200, 610, 24), (2046, 610, 58), [(2046, 610, 58), (2010, 610, 58)])],
        drop=(), ups=[],
        roads={"큰길": [(2140, 1240, 6), (2230, 1400, 7), (2360, 1540, 9), (2440, 1580, 8)], "큰길 끝": (16, [(2740, 1700, 8), (2740, 1780, 8)]),
               "마녀 동쪽 길": [(2740, 1220, 12), (2900, 1200, 9), (3000, 1230, 10), (3060, 1290, 14), (3150, 1400, 14), (3160, 1560, 14), (3150, 1660, 8), (3165, 1800, 7), (3165, 2000, 7), (3150, 2140, 7), (3120, 2230, 7)],
               "마을 동쪽 끝": (14, [(3040, 1964, 7), (3000, 1960, 8)]), "사냥길": [(2230, 1966, 9), (2140, 1960, 9), (2040, 1900, 6), (1980, 1900, 2)], "마을 서쪽 끝": (14, [(2460, 1964, 8), (2480, 1960, 8)]),
               "남쪽 둑길": [(2740, 2292, 6), (2740, 2470, 6)], "논둑길": [(2490, 2256, 6), (2300, 2260, 6), (2240, 2180, 8), (2220, 2060, 9)],
               "동쪽 논둑길": [(3120, 2230, 7), (2920, 2254, 6), (2800, 2284, 6), (2740, 2292, 6)], "마른 등 길": (14, [(2010, 610, 16), (1850, 610, 16)])}),
}

TREES = ("Oak_", "Birch_", "Pine_", "Giant_", "Y_Cyp_", "Y_Man_")


def replan(name, D):
    """배치표의 길과 오름을 덩이에 맞게 바꾼다(짓기 전에). D = green_plan 표"""
    T = TABLE.get(name)
    if T:
        D["ups"] = [u for u in D["ups"] if u[0] not in T["drop"]] + T["ups"]
        D["roads"] = roads(name, D["roads"])


def roads(name, old):
    new = dict(TABLE[name]["roads"])
    out = [(n, w, new.pop(n) if n in new else p) for n, w, p in old]
    return out + [(n, *v) for n, v in new.items()]


def lift(name, g, X0, Z0, C, F, at=(0, 0), solid=()):
    """(땅, 높이, 종류, 길, 길 높이) 를 올린 판으로. solid = 산자락이 건드리면 안 되는 칸(물 · 터). → 새 판, 칸마다 올라간 높이, 산자락(월드)"""
    import mire_build as MB
    was = MB.C                                                                               # land_build 는 부르기만 해도 칸을 20 으로 바꾼다
    import land_build as LB
    MB.C = was
    T, (m, h, k, road, val) = TABLE[name], [np.array(v) for v in g]
    ox, oz = at
    core = m.copy()
    for _ in range(round(40 / C)):
        core &= np.logical_and.reduce([np.roll(core, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))])
    xs, zs = X0 + (np.arange(m.shape[0]) + .5) * C - ox, Z0 + (np.arange(m.shape[1]) + .5) * C - oz
    up = np.zeros(m.shape)
    for a, b, c, d, dh in T["blocks"]:
        up[np.ix_((xs > a) & (xs < b), (zs > c) & (zs < d))] = dh
    up *= core
    h1 = h + up
    fat = lambda v: v.repeat(F, 0).repeat(F, 1)                                              # noqa: E731
    val = val + fat(up)
    e, box = C / F, []
    rim = m.copy()                                                                           # 구덩이 · 바다 끝 20 안쪽은 산자락도 안 건드린다
    for _ in range(round(20 / C)):
        rim &= np.logical_and.reduce([np.roll(rim, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))])
    free = rim & ~solid if len(solid) else rim
    lane = road.reshape(m.shape[0], F, m.shape[1], F).any((1, 3))                            # 아래로 지나는 길과 그 옆 10 은 산자락 자락이 덮지 않는다
    lane |= np.logical_or.reduce([np.roll(lane, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))])
    trails = [(w, a, b) for w, _, a, b, _ in T["trails"]]
    gap = lambda v, a, b: np.maximum(np.maximum(min(a, b) - v, v - max(a, b)), 0)            # noqa: E731
    owner = np.argmin([np.maximum(gap(xs, a[0], b[0])[:, None], gap(zs, a[1], b[1])[None, :]) for _, a, b in trails], 0)

    def cells(p, q, r, s, step):                                                             # 네모 안 칸
        i, j = X0 - ox, Z0 - oz
        return slice(max(0, round((p - i) / step)), max(0, round((q - i) / step))), slice(max(0, round((r - j) / step)), max(0, round((s - j) / step)))
    for n, (w, a, b) in enumerate(trails):
        LB.spur(xs, zs, h1, a, b, w, free, n, (owner == n) & ~lane, C)
    for w, lo, a, b, hi in T["trails"]:
        for pts in (lo, hi):
            for x, z, y in steps(pts, 3):
                for q, v, t in ((cells(x - w / 2, x + w / 2, z - w / 2, z + w / 2, e), val, True), (cells(x - w / 2 - C, x + w / 2 + C, z - w / 2 - C, z + w / 2 + C, C), h1, False)):
                    v[q] = y
                    if t:
                        road[q] = True
    for n, (w, a, b) in enumerate(trails):                                                   # 비탈 가운데는 산자락이 마지막 말을 한다
        r = w / 2 + 6
        c = (min(a[0], b[0]), max(a[0], b[0]), a[1] - r, a[1] + r) if a[1] == b[1] else (a[0] - r, a[0] + r, min(a[1], b[1]), max(a[1], b[1]))
        q, keep = cells(*c, C), np.zeros_like(m)
        keep[q] = True
        new = h1.copy()
        LB.spur(xs, zs, new, a, b, w, free & keep, n, keep, C)
        h1[q] = new[q]
        c2 = [v for v in c]                                                                  # 들머리 10 도 길 판을 비운다: 길 위에는 돌을 안 놓아서 첫 단이 턱으로 남는다
        c2[(0 if a[0] < b[0] else 1) if a[1] == b[1] else (2 if a[1] < b[1] else 3)] += -10 if (a[0] < b[0] or a[1] < b[1]) else 10
        road[cells(*c2, e)] = False
        box.append((c[0] + ox, c[1] + ox, c[2] + oz, c[3] + oz))
    road &= fat(m)
    return (m, h1, k, road, val), np.where(m, h1 - h, 0), [(w, (a[0] + ox, a[1] + oz, a[2]), (b[0] + ox, b[1] + oz, b[2])) for w, a, b in trails], box


def carry(P, first, S0, S1, dcell, X0, Z0, C, box, spots, views, doors, floor=-12, still=("도성",), lanes=()):
    """땅이 아닌 것을 밑땅이 올라간 만큼 올린다. P.rows[first:] 부터. → 살펴볼 것"""
    def step(x, z):
        i, j = int((x - X0) // C), int((z - Z0) // C)
        return float(dcell[i, j]) if 0 <= i < dcell.shape[0] and 0 <= j < dcell.shape[1] else 0.0

    def soft(x, z):
        a, b = S0.at(x, z), S1.at(x, z)
        return b - a if a is not None and b is not None and abs(b - a - step(x, z)) < 6 else step(x, z)
    bad, lost, split = [], {}, {}
    on = lambda x, z, r=0: any(b[0] - r < x < b[1] + r and b[2] - r < z < b[3] + r for b in box)      # noqa: E731

    def path(x, z):
        """길 위인가(손으로 심은 나무가 새 길을 막지 않게)"""
        for _, w, pts in lanes:
            for a, b in zip(pts, pts[1:]):
                l = max(1e-6, (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
                t = min(1, max(0, ((x - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / l))
                if math.hypot(a[0] + t * (b[0] - a[0]) - x, a[1] + t * (b[1] - a[1]) - z) < w / 2 + 5:
                    return True
        return False
    rows = []
    for r in P.rows[first:]:
        (x, y, z), s = r[6][:3], r[5]
        if y > floor and r[0].split("/")[0] not in still:
            d = step(x, z)
            c = {round(step(x + i * s[0] / 2 * .9, z + j * s[2] / 2 * .9) / 5) for i in (-1, 1) for j in (-1, 1)}
            if len(c) > 1 and max(s[0], s[2]) < 200:
                split[r[0] + " " + r[1]] = split.get(r[0] + " " + r[1], 0) + 1
            if on(x, z) and r[0].split("/")[0] not in ("바위",):
                lost[r[1]] = lost.get(r[1], 0) + 1
                continue
            r[6][1] = round(y + d, 3)
            low = min(step(x + i * s[0] / 2 * .9, z + j * s[2] / 2 * .9) for i in (-1, 1) for j in (-1, 1))
            if low < d - 1 and "바위" in r[1] and not r[1].endswith(("풀", "이끼")):        # 벼랑에 걸친 바위는 밑동을 아랫땅까지
                r[5][1], r[6][1] = round(s[1] + d - low, 3), round(y + d - (d - low) / 2, 3)
        rows.append(r)
    P.rows[first:] = rows
    kits = []
    for q in P.kits:
        x, y, z = q[2:5]
        if y > floor:
            near = [step(x + i, z + j) for i in (-9, 0, 9) for j in (-9, 0, 9)]
            if on(x, z, 5) or q[1].startswith(TREES) and path(x, z) or max(near) - min(near) > 9:                                     # 산자락 길 위 · 벼랑 끝에 걸친 것은 뺀다
                lost[q[1]] = lost.get(q[1], 0) + 1
                continue
            q[3] = round(y + soft(x, z), 3)
        kits.append(q)
    P.kits[:] = kits
    for q in doors:
        if q[2] > floor:
            d = step(q[1], q[3])
            q[2], q[8][1] = round(q[2] + d, 3), round(q[8][1] + d, 3)
            if abs(step(q[8][0], q[8][2]) - d) > .1:
                bad.append("덩이 경계에 걸친 집 %s" % q[0])
    for q in spots:
        if q["at"][1] > floor:
            q["at"][1] = round(q["at"][1] + soft(q["at"][0], q["at"][2]), 2)
    for i, v in enumerate(views):
        v = list(v)
        if v[3] is not None and v[3] > floor:
            v[3] += step(v[1], v[2])
            if isinstance(v[6], (int, float)):
                v[6] += step(v[4], v[5])
        views[i] = v
    print("덩이: 뺀 것", lost, "· 경계에 걸친 부품", split)
    return bad


# 걸어 볼 길(walk_play): 숫자 = 산자락 번호(1부터, 빼기면 거꾸로), 점 = 배치표 자리(첫 점만 높이까지)
WALK = {
    "평원": [("언덕 한 바퀴", [(710, 8, 24), 1, (1160, 80), (1160, 290), -2, -3, (1175, 498)]), ("남동 언덕", [(1185, 510, 24), (1185, 545), (1115, 600), 4, (1180, 830), (1290, 830)]),
             ("휴식처 언덕", [(440, 930, 24), (400, 990), 5, (350, 830), (230, 830)])],
    "숲": [("솔르헨 비탈", [(1500, 2140, 17), (1550, 2300), (1550, 2440)]), ("북서 고원", [(480, 1640, 24), 1, (490, 520), (545, 480), (545, 420), (600, 420), (600, 245), -2, (1070, 560), (1070, 400), (1200, 360)]),
           ("북동 고원", [(1070, 525, 30), (1180, 525), (1310, 515), 3, (2170, 560), (2380, 630), (2170, 560), -4, (2620, 900), (2125, 1100), (2125, 1178)]),
           ("남동 고원", [(2160, 1660, 17), (2300, 1760), (2620, 1790), 5, (2320, 2220), -6, (2846, 2220)])],
    "늪": [("큰길", [(2140, 1240, 9), (2230, 1400), (2360, 1540), 1, (2740, 1780)]), ("마을 동쪽", [(3160, 1560, 17), 2, (3000, 1960)]), ("마을 서쪽", [(2140, 1960, 12), 4, (2480, 1960)]),
           ("마을 남쪽", [(2240, 2180, 11), (2300, 2260), 3]), ("마른 등", [(2280, 610, 30), 5, (1850, 610)])],
}


def routes(name):
    full = lambda q: [(x, z, y + 1) for x, z, y in q[1]] + [(*q[2][:2], None)] + [(x, z, y + 1) for x, z, y in (q[3], *q[4])]      # noqa: E731
    out = []
    for n, pts in WALK[name]:
        way = []
        for p in pts:
            way += [(*p, None)[:3]] if isinstance(p, tuple) else full(TABLE[name]["trails"][abs(p) - 1])[::1 if p > 0 else -1]
        out.append((n, way))
    return out


def ease(P, name, at, most=1.7):
    """걸어 볼 길을 1 칸씩 재며 most 넘는 턱 앞에 넓은 디딤돌을 덧댄다(오르는 쪽 · 내려올 때도 같은 돌). → 덧댄 수"""
    ox, oz = at
    n = 0
    for sweep in range(5):
        grid, new = {}, n
        for r in P.rows:
            s, c = r[5], r[6]
            if r[8] and c[1] + s[1] / 2 > -12 and max(s[0], s[2]) < 3000:
                b = (c[0] - s[0] / 2, c[0] + s[0] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2)
                for i in range(int(b[0] // 20), int(b[1] // 20) + 1):
                    for j in range(int(b[2] // 20), int(b[3] // 20) + 1):
                        grid.setdefault((i, j), []).append(b)
        for _, p in [w for w in routes(name)] + [(k, v[::-1]) for k, v in routes(name)]:
            for lane in (0, -4.5, 4.5):
                y = None
                for (a, b, u), (c, d, v) in zip(p, p[1:]):
                    l = max(1, int(math.dist((a, b), (c, d))))
                    ew = abs(c - a) > abs(d - b)
                    way = 1 if (c > a if ew else d > b) else -1
                    for t in range(l):
                        x, z = ox + a + (c - a) * t / l + (0 if ew else lane), oz + b + (d - b) * t / l + (lane if ew else 0)
                        got = [q[5] for q in grid.get((int(x // 20), int(z // 20)), ()) if q[0] - .5 < x < q[1] + .5 and q[2] - .5 < z < q[3] + .5 and (y is None or q[4] < y + 4.5) and (y is None or q[5] < y + 9)]
                        if not got:
                            continue
                        h = max(got) if y is not None or u is None else min(got, key=lambda q: abs(q - (u or 0)))
                        if y is not None and h - y > most:
                            k = math.ceil((h - y) / 1.35)
                            for i in range(1, k):
                                n += 1
                                deep, wide = (k - i) * 2.7 + n * 7 % 5 * .15, (6.5, 8, 7.2, 9, 5.8)[n % 5]
                                f, g = (x if ew else z) - way * deep, (x if ew else z) + way * .4
                                m = (z if ew else x) + (n * 3 % 5 - 2) * .4
                                q = (*sorted((f, g)), m - wide, m + wide) if ew else (m - wide, m + wide, *sorted((f, g)))
                                top = y + (h - y) * i / k + n * 7 % 11 * .013
                                P.box("층 돌", q[0], q[1], y - 1.2, top, q[2], q[3], ("rk0", "rk1", "rk2", "rk3")[n % 4], "Slate")
                                b_ = (*q, y - 1.2, top)
                                for e in range(int(q[0] // 20), int(q[1] // 20) + 1):
                                    for w in range(int(q[2] // 20), int(q[3] // 20) + 1):
                                        grid.setdefault((e, w), []).append(b_)
                        y = h
        if n == new:
            break
    return n


if __name__ == "__main__":                                                                   # 표 점검: 산자락은 곧고 비탈 .22 이하
    for n, T in TABLE.items():
        for w, lo, a, b, hi in T["trails"]:
            assert a[0] == b[0] or a[1] == b[1], (n, a, b)
            s = abs(b[2] - a[2]) / math.dist(a[:2], b[:2])
            assert s <= .222, (n, a, b, s)
            assert b[2] > a[2] and hi[0][2] == b[2] and lo[-1][2] == a[2], (n, a, b)
    print("덩이 표 좋음")
