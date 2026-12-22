# -*- coding: utf-8 -*-
"""geo_shops.py — 아랫도시에 돌아온 사람들이 고쳐 쓰는 집 다섯(대장간·여관·약방·잡화점·금고)과 쉼터(2026-12-23). 앞 = -z, 원점 = 바닥 가운데(땅 높이 0).
로마 벽돌 폐허를 널빤지·쇠로 때운 모습. 문 폭 8·높이 10, 안은 R6 둘이 엇갈린다. 집마다 윤곽이 다르다."""
from geo_props import FIRE, amphora, barrel, crate


def shell(P, W, D, H, doors=(0,), wins=(), wall="brick", back_wins=(), T=2.0, floor="woodD"):
    """벽 상자: W·D = 반 폭·반 깊이. doors/wins = 앞벽의 가운데 x (문 폭 8, 창 폭 6)"""
    P.box("집_기단", -W - 2, W + 2, -2, .9, -D - 2, D + 2, "stoneD", "Slate")
    for d in doors:
        P.box("집_디딤", d - 7, d + 7, -2, .45, -D - 5.5, -D - 1.6, "stone", "Slate")
    P.box("집_바닥", -W + T, W - T, .5, 1.1, -D + T, D - T, floor, "WoodPlanks")
    holes = sorted([(d - 4, d + 4, 1, 11) for d in doors] + [(w - 3, w + 3, 4.6, 10.2) for w in wins])
    x = -W
    for a, b, lo, hi in holes + [(W, W, 0, 0)]:
        if a - x > .1:
            P.box("집_벽", x, a, .9, H, -D, -D + T, wall, "Brick")
        if b > a:
            P.box("집_벽", a, b, hi, H, -D, -D + T, "brickD", "Brick")
            if lo > 2:
                P.box("집_벽", a, b, .9, lo, -D, -D + T, "brickD", "Brick")
                P.box("집_창턱", a - .5, b + .5, lo - .5, lo + .2, -D - .7, -D + T, "stone", "Slate")
                P.box("집_창살", (a + b) / 2 - .25, (a + b) / 2 + .25, lo, hi, -D + .7, -D + 1.2, "woodD", "Wood")
                P.box("집_창빛", a, b, lo, hi, -D + 1.25, -D + 1.45, "glass", "Neon", t=.25, hit=False)
            else:
                for s in (a - 1.1, b):
                    P.box("집_문틀", s, s + 1.1, .9, hi, -D - .6, -D + T + .2, "woodD", "Wood")
                P.box("집_문틀", a - 1.1, b + 1.1, hi, hi + 1.3, -D - .6, -D + T + .2, "woodD", "Wood")
        x = b
    P.box("집_벽", -W, W, .9, H, D - T, D, wall, "Brick")
    for s in (-1, 1):
        q = sorted((s * W, s * (W - T)))
        if back_wins:
            z0 = -D + T
            for w in list(back_wins) + [None]:
                z1 = D - T if w is None else w - 3
                P.box("집_벽", *q, .9, H, z0, z1, wall, "Brick")
                if w is not None:
                    P.box("집_벽", *q, .9, 4.6, w - 3, w + 3, "brickD", "Brick")
                    P.box("집_벽", *q, 10.2, H, w - 3, w + 3, "brickD", "Brick")
                    P.box("집_창빛", *sorted((s * (W - .9), s * (W - 1.1))), 4.6, 10.2, w - 3, w + 3, "glass", "Neon", t=.25, hit=False)
                    P.box("집_창살", *sorted((s * (W - .4), s * (W - .8))), 4.6, 10.2, w - .25, w + .25, "woodD", "Wood")
                    z0 = w + 3
        else:
            P.box("집_벽", *q, .9, H, -D + T, D - T, wall, "Brick")
    for x in (-W, W):
        for z in (-D, D):
            P.box("집_모서리", x - 1.4, x + 1.4, .9, H, z - 1.4, z + 1.4, "stone", "Slate")


def roof(P, W, D, y, steps, tone=("tileD", "tile")):
    """네모 기와 켜. steps = [(반 폭, 반 깊이)]"""
    P.box("집_처마", -W - 2.6, W + 2.6, y, y + 1.1, -D - 2.6, D + 2.6, "woodD", "Wood")
    for i, (w, d) in enumerate(steps):
        P.box("집_지붕", -w, w, y + 1.1 + i * 1.9, y + 3 + i * 1.9, -d, d, tone[i % 2], "Slate")
        for x in range(-int(w) + 2, int(w), 5):
            if (x + i) % 3:
                P.box("집_기왓골", x - .5, x + .5, y + 1.3 + i * 1.9, y + 3.35 + i * 1.9, -d - .35, d + .35, tone[(i + 1) % 2], "Slate", hit=False)
    return y + 1.1 + len(steps) * 1.9


def sign(P, x, z, y=11.5):
    P.put("간판대", (.6, .6, 5.6), (x, y + 2.8, z - 2.6), "iron", "Metal")
    P.put("간판", (.7, 4.8, 4.8), (x, y, z - 3), "woodD", "WoodPlanks")


def lampi(P, x, y, z, top):
    P.put("안_등", (1.4, 1.8, 1.4), (x, y, z), "glass", "Neon", hit=False, light=[255, 190, 120, 30, 1.2])
    P.box("안_등줄", x - .1, x + .1, y + .9, top, z - .1, z + .1, "iron", "Metal", hit=False)


def counter(P, x0, x1, z, d=2.6):
    P.box("안_카운터", x0, x1, 1, 4.2, z, z + d, "wood", "WoodPlanks")
    P.box("안_카운터판", x0 - .5, x1 + .5, 4.2, 4.8, z - .5, z + d + .5, "woodL", "WoodPlanks")


def shelf(P, x0, x1, z, goods, dz=2.4):
    for y in (3.6, 6.8, 10):
        P.box("안_선반", x0, x1, y, y + .45, z - dz, z, "woodD", "Wood")
    for x in (x0, x1):
        P.box("안_선반 기둥", x - .3, x + .3, 1, 11, z - dz, z, "woodD", "Wood")
    for x, lv, w, h, c in goods:
        P.box("안_물건", x - w / 2, x + w / 2, (4.05, 7.25, 10.45)[lv], (4.05, 7.25, 10.45)[lv] + h, z - dz + .4, z - .4, c, "Slate", hit=False)


def smithy(P):
    """대장간 46×40: 앞의 오른쪽 반은 벽이 없는 대장 마당, 굵은 굴뚝 하나"""
    shell(P, 23, 20, 14, doors=(-13,), wins=(-4.5,), back_wins=(2,))
    P.box("집_벽", 2, 23.4, 11.4, 14.2, -20.3, -17.8, "brickD", "Brick")
    top = roof(P, 23, 20, 14, [(22, 19), (20, 14.6), (17.6, 9.8), (15, 4.8)])
    P.box("굴뚝", 9, 20, .9, 34, 9, 19, "brickD", "Brick")
    P.box("굴뚝", 10, 19, 34, 40, 10, 18, "brick", "Brick")
    P.box("굴뚝갓", 8.6, 20.4, 40, 41.6, 8.6, 19.4, "stoneD", "Slate", steam=1.4)
    P.box("굴뚝불", 11, 18, 41.6, 42, 11, 17, "lavaD", "Neon", hit=False)
    P.box("화덕", 6, 21, 1, 5.4, 6, 12, "stoneD", "Slate")
    P.box("화덕숯", 8, 19, 5.3, 5.9, 7, 11.4, "lava", "Neon", hit=False, light=FIRE + [40, 2.2], fire=[7, 8])
    P.box("화덕갓", 5, 22, 10.4, 12, 5, 13, "stone", "Slate")
    P.box("모루밑", 4, 7.4, 1, 3.4, -4, -1, "woodD", "Wood")
    P.box("모루", 3, 8.4, 3.4, 5, -3.6, -1.4, "iron", "Metal")
    P.put("모루뿔", (2.6, 1, 1.4), (1.9, 4.6, -2.5), "iron", "Metal")
    P.box("담금통", 11, 15.4, 1, 4, -8, -4, "wood", "WoodPlanks")
    P.box("담금물", 11.5, 14.9, 3.4, 3.9, -7.5, -4.5, "sea", "Glass", hit=False)
    P.box("숫돌", 17, 19, 1, 5.2, -12, -7, "stone", "Slate")
    for x in (4, 13, 22):
        P.box("처마 기둥", x - .8, x + .8, .5, 11.6, -27.4, -25.8, "woodD", "Wood")
    P.put("차양", (24, .6, 9.4), (12.4, 12.5, -23.4), "clothD", "Fabric", (-10, 0, 0), hit=False)
    counter(P, -20, -9, 3)
    shelf(P, -20, -6, 17.6, [(-18, 0, 2.6, 1.6, "iron"), (-13, 0, 3.4, 1.2, "bronze"), (-8, 0, 2, 2, "iron"), (-17, 1, 4, 1, "bronzeD"), (-10, 1, 3, 1.8, "iron"), (-15, 2, 3, 1.6, "bronze"), (-9, 2, 2.4, 1.4, "bronzeD")])
    for i, (x, h, c) in enumerate(((-21.4, 7, "iron"), (-21.4, 6, "bronze"), (-21.4, 7.6, "iron"), (-21.4, 5.4, "bronzeD"))):       # 벽에 건 칼
        P.put("걸린 날", (.3, h, .9), (x + .8, 7.2, -11 + i * 3.4), c, "Metal", (0, 0, 0), hit=False)
        P.put("걸린 날 손잡이", (.4, .5, 2.4), (x + .8, 7.2 + h / 2 - 1.4, -11 + i * 3.4), "woodD", "Wood", hit=False)
    lampi(P, -13, 10, -6, 14)
    sign(P, -20.5, -20)
    P.put("간판 모루", (.3, 1.2, 3), (-20.95, 11.8, -23), "bronze", "Metal", hit=False)
    P.put("간판 모루", (.3, 1.4, 1.2), (-20.95, 10.6, -23), "bronze", "Metal", hit=False)
    for x, z in ((-1, -23), (26, -10), (27, -5)):
        P.push(x, 0, z, 20)
        crate(P, 3.4)
        P.pop()
    for dx, dz, y in ((0, 0, 0), (1.2, .2, 1.1), (.4, -.4, 2.2)):
        P.box("쇠막대", 25, 27.4, y, y + 1, 2 + dx, 14 + dx, "iron", "Metal")
    return top


def inn(P):
    """여관 48×40: 두 층, 앞에 나무 발코니, 지붕 위 물통"""
    shell(P, 24, 20, 27, doors=(0,), wins=(-15, -8.5, 8.5, 15), back_wins=(-6, 8))
    P.box("집_층띠", -25, 25, 13.2, 14.6, -21, 21, "stone", "Slate")
    P.box("안_천장", -22, 22, 13.4, 14.2, -18, 18, "woodD", "WoodPlanks")
    for x in (-15, -8.5, 0, 8.5, 15):
        P.box("윗창", x - 2.6, x + 2.6, 17.4, 23.4, -20.3, -19.9, "glass", "Neon", t=.2, hit=False)
        P.box("윗창틀", x - 3, x + 3, 23.4, 24.2, -20.7, -19.8, "woodD", "Wood")
        P.box("윗창살", x - .25, x + .25, 17.4, 23.4, -20.6, -20.2, "woodD", "Wood", hit=False)
    P.box("발코니", -21, 21, 13.8, 14.8, -26.4, -20.6, "woodL", "WoodPlanks")
    for x in (-20.4, -12.6, 12.6, 20.4):
        P.box("발코니 기둥", x - .7, x + .7, .4, 13.8, -26.2, -24.8, "woodD", "Wood")
    for x in range(-20, 21, 4):
        P.box("발코니 난간살", x - .3, x + .3, 14.8, 18, -26.3, -25.7, "woodD", "Wood")
    P.box("발코니 난간", -21, 21, 17.9, 18.6, -26.5, -25.5, "wood", "Wood")
    for x, c in ((-16, "cloth"), (-9, "marble"), (10, "clothD"), (16.4, "marble")):                                  # 널린 이불
        P.box("널린 천", x - 2.2, x + 2.2, 13.6, 18.8, -26.9, -26.6, c, "Fabric", hit=False)
    top = roof(P, 24, 20, 27, [(23, 19), (21, 15), (18.6, 10.8), (16, 6.4), (13.4, 2.4)])
    P.box("물통 받침", -20, -12, 28, 34, 8, 16, "woodD", "Wood")
    P.put("물통", (9, 9, 9), (-16, 38.5, 12), "wood", "WoodPlanks", (0, 0, 90), shape="Cylinder")
    P.put("물통 테", (.6, 9.4, 9.4), (-16, 36, 12), "iron", "Metal", (0, 0, 90), shape="Cylinder")
    P.put("물통 테", (.6, 9.4, 9.4), (-16, 41, 12), "iron", "Metal", (0, 0, 90), shape="Cylinder")
    P.box("굴뚝", 14, 19, .9, top + 5, 13, 18, "brickD", "Brick")
    P.box("굴뚝갓", 13.4, 19.6, top + 5, top + 6.2, 12.4, 18.6, "stoneD", "Slate", steam=1)
    counter(P, -20, -8, 8)
    shelf(P, -20, -7, 17.6, [(-18, 0, 1.6, 2.2, "brickL"), (-15, 0, 1.6, 2, "bronzeD"), (-11, 0, 2, 1.6, "marble"), (-17, 1, 1.6, 2, "cloth"), (-13, 1, 1.4, 2.4, "brickL"), (-9, 1, 2, 1.6, "bronze"), (-16, 2, 3, 1.6, "woodL"), (-10, 2, 1.8, 1.4, "brick")])
    P.box("난로", 12, 21, 1, 10, 13, 18, "stoneD", "Slate")
    P.box("난로불", 14, 19, 1.4, 4.2, 12.6, 15, "lavaH", "Neon", hit=False, light=FIRE + [34, 1.6], fire=[4, 6])
    for x, z in ((-13, -9), (11, -9), (12, 3)):
        P.box("안_탁자", x - 3.6, x + 3.6, 4, 4.7, z - 2.6, z + 2.6, "woodL", "WoodPlanks")
        P.box("안_탁자다리", x - .8, x + .8, 1, 4, z - .8, z + .8, "woodD", "Wood")
        for s in (-1, 1):
            P.box("안_긴의자", x - 3.4, x + 3.4, 1, 2.6, z + s * 4.2 - .8, z + s * 4.2 + .8, "wood", "WoodPlanks")
        P.box("안_잔", x - 1.4, x - .6, 4.7, 5.7, z - .6, z + .2, "bronze", "Metal", hit=False)
    lampi(P, -8, 10, -4, 13.4)
    lampi(P, 12, 10, -3, 13.4)
    sign(P, 6.4, -20.6, 9.4)
    P.put("간판 달", (.3, 2.6, 1.4), (5.95, 9.6, -24), "bronze", "Metal", hit=False)
    P.put("간판 침상", (.3, .9, 3.4), (5.95, 8, -23.6), "marble", "Fabric", hit=False)


def herb(P):
    """약방 40×36: 낮은 집, 지붕에 유리 온실"""
    shell(P, 20, 18, 13, doors=(4,), wins=(-12, -4.6, 13), wall="brickL", back_wins=(0,))
    P.box("집_처마", -22, 22, 13, 14.4, -20, 20, "stone", "Slate")
    P.box("온실 밑", -13, 13, 14.4, 16, -10, 12, "brickD", "Brick")
    for x in (-12.6, -4.2, 4.2, 12.6):
        P.box("온실 살", x - .4, x + .4, 16, 24.6, -9.8, 11.8, "bronzeD", "Metal")
    P.box("온실 유리", -12.4, 12.4, 16, 24, -9.4, 11.4, "sulfur", "Glass", t=.55)
    P.box("온실 머리", -13.4, 13.4, 24.4, 25.6, -10.4, 12.4, "bronze", "Metal")
    P.box("온실 머리", -9, 9, 25.6, 27, -6, 8, "bronzeD", "Metal")
    for x, z, w, h in ((-8, -4, 4, 5), (0, 2, 5, 6), (8, -3, 3.6, 4.4), (-7, 6, 4.4, 4), (7, 7, 4, 5.4)):
        P.box("온실 풀", x - w / 2, x + w / 2, 16, 16 + h, z - w / 2, z + w / 2, "herb", "Grass", hit=False)
    P.put("온실 빛", (2, 1, 2), (0, 22.6, 1), "glass", "Neon", hit=False, light=[210, 220, 120, 36, 1.2])
    P.put("차양", (13, .5, 7), (4, 12, -21.4), "herbD", "Fabric", (-14, 0, 0), hit=False)
    counter(P, -16, -2, 2)
    shelf(P, -17, 6, 15.6, [(-15, 0, 1.4, 2, "herb"), (-12.6, 0, 1.4, 1.8, "sulfur"), (-10, 0, 1.4, 2.2, "marble"), (-6, 0, 2, 1.6, "brickL"), (-2, 0, 1.4, 2, "abyss"), (2, 0, 1.6, 1.8, "herb"), (-14, 1, 1.4, 2, "cloth"), (-9, 1, 2, 1.8, "herbD"), (-4, 1, 1.4, 2.2, "sulfur"), (1, 1, 1.4, 2, "bronze"), (-12, 2, 3, 1.4, "woodL"), (-3, 2, 2, 1.8, "herb")])
    P.box("약절구대", 8, 16, 1, 4, 6, 11, "stoneD", "Slate")
    P.put("약절구", (2.6, 2, 2), (12, 5, 8.4), "stoneL", "Slate", (0, 0, 90), shape="Cylinder")
    for x in (-13, -9, -5, 9, 13):                                                                                     # 매달린 약초
        P.box("매단 약초", x - .7, x + .7, 8.4, 11.6, -3.4, -2, "herbD" if x % 2 else "herb", "Grass", hit=False)
    P.box("약초 줄", -16, 16, 11.6, 11.9, -2.8, -2.6, "rope", "Fabric", hit=False)
    lampi(P, 5, 9.6, 3, 13)
    sign(P, -8.3, -18, 10.2)
    P.put("간판 병", (.3, 2, 1.8), (-8.75, 9.8, -21), "herb", "SmoothPlastic", hit=False)
    P.put("간판 병목", (.3, 1.2, .8), (-8.75, 11.4, -21), "herb", "SmoothPlastic", hit=False)
    for x, z in ((-17, -21.4), (-13, -21.8), (17, -21)):
        P.box("화분", x - 1.4, x + 1.4, 0, 2.2, z - 1.4, z + 1.4, "brickL", "Slate")
        P.box("화분 풀", x - 1.2, x + 1.2, 2.2, 4.4, z - 1.2, z + 1.2, "herb", "Grass", hit=False)


def store(P):
    """잡화점 40×36: 지붕 위에 짐을 쌓은 납작 집, 앞에 가판 줄"""
    shell(P, 20, 18, 13, doors=(-8,), wins=(4, 12.6), back_wins=(-2,))
    P.box("집_처마", -22, 22, 13, 14.2, -20, 20, "woodD", "Wood")
    P.box("옥상", -20, 20, 14.2, 15, -18, 18, "wood", "WoodPlanks")
    for x0, x1, y, z0, z1, c in ((-17, -8, 6, -6, 4, "wood"), (-7, 1, 4.4, -3, 5, "woodL"), (3, 14, 7, 2, 12, "wood"), (-15, -9, 10.4, -4, 2, "woodL"), (5, 12, 11, 4, 10, "woodD"), (2, 7, 3.4, -10, -4, "wood")):
        P.box("짐", x0, x1, 15, 15 + y, z0, z1, c, "WoodPlanks")
        P.box("짐 끈", (x0 + x1) / 2 - .4, (x0 + x1) / 2 + .4, 15, 15.2 + y, z0 - .15, z1 + .15, "rope", "Fabric", hit=False)
    P.put("덮개", (13, .5, 12), (8.6, 26.4, 7), "clothD", "Fabric", (0, 0, 6), hit=False)
    for x in (-19, 19):
        P.box("깃대", x - .4, x + .4, 13, 32, -17.8, -17, "woodD", "Wood")
    P.box("깃줄", -19, 19, 30.6, 30.9, -17.5, -17.3, "rope", "Fabric", hit=False)
    for i, x in enumerate((-15, -9.6, -4, 2, 7.6, 13.4)):
        P.box("깃", x - 1.6, x + 1.6, 26.6 + (i % 2), 30.7, -17.6, -17.2, ("cloth", "sulfur", "marble")[i % 3], "Fabric", hit=False)
    P.put("차양", (24, .5, 8.4), (7, 12.2, -22), "cloth", "Fabric", (-13, 0, 0), hit=False)
    for x in (-3, 1.4, 5.8, 10.2, 14.6):
        P.put("차양 줄", (2.1, .56, 8.42), (x + 1.4, 12.22, -22), "marble", "Fabric", (-13, 0, 0), hit=False)
    for x0, goods in ((1, ("brickL", "sulfur", "herb")), (10, ("bronze", "cloth", "marble"))):
        P.box("가판", x0, x0 + 8, 0, 3, -25, -21, "woodL", "WoodPlanks")
        for i, c in enumerate(goods):
            P.box("가판 물건", x0 + .6 + i * 2.5, x0 + 2.6 + i * 2.5, 3, 4.2, -24.4, -21.6, c, "Slate", hit=False)
    counter(P, 2, 15, 4)
    shelf(P, -4, 16, 15.6, [(-2, 0, 2, 2, "brickL"), (2, 0, 2.4, 1.6, "cloth"), (6, 0, 1.6, 2.2, "bronze"), (10, 0, 3, 1.4, "woodL"), (14, 0, 1.6, 2, "marble"), (0, 1, 3, 1.8, "woodL"), (5, 1, 1.6, 2, "sulfur"), (9, 1, 2, 2, "brick"), (13, 1, 2.4, 1.4, "cloth"), (2, 2, 3, 1.6, "rope"), (8, 2, 2, 2, "brickL"), (13, 2, 3, 1.2, "bronzeD")])
    for x, z, s in ((-15, 8, 4), (-15, 12, 3.4), (-11, 12, 3), (-15.4, 8.6, 3)):
        P.push(x, 1.1 + (4 if s == 3 and x < -15 else 0), z, 8)
        crate(P, s)
        P.pop()
    P.push(-15, 1.1, 1)
    barrel(P)
    P.pop()
    lampi(P, 0, 9.6, -4, 13)
    sign(P, -14.5, -18, 10)
    P.put("간판 자루", (.3, 2.4, 2.4), (-14.95, 9.6, -21), "rope", "Fabric", hit=False)


def bank(P):
    """금고 40×40: 창이 없는 두꺼운 네모 덩이, 쇠 띠와 붙임벽"""
    shell(P, 20, 20, 22, doors=(0,), wall="stoneD")
    for x in (-20, -11, 11, 20):
        P.box("붙임벽", x - 2.2, x + 2.2, -1, 18, -22.6, -19.6, "basaltL", "Basalt")
        P.box("붙임벽 머리", x - 2.7, x + 2.7, 18, 19.6, -23, -19.6, "stone", "Slate")
    for s in (-1, 1):
        for z in (-12, 0, 12):
            P.box("붙임벽", *sorted((s * 19.6, s * 22.6)), -1, 18, z - 2.2, z + 2.2, "basaltL", "Basalt")
    P.box("쇠 띠", -20.6, 20.6, 12.4, 13.8, -20.6, 20.6, "iron", "Metal")
    P.box("집_처마", -22.6, 22.6, 22, 24, -22.6, 22.6, "stoneL", "Slate")
    P.box("윗덩이", -16, 16, 24, 30, -16, 16, "stoneD", "Slate")
    P.box("윗덩이 머리", -17.4, 17.4, 30, 31.6, -17.4, 17.4, "stone", "Slate")
    P.box("윗덩이", -9, 9, 31.6, 35, -9, 9, "basaltL", "Basalt")
    P.put("금고 표", (3.4, 3.4, .5), (0, 16.6, -20.4), "bronze", "Metal", (0, 0, 45), hit=False)
    P.put("금고 표", (1.6, 1.6, .7), (0, 16.6, -20.5), "sulfur", "Metal", (0, 0, 45), hit=False)
    P.put("금고 문짝", (1, 10, 7.4), (-5.4, 6, -24), "iron", "Metal", (0, 12, 0))
    for y in (3, 6, 9):
        P.put("금고 문짝 띠", (1.3, .8, 7.6), (-5.4, y, -24), "bronzeD", "Metal", (0, 12, 0), hit=False)
    P.box("안_카운터", -15, 15, 1, 4.4, 0, 2.8, "stone", "Slate")
    for x in range(-14, 15, 4):
        P.box("안_쇠살", x - .25, x + .25, 4.4, 10, 1.2, 1.7, "iron", "Metal")
    P.box("안_쇠살대", -15, 15, 10, 10.7, .9, 2, "bronzeD", "Metal")
    P.box("금고방 벽", -18, 18, 1, 20, 10, 11.6, "basaltL", "Basalt")
    P.put("금고방 문", (1.2, 9, 9), (0, 6, 9.6), "bronze", "Metal", (0, 90, 0), shape="Cylinder")
    P.put("금고방 문", (1.6, 3, 3), (0, 6, 9.2), "iron", "Metal", (0, 90, 0), shape="Cylinder")
    for a in (0, 60, 120):
        P.put("금고방 손잡이", (6.4, .6, .6), (0, 6, 8.4), "sulfur", "Metal", (0, 0, a), hit=False)
    lampi(P, -10, 13, -8, 20)
    lampi(P, 10, 13, -8, 20)
    for s in (-1, 1):
        P.box("화로 받침", s * 8 - 1.4, s * 8 + 1.4, 0, 4.4, -27, -24.2, "col1")
        P.box("화로", s * 8 - 1.8, s * 8 + 1.8, 4.4, 5.4, -27.4, -23.8, "bronze", "Metal")
        P.box("화로불", s * 8 - 1, s * 8 + 1, 5.4, 7, -26.6, -24.6, "lavaH", "Neon", hit=False, light=FIRE + [28, 1.4], fire=[3, 6])


def shelter(P):
    """쉼터 44×36(온천 윗단): 온천 돌집. 앞이 트인 넓은 처마와 발 담그는 못"""
    shell(P, 22, 18, 13, doors=(0,), wins=(-12, 12), wall="brickL", back_wins=(0,))
    top = roof(P, 22, 18, 13, [(21, 17), (18.6, 12.6), (16, 8), (13, 3.4)], ("woodD", "wood"))
    for x in (-20, -7, 7, 20):
        P.box("처마 기둥", x - .9, x + .9, .4, 13, -30, -28.2, "woodD", "Wood")
    P.box("앞처마", -23, 23, 13, 14, -31, -18, "wood", "WoodPlanks")
    P.box("앞마루", -21, -8, .4, 1.6, -30, -20.6, "woodL", "WoodPlanks")
    P.box("앞마루", 8, 21, .4, 1.6, -30, -20.6, "woodL", "WoodPlanks")
    P.box("굴뚝", 14, 18.6, .9, top + 5, 11, 15.6, "brickD", "Brick")
    P.box("굴뚝갓", 13.4, 19.2, top + 5, top + 6.2, 10.4, 16.2, "stoneD", "Slate", steam=1)
    for x in (-15, -6, 6):
        P.box("안_침상", x - 2.8, x + 2.8, 1, 2.8, 6, 15, "woodD", "WoodPlanks")
        P.box("안_담요", x - 2.6, x + 2.6, 2.8, 3.4, 6.2, 12.4, "clothD" if x < 0 else "cloth", "Fabric")
        P.box("안_베개", x - 2, x + 2, 2.8, 3.8, 12.8, 14.6, "marble", "Fabric", hit=False)
    P.box("안_화덕", 11, 18, 1, 3, -4, 3, "stoneD", "Slate")
    P.box("안_화덕불", 12.6, 16.4, 2.9, 3.5, -2.4, 1.4, "lavaH", "Neon", hit=False, light=FIRE + [32, 1.6], fire=[4, 6])
    lampi(P, -8, 9.6, -6, 13)
    sign(P, 6, -18.4, 9.6)
    P.put("간판 김", (.3, 2.4, .5), (5.55, 10.4, -21.8), "marble", "SmoothPlastic", hit=False)
    P.put("간판 김", (.3, 2.4, .5), (5.55, 10.4, -20.6), "marble", "SmoothPlastic", hit=False)
    P.put("간판 못", (.3, .7, 3.2), (5.55, 8.6, -21.4), "marble", "SmoothPlastic", hit=False)
    P.push(-18, 0, -34, 0)
    amphora(P)
    P.pop()
