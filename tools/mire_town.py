# -*- coding: utf-8 -*-
"""mire_town.py — 늪지대 마을(2026-12-27). mire_build.py 가 부른다: build(P, S, views, spots, doors). 자리 = mire_plan_draw.BUILD.

기능 건물 여섯 + 마녀의 집. 물 위 말뚝집: 말뚝 · 널마루 · 널벽 · 이끼 앉은 겹지붕. 집마다 멀리서 보이는 표시 하나.
윈드헌터 본부의 바람 탑은 가라앉은 호수에 기울어 있는 탑과 같은 탑이다(mire_deep.tower). 마녀의 집은 지하의 「똑같은 집」과 같은 널 · 같은 문이다.
집 안 좌표 = 앞이 -z, 원점은 섬 윗면. 문은 geo_shops.doorway(닫힌 문 + 상호작용 → 안은 1인칭)."""
import math

import canyon_town as T
import geo_build as B
import geo_shops as SH
import mire_deep as DP
import mire_plan_draw as M
from geo_props import FIRE

B.C.update({"tim0": (112, 92, 70), "tim1": (98, 80, 60), "tim2": (128, 106, 80), "timD": (74, 60, 47), "timL": (146, 122, 92), "th0": (84, 92, 70), "th1": (70, 78, 62), "th2": (98, 104, 78), "thD": (56, 62, 52),
            "red0": (118, 78, 62), "red1": (102, 66, 54), "grey0": (112, 112, 104), "grey1": (96, 97, 91), "blueT": (84, 104, 110), "blueD": (68, 86, 93), "herbG": (92, 128, 68), "herbD": (70, 102, 56), "herbP": (134, 104, 142), "herbY": (178, 156, 84)})
W0, WD = "Wood", "WoodPlanks"
PLANK = (3.1, 4.4, 2.7, 3.8, 4.9, 3.3)
SWAP = {"집_벽 밑": None, "집_디딤": None, "집_기단": None}


def furn(P, *rows):
    """가구 표: (이름, x, z[, 돌림, 배율, 바닥]). 벽 물건은 널벽에 닿게 민다"""
    out = []
    for n, x, z, *a in rows:
        t = math.radians(a[0] if a else 0)
        d = .55 if n in ("Sconce", "Tapestry", "Wall_Shelf", "Wall_Map") else 0
        out.append((n, x + d * math.sin(t), z + d * math.cos(t), *a))
    SH.furn(P, *out)


def gable(P, W, D, y, pitch, over, tone, moss=(), n=6):
    """겹지붕(마루 = x 방향). moss = [(앞뒤 -1/1, x, 비탈 0~1, 폭)]"""
    a = math.radians(pitch)
    h = D + over
    L = h / math.cos(a) / n
    for s in (-1, 1):
        for i in range(n):
            u = h * (i + .5) / n
            yy = y + (D - u) * math.tan(a) + .5
            cuts = ((-1, -.36, .3, 1), (-1, -.1, .52, 1), (-1, -.55, .08, 1))[i % 3]
            for k in range(3):
                p, q = cuts[k] * (W + over * .8), cuts[k + 1] * (W + over * .8)
                P.put("집_지붕", (q - p - .12, .8, L + 1.1), ((p + q) / 2, yy + (k * 2 + i) % 3 * .07, s * u), tone[(i + k * 2 + (s > 0)) % len(tone)], WD, (s * (pitch - 4), 0, 0))
        for m, x, v, w in moss:
            if m == s:
                P.put("지붕 이끼", (w, .5, L * .9), (x, y + (D - h * v) * math.tan(a) + 1.1, s * h * v), ("moss", "mossD")[int(x) % 2], "Grass", (s * (pitch - 4), 0, 0), hit=False)
    top = y + D * math.tan(a)
    P.box("집_용마루", -W - over * .9, W + over * .9, top + .1, top + 1.7, -1.1, 1.1, "timD", W0)
    for e in (-1, 1):
        P.box("용마루 끝", *sorted((e * (W + over * .9), e * (W + over * .9 + 1.6))), top + .3, top + 3, -.7, .7, "timL", W0, hit=False)
        for i in range(6):                                                   # 박공 널
            w0, w1 = D * (1 - i / 6), top - y
            P.box("집_박공", *sorted((e * (W - 1.6), e * (W - .1 - i % 2 * .2))), y + w1 * i / 6 - .1, y + w1 * (i + 1) / 6, -w0 + .8, w0 - .8, ("tim1", "tim0")[i % 2], WD)
        P.box("박공 들보", *sorted((e * (W - .6), e * (W + over * .7))), y - .4, y + .8, -D - .6, D + .6, "timD", W0, hit=False)
    return top + 1.7


def battens(P, half, dep, holes, H, tone):
    """널벽 겉: 폭이 섞인 세로 널과 가로 띠"""
    x, i = -half, 0
    while x < half - .5:
        w = min(PLANK[(i + int(dep)) % 6], half - x)
        q = [(lo, hi) for c, hw, lo, hi, _ in holes if x < c + hw / 2 + 1 and x + w > c - hw / 2 - 1]
        lo, hi = q[0] if q else (H, H)
        for a, b in ((.4, lo - .5), (hi + 1.1, H - .2)) if q else ((.4, H - .2 - i % 3 * .15),):
            if b - a > .6:
                P.box("집_널", x + .08, x + w - .08, a, b, -dep - .34 - (i % 3) * .1, -dep + .1, tone[i % len(tone)], WD, hit=False)
        x, i = x + w, i + 1


def shell(P, label, kit, W, D, H, front, sides=((), ()), tone=("tim0", "tim1", "tim2", "tim1"), roof=("th0", "th1", "th2", "th0", "thD"), pitch=38, over=4.5, moss=(), porch=20, back=5, cross=False, band=("timD", "greenC"), beams=(), veranda=None):
    """널벽 말뚝집. W·D = 반 폭·반 깊이. porch = 앞마루 깊이(섬까지), cross = 박공이 앞을 본다"""
    x, i = -W - back, 0
    while x < W + back:                                                      # 널마루: 앞에서 뒤로 긴 널
        w = min(PLANK[i % 6] + .6, W + back - x)
        P.box("집_마루", x + .06, x + w - .06, -.7, .5 - i % 3 * .05, -D - porch + (0, .5, .2)[i % 3], D + back - (i * 5 % 4) * .4, ("tim1", "timL", "tim0", "tim2")[i % 4], WD)
        x, i = x + w, i + 1
    for v in (-D - porch + 3, -D - 1, 0, D + back - 2):
        P.box("마루 도리", -W - back, W + back, -1.9, -.7, v - .7, v + .7, "timD", W0)
    for i, (a, b) in enumerate([(u, v) for u in (-1, -.34, .3, 1) for v in (-D - porch + 8, -D * .3, D + back - 2)]):   # 말뚝
        X = a * (W + back - 2)
        P.put("말뚝", (2.2 + i % 3 * .3, 16, 2.2), (X, -8.4, b), ("timD", "tim1")[i % 2], W0, ((i * 5 % 5) - 2, 0, (i * 3 % 5) - 2))
    n = len(P.rows)
    P.box("집_바닥", -W + 1, W - 1, .2, 1.0, -D + 1, D - 1, "timD", WD)
    x, i = -W + 2, 0
    while x < W - 2.05:
        w = min(PLANK[(i + 2) % 6], W - 2 - x)
        P.box("바닥 널", x + .05, x + w - .05, .9, 1.1 - i % 3 * .012, -D + 2, D - 2, ("tim2", "tim0", "timL", "tim1")[i % 4], WD, hit=False)
        x, i = x + w, i + 1
    room = (-W, W, 0, H, -D, D)
    for yaw, half, dep, holes in ((0, W, D, front), (180, W, D, ()), (90, D - 2, W, sides[0]), (-90, D - 2, W, sides[1])):
        P.push(0, 0, 0, yaw)
        T.face(P, half, dep, holes, H, 2.0, tone[0], band, (W if yaw % 180 == 0 else D) - 2, kit, label, room)
        battens(P, half, dep, holes, H, tone)
        P.pop()
    keep = P.rows[:n]
    for r in P.rows[n:]:
        if r[1] in SWAP:
            continue
        if r[3] == "Concrete":
            r[3] = WD
        keep.append(r)
    P.rows[:] = keep
    for sx in (-1, 1):
        for sz in (-1, 1):
            P.box("집_모서리", sx * W - 1.1, sx * W + 1.1, -.6, H + .8, sz * D - 1.1, sz * D + 1.1, "timD", W0)
    P.box("집_도리", -W - 1.6, W + 1.6, H - .3, H + .9, -D - .9, D + .9, "timD", W0)
    P.box("안_천장", -W + 1.9, W - 1.9, H - 1, H - .2, -D + 1.9, D - 1.9, "tim1", WD)
    for x in beams:
        P.box("안_들보", x - .6, x + .6, H - 2.1, H - .9, -D + 2, D - 2, "timD", W0, hit=False)
    if cross:
        P.push(0, 0, 0, 90)
        top = gable(P, D, W, H + .8, pitch, over, roof, moss)
        P.pop()
    else:
        top = gable(P, W, D, H + .8, pitch, over, roof, moss)
    if veranda:                                                              # 앞마루 지붕과 기둥
        d, posts = veranda
        T.tilt(P, "처마", (0, H - 2.2, -D - d), (0, H + .6, -D + .4), W * 2 + 5, .7, roof[1], WD)
        T.tilt(P, "처마", (1.5, H - 2.7, -D - d - 1), (1.5, H - 1.4, -D - d * .5), W * 2 + 3, .7, roof[3 % len(roof)], WD)
        for x in posts:
            P.box("처마 기둥", x - .55, x + .55, .4, H - 2.4, -D - d + .6, -D - d + 1.7, "timD", W0)
        P.box("처마 도리", -W - 2, W + 2, H - 3.2, H - 2.3, -D - d + .6, -D - d + 1.7, "timD", W0, hit=False)
    for x0, x1, z0, z1 in ((-W - back + .3, -W - back + .9, -D - porch + 4, D + back - .6), (W + back - .9, W + back - .3, -D - porch + 4, D + back - .6), (-W - back + .9, W + back - .9, D + back - 1.2, D + back - .6)):   # 난간
        for y in (2, 3.7):
            P.box("난간", x0, x1, y, y + .5, z0, z1, "timL", W0)
        L = max(x1 - x0, z1 - z0)
        for k in range(int(L // 8) + 1):
            q = k * L / (L // 8)
            a, b = (x0 + .3, z0 + q) if z1 - z0 > x1 - x0 else (x0 + q, z0 + .3)
            P.box("난간 기둥", a - .45, a + .45, .4, 4.7, b - .45, b + .45, "timD", W0)
    return top


def lamps(P, H, *at):
    for x, z in at:
        T.lamp(P, x, H - 6, z, H - .95, 24, .8)


def door_lamp(P, *rows):
    for x, y, z in rows:
        DP.lantern(P, x, y, z, 26, 1.2, 2.2)


# ================================================================ 집
def headquarters(P):
    """윈드헌터 본부"""
    W, D, H = 30, 22, 17
    shell(P, "윈드헌터 본부", "Inn", W, D, H, [(0, 8, .5, 11, "door"), (-12, 7, 4.6, 11.2, "win"), (12, 7, 4.6, 11.2, "win"), (-22.5, 6, 4.6, 11.2, "win"), (22.5, 6, 4.6, 11.2, "win")], (((0, 7, 4.6, 11.2, "win"),), ((0, 7, 4.6, 11.2, "win"),)),
          ("grey0", "grey1", "tim0", "grey0"), ("blueT", "blueD", "blueT", "thD", "blueD"), 36, moss=((-1, -18, .7, 9), (-1, 14, .88, 12), (1, 6, .5, 10)), porch=20, band=("blueD", "greenC"), beams=(-22, -11, 0, 11, 22), veranda=(9, (-29, -15, -6, 6, 15, 29)))
    P.kit("F_Counter", 14, 1.1, 12, 0, 1.2)
    SH.shelf(P, 5, 25, D - 2.4, "Shelf_Ledger", "Shelf_Goods", "Shelf_Ledger")
    P.box("임무판", -20, -4, 4, 13, D - 2.5, D - 2, "timD", WD, hit=False)       # 뒷벽 임무판: 큰 널에 붙은 종이들
    for i, (x, y, w, h, t) in enumerate(((-18, 10.6, 2.4, 3, 3), (-14.8, 10.2, 3, 3.4, -4), (-11, 10.8, 2.2, 2.6, 2), (-7.4, 10.3, 3.2, 3.6, -2), (-17.2, 6.4, 3, 3.4, -5), (-13, 6.2, 2.4, 2.8, 4), (-9.6, 6.6, 2.6, 3.2, 1), (-6.2, 6.2, 2, 2.6, -6))):
        P.put("임무 쪽지", (w, h, .12), (x, y, D - 2.6), ("linen", "pale2", "linenD")[i % 3], "Fabric", (0, 0, t), hit=False)
    P.box("큰 상", -20, -6, 3.4, 4.1, -4, 5, "tim2", WD)                        # 늪 지도를 펼친 큰 상
    for x in (-18.6, -7.4):
        for z in (-2.8, 3.8):
            P.box("상 다리", x - .6, x + .6, 1.1, 3.4, z - .6, z + .6, "timD", W0)
    P.box("늪 지도", -18.6, -7.6, 4.1, 4.16, -2.8, 4, "linen", "Fabric", hit=False)
    for x0, x1, z0, z1, c in ((-17, -9.4, -1.8, 2.4, "herbG"), (-15.6, -12.8, -.8, .8, "murkD"), (-11.8, -10, .6, 1.8, "murk"), (-14, -13.4, -.2, .3, "vio")):
        P.box("지도 그림", x0, x1, 4.14, 4.2 + (c == "murkD") * .02 + (c == "vio") * .05, z0, z1, c, "Fabric", hit=False)
    furn(P, ("Weapon_Rack", 28, -8, 90), ("Weapon_Rack", 28, 8, 90), ("Armor_Stand", 26, 15, 90), ("Armor_Stand", 26, -15, 90), ("Desk", -23, 14, -90), ("Scroll_Rack", -28, 8, -90), ("Wall_Map", -28, -8, -90, 1.1, 3), ("Chest", -24, -17, 180), ("Wait_Bench", 13, -18.6, 180), ("Mat", 0, -17.4, 0, 1.3),
         ("Sconce", 28, 0, 90, 1, 8), ("Sconce", -28, 0, -90, 1, 8), ("Sconce", -6, -20, 180, 1, 8), ("Sconce", 6, -20, 180, 1, 8), ("Wall_Pegs", 0, 19.9, 0, .8, 4))
    T.mats(P, (12, -4, 12, 9, "greenC", "linen", 90))
    lamps(P, H, (-13, 0), (12, -4), (14, 9), (-20, 12), (0, -12))
    for x in (-19.5, 19.5):                                                  # 앞벽에 늘어뜨린 녹색 깃
        P.box("윈드헌터 깃", x - 2.2, x + 2.2, H + 1.4, H + 11, -D - .8, -D - .5, "greenC", "Fabric", hit=False)
    door_lamp(P, (-6.4, 9, -D - 7.6), (6.4, 9, -D - 7.6))


def inn(P):
    """여관"""
    W, D, H = 24, 20, 15
    top = shell(P, "여관", "Inn", W, D, H, [(13, 8, .5, 11, "door"), (-1, 7, 4.6, 10.2, "win"), (-14, 7, 4.6, 10.2, "win")], (((2, 6, 4.6, 10.2, "win"),), ((-7, 6, 4.6, 10.2, "win"),)),
                ("tim2", "tim0", "timL", "tim0"), moss=((-1, -12, .8, 11), (-1, 10, .55, 7), (1, 0, .7, 14)), porch=18, beams=(-16, -8, 0, 8, 16), veranda=(8, (-23, -7, 7, 19, 23)))
    P.kit("F_Counter", -12, 1.1, 9, 0, 1.15)
    SH.shelf(P, -21.4, -2.6, D - 2.4, "Shelf_Inn", "Shelf_Pantry", "Shelf_Inn")
    furn(P, ("Fireplace", 18.6, 7, 90), ("Hearth_Seats", 9.6, 7, -110), ("Table_Round", -12, -6, 0, .95), ("Table_Round", 3, -7, 0, .9), ("Cask_Row", 5, 17.6, 0, .9), ("Food_Hang", -4, 6, 0, .9, 13), ("Pan_Rail", -15, 7, 0, .9, 13), ("Key_Board", -22, 9, -90, .8, 1.8), ("Tapestry", -22, -9, -90, 1, 3),
         ("Sconce", 22, -2, 90, .9, 7.4), ("Sconce", -22, -3, -90, .9, 7.4), ("Sconce", 6, -18, 180, .9, 7.4), ("Mat", 13, -15.4, 0, 1.2), ("Broom_Corner", 21, 16, 90, .9), ("Sill_Candle", -1, -17.7, 0, 1, 4.8), ("Sill_Herbs", -14, -17.7, 0, 1, 4.8), ("Wall_Pegs", 14, 18, 0, .7, 3), ("Sacks", -20, 14.6, -90, .8))
    P.box("난로불", 16.4, 17.4, 2.2, 2.5, 6.2, 7.8, "lavaH", "Neon", hit=False, light=FIRE + [32, 1.5], fire=[4, 6])
    T.mats(P, (-12, -6, 13, 11, "greenC", "linen"), (11, 6, 10, 8, "red0", "herbY", 90))
    lamps(P, H, (-12, -6), (4, -7), (-10, 11), (9, 6))
    SH.sign(P, "Inn", 5.6, -D - .6, 9.6)
    door_lamp(P, (19, 8.6, -D - 6.6), (7, 8.6, -D - 6.6))
    # 표시: 지붕 위로 치켜든 큰 초롱. 제 지붕을 쓰고 있어 젖지 않는다
    x, z = -30, -12
    P.box("초롱 장대", x - 1.2, x + 1.2, -14, top + 16, z - 1.2, z + 1.2, "timD", W0)
    P.box("초롱 가로대", x - 3, x + 15, top + 12, top + 13.6, z - .8, z + .8, "timD", W0)
    P.put("초롱 버팀", (1.1, 11, 1.1), (x + 4.2, top + 8.6, z), "tim1", W0, (0, 0, -48))
    c, y = x + 11, top + 1.5
    P.box("큰 초롱 줄", c - .25, c + .25, y + 6.5, top + 12.2, z - .25, z + .25, "ropeP", "Fabric", hit=False)
    P.box("큰 초롱 불", c - 3.1, c + 3.1, y - 5, y + 4, z - 3.1, z + 3.1, "lamp", "Neon", hit=False, light=[255, 196, 118, 60, 2.2])
    for i in range(5):
        P.box("큰 초롱 살", c - 3.4, c + 3.4, y - 5.2 + i * 2.3, y - 4.8 + i * 2.3, z - 3.4, z + 3.4, "timD", W0, hit=False)
    for a in (-1, 1):
        for b in (-1, 1):
            P.box("큰 초롱 살", c + a * 3.3 - .3, c + a * 3.3 + .3, y - 5.4, y + 4.4, z + b * 3.3 - .3, z + b * 3.3 + .3, "timD", W0, hit=False)
    for i, w in enumerate((5.8, 4.2, 2.4)):
        P.box("큰 초롱 지붕", c - w, c + w, y + 4.2 + i * 1.1, y + 5.4 + i * 1.1, z - w, z + w, ("th1", "th0", "th1")[i], WD, hit=False)
    P.box("큰 초롱 술", c - .5, c + .5, y - 9, y - 5.2, z - .5, z + .5, "red0", "Fabric", hit=False)


def smithy(P):
    """대장간"""
    W, D, H = 23, 20, 14
    top = shell(P, "대장간", "Smithy", W, D, H, [(-12, 8, .5, 11, "door"), (2, 6, 4.6, 10.2, "Show_Iron"), (12, 6, 4.6, 10.2, "Show_Smith")], ((), ((2, 6, 4.6, 10.2, "win"),)),
                ("timD", "tim1", "tim0", "tim1"), ("thD", "th1", "timD", "th1", "thD"), 34, moss=((-1, 13, .85, 8), (1, -10, .6, 9)), porch=20, cross=True, beams=(-15, -5, 5, 15))
    P.box("굴뚝", 8, 18, .5, top + 5, D - 1, D + 8, "rk1", "Slate")                          # 뒤에 붙은 돌 굴뚝
    P.box("굴뚝", 9.4, 16.6, top + 5, top + 14, D + .4, D + 6.6, "rk0", "Slate")
    P.box("굴뚝갓", 8.4, 17.6, top + 14, top + 15.6, D - .6, D + 7.6, "rk3", "Slate", steam=1.2)
    furn(P, ("Forge", 13, 9.4, 0, 1.2), ("Anvil", 2, 0, 20, 1.2), ("Grindstone", 18.6, -7, 90, 1.1), ("Weapon_Rack", -21, 6, -90), ("Weapon_Rack", -21, -4, -90), ("Armor_Stand", -19.6, 14, -90), ("Smith_Bench", 4, 15.6, 0), ("Coal_Bin", 19, 1, 90), ("Tool_Barrel", -4, 16.4), ("Tool_Wall", -12, 18, 0, 1, 1.4),
         ("Blade_Stand", 6, -16.4, 180, .9), ("Chest", 18.6, -15, 90, .9), ("Shelf_Smith", -13, 17.4, 0, .9), ("Sconce", 21, -3, 90, 1, 7.2), ("Sconce", -21, 1, -90, 1, 7.2), ("Sconce", -4, -18, 180, .9, 7.4), ("Floor_Ash", 12, 1, 0, 1.2), ("Mat", -12, -15.4), ("Broom_Corner", -20.6, -15, 180, .9))
    P.box("화덕숯", 12, 13, 4.6, 4.9, 6, 7, "lava", "Neon", hit=False, light=FIRE + [40, 2.2], fire=[7, 8])
    lamps(P, H, (-10, -8), (4, -4), (-8, 9))
    SH.sign(P, "Smith", -4.6, -D - .6, 9.5)
    door_lamp(P, (-19.6, 9, -D - 2.4))
    # 표시: 지붕보다 높은 작살 다섯을 한데 묶어 세웠다
    P.push(20.5, 0, -33)                                                     # 앞마루 구석(2026-12-27 사용자: 물이 아니라 앞마루 위에)
    for a, b, c, d in ((-3.4, 3.4, -3.4, -2.6), (-3.4, 3.4, 2.6, 3.4), (-3.4, -2.6, -2.6, 2.6), (2.6, 3.4, -2.6, 2.6)):
        P.box("작살 받침", a, b, .3, 2.5, c, d, "timD", W0)
    for i, (rx, rz, h) in enumerate(((0, 0, 46), (9, 6, 41), (-8, 9, 43), (6, -10, 40), (-9, -6, 38))):
        R = B.rot(rx, i * 31, rz)
        o = [0, 16.4, 0]
        f = lambda *v: tuple(float(q) for q in R @ v + o)  # noqa: E731,B023
        P.put("작살 자루", (1.1, h, 1.1), f(0, h / 2 - 16, 0), ("timL", "tim2")[i % 2], W0, (rx, i * 31, rz))
        for w, a, b in ((1.5, 0, 2.6), (2.5, 2.4, 4.4), (1.7, 4.2, 6.6), (.8, 6.4, 9)):
            P.put("작살 촉", (w, b - a, .6), f(0, h - 16 + (a + b) / 2, 0), "grey0", "Metal", (rx, i * 31, rz), hit=False)
        P.put("작살 미늘", (.7, 3.4, .55), f(1.5, h - 15, 0), "grey1", "Metal", (rx, i * 31, rz - 24), hit=False)
    for y, w in ((13.4, 5.2), (15.4, 4.8), (17.4, 5.2)):
        P.put("묶은 줄", (w, 1.3, w), (0, y, 0), "ropeP", "Fabric", (0, y * 9, 0), hit=False)
    P.pop()


def herbalist(P):
    """약방"""
    W, D, H = 20, 18, 14
    top = shell(P, "약방", "Herb", W, D, H, [(5, 8, .5, 11, "door"), (-6, 6, 4.6, 10.2, "Show_Herb"), (-14, 5, 4.6, 10.2, "win")], (((0, 6, 4.6, 10.2, "win"),), ((-4, 6, 4.6, 10.2, "win"),)),
                ("tim0", "tim2", "tim1", "timL"), ("th2", "th0", "th1", "th2", "th0"), 42, moss=((-1, -8, .6, 10), (-1, 8, .86, 13), (1, 4, .5, 9), (1, -10, .84, 8)), porch=20, beams=(-12, -4, 4, 12), veranda=(9, (-19, -10.4, -.4, 10.4, 19)))
    P.kit("F_Counter", -9, 1.1, 4, 0, 1.1)
    SH.shelf(P, -17.6, 8, D - 2.4, "Herb_Cabinet", "Shelf_Herb", "Shelf_Goods")
    furn(P, ("Still", 13.6, 13, 0), ("Alchemy_Table", 15.6, 2, 90), ("Scroll_Rack", -18, 6, -90, .85), ("Herb_Bench", 5, 2, 0), ("Herb_Rack", 7, -5, 0, 1, H - 2.1), ("Herb_Rack", -10, -4, 0, 1, H - 2.1), ("Herb_Bundles", 9, 9, 0, 1, H - 2.1), ("Herb_Bundles", -3, 8, 0, 1, H - 2.1), ("Foot_Tub", -15, -12.6, 0, .9),
         ("Wall_Shelf", -18, -7, -90, .9, 2.2), ("Sconce", -1, -15.9, 180, .9, 7.2), ("Sconce", 18, 8, 90, .9, 7.2), ("Sconce", -18, 11, -90, .9, 7.2), ("Mat", 5, -13.2, 0, 1.1), ("Broom_Corner", 17, -14, 180, .9), ("Sill_Herbs", -14, -15.7, 0, .9, 4.8), ("Wall_Map", -6, 16, 0, .8, 4.6))
    T.mats(P, (4, -7, 9, 7, "herbG", "linen", 90))
    lamps(P, H, (4, -8), (-9, -8), (10, 8), (-10, 9))
    SH.sign(P, "Herb", -1.2, -D - .6, 9)
    door_lamp(P, (10.4, 8, -D - 7.6))
    # 표시: 용마루에서 내민 긴 대에 거꾸로 매단 어른 키 세 곱 약초 다발
    P.box("약초 대", -31, 31, top - 1.8, top - .4, -D - 5.6, -D - 4.4, "timD", W0, hit=False)
    for x in (-17, 17):
        P.box("약초 대 받침", x - .7, x + .7, H - 1, top - .6, -D - 5.4, -D - 4.2, "timD", W0, hit=False)
        P.box("약초 대 받침", x - .6, x + .6, top - 1.9, top - .7, -D - 4.8, -4, "timD", W0, hit=False)
    for x, l, c in ((-28, 21, ("herbG", "herbD", "herbP")), (-9.6, 13, ("herbY", "herbG", "herbY")), (0, 11, ("herbD", "herbG", "herbD")), (9.2, 14, ("herbP", "herbD", "herbP")), (28, 23, ("herbG", "herbY", "herbG"))):
        P.push(x, top - 1.8, -D - 5)
        P.box("약초 끈", -.8, .8, -2.2, .4, -.8, .8, "ropeP", "Fabric", hit=False)
        for i, (dx, dz, w, k, tl) in enumerate(((0, 0, 2.6, 1, 0), (1.5, .5, 2, .84, 6), (-1.6, .3, 2.1, .9, -7), (.3, 1.3, 1.8, .74, 2), (-.4, -1.4, 1.9, .8, -3))):
            P.put("약초 다발", (w, l * k * .5, w), (dx * .6, -1.8 - l * k * .25, dz * .6), "herbD", "Fabric", (0, i * 27, tl), hit=False)
            P.put("약초 다발", (w * 1.7, l * k * .55, w * 1.6), (dx * 1.4 + math.sin(math.radians(tl)) * l * .3, -1.8 - l * k * .7, dz * 1.4), c[i % 3], "Fabric", (0, i * 27 + 14, tl), hit=False)
        P.pop()


def vault(P):
    """금고"""
    W, D, H = 20, 20, 17
    top = shell(P, "금고", "Bank", W, D, H, [(0, 8, .5, 11, "door")], ((), ()), ("rk1", "rk0", "rk2", "rk0"), ("thD", "blueD", "thD", "timD", "blueD"), 26, 3.4, porch=20, cross=True, band=("rk3", "iron2"), beams=(-13, -4.4, 4.4, 13))
    for r in P.rows:
        if r[0].startswith("마을/금고") and r[1] in ("집_널", "집_벽", "집_인방"):
            r[3] = "Slate"
    for y in (3.2, 12.6):                                                    # 쇠 띠
        for a, b, c, d in ((-W - .9, W + .9, -D - .95, -D - .5), (-W - .9, W + .9, D + .5, D + .95), (-W - .95, -W - .5, -D - .5, D + .5), (W + .5, W + .95, -D - .5, D + .5)):
            for p, q in ((a, -5.2), (5.2, b)) if c == -D - .95 else ((a, b),):
                P.box("쇠 띠", p, q, y, y + 1.2, c, d, "iron2", "Metal", hit=False)
    P.box("안_카운터", -12, 17.8, 1, 4.4, 0, 2.8, "rk3", "Slate")
    P.box("안_카운터 판", -12.6, 17.8, 4.1, 4.6, -.6, 3.2, "timD", WD, hit=False)
    for x in range(-11, 18, 4):
        P.box("안_쇠살", x - .25, x + .25, 4.4, 10, 1.2, 1.7, "iron2", "Metal")
    P.box("안_쇠살대", -12, 17.8, 10, 10.7, .9, 2, "iron2", "Metal")
    P.box("금고방 벽", -18, 18, 1, H - 1, 13, 18, "rk3", "Slate")
    furn(P, ("Vault_Door", 0, 13, 0, 1.15), ("Desk", 9, 11, 0), ("Strongbox", -14.6, 11.4), ("Strongbox", 14.9, 11.4), ("Rug", 0, -9, 90, 1.1), ("Shelf_Ledger", -18, -8, -90, .95), ("Scroll_Rack", 18, -8, 90), ("Coin_Table", 9.4, -8, 90), ("Wait_Bench", -9.2, -16.9, 180), ("Chest", 13.2, -16.6, 180, .95), ("Rope_Posts", -5.4, -5.4),
         ("Sconce", 18, -2, 90, 1, 7.6), ("Sconce", -18, -2, -90, 1, 7.6), ("Sconce", -9, 12.9, 0, 1, 8.4), ("Sconce", 9, 12.9, 0, 1, 8.4), ("Mat", 0, -15.4, 0, 1.2), ("Books_Desk", 6, 1.3, 180, 1, 4.6), ("Wall_Map", -18, 7, -90, 1, 2.4))
    lamps(P, H, (-9, -9), (9, -9), (-7, 7), (10, 7))
    door_lamp(P, (-6.6, 9, -D - 2.4), (6.6, 9, -D - 2.4))
    # 표시: 앞 지붕에 비스듬히 얹은 큰 쇠 뚜껑(물에 잠겨도 안 열린다)
    P.push(0, H + 9.4, -D - 2)
    for i, (r, d, c) in enumerate(((10, 1.2, "iron2"), (8.4, 1.9, "grey1"), (3.4, 2.6, "iron2"))):
        for w, h in ((r, r * .42), (r * .75, r * .75), (r * .42, r)):
            P.box("쇠 뚜껑", -w, w, -h, h, -d - h * .004, .3, c, "Metal", hit=False)
    for a in range(0, 360, 45):
        P.put("쇠 뚜껑 못", (1.5, 1.5, .8), (9 * math.cos(math.radians(a + 22.5)), 9 * math.sin(math.radians(a + 22.5)), -1.5), "grey0", "Metal", (0, 0, a), hit=False)
    for a, b, c, d in ((-4.4, 4.4, 2.6, 3.8), (-4.4, 4.4, -3.8, -2.6), (-4.4, -3.2, -2.6, 2.6), (3.2, 4.4, -2.6, 2.6)):
        P.box("쇠 뚜껑 고리", a, b, c, d, -4, -2.9, "rust", "Metal", hit=False)
    P.pop()


def store(P):
    """잡화점"""
    W, D, H = 20, 18, 14
    top = shell(P, "잡화점", "Store", W, D, H, [(-8, 8, .5, 11, "door"), (4, 6, 4.6, 10.2, "Show_Store"), (13, 6, 4.6, 10.2, "win")], (((2, 6, 4.6, 10.2, "win"),), ((-4, 6, 4.6, 10.2, "win"),)),
                ("timL", "tim2", "tim0", "tim2"), ("red0", "red1", "red0", "timD", "red1"), 36, moss=((-1, 11, .8, 8), (1, -6, .7, 12)), porch=20, beams=(-13, -4, 5, 13), veranda=(9, (-19, -13.4, -2.6, 9, 19)))
    P.kit("F_Counter", 9.6, 1.1, 5, 0, 1.1)
    SH.shelf(P, -8.4, 17.6, D - 2.4, "Shelf_Store", "Shelf_Goods", "Shelf_Ware")
    furn(P, ("Stall_Goods", -7, 1, 0), ("Stall_Food", 9, -5, 90), ("Grain_Barrels", 2, -14.4, 180), ("Shelf_Cloth", 18, 5.6, 90, .9), ("Cargo_Pile", -13.8, 12.6, 0, .95), ("Chest", -16.4, -13, -90, .9), ("Sacks", -15.8, -7, -90, .8), ("Tool_Barrel", -16.4, 4), ("Food_Hang", 8, 3, 0, 1, H - 2.1), ("Wall_Shelf", 18, -10.4, 90, 1, 1.8),
         ("Sconce", -18, -3, -90, .9, 7), ("Sconce", 18, 0, 90, .9, 7), ("Sconce", -2, -16, 180, .9, 7.2), ("Mat", -8, -13.4, 0, 1.1), ("Broom_Corner", 17, -14.4, 180, .9), ("Sill_Candle", 13, -15.7, 0, 1, 4.8))
    T.mats(P, (-7, -7, 8, 6, "herbY", "red0", 90))
    lamps(P, H, (-8, -8), (8, -9), (-6, 9), (10, 9))
    SH.sign(P, "Store", -1.6, -D - .6, 9)
    door_lamp(P, (-13.4, 8, -D - 7.6), (-2.6, 8, -D - 7.6))
    # 표시: 용마루 위 큰 저울. 한쪽엔 짐궤, 한쪽엔 자루
    y = top
    P.box("저울 받침", -3, 3, y - 1, y + 1.4, -2.4, 2.4, "timD", W0)
    P.box("저울 기둥", -1, 1, y + 1, y + 17, -1, 1, "tim2", W0)
    P.put("저울 대", (30, 1.5, 1.5), (0, y + 16.4, -1.4), "timL", W0, (0, 0, 7), hit=False)
    P.box("저울 못", -1.3, 1.3, y + 15.1, y + 17.7, -2.6, 1.4, "herbY", "Metal", hit=False)
    for s, yy in ((-1, y + 14.6), (1, y + 18.2)):
        x = s * 14
        for a in (-1, 1):
            P.put("저울 줄", (.3, 8.4, .3), (x + a * 1.9, yy - 4.4, -1.4), "ropeP", "Fabric", (0, 0, a * 26), hit=False)
        P.box("저울 접시", x - 4.6, x + 4.6, yy - 9, yy - 8.2, -5, 2.2, "herbY", "Metal", hit=False)
        P.box("저울 접시", x - 3.4, x + 3.4, yy - 9.7, yy - 9, -4, 1.2, "herbY", "Metal", hit=False)
        if s < 0:
            for x0, x1, h, c in ((x - 3, x + 2.4, 4.4, "tim1"), (x - 3.2, x + 2.6, 1, "timD"), (x - 1, x + .4, 4.6, "timD")):
                P.box("저울 짐궤", x0, x1, yy - 8.2, yy - 8.2 + h, -4.2 - h * .01, 1.4 + h * .01, c, WD, hit=False)
        else:
            for w, a, b in ((2.8, 0, 2.6), (2.2, 2.4, 4), (.9, 3.8, 5.2)):
                P.box("저울 자루", x - w, x + w, yy - 8.2 + a, yy - 8.2 + b, -1.4 - w * .9, -1.4 + w * .9, "linenD", "Fabric", hit=False)


def witch(P):
    """마녀의 집"""
    W, D, H = 22, 18, 14
    top = shell(P, "마녀의 집", "Herb", W, D, H, [(-2, 8, .5, 11, "door"), (9, 6, 4.1, 9.7, "win"), (-13, 6, 4.1, 9.7, "win")], (((0, 6, 4.6, 10.2, "win"),), ()),
                ("oldw", "oldD", "paleD", "oldD"), ("roofG", "roofD", "roofG", "roofD"), 50, 5.4, ((-1, 10, .6, 9), (-1, -12, .82, 10), (1, 0, .6, 16)), porch=9, back=5, band=("oldD", "vioD"), beams=(-14, -5, 4, 13))
    for s, h in ((13, 14.6), (-11, 17)):                                     # 지하 집들과 같은 자리의 가로 널(이 집만 문 위로 비껴 박혀 열린다)
        P.put("박은 널", (11, 1, .5), (-2, h - 1.6, -D - .9), "pale2", WD, (0, 0, s), hit=False)
    for x in (9, -13):
        P.box("창빛", x - 2.6, x + 2.6, 4.6, 9.4, -D + 1.7, -D + 1.8, "pane", "Neon", t=.35, hit=False, light=[255, 190, 112, 30, 1.2])
    P.kit("F_Counter", 9.6, 1.1, 5.4, 0, 1.05)
    SH.shelf(P, 1, 19.4, D - 2.4, "Shelf_Herb", "Herb_Cabinet")
    P.box("솥 받침", -13.6, -4.4, 1.1, 2, 2.4, 10.8, "rk3", "Slate")            # 큰 솥
    for w, a, b, c in ((3.4, 2, 3.2, "iron2"), (4.2, 3.1, 6.2, "iron2"), (3.8, 6.1, 7.2, "wD")):
        P.box("솥", -9 - w, -9 + w, a, b, 6.6 - w, 6.6 + w, c, "Metal")
    P.box("솥 속", -12.4, -5.6, 7.1, 7.3, 3.2, 10, "fung", "Neon", t=.25, hit=False, light=[150, 232, 204, 30, 1.6])
    furn(P, ("Alchemy_Table", 18, -6, 90), ("Still", -17, 13.6, 0), ("Herb_Rack", 4, -4, 0, 1, H - 2.1), ("Herb_Bundles", -12, -5, 0, 1, H - 2.1), ("Herb_Bundles", 14, 8, 0, 1, H - 2.1), ("Scroll_Rack", -20, 3, -90, .85), ("Chest", -18.6, -12.6, -90, .9), ("Books_Desk", 7, 4.4, 180, 1, 4.4), ("Wall_Shelf", 20, 4, 90, .9, 2.4),
         ("Sconce", 20, 10, 90, .9, 7.2), ("Sconce", -20, -6, -90, .9, 7.2), ("Broom_Corner", 19, -14.6, 180, .9), ("Mat", -2, -13.2, 0, 1.1))
    T.mats(P, (3, -6, 9, 7, "vioD", "linenD", 90))
    lamps(P, H, (-6, -7), (9, -8), (10, 9))
    # 표시: 집 둘레 물에서 솟은 굴뚝 셋. 물 밑에서도 불을 땐다
    for i, (x, z, h, ox, big) in enumerate(((-34, 8, 34, 3, 1.1), (33, -4, 27, -2.4, .9), (30, 20, 44, -3.4, 1.25))):
        for k, (a, b, dx) in enumerate(((-16, h * .4, 0), (h * .38, h * .74, ox * .5), (h * .72, h, ox))):
            w = (3.4, 2.9, 2.5)[k] * big
            P.box("잠긴 굴뚝", x + dx - w, x + dx + w, a, b, z - w, z + w, ("rk1", "rk3", "rk0")[(i + k) % 3], "Slate")
        w = 3.3 * big
        P.box("잠긴 굴뚝갓", x + ox - w, x + ox + w, h - .4, h + 1.4, z - w, z + w, "rk3", "Slate", steam=1.4)
        P.box("굴뚝 이끼", x - 3.5 * big, x + 3.5 * big, h * .1, h * .1 + 2.2, z - 3.5 * big, z + 3.5 * big, "mossD", "Grass", hit=False)


# ================================================================ 자리: (집, x, z, 앞이 보는 쪽)
HOUSES = [(headquarters, 2658, 1800, "E"), (inn, 2600, 1892, "S"), (smithy, 2884, 1890, "S"), (herbalist, 2590, 2030, "N"), (vault, 2888, 2032, "N"), (store, 2660, 2112, "E"), (witch, 2660, 1240, "N")]
LEVEL = {headquarters: 8, inn: 8, smithy: 8, herbalist: 8, vault: 8, store: 7, witch: 12}
POSTS = [   # 초롱 장대(등이 길 쪽 -z 로): (x, z, 앞)
    (2706, 1740, "E"), (2774, 1770, "W"), (2706, 1846, "E"), (2774, 1866, "W"), (2668, 1888, "S"), (2812, 1888, "S"), (2668, 2032, "N"), (2812, 2032, "N"), (2520, 1936, "S"), (2656, 1984, "N"), (2836, 1936, "S"), (2930, 1984, "N"), (2970, 1936, "S"), (2706, 2072, "E"), (2774, 2098, "W"), (2706, 2160, "E"), (2774, 2186, "W"),
]
BOATS = [(2560, 1770, 20, 4), (2820, 1790, -14, -3), (2950, 2080, 74, 5), (2560, 2120, 96, -4), (2826, 2130, 8, 3), (2500, 2050, -30, 4)]


def post(P, x, y, z, yaw):
    P.push(x, y, z, yaw)
    P.box("등 받침", -1.4, 1.4, -1, .7, -1.4, 1.4, "rk3", "Slate")
    P.box("등 장대", -.5, .5, .6, 13.6, -.5, .5, "timD", W0)
    P.box("등 가로대", -.35, .35, 12.2, 12.9, -4.6, .5, "timD", W0, hit=False)
    P.put("등 버팀", (.5, 4.4, .5), (0, 11, -1.5), "tim1", W0, (-46, 0, 0), hit=False)
    DP.lantern(P, 0, 9.3, -3.8, 34, 1.3, 3.2)
    P.pop()


def build(P, S, views, spots, doors):
    P.zone = "마을"
    n = len(P.rows)
    for f, x, z, side in HOUSES:
        P.group = f.__doc__
        P.push(x, LEVEL[f], z, T.YAW[side])
        f(P)
        P.pop()
    P.group = "윈드헌터 본부"
    DP.tower(P, 2606, -2, 1800, -90, 0, 0)
    P.group = "등불"
    for x, z, side in POSTS:
        post(P, x, S.at(x, z), z, T.YAW[side])
    P.group = "배"
    for x, z, yaw, t in BOATS:
        DP.boat(P, x, 2.6, z, yaw, t)
        for d in (-1, 1):
            P.box("배 말뚝", x + d * 7 - .6, x + d * 7 + .6, -4, 7.4, z + 9 * d - .6, z + 9 * d + .6, "timD", W0)
    doors += P.__dict__.get("doors", [])
    for name, x, z, tx, tz, ty, who in (("마을 큰둑", 2740, 1790, 2660, 1800, 24, True), ("마을 광장", 2740, 2020, 2620, 1890, 24, True), ("서둑", 2650, 1960, 2590, 2020, 18, True), ("동둑", 2800, 1960, 2890, 1890, 22, True), ("금고 앞", 2850, 1960, 2888, 2024, 18, True), ("남둑", 2750, 2070, 2670, 2112, 20, True), ("마녀의 집", 2660, 1180, 2660, 1226, 22, True)):
        views.append([name, x, z, S.at(x, z), tx, tz, ty, who])
    for name, f, x, z in (("여관 안", inn, 2590, 1902), ("본부 안", headquarters, 2672, 1812), ("약방 안", herbalist, 2580, 2022), ("마녀 안", witch, 2670, 1228), ("대장간 안", smithy, 2892, 1900), ("금고 안", vault, 2880, 2020), ("잡화점 안", store, 2670, 2104)):
        q = next(h for h in HOUSES if h[0] == f)
        views.append([name, x, z, LEVEL[f] + 1.1, 2 * q[1] - x, 2 * q[2] - z, LEVEL[f] + 6, False])
    spots.append(dict(zone="마을", tag="TeleportSpot", name="수상 마을", at=[2740, S.at(2740, 1960) + 3, 1960], yaw=0, attributes=dict(Region="늪지대", SpotName="수상 마을", Order=3)))
    print("마을 부품 %d" % (len(P.rows) - n))
    return []
