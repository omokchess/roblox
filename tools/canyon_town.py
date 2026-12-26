# -*- coding: utf-8 -*-
"""canyon_town.py — 사막 오아시스 마을(2026-12-26). canyon_build.py 가 부른다: pond(L) = 못 자리를 파고, build(P, L, …) = 마을 전부.

자리는 모두 손 표다. 마을 좌표 (u, v) = 못 가운데(월드 2030, -228)에서 동·남으로 잰 스터드. 집 안 좌표 = 앞이 -z, 원점은 바닥 가운데.
2026-12-26 사용자: "설원 마을처럼 기능 건물만 남기고… 길거리 상점처럼 기능을 할 것 같지만 하지 않는 것들도 삭제" → 여관·대장간·금고·약방·잡화점(문으로 들어가는 방, doors.json → BuildingDoors)과 마구간(말)만.
시장·가판·천막·텃밭·우물·굴집·살림집은 없다. 남·북·서쪽은 협곡 벽을 세우고 그 뒤를 지상까지 채웠다. 지상으로는 승강기(lift)로 오른다.
흙벽 집: 밑이 두꺼운 벽 · 납작 지붕과 난간벽 · 삐죽 나온 들보 끝 · 나무 살창 · 천 차양. 조각상·뼈 없음, 바닥 잔해 없음, 걷는 길 폭 10 넘게."""
import math

import geo_build as B
import geo_shops as S
from geo_props import FIRE, street

B.C.update({
    "ado": (214, 178, 134), "adoL": (228, 200, 162), "adoD": (184, 142, 102), "adoR": (194, 128, 92), "adoW": (236, 218, 188), "reed": (172, 140, 94), "reedD": (142, 112, 74),
    "palm": (98, 122, 66), "palmD": (74, 98, 56), "palmL": (130, 146, 82), "trunk": (128, 98, 68), "trunkD": (104, 78, 54), "date": (168, 92, 44), "soil": (112, 84, 60), "soilD": (92, 68, 50),
    "teal": (58, 126, 128), "indigo": (62, 78, 122), "madder": (158, 66, 48), "ochre": (206, 152, 70), "linen": (224, 208, 176), "water": (64, 146, 150), "hay": (204, 172, 96), "dark": (46, 34, 30),
})
CX, CZ, GY = 2030, -228, 10.0                                            # 못 가운데 · 마을 바닥(가라앉히기 전)
LIFT, LIFT_TOP = (CX - 171, CX - 125, CZ - 176, CZ - 138), (CX - 176, CX - 120, CZ - 214, CZ - 166)   # 승강기 자리(벽 바위가 나오지 않는다) · 위 내리는 곳(벽 꼭대기가 트인다)
YAW = {"N": 0, "E": -90, "S": 180, "W": 90}
POND = [(-56, 50, -60, 58), (-72, -50, -32, 38), (44, 66, -42, 22), (-32, 28, -78, -56), (-40, 16, 52, 74)]
WATER = GY - 1.2


def pond(h, walk, G):
    """못 자리 칸을 4.6 낮춘다(둘레 한 칸이 물가 비탈이 된다)"""
    K = G.K
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            X, Z = G.real(G.X0 + (i + .5) * 10, G.Z0 + (j + .5) * 10)
            if walk[i, j] and any(a < X - CX < b and c < Z - CZ < d for a, b, c, d in POND):
                h[i, j] = GY - 4.6


# ================================================================ 작은 것들
def tilt(P, name, a, b, w, t, color, mat="Fabric", hit=False, **kw):
    """두 점 사이에 걸친 판(폭 w, 두께 t). 앞뒤(z)나 옆(x)으로만 기운다"""
    dx, dy, dz = (q - p for p, q in zip(a, b))
    n, m = math.sqrt(dx * dx + dy * dy + dz * dz), tuple((p + q) / 2 for p, q in zip(a, b))
    if abs(dz) > abs(dx):
        P.put(name, (w, t, n), m, color, mat, (-math.degrees(math.atan2(dy, dz)), 0, 0), hit=hit, **kw)
    else:
        P.put(name, (n, t, w), m, color, mat, (0, 0, math.degrees(math.atan2(dy, dx))), hit=hit, **kw)


def awning(P, x0, x1, z, y, out, colors, drop=2.4, poles=True):
    """천 차양: 벽(z)에서 앞(-z)으로 out 만큼. colors = 줄무늬. 끝에 술이 달린다"""
    n = len(colors)
    w = (x1 - x0) / n
    for i, c in enumerate(colors):
        x = x0 + (i + .5) * w
        tilt(P, "차양", (x, y, z), (x, y - drop * .35, z - out * .5), w + .04, .16, c)
        tilt(P, "차양", (x, y - drop * .35, z - out * .5), (x, y - drop, z - out), w + .04, .16, c)
        P.box("차양 술", x - w / 2, x + w / 2, y - drop - (.9, 1.25, 1.05)[i % 3], y - drop + .1, z - out - .1, z - out + .1, c, "Fabric", hit=False)
    P.box("차양 대", x0 - .5, x1 + .5, y - drop - .3, y - drop + .05, z - out + .1, z - out + .5, "woodL", "Wood", hit=False)
    if poles:
        for x in (x0 + .2, x1 - .2):
            P.box("차양 기둥", x - .35, x + .35, 0, y - drop, z - out + .05, z - out + .75, "wood", "Wood")


def lattice(P, x, y, z, w, h, seed=0):
    """나무 살창(가운데 x, 창 밑 y, 벽 두께 가운데 z)과 안 보이는 막이"""
    P.box("막이", x - w / 2, x + w / 2, y, y + h, z - .3, z + .3, "stone", "SmoothPlastic", t=1.0)
    for a, b, c, d in ((-w / 2, w / 2, 0, .5), (-w / 2, w / 2, h - .5, h), (-w / 2, -w / 2 + .5, .5, h - .5), (w / 2 - .5, w / 2, .5, h - .5)):
        P.box("살창 틀", x + a, x + b, y + c, y + d, z - .45, z + .45, "wood", "Wood", hit=False)
    n = int(w / 1.1)
    for i in range(1, n):
        q = x - w / 2 + i * w / n
        P.box("살창", q - .14, q + .14, y + .4, y + h - .4, z - .14, z + .14, ("woodL", "wood")[(i + seed) % 2], "Wood", hit=False)
    for i, f in enumerate((.24, .5, .76)):
        P.box("살창", x - w / 2 + .4, x + w / 2 - .4, y + h * f - .14, y + h * f + .14, z - .22, z + .22, ("wood", "woodL")[(i + seed) % 2], "Wood", hit=False)


def jars(P, *rows):
    """(틀, x, z[, 돌림, 크기, 높이])"""
    from canyon_dress import HIT
    for n, x, z, *a in rows:
        yaw, s, y = [*a, *(0, 1, 0)[len(a):]]
        P.kit(n, x, y, z, yaw, s)
        P.push(x, y, z, yaw)
        for b in HIT.get(n, ()):
            P.box("막이", *(v * s for v in b), "stone", "SmoothPlastic", t=1.0)
        P.pop()


FROND = [(0, 1.0), (38, .86), (71, 1.06), (112, .92), (146, 1.0), (183, .84), (221, 1.08), (254, .9), (289, 1.0), (327, .94)]


def palm(P, h, lean, turn, big=1.0):
    """대추야자: 휘어 오르는 네모 줄기 일곱 마디 + 잎 열 장(세 마디씩 처진다) + 열매 송이"""
    P.push(0, 0, 0, turn)
    y, x, n = -1.0, 0.0, 7
    for i in range(n):
        a = lean * (1.5 - i * .22)
        w, s = (1.9 - i * .13) * big, (h + 1) / n
        P.put("야자 줄기", (w, s + .5, w * .96), (x + math.sin(math.radians(a)) * s / 2, y + s / 2, 0), ("trunk", "trunkD")[i % 2], "Wood", (0, i * 13, -a))
        x, y = x + math.sin(math.radians(a)) * s, y + math.cos(math.radians(a)) * s
    P.put("야자 속", (2.4 * big, 1.5, 2.4 * big), (x, y + .3, 0), "trunkD", "Wood", (0, 20, 0), hit=False)
    for i, (deg, k) in enumerate(FROND):
        P.push(x, y + .7, 0, deg)
        up, r, q = (34, 24, 42)[i % 3], 0.0, 0.0
        for j, (l, fall, w) in enumerate(((3.6, 0, 1.5), (3.8, 38, 2.0), (3.4, 74, 1.3))):
            l, e = l * k * big, math.radians(up - fall)
            P.put("야자 잎", (w * big, .2, l + .5), (0, q + math.sin(e) * l / 2, -(r + math.cos(e) * l / 2)), ("palm", "palmD", "palmL")[(i + j) % 3], "Fabric", (math.degrees(e), 0, 0), hit=False)
            r, q = r + math.cos(e) * l, q + math.sin(e) * l
        P.pop()
    for a, b in ((1.1, .5), (-.7, 1.0), (.1, -1.2)):
        P.put("대추 송이", (.9, 1.7, .9), (x + a * big, y - 1.0, b * big), "date", "Fabric", (0, 25, 8), hit=False)
    P.pop()


# ================================================================ 흙벽 집
def face(P, half, dep, holes, H, T, tone, band, inner, kit=None, label="", room=None, trim=0.0):
    """벽 한 면(앞 = -z, 벽 바깥 = -dep). holes = [(가운데 x, 폭, 아래, 위, 'door'|'win'|틀 이름)]. inner = 안벽 반폭"""
    x = -half
    out = lambda a, b, y0, y1, th, c: P.box("집_벽 밑", a, b, y0, y1, -dep - th, -dep + .2, c, "Concrete")  # noqa: E731
    for c, w, lo, hi, kind in sorted(holes) + [(half + 50, 100, 0, 0, None)]:
        a, b = c - w / 2, c + w / 2
        if a - x > .1:
            P.box("집_벽", x, a, .5, H, -dep, -dep + T, tone, "Concrete")
            out(x, a, 0, 3.4, .75, "adoD")
            out(x, a, 3.4, 7.2, .35, tone)
        if kind is None:
            break
        P.box("집_벽", a, b, hi, H, -dep, -dep + T, tone, "Concrete")
        P.put("집_인방", (w + 3, 1.0, .9), (c, hi + .5, -dep - .15), "wood", "Wood")
        P.box("안_인방", a - 1.2, b + 1.2, hi, hi + .8, -dep + T, -dep + T + .3, "wood", "Wood", hit=False)
        if kind == "door":
            S.doorway(P, label, kit, c, -dep + T / 2, 8, 9.9, room)
            for s in (a - .9, b):
                P.box("집_문틀", s, s + .9, .5, hi, -dep - .5, -dep + T + .1, "woodD", "Wood")
            P.box("집_디딤", c - 6, c + 6, -1, .5, -dep - 4.6, -dep - .7, "flag", "Slate")
        else:
            P.box("집_벽", a, b, .5, lo, -dep, -dep + T, tone, "Concrete")
            out(a, b, 0, 3.4, .75, "adoD")
            P.box("집_창턱", a - .5, b + .5, lo - .45, lo + .1, -dep - .9, -dep + T + .5, "adoW", "Concrete")
            if kind == "win":
                lattice(P, c, lo + .1, -dep + T / 2, w, hi - lo - .1, int(c) % 2)
            else:
                P.kit("F_" + kind, c, lo + .1, -dep)
                P.box("막이", a, b, lo, hi, -dep + .7, -dep + 1.3, "stone", "SmoothPlastic", t=1.0)
        x = b
    x = -inner                                                              # 안벽 띠: 밑은 붉은 흙, 위에 타일 한 줄
    for c, w, lo, hi, kind in sorted(holes) + [(inner, 0, 0, 0, None)]:
        a, b = max(-inner, c - w / 2 - (.9 if kind == "door" else 0)), min(inner, c + w / 2 + (.9 if kind == "door" else 0))
        for p, q in ((x, a), (a, b)) if kind and kind != "door" else ((x, a),):
            if q - p > .2:
                P.box("안_벽 밑띠", p, q, 1.1, 3.6, -dep + T, -dep + T + .22, band[0], "Concrete", hit=False)
                P.box("안_타일 줄", p, q, 3.6, 4.2, -dep + T, -dep + T + .32, band[1], "SmoothPlastic", hit=False)
        x = b


def tiles(P, w, d, y, tone=("flag", "flagL", "flagD")):
    """방바닥: 크기가 섞인 돌판"""
    P.box("집_바닥", -w, w, y - 1.2, y - .06, -d, d, "flagD", "Slate")
    z, i = -d, 0
    while z < d - .1:
        e = min(d, z + (4.4, 3.4, 5.0, 3.8)[i % 4])
        e = d if d - e < 1.6 else e
        x, j = -w, i * 2
        while x < w - .1:
            q = min(w, x + (4.8, 3.6, 6.0, 4.2, 3.2)[j % 5])
            q = w if w - q < 1.6 else q
            P.box("바닥 돌판", x + .06, q - .06, y - .1, y - .012 * (j % 3), z + .06, e - .06, tone[(j * 2 + i) % 3], "Slate", hit=False)
            x, j = q, j + 1
        z, i = e, i + 1


def adobe(P, label, kit, W, D, H, front, sides=((), ()), tone="ado", band=("adoR", "teal"), top=None, beams=(), vigas=(), rail=(), cap="adoL"):
    """W·D = 반 폭·반 깊이. front·sides(왼, 오른) = 구멍 줄. vigas = [(x, 길이)] 앞벽에 나온 들보 끝, rail = 난간벽 [(면 'NSEW', 처음, 끝, 높이)]"""
    T, top = 2.0, top or H
    P.box("집_기단", -W - 1.6, W + 1.6, -2, .5, -D - 1.6, D + 1.6, "flagD", "Slate")
    tiles(P, W - T, D - T, 1.1)
    room = (-W, W, 0, top, -D, D)
    for yaw, half, dep, holes in ((0, W, D, front), (180, W, D, ()), (90, D - T, W, sides[0]), (-90, D - T, W, sides[1])):
        P.push(0, 0, 0, yaw)
        face(P, half, dep, holes, H, T, tone, band, (W if yaw % 180 == 0 else D) - T, kit, label, room)
        P.pop()
    for sx in (-1, 1):
        for sz in (-1, 1):                                                 # 밑이 굵은 모서리
            for w, y0, y1, c in ((2.3, -1, H * .3, "adoD"), (1.8, H * .3, H * .68, tone), (1.35, H * .68, H + 1.9, cap)):
                P.box("집_모서리", sx * W - w, sx * W + w, y0, y1, sz * D - w, sz * D + w, c, "Concrete")
    P.box("안_천장", -W + .3, W - .3, top, H + .9, -D + .3, D - .3, "reed", "WoodPlanks")
    P.box("집_지붕", -W - .3, W + .3, H - .05, H + 1, -D - .3, D + .3, cap, "Concrete")
    for x in beams:
        P.box("안_들보", x - .55, x + .55, top - 1.05, top + .05, -D + T, D - T, "wood", "Wood", hit=False)
    for x, l in vigas:
        P.box("들보 끝", x - .5, x + .5, H - 2.0, H - 1.0, -D - l, -D + .1, "wood", "Wood", hit=False)
    for s, a, b, h in rail:
        q = {"N": (a, b, -D - .1, -D + 1.3), "S": (a, b, D - 1.3, D + .1), "W": (-W - .1, -W + 1.3, a, b), "E": (W - 1.3, W + .1, a, b)}[s]
        P.box("난간벽", *q[:2], H + .9, H + 1 + h, *q[2:], cap, "Concrete")
    return H + 1


def loft(P, x0, x1, z0, z1, y0, y1, wins=(), tone="adoL", rail=1.6):
    """지붕 위 작은 방(속이 찬 덩이) — 불 켜진 살창. wins = [(면, 가운데, 폭, 높이)]"""
    P.box("윗방", x0, x1, y0 - .2, y1, z0, z1, tone, "Concrete")
    P.box("윗방 띠", x0 - .35, x1 + .35, y1 - .2, y1 + .9, z0 - .35, z1 + .35, "adoD", "Concrete")
    for a in ((x0, x1, z0, z0 + 1), (x0, x1, z1 - 1, z1), (x0, x0 + 1, z0 + 1, z1 - 1), (x1 - 1, x1, z0 + 1, z1 - 1)):
        P.box("난간벽", *a[:2], y1 + .8, y1 + .9 + rail, *a[2:], tone, "Concrete")
    for s, c, w, h in wins:
        yaw, x, z = {"N": (0, c, z0), "S": (180, c, z1), "W": (90, x0, c), "E": (-90, x1, c)}[s]
        P.push(x, 0, z, yaw)
        P.box("윗방 불빛", -w / 2, w / 2, y0 + 3.2, y0 + 3.2 + h, -.06, .3, "ochre", "Neon", t=.25, hit=False)
        lattice(P, 0, y0 + 3.2, -.25, w, h, int(c) % 2)
        P.pop()


def stair(P, x0, x1, z, H, d=1.7, back=1):
    """지붕으로 오르는 바깥 층계: z 에서 back 쪽으로 한 단 1 씩. x0~x1 = 폭"""
    n = int(H)
    for i in range(n):
        a, b = sorted((z + back * d * i, z + back * d * n))
        P.box("층계", x0, x1, i - (.6 if i else 2), min(H, i + 1), a, b, ("ado", "adoL", "ado")[i % 3], "Concrete")
    return z + back * d * n


def flip(P, *rows):
    """가구 표: 왼쪽·오른쪽을 뒤집은 자리로(지열지대 가게와 방 생김새가 다르게)"""
    out = []
    for n, x, z, *a in rows:
        t = -(a[0] if a else 0)
        d = .55 if n in ("Sconce", "Tapestry", "Wall_Shelf", "Wall_Map") else 0                 # 어도비 벽은 지열지대 벽보다 얇다: 등판이 벽에 닿게 민다
        out.append((n, -x + d * math.sin(math.radians(t)), z + d * math.cos(math.radians(t)), t, *a[1:]))
    S.furn(P, *out)


def mats(P, *rows):
    """바닥에 까는 천: (x, z, 폭, 깊이, 바탕, 테[, 돌림])"""
    for x, z, w, d, c, e, *t in rows:
        P.push(x, 1.1, z, t[0] if t else 0)
        P.box("깔개", -w / 2, w / 2, 0, .12, -d / 2, d / 2, e, "Fabric", hit=False)
        P.box("깔개", -w / 2 + .6, w / 2 - .6, .1, .18, -d / 2 + .6, d / 2 - .6, c, "Fabric", hit=False)
        for k in (-.28, 0, .28):
            P.put("깔개 무늬", (d * .16, .06, d * .16), (w * k, .19, 0), e, "Fabric", (0, 45, 0), hit=False)
        P.pop()


def cushion(P, *rows):
    for x, z, c, t in rows:
        P.put("방석", (2.3, .6, 2.3), (x, 1.45, z), c, "Fabric", (0, t, 0), hit=False)


def lamp(P, x, y, z, top, r=26, b=1.3):
    """천장에 매단 등(Z_Lantern_Hang)과 불빛"""
    P.kit("Z_Lantern_Hang", x, top, z)
    P.box("등빛", x - .1, x + .1, y, y + .2, z - .1, z + .1, "ochre", "Neon", t=1.0, hit=False, light=[255, 196, 122, r, b])


def inn(P):
    """여관 48×40, 두 층 높이 덩이 + 지붕 마루(바깥 층계로 오른다)"""
    H = adobe(P, "여관", "Inn", 24, 20, 15, [(0, 8, .5, 11, "door"), (-14, 6, 4.6, 10.2, "win"), (13, 6, 4.6, 10.2, "win")], (((-6, 6, 4.6, 10.2, "win"), (8, 5, 4.6, 10.2, "win")), ((4, 6, 4.6, 10.2, "win"),)), "adoL", ("adoR", "indigo"), 14,
              (-17.5, -10.6, -3.8, 3.4, 10.2, 17), [(-19, 2.2), (-13.4, 2.8), (-8, 1.9), (-2.6, 2.5), (3.4, 2.1), (9, 2.9), (15, 2.0), (19.4, 2.4)],
              [("N", -22, -9, 2.8), ("N", -9, 11, 1.9), ("N", 11, 22, 2.6), ("W", -18, 18, 2.4), ("E", -18, 4, 2.6), ("S", -22, 22, 2.6)])
    loft(P, -23, 3, 4, 19, H, H + 12, [("N", -15, 5, 5), ("N", -5, 5, 5), ("E", 11, 5, 5)])
    loft(P, -21, -9, 7, 18, H + 12.9, H + 21, [("N", -15, 4, 4)], "ado", 1.2)
    stair(P, 25.8, 36, -14, 16)
    P.box("층계참", 22.8, 36, 12, 16, 13.1, 20, "adoL", "Concrete")
    P.box("난간벽", 34.9, 36.2, 16, 18.4, 13.2, 20, "ado", "Concrete")
    awning(P, 5, 19, 3.8, H + 9, 12, ("madder", "linen", "madder", "ochre", "linen"), 1.6, poles=False)       # 지붕 마루 그늘
    for x in (5.4, 18.6):
        P.box("차양 기둥", x - .3, x + .3, H, H + 7.4, -8, -7.4, "wood", "Wood")
        P.box("차양 기둥", x - .3, x + .3, H, H + 9, 3.2, 3.8, "wood", "Wood")
    P.push(12, H, -2, 0)
    jars(P, ("Z_Mat_Set", 0, 0, 90))
    P.pop()
    jars(P, ("Z_Jar_Big", 19.6, 14.5, 40, .9, H), ("Z_Lantern_Floor", 4.6, -15.6, 20, 1, H), ("Z_Jars_Row", 13, 16.4, 0, .9, H))
    awning(P, -7, 7, -20.4, 13.4, 9, ("indigo", "linen", "indigo", "linen"), 2.2)
    # 방: 오른쪽 뒤 카운터, 왼쪽 앞은 낮은 상과 방석, 벽난로
    P.kit("F_Counter", 15.6, 1.1, 9.4, 0, 1.1)
    S.shelf(P, 4.8, 21.4, 17.6, "Shelf_Inn", "Shelf_Pantry")
    mats(P, (-12, -8.4, 14, 11, "madder", "ochre"), (13.4, -9.4, 11, 9, "indigo", "linen"), (0, 4, 8, 6, "ochre", "madder", 90))
    flip(P, ("Table_Round", 12, -8.4, 0, .95), ("Table_Round", -13.4, -9.4, 0, .9), ("Fireplace", 16.6, 14.6, 0, 1.0), ("Hearth_Seats", 14.6, 5.4, 160, 1.0), ("Cask_Row", 5.2, 17.6, 0, .9), ("Food_Hang", -18, 5, 0, .9, 13), ("Pan_Rail", -11.4, 9.6, 0, .9, 13),
         ("Tapestry", 22, -1, 90, 1.0, 3), ("Tapestry", -22, -10, -90, .9, 3.4), ("Sconce", 22, 12, 90, .9, 7.4), ("Sconce", -22, -2.6, -90, .9, 7.4), ("Sconce", 7.6, -18, 180, .9, 7.4), ("Key_Board", -22, 15, -90, .8, 1.8), ("Wall_Pegs", 9.4, 18, 0, .7, 2.6),
         ("Broom_Corner", -21, -17, 180, .9), ("Mat", 0, -15.4, 0, 1.2), ("Sacks", -2.2, 16, 0, .8), ("Sill_Bottles", -13, -17.7, 0, 1, 4.8), ("Sill_Candle", 14, -17.7, 0, 1, 4.8), ("Sill_Herbs", 21.7, 6, -90, 1, 4.8))
    cushion(P, (-16.6, -8.6, "indigo", 12), (-12.4, -13, "ochre", -8), (-8, -9.4, "teal", 30), (-11, -4.4, "linen", 5), (17.6, -9.6, "ochre", 14), (13.2, -13.6, "madder", -20), (9.6, -8, "linen", 8))
    P.box("난로불", -17.4, -15.8, 2.2, 2.5, 12.6, 13.6, "lavaH", "Neon", hit=False, light=FIRE + [32, 1.5], fire=[4, 6])
    for x, z in ((-11, -6), (12, -6), (3, 8), (-12, 11)):
        lamp(P, x, 8, z, 14.15)
    S.sign(P, "Inn", 7.6, -20.6, 9.6)
    jars(P, ("Z_Jar_Stand", -15, -23.4, 0, .9), ("Z_Jar_Big", 20, -23.6, 200, .9))


def smithy(P):
    """대장간 46×40: 트인 앞마루 아래 바깥 작업대, 네모 굴뚝"""
    H = adobe(P, "대장간", "Smithy", 23, 20, 14, [(12, 8, .5, 11, "door"), (-3.6, 6, 4.6, 10.2, "Show_Iron"), (-12, 6, 4.6, 10.2, "Show_Smith"), (2.8, 4, 5.4, 10.2, "win")], ((), ((3, 6, 4.6, 10.2, "win"),)), "ado", ("brickD", "ochre"), 13,
              (-16, -8, 0, 8, 16), [(-17, 2.4), (-9.6, 2.0), (-1, 2.7), (6.4, 2.2), (18, 2.5)], [("N", -21, 4, 2.2), ("N", 4, 21, 3.0), ("E", -18, 18, 2.2), ("W", -18, 6, 2.6), ("S", -8, 21, 2.0)], "adoD")
    P.box("굴뚝", -20, -8, .9, 27, 8, 19, "adoR", "Concrete")
    P.box("굴뚝", -18.6, -9.4, 27, 36, 9.4, 17.6, "brick", "Brick")
    P.box("굴뚝갓", -19.6, -8.4, 36, 37.6, 8.4, 18.6, "adoD", "Concrete", steam=1.3)
    P.box("굴뚝불", -17, -11, 37.6, 38, 11, 16, "lavaD", "Neon", hit=False)
    loft(P, 6, 20, 5, 18, H, H + 9, [("N", 13, 5, 4.4)], "ado", 1.4)
    awning(P, -21, 0, -20.4, 13, 11, ("adoR", "linen", "adoR", "adoR", "linen", "adoR"), 2.0)
    jars(P, ("Z_Jar_Big", 20.6, -23.4, 160, .9))
    P.kit("O_Iron_Bars", -26, 0, 4)
    P.box("막이", -27.6, -24.4, 0, 3, -3, 11, "stone", "SmoothPlastic", t=1.0)
    flip(P, ("Forge", 14.4, 8.6, 0, 1.2), ("Anvil", 5, -2, 0, 1.2), ("Grindstone", 18.8, -6, 90, 1.1), ("Weapon_Rack", -20.9, -10, -90, 1.0), ("Armor_Stand", -20, -2.6, -90, 1.0), ("Armor_Stand", -20, 8.6, -90, 1.0), ("Smith_Bench", -5.4, 4, 90, 1.0),
         ("Coal_Bin", 19, 0, 90, 1.0), ("Tool_Barrel", 4.6, 16.4, 0, 1.0), ("Tool_Wall", -.8, 18, 0, 1.0, 1.4), ("Blade_Stand", 8.2, -16.4, 180, .9), ("Chest", 19.2, -15.6, 90, .9), ("Weapon_Rack", -14.6, 17.6, 0, 1.0), ("Shelf_Smith", -5.6, 17.6, 0, .9),
         ("Sconce", -21, 12.6, -90, 1, 7.2), ("Sconce", 21, -11, 90, 1, 7.2), ("Sconce", -6.4, -18, 180, .9, 7.4), ("Floor_Ash", 12, .6, 0, 1.2), ("Mat", -12, -15.4, 0, 1.0), ("Wall_Pegs", -10, 17.9, 0, .6, 5), ("Broom_Corner", -20.6, 16, -90, .9))
    P.box("화덕숯", -14.9, -13.9, 4.6, 4.9, 5.2, 6.2, "lava", "Neon", hit=False, light=FIRE + [40, 2.2], fire=[7, 8])
    mats(P, (13.6, -6, 9, 6, "adoR", "ochre", 90))
    for x, z in ((12, -4), (-2, -9), (6, 11)):
        lamp(P, x, 8, z, 13.2)
    S.sign(P, "Smith", 18.8, -20.6, 9.5)


def herb(P):
    """약방 40×36: 옥상 온실과 화분 난간"""
    H = adobe(P, "약방", "Herb", 20, 18, 13, [(-5, 8, .5, 11, "door"), (6.4, 6, 4.6, 10.2, "Show_Herb"), (14, 5, 4.6, 10.2, "win")], (((0, 6, 4.6, 10.2, "win"),), ((-2, 6, 4.6, 10.2, "win"),)), "adoW", ("palmD", "teal"), 12,
              (-13, -6, 1, 8, 14), [(-15.6, 2.2), (-10, 1.8), (1, 2.6), (10, 2.1), (17, 2.4)], [("N", -18, 18, 1.8), ("W", -16, 16, 2.2), ("E", -16, 16, 2.0), ("S", -18, 18, 2.4)])
    street(P, "O_Greenhouse", 0, H, 1.6)
    for i, x in enumerate((-14.4, -9.6, -1.4, 4.2, 12.8)):                    # 난간 위 화분
        P.box("화분", x - 1.4, x + 1.4, H + 1.8, H + 3.1, -18.1, -16.6, ("adoR", "adoD", "madder", "adoR", "adoD")[i], "Concrete", hit=False)
        P.put("푸성귀", (2.6, 1.8, 1.9), (x, H + 3.7, -17.3), ("palm", "palmL", "herb", "palmD", "palmL")[i], "Fabric", (0, i * 33, 0), hit=False)
    awning(P, -11, 2, -18.4, 12.8, 8, ("teal", "linen", "teal", "linen"), 2.0)
    P.kit("F_Counter", 9.8, 1.1, 3.6, 0, 1.1)
    S.shelf(P, -8.6, 17.6, 15.6, "Shelf_Goods", "Herb_Cabinet", "Shelf_Herb")
    flip(P, ("Still", 13.4, 13.4, 0, 1.0), ("Alchemy_Table", -16.1, -10.6, -90, 1.0), ("Scroll_Rack", 17.9, 6.6, 90, .85), ("Herb_Bench", 9.6, -1.6, 0, 1.0), ("Herb_Rack", -8, -3, 0, 1.0, 11.9), ("Herb_Rack", 10, -5, 0, 1.0, 11.9), ("Herb_Bundles", -8, 10, 0, 1.0, 11.9),
         ("Herb_Bundles", 2, 6.4, 0, 1.0, 11.9), ("Foot_Tub", 15.6, -13, 0, .9), ("Wall_Shelf", 17.9, -8.6, 90, .9, 2.2), ("Sconce", 0, -15.9, 180, .9, 7.2), ("Sconce", -17.9, 6, -90, .9, 7.2), ("Sconce", 17.9, 11.4, 90, .9, 7.2), ("Mat", 5, -13.2, 0, 1.1),
         ("Broom_Corner", -17, 13.4, -90, .9), ("Sill_Herbs", -14, -15.7, 0, .9, 4.8), ("Sill_Herbs", 17.7, 0, -90, 1, 4.8), ("Sill_Bottles", -17.7, -2, 90, 1, 4.8), ("Wall_Map", 6, 15.9, 0, .8, 4.6))
    mats(P, (-3.6, -5, 10, 8, "teal", "linen", 90))
    cushion(P, (-15.4, -6.2, "ochre", 14), (-15.8, -9.6, "linen", 40))
    for x, z in ((-4, -2), (9, -9), (8, 9), (-12, 9)):
        lamp(P, x, 7.6, z, 12.15)
    S.sign(P, "Herb", 1.6, -18.6, 9)
    jars(P, ("Z_Jars_Row", 11, -21.6, 0, .8))
    street(P, "O_Pot_Urn", -15.4, 0, -21.6)
    street(P, "O_Pot_Stone", -18.6, 0, -21.2, 30)


def store(P):
    """잡화점 40×36: 짐 쌓인 옥상, 앞에 넓은 천막 가판"""
    H = adobe(P, "잡화점", "Store", 20, 18, 13, [(8, 8, .5, 11, "door"), (-4, 6, 4.6, 10.2, "Show_Store"), (-13, 6, 4.6, 10.2, "win")], (((2, 6, 4.6, 10.2, "win"),), ((-4, 6, 4.6, 10.2, "win"),)), "ado", ("ochre", "madder"), 12,
              (-14, -7, 0, 7, 14), [(-17, 2.0), (-9, 2.7), (-1.6, 2.1), (14.6, 2.6)], [("W", -16, 16, 1.4), ("E", -16, 16, 1.4), ("S", -18, 18, 1.6), ("N", -18, -11, 1.8), ("N", 12, 18, 1.8)])
    P.kit("O_Store_Load", 0, H, 0, 180, .92)
    awning(P, -19, 2, -18.4, 13, 12, ("ochre", "linen", "ochre", "madder", "ochre", "linen", "ochre"), 2.2)
    P.kit("F_Counter", -9.8, 1.1, 5, 0, 1.1)
    S.shelf(P, -17.6, 8.6, 15.6, "Shelf_Ware", "Shelf_Goods", "Shelf_Store")
    flip(P, ("Stall_Food", -8, 1.4, 90, 1.0), ("Stall_Goods", 7, -5, 0, 1.0), ("Grain_Barrels", -1.4, -14.4, 180, 1.0), ("Shelf_Cloth", -17.9, 5.6, -90, .9), ("Cargo_Pile", -14.2, 12.9, 0, .95), ("Chest", 16.6, -13.6, 90, .9), ("Sacks", 15.8, -8.6, 90, .8),
         ("Tool_Barrel", 16.4, 7.4, 0, 1.0), ("Tapestry", 17.9, 11.4, 90, .8, 3.2), ("Food_Hang", -8, 4.6, 0, 1.0, 11.9), ("Wall_Shelf", -17.9, -10.4, -90, 1.0, 1.8), ("Sconce", 17.9, -8.6, 90, .9, 7), ("Sconce", -17.9, .8, -90, .9, 7), ("Sconce", -13, -15.9, 180, .9, 7.2),
         ("Mat", -8, -13.4, 0, 1.1), ("Broom_Corner", -17.2, -14.4, 180, .9), ("Sill_Candle", 13, -15.7, 0, 1, 4.8), ("Sill_Herbs", 17.7, 2, -90, 1, 4.8), ("Wall_Pegs", -1.5, -16.2, 180, .6, 4.6))
    mats(P, (8, -6, 8, 6, "ochre", "madder", 90))
    for x, z in ((8, -5), (-7, -9), (-6, 10), (10, 9)):
        lamp(P, x, 7.6, z, 12.15)
    S.sign(P, "Store", 13.6, -18.6, 9)


def bank(P):
    """금고 40×40: 창이 없는 두꺼운 덩이. 층이 물러나며 오르는 네모 탑"""
    H = adobe(P, "금고", "Bank", 20, 20, 18, [(0, 8, .5, 11, "door")], ((), ()), "adoD", ("stoneD", "bronze"), 17, (-13, -4.4, 4.4, 13), [(-15, 2.0), (-9.4, 2.4), (9.4, 2.4), (15, 2.0)], [("N", -18, 18, 2.6), ("S", -18, 18, 2.6), ("W", -18, 18, 2.6), ("E", -18, 18, 2.6)], "mesa")
    for x0, x1, h in ((-21.4, -13, 11), (-12, -6.6, 14.6), (6.6, 12, 14.6), (13, 21.4, 11)):       # 앞에 덧댄 두꺼운 벽
        P.box("덧벽", x0, x1, -1, h, -22.6, -19.6, "mesa", "Sandstone")
    P.box("쇠 띠", -20.5, 20.5, 14.9, 16, -20.5, 20.5, "bronzeD", "Metal")
    P.box("윗덩이", -14, 14, H - .1, H + 17, -14, 14, "mesa", "Sandstone")
    P.box("윗덩이 띠", -14.6, 14.6, H + 17, H + 18.4, -14.6, 14.6, "adoD", "Concrete")
    P.box("윗덩이", -8, 8, H + 18.4, H + 22, -8, 8, "mesaL", "Sandstone")
    P.box("윗덩이 띠", -8.6, 8.6, H + 22, H + 23, -8.6, 8.6, "bronzeD", "Metal")
    P.kit("O_Bank_Emblem", 0, 13.2, -20.7)
    P.box("안_카운터", -12, 17.6, 1, 4.4, 0, 2.8, "adoD", "Sandstone")
    P.box("안_카운터 판", -12.6, 17.7, 4.1, 4.6, -.6, 3.2, "flagL", "Slate", hit=False)
    for x in (-9.4, -3.5, 2.4, 8.3, 14.2):
        P.box("안_카운터 칸", x - 2.2, x + 2.2, 1.95, 3.85, -.16, 0, "bronzeD", "Metal", hit=False)
        P.put("안_카운터 징", (.8, .8, .3), (x, 2.9, -.24), "bronze", "Metal", (0, 0, 45), hit=False)
    for x in range(-11, 18, 4):
        P.box("안_쇠살", x - .25, x + .25, 4.4, 10, 1.2, 1.7, "iron", "Metal")
    P.box("안_쇠살대", -12, 17.6, 10, 10.7, .9, 2, "bronzeD", "Metal")
    P.box("금고방 벽", -18, 18, 1, 17, 13, 18, "mesa", "Sandstone")
    flip(P, ("Vault_Door", 0, 13, 0, 1.15), ("Desk", -9, 11.4, 0, 1.0), ("Desk", 9, 11.4, 0, 1.0), ("Strongbox", -14.9, 11.5, 0, 1.0), ("Strongbox", 14.9, 11.5, 0, 1.0), ("Rug", 0, -9, 90, 1.1), ("Shelf_Ledger", 17.9, -8, 90, .95), ("Scroll_Rack", -17.9, -8, -90, 1.0),
         ("Coin_Table", -9.4, -8, 90, 1.0), ("Wait_Bench", 9.2, -16.9, 180, 1.0), ("Chest", -13.2, -16.6, 180, .95), ("Rope_Posts", 5.4, -5.4, 0, 1.0), ("Sconce", 17.9, -2, 90, 1, 7.6), ("Sconce", -17.9, -2.2, -90, 1, 7.6), ("Sconce", -9, 12.9, 0, 1, 8.4), ("Sconce", 9, 12.9, 0, 1, 8.4),
         ("Tapestry", -14.4, 12.9, 0, 1.0, 5), ("Tapestry", 14.4, 12.9, 0, 1.0, 5), ("Mat", 0, -15.4, 0, 1.2), ("Books_Desk", -6, 1.3, 180, 1.0, 4.6), ("Wall_Map", 17.9, 7, 90, 1, 2.4))
    for x, z in ((-9, -8), (9, -8), (-8, 7), (10, 7)):
        lamp(P, x, 9.6, z, 13)
        P.box("안_등줄", x - .06, x + .06, 13, 17, z - .06, z + .06, "iron", "Metal", hit=False)
    for s in (-1, 1):
        street(P, "O_Brazier_Stand", s * 8.6, 0, -26)


def stable(P):
    """마구간 60×34: 앞이 트인 흙벽 헛간. 칸 넷 · 건초 · 물구유 · 안장 걸이"""
    P.box("집_기단", -30, 30, -2, .3, -15, 17, "flagD", "Slate")
    P.box("집_벽", -30, 30, 0, 14, 15, 17.4, "adoD", "Concrete")
    for x0, x1 in ((-31.4, -28.4), (28.4, 31.4)):
        P.box("집_벽", x0, x1, 0, 14, -15, 17.4, "ado", "Concrete")
        P.box("집_벽 밑", x0 - .7, x1 + .7, 0, 3.6, -15.7, 18, "adoD", "Concrete")
    for x in (-14.4, .4, 14.2):                                            # 칸막이: 널 울
        P.box("칸 기둥", x - .7, x + .7, 0, 13, -14.4, -13, "woodD", "Wood")
        P.box("칸 기둥", x - .5, x + .5, 0, 13, 1, 2, "wood", "Wood")
        for y in (1.4, 3.6, 5.6):
            P.box("칸 널", x - .25, x + .25, y, y + 1.3, 1.4, 15, ("wood", "woodL", "woodD")[int(y) % 3], "WoodPlanks")
    P.box("들보", -31, 31, 13, 14.3, -14.6, -13, "wood", "Wood")
    P.box("집_지붕", -32.4, 32.4, 14.2, 15.4, -17.6, 18.4, "adoL", "Concrete")
    P.box("지붕 갈대", -31, 31, 15.3, 15.9, -16.4, 17.2, "reed", "WoodPlanks")
    for x, l in ((-26, 2.4), (-19, 1.8), (-9, 2.6), (-3, 2.0), (6, 2.5), (11, 1.9), (20, 2.4), (26, 2.1)):
        P.box("들보 끝", x - .5, x + .5, 13.2, 14.2, -17.6 - l, -17, "wood", "Wood", hit=False)
    for x, z, w, h, d, t in ((-22, 11, 9, 2.6, 6, 0), (-23.4, 11.6, 5, 4.6, 4.6, 8), (8, 11.6, 8, 2.2, 5.4, 0), (22.6, 10.6, 9, 5.4, 6.6, 0), (21, 11.4, 5.6, 7.6, 5, -10)):
        P.put("건초", (w, h, d), (x, .3 + h / 2, z), "hay", "Fabric", (0, t, 0))
    for x in (-8, 7.4):                                                      # 돌 구유
        P.box("구유", x - 4.4, x + 4.4, 0, 2.4, 4, 7, "flagD", "Slate")
        P.box("구유 물", x - 3.8, x + 3.8, 2.4, 2.5, 4.6, 6.4, "water", "Glass", t=.2, hit=False)
    for x, z in ((-26.6, 2), (-26.6, 7)):                                    # 안장 걸이
        P.box("안장 대", x - 1.8, x + 1.8, 3.4, 4.2, z - .4, z + .4, "wood", "Wood")
        P.put("안장", (2.6, .9, 2.8), (x + .4, 4.6, z), "madder", "Fabric")
        P.put("안장", (1.2, 1.3, 2.2), (x + 1.4, 5.0, z), "woodD", "Fabric")
    jars(P, ("Z_Pack_Pile", 22, -7, 180, 1), ("Z_Jar_Big", -25.4, -8, 90, .9))
    S.furn(P, ("Oar_Rack", 28.4, 6, 90, .9), ("Sconce", 0, 14.9, 0, 1.0, 7))
    lamp(P, -7, 8, -4, 14.4, 28)
    lamp(P, 15, 8, -4, 14.4, 28)


# ================================================================ 건물마다 멀리서도 무슨 집인지 보이는 표시 하나(2026-12-26 사용자 "어떤 역할을 하는지 잘 보이도록 특색을 하나씩")
B.C.update({"steel": (112, 116, 124), "steelL": (146, 150, 158), "steelD": (74, 78, 86), "gold": (206, 160, 70), "goldD": (164, 120, 50), "flask": (70, 138, 104), "flaskL": (124, 176, 132)})


def arc(P, name, x, y, z, r, a0, a1, n, wide, d, color, mat="Metal"):
    """앞(-z)을 보는 둥근 테: a0~a1 도를 n 토막으로. wide(t) = 토막의 폭(t 0~1)"""
    for i in range(n):
        t = (i + .5) / n
        a = a0 + (a1 - a0) * t
        P.put(name, (math.radians(abs(a1 - a0)) * r / n * 1.12, wide(t), d + i % 2 * .06), (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), z), color if isinstance(color, str) else color[i % len(color)], mat, (0, 0, a + 90), hit=False)


def mark_inn(P):
    """여관 = 지붕 위 초승달과 별, 난간에 널어 말리는 이불"""
    x, y, z = -3.4, 37.4, 5.6
    arc(P, "달", x, y, z, 5.4, 62, 298, 15, lambda t: 1.0 + 3.0 * math.sin(math.pi * t), 1.3, ("ochre", "gold"), "SmoothPlastic")
    for t in (0, 45):
        P.put("별", (2.7, 2.7, 1.2 + t * .002), (x + 1.5, y + .2, z), "linen", "SmoothPlastic", (0, 0, t), hit=False)
    P.box("별 대", x + 1.3, x + 1.7, 29.4, y - .8, z - .2, z + .2, "gold", "SmoothPlastic", hit=False)
    for a, b in ((x - 4.6, 5), (x - 1.2, 3.4)):
        P.box("달 받침", a - .35, a + .35, 28.6, 28.6 + b, z - .35, z + .35, "wood", "Wood")
    P.box("달 받침", x - 5.6, x + 2, 28.7, 29.6, z - .9, z + .9, "woodD", "Wood")
    for a, w, l, c, s, top in ((-18.6, 4.4, 5.6, "indigo", "linen", 19.8), (-13.4, 4, 4.9, "madder", "ochre", 19.8), (14.4, 4.2, 5.4, "teal", "linen", 19.6), (19, 3.6, 4.8, "linen", "madder", 19.6)):
        P.box("이불", a - w / 2, a + w / 2, top - l, top + .3, -20.55, -20.2, c, "Fabric", hit=False)
        P.box("이불", a - w / 2, a + w / 2, top, top + .32, -20.5, -18.3, c, "Fabric", hit=False)
        for q in (.16, .5, .84):
            P.box("이불 줄", a - w / 2 - .02, a + w / 2 + .02, top - l + l * q - .28, top - l + l * q + .28, -20.62, -20.3, s, "Fabric", hit=False)
        P.box("이불 테", a - w / 2, a + w / 2, top - l - .3, top - l + .1, -20.6, -20.2, s, "Fabric", hit=False)


def mark_smithy(P):
    """대장간 = 지붕 위 큰 모루와 망치, 앞벽 방패, 옆마당 화덕"""
    x, y, z = -9, 16, -15
    P.box("모루 나무", x - 4, x + 4, y - 1.3, y + 2.8, z - 2.6, z + 2.6, "trunkD", "Wood")
    for a in (y + .5, y + 1.8):
        P.box("모루 테", x - 4.15, x + 4.15, a, a + .5, z - 2.75, z + 2.75, "steelD", "Metal", hit=False)
    for w, a, b, d, c in ((3.6, 2.8, 3.8, 2.3, "steelD"), (2.7, 3.8, 4.8, 1.8, "steel"), (2.1, 4.8, 6.2, 1.4, "steel"), (3.2, 6.2, 7.2, 1.8, "steel"), (5.2, 7.2, 9.6, 2.1, "steelL")):
        P.box("모루", x - w, x + w, y + a, y + b, z - d, z + d, c, "Metal")
    for i, (a, b, h, d) in enumerate(((5.1, 6.9, 2.0, 1.7), (6.8, 8.4, 1.5, 1.2), (8.3, 9.7, 1.0, .7))):   # 뿔
        P.box("모루 뿔", x + a, x + b, y + 9.5 - h, y + 9.55 - i * .06, z - d, z + d, "steelL", "Metal")
    P.put("망치 자루", (1, 11, 1), (x - 1.6, y + 14.4, z - .4), "wood", "Wood", (0, 0, 24), hit=False)
    P.put("망치 머리", (6.4, 3.2, 3), (x + .9, y + 10.9, z - .4), "steelD", "Metal", (0, 0, 14), hit=False)
    P.put("망치 머리", (1.1, 3.5, 3.3), (x + 3.7, y + 11.6, z - .4), "steelL", "Metal", (0, 0, 14), hit=False)
    for a, c, e in ((7, "madder", "steelL"), (12.4, "steel", "ochre"), (17.8, "teal", "steelL")):       # 난간벽의 방패 셋
        for i, (w, h) in enumerate(((1.0, .5), (.82, .82), (.5, 1.0))):
            P.box("방패 테", a - 2.2 * w, a + 2.2 * w, 16.4 - 2.2 * h, 16.4 + 2.2 * h, -20.7 - i * .04, -20, e, "Metal", hit=False)
            P.box("방패", a - 1.75 * w, a + 1.75 * w, 16.4 - 1.75 * h, 16.4 + 1.75 * h, -20.95 - i * .04, -20.4, c, "Wood" if i < 2 else "Fabric", hit=False)
        P.box("방패 배꼽", a - .6, a + .6, 15.8, 17, -21.3, -20.6, e, "Metal", hit=False)
    P.push(29.5, 0, -9)
    P.box("화덕", -4.4, 4.4, -1, 3, -3.4, 3.4, "brickD", "Brick")
    P.box("화덕 턱", -4.8, 4.8, 3, 3.7, -3.8, 3.8, "flagD", "Slate")
    P.box("화덕 불씨", -3.4, 3.4, 3.5, 3.95, -2.4, 2.4, "lavaD", "Neon", hit=False, light=FIRE + [20, 1.4], fire=[3, 4])
    for a, b, h, t in ((-2.2, -1, 1.1, 20), (.4, .9, 1.4, 50), (2.2, -.8, 1.0, 10), (-.8, 1.4, .9, 70)):
        P.put("숯", (1.6, h, 1.4), (a, 3.9, b), "dark", "Slate", (8, t, 5), hit=False)
    for a in (-4, 4):
        for b in (-3, 3):
            P.box("화덕 기둥", a - .35, a + .35, 3.6, 10, b - .35, b + .35, "steelD", "Metal")
    for i, w in enumerate((5, 3.6, 2.2)):
        P.box("화덕 갓", -w, w, 10 + i * 1.3, 11.4 + i * 1.3, -w * .8, w * .8, ("steelD", "steel", "steelD")[i], "Metal")
    P.box("화덕 굴뚝", -1.2, 1.2, 13.8, 20, -1.2, 1.2, "steelD", "Metal", steam=.7)
    P.pop()


def mark_bank(P):
    """금고 = 윗덩이 앞면의 거대한 둥근 금고 문, 앞벽 위에 쌓인 큰 금화"""
    y, z = 27.4, -14.2
    arc(P, "금고 테", 0, y, z, 7.2, 0, 360, 20, lambda t: 2.2, 1.6, ("bronzeD", "bronze"))
    for i, (w, h) in enumerate(((6.2, 2.4), (5.6, 4.0), (4.0, 5.6), (2.4, 6.2))):
        P.box("금고 문", -w, w, y - h, y + h, z - .7 - i * .05, z + .5, "steel", "Metal", hit=False)
    arc(P, "금고 속테", 0, y, z - .7, 4.3, 0, 360, 16, lambda t: .7, .9, "bronze")
    for i in range(12):
        a = math.radians(i * 30)
        P.put("금고 징", (1, 1, .9), (7.2 * math.cos(a), y + 7.2 * math.sin(a), z - .8), "gold", "Metal", (0, 0, i * 30 + 45), hit=False)
    for i in range(5):                                                      # 손잡이 바퀴
        a = i * 72 + 90
        P.put("금고 손잡이", (4.4, .6, .6), (2.2 * math.cos(math.radians(a)), y + 2.2 * math.sin(math.radians(a)), z - 1.7), "gold", "Metal", (0, 0, a), hit=False)
        P.put("금고 손잡이", (1.1, 1.1, 1.1), (4.3 * math.cos(math.radians(a)), y + 4.3 * math.sin(math.radians(a)), z - 1.7), "goldD", "Metal", (0, 0, a), hit=False)
    P.box("금고 축", -1.1, 1.1, y - 1.1, y + 1.1, z - 2.2, z - .4, "goldD", "Metal", hit=False)
    for a in (y - 4.4, y + 2.6):
        P.box("금고 돌쩌귀", 7.4, 11.4, a, a + 1.8, z - 1.1, z + .4, "bronzeD", "Metal", hit=False)
    for x, n in ((-15.2, 6), (-18.9, 9), (15.2, 8), (18.9, 5)):
        for i in range(n):
            P.put("큰 금화", (.62, 3.0, 3.0), (x + (i * 5 % 3 - 1) * .12, 11.3 + i * .64, -21.1 + (i * 7 % 3 - 1) * .1), ("gold", "goldD", "gold")[i % 3], "Metal", (0, 0, 90), hit=False, shape="Cylinder")


def mark_herb(P):
    """약방 = 지붕 위 큰 초록 약병, 문 옆 절구, 벽을 타는 덩굴"""
    x, y, z = 14, 14, -13.6
    P.box("약병 받침", x - 3.4, x + 3.4, y - .2, y + 2.4, z - 3, z + 3, "adoD", "Concrete")
    P.box("약병 받침", x - 3.8, x + 3.8, y + 2.3, y + 3, z - 3.4, z + 3.4, "adoL", "Concrete")
    for i, (w, a, b) in enumerate(((2.7, 3, 4), (3.9, 3.9, 5.6), (4.3, 5.5, 8.4), (3.7, 8.3, 9.9), (2.5, 9.8, 11), (1.3, 10.9, 14.2))):
        P.box("약병", x - w, x + w, y + a, y + b, z - w * .84, z + w * .84, "flaskL" if i in (0, 5) else "flask", "SmoothPlastic", t=.12)
    P.box("약병 물", x - 4.36, x + 4.36, y + 5.6, y + 7.4, z - 3.68, z + 3.68, "flaskL", "SmoothPlastic", hit=False)
    P.box("약병 테", x - 1.7, x + 1.7, y + 13.6, y + 14.5, z - 1.5, z + 1.5, "flaskL", "SmoothPlastic", hit=False)
    P.box("약병 마개", x - 1.1, x + 1.1, y + 14.2, y + 16.4, z - 1, z + 1, "trunk", "Wood", hit=False)
    P.put("약병 쪽지", (4, 2.6, .2), (x, y + 6.8, z - 3.82), "linen", "Fabric", (0, 0, 4), hit=False)
    P.put("쪽지 잎", (1.5, .8, .2), (x - .4, y + 6.9, z - 3.95), "palmD", "Fabric", (0, 0, 40), hit=False)
    P.put("쪽지 잎", (1.5, .8, .2), (x + .5, y + 6.7, z - 3.97), "palmD", "Fabric", (0, 0, -40), hit=False)
    P.push(26, 0, -13)
    for w, a, b, c in ((3.6, -1, .9, "flagD"), (2.2, .8, 2, "flag"), (2.9, 1.9, 3.2, "flagL"), (3.6, 3.1, 5, "flagL"), (4.1, 4.9, 7, "flagL")):
        P.box("큰 절구", -w, w, a, b, -w * .94, w * .94, c, "Slate")
    P.box("절구 속", -3.2, 3.2, 6.9, 7.1, -3, 3, "palmD", "Fabric", hit=False)
    for a, b, t in ((-1.8, .8, 20), (1.6, -1.2, 70), (.6, 1.8, 130), (-1.4, -1.8, 200)):
        P.put("절구 잎", (2, .5, 1.1), (a, 7.3, b), ("palm", "palmL")[t % 40 > 10], "Fabric", (12, t, 0), hit=False)
    P.put("공이", (1.5, 9.6, 1.5), (1.7, 10.4, .4), "adoW", "Slate", (6, 0, -22), hit=False)
    P.put("공이", (2.2, 1.5, 2.2), (3.6, 15, .9), "adoW", "Slate", (6, 0, -22), hit=False)
    P.pop()
    for x, y, w, h in ((-19.4, 11, 3, 4.6), (-18.6, 7.6, 2.2, 3.4), (-17.2, 12, 3.2, 2.4), (-19.6, 4.6, 1.8, 3.4), (-14.4, 12.3, 3, 1.7), (-18.2, 14.2, 4.4, 1.8), (18.6, 12, 2.6, 3.6), (19.4, 8.6, 1.8, 3.6), (17.2, 14, 3.6, 1.6), (19.6, 5.4, 1.4, 2.8)):
        P.put("덩굴", (w, h, .9), (x, y, -18.55), ("palmD", "palm", "herb")[int(x * 3 + y) % 3], "Fabric", (0, 0, (y * 7) % 9 - 4), hit=False)


def mark_store(P):
    """잡화점 = 지붕 위 큰 저울, 옆에 쌓인 짐"""
    x, y, z = .5, 20, -14
    P.box("저울 단", x - 4.4, x + 4.4, 13.8, 19, z - 2.6, z + 2.6, "adoD", "Concrete")
    P.box("저울 단", x - 5, x + 5, 18.9, 20, z - 3.1, z + 3.1, "adoL", "Concrete")
    P.box("저울 받침", x - 3.4, x + 3.4, y - .2, y + 1.4, z - 2, z + 2, "woodD", "Wood")
    P.box("저울 받침", x - 2.2, x + 2.2, y + 1.3, y + 2.4, z - 1.4, z + 1.4, "wood", "Wood")
    P.box("저울 기둥", x - 1, x + 1, y + 2.3, y + 14, z - 1, z + 1, "goldD", "Metal")
    P.put("저울 머리", (3, 3, 2.2), (x, y + 15, z), "gold", "Metal", (0, 0, 45), hit=False)
    P.put("저울대", (18, 1.6, 1.4), (x, y + 13, z - .1), "gold", "Metal", (0, 0, 6), hit=False)
    for s, top, pan in ((-1, y + 12.1, y + 4.4), (1, y + 13.9, y + 6.2)):
        a = x + s * 8
        P.put("저울 고리", (1.3, 1.3, 1.2), (a, top, z), "bronzeD", "Metal", (0, 0, 45), hit=False)
        for d in (-2.6, 2.6):
            tilt(P, "저울 줄", (a, top - .4, z - .1), (a + d, pan + .3, z - .1), .4, .4, "goldD", "Metal")
        P.box("저울 접시", a - 3.3, a + 3.3, pan - .3, pan + .4, z - 2.4, z + 2.4, "gold", "Metal", hit=False)
        P.box("저울 접시", a - 2.3, a + 2.3, pan - .9, pan - .2, z - 1.6, z + 1.6, "goldD", "Metal", hit=False)
        if s < 0:
            P.box("저울 상자", a - 2, a + 2, pan + .3, pan + 3.4, z - 1.5, z + 1.5, "wood", "WoodPlanks", hit=False)
            P.box("저울 상자 띠", a - 2.1, a + 2.1, pan + 1.5, pan + 2.1, z - 1.6, z + 1.6, "steelD", "Metal", hit=False)
        else:
            for i, (d, c) in enumerate(((-1.4, "madder"), (.1, "teal"), (1.5, "ochre"))):
                P.put("저울 옷감", (3.6, 1.4, 1.4), (a + d, pan + 1.1, z + (i - 1) * .06), c, "Fabric", (0, 90, 0), hit=False, shape="Cylinder")
            P.put("저울 옷감", (3.6, 1.4, 1.4), (a - .6, pan + 2.3, z), "linen", "Fabric", (0, 90, 0), hit=False, shape="Cylinder")
    for a, b, y0, w, t, c in ((24.6, -10, 0, 5, 6, "wood"), (25, -4, 0, 4.4, -8, "woodL"), (24.8, -8.2, 5, 4, 14, "woodL")):      # 옆벽의 나무 상자
        P.push(a, y0, b, t)
        P.box("짐 상자", -w / 2, w / 2, 0 if y0 else -1, w, -w / 2, w / 2, c, "WoodPlanks")
        for u in (-w / 2 + .35, w / 2 - .35):
            for v in (-w / 2 + .35, w / 2 - .35):
                P.box("짐 상자 기둥", u - .45, u + .45, 0, w + .12, v - .45, v + .45, "woodD", "Wood", hit=False)
        P.box("짐 상자 띠", -w / 2 - .1, w / 2 + .1, w * .44, w * .56, -w / 2 - .1, w / 2 + .1, "woodD", "Wood", hit=False)
        P.pop()


def mark_stable(P):
    """마구간 = 지붕 앞 큰 편자, 지붕 위 건초 더미"""
    y, z = 24, -15.4
    arc(P, "편자", 0, y, z, 6.4, -52, 232, 17, lambda t: 2.2 + .7 * math.sin(math.pi * t), 1.4, ("steel", "steelL", "steel"))
    for a in (-30, -8, 16, 164, 188, 210, 60, 120):
        P.put("편자 구멍", (.7, .7, .3), (6.4 * math.cos(math.radians(a)), y + 6.4 * math.sin(math.radians(a)), z - .8), "dark", "Slate", (0, 0, a), hit=False)
    P.box("편자 대", -7, 7, 15.8, 17, z - 1, z + 1, "woodD", "Wood")
    for x in (-4.1, 4.1):
        P.box("편자 대", x - .7, x + .7, 16.8, 19.6, z - .7, z + .7, "wood", "Wood")
    for x, d, w, h, t in ((-20, -8, 7, 4, 4), (-13.4, -7, 5.6, 4, -6), (-17.6, -7.6, 5.6, 4, 12), (17, -8.4, 7, 4, -5), (23.6, -7, 5.6, 4, 8)):
        b = 15.8 + (4 if x == -17.6 else 0)
        P.put("건초 단", (w, h, 4.6), (x, b + h / 2, d), "hay", "Fabric", (0, t, 0))
        for q in (-w * .26, w * .26):
            P.put("건초 끈", (.4, h + .14, 4.8), (x + q * math.cos(math.radians(t)), b + h / 2, d - q * math.sin(math.radians(t))), "trunkD", "Fabric", (0, t, 0), hit=False)


MARKS = {inn: mark_inn, smithy: mark_smithy, bank: mark_bank, herb: mark_herb, store: mark_store, stable: mark_stable}


# ================================================================ 사막 승강기(2026-12-26 사용자): 마을 북벽을 타고 지상까지. 움직임 = src/server/MastLiftService.luau(꼬리표 SnowMastLift)
def ring(P, x, y, z, r, color, w=1.1):
    """세워 둔 도르래 바퀴(축 = x): 테 열여섯 + 살 넷"""
    for i in range(16):
        a = i * 22.5
        P.put("도르래", (w, .9, r * .42), (x, y + r * math.sin(math.radians(a)), z + r * math.cos(math.radians(a))), color, "Wood", (90 - a, 0, 0), hit=False)
        P.put("도르래 쇠테", (w * .5, .25, r * .44), (x, y + (r + .5) * math.sin(math.radians(a)), z + (r + .5) * math.cos(math.radians(a))), "iron", "Metal", (90 - a, 0, 0), hit=False)
    for i in range(4):
        P.put("도르래 살", (w * .6, .6, r * 1.95), (x + i * .03, y, z), "trunkD", "Wood", (i * 45 + 10, 0, 0), hit=False)
    P.put("도르래 축", (w + 3.4, 1.2, 1.2), (x, y, z), "iron", "Metal", hit=False)


def lift(P, L, u=-148, v=-155, top=169.0):
    """마을 북서 구석의 큰 화물 승강기(2026-12-26 사용자 "크기를 크게 짜고 구석에"): 한 무리가 함께 타는 32 × 30 널 칸. 자리 안 좌표: 앞(마을) = +z, 벽 = -z, 바닥 = 0"""
    fl = L.at(CX + u, CZ + v)
    P.push(CX + u, fl, CZ + v)
    H, W, D, T = top - fl, 16.0, 15.0, 25.0                                    # 지상 턱 높이 · 칸 반폭 · 반깊이 · 지상 위로 솟은 틀 높이
    P.model("사막 승강기", ["SnowMastLift"], Rise=round(H - .8, 2), Speed=14)
    P.put("Call_Bottom", (1, 1, 1), (W - 5, 3.4, D + 5), "wood", t=1, hit=False)
    P.put("Call_Top", (1, 1, 1), (W - 5, H + 3.4, -D - 6), "wood", t=1, hit=False)
    for s in (-1, 1):
        x = s * (W + 2.6)
        for i in range(7):                                                     # 벽에 박은 굵은 기둥: 일곱 토막, 이음매마다 밧줄 감개와 쇠띠
            a, b = i * (H + T) / 7, (i + 1) * (H + T) / 7
            P.box("승강기 기둥", x - 1.4 + i % 2 * .08, x + 1.4 - i % 2 * .07, a - (3 if i == 0 else .3), b, -13.6 + i % 2 * .07, -10.8 - i % 2 * .08, ("trunk", "wood")[i % 2], "Wood")
            if i:
                P.box("밧줄 감개", x - 1.7, x + 1.7, a - 2, a + 1.4, -13.9, -10.5, "reedD", "Fabric", hit=False)
                for y in (a - 2.7, a + 1.8):
                    P.box("쇠띠", x - 1.6, x + 1.6, y, y + .45, -13.8, -10.6, "iron", "Metal", hit=False)
        P.box("기둥 받침", x - 2.6, x + 2.6, -2, 1.8, -14.8, -9.6, "flagD", "Slate")
        for i in range(6):                                                     # 벽으로 뻗은 들보 + 버팀
            y = 15 + i * 25.4
            P.box("벽 들보", x - .9, x + .9, y, y + 1.8, -30, -11, "trunkD", "Wood", hit=False)
            P.put("벽 버팀", (1.1, 1.1, 13), (x, y - 4.2, -17.4), "trunk", "Wood", (-40, 0, 0), hit=False)
        for z in (-6, 6):                                                      # 칸 양옆을 매단 굵은 밧줄 둘
            P.box("밧줄", x - s * 1.4 - .3, x - s * 1.4 + .3, 0, H + T + 3, z - .3, z + .3, "reedD", "Fabric", hit=False)
            P.box("매듭돌", x - s * .4 - 1.9, x - s * .4 + 1.9, -2, 1.6, z - 1.9, z + 1.9, "flag", "Slate")
        # 지상에서 밖으로 내민 틀
        P.box("틀 기둥", x - 1.5, x + 1.5, H - 5, H + T, -D - 8, -D - 5, "trunk", "Wood")
        P.box("틀 내민 들보", x - 1.1, x + 1.1, H + T, H + T + 2.2, -D - 20, 11, "wood", "Wood")
        P.put("틀 버팀", (1.4, 1.4, 20), (x, H + T - 7, -D + 1), "trunkD", "Wood", (-44, 0, 0), hit=False)
        P.put("틀 뒷버팀", (1.4, 1.4, 28), (x, H + T / 2, -D - 14), "trunkD", "Wood", (62, 0, 0))
        P.box("뒷버팀 돌", x - 2.4, x + 2.4, H - 1, H + 1.8, -D - 23.4, -D - 18.4, "flagD", "Slate")
        for z in (-6, 6):
            ring(P, x - s * 1.4, H + T + 6.2, z, 3.6, "wood")
            for t in (-1, 1):
                P.put("도르래 받침", (.7, 6.4, 1.1), (x - s * 1.4 + t * 1.5, H + T + 4.2, z), "trunkD", "Wood", hit=False)
        # 지상 쪽 감는 통: 도르래에서 온 밧줄이 감긴다
        P.put("감는 통", (5, 4.4, 4.4), (s * (W + 9), H + 4.4, -D - 14), "wood", "Wood", shape="Cylinder")
        P.put("감는 통 축", (9, .8, .8), (s * (W + 9), H + 4.4, -D - 14), "iron", "Metal", shape="Cylinder", hit=False)
        for i in range(4):
            P.put("감긴 밧줄", (.9, 4.9 + i % 2 * .1, 4.9 + i % 2 * .1), (s * (W + 9) - 1.5 + i, H + 4.4, -D - 14), "reedD", "Fabric", shape="Cylinder", hit=False)
        for t in (-1, 1):
            P.box("감는 통 다리", *sorted((s * (W + 9) + t * 2.8, s * (W + 9) + t * 3.8)), H - .6, H + 7, -D - 15.2, -D - 12.8, "trunk", "Wood")
            P.put("감는 통 손잡이", (.5, 7, .5), (s * (W + 9) + t * 4.2, H + 4.4, -D - 14), "iron", "Metal", (t * 35 + 20, 0, 0), hit=False)
        P.box("감는 통 받침", *sorted((s * (W + 4.6), s * (W + 13.4))), H - 3, H - .4, -D - 17, -D - 11, "flagD", "Slate")
    for z in (-D - 6.5, 9.4):
        P.box("틀 가로보", -W - 5.4, W + 5.4, H + T - 2.2, H + T - .1, z - 1, z + 1, "wood", "Wood")
    for i in range(9):                                                         # 앞 가로보에 드리운 천 띠
        P.box("천 띠", -15.4 + i * 3.45, -12.6 + i * 3.45, H + T - 7 - i % 3 * 1.3, H + T - 2.1, 10.5 + i % 2 * .03, 10.7 + i % 2 * .03, ("madder", "linen", "teal", "linen", "ochre", "linen", "madder", "linen", "teal")[i], "Fabric", hit=False)
    # 지상 내리는 곳
    P.box("내림돌", -W - 5, W + 5, H - 6, H, -54, -D - .5, "flag", "Slate")
    P.box("내림돌 테", -W - 5.7, W + 5.7, H - 7, H - .6, -54.8, -D - .3, "flagD", "Slate")
    for i in range(8):
        P.box("내림 널", -W + .2, W - .2, H - .4, H + .2 + i % 2 * .04, -D - .5 - (i + 1) * 2, -D - .64 - i * 2, ("wood", "woodL", "trunk")[i % 3], "WoodPlanks")
    for s in (-1, 1):
        P.box("등 기둥", s * (W + 3) - .5, s * (W + 3) + .5, H - 1, H + 10, -50.5, -49.5, "trunk", "Wood")
        P.box("등 팔", *sorted((s * (W + 3), s * (W - .6))), H + 9, H + 9.6, -50.3, -49.7, "trunkD", "Wood", hit=False)
        P.put("등불", (1.3, 1.8, 1.3), (s * W, H + 7.6, -50), "ochre", "Neon", hit=False, light=[255, 176, 96, 30, 1.4])
        P.put("등갓", (2, .4, 2), (s * W, H + 8.7, -50), "iron", "Metal", hit=False)
    # 아래 타는 곳: 넓은 디딤돌과 등
    for i, (a, b, c, d) in enumerate(((-16, -6.2, 15.8, 23), (-5.8, 4.4, 15.6, 22), (4.8, 15.6, 15.9, 23.4), (-9, 1.6, 23.2, 29), (2, 11, 23.8, 29.6))):
        P.box("디딤돌", a, b, -1.4, .34 + i * .03, c, d, ("flag", "flagL", "flagD")[i % 3], "Slate")
    for s in (-1, 1):
        P.box("등 기둥", s * 20 - .5, s * 20 + .5, -1, 11, 18.5, 19.5, "trunk", "Wood")
        P.box("등 팔", *sorted((s * 20, s * 16.4)), 10, 10.6, 18.7, 19.3, "trunkD", "Wood", hit=False)
        P.put("등불", (1.3, 1.8, 1.3), (s * 17, 8.6, 19), "ochre", "Neon", hit=False, light=[255, 176, 96, 34, 1.5])
        P.put("등갓", (2, .4, 2), (s * 17, 9.7, 19), "iron", "Metal", hit=False)
    # ---------------- 칸(함께 움직인다)
    P.model("사막 승강기/Sn3_MastLift")
    for i in range(3):
        P.box("칸 밑들보", -W + .3, W - .3, .05, .4, -12 + i * 12 - 1, -12 + i * 12 + 1, "trunkD", "Wood")
    for i in range(16):
        a = -W + i * 2
        P.box("칸 널", a + .05, a + 1.95, .38, .8 + i % 2 * .03, -D + .12 * (i % 3), D - .1 * (i % 2), ("wood", "woodL", "trunk", "woodL", "wood")[i % 5], "WoodPlanks")
    for z in (-D + .5, D - .5):
        P.box("칸 쇠테", -W - .15, W + .15, .2, .72, z - .7, z + .7, "iron", "Metal")
    for s in (-1, 1):
        x = s * (W - .9)
        for z in (-D + 1, 0, D - 1):
            P.box("칸 기둥", x - .7, x + .7, .7, 17, z - .7, z + .7, "trunk", "Wood")
            P.box("칸 감개", x - .9, x + .9, 5, 6.6, z - .9, z + .9, "reedD", "Fabric", hit=False)
            P.box("칸 기둥 쇠밑", x - 1, x + 1, .72, 1.9, z - 1, z + 1, "iron", "Metal")
        for y in (2, 5):
            P.box("칸 난간", x - .4, x + .4, y, y + .8, -D + 1.6, D - 1.6, "wood", "Wood")
        for i in range(6):                                                     # 엇살
            z = -D + 3.4 + i * 4.64
            for t in (-1, 1):
                P.put("칸 엇살", (.3 + t * .04, .4, 5.2), (x + t * .14, 3.9, z), "trunkD", "Wood", (t * 34, 0, 0), hit=False)
        P.box("칸 도리", x - .6, x + .6, 16.8, 18, -D - 1, D + 1, "wood", "Wood")
        for z in (-6, 6):                                                      # 밧줄을 꿰는 쇠고리
            for y in (2.8, 14.6):
                P.box("칸 고리", *sorted((s * (W - .3), s * (W + 2))), y, y + 1, z - 1, z + 1, "iron", "Metal", hit=False)
        P.box("칸 앞난간", *sorted((s * 7, s * (W - 1.5))), 4.8, 5.6, D - 1.4, D - .6, "wood", "Wood")               # 앞은 가운데 폭 14 만 트인다
        P.box("칸 앞난간", *sorted((s * 7, s * (W - 1.5))), 2.2, 2.8, D - 1.35, D - .65, "wood", "Wood")
        P.box("칸 앞기둥", s * 7 - .5, s * 7 + .5, .7, 6.2, D - 1.5, D - .5, "trunkD", "Wood")
        for i in range(8):                                                     # 천 지붕: 두 쪽 맞배, 줄무늬. 처마 끝에 드림
            z, c = -D - 1.2 + i * 4.05, ("madder", "linen", "ochre", "linen")[i % 4]
            P.put("칸 지붕천", (18.2, .22, 4.03), (s * 8.5, 20.4 + i % 2 * .02, z + 2.02), c, "Fabric", (0, 0, -s * 17), hit=False)
            P.box("칸 지붕 드림", *sorted((s * 17.1, s * 17.3)), 15.9 - i % 2 * .5, 17.7, z + .1, z + 3.9, c, "Fabric", hit=False)
        P.put("칸 등", (1.1, 1.5, 1.1), (s * 8, 13.8, 0), "ochre", "Neon", hit=False, light=[255, 176, 96, 34, 1.3])
        P.box("칸 등줄", s * 8 - .08, s * 8 + .08, 14.5, 20, -.08, .08, "iron", "Metal", hit=False)
    P.box("칸 마룻대", -.7, .7, 22.2, 23.4, -D - 1.6, D + 1.6, "trunk", "Wood", hit=False)
    for z in (-D + 1, 0, D - 1):
        P.box("칸 보", -W + 1.4, W - 1.4, 16.9, 17.9, z - .5, z + .5, "wood", "Wood", hit=False)
        P.box("칸 동자", -.5, .5, 17.9, 22.3, z - .5, z + .5, "trunkD", "Wood", hit=False)
        for s in (-1, 1):
            P.put("칸 까치발", (5.4, .7, .7), (s * (W - 3.4), 15.2, z), "trunkD", "Wood", (0, 0, s * -42), hit=False)
    P.group = "거리"
    P.pop()


# ================================================================ 손 표 (u, v)
HOUSES = [(inn, -58, -142, "S"), (smithy, 40, -144, "S"), (bank, -146, 0, "E"), (herb, -52, 138, "N"), (store, 26, 140, "N"), (stable, 146, -56, "S")]
ROADS = [   # (폭, [(u, v) …])
    (16, [(226, 0), (98, 0)]), (14, [(98, 0), (98, -62), (62, -102), (-72, -102), (-106, -62), (-106, 62), (-68, 102), (52, 102), (98, 62), (98, 0)]), (12, [(98, 62), (124, 104), (186, 170), (186, 392)]),
    (16, [(-106, -62), (-134, -84), (-148, -124)]),
]
PALMS = [   # (u, v, 키, 기울기, 돌림, 굵기)
    (-84, -46, 21, 5, 20, 1), (-90, -34, 16, 8, 200, .9), (-66, -68, 24, 4, 110, 1.05), (-46, -88, 18, 7, 260, .9), (36, -86, 22, 6, 60, 1), (46, -74, 27, 3, 300, 1.1), (76, -50, 19, 8, 340, .95), (80, 34, 23, 5, 30, 1), (70, 48, 17, 9, 150, .9), (28, 84, 25, 4, 220, 1.05),
    (-52, 84, 20, 7, 80, .95), (-62, 74, 26, 4, 10, 1.1), (-86, 50, 18, 8, 170, .9), (-88, 22, 24, 4, 60, 1),
    (-8, -132, 24, 4, 140, 1), (78, -132, 21, 6, 250, .95), (-14, 140, 25, 4, 170, 1.05), (-102, 128, 22, 6, 70, 1), (96, 132, 23, 5, 310, 1), (142, 44, 24, 5, 80, 1), (166, 34, 19, 8, 200, .9), (-150, 40, 23, 5, 140, 1), (-150, -44, 20, 7, 320, .95), (206, 60, 22, 5, 20, 1), (214, 230, 21, 6, 260, .95),
]
STUFF = [   # Z_ 틀: (틀, u, v, 앞, 크기, 돌림)
    *(("Z_Lantern_Post", u, v, f, 1, 0) for u, v, f in ((206, 13, "N"), (160, 13, "N"), (114, 13, "N"), (88, -84, "W"), (-6, -114, "N"), (-92, -92, "E"), (-120, -28, "E"), (-120, 30, "E"), (-88, 94, "E"), (-12, 114, "N"), (84, 92, "W"), (56, 152, "E"), (164, 172, "E"), (198, 250, "W"), (172, 330, "E"))),
    ("Z_Jar_Big", 84, -26, "W", 1, 0), ("Z_Bush", 72, 66, "N", 1.1, 0), ("Z_Bush", -78, -62, "N", 1.2, 60), ("Z_Bush", -30, 92, "N", 1, 130), ("Z_Bush", 58, -58, "N", 1, 200), ("Z_Bush", 130, 60, "N", 1.2, 0), ("Z_Bush", -128, 60, "N", 1.1, 90), ("Z_Waystone", 214, -22, "E", 1.1, 0),
]
VIEWS = [   # (이름, 선 자리 u v, 볼 자리 u v, 볼 높이, 사람)
    ("마을1_어귀", 220, 0, 0, 0, 34, 1), ("마을1_못가", 92, 70, -60, -60, 34, 1), ("마을1_여관 쪽", -20, -90, -60, -140, 24, 1), ("마을1_대장간 쪽", 60, -88, 36, -140, 24, 1), ("마을1_금고", -92, 10, -146, 0, 24, 1), ("마을1_약방", -40, 92, -52, 134, 22, 1), ("마을1_잡화점", 40, 90, 26, 134, 22, 1), ("마을1_마구간", 150, 10, 146, -56, 18, 1),
    ("마을1_승강기 앞", -110, -70, -150, -160, 44, 1), ("마을1_승강기 밑", -140, -112, -148, -160, 60, 1), ("마을1_북벽", 0, 80, -9, -170, 60, 1), ("마을1_남벽", 0, -90, -10, 180, 60, 1), ("마을1_남쪽 길", 190, 60, 192, 300, 60, 1),
]


def build(P, L, STONES):
    bad = []
    P.zone = "마을"
    put = lambda u, v, f=0, dy=0.0: P.push(CX + u, L.at(CX + u, CZ + v) + dy, CZ + v, YAW.get(f, f))  # noqa: E731
    for fn, u, v, f in HOUSES:
        P.group = fn.__doc__.split(" ")[0]
        put(u, v, f)
        fn(P)
        MARKS[fn](P)
        P.pop()
    P.group = "못"
    for i, (a, b, c, d) in enumerate(POND):
        P.box("못 물", CX + a - 5, CX + b + 5, WATER - .5, WATER - i * .015, CZ + c - 5, CZ + d + 5, "water", "Glass", t=.32, hit=False)
    for i, (u, v, w, h, d, t) in enumerate(((-78, -40, 9, 3.2, 7, 14), (-62, -62, 7, 2.4, 8, -20), (-72, -52, 5, 4.4, 5, 30), (56, -56, 8, 3, 6, 10), (48, -62, 5, 2.2, 6, -30), (72, 28, 7, 3.4, 8, 24), (60, 40, 6, 2.2, 5, 0), (24, 78, 9, 2.8, 6, -12), (-48, 68, 7, 3.6, 7, 40), (-58, 58, 6, 2.4, 8, 12), (-78, 44, 6, 3, 6, -26))):
        P.put("물가 바위", (w, h + 3, d), (CX + u, GY - 1.4 + h / 2, CZ + v), ("mesa", "cy3", "mesaL")[i % 3], "Sandstone", (0, t, 0))
    for i, (u, v) in enumerate(((-58, -44), (-62, 30), (-52, 46), (40, -52), (54, -36), (56, 14), (-30, -70), (20, -68), (-34, 62), (8, 66), (44, 46), (34, 50))):   # 갈대
        for j, (a, b, h) in enumerate(((0, 0, 5.4), (.9, .5, 4.4), (-.8, .4, 4.8), (.2, -1, 3.8), (-.4, 1.2, 5.0))):
            P.put("갈대", (.35, h, .35), (CX + u + a, WATER + h / 2 - 1.4, CZ + v + b), ("palm", "palmL", "hay")[(i + j) % 3], "Fabric", (j * 3 - 6, i * 40, 5 - j * 2), hit=False)
    for u, v, w, d in ((-20, -96, 14, 26), (78, 8, 22, 12)):                      # 물가로 내민 널마루
        P.box("물가 마루", CX + u - w / 2, CX + u + w / 2, GY - .3, GY + .5, CZ + v - d / 2 + (18 if d > w else 0), CZ + v + d / 2 + (18 if d > w else 0), "woodL", "WoodPlanks") if d > w else P.box("물가 마루", CX + u - w / 2 - 14, CX + u + w / 2 - 6, GY - .3, GY + .5, CZ + v - d / 2, CZ + v + d / 2, "woodL", "WoodPlanks")
    P.group = "야자"
    for u, v, h, lean, turn, big in PALMS:
        put(u, v)
        palm(P, h, lean, turn, big)
        P.pop()
    P.group = "거리"
    for n, u, v, f, s, t in STUFF:
        put(u, v, YAW[f] + t)
        jars(P, (n, 0, 0, 0, s))
        P.pop()
    lift(P, L)
    P.group, i = "길", 0
    for w, pts in ROADS:
        for (a, b), (c, d) in zip(pts, pts[1:]):
            n, yaw = math.hypot(c - a, d - b), math.degrees(math.atan2(c - a, d - b))
            q = 3.6
            while q < n - 2:
                for l, r, ln in STONES[i % len(STONES)]:
                    m, t, e = (l + r) / 2 * w / 16, q + (ln - 5) * .6, (r - l) * w / 16
                    X, Z = CX + a + (c - a) * t / n + (d - b) / n * m, CZ + b + (d - b) * t / n - (c - a) / n * m
                    P.put("길돌", (e, 1.2, ln), (X, L.at(X, Z) - .6 + .14 + .05 * (i % 3), Z), ("flag", "flagD", "flagL", "flag")[(i + int(l)) % 4], "Slate", (0, yaw + (i * 7 % 9 - 4) * 1.3, 0))
                q += 7.4
                i += 1
    walks = [[(CX + a, CZ + b, L.at(CX + a, CZ + b)) for a, b in pts] for _, pts in ROADS]
    return bad, walks
