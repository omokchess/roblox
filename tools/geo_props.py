# -*- coding: utf-8 -*-
"""geo_props.py — 지열지대 시범 구역의 물건(손 표는 geo_pilot.py, 여기는 하나하나의 생김새). 앞 = -z, 원점 = 바닥 가운데."""
import math

FIRE = [255, 150, 64]


def lamp(P):
    """길가 화로 등: 현무암 기둥 + 청동 접시 + 불"""
    P.put("등_받침", (3.2, 1, 3.2), (0, .5, 0), "stoneD", "Slate")
    P.put("등_기둥", (1.5, 5.4, 1.5), (0, 3.6, 0), "col1")
    P.put("등_띠", (1.9, .5, 1.9), (0, 5.2, 0), "bronzeD", "Metal")
    P.put("등_접시", (3, .7, 3), (0, 6.55, 0), "bronze", "Metal")
    for x, z in ((-1.35, 0), (1.35, 0), (0, -1.35), (0, 1.35)):
        P.put("등_테", (.3 if x else 3, .7, .3 if z else 3), (x, 7.15, z), "bronze", "Metal")
    P.put("등_숯", (2.2, .5, 2.2), (0, 7.05, 0), "lava", "Neon", hit=False)
    P.put("등_불", (1.1, 1.5, 1.1), (.1, 7.9, 0), "lavaH", "Neon", (0, 24, 8), hit=False, light=FIRE + [34, 1.7], fire=[4, 8])


def tree(P, h, kind):
    """타 버린 나무: 네모 막대 줄기와 가지, 재 얹힌 윗면"""
    k = h / 22
    P.put("나무_밑동", (3.2 * k, 3, 3 * k), (0, 1, 0), "char", "Wood", (0, 12, 0))
    P.put("나무_줄기", (2.1 * k, h * .55, 2.1 * k), (.2 * k, h * .28, 0), "char", "Wood", (0, 0, -4))
    P.put("나무_줄기", (1.5 * k, h * .5, 1.5 * k), (1.4 * k, h * .72, .2 * k), "charL", "Wood", (6, 20, -9))
    arms = [((-1, .50, 0), 8, 48, 0), ((.8, .58, .6), 7, -52, 95), ((1.6, .78, -.4), 6, -40, 200), ((.4, .68, -.6), 5.4, 46, 150)]
    arms = [arms, [arms[1], arms[0], arms[2]], [arms[2], arms[3]]][kind]
    for (x, y, z), L, lean, yaw in arms:
        P.push(x * k, y * h, z * k, yaw)
        L *= k
        a = math.radians(abs(lean))
        s = 1 if lean > 0 else -1
        P.put("나무_가지", (L, 1 * k, 1 * k), (-s * L / 2 * math.sin(a) - s * .3, L / 2 * math.cos(a), 0), "char", "Wood", (0, 0, -s * (90 - abs(lean))), hit=False)
        ex, ey = -s * L * math.sin(a) - s * .3, L * math.cos(a)
        P.put("나무_잔가지", (.6 * k, L * .55, .6 * k), (ex, ey + L * .22, .1), "charL", "Wood", (10, 0, s * 12), hit=False)
        P.put("나무_재", (L * .5, .25, 1.2 * k), (ex * .55, ey * .55 + .62 * k, 0), "cap", "Sand", (0, 0, -s * (90 - abs(lean))), hit=False)
        P.pop()
    for x, z, L, yaw in ((2.4, .4, 4.6, 8), (-2, 1.4, 4, 150), (-.4, -2.4, 4.2, 80)):
        P.put("나무_뿌리", (L * k, .9, 1 * k), (x * k, .35, z * k), "char", "Wood", (0, yaw, -7))


def shard(P, h, w, lean):
    P.put("흑요석", (w, h, w * .8), (0, h * .42, 0), "obsid", "Glass", (lean, 0, lean * .4))
    P.put("흑요석", (w * .6, h * .62, w * .55), (w * .7, h * .24, w * .2), "obsid", "Glass", (-lean * .6, 35, -lean * 1.3))
    P.put("흑요석_날", (w * .18, h * .7, w * .86), (-w * .42, h * .42, 0), "basaltL", "Glass", (lean, 0, lean * .4), hit=False)


def dreg(P, s):
    """찌꺼기: 검게 눌어붙은 덩이와 가는 보라 금"""
    for x, y, z, a, b, c, yaw in ((0, .6, 0, 5, 1.6, 4.2, 0), (1.6, 1.3, .6, 2.8, 2.2, 2.6, 24), (-1.5, 1.1, -.5, 2.6, 1.8, 2.8, -18), (.2, 2.1, -.2, 1.9, 1.6, 1.8, 40), (-3, .35, 1.2, 2.4, .9, 2, 12), (3, .3, -1.3, 2.2, .8, 2.4, -30)):
        P.put("찌꺼기", (a * s, b * s, c * s), (x * s, y * s, z * s), "dregs", "Slate", (0, yaw, 0))
    for x, y, z, a, b, c, yaw in ((.3, 1.5, -2.12, 1.9, .14, .12, 0), (-.8, 1.1, -2.12, .12, .9, .12, 0), (1.6, 2.42, .6, 2.1, .1, .14, 24), (.2, 2.92, -.2, 1.2, .1, .14, 40), (-1.5, 2.02, -.5, .14, .1, 1.9, -18)):
        P.put("보라 금", (a * s, b, c), (x * s, y * s, z * s), "abyss", "Neon", (0, yaw, 0), hit=False)


def vent(P, s):
    """김 나는 구멍: 유황 껍질 둘레 + 안쪽 달아오름"""
    for x, z, a, b, c, yaw, col in ((-2.4, .3, 2.6, 1.3, 4, 8, "sulfurD"), (2.3, -.4, 2.4, 1.7, 3.8, -12, "sulfur"), (.2, 2.5, 4.4, 1.1, 2.2, 5, "sulfur"), (-.3, -2.6, 4.2, .9, 2.3, -6, "sulfurD"), (-3.9, -2, 2.2, .5, 2.6, 20, "ashL"), (3.8, 2, 2.6, .6, 2, 30, "ashL")):
        P.put("유황", (a * s, b, c * s), (x * s, b / 2 - .1, z * s), col, "Slate", (0, yaw, 0))
    P.put("유황_속", (2.6 * s, .3, 2.6 * s), (0, .25, 0), "lavaD", "Neon", hit=False, steam=s)


def crate(P, s):
    P.put("상자", (s, s, s), (0, s / 2, 0), "wood", "WoodPlanks")
    for e in (-1, 1):
        P.put("상자_띠", (s + .2, .4, s + .2), (0, s / 2 + e * (s / 2 - .4), 0), "woodD", "Wood")


def barrel(P, h=3.6, r=2.4):
    P.put("통", (h, r, r), (0, h / 2, 0), "wood", "WoodPlanks", (0, 0, 90), shape="Cylinder")
    for y in (.22, .78):
        P.put("통_테", (.3, r + .2, r + .2), (0, h * y, 0), "iron", "Metal", (0, 0, 90), shape="Cylinder")


def amphora(P, lie=False):
    r = (0, 0, 90) if not lie else (0, 0, 12)
    y = 1.5 if not lie else .8
    P.put("항아리", (2.4, 1.6, 1.6), (0, y, 0), "brickL", "Slate", r, shape="Cylinder")
    if lie:
        P.put("항아리_목", (1, .8, .8), (1.6, 1.15, 0), "brick", "Slate", r, shape="Cylinder")
    else:
        P.put("항아리_목", (1, .8, .8), (0, 3.1, 0), "brick", "Slate", r, shape="Cylinder")
        P.put("항아리_입", (.3, 1.2, 1.2), (0, 3.7, 0), "brickL", "Slate", r, shape="Cylinder")


def mouth(P):
    """칼로도르 어귀: 협곡 입구에 선 네모 기둥 문. 들보는 부러져 반만 남았다"""
    for s in (-1, 1):
        x = 17.5 * s
        P.put("문_받침", (13, 3.4, 13), (x, 1.2, 0), "stoneD", "Slate")
        P.put("문_받침", (11.4, 1.6, 11.4), (x, 3.6, 0), "stone", "Slate")
        P.put("문_기둥", (9, 33, 9), (x, 20.6, 0), "col1")
        for dx, dz in ((-4.1, 0), (4.1, 0), (0, -4.1), (0, 4.1)):
            P.put("문_골", (1.6 if dx else 5.4, 31, 1.6 if dz else 5.4), (x + dx, 20.6, dz), "col0")
        P.put("문_띠", (10, 1.2, 10), (x, 10, 0), "bronzeD", "Metal")
        P.put("문_띠", (10, .9, 10), (x, 30.5, 0), "bronzeD", "Metal")
        P.put("문_방패", (4.6, 5.6, .8), (x, 18.6, -4.95), "bronze", "Metal")
        P.put("문_방패", (4.6, 5.6, .8), (x, 18.6, 4.95), "bronze", "Metal")
        for z in (-5.45, 5.45):                                                          # 칼로도르 표: 화로와 불꽃
            P.put("문_표_화로", (2.8, .8, .4), (x, 17.2, z), "clothD", "Slate")
            P.put("문_표_불", (1, 2.6, .4), (x, 19, z), "cloth", "Slate")
            P.put("문_표_불", (2.2, 1.1, .4), (x, 18.3, z * 1.004), "cloth", "Slate")
        P.put("문_머리", (12, 2.4, 12), (x, 38, 0), "stone", "Slate")
        P.put("문_머리", (14, 1.8, 14), (x, 40, 0), "stoneL", "Slate")
        P.put("문_재", (13, .6, 13), (x, 41.2, 0), "cap", "Sand")
    P.put("문_들보", (17, 5.4, 8.4), (-13.5, 44, 0), "stone", "Slate")                  # 왼쪽에 남은 들보
    P.put("문_들보", (6, 4, 7.6), (-2.6, 44.5, .2), "stoneD", "Slate", (0, 0, -5))
    P.put("문_들보_재", (15, .6, 7.6), (-14, 47, 0), "cap", "Sand")
    P.put("문_들보", (7, 5.2, 8.2), (19, 44, 0), "stone", "Slate")
    P.put("문_들보_재", (6.4, .6, 7.4), (19, 46.9, 0), "cap", "Sand")
    P.push(21, 0, 20, 24)                                                                # 떨어진 들보: 동쪽 발치에
    P.put("문_떨어진 들보", (15, 5.2, 8), (0, 1.9, 0), "stone", "Slate", (0, 0, 7))
    P.put("문_떨어진 조각", (4.6, 3.6, 5.6), (-9.4, .9, 2.6), "stoneD", "Slate", (8, 30, 0))
    P.put("문_떨어진 재", (12, .5, 6.4), (.3, 4.75, 0), "cap", "Sand", (0, 0, 7))
    P.pop()
    P.put("문_깃발", (5, 15, .35), (-17.5, 30.5, 8.0), "cloth", "Fabric", (-3, 0, 0), hit=False)
    P.put("문_깃발_끝", (5, 2, .4), (-17.5, 22.2, 8.5), "bronzeD", "Fabric", (-3, 0, 0), hit=False)
    P.put("문_깃대", (7, .6, .6), (-17.5, 38.4, 7.6), "bronze", "Metal")


def hull(P):
    """모래에 반쯤 묻힌 칼로도르 배: 용골·늑골·남은 널. 배 길이 방향 = x"""
    P.put("난파_용골", (62, 2.6, 2.4), (0, .4, 0), "woodD", "Wood", (0, 0, 2))
    P.put("난파_뱃머리", (3, 17, 2.6), (32.5, 7.6, 0), "woodD", "Wood", (0, 0, -24))
    P.put("난파_뱃머리 끝", (5, 3, 3), (36, 15.6, 0), "bronzeD", "Metal", (0, 0, -24))
    P.put("난파_고물", (2.6, 12, 2.4), (-31, 5.6, 0), "woodD", "Wood", (0, 0, 16))
    ribs = [(-26, 8, 7.5, 1), (-19, 10.5, 9, 1), (-12, 12, 10, 0), (-5, 12.6, 10.6, 1), (2.5, 13, 10.6, 1), (10, 12, 10, 0), (17, 10.4, 8.8, 1), (24, 8, 6.6, 1)]
    for x, hl, hr, full in ribs:
        for s, h in ((-1, hl), (1, hr if full else hr * .45)):
            P.put("난파_늑골", (1.5, 5.2, 1.3), (x, 1.8, s * 3), "char", "Wood", (s * 48, 0, 0))
            P.put("난파_늑골", (1.4, h, 1.2), (x, 3 + h / 2, s * (5.4 + h * .07)), "char", "Wood", (s * 8, 0, 0))
    for x, w, y, s, rx in ((-16, 23, 4.2, 1, 8), (-14, 19, 6.6, 1, 8), (9, 27, 4.4, -1, -8), (4, 30, 6.8, -1, -8), (14, 16, 9.2, -1, -8), (20, 13, 4, 1, 8)):
        P.put("난파_널", (w, 2, .7), (x, y, s * (6.3 + y * .07)), "woodD" if w < 20 else "wood", "WoodPlanks", (rx, 0, .6))
    P.put("난파_돛대", (34, 1.7, 1.7), (2, 2.4, 13), "woodD", "Wood", (0, 14, 5), shape="Cylinder")
    P.put("난파_돛", (12, .4, 9), (-3, .9, 18), "clothD", "Fabric", (0, 20, 2), hit=False)
    P.put("난파_모래", (44, 2.6, 9), (-4, .1, 1.4), "sandD", "Sand", (0, 3, 0))
    P.put("난파_모래", (18, 2, 12), (22, .1, -3), "sand", "Sand", (0, -8, 0))


def pier(P):
    """돌 부두와 나무 잔교. 원점 = (-640, 0, -2080), 남쪽 바다로 뻗는다(+z)"""
    for x, w, z, d, y, c in ((-44, 30, 2, 20, 8.3, "stoneD"), (-17, 22, 3, 22, 8.5, "stone"), (0, 12, 2, 20, 8.35, "stoneL"), (16, 20, 3, 22, 8.5, "stone"), (41, 28, 2, 20, 8.25, "stoneD")):
        P.box("부두_윗돌", x - w / 2, x + w / 2, y - 2, y, z - d / 2 - 2, z + d / 2, c, "Slate")
    for i, (x, w, d) in enumerate(((-52, 13, 17.4), (-38, 13.6, 17.9), (-24, 12.6, 18.8), (-11, 12.4, 19.2), (2, 12.8, 18.6), (15, 12.6, 19.3), (28, 12.4, 18.5), (41, 12.8, 17.8), (52, 8.6, 17.3))):
        P.box("부두_벽", x - w / 2, x + w / 2, -28, 6.6, -10, d - 6.5, ("stoneD", "basaltL", "stoneD", "stone")[i % 4], "Slate")
        P.box("부두_턱", x - w / 2 + 1, x + w / 2 - 1, -5, 1.4, 2, d - 5.4, "basaltM", "Slate")
    for x, z in ((-50, 8), (-33, 9), (33, 9), (49, 8)):                                   # 배 묶는 돌
        P.put("계선주", (2.4, 2.6, 2.4), (x, 9.5, z), "col1")
        P.put("계선주", (3, .8, 3), (x, 11, z), "col2")
    for i in range(17):                                                                   # 잔교: 널 + 말뚝
        z = 14.6 + i * 3.7
        w = (23, 22.4, 23.4, 22.8)[i % 4]
        if i == 13:
            continue                                                                        # 빠진 널 하나(덧댄 널로 건넌다)
        P.put("잔교_널", (w, .8, 3.3), ((.3, -.2, .1, -.4)[i % 4], 7.5, z), ("wood", "woodL", "wood", "woodD")[(i * 3) % 4], "WoodPlanks", (0, (.8, -.6, 0, 1.1)[i % 4], 0))
    for x in (-9, 0, 9):
        P.box("잔교_들보", x - .9, x + .9, 5.9, 7.15, 11, 77, "woodD", "Wood")
    P.box("잔교_덧댐", -6, 6, 7.15, 8.1, 60, 65.6, "woodL", "WoodPlanks")
    for z, up in ((17, 11.4), (32, 10.6), (47, 11.6), (62, 10.9), (76, 12.4)):
        for s in (-1, 1):
            P.put("잔교_말뚝", (30 + up, 2, 2), (s * 11.8, up / 2 - 15, z), "char", "Wood", (0, 0, 90), shape="Cylinder")
            P.put("잔교_밧줄", (.8, 2.4, 2.4), (s * 11.8, up - 1.4, z), "rope", "Fabric", (0, 0, 90), shape="Cylinder", hit=False)
        P.box("잔교_가로보", -12, 12, 4.6, 5.9, z - .8, z + .8, "woodD", "Wood")


def ferry(P):
    """매어 둔 나룻배(성한 것). 길이 방향 = z"""
    P.put("배_바닥", (8.6, 1.2, 30), (0, -3.4, 0), "woodD", "WoodPlanks")
    for s in (-1, 1):
        P.put("배_옆", (1, 4.6, 30), (s * 5, -1.2, 0), "wood", "WoodPlanks", (0, 0, -s * 12))
        P.put("배_난간", (1.4, .7, 31), (s * 5.6, 1.2, 0), "woodD", "Wood")
        P.put("배_앞옆", (1, 4.8, 9), (s * 2.9, -.8, -18.2), "wood", "WoodPlanks", (0, -s * 27, 0))
    P.put("배_코", (1.6, 8.4, 1.8), (0, .8, -22.4), "woodD", "Wood", (14, 0, 0))
    P.put("배_꼬리", (10.4, 5, 1), (0, -.9, 15.2), "wood", "WoodPlanks", (-8, 0, 0))
    for z in (-10, -1, 8):
        P.put("배_자리", (9.6, .6, 2.4), (0, -.6, z), "woodL", "WoodPlanks")
    P.put("배_돛대", (21, 1.1, 1.1), (0, 8, -4), "woodD", "Wood", (0, 0, 90), shape="Cylinder")
    P.put("배_활대", (14, .7, .7), (0, 14.6, -4), "woodD", "Wood", (0, 6, 3), shape="Cylinder", hit=False)
    P.put("배_접은 돛", (12.6, 1.7, 1.6), (0, 13.6, -4), "cloth", "Fabric", (0, 6, 3), hit=False)
    P.push(1.5, -2.8, 4, 12)
    crate(P, 3)
    P.pop()
    P.push(-2, -2.8, 11, 0)
    barrel(P, 3.2, 2.2)
    P.pop()


def house(P):
    """나루집: 칼로도르 창고를 널빤지로 때운 집. 앞(-z 쪽 = 길)으로 문. 폭 56(x) × 깊이 36(z), 바닥 1"""
    W, D, H, T = 28, 18, 15, 2
    P.box("집_기단", -W - 2, W + 2, -2, 1, -D - 2, D + 2, "stoneD", "Slate")
    P.box("집_디딤", -8, 8, -2, .5, -D - 7, -D - 1.5, "stone", "Slate")
    P.box("집_바닥", -W + T, W - T, .6, 1.25, -D + T, D - T, "woodD", "WoodPlanks")
    for x0, x1 in ((-W, -20), (-13, -5), (5, 13), (20, W)):                                # 벽: 앞은 문(폭 10, 높이 10)과 창 둘
        P.box("집_벽", x0, x1, 1, H, -D, -D + T, "brick", "Brick")
    P.box("집_벽", -5, 5, 11, H, -D, -D + T, "brick", "Brick")
    for x0, x1 in ((-20, -13), (13, 20)):
        P.box("집_벽", x0, x1, 1, 4.6, -D, -D + T, "brick", "Brick")
        P.box("집_벽", x0, x1, 10.4, H, -D, -D + T, "brickD", "Brick")
        P.box("집_창턱", x0 - .5, x1 + .5, 4.2, 4.9, -D - .7, -D + T, "stone", "Slate")
        P.box("집_창살", (x0 + x1) / 2 - .25, (x0 + x1) / 2 + .25, 4.9, 10.4, -D + .7, -D + 1.2, "woodD", "Wood")
        P.box("집_창살", x0, x1, 7.4, 7.9, -D + .7, -D + 1.2, "woodD", "Wood")
        P.box("집_창빛", x0, x1, 4.9, 10.4, -D + 1.25, -D + 1.45, "glass", "Neon", t=.25, hit=False)
        for xx in (x0 - 1.7, x1 + 1.7):
            P.box("집_덧창", xx - 1.6, xx + 1.6, 4.9, 10.4, -D - .5, -D + .1, "woodL", "WoodPlanks")
    P.box("집_벽", -W, W, 1, H, D - T, D, "brick", "Brick")
    for s in (-1, 1):
        x0, x1 = sorted((s * W, s * (W - T)))
        P.box("집_벽", x0, x1, 1, H, -D + T, -4, "brick", "Brick")
        P.box("집_벽", x0, x1, 1, H, 4, D - T, "brickD", "Brick")
        P.box("집_벽", x0, x1, 1, 5, -4, 4, "brick", "Brick")
        P.box("집_벽", x0, x1, 10.5, H, -4, 4, "brick", "Brick")
        P.box("집_창빛", *sorted((s * (W - .9), s * (W - 1.1))), 5, 10.5, -4, 4, "glass", "Neon", t=.25, hit=False)
        P.box("집_창살", *sorted((s * (W - .4), s * (W - .8))), 5, 10.5, -.25, .25, "woodD", "Wood")
    for x in (-W, -20.6, -5.8, 5.8, 20.6, W):                                              # 붙임기둥
        P.box("집_기둥", x - 1.3, x + 1.3, 1, H, -D - .8, -D + 1, "stone", "Slate")
        P.box("집_기둥머리", x - 1.8, x + 1.8, H - 1.6, H, -D - 1.3, -D + 1, "stoneL", "Slate")
    for x in (-W, 0, W):
        P.box("집_기둥", x - 1.3, x + 1.3, 1, H, D - 1, D + .8, "stone", "Slate")
    P.box("집_문틀", -6.2, -5, 1, 11, -D - .6, -D + T + .2, "woodD", "Wood")
    P.box("집_문틀", 5, 6.2, 1, 11, -D - .6, -D + T + .2, "woodD", "Wood")
    P.box("집_문틀", -6.2, 6.2, 11, 12.3, -D - .6, -D + T + .2, "woodD", "Wood")
    P.put("집_문짝", (4.8, 9.8, .5), (-6.6, 6, -D - 2.6), "woodL", "WoodPlanks", (0, 72, 0))
    for x, y, w, a in ((-24, 8.2, 8, 6), (-23.6, 10.2, 8.6, -4), (-24.4, 6, 7.4, 3), (9.2, 12.6, 7.8, -5)):   # 널빤지로 때운 자리
        P.put("집_때운 널", (w, 1.6, .4), (x, y, -D - .25), "woodL" if a > 0 else "wood", "WoodPlanks", (0, 0, a), hit=False)
    P.box("집_처마", -W - 3.5, W + 3.5, H, H + 1.2, -D - 3.5, D + 3.5, "woodD", "Wood")      # 지붕: 네모 기와 켜 다섯(블록 양식)
    for i, (w, d, c) in enumerate(((31, 21, "tileD"), (28.4, 17.2, "tile"), (25.4, 13.2, "tileD"), (22, 9, "tile"), (18.4, 4.6, "tileD"))):
        P.box("집_지붕", -w, w, H + 1.2 + i * 1.9, H + 3.1 + i * 1.9, -d, d, c, "Slate")
        for x in range(-int(w) + 2, int(w), 5):
            if (x + i) % 3:
                P.box("집_기왓골", x - .55, x + .55, H + 1.5 + i * 1.9, H + 3.45 + i * 1.9, -d - .35, d + .35, "tile" if c == "tileD" else "tileD", "Slate", hit=False)
    P.box("집_용마루", -19.4, 19.4, H + 10.6, H + 11.8, -1.6, 1.6, "brickD", "Slate")
    P.put("집_지붕 때움", (9, .5, 7), (14, H + 6.2, -14.6), "woodL", "WoodPlanks", (-27, 0, 4), hit=False)
    P.box("집_굴뚝", 19, 23.4, 1, H + 14, 8, 12.4, "brickD", "Brick")
    P.box("집_굴뚝갓", 18.4, 24, H + 14, H + 15.2, 7.4, 13, "stoneD", "Slate", steam=.8)
    P.put("집_차양", (17, .5, 8), (0, 12.8, -D - 4.2), "cloth", "Fabric", (-14, 0, 0), hit=False)
    for x in (-6.8, -2.3, 2.3, 6.8):
        P.put("집_차양 줄", (1.7, .56, 8.02), (x, 12.82, -D - 4.2), "marble", "Fabric", (-14, 0, 0), hit=False)
    for x in (-8, 8):
        P.put("집_차양 기둥", (11.6, .8, .8), (x, 6.2, -D - 7.8), "woodD", "Wood", (0, 0, 90), shape="Cylinder")
    P.put("집_간판대", (.6, .6, 6), (17, 13.4, -D - 2.8), "iron", "Metal")
    P.put("집_간판", (.7, 5, 5), (17, 10.2, -D - 3.4), "woodD", "WoodPlanks")
    for sx in (-.5, .5):                                                                   # 간판 그림: 돛단배
        P.put("집_간판 배", (.3, .9, 3.2), (17 + sx, 8.9, -D - 3.4), "bronze", "Metal", hit=False)
        P.put("집_간판 돛", (.3, 2.2, 1.8), (17 + sx, 10.7, -D - 3.1), "marble", "Fabric", hit=False)
    P.box("안_카운터", -4, 14, 1.2, 4.4, 5, 7.6, "wood", "WoodPlanks")
    P.box("안_카운터판", -4.6, 14.6, 4.4, 5, 4.4, 8.2, "woodL", "WoodPlanks")
    P.box("안_난로", 15, 26, 1.2, 9, 11, 16, "stoneD", "Slate")
    P.box("안_난로속", 17.4, 23.6, 1.4, 5.6, 10.6, 14, "charL", "Slate", hit=False)
    P.box("안_난로불", 18.4, 22.6, 1.6, 3.6, 10.2, 12, "lavaH", "Neon", hit=False, light=FIRE + [34, 1.6])
    for y in (4, 7.4, 10.8):
        P.box("안_선반", -4, 12, y, y + .5, 13.4, 16, "woodD", "Wood")
    for x, y, c in ((-2.5, 4.5, "brickL"), (0, 4.5, "bronzeD"), (3, 4.5, "brick"), (6.5, 4.5, "cloth"), (-1, 7.9, "marble"), (4, 7.9, "brickL"), (9, 7.9, "bronzeD"), (1.5, 11.3, "brick"), (8, 11.3, "woodL")):
        P.box("안_단지", x - .9, x + .9, y, y + 2, 14, 15.6, c, "Slate", hit=False)
    P.box("안_탁자", -22, -12, 4, 4.7, -6, 2, "woodL", "WoodPlanks")
    for x, z in ((-21, -5), (-13, -5), (-21, 1), (-13, 1)):
        P.box("안_탁자다리", x - .5, x + .5, 1.2, 4, z - .5, z + .5, "woodD", "Wood")
    P.box("안_해도", -20.6, -13.6, 4.7, 4.85, -5, 1, "marble", "Fabric", hit=False)
    P.box("안_침상", -25, -12, 1.2, 3, 9, 15, "woodD", "WoodPlanks")
    P.box("안_담요", -24.6, -15, 3, 3.6, 9.3, 14.7, "clothD", "Fabric")
    P.put("안_등", (1.4, 1.8, 1.4), (0, 11.4, -2), "glass", "Neon", hit=False, light=[255, 190, 120, 30, 1.2])
    P.put("안_등줄", (.2, 2.6, .2), (0, 13.6, -2), "iron", "Metal", hit=False)


def signpost(P, arms):
    """갈림길 표지: arms = [(가리키는 방향, 높이, 길이)]"""
    P.put("표지_밑", (2.6, .9, 2.6), (0, .4, 0), "stoneD", "Slate")
    P.put("표지_기둥", (1, 9.4, 1), (0, 5, 0), "woodD", "Wood")
    for yaw, y, L in arms:
        P.push(0, y, 0, yaw)
        P.put("표지_팔", (.5, 1.5, L), (.75, 0, -L / 2 + .6), "woodL", "WoodPlanks")
        P.put("표지_끝", (.5, 1.06, 1.06), (.75, 0, -L + .6), "woodL", "WoodPlanks", (45, 0, 0), hit=False)
        P.pop()


def hand(P):
    """부러진 콜로수스의 손: 첫 모퉁이의 볼거리"""
    c, m = "bronzeD", "CorrodedMetal"
    P.put("손_손목", (9, 8, 9), (0, 2.6, 8), c, m, (-24, 0, 0))
    P.put("손_손목띠", (10.4, 2.4, 10.4), (0, 3.6, 10.4), "bronze", "Metal", (-24, 0, 0))
    P.put("손_바닥", (12.6, 12.4, 5), (0, 9.4, 1.6), c, m, (-16, 0, 0))
    for x, h1, h2, lean in ((-4.9, 6, 4, -6), (-1.6, 7, 5, -2), (1.7, 7.4, 4.4, 2), (4.8, 6, 3, 7)):
        P.put("손_손가락", (2.8, h1, 3.2), (x * 1.06, 18.4, -1.6), c, m, (-26, 0, -lean))
        if x != 1.7:                                                                         # 하나는 부러졌다
            P.put("손_손가락", (2.5, h2, 2.8), (x * 1.16, 22.6, -5), c, m, (-62, 0, -lean))
    P.put("손_엄지", (3.2, 7, 3.4), (-8, 10.6, 1), c, m, (-20, 0, 38))
    P.put("손_재", (10, .5, 4), (0, 15.9, 1.4), "cap", "Sand", (-16, 0, 0), hit=False)
    P.put("손_부러진 조각", (2.4, 4.6, 2.6), (8, 1, -4), c, m, (80, 34, 0))


def marker(P):
    """순간이동 표지: 네모 단 + 불"""
    P.put("표지단", (9, 1, 9), (0, .4, 0), "stoneD", "Slate")
    P.put("표지단", (6.4, 1, 6.4), (0, 1.3, 0), "stone", "Slate")
    P.put("표지석", (2.6, 9, 2.6), (0, 6.2, 0), "col1")
    P.put("표지석_띠", (3, .6, 3), (0, 8.4, 0), "bronze", "Metal")
    P.put("표지석_불", (1.3, 1.6, 1.3), (0, 11.5, 0), "lavaH", "Neon", (0, 45, 0), hit=False, light=[255, 170, 90, 30, 1.5])
    for x, z in ((-3.6, -3.6), (3.6, -3.6), (-3.6, 3.6), (3.6, 3.6)):
        P.put("표지_모서리", (1.2, 3, 1.2), (x, 2, z), "col0")


def crane(P):
    """부두 기중기: 나무 팔과 도르래, 매달린 짐"""
    P.put("기중기_밑", (7, 1.4, 7), (0, .7, 0), "stoneD", "Slate")
    P.put("기중기_기둥", (2, 17, 2), (0, 9.5, 0), "woodD", "Wood")
    for a, b in ((-1, 0), (1, 0), (0, 1)):
        P.put("기중기_버팀", (1, 8.6, 1), (a * 2.3, 4.6, b * 2.3), "wood", "Wood", (-b * 28, 0, a * 28))
    P.put("기중기_팔", (1.5, 1.6, 22), (0, 20, -6.6), "wood", "Wood", (14, 0, 0))
    P.put("기중기_당김", (.5, .5, 12.6), (0, 19.2, 5.2), "rope", "Fabric", (-34, 0, 0), hit=False)
    P.put("기중기_추", (4, 3.6, 3.4), (0, 14.4, 9.6), "col2")
    P.put("기중기_도르래", (.9, 2.4, 2.4), (0, 22, -16.6), "iron", "Metal", shape="Cylinder")
    P.put("기중기_줄", (.35, 10.4, .35), (0, 16.4, -17), "rope", "Fabric", hit=False)
    P.push(0, 7.4, -17, 18)
    crate(P, 4)
    P.pop()


def ruin(P, walls, cols, bits):
    """무너진 창고: 벽은 조각마다 높이가 다르다. 밑단 돌 + 벽돌 + 남은 처마돌"""
    T = 2.4
    P.box("폐허_바닥", -20, 20, -1, .35, -20 if walls[0][1] < 22 else -29, 20, "stoneD", "Slate")
    for ax, at, pieces in walls:
        for i, (a, b, h) in enumerate(pieces):
            def bx(name, g, y0, y1, color, mat, cut=0.0):
                r = (a + cut, b - cut, at - T / 2 - g, at + T / 2 + g)
                P.box(name, *((r[0], r[1], y0, y1, r[2], r[3]) if ax == "x" else (r[2], r[3], y0, y1, r[0], r[1])), color, mat)
            low = min(2.6, h)
            bx("폐허_밑단", .5, -2, low, "stoneD", "Slate")
            if h > 2.6:
                bx("폐허_벽", (0, .16, -.12)[i % 3], low, h, ("brickD", "brick", "brickD")[i % 3], "Brick")
            if h > 18:
                bx("폐허_처마돌", .7, h - 1.6, h + .3, "stone", "Slate", .4)
            elif h > 8:
                bx("폐허_재", .2, h - .1, h + .5, "cap", "Sand", .5)
    for x, z, h in cols:
        P.box("폐허_주춧돌", x - 2, x + 2, 0, 1.4, z - 2, z + 2, "stone", "Slate")
        P.put("폐허_기둥", (h, 2.8, 2.8), (x, h / 2 + 1.2, z), "stoneL", "Slate", (0, 0, 90), shape="Cylinder")
        if h > 12:
            P.box("폐허_기둥머리", x - 2.1, x + 2.1, h + 1, h + 2.6, z - 2.1, z + 2.1, "stone", "Slate")
    for x, z, w, h, d, yaw, tilt in bits:
        P.put("폐허_조각", (w, h, d), (x, h * .34, z), "brick", "Brick", (tilt, yaw, tilt * .7))
        P.put("폐허_부스러기", (w * .42, h * .5, d * .4), (x + w * .62, h * .16, z + d * .5), "stoneD", "Slate", (0, yaw + 34, 8))


def clump(P, cells, k, h, base):
    """기둥 덩어리. base = 묻힌 깊이"""
    for x, z, w, d, q, t in cells:
        H = h * q
        P.box("덩이", (x - w / 2) * k, (x + w / 2) * k, -base, H, (z - d / 2) * k, (z + d / 2) * k, ("col0", "col1", "col2", "col3")[t], "Basalt")
        if H > 14:                                                                        # 마디 하나
            y = H * (.34, .52, .44, .63)[t]
            P.box("덩이", (x - w / 2) * k - .3, (x + w / 2) * k + .3, -base, y, (z - d / 2) * k - .3, (z + d / 2) * k + .3, ("col1", "col2", "col1", "col0")[t], "Basalt")
        P.box("덩이_재", (x - w / 2) * k + .4, (x + w / 2) * k - .4, H, H + .5, (z - d / 2) * k + .4, (z + d / 2) * k - .4, "cap", "Sand", hit=False)


def beacon(P):
    """봉화탑: 배가 나루를 찾는 불. 네모 탑 세 층 + 쇠 바구니"""
    for y0, y1, w, c in ((-3, 3, 11, "stoneD"), (3, 20, 8.4, "brickD"), (20, 22, 9.8, "stone"), (22, 37, 6.8, "brick"), (37, 39, 9.2, "stone"), (39, 40.2, 10.4, "stoneL")):
        P.box("봉화_몸", -w, w, y0, y1, -w, w, c, "Brick" if "brick" in c else "Slate")
    for s in (-1, 1):
        for t in (-1, 1):
            P.box("봉화_모서리", s * 8.2 - 1.2, s * 8.2 + 1.2, 3, 20.4, t * 8.2 - 1.2, t * 8.2 + 1.2, "stone", "Slate")
            P.box("봉화_모서리", s * 6.6 - 1, s * 6.6 + 1, 22, 37.4, t * 6.6 - 1, t * 6.6 + 1, "stone", "Slate")
            P.box("봉화_난간", s * 9 - .8, s * 9 + .8, 40.2, 44, t * 9 - .8, t * 9 + .8, "col1")
    for a in (-1, 1):
        P.box("봉화_난간살", -9, 9, 42.6, 43.4, a * 9 - .3, a * 9 + .3, "iron", "Metal")
        P.box("봉화_난간살", a * 9 - .3, a * 9 + .3, 42.6, 43.4, -9, 9, "iron", "Metal")
    P.box("봉화_문", -2.6, 2.6, 3, 11, -8.9, -8.2, "woodD", "WoodPlanks")
    P.box("봉화_문틀", -3.6, 3.6, 11, 12.4, -9.3, -8.2, "stone", "Slate")
    for y in (14.5, 28, 33):
        P.box("봉화_창", -1, 1, y, y + 3, -8.75 if y < 20 else -7.1, -8.3 if y < 20 else -6.6, "charL", "Slate", hit=False)
    P.put("봉화_깃발", (5.4, 12, .35), (0, 29.5, -7.4), "cloth", "Fabric", (2, 0, 0), hit=False)
    P.box("봉화_화로", -4.2, 4.2, 40.2, 43, -4.2, 4.2, "bronzeD", "Metal")
    P.box("봉화_화로테", -5, 5, 43, 44, -5, 5, "bronze", "Metal")
    P.box("봉화_숯", -4.2, 4.2, 43.9, 44.5, -4.2, 4.2, "lava", "Neon", hit=False)
    for x, y, z, w, h, yaw in ((0, 47.4, 0, 3.6, 6.4, 12), (1.9, 46.2, .9, 2.2, 4, 40), (-1.8, 46, -1, 2.4, 3.8, -22)):
        P.put("봉화_불", (w, h, w), (x, y, z), "lavaH", "Neon", (0, yaw, 6), hit=False, **(dict(light=FIRE + [60, 3], fire=[10, 14]) if x == 0 else {}))
    for x, z, w, h, d, yaw in ((13, 3, 6, 3, 5, 20), (12, 9, 4, 2, 4, -30), (-13, -4, 5, 2.4, 6, 12)):
        P.put("봉화_돌더미", (w, h, d), (x, h * .35, z), "stoneD", "Slate", (5, yaw, 4))


def build(P, F, Z):
    """Z = geo_pilot(손 표)"""
    def at(x, z, yaw=0, dy=0.0):
        P.push(x, F.at(x, z) + dy, z, yaw)
    P.group = "폐허"
    for name, x, z, yaw, walls, cols, bits in Z.RUINS:
        at(x, z, yaw)
        ruin(P, walls, cols, bits)
        P.pop()
    at(*Z.BEACON)
    beacon(P)
    P.pop()
    P.group = "덩이"
    for kind, x, z, yaw, k, h in Z.CLUMPS:
        y = F.at(x, z)
        P.push(x, y, z, yaw)
        clump(P, Z.CLUMP[kind], k, h, 30 if y < 0 else 5)
        P.pop()
    P.group = "등불"
    for x, z, yaw in Z.LAMPS:
        at(x, z, yaw)
        lamp(P)
        P.pop()
    P.group = "잔해"
    for x, z, L, w, yaw, tilt, sink, tone in Z.FALLEN:
        at(x, z, yaw)
        P.put("쓰러진 기둥", (L, w, w), (0, w / 2 - sink, 0), Z.TONE[tone], "Basalt", (6, 0, tilt))
        P.put("재", (L * .8, .4, w * .7), (.4, w - sink + .05, 0), "cap", "Sand", (6, 0, tilt), hit=False)
        P.put("부러진 토막", (w * .9, w * .86, w * .94), (L / 2 + w * .9, w * .3, w * .3), Z.TONE[(tone + 1) % 4], "Basalt", (14, 32, 8))
        P.pop()
    for x, y, z, L, w, yaw, tilt, tone in Z.SPANS:
        P.push(x, y, z, yaw)
        P.put("걸린 기둥", (w, w, L), (0, 0, 0), Z.TONE[tone], "Basalt", (tilt, 0, 4))
        P.put("재", (w * .7, .5, L * .8), (0, w / 2 + .1, 0), "cap", "Sand", (tilt, 0, 4), hit=False)
        P.pop()
    for x, z, h, w, yaw, lean in Z.SHARDS:
        at(x, z, yaw)
        shard(P, h, w, lean)
        P.pop()
    P.group = "나무"
    for x, z, h, yaw, kind in Z.TREES:
        at(x, z, yaw)
        tree(P, h, kind)
        P.pop()
    P.group = "김"
    for x, z, s in Z.VENTS:
        at(x, z, x % 50)
        vent(P, s)
        P.pop()
    P.group = "찌꺼기"
    for x, z, s, yaw in Z.DREGS:
        at(x, z, yaw)
        dreg(P, s)
        P.pop()
    P.group = "나루"
    for f, x, y, z, yaw in ((pier, -640, 0, -2080, 0), (ferry, -614, 0, -2036, 0), (hull, -768, 5, -2098, 4), (house, -538, 8, -2210, 90), (crane, -600, 8.3, -2074, 150), (mouth, -640, 8, -2316, 0)):
        P.push(x, y, z, yaw)
        f(P)
        P.pop()
    for x, z, s, yaw, y in Z.CRATES:
        at(x, z, yaw, y)
        crate(P, s)
        P.pop()
    for x, z in Z.BARRELS:
        at(x, z)
        barrel(P)
        P.pop()
    for x, z, lie, yaw in Z.AMPHORAE:
        at(x, z, yaw)
        amphora(P, lie)
        P.pop()
    for x, z, yaw, arms in Z.SIGNS:
        at(x, z, yaw)
        signpost(P, arms)
        P.pop()
    at(*Z.MARKER)
    marker(P)
    P.pop()
    P.group = "협곡볼거리"
    at(*Z.HAND)
    hand(P)
    P.pop()
    for name, size, pos, color, mat, r, extra in Z.SPECIAL:
        P.put(name, size, pos, color, mat, r, **extra)
