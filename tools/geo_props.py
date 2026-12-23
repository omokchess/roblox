# -*- coding: utf-8 -*-
"""geo_props.py — 지열지대 시범 구역의 물건(손 표는 geo_pilot.py, 여기는 하나하나의 생김새). 앞 = -z, 원점 = 바닥 가운데."""
import math

FIRE = [255, 150, 64]


# 블렌더 길·광장 틀(models/kalodor_street.py)의 안 보이는 부딪힘 상자: (x0, x1, 밑, 위, z0, z1), 배율 1 일 때
HIT = {
    "S_Lamp": [(-1.5, 1.5, -.5, 7.4, -1.5, 1.5)], "S_Tree_A": [(-1.2, 1.2, -1, 16, -1.2, 1.2)], "S_Tree_B": [(-1.6, 1, -1, 13, -1.2, 1.2)], "S_Tree_C": [(-1.4, 1.4, -1, 12, -1.4, 1.4)],
    "S_Column_Full": [(-1.6, 1.6, -1, 17.4, -1.6, 1.6)], "S_Column_High": [(-1.6, 1.6, -1, 13.6, -1.6, 1.6), (2.8, 6.4, 0, 2.1, .8, 4)], "S_Column_Mid": [(-1.6, 1.6, -1, 10, -1.6, 1.6), (2.1, 5.7, 0, 2.1, .2, 3.4)], "S_Column_Stub": [(-1.7, 1.7, -1, 5.4, -1.7, 1.7)],
    "S_Column_Beam": [(-8.8, 8.8, 0, 1.9, -1.6, 1.6)], "S_Beam_Half": [(-4.3, 1.9, 0, 1.9, -1.6, 1.6)], "S_Column_Fallen": [(-6.4, 5.3, 0, 2.3, -1.3, 1.9), (-9.7, -6.4, -.5, 1.3, -.8, 2.4)], "S_Drum": [(-1.7, 1.7, 0, 2.2, -1.2, 1.2)],
    "S_Rail_Post": [(-1.3, 1.3, -1, 5, -1.3, 1.3)], "S_Rail_Post_Broken": [(-1.3, 1.3, -1, 2.6, -1.3, 1.3)], "S_Bridge_Rail": [(-20, 20, -.2, 3.4, -.8, .8)],
    "S_Planter": [(-6, 6, -.6, 1.75, -4, 4)], "S_Planter_Long": [(-7, 7, -.6, 1.75, -3.8, 3.8)], "S_Bench": [(-4.1, 4.1, 0, 2.3, -1.2, 1.2)], "S_Cart": [(-4.2, 4.2, .2, 4.8, -3.2, 3.2)], "S_Cart_Full": [(-4.2, 4.2, .2, 4.8, -3.2, 3.2)],
    "S_Crate": [(-1.8, 1.8, 0, 3.6, -1.8, 1.8)], "S_Crate_Stack": [(-3.7, 3.6, 0, 3.4, -1.6, 2.1), (-.4, 2.8, 3.4, 6.5, -1.3, 1.9)], "S_Barrel": [(-1.1, 1.1, 0, 3.6, -1.1, 1.1)], "S_Amphora": [(-.8, .8, 0, 3.6, -.8, .8)], "S_Amphora_Lying": [(-2, 2.2, 0, 1.6, -.8, .8)], "S_Amphora_Group": [(-2.7, 2.4, 0, 3, -1.7, 1.9)],
    "S_Tent": [*((x - .3, x + .3, 0, h, z - .3, z + .3) for x in (-6.2, 6.2) for z, h in ((-4.8, 7), (4.8, 9))), (-4.5, 3.7, 0, 2.75, -1.4, 1.4)], "S_Woodpile": [(-2.5, 2.5, 0, 4, -4.3, 4.3)],
    "S_Scaffold": [*((x - .4, x + .4, 0, 16, z - .4, z + .4) for x in (-11.5, 0, 11.5) for z in (-3.4, 0)), (-12.6, 12.6, 6.9, 7.2, -3.7, 0), (-2.4, 12.2, 13.1, 13.4, -3.7, 0)],
    "S_Banner_Pole": [(-.4, .4, 0, 16, -.4, .4)], "S_Signpost": [(-.8, .8, 0, 9.6, -.8, .8)], "S_Bollard": [(-1.3, 1.3, 0, 3, -1.3, 1.3)],
    "S_Marker": [(-4.5, 4.5, -.6, .95, -4.5, 4.5), (-3.3, 3.3, .95, 1.85, -3.3, 3.3), (-1.5, 1.5, 1.8, 10.3, -1.4, 1.4)],
    "S_Statue_Base": [(-4.5, 4.5, -1, .9, -4.5, 4.5), (-3.9, 3.9, .9, 2.1, -3.9, 3.9), (-3.2, 3.2, 2.1, 8.6, -3.2, 3.2)], "S_Well": [(-3, 3, 0, 2.5, -2.6, 2.6), (-3.6, -2.6, 0, 7.6, -.4, .4), (2.6, 3.6, 0, 7.6, -.4, .4)],
    "S_Fountain": [(-6.5, 6.5, 0, 2.3, -2.6, 2.6), (-2.6, 2.6, 0, 2.3, -6.5, 6.5), (-4.8, 4.8, 0, 2.3, -4.8, 4.8), (-1.2, 1.2, 2.3, 8, -1.2, 1.2)],
    "S_Hearth": [(-17, 17, -1, 1.05, -17, 17), (-13.7, 13.7, 1, 2.05, -13.7, 13.7), (-10.5, 10.5, 2, 3.05, -10.5, 10.5), (-7.9, 7.9, 3, 9.4, -7.9, 7.9), (-8.6, 8.6, 9.4, 12.5, -8.6, 8.6), *((a * 12 - 1.9, a * 12 + 1.9, 2, 14.2 + a + b, b * 12 - 1.9, b * 12 + 1.9) for a in (-1, 1) for b in (-1, 1))],
    "S_Gate": [(-13.2, -8.7, -2, 21, -5.6, 5.6), (8.7, 13.2, -2, 21, -5.6, 5.6), (-13.2, 3, 20.4, 27.4, -5, 5), (3, 7.5, 20.4, 25, -5, 5), (7.5, 13.2, 20.4, 22, -5, 5), (-27.4, -13.2, -2, 30.4, -7.4, 7.4),
               (13.2, 20, -2, 18.6, -.4, 7), (13.2, 20, -2, 13.6, -7, -.5), (20, 26.8, -2, 8.8, -7, 0), (20, 26.8, -2, 5.4, 0, 7), (27.4, 31.6, -.5, 2.6, -5.7, -2.3), (23.4, 26.6, -.5, 1.8, -11.2, -8.8)],
    "S_Arch_Triumph": [*((a * p if a > 0 else -q, a * q if a > 0 else -p, -1, h, -d, d) for a in (-1, 1) for p, q, h, d in ((5.04, 9.6, 24, 5.4), (14.4, 19.2, 24, 5.4), (6.1, 9.1, 24, 7.4), (15.7, 18.7, 12, 7.4))), (-13.4, 19.2, 18, 27, -6, 6), (-7.4, 18.4, 27, 34.6, -5.4, 5.4)],
    "S_Beacon": [(-11, 11, -3, 1.1, -11, 11), (-10, 10, 1.1, 2.7, -10, 10), (-8.4, 8.4, 2.7, 20.4, -8.4, 8.4), (-10, 10, 20.4, 22.3, -10, 10), (-6.8, 6.8, 22.3, 37, -6.8, 6.8), (-8.4, 8.4, 37, 38.9, -8.4, 8.4), (-4.6, 4.6, 38.9, 44, -4.6, 4.6)],
    "S_Gatepost": [(-8.8, 8.8, -6, 2, -8.8, 8.8), (-8.3, 8.3, 2, 7.6, -8.3, 8.3), (-6.2, 6.2, 7.6, 58, -6.2, 6.2), (-8.2, 8.2, 58, 65, -8.2, 8.2)],
}
HIT["S_Tent_Gold"] = HIT["S_Tent"]


def street(P, name, x=0, y=0, z=0, yaw=0, s=1):
    """블렌더 틀 하나 + 안 보이는 부딪힘 상자(HIT 에 없는 틀은 틀만)"""
    s = round(s, 3)
    P.kit(name, x, y, z, yaw, s)
    P.push(x, y, z, yaw)
    for b in HIT.get(name, ()):
        P.box("막이", *(v * s for v in b), "stone", "SmoothPlastic", t=1.0)
    P.pop()


def roman_column(P, top, whole, yaw=0):
    """꼭대기 높이 top 의 기둥. 성한 것은 높이에 맞춘 배율, 부러진 것은 가장 가까운 틀(.85~1.2)"""
    if whole:
        return street(P, "S_Column_Full", yaw=yaw, s=top / 17.4)
    h, n = min(((14.6, "High"), (11, "Mid"), (6.4, "Stub")), key=lambda v: abs(math.log(top / v[0])))
    street(P, "S_Column_" + n, yaw=yaw, s=max(.85, min(1.2, top / h)))


def lamp(P):
    """길가 청동 화로 등"""
    street(P, "S_Lamp")
    P.put("등_불", (.6, .8, .6), (0, 7.8, 0), "lavaH", "Neon", hit=False, t=1.0, light=FIRE + [34, 1.7], fire=[4, 8])


def tree(P, h, kind):
    """타 버린 고목 셋(가지 많은 것 · 기운 것 · 굵은 그루)"""
    street(P, "S_Tree_" + "ABC"[kind], s=h / 22)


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
    street(P, "S_Crate", s=s / 3.6)


def barrel(P, h=3.6, r=2.4):
    street(P, "S_Barrel", s=h / 3.6)


def amphora(P, lie=False):
    street(P, "S_Amphora_Lying" if lie else "S_Amphora")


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


def pier(P):
    """돌 부두와 나무 잔교. 원점 = (-640, 0, -2080), 남쪽 바다로 뻗는다(+z)"""
    for x, w, z, d, y, c in ((-44, 30, 2, 20, 8.3, "stoneD"), (-17, 22, 3, 22, 8.5, "stone"), (0, 12, 2, 20, 8.35, "stoneL"), (16, 20, 3, 22, 8.5, "stone"), (41, 28, 2, 20, 8.25, "stoneD")):
        P.box("부두_윗돌", x - w / 2, x + w / 2, y - 2, y, z - d / 2 - 2, z + d / 2, c, "Slate")
    for i, (x, w, d) in enumerate(((-52, 13, 17.4), (-38, 13.6, 17.9), (-24, 12.6, 18.8), (-11, 12.4, 19.2), (2, 12.8, 18.6), (15, 12.6, 19.3), (28, 12.4, 18.5), (41, 12.8, 17.8), (52, 8.6, 17.3))):
        P.box("부두_벽", x - w / 2, x + w / 2, -28, 6.6, -10, d - 6.5, ("stoneD", "basaltL", "stoneD", "stone")[i % 4], "Slate")
        P.box("부두_턱", x - w / 2 + 1, x + w / 2 - 1, -5, 1.4, 2, d - 5.4, "basaltM", "Slate")
    for x, z in ((-50, 8), (-33, 9), (33, 9), (49, 8)):                                   # 배 묶는 돌
        street(P, "S_Bollard", x, 8.35, z, x * 3)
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
    from geo_shops import doorway, furn, lining, planks, window                                             # (geo_shops 가 이 파일을 쓰므로 여기서 부른다)
    W, D, H, T = 28, 18, 15, 2
    P.box("집_기단", -W - 2, W + 2, -2, 1, -D - 2, D + 2, "stoneD", "Slate")
    P.box("집_디딤", -8, 8, -2, .5, -D - 7, -D - 1.5, "stone", "Slate")
    planks(P, W - T, D - T, 1.25)
    for x0, x1 in ((-W, -20), (-13, -5), (5, 13), (20, W)):                                # 벽: 앞은 문(폭 10, 높이 10)과 창 둘
        P.box("집_벽", x0, x1, 1, H, -D, -D + T, "brick", "Brick")
    P.box("집_벽", -5, 5, 11, H, -D, -D + T, "brick", "Brick")
    for x0, x1 in ((-20, -13), (13, 20)):
        P.box("집_벽", x0, x1, 1, 4.6, -D, -D + T, "brick", "Brick")
        P.box("집_벽", x0, x1, 10.4, H, -D, -D + T, "brickD", "Brick")
        P.box("집_창턱", x0 - .5, x1 + .5, 4.2, 4.9, -D - .7, -D + T, "stone", "Slate")
        window(P, "H7", (x0 + x1) / 2, 4.9, -D + 1, 0, 7, 5.5)
        for xx in (x0 - 1.7, x1 + 1.7):
            P.box("집_덧창", xx - 1.6, xx + 1.6, 4.9, 10.4, -D - .5, -D + .1, "woodL", "WoodPlanks")
    P.box("집_벽", -W, W, 1, H, D - T, D, "brick", "Brick")
    for s in (-1, 1):
        x0, x1 = sorted((s * W, s * (W - T)))
        P.box("집_벽", x0, x1, 1, H, -D + T, -4, "brick", "Brick")
        P.box("집_벽", x0, x1, 1, H, 4, D - T, "brickD", "Brick")
        P.box("집_벽", x0, x1, 1, 5, -4, 4, "brick", "Brick")
        P.box("집_벽", x0, x1, 10.5, H, -4, 4, "brick", "Brick")
        window(P, "H8", s * (W - 1), 5, 0, -90 * s, 8, 5.5)
    for x in (-W, -20.6, -5.8, 5.8, 20.6, W):                                              # 붙임기둥
        P.box("집_기둥", x - 1.3, x + 1.3, 1, H, -D - .8, -D + 1, "stone", "Slate")
        P.box("집_기둥머리", x - 1.8, x + 1.8, H - 1.6, H, -D - 1.3, -D + 1, "stoneL", "Slate")
    for x in (-W, 0, W):
        P.box("집_기둥", x - 1.3, x + 1.3, 1, H, D - 1, D + .8, "stone", "Slate")
    P.box("집_문틀", -6.2, -5, 1, 11, -D - .6, -D + T + .2, "woodD", "Wood")
    P.box("집_문틀", 5, 6.2, 1, 11, -D - .6, -D + T + .2, "woodD", "Wood")
    P.box("집_문틀", -6.2, 6.2, 11, 12.3, -D - .6, -D + T + .2, "woodD", "Wood")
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
    P.box("집_굴뚝", 19, 23.4, 1, H + 14, 15, 19.4, "brickD", "Brick")
    P.box("집_굴뚝갓", 18.4, 24, H + 14, H + 15.2, 14.4, 20, "stoneD", "Slate", steam=.8)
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
    doorway(P, "나루집", "House", 0, -D + T / 2, 10, 9.7, (-W, W, 0, H, -D, D), 1.25, 1.1)
    lining(P, W, D, H, [(-5, 5, 1, 11), (-20, -13, 4.9, 10.4), (13, 20, 4.9, 10.4)], [(-4, 4, 5, 10.5)], (-21, -13, -5, 5, 13, 21), "stoneL", T, ((-2, -8, 8),))
    for n, x, z, yaw, k, y in (("Counter", 5, 6.4, 0, 1.2, 1.25), ("Fireplace", 21, 15.8, 0, 1.05, 1.25), ("Shelf_Harbor", 3.6, 15.8, 0, 1.0, 1.25), ("Shelf_Store", 12.2, 15.8, 0, 1.0, 1.25), ("Chart_Table", -18, -3.4, 0, 1.0, 1.25),
                            ("Bed", -23.6, 12.3, 0, 1.0, 1.25), ("Bed", -15, 12.3, 0, 1.0, 1.25), ("Chest", -10.6, 14.3, 0, .9, 1.25), ("Rug", -12, -9, 90, 1.0, 1.25), ("Table_Round", 11.2, -8.4, 0, .95, 1.25), ("Cargo_Pile", 21.6, -12.8, 0, 1.0, 1.25), ("Beam_Scale", 22.3, -4.6, 0, 1.0, 1.25), ("Oar_Rack", -4.6, 15.9, 0, 1.0, 1.25), ("Pack_Heap", -3, -3, 12, 1.0, 1.25), ("Anchor_Coil", -23.7, -13.8, 0, 1.0, 1.25),
                            ("Tapestry", -25.9, -9.6, -90, .9, 3), ("Tapestry", 25.9, 7.6, 90, .8, 3.4), ("Scroll_Rack", -25.9, 0, -90, .5, 1.25), ("Notice", 9, -15.4, 180, .7, 1.25), ("Oil_Lamp", -9.4, -14, 0, 1.0, 1.25),
                            ("Chandelier", -10, 1, 0, 1.0, 14.9), ("Chandelier", 12, -4, 0, 1.0, 14.9),
                            ("Wall_Map", -19.4, 15.9, 0, 1.1, 3.2), ("Wall_Pegs", -25.9, 6.6, -90, 1.0, 1.25), ("Broom_Corner", 25.2, 12.2, 90, 1.0, 1.25), ("Wall_Shelf", 25.9, -6.8, 90, 1.0, 1.25), ("Sconce", -8, -2.7, 0, 1.0, 8), ("Sconce", 8, -2.7, 0, 1.0, 8), ("Sconce", -11.6, 15.9, 0, 1.0, 8),
                            ("Lantern_Hang", -18, -3.4, 0, 1.1, 13.9), ("Lantern_Hang", 5, 9.6, 0, 1.1, 13.9), ("Lantern_Hang", 20.8, -9, 0, 1.1, 13.9), ("Mat", 0, -13.4, 0, 1.4, 1.25), ("Mat", -19.3, 7, 0, .9, 1.25), ("Floor_Wear_A", 3, -4.4, 0, 1.0, 1.25), ("Floor_Wear_B", -4.6, 9, 90, 1.0, 1.25), ("Floor_Ash", 21, 10.6, 0, 1.1, 1.25),
                            ("Plaster_Patch", -25.9, -12.4, -90, .8, 10), ("Plaster_Patch", 25.9, 11.6, 90, .8, 9.4), ("Sill_Bottles", -16.5, -15.7, 0, 1.1, 5.0), ("Sill_Candle", 16.5, -15.7, 0, 1.1, 5.0), ("Sill_Herbs", -25.7, 0, 90, 1.1, 5.1), ("Sill_Bottles", 25.7, 0, -90, 1.1, 5.1)):
        furn(P, (n, x, z, yaw, k, y))
    P.box("안_난로불", 20.4, 21.6, 2.4, 2.7, 13.8, 14.8, "lavaH", "Neon", hit=False, light=FIRE + [34, 1.6])


def signpost(P, arms):
    """갈림길 표지: arms = [(가리키는 방향, 높이, 길이)]"""
    street(P, "S_Signpost")
    for yaw, y, L in arms:
        P.kit("S_Sign_Arm", 0, y, 0, yaw, round(L / 6.5, 3))


def hand(P):
    """첫 모퉁이의 볼거리: 빈 석상 받침과 부러진 기둥 둘(옛 청동 손은 뼈처럼 보여 지웠다)"""
    street(P, "S_Statue_Base", 0, 0, 3, 0, 1.25)
    street(P, "S_Column_High", -10, 0, 8, 180)
    street(P, "S_Column_Stub", 9.6, 0, 7, 90, 1.1)
    street(P, "S_Drum", 8.4, 0, -2.4, 34)


def marker(P):
    """순간이동 표석: 문자가 빛나는 검은 선돌"""
    street(P, "S_Marker")
    P.put("표지석_불", (.8, 1, .8), (0, 11, 0), "lavaH", "Neon", hit=False, t=1.0, light=[255, 170, 90, 30, 1.5])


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
    """봉화탑: 배가 나루를 찾는 불. 벽돌 세 층 + 청동 화로"""
    street(P, "S_Beacon")
    P.put("봉화_불", (1, 1, 1), (0, 46.4, 0), "lavaH", "Neon", hit=False, t=1.0, light=FIRE + [60, 3], fire=[10, 14])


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
    for f, x, y, z, yaw in ((pier, -640, 0, -2080, 0), (ferry, -614, 0, -2036, 0), (house, -538, 8, -2210, 90), (crane, -600, 8.3, -2074, 150), (mouth, -640, 8, -2316, 0)):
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
