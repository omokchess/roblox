# -*- coding: utf-8 -*-
"""geo_shops.py — 아랫도시에 돌아온 사람들이 고쳐 쓰는 집 다섯(대장간·여관·약방·잡화점·금고)과 쉼터(2026-12-23). 앞 = -z, 원점 = 바닥 가운데(땅 높이 0).
로마 벽돌 폐허를 널빤지·쇠로 때운 모습. 문 폭 8·높이 10, 안은 R6 둘이 엇갈린다. 집마다 윤곽이 다르다."""
import json
import math
import os

from geo_props import FIRE, amphora, crate


def doorway(P, label, kit, x, z, w, h, room, floor=1.1, y=.9, t=2.0):
    """닫힌 문(가구 틀 F_Door_*, 막이는 KalodorKit.json _hit) 하나와 doors.json 한 줄. room = 벽 바깥 면 (x0, x1, y0, y1, z0, z1). 앞 = -z"""
    P.kit("F_Door_" + kit, x, y, z)
    R, p = P.frames[-1]
    yaw = round(math.degrees(math.atan2(R[0, 2], R[0, 0])), 3)

    def at(*v):
        return [round(float(q), 3) for q in R @ v + p]
    P.__dict__.setdefault("doors", []).append([label, *at(x, floor, z), yaw, w, h, t, [*at(*((room[i] + room[i + 1]) / 2 for i in (0, 2, 4))), *(round(room[i + 1] - room[i], 3) for i in (0, 2, 4)), yaw]])


def all_doors(P):
    """doors.json: 가게·집의 문 + 블렌더 건물 10채의 문(월드로). [이름표, x, y, z, 바깥쪽 yaw, 폭, 높이, 두께, [방 가운데 셋, 크기 셋, yaw]]. (x, y, z) = 문 밑·벽 두께 가운데"""
    data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "KalodorKit.json"), encoding="utf-8"))
    out = list(P.__dict__.get("doors", []))
    for _, name, x, y, z, yaw, s in P.kits:
        c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def at(bx, by, bz):                                                                # 블렌더 (x, y, z) = 로블록스 (-x, z, y)
            return [round(x + s * (-c * bx + q * by), 3), round(y + s * bz, 3), round(z + s * (q * bx + c * by), 3)]
        for dx, dy, dz, w, h, face, t, label, (cx, cy, cz, sx, sy, sz) in data.get(name, {}).get("doors", ()):
            out.append([label, *at(dx, dy, dz), (yaw if face == "-y" else yaw + 180) % 360, w * s, h * s, t * s, [*at(cx, cy, cz), sx * s, sz * s, sy * s, yaw]])
    return out


WALLED = {"Tapestry", "Notice", "Scroll_Rack", "Weapon_Rack", "Wardrobe", "Lararium", "Shelf_Goods", "Fireplace", "Loom", "Herb_Shelf", "Herb_Cabinet", "Tool_Wall", "Key_Board", "Wall_Map", "Wall_Shelf", "Wall_Pegs", "Sconce", "Cask_Row", "Oar_Rack", "Wash_Stand", "Broom_Corner",
          "Shelf_Smith", "Shelf_Inn", "Shelf_Herb", "Shelf_Store", "Shelf_Cloth", "Shelf_Pantry", "Shelf_Ware", "Shelf_Harbor", "Shelf_Ledger"}      # 벽에 등을 대는 것: 덧댄 벽판만큼 띄운다


def lining(P, W, D, top, front, side, beams, tone, T=2.0, cross=()):
    """방 안쪽: 징두리 널 + 띠, 회벽, 벽기둥, 창틀과 창살, 들보와 받침. front·side = 구멍 [(처음, 끝, 아래, 위)], beams = 앞뒤로 건너는 들보 x, cross = [(좌우로 건너는 굵은 들보 z, 받치는 기둥 x …)]"""
    w, d = W - T, D - T
    for ax, at, s, r, holes in (("x", -d, 1, w, front), ("x", d, -1, w, []), ("z", -w, 1, d, side), ("z", w, -1, d, side)):
        def bx(name, a, b, y0, y1, t0, t1, color, mat="WoodPlanks"):
            p, q = sorted((at + s * t0, at + s * t1))
            P.box(name, *((a, b, y0, y1, p, q) if ax == "x" else (p, q, y0, y1, a, b)), color, mat, hit=False)
        x = -r
        for a, b, lo, hi, *_ in sorted(holes) + [(r, r, 0, 0)]:
            a, b = max(a, -r), min(b, r)
            if a - x > .3:
                bx("안_징두리", x, a, 1.1, 4.2, 0, .3, "woodD")
                n = max(1, round((a - x) / 3.2))
                for i in range(n):                                                          # 널 사이 살
                    bx("안_징두리 살", x + i * (a - x) / n, x + i * (a - x) / n + .35, 1.1, 4.2, .3, .5, "wood")
                bx("안_걸레받이", x, a, 1.1, 1.7, .3, .62, "wood")
                bx("안_벽띠", x, a, 4.2, 4.6, 0, .6, "woodL")
                bx("안_회벽", x, a, 4.6, top - 1.2, 0, .14, tone, "Concrete")
            if b > a:
                if hi < top - 1.6:
                    bx("안_회벽", a, b, hi + .5, top - 1.2, 0, .14, tone, "Concrete")
                if lo > 2:
                    bx("안_징두리", a, b, 1.1, 4.2, 0, .3, "woodD")
                    bx("안_벽띠", a - .8, b + .8, 4.2, 4.75, 0, 1.0, "woodL")
                for e in (a - .7, b):
                    bx("안_창틀", e, e + .7, 1.1 if lo < 2 else 4.75, hi, 0, .5, "wood", "Wood")
                bx("안_창틀", a - 1, b + 1, hi, hi + .8, 0, .62, "wood", "Wood")
            x = b
        bx("안_벽머리", -r, r, top - 1.2, top - .5, 0, .7, "wood", "Wood")
        bx("안_벽머리", -r, r, top - .5, top, 0, 1.1, "woodD", "Wood")
    for sx in (-1, 1):
        for sz in (-1, 1):                                                                  # 구석 기둥
            P.box("안_기둥", *sorted((sx * w, sx * (w - .95))), 1.1, top, *sorted((sz * d, sz * (d - .95))), "wood", "Wood", hit=False)
    for x in beams:
        P.box("안_들보", x - .55, x + .55, top - 1.1, top + .05, -d, d, "woodD", "Wood", hit=False)
        for sz in (-1, 1):
            P.put("안_받침목", (.7, .7, 3.4), (x, top - 2.1, sz * (d - 1.3)), "wood", "Wood", (sz * 45, 0, 0), hit=False)
    for z, *xs in cross:                                                                    # 큰 들보와 그 밑을 받치는 기둥들
        P.box("안_큰들보", -w, w, top - 1.9, top - .9, z - .7, z + .7, "wood", "Wood", hit=False)
        for x in xs:
            P.box("안_받침기둥", x - .65, x + .65, 1.1, top - 1.9, z - .65, z + .65, "wood", "Wood")
            P.box("안_받침기둥 밑", x - 1, x + 1, 1.1, 1.9, z - 1, z + 1, "stoneD", "Slate", hit=False)
            P.box("안_받침기둥 머리", x - 1.6, x + 1.6, top - 2.6, top - 1.9, z - .8, z + .8, "woodD", "Wood", hit=False)
            for q in (-1, 1):
                P.put("안_버팀목", (.6, 3.4, .6), (x + q * 1.7, top - 3.5, z), "woodD", "Wood", (0, 0, -q * 45), hit=False)


CUTS = ((.22, .61), (.4, .83), (.13, .52), (.31, .74), (.47, .9), (.08, .66), (.36, .57))       # 줄마다 널이 끊기는 자리(손으로 어긋냈다)


def planks(P, w, d, y, base="woodD"):
    """널 바닥: 밑판 하나 + 폭·길이·빛깔이 조금씩 다른 널. 윗면 = y"""
    P.box("집_바닥", -w, w, y - .6, y - .05, -d, d, "woodD", "WoodPlanks")
    z, i = -d, 0
    while z < d - .05:
        b = min(d, z + (1.3, 1.5, 1.15, 1.4, 1.25)[i % 5])
        if d - b < .5:
            b = d
        e = [-w, *(-w + 2 * w * c for c in CUTS[i % 7]), w]
        for k in range(3):
            P.box("바닥널", e[k] + .025, e[k + 1] - .025, y - .1, y - .012 * ((i + k) % 3), z + .025, b - .025, (base, "wood", base, "woodD", "wood", "woodL", base)[(i * 5 + k * 3) % 7], "Wood", hit=False)
        z, i = b, i + 1


def window(P, glass, x, y, z, yaw, w, h):
    """납틀 창(models/kalodor_wares.py F_Window_*)과 안 보이는 막이. (x, y, z) = 창 밑·벽 두께 가운데, yaw 0 = 앞벽(-z), 90 = 왼벽(-x), -90 = 오른벽"""
    P.kit("F_Window_" + glass, x, y, z, yaw)
    a, b = (w / 2, .3) if yaw % 180 == 0 else (.3, w / 2)
    P.box("막이", x - a, x + a, y, y + h, z - b, z + b, "stone", "SmoothPlastic", t=1.0)


def shell(P, label, kit, W, D, H, doors=(0,), wins=(), wall="brick", back_wins=(), T=2.0, floor="woodD", beams=(), cross=(), tone="stoneL", top=None, show=(), glass="Rect"):
    """벽 상자: W·D = 반 폭·반 깊이. doors/wins = 앞벽의 가운데 x (문 폭 8, 창 폭 6). show = [(가운데 x, 좌판 틀)] 덧문을 열어 물건을 내놓은 창(유리 없음, 몸은 못 넘는다)"""
    P.box("집_기단", -W - 2, W + 2, -2, .9, -D - 2, D + 2, "stoneD", "Slate")
    for d in doors:
        P.box("집_디딤", d - 7, d + 7, -2, .45, -D - 5.5, -D - 1.6, "stone", "Slate")
    planks(P, W - T, D - T, 1.1, floor)
    holes = sorted([(d - 4, d + 4, 1, 11) for d in doors] + [(w - 3, w + 3, 4.6, 10.2) for w in wins] + [(w - 3, w + 3, 4.6, 10.2, k) for w, k in show])
    for d in doors:
        doorway(P, label, kit, d, -D + T / 2, 8, 9.9, (-W, W, 0, top or H, -D, D))
    lining(P, W, D, top or H, holes, [(w - 3, w + 3, 4.6, 10.2) for w in back_wins], beams, tone, T, cross)
    x = -W
    for a, b, lo, hi, *k in holes + [(W, W, 0, 0)]:
        if a - x > .1:
            P.box("집_벽", x, a, .9, H, -D, -D + T, wall, "Brick")
        if b > a:
            P.box("집_벽", a, b, hi, H, -D, -D + T, "brickD", "Brick")
            if lo > 2:
                P.box("집_벽", a, b, .9, lo, -D, -D + T, "brickD", "Brick")
                P.box("집_창턱", a - .5, b + .5, lo - .5, lo + .2, -D - .7, -D + T, "stone", "Slate")
                if k:
                    P.kit("F_" + k[0], (a + b) / 2, lo + .2, -D)
                    P.box("막이", a, b, lo, hi, -D + .7, -D + 1.3, "stone", "SmoothPlastic", t=1.0)
                else:
                    window(P, glass + ("_B" if a > 0 else ""), (a + b) / 2, lo, -D + 1, 0, 6, 5.6)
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
                    window(P, glass + ("_B" if s < 0 else ""), s * (W - 1), 4.6, w, -90 * s, 6, 5.6)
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


def furn(P, *rows):
    """블렌더 가구(models/kalodor_furn.py)를 놓는다: (이름, x, z[, 돌림, 배율, 바닥]). 돌림 -90 = 왼벽(-x)에 등, 90 = 오른벽, 0 = 뒷벽"""
    for n, x, z, *a in rows:
        yaw, s, y = [*a, *(0, 1, 1.1)[len(a):]]
        if n in WALLED:
            x, z = x - .45 * math.sin(math.radians(yaw)), z - .45 * math.cos(math.radians(yaw))
        P.kit("F_" + n, x, y, z, yaw, s)


def lampi(P, x, y, z, top):
    """천장에서 내려온 쇠고리 등"""
    h = min(top, y + 3)
    if top - h > .2:
        P.box("안_등줄", x - .1, x + .1, h, top, z - .1, z + .1, "iron", "Metal", hit=False)
    P.kit("F_Chandelier", x, h, z, 0, .85)


def counter(P, x0, x1, z, d=2.6):
    P.kit("F_Counter", (x0 + x1) / 2, 1.1, z + 1.4, 0, round(min(1.25, (x1 - x0) / 11.4), 2))


def shelf(P, x0, x1, z, *names):
    """뒷벽 선반: 왼쪽부터 이름대로(집마다, 칸마다 물건이 다르다)"""
    n = len(names)
    for i, name in enumerate(names):
        P.kit("F_" + name, x0 + (i + .5) * (x1 - x0) / n, 1.1, z + .3, 0, .95)


def smithy(P):
    """대장간 46×40: 앞의 오른쪽 반은 널문을 접어 연 창 셋(하나는 닫음), 굵은 굴뚝 하나"""
    shell(P, "대장간", "Smithy", 23, 20, 14, doors=(-13,), wins=(-4.5,), back_wins=(2,), beams=(-17, -8.6, 0, 8.4), cross=((-9, -8.6),), tone="brickL", show=((4.6, "Show_Shut"), (11.6, "Show_Smith"), (18.6, "Show_Iron")))
    top = roof(P, 23, 20, 14, [(22, 19), (20, 14.6), (17.6, 9.8), (15, 4.8)])
    P.box("굴뚝", 9, 20, .9, 34, 9, 19, "brickD", "Brick")
    P.box("굴뚝", 10, 19, 34, 40, 10, 18, "brick", "Brick")
    P.box("굴뚝갓", 8.6, 20.4, 40, 41.6, 8.6, 19.4, "stoneD", "Slate", steam=1.4)
    P.box("굴뚝불", 11, 18, 41.6, 42, 11, 17, "lavaD", "Neon", hit=False)
    furn(P, ("Forge", 14.4, 9, 0, 1.25), ("Anvil", 4.6, -3, 0, 1.2), ("Grindstone", 18.6, -9.8, 90, 1.1), ("Weapon_Rack", -20.9, -13.7, -90, 1.0), ("Weapon_Rack", -20.9, -5.4, -90, 1.0),
         ("Armor_Stand", -1.9, -16.6, 180, 1.0), ("Chest", -2.6, 16.2, 0, .9), ("Sacks", 16.8, -16.4, 180, .8), ("Table_Round", -5, -15.8, 0, .9), ("Rug", -14.4, -3.4, 90, .8), ("Desk", 2.9, 16.2, 0, .95),
         # 일하는 무리: 만들다 만 칼 작업대 · 식히는 날 · 담금질 구유 · 숯 궤 · 연장 벽
         ("Smith_Bench", -3, 5.6, 90, 1.0), ("Blade_Stand", 10.7, -16.6, 180, 1.0), ("Quench_Tub", 11.4, -4.6, 8, 1.0), ("Coal_Bin", 19.3, -.6, 90, 1.0), ("Tool_Barrel", 7.3, 16.4, 0, 1.0), ("Tool_Wall", 1.4, 18, 0, 1.0, 1.4), ("Wall_Pegs", -21, 11.4, -90, 1.0),
         ("Broom_Corner", 20.9, -14.6, 90, 1.0), ("Wall_Map", 7.7, 17.9, 0, .7, 2.4), ("Sconce", -21, 7.2, -90, 1.0, 7.2), ("Sconce", 21, -5.8, 90, 1.0, 7.2), ("Lantern_Hang", -3, 5.6, 0, 1.0, 12.9), ("Lantern_Hang", 0, -8.6, 0, .9, 12.9),
         ("Mat", -13, -15.4, 0, 1.0), ("Floor_Wear_A", -8.4, -3.6, 4, 1.0), ("Floor_Wear_B", 2.2, 9.8, 90, 1.0), ("Floor_Ash", 12.6, -.2, 0, 1.2), ("Floor_Ash", 5.6, -7.6, 60, 1.0),
         ("Plaster_Patch", -21, -9.6, -90, .8, 9.2), ("Plaster_Patch", 21, 6.4, 90, .9, 6.6), ("Sill_Bottles", -4.5, -17.7, 0, 1.0, 4.8), ("Sill_Candle", -20.7, 2, 90, 1.0, 4.8), ("Sill_Herbs", 20.7, 2, -90, .9, 4.8))
    P.box("화덕숯", 13.9, 14.9, 4.6, 4.9, 5.6, 6.6, "lava", "Neon", hit=False, light=FIRE + [40, 2.2], fire=[7, 8])
    for x in (4, 13, 22):
        P.box("처마 기둥", x - .8, x + .8, .5, 11.6, -27.4, -25.8, "woodD", "Wood")
    P.put("차양", (24, .6, 9.4), (12.4, 12.5, -23.4), "clothD", "Fabric", (-10, 0, 0), hit=False)
    counter(P, -20.6, -9.6, 3)
    shelf(P, -20.6, -4.2, 17.6, "Shelf_Smith", "Shelf_Goods")
    lampi(P, -13, 10, -6, 14)
    lampi(P, 8, 10, -9, 14)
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
    shell(P, "여관", "Inn", 24, 20, 27, doors=(0,), wins=(-15, -8.5, 8.5, 15), back_wins=(-6, 8), top=13.4, beams=(-18, -11.6, -4.6, 4.6, 11.6, 18), cross=((-1, -8, 8),), tone="arena", glass="Round")
    P.box("집_층띠", -25, 25, 13.2, 14.6, -21, 21, "stone", "Slate")
    P.box("안_천장", -22, 22, 13.4, 14.2, -18, 18, "woodD", "WoodPlanks")
    for x in (-15, -8.5, 0, 8.5, 15):
        P.kit("F_Window_Top", x, 17.4, -20.2)
        P.box("윗창틀", x - 3, x + 3, 23.4, 24.2, -20.7, -19.8, "woodD", "Wood")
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
    counter(P, -21.5, -9.5, 8)
    shelf(P, -21.4, -4.6, 17.6, "Shelf_Inn", "Shelf_Pantry")
    furn(P, ("Fireplace", 16.5, 13.2, 0, 1.2), ("Table_Long", -13, -8.6, 0, 1.0), ("Table_Long", 13, -9.4, 0, 1.0), ("Table_Round", 19, 2.6, 0, .85), ("Rug", 0, -6, 90, 1.0), ("Lararium", -21.9, 1, -90, .95),
         ("Tapestry", 21.9, 0, 90, 1.0, 2), ("Tapestry", .4, 17.9, 0, .8, 5.6), ("Sacks", 8.8, 15.8, 0, .8), ("Bread_Oven", -18.4, -14, -90, .75), ("Oil_Lamp", 4.6, -16.4, 0, 1.0), ("Oil_Lamp", -4.6, -16.4, 0, 1.0),
         # 손님 무리: 노름판 · 통 식탁 · 술통 줄 · 열쇠판 · 부엌 걸대
         ("Tavern_A", 8.6, 3.6, 8, 1.0), ("Tavern_B", -.4, 5.4, 0, 1.0), ("Cask_Row", .4, 18, 0, 1.0), ("Key_Board", -22, 14.2, -90, .8, 1.6), ("Pan_Rail", -15.4, 9.6, 0, 1.0, 12.4), ("Food_Hang", -17.6, -9.4, 90, .9, 12.4),
         ("Wall_Pegs", 22, -13.6, 90, 1.0), ("Broom_Corner", 20.8, -17.2, 180, .9), ("Wall_Map", 9.6, 17.9, 0, .8, 2.4), ("Sconce", -8, -1.7, 0, .9, 7.0), ("Sconce", 8, -1.7, 0, .9, 7.0), ("Sconce", -22, -9.9, -90, .9, 7.4),
         ("Lantern_Hang", 0, 5.4, 0, 1.0, 12.4), ("Lantern_Hang", -15.5, 13.2, 0, .9, 13.3), ("Mat", 0, -15.6, 0, 1.2), ("Floor_Wear_A", 5.4, -2.6, 6, 1.0), ("Floor_Wear_B", -7.6, 3.2, 90, 1.0), ("Floor_Ash", 16, 8.4, 0, 1.1),
         ("Plaster_Patch", 22, 4.3, 90, .7, 9.4), ("Plaster_Patch", -22, 2.4, -90, .8, 9.6), ("Sill_Candle", -15, -17.7, 0, 1.0, 4.8), ("Sill_Herbs", -8.5, -17.7, 0, 1.0, 4.8), ("Sill_Bottles", 8.5, -17.7, 0, 1.0, 4.8), ("Sill_Candle", 15, -17.7, 180, 1.0, 4.8),
         ("Sill_Herbs", -21.7, -6, 90, 1.0, 4.8), ("Sill_Bottles", 21.7, -6, -90, 1.0, 4.8), ("Sill_Candle", 21.7, 8, -90, 1.0, 4.8), ("Sill_Bottles", -21.7, 8, 90, .9, 4.8))
    for x0, x1 in ((12.3, 14), (19, 22)):
        P.box("난로 옆벽", x0, x1, 1, 13.4, 12.9, 18, "woodD", "WoodPlanks")                          # 벽난로 옆 죽은 구석은 널벽으로 막는다
    P.box("난로불", 16, 17, 2.4, 2.7, 11, 12, "lavaH", "Neon", hit=False, light=FIRE + [34, 1.6], fire=[4, 6])
    lampi(P, -8, 10, -4, 13.4)
    lampi(P, 12, 10, -3, 13.4)
    sign(P, 6.4, -20.6, 9.4)
    P.put("간판 달", (.3, 2.6, 1.4), (5.95, 9.6, -24), "bronze", "Metal", hit=False)
    P.put("간판 침상", (.3, .9, 3.4), (5.95, 8, -23.6), "marble", "Fabric", hit=False)


def herb(P):
    """약방 40×36: 낮은 집, 지붕에 유리 온실"""
    shell(P, "약방", "Herb", 20, 18, 13, doors=(4,), wins=(-12, 13), show=((-4.6, "Show_Herb"),), wall="brickL", back_wins=(0,), beams=(-14, -6, 1, 8, 14.4), tone="marble", glass="Dia")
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
    counter(P, -17.5, -3.5, 2)
    shelf(P, -17.4, 8.4, 15.6, "Shelf_Herb", "Herb_Cabinet", "Shelf_Goods")
    furn(P, ("Still", 12.6, 14, 0, 1.0), ("Scroll_Rack", 17.9, 8.9, 90, .95), ("Alchemy_Table", -16.1, -12.4, -90, 1.0), ("Desk", 14.9, -14.3, 0, .95), ("Rug", 4, -5, 90, .85), ("Herb_Rack", -8, -3, 0, 1.0, 12.9), ("Herb_Rack", 11.4, -4.6, 0, 1.0, 12.9),
         ("Herb_Bundles", -8, -12.6, 0, 1.0, 12.9), ("Herb_Bundles", 5.6, 5.4, 0, 1.1, 12.9), ("Table_Round", -4.4, -8.6, 0, .8), ("Sacks", 16.4, -9.9, 90, .8), ("Fireplace", -17.9, -5.4, -90, .75), ("Basin", 16, 0, 0, .5),
         ("Herb_Bench", 5.6, 5.4, 0, 1.0), ("Wall_Shelf", 17.9, -5.6, 90, .9, 2.2), ("Wall_Map", -17.9, 7.4, -90, .75, 2.2), ("Wall_Pegs", 9.4, -15.9, 180, .62, 2.6), ("Broom_Corner", -17.2, 13.4, -90, .9),
         ("Sconce", 0, -15.9, 180, .9, 7.2), ("Sconce", -17.9, 11.6, -90, .9, 7.2), ("Lantern_Hang", -10.5, 9.6, 0, .9, 12.9), ("Lantern_Hang", 13.4, -12, 0, .8, 12.9), ("Mat", 4, -13.4, 0, 1.1), ("Floor_Wear_A", 9.8, -.4, 0, 1.0), ("Floor_Wear_B", -2.2, 9.6, 0, .9),
         ("Floor_Ash", -13.6, -5.4, 90, .9), ("Plaster_Patch", 17.9, -10.6, 90, .8, 8.4), ("Sill_Herbs", -12, -15.7, 0, 1.0, 4.8), ("Sill_Herbs", 13, -15.7, 180, 1.0, 4.8), ("Sill_Bottles", 17.7, 0, -90, 1.0, 4.8), ("Sill_Herbs", -17.7, .2, 90, .9, 4.8))
    P.box("증류기 굴뚝", 15.95, 18, 1, 13, 12.9, 16, "brickD", "Brick")                         # 증류기 뒤 구석
    lampi(P, 5, 9.6, 3, 13)
    sign(P, -8.3, -18, 10.2)
    P.put("간판 병", (.3, 2, 1.8), (-8.75, 9.8, -21), "herb", "SmoothPlastic", hit=False)
    P.put("간판 병목", (.3, 1.2, .8), (-8.75, 11.4, -21), "herb", "SmoothPlastic", hit=False)
    for x, z in ((-17, -21.4), (-13, -21.8), (17, -21)):
        P.box("화분", x - 1.4, x + 1.4, 0, 2.2, z - 1.4, z + 1.4, "brickL", "Slate")
        P.box("화분 풀", x - 1.2, x + 1.2, 2.2, 4.4, z - 1.2, z + 1.2, "herb", "Grass", hit=False)


def store(P):
    """잡화점 40×36: 지붕 위에 짐을 쌓은 납작 집, 앞에 가판 줄"""
    shell(P, "잡화점", "Store", 20, 18, 13, doors=(-8,), wins=(12.6,), show=((3.6, "Show_Store"),), back_wins=(-2,), beams=(-15, -8, -1, 6, 13), cross=((-7, 0),))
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
    counter(P, 4.4, 17.4, 4)
    shelf(P, -5.9, 12.1, 15.6, "Shelf_Goods", "Shelf_Ware")
    # 매대 줄: 과일 · 잡화 · 낟알 통, 벽마다 다른 선반
    furn(P, ("Stall_Food", -7, .4, 0, 1.0), ("Stall_Goods", 8.6, -4.2, 0, 1.0), ("Grain_Barrels", 3.8, -14.4, 180, 1.0), ("Chest", 16.6, -14.1, 90, .9), ("Rug", -8, -9, 90, .8), ("Notice", -14.2, -15.4, 180, .7),
         ("Shelf_Store", -17.9, -9.4, -90, .92), ("Shelf_Cloth", 17.9, -8.2, 90, .9), ("Cargo_Pile", -13.7, 12.9, 0, 1.0), ("Tool_Barrel", -16.2, 5.4, 0, 1.0), ("Tapestry", -17.9, 6.6, -90, .8, 3.6), ("Ladder_Wall", 3.2, 15.9, 0, 1.0), ("Broom_Corner", 17.6, 14.6, 90, .9),
         ("Food_Hang", -7, 3.4, 0, 1.0, 12.9), ("Pan_Rail", 8.6, -2.2, 0, .85, 12.9), ("Wall_Shelf", 17.9, 4.6, 90, 1.0, 1.8), ("Wall_Map", 15.2, 15.9, 0, .7, 2.6), ("Sconce", 0, -7.8, 0, .9, 6.6), ("Sconce", -17.9, 2.6, -90, .9, 7.0),
         ("Lantern_Hang", -14, -4.6, 0, 1.0, 12.9), ("Lantern_Hang", -12.6, 9.6, 0, 1.0, 12.9), ("Lantern_Hang", 11.4, 9.8, 0, 1.0, 12.9), ("Lantern_Hang", -2.6, 9.4, 0, 1.0, 12.9), ("Mat", -8, -13.6, 0, 1.1), ("Floor_Wear_A", 2, 2, 0, 1.0), ("Floor_Wear_B", -13, 4.4, 90, .9),
         ("Plaster_Patch", 17.9, 9.6, 90, .8, 7.6), ("Sill_Candle", 12.6, -15.7, 0, 1.0, 4.8), ("Sill_Herbs", -17.7, -2, 90, 1.0, 4.8), ("Sill_Bottles", 17.7, -2, -90, 1.0, 4.8))
    lampi(P, 0, 9.6, -4, 13)
    lampi(P, 11, 9.6, -9, 13)
    lampi(P, -11, 9.6, -11, 13)
    sign(P, -14.5, -18, 10)
    P.put("간판 자루", (.3, 2.4, 2.4), (-14.95, 9.6, -21), "rope", "Fabric", hit=False)


def bank(P):
    """금고 40×40: 창이 없는 두꺼운 네모 덩이, 쇠 띠와 붙임벽"""
    shell(P, "금고", "Bank", 20, 20, 22, doors=(0,), wall="stoneD", beams=(-13, -4.4, 4.4, 13))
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
    P.box("안_카운터", -17.6, 12, 1, 4.4, 0, 2.8, "stoneD", "Slate")
    P.box("안_카운터 밑", -17.7, 12.4, 1, 1.7, -.4, 3.2, "basaltL", "Slate", hit=False)
    P.box("안_카운터 판", -17.7, 12.6, 4.1, 4.6, -.6, 3.2, "marble", "Marble", hit=False)
    for x in (-14.8, -8.8, -2.8, 3.2, 9.2):
        P.box("안_카운터 칸", x - 2.3, x + 2.3, 1.95, 3.85, -.16, 0, "bronzeD", "Metal", hit=False)
        P.box("안_카운터 칸", x - 1.9, x + 1.9, 2.25, 3.55, -.3, -.1, "clothD", "Fabric", hit=False)
        P.put("안_카운터 징", (.8, .8, .3), (x, 2.9, -.34), "bronze", "Metal", (0, 0, 45), hit=False)
    for i, x in enumerate((-15.1, -11.2, -7.3, -3.4, .5, 4.4, 8.3)):                             # 뒤(은행원 쪽) 서랍: 위 하나 아래 하나, 몇은 덜 닫혔다
        for y, h, o in ((3.05, .9, (0, .3, 0, 0, .16, 0, .4)[i]), (1.8, 1.1, (.12, 0, 0, .35, 0, 0, 0)[i])):
            P.box("안_카운터 서랍", x - 1.75, x + 1.75, y, y + h, 2.7, 2.92 + o, "woodD" if (i + (y > 2)) % 3 else "wood", "Wood", hit=False)
            P.box("안_카운터 고리", x - .35, x + .35, y + h * .5 - .08, y + h * .5 + .08, 2.92 + o, 3.04 + o, "bronze", "Metal", hit=False)
    for x in range(-17, 12, 4):
        P.box("안_쇠살", x - .25, x + .25, 4.4, 10, 1.2, 1.7, "iron", "Metal")
    P.box("안_쇠살대", -17.6, 12, 10, 10.7, .9, 2, "bronzeD", "Metal")
    P.box("금고방 벽", -18, 18, 1, 20, 13, 18, "basaltL", "Basalt")                               # 금고방은 문 뒤 속이 찬 덩이(드나들지 않는다)
    furn(P, ("Vault_Door", 0, 13, 0, 1.15), ("Desk", -8.9, 11.5, 0, 1.0), ("Desk", 8.9, 11.5, 0, 1.0), ("Strongbox", -14.9, 11.5, 0, 1.0), ("Strongbox", 14.9, 11.5, 0, 1.0), ("Tapestry", -13, 12.9, 0, 1.25, 5), ("Tapestry", 13, 12.9, 0, 1.25, 5),
         ("Rug", 0, -9, 90, 1.15), ("Oil_Lamp", -5.3, -16.8, 0, 1.15), ("Oil_Lamp", 5.3, -16.8, 0, 1.15), ("Shelf_Ledger", -17.9, -8.3, -90, .95), ("Scroll_Rack", 17.9, -8, 90, 1.0), ("Chest", 13.2, -16.6, 180, .95), ("Armor_Stand", 16.6, -13.6, 90, 1.0), ("Lararium", -17.9, -14.9, -90, .8),
         ("Coin_Table", 9, -8.6, 90, 1.0), ("Rope_Posts", -5.4, -5.9, 0, 1.0), ("Wait_Bench", -9.2, -16.9, 180, 1.0), ("Sconce", -17.9, 2.4, -90, 1.0, 7.6), ("Sconce", 17.9, -2.2, 90, 1.0, 7.6), ("Sconce", -8.9, 12.9, 0, 1.0, 8.4), ("Sconce", 8.9, 12.9, 0, 1.0, 8.4),
         ("Wall_Map", 17.9, 6, 90, 1.0, 2.4), ("Wall_Map", 10.6, -17.9, 180, .8, 2.4), ("Key_Board", -17.9, 6.4, -90, 1.0, 1.8), ("Lantern_Hang", -8.9, 8.6, 0, 1.2, 14.6), ("Lantern_Hang", 8.9, 8.6, 0, 1.2, 14.6),
         ("Mat", 0, -15.6, 0, 1.2), ("Floor_Wear_B", 13.6, 5.4, 90, .9), ("Broom_Corner", 17.2, 11.6, 90, .8), ("Books_Desk", -13.4, 1.3, 180, 1.0, 4.6), ("Books_Desk", 4.4, 1.3, 180, 1.0, 4.6))
    for x in (-8.9, 8.9):                                                                    # 높은 천장에서 손등까지 내려온 줄
        P.box("안_등줄", x - .06, x + .06, 14.6, 22, 8.54, 8.66, "iron", "Metal", hit=False)
    P.push(16.5, 1.1, -16.5)
    amphora(P)
    P.pop()
    lampi(P, -10, 13, -8, 20)
    lampi(P, 10, 13, -8, 20)
    for s in (-1, 1):
        P.box("화로 받침", s * 8 - 1.4, s * 8 + 1.4, 0, 4.4, -27, -24.2, "col1")
        P.box("화로", s * 8 - 1.8, s * 8 + 1.8, 4.4, 5.4, -27.4, -23.8, "bronze", "Metal")
        P.box("화로불", s * 8 - 1, s * 8 + 1, 5.4, 7, -26.6, -24.6, "lavaH", "Neon", hit=False, light=FIRE + [28, 1.4], fire=[3, 6])


def shelter(P):
    """쉼터 44×36(온천 윗단): 온천 돌집. 앞이 트인 넓은 처마와 발 담그는 못"""
    shell(P, "쉼터", "Shelter", 22, 18, 13, doors=(0,), wins=(-12, 12), wall="brickL", back_wins=(0,), beams=(-16, -9, -2, 5, 12, 18), cross=((4, 4),), tone="arena", glass="Dia")
    top = roof(P, 22, 18, 13, [(21, 17), (18.6, 12.6), (16, 8), (13, 3.4)], ("woodD", "wood"))
    for x in (-20, -7, 7, 20):
        P.box("처마 기둥", x - .9, x + .9, .4, 13, -30, -28.2, "woodD", "Wood")
    P.box("앞처마", -23, 23, 13, 14, -31, -18, "wood", "WoodPlanks")
    P.box("앞마루", -21, -8, .4, 1.6, -30, -20.6, "woodL", "WoodPlanks")
    P.box("앞마루", 8, 21, .4, 1.6, -30, -20.6, "woodL", "WoodPlanks")
    P.box("굴뚝", 14, 18.6, .9, top + 5, 11, 15.6, "brickD", "Brick")
    P.box("굴뚝갓", 13.4, 19.2, top + 5, top + 6.2, 10.4, 16.2, "stoneD", "Slate", steam=1)
    furn(P, ("Bed", -17.4, 11.9, 0, 1.0), ("Bed", -8.8, 11.9, 0, 1.0), ("Bed", -.2, 11.9, 0, 1.0), ("Chest", 4, 14.6, 0, .8), ("Fireplace", 15, 11, 0, 1.0), ("Table_Long", 12, -5.6, 90, .95), ("Rug", -7, 3.4, 0, .95), ("Wardrobe", -19.9, 5.6, -90, .9),
         ("Tapestry", -19.9, -9, -90, .95, 2), ("Shelf_Cloth", 19.9, -11.8, 90, .9), ("Sacks", 8.4, -13.8, 180, .8), ("Oil_Lamp", 6.9, 15.2, 0, .9),
         # 길손의 자리: 화롯가 방석 · 등짐 · 빨래줄 · 발 담그는 통
         ("Hearth_Seats", 11, 1.5, 20, 1.0), ("Tavern_B", 1.8, -5, 0, .95), ("Pack_Heap", -7, -14.4, 180, 1.0), ("Laundry", -11.6, -3, 0, 1.0), ("Foot_Tub", -13.4, -9.4, 0, 1.0), ("Wall_Pegs", 19.9, 6.6, 90, .9), ("Wall_Shelf", 19.9, -4.9, 90, .9, 1.9), ("Wall_Map", 7.8, 15.9, 0, .8, 2.4),
         ("Sconce", 4, 3.3, 0, .9, 6.6), ("Sconce", -19.9, -4.6, -90, .9, 7), ("Sconce", -4.5, 15.9, 0, .9, 7), ("Sconce", -13.1, 15.9, 0, .9, 7), ("Lantern_Hang", 12, -5.6, 0, 1.0, 12.9), ("Lantern_Hang", -12.6, 4, 0, 1.0, 12.9),
         ("Mat", 0, -13.6, 0, 1.2), ("Mat", -17.4, 6.6, 0, .8), ("Mat", -.2, 6.6, 0, .8), ("Floor_Wear_A", 1.4, -6.4, 90, 1.0), ("Floor_Wear_B", -4, -1.6, 0, 1.0), ("Floor_Ash", 14.8, 6.2, 0, 1.0), ("Broom_Corner", 19.2, 14.8, 90, .8),
         ("Plaster_Patch", -19.9, 11.4, -90, .9, 8), ("Sill_Herbs", -12, -15.7, 0, 1.0, 4.8), ("Sill_Candle", 12, -15.7, 0, 1.0, 4.8), ("Sill_Bottles", -19.7, 0, 90, 1.0, 4.8), ("Sill_Herbs", 19.7, 0, -90, 1.0, 4.8))
    P.box("안_화덕불", 14.5, 15.5, 2.2, 2.5, 9.2, 10.2, "lavaH", "Neon", hit=False, light=FIRE + [32, 1.6], fire=[4, 6])
    lampi(P, -8, 9.6, -6, 13)
    sign(P, 6, -18.4, 9.6)
    P.put("간판 김", (.3, 2.4, .5), (5.55, 10.4, -21.8), "marble", "SmoothPlastic", hit=False)
    P.put("간판 김", (.3, 2.4, .5), (5.55, 10.4, -20.6), "marble", "SmoothPlastic", hit=False)
    P.put("간판 못", (.3, .7, 3.2), (5.55, 8.6, -21.4), "marble", "SmoothPlastic", hit=False)
    P.push(-18, 0, -34, 0)
    amphora(P)
    P.pop()
