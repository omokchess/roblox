# -*- coding: utf-8 -*-
"""mine_town.py — 광산 1F 주거 동굴: 동굴 벽 바위 · 남긴 돌기둥 넷 · 길바닥 · 낮등 · 등 기둥 · 기능 건물 여섯 (2026-12-27). mine_build.py 가 부른다: build(P, D).

집 = 밑은 막돌, 위는 굵은 나무틀과 널. 동굴 속이라 비가 없어 지붕이 납작하고, 지붕 앞쪽에 하는 일을 알리는 큰 표지 하나를 세운다(models/mine_kit.py V_Mark_*).
집 안 좌표 = 앞이 -z, 원점은 바닥(y 8). 문은 geo_shops.doorway(닫힌 문 + 상호작용 → 안은 1인칭). 자리와 크기 = mine_plan_draw.BUILD."""
import math

import canyon_town as T
import geo_build as B
import geo_shops as SH
import mine_plan_draw as M
from geo_props import FIRE, street
from mire_town import furn

W0, WD, SA = "Wood", "WoodPlanks", "Sandstone"
FLOOR, TOP = 8, 92
# ---------------------------------------------------------------- 동굴: 벽에 기대선 바위 (벽, 처음, 끝, [(내민 깊이, 윗높이, 앞 물림, 뒤 물림)])
CAVE = (44, 484, 60, 404)
ROCKS = [
    ("N", 72, 136, [(16, 40, 0, 0), (9, 64, 10, 14)]), ("N", 136, 208, [(23, 30, 0, 0), (14, 52, 8, 16), (7, 80, 20, 26)]), ("N", 208, 276, [(26, 27, 0, 0), (15, 48, 12, 8)]), ("N", 276, 358, [(25, 35, 0, 0), (12, 58, 10, 22), (6, 86, 24, 30)]),
    ("N", 358, 414, [(17, 44, 0, 0), (8, 70, 10, 12)]), ("N", 414, 486, [(36, 24, 0, 0), (20, 54, 10, 0), (9, 82, 22, 0)]),
    ("E", 96, 152, [(20, 40, 0, 0), (10, 66, 8, 12)]), ("E", 152, 196, [(12, 31, 0, 0), (6, 76, 8, 10)]), ("E", 196, 254, [(20.4, 36, 0, 0), (11, 62, 10, 16)]), ("E", 254, 300, [(14, 50, 0, 0), (7, 82, 10, 8)]), ("E", 342, 406, [(26, 36, 0, 0), (16, 62, 10, 0), (8, 86, 20, 0)]),
    ("S", 62, 88, [(11, 34, 0, 0), (6, 58, 6, 4)]), ("S", 124, 208, [(22, 38, 0, 0), (12, 66, 14, 18), (6, 84, 28, 30)]), ("S", 208, 260, [(14, 30, 0, 0), (7, 57, 8, 12)]), ("S", 300, 350, [(16, 45, 0, 0), (8, 73, 12, 8)]), ("S", 350, 428, [(28, 32, 0, 0), (18, 60, 12, 18), (9, 84, 24, 28)]), ("S", 428, 486, [(20, 48, 0, 0), (10, 71, 14, 0)]),
    ("W", 106, 150, [(18, 34, 0, 0), (10, 60, 10, 8)]), ("W", 150, 200, [(33, 28, 0, 0), (18, 51, 8, 10), (8, 79, 14, 18)]), ("W", 200, 252, [(34, 37, 0, 0), (16, 64, 12, 12)]), ("W", 252, 300, [(20, 46, 0, 0), (9, 72, 10, 14)]), ("W", 300, 360, [(26, 30, 0, 0), (14, 58, 8, 16), (7, 85, 18, 24)]),
]
# 천장에서 내려온 바위 (u0, u1, v0, v1, 아랫면). 벽 쪽은 낮고 가운데는 높다
ROOF = [
    (43, 130, 59, 78, 80), (150, 262, 59, 84, 83), (300, 392, 59, 80, 79), (410, 485, 59, 96, 84), (462, 485, 110, 190, 78), (468, 485, 210, 300, 82), (452, 485, 336, 405, 80), (330, 440, 380, 405, 83), (200, 296, 386, 405, 78), (120, 190, 376, 405, 84),
    (43, 66, 100, 176, 79), (43, 76, 196, 300, 84), (43, 62, 316, 366, 80), (96, 168, 100, 142, 87), (232, 330, 92, 136, 88), (396, 446, 142, 208, 87), (90, 150, 268, 340, 87.5), (300, 332, 300, 352, 88), (400, 452, 270, 330, 88.4), (216, 262, 318, 368, 87.2),
]
# 남긴 돌기둥 넷: 자리마다 토막 (가로 반폭 왼·오른, 세로 반폭 북·남, 밑, 위)
PILLARS = {
    (198, 168): [(18, 18, 18, 18, 8, 13), (17, 14, 15, 18, 13, 34), (13, 16, 16, 13, 34, 57), (16, 13, 14, 17, 57, 75), (22, 19, 20, 24, 75, 92)],
    (362, 168): [(18, 17, 18, 18, 8, 15), (14, 17, 18, 14, 15, 41), (17, 13, 13, 16, 41, 62), (14, 18, 17, 14, 62, 77), (20, 25, 22, 19, 77, 92)],
    (198, 280): [(18, 18, 17, 18, 8, 12), (15, 18, 18, 15, 12, 29), (18, 14, 14, 17, 29, 53), (14, 16, 17, 14, 53, 72), (24, 20, 19, 22, 72, 92)],
    (362, 280): [(17, 18, 18, 18, 8, 14), (18, 14, 15, 17, 14, 37), (14, 17, 17, 14, 37, 60), (17, 14, 14, 18, 60, 78), (21, 23, 24, 20, 78, 92)],
}
# 바닥 판: 줄마다 (v0, v1, [가로 끊는 자리], [높이], [빛깔]). 가운데 줄은 쇠살을 비켜 간다
SLABS = [
    (60, 104, (62, 118, 190, 262, 300, 372, 430, 484), (.1, .25, .05, .3, .15, .2, .1), "02131421"), (104, 150, (44, 96, 150, 222, 290, 344, 412, 484), (.2, .1, .3, .15, .05, .25, .15), "31204213"), (150, 196, (44, 124, 182, 256, 304, 380, 484), (.05, .3, .12, .22, .1, .28), "1240312"),
    (196, 244, (44, 108, 176, 256), (.25, .1, .2), "0312"), (196, 244, (304, 366, 424, 484), (.15, .3, .1), "2140"), (244, 296, (44, 88, 160, 232, 304, 372, 440, 484), (.12, .28, .06, .2, .3, .1, .18), "1302421"), (296, 344, (44, 126, 194, 250, 330, 396, 484), (.3, .08, .24, .14, .2, .05), "2041320"),
    (344, 404, (44, 92, 140, 212, 290, 352, 420, 484), (.06, .2, .3, .1, .26, .14, .22), "3120413"),
]
TONE = ("du1", "mr1", "du3", "mr3", "du0")
# 등 기둥 (u, v, 돌림): 팔이 길 쪽을 본다
LAMPS = [(88, 392, 180), (122, 330, 0), (160, 296, -90), (232, 268, 0), (326, 262, 180), (236, 176, 0), (330, 180, 0), (404, 186, 90), (400, 262, 90), (158, 158, -90), (456, 334, 180), (312, 372, 90), (98, 84, 180), (404, 146, -90)]
# 바깥 살림 (틀, u, v, 돌림, 배율)
YARD = [("S_Crate_Stack", 470, 152, 20, 1), ("S_Crate", 460, 160, -12, 1), ("S_Barrel", 412, 100, 0, 1), ("S_Barrel", 409, 104, 0, 1.1), ("S_Bench", 232, 252, 180, 1), ("S_Bench", 328, 252, 180, 1), ("S_Bench", 232, 188, 0, 1), ("S_Bench", 328, 188, 0, 1), ("S_Bench", 146, 262, 90, 1),
        ("D_Coal_Heap", 206, 122, 0, 1.2), ("S_Woodpile", 290, 336, 90, 1), ("S_Barrel", 214, 334, 0, 1), ("S_Crate_Stack", 86, 262, 90, 1), ("D_Load_Heap", 84, 188, -90, 1)]
# 채움 빛 (u, v, 높이, 세기): 낮등 하나로는 닿지 않는 데(로블록스 빛은 60 까지)
FILL = [(280, 220, 52, 1.7), (280, 220, 30, 1.0), (110, 130, 44, .9), (110, 300, 44, .9), (200, 224, 44, 1.0), (360, 224, 44, 1.0), (270, 140, 44, .9), (270, 312, 44, .9), (450, 160, 44, .9), (430, 300, 44, .9), (160, 370, 40, .8), (370, 360, 40, .8), (330, 90, 48, .7), (180, 90, 48, .7)]
WARM = (255, 204, 140)


def feet():
    """걷는 길이 비켜 갈 바닥 자리: 벽 바위 밑동"""
    a0, a1, b0, b1 = CAVE
    return [{"N": (p, q, b0, b0 + t[0][0]), "S": (p, q, b1 - t[0][0], b1), "W": (a0, a0 + t[0][0], p, q), "E": (a1 - t[0][0], a1, p, q)}[s] for s, p, q, t in ROCKS] + [(u - 1, u + 1, v - 1, v + 1) for u, v, _ in LAMPS] + [(u - 4, u + 4, v - 4, v + 4) for n, u, v, *_ in YARD]


def cave(P, D):
    """동굴 껍데기"""
    a0, a1, b0, b1 = CAVE
    P.group = "동굴 바위"
    for side, p, q, steps in ROCKS:
        y = FLOOR - .5
        for i, (d, top, i0, i1) in enumerate(steps):
            s, e = p + i0, q - i1
            f = {"N": (s, e, b0 - 1, b0 + d), "S": (s, e, b1 - d, b1 + 1), "W": (a0 - 1, a0 + d, s, e), "E": (a1 - d, a1 + 1, s, e)}[side]
            f = (max(f[0], a0 - 1), min(f[1], a1 + 1), max(f[2], b0 - 1), min(f[3], b1 + 1))
            for lo, hi, c, m in bands(y, top):
                D.put(P, "바위", f[0], f[1], lo, hi, f[2], f[3], c, m)
            y = top
    P.group = "천장 바위"
    for i, (u0, u1, v0, v1, y) in enumerate(ROOF):
        D.put(P, "바위", u0, u1, y, TOP + .6, v0, v1, ("mr1", "mr3", "mr0")[i % 3])
    P.group = "돌기둥"
    for (u, v), blocks in PILLARS.items():
        for l, r, n, s, lo, hi in blocks:
            for y0, y1, c, m in bands(lo - (.4 if lo == 8 else 0), hi + (.4 if hi == TOP else 0)):
                D.put(P, "돌기둥", u - l, u + r, y0, y1, v - n, v + s, c, m)
    P.group = "바닥"
    for v0, v1, us, hs, tone in SLABS:
        for i, (a, b) in enumerate(zip(us, us[1:])):
            D.put(P, "바닥 판", a + .15, b - .15, FLOOR - .8, FLOOR + hs[i], v0 + .15, v1 - .15, TONE[int(tone[i])], "Limestone" if int(tone[i]) % 2 == 0 else SA)
    g = M.GRATE
    for q in ((g[0] - 3, g[1] + 3, g[2] - 3, g[2]), (g[0] - 3, g[1] + 3, g[3], g[3] + 3), (g[0] - 3, g[0], g[2], g[3]), (g[1], g[1] + 3, g[2], g[3])):   # 쇠살 둘레의 돌 테
        D.put(P, "쇠살 테", q[0], q[1], FLOOR - 1.6, FLOOR + .4, q[2], q[3], "kaoD", "Limestone")


def bands(lo, hi):
    """1F 켜 색: 바깥 산과 같은 높이에 같은 띠"""
    out = [(8, 28, "mr3", SA), (28, 35, "ochJ", SA), (35, 68, "mr0", SA), (68, 80, "ochI", "Limestone"), (80, 85, "ochJ", SA), (85, 120, "mr1", SA)]
    r = []
    for a, b, c, m in out:
        a, b = max(a if a > 8 else -99, lo), min(b, hi)
        if b - a > .05:
            r.append((a, b, c, m))
    return r


def glow(P, x, y, z, r, b, c=WARM):
    P.put("등빛", (.3, .3, .3), (x, y, z), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*c, r, b])


def lights(P, D):
    P.group = "등"
    P.kit("V_Daylamp", D.W(280), TOP, D.Z(220))
    D.put(P, "낮등 고리", 274, 286, TOP - .4, TOP + .5, 214, 226, "irD", "Metal", hit=False)
    for u, v, yaw in LAMPS:
        P.push(D.W(u), FLOOR, D.Z(v), yaw)
        P.kit("V_Lamp_Post", 0, 0, 0)
        P.box("막이", -1, 1, 0, 12, -1, 1, "ir", "SmoothPlastic", t=1.0)
        glow(P, 0, 7.4, -2.8, 30, 1.0)
        P.pop()
    for u, v, y, b in FILL:
        glow(P, D.W(u), y, D.Z(v), 60, b * 1.9)
    for f in (-26, -60):                                                                     # 쇠살 밑의 희미한 붉은 빛
        glow(P, D.W(280), f, D.Z(220), 50, .8, (236, 96, 60))
    P.group = "살림"
    import mine_floors
    F = mine_floors.Floor(P, D, "1F")
    for n, u, v, yaw, s in YARD:
        if n == "S_Bench":
            F.prop(n, u, v, yaw, s)                                                         # 널 의자
            continue
        street(P, n, D.W(u), FLOOR + .2, D.Z(v), yaw, s)


# ================================================================ 집
STONE = (5.2, 3.6, 6.4, 4.4, 7.2, 3.2, 5.8)
COURSE = (2.2, 1.7, 1.9, 2.4, 1.6, 2.0)
BOARD = (2.6, 3.4, 2.2, 3.0, 2.8)


def free(a, b, y0, y1, holes, edge=1.0):
    """[a, b] 에서 구멍(문·창)과 겹치는 데를 뺀 토막"""
    cut, x = [], a
    for c, w, lo, hi, _ in sorted(holes):
        if y0 < hi + .9 and y1 > lo - .5 and c + w / 2 + edge > a and c - w / 2 - edge < b:
            cut.append((c - w / 2 - edge, c + w / 2 + edge))
    out = []
    for p, q in cut:
        if p - x > .3:
            out.append((x, p))
        x = max(x, q)
    return out + ([(x, b)] if b - x > .3 else [])


def clad(P, half, dep, holes, H, stone, seed):
    """벽 겉: stone 높이까지 어긋나게 쌓은 막돌, 그 위는 세로 널과 굵은 띠장"""
    y, i = .3, 0
    while y < stone - .3:
        h = min(COURSE[(i + seed) % 6], stone - y)
        h = stone - y if stone - y - h < .8 else h
        x, k = -half - .4 - (i % 2) * 1.6, i * 3 + seed
        while x < half + .4:
            e = min(x + STONE[k % 7], half + .4)
            for a, b in free(max(x, -half - .4), e, y, y + h, holes):
                P.box("집_돌", a + .06, b - .06, y + .05, y + h - .05, -dep - .55 - (k * 5 % 4) * .14, -dep + .2, ("mr0", "mr2", "mr1", "kaoD", "mr2", "mr3")[(k * 7 + i) % 6], SA)
            x, k = e, k + 1
        y, i = y + h, i + 1
    if stone < H - 1:
        x, i = -half, seed
        while x < half - .3:
            e = min(x + BOARD[i % 5], half)
            for lo, hi in ((stone, H),):
                for a, b in free(x, e, stone + .1, lo + .2, [q for q in holes if q[2] <= stone < q[3]]):
                    ys = [stone] + [t for q in holes if a < q[0] + q[1] / 2 + 1 and b > q[0] - q[1] / 2 - 1 and q[2] <= stone < q[3] for t in (q[3] + 1.2,)]
                    P.box("집_널", a + .05, b - .05, max(ys), hi, -dep - .3 - (i % 3) * .08, -dep + .1, ("wf1", "wf2", "wf0", "wf1", "wf3")[i * 3 % 5], WD, hit=False)
                for q in holes:                                                              # 창 위쪽
                    a, b = max(x, q[0] - q[1] / 2 - 1), min(e, q[0] + q[1] / 2 + 1)
                    if b - a > .2 and q[2] <= stone < q[3]:
                        P.box("집_널", a + .05, b - .05, q[3] + 1.1, hi, -dep - .3 - (i % 3) * .08, -dep + .1, ("wf1", "wf2", "wf0", "wf1", "wf3")[i * 3 % 5], WD, hit=False)
            x, i = e, i + 1
        for a, b in free(-half, half, stone - .3, stone + .7, holes):
            P.box("집_띠장", a, b, stone - .3, stone + .7, -dep - .95, -dep + .1, "wdD", W0)


def planks(P, w, d, y, tones=("wf1", "wf2", "wf0", "wf1")):
    P.box("집_바닥", -w, w, y - .9, y - .06, -d, d, "wdD", WD)
    x, i = -w, 0
    while x < w - .05:
        e = min(w, x + BOARD[i % 5])
        c = -d + 2 * d * (.36, .61, .48, .7)[i % 4]
        for a, b, k in ((-d, c, 0), (c, d, 1)):
            P.box("바닥 널", x + .04, e - .04, y - .12, y - .012 * ((i + k) % 3), a + .04, b - .04, tones[(i * 3 + k) % 4], WD, hit=False)
        x, i = e, i + 1


def shell(P, label, kit, W, D, H, front, sides=((), ()), stone=6.4, beams=(), band=("wdD", "ochreD"), over=2.2, seed=0):
    """막돌과 나무틀 집. W·D = 반 폭·반 깊이. front·sides(왼, 오른) = 구멍 [(가운데, 폭, 아래, 위, 'door'|'win'|좌판 틀)]"""
    P.box("집_기단", -W - 1.4, W + 1.4, -1, .46, -D - 1.4, D + 1.4, "mr3", SA)
    planks(P, W - 2, D - 2, 1.1)
    room, n = (-W, W, 0, H, -D, D), len(P.rows)
    for yaw, half, dep, holes in ((0, W, D, front), (180, W, D, ()), (90, D - 2, W, sides[0]), (-90, D - 2, W, sides[1])):
        P.push(0, 0, 0, yaw)
        T.face(P, half, dep, holes, H, 2.0, "mrW", band, (W if yaw % 180 == 0 else D) - 2, kit, label, room)
        P.pop()
    P.rows[n:] = [r for r in P.rows[n:] if r[1] not in ("집_벽 밑", "집_디딤")]
    for r in P.rows[n:]:
        if r[3] == "Concrete":
            r[3] = "Limestone" if r[1] == "집_벽" else SA
        if r[1] == "집_창턱":
            r[4] = list(B.C["mr2"])
    for k, (yaw, half, dep, holes) in enumerate(((0, W, D, front), (180, W, D, ()), (90, D, W, sides[0]), (-90, D, W, sides[1]))):
        P.push(0, 0, 0, yaw)
        clad(P, half, dep, list(holes), H, stone, seed + k * 2)
        P.pop()
    for sx in (-1, 1):                                                                       # 귀: 밑은 큰 귓돌, 위는 통나무 기둥
        for sz in (-1, 1):
            y = .3
            for i, h in enumerate((2.6, 2.1, 2.4, 2.2, 2.5, 2.0, 2.6, 2.2, 2.4, 2.1)):
                if y >= stone - .2:
                    break
                e = min(stone + .2, y + h)
                w, d = ((2.0, 1.4), (1.5, 2.1))[i % 2]
                P.box("집_귓돌", *sorted((sx * (W + 1.1), sx * (W - w))), y, e, *sorted((sz * (D + 1.1), sz * (D - d))), ("mr2", "kaoD")[(i + (sx > 0)) % 2], SA)
                y = e
            if stone < H - 1:
                P.box("집_모서리", sx * W - 1.1, sx * W + 1.1, stone, H + .6, sz * D - 1.1, sz * D + 1.1, "wdD", W0)
    P.box("안_천장", -W + 1.9, W - 1.9, H - .9, H - .1, -D + 1.9, D - 1.9, "wd", WD)
    for x in beams:
        P.box("안_들보", x - .7, x + .7, H - 2.1, H - .8, -D + 2, D - 2, "wdD", W0, hit=False)
        P.box("집_들보 끝", x - .7, x + .7, H - .9, H + .5, -D - over - .9, -D, "wdD", W0, hit=False)          # 들보가 앞벽 밖까지 나온다
    P.box("집_도리", -W - 1, W + 1, H - .2, H + .9, -D - .9, D + .9, "wdD", W0)
    x, i = -W - over, 0
    while x < W + over - .05:                                                                # 지붕널
        e = min(W + over, x + BOARD[i % 5] + 1.2)
        P.box("집_지붕", x + .04, e - .04, H + .9, H + 1.7 - i % 3 * .07, -D - over + (0, .4, .15)[i % 3], D + over - (i * 5 % 4) * .2, ("wd", "wdD", "wdL", "wd")[i * 3 % 4], WD)
        x, i = e, i + 1
    for z in (-D - over + .5, D + over - .5):
        P.box("집_지붕 턱", -W - over, W + over, H + 1.6, H + 2.5, z - .5, z + .5, "wdD", W0)
    for x in (-W - over + .5, W + over - .5):
        P.box("집_지붕 턱", x - .5, x + .5, H + 1.6, H + 2.4, -D - over + 1, D + over - 1, "wdD", W0)
    for c, w, lo, hi, k in front:
        if k == "door":
            P.box("집_디딤", c - 7, c + 7, -.6, .44, -D - 6, -D - 1.4, "kaoD", SA)
            P.box("집_문 처마", c - 6.4, c + 6.4, hi + 2.0, hi + 2.6, -D - 4.4, -D, "wdL", WD)            # 문마다 작은 처마와 등 하나
            for s in (-1, 1):
                P.put("집_까치발", (.6, .6, 5.2), (c + s * 5.6, hi + .5, -D - 2.3), "wdD", W0, (-38, 0, 0), hit=False)
            P.kit("V_Lamp_Bracket", c + 7.6, hi, -D - .6, 0, .9)
            glow(P, c + 7.6, hi - 2.6, -D - 3, 22, 1.0)
    return H + 1.7


def upper(P, x0, x1, z0, z1, y0, y1, wins=(), sidewins=(), seed=3):
    """윗덩이: 나무틀과 널. wins = 앞벽 창 가운데 x, sidewins = [(-1|1, z)]"""
    P.box("윗집", x0, x1, y0, y1, z0, z1, "wd", WD)
    for x in (x0, x1):
        for z in (z0, z1):
            P.box("윗집 기둥", x - .9, x + .9, y0, y1 + .5, z - .9, z + .9, "wdD", W0)
    for y in (y0, y1 - 1.1):
        P.box("윗집 띠", x0 - .5, x1 + .5, y, y + 1.1, z0 - .5, z1 + .5, "wdD", W0)
    P.box("윗집 지붕", x0 - 1.8, x1 + 1.8, y1, y1 + .9, z0 - 1.8, z1 + 1.8, "wdL", WD)
    P.box("윗집 지붕 턱", x0 - 1.4, x1 + 1.4, y1 + .9, y1 + 1.7, z0 - 1.4, z1 + 1.4, "wdD", W0)
    P.push((x0 + x1) / 2, 0, (z0 + z1) / 2)
    for yaw, half, dep, off in ((0, (x1 - x0) / 2, (z1 - z0) / 2, wins), (90, (z1 - z0) / 2, (x1 - x0) / 2, [z for s, z in sidewins if s < 0]), (-90, (z1 - z0) / 2, (x1 - x0) / 2, [z for s, z in sidewins if s > 0]), (180, (x1 - x0) / 2, (z1 - z0) / 2, ())):
        P.push(0, 0, 0, yaw)
        x, i = -half + .9, seed
        while x < half - 1.2:
            e = min(x + BOARD[i % 5], half - .9)
            P.box("윗집 널", x + .05, e - .05, y0 + 1, y1 - 1, -dep - .22 - (i % 3) * .08, -dep + .1, ("wf1", "wf2", "wf0", "wf2")[i * 3 % 4], WD, hit=False)
            x, i = e, i + 1
        for c in off:
            P.box("윗창", c - 2.6, c + 2.6, y0 + 3, y0 + 8.2, -dep - .5, -dep, "winL", "Neon", hit=False)
            for a in (-2.9, -.2, 2.5):
                P.box("윗창 살", c + a, c + a + .4, y0 + 2.6, y0 + 8.6, -dep - .72, -dep, "wdD", W0, hit=False)
            for y in (2.5, 5.4, 8.2):
                P.box("윗창 살", c - 3.1, c + 3.1, y0 + y, y0 + y + .45, -dep - .8, -dep, "wdD", W0, hit=False)
        P.pop()
    P.pop()
    return y1 + .9


def mark(P, name, x, y, z, yaw=0, s=1.5, at=None):
    """큰 표지와 그것을 비추는 등"""
    P.kit("V_Mark_" + name, x, y, z, yaw, s)
    P.box("막이", x - 3 * s, x + 3 * s, y, y + 7 * s, z - 1.6 * s, z + 1.6 * s, "ir", "SmoothPlastic", t=1.0)
    glow(P, *(at or (x, y + 5 * s, z - 6 * s)), 34, 2.4)


def lamps(P, H, *at):
    for x, z in at:
        P.kit("V_Lamp_Hang", x, H - .85, z, 0, .9)
        glow(P, x, H - 5, z, 24, .8)


def note(P, D, *rows):
    """뒷벽에 못 박은 종이 (x, y, 폭, 높이, 기울기)"""
    for i, (x, y, w, h, t) in enumerate(rows):
        P.put("쪽지", (w, h, .12), (x, y, D - 2.62), ("linen", "kao", "linenD")[i % 3], "Fabric", (0, 0, t), hit=False)


def guild(P):
    """광부 조합: 의뢰판과 접수대, 갱도 지도를 펼친 큰 상, 연장 벽"""
    W, D, H = 28, 32, 17
    top = shell(P, "광부 조합", "Inn", W, D, H, [(0, 8, .5, 11, "door"), (-13, 7, 4.8, 11, "win"), (13, 7, 4.8, 11, "win"), (-22.4, 6, 4.8, 11, "win"), (22.4, 6, 4.8, 11, "win")], (((-8, 7, 4.8, 11, "win"),), ((4, 7, 4.8, 11, "win"),)), beams=(-21, -10.5, 0, 10.5, 21))
    upper(P, -20, 20, -14, 26, top, top + 12, (-13, 0, 13), ((-1, 0), (1, -8), (1, 8)))
    mark(P, "Pick", 0, top, -26, 0, 1.5)
    P.box("의뢰판", -23, -5, 3.6, 13, D - 2.6, D - 2, "wdD", WD, hit=False)
    note(P, D, (-20.6, 10.6, 2.6, 3.2, 3), (-17, 10.2, 3, 3.6, -4), (-13, 10.7, 2.4, 2.8, 2), (-8.4, 10.2, 3.4, 3.8, -2), (-20, 6.2, 3.2, 3.4, -5), (-15.4, 6.0, 2.6, 3, 4), (-11.4, 6.4, 2.8, 3.4, 1), (-7.2, 5.9, 2.2, 2.8, -6))
    SH.shelf(P, 3, 25, D - 2.4, "Shelf_Ledger", "Shelf_Goods", "Shelf_Ledger")
    furn(P, ("Counter", 8.6, 18, 0, 1.15), ("Counter", 20.2, 18, 0, .9), ("Books_Desk", 6, 19, 180, 1, 4.6), ("Wall_Shelf", 1, 29.6, 0, .8, 5), ("Beam_Scale", 17, 24.4, 0, .9), ("Chest", 24.4, 25.6, 90, .9),
         ("Tool_Wall", -26, 14, -90, 1, 1.6), ("Tool_Barrel", -24, 7.4), ("Tool_Barrel", -24.4, 20.6, 40), ("Wall_Pegs", -26, 2, -90, 1.0), ("Wait_Bench", -24.4, -16, -90), ("Pack_Heap", -22.6, -25.6, 200), ("Broom_Corner", -25, -29, 180, .9),
         ("Fireplace", 24, -8, 90, 1.1), ("Hearth_Seats", 15.4, -8, -100), ("Table_Long", 14.6, -20, 0, 1), ("Table_Round", 20, 7, 0, .9), ("Wall_Map", 26, 11.6, 90, 1.1, 3), ("Notice", -9, 14, 0, .9), ("Rug", 0, -20, 90, 1.1), ("Mat", 0, -27.4, 0, 1.3),
         ("Sconce", -26, -20, -90, 1, 8), ("Sconce", 26, 1, 90, 1, 8), ("Sconce", -6.6, -30, 180, 1, 8), ("Sconce", 6.6, -30, 180, 1, 8), ("Sconce", -2.6, 30, 0, 1, 8), ("Floor_Wear_A", 2, 6, 0, 1.1), ("Floor_Ash", 19, -8, 0, 1), ("Sill_Candle", -13, -29.8, 0, 1, 5), ("Sill_Bottles", 13, -29.8, 0, 1, 5))
    P.box("난로불", 21, 22, 2.4, 2.7, -8.8, -7.2, "lavaH", "Neon", hit=False, light=FIRE + [32, 1.5], fire=[4, 6])
    P.box("큰 상", -17, -3, 3.4, 4.1, -5, 7, "wdL", WD)                                      # 갱도 지도: 위에서 본 여덟 층과 지하를 한 장에
    for x in (-15.6, -4.4):
        for z in (-3.6, 5.6):
            P.box("상 다리", x - .7, x + .7, 1.1, 3.4, z - .7, z + .7, "wdD", W0)
    P.box("갱도 지도", -15.6, -4.4, 4.1, 4.17, -3.8, 5.8, "linen", "Fabric", hit=False)
    for i, (a, b, u, v) in enumerate(((-14.6, -5.4, -3, -1.6), (-14.2, -6, -1.4, -.2), (-13.6, -6.4, 0, 1.2), (-13.4, -7, 1.4, 2.4), (-12.8, -7.2, 2.6, 3.4), (-12.2, -8, 3.6, 4.6))):
        P.box("지도 그림", a, b, 4.16, 4.2 + i % 2 * .02, u, v, ("ochreD", "rustD", "kaoD", "copD", "mr3", "mrW")[i], "Fabric", hit=False)
    lamps(P, H, (-10, 1), (14, -19), (14, 12), (-14, 22), (0, -22), (-20, -20))


def inn(P):
    """여관: 아래는 밥집, 위는 잠자리(열린 창 다섯)"""
    W, D, H = 30, 22, 15
    top = shell(P, "여관", "Inn", W, D, H, [(8, 8, .5, 11, "door"), (-6, 7, 4.8, 10.6, "win"), (-20, 7, 4.8, 10.6, "win"), (22, 7, 4.8, 10.6, "win")], (((-4, 6, 4.8, 10.6, "win"),), ((-8, 6, 4.8, 10.6, "win"),)), beams=(-22, -13, -4, 5, 14, 23), seed=2)
    upper(P, -29, 29, -13, 21, top, top + 13, (-22, -11, 0, 11, 22), ((-1, 4), (1, -4)), 1)
    mark(P, "Kettle", -16, top, -18.6, 0, 1.35)
    P.box("굴뚝", 19, 26, top + 13.8, 46, 11, 18, "mr1", SA)
    P.box("굴뚝갓", 18, 27, 46, 47.6, 10, 19, "mr3", SA, steam=1)
    SH.shelf(P, -27, -6, D - 2.4, "Shelf_Inn", "Shelf_Pantry", "Shelf_Inn")
    furn(P, ("Counter", -21, 9.6, 0, 1.1), ("Counter", -9.4, 9.6, 0, .95), ("Cask_Row", 3, 19.6), ("Fireplace", 22, 19, 0, 1.2), ("Hearth_Seats", 14, 12, 20), ("Table_Long", -20, -6, 0, 1), ("Table_Long", -5, -5, 90, 1), ("Table_Round", 18, -5, 0, 1), ("Tavern_A", 24.4, 4, 8), ("Tavern_B", 6, 3), ("Dough_Table", -24, 15.4, 0, .8),
         ("Key_Board", -28, 11, -90, .8, 1.8), ("Pan_Rail", -17, 8.6, 0, 1, 13), ("Food_Hang", -6, 8.4, 0, .9, 13), ("Tapestry", 28, 2, 90, 1, 2.6), ("Tapestry", -28, 3.6, -90, .9, 2.6), ("Wall_Pegs", 14, -20, 180, .7, 3), ("Broom_Corner", 27, -18.6, 180, .9), ("Flour_Bins", 11.6, 19, 0, .9), ("Rug", 8, -10, 90, 1), ("Mat", 8, -17.4, 0, 1.2),
         ("Sconce", 28, 10, 90, .9, 7.6), ("Sconce", -28, -11, -90, .9, 7.6), ("Sconce", 1, -20, 180, .9, 7.6), ("Sconce", 15.4, 20, 0, .9, 7.6), ("Sill_Candle", -6, -19.8, 0, 1, 5), ("Sill_Herbs", -20, -19.8, 0, 1, 5), ("Sill_Bottles", 22, -19.8, 0, 1, 5), ("Floor_Wear_B", -12, 3, 0, 1), ("Floor_Ash", 21, 13.4, 0, 1.1))
    P.box("난로불", 21.4, 22.6, 2.4, 2.7, 16.8, 17.8, "lavaH", "Neon", hit=False, light=FIRE + [34, 1.6], fire=[4, 6])
    lamps(P, H, (-20, -6), (-5, -5), (18, -5), (8, 5), (-14, 14), (24, 8))


def smithy(P):
    """대장간: 굴뚝이 동굴 천장까지 올라가 산을 뚫고 나간다"""
    W, D, H = 26, 20, 15
    top = shell(P, "대장간", "Smithy", W, D, H, [(-14, 8, .5, 11, "door"), (2, 6, 4.8, 10.4, "Show_Iron"), (12, 6, 4.8, 10.4, "Show_Smith"), (21, 5, 4.8, 10.4, "win")], (((6, 6, 4.8, 10.4, "win"),), ()), stone=9, beams=(-18, -9, 0, 9, 18), seed=4)
    for i, (x0, x1, y0, y1, z0, z1, c) in enumerate(((9, 23, .4, 20, D - 1, D + 7, "mr3"), (10, 22, 20, 44, D - 2, D + 6.4, "mr1"), (10.8, 21, 44, 85, D - 1.2, D + 6, "mr0"))):
        P.box("굴뚝", x0, x1, y0, y1, z0, z1, c, SA)
    for y in (20, 44):
        P.box("굴뚝 띠", 8.6, 23.4, y - .8, y + .8, D - 2.4, D + 7.4, "irR", "CorrodedMetal")
    mark(P, "Anvil", -8, top, -11, 0, 1.7)
    furn(P, ("Forge", 14, 13, 0, 1.3), ("Anvil", 4, 1, 20, 1.3), ("Quench_Tub", 13, 1.6, 8), ("Grindstone", 21.6, -5, 90, 1.1), ("Coal_Bin", 22, 4.4, 90), ("Smith_Bench", -4, 15.6, 0, 1.1), ("Tool_Wall", -13.6, 18, 0, 1.1, 1.6), ("Tool_Barrel", 5, 16.4), ("Weapon_Rack", -24, -8, -90), ("Weapon_Rack", -24, 14, -90, .9), ("Armor_Stand", 21, -15, 180), ("Blade_Stand", 7, -16.4, 180), ("Chest", -5.6, -16, 180, .9),
         ("Counter", -15, 4.6, 0, 1.1), ("Shelf_Smith", -18, 17.4, 0, .9), ("Sacks", 21, 14, 90, .8), ("Sconce", 24, -1, 90, 1, 7.6), ("Sconce", -24, -1, -90, 1, 7.6), ("Sconce", -4.6, -18, 180, .9, 7.6), ("Floor_Ash", 13, 5, 0, 1.3), ("Floor_Ash", 5, -5, 60, 1), ("Floor_Wear_A", -8, -4, 0, 1), ("Mat", -14, -15.4, 0, 1.1), ("Broom_Corner", -23, -16.6, 180, .9))
    P.box("화덕숯", 13.4, 14.6, 4.8, 5.1, 9.6, 10.8, "lava", "Neon", hit=False, light=FIRE + [42, 2.2], fire=[7, 8])
    lamps(P, H, (-14, -8), (4, -6), (-12, 11), (18, -11))


def herbalist(P):
    """약방: 유리병 빛"""
    W, D, H = 22, 20, 14
    top = shell(P, "약방", "Herb", W, D, H, [(8, 8, .5, 11, "door"), (-4, 6, 4.8, 10.4, "Show_Herb"), (-14.6, 6, 4.8, 10.4, "win")], (((-3, 6, 4.8, 10.4, "win"),), ((4, 6, 4.8, 10.4, "win"),)), beams=(-15, -5, 5, 15), band=("wdD", "copD"), seed=1)
    upper(P, -12, 16, 0, 18, top, top + 10, (-6, 6), ((1, 0),), 2)
    mark(P, "Flask", 0, top, -11.4, 0, 1.5)
    P.kit("F_Counter", -10, 1.1, 5, 0, 1.15)
    SH.shelf(P, -19.6, 9.6, D - 2.4, "Herb_Cabinet", "Shelf_Herb", "Shelf_Goods", "Shelf_Herb")
    furn(P, ("Still", 14.6, 15, 0), ("Alchemy_Table", 17.6, -7, 90), ("Herb_Bench", 5, 4), ("Scroll_Rack", -20, 9, -90, .85), ("Foot_Tub", -17, -14, 0, .9), ("Table_Round", -7, -8, 0, .9), ("Herb_Rack", 8, -6, 0, 1, H - 2.1), ("Herb_Rack", -11, -4, 0, 1, H - 2.1), ("Herb_Bundles", 11, 9, 0, 1, H - 2.1), ("Herb_Bundles", -3, 9, 0, 1, H - 2.1), ("Wall_Shelf", 20, -13, 90, .8, 2.4),
         ("Wall_Map", -20, -11, -90, .8, 2.4), ("Sconce", 1.4, -18, 180, .9, 7.4), ("Sconce", 20, 10, 90, .9, 7.4), ("Sconce", -20, 3.4, -90, .9, 7.4), ("Rug", 7, -9, 90, .9), ("Mat", 8, -15.4, 0, 1.1), ("Broom_Corner", 19, -17, 180, .8), ("Sill_Herbs", -14.6, -17.8, 0, 1, 5), ("Floor_Wear_B", -2, 0, 0, .9))
    lamps(P, H, (7, -9), (-9, -8), (11, 9), (-11, 11))


def bank(P):
    """금고: 창 없는 돌덩이. 나무를 쓰지 않는다"""
    W, D, H = 24, 22, 19
    top = shell(P, "금고", "Bank", W, D, H, [(0, 8, .5, 11, "door")], stone=19, beams=(-16, -5.4, 5.4, 16), band=("mr3", "wdD"), over=.8, seed=5)
    for x in (-24, -12, 12, 24):
        P.box("붙임벽", x - 1.8, x + 1.8, -.6, 18.4, -D - 2, -D + .4, "mr3", SA)
        P.box("붙임벽 머리", x - 2.3, x + 2.3, 16.6, 18.6, -D - 2.5, -D + .4, "kaoD", SA)
    P.box("윗덩이", -17, 17, top - .2, top + 17, -15, 17, "mr1", SA)
    for i, (y, h) in enumerate(((0, 3.4), (5.6, 3), (10.8, 3.2))):
        P.box("윗덩이 켜", -17.4 - i % 2 * .3, 17.4 + i % 2 * .3, top + y, top + y + h, -15.4, 17.4, ("mr2", "mr0", "kaoD")[i], SA)
    P.box("윗덩이 갓", -18.6, 18.6, top + 17, top + 19, -16.6, 18.6, "mr3", SA)
    P.kit("V_Mark_Vault", 0, top + 1.4, -15.6, 0, 1.15)
    glow(P, 0, top + 9, -25, 26, 1.4)
    P.box("금고방 벽", -22, 22, 1, H - 1, 15, 20, "mr3", SA)                                  # 금고방은 문 뒤 속이 찬 덩이(드나들지 않는다)
    furn(P, ("Vault_Door", 0, 15, 0, 1.15), ("Counter", -13, 1, 0, 1.25), ("Counter", 13, 1, 0, 1.25), ("Desk", -12, 10, 0), ("Desk", 12, 10, 0), ("Strongbox", -18.6, 12.6), ("Strongbox", 18.6, 12.6), ("Shelf_Ledger", -22, -8, -90, .95), ("Shelf_Ledger", 22, -8, 90, .95), ("Scroll_Rack", 22, 6, 90), ("Key_Board", -22, 6, -90, 1, 2), ("Wait_Bench", -13, -18.4, 180), ("Wait_Bench", 13, -18.4, 180),
         ("Books_Desk", -11, 2, 180, 1, 4.6), ("Rope_Posts", -9.6, -5.4), ("Rope_Posts", 9.6, -5.4), ("Coin_Table", 17, -13.4, 90, .9), ("Chest", -20.6, -15, -90, .9), ("Rug", 0, -10, 90, 1.2), ("Mat", 0, -17.4, 0, 1.2), ("Sconce", -8.4, 14.9, 0, 1, 8.4), ("Sconce", 8.4, 14.9, 0, 1, 8.4), ("Sconce", -22, -.6, -90, 1, 8), ("Sconce", 22, -.6, 90, 1, 8), ("Sconce", -7, -20, 180, 1, 8), ("Sconce", 7, -20, 180, 1, 8), ("Wall_Map", 16, 14.9, 0, .9, 4))
    P.box("안_카운터 문", -5.4, 5.4, 1.1, 4.4, .4, 1.2, "wd", W0)                             # 두 카운터 사이 낮은 쪽문(손님은 못 넘는다)
    for x in (-5, -1.7, 1.7, 5):
        P.box("안_카운터 문살", x - .3, x + .3, 1.1, 4.8, .2, 1.4, "wdD", W0, hit=False)
    lamps(P, H, (-12, -10), (12, -10), (-12, 8), (12, 8))


def store(P):
    """잡화점: 앞에 가판, 지붕에 짐"""
    W, D, H = 22, 20, 14
    top = shell(P, "잡화점", "Store", W, D, H, [(-10, 8, .5, 11, "door"), (3, 6, 4.8, 10.4, "Show_Store"), (13.6, 6, 4.8, 10.4, "win")], (((2, 6, 4.8, 10.4, "win"),), ()), beams=(-15, -5, 5, 15), seed=3)
    P.kit("O_Store_Load", 6, top, 6, 0, .9)
    mark(P, "Pack", -10, top, -10, 0, 1.5)
    street(P, "O_Stall_Food", 5, .2, -D - 5)
    street(P, "O_Stall_Ware", 15.4, .2, -D - 5)
    SH.shelf(P, -4, 20, D - 2.4, "Shelf_Goods", "Shelf_Ware", "Shelf_Store")
    furn(P, ("Counter", 9, 7, 0, 1.2), ("Stall_Food", -9, .6), ("Stall_Goods", 10, -4), ("Grain_Barrels", 4, -16.4, 180), ("Shelf_Cloth", 20, -8, 90, .9), ("Shelf_Store", -20, -9, -90, .9), ("Cargo_Pile", -15.6, 15, 0, 1), ("Tool_Barrel", -18.4, 7.6), ("Tool_Barrel", -8.4, 16.8), ("Ladder_Wall", -5.6, 17.9), ("Chest", 18.6, -16.2, 180, .9), ("Pack_Heap", 18, 1, 90), ("Food_Hang", -9, 4, 0, 1, H - 1.2), ("Wall_Shelf", 20, 10, 90, 1, 2.2), ("Tapestry", -20, 10.8, -90, .8, 3.6),
         ("Sconce", -2.6, -18, 180, .9, 7.4), ("Sconce", 20, 5, 90, .9, 7.4), ("Sconce", -20, -3.4, -90, .9, 7.4), ("Rug", -10, -9, 90, .8), ("Mat", -10, -15.4, 0, 1.1), ("Broom_Corner", 19.4, 16.8, 90, .8), ("Sill_Bottles", 13.6, -17.8, 0, 1, 5), ("Floor_Wear_A", 2, 1, 0, 1))
    lamps(P, H, (-9, -6), (9, -7), (9, 11), (-13, 9))


HOUSES = {"광부 조합": (guild, -90), "여관": (inn, 0), "대장간": (smithy, 180), "약방": (herbalist, 180), "금고": (bank, 90), "잡화점": (store, 180)}


def inside():
    """집 안 사진 자리: 문 안쪽에서 뒷벽을 보고, 뒷벽에서 문을 본다"""
    out = []
    for name, u, v, w, d, _ in M.BUILD:
        yaw = math.radians(HOUSES[name][1])
        W, D = (w, d) if HOUSES[name][1] % 180 == 0 else (d, w)
        at = lambda x, z: (u + x * math.cos(yaw) + z * math.sin(yaw), v - x * math.sin(yaw) + z * math.cos(yaw))  # noqa: B023,E731
        for k, (p, q) in enumerate((((-W * .38, -D * .4), (W * .2, D * .4)), ((W * .4, D * .22), (-W * .3, -D * .4)))):
            out.append(("%s_안%d" % (name, k + 1), *at(*p), FLOOR + 7.6, *at(*q), FLOOR + 5, 0))
    return out


def build(P, D):
    P.zone = "1F"
    cave(P, D)
    lights(P, D)
    for name, u, v, w, d, _ in M.BUILD:
        f, yaw = HOUSES[name]
        P.group = name
        P.push(D.W(u), FLOOR + .2, D.Z(v), yaw)
        f(P)
        P.pop()
