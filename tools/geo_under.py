# -*- coding: utf-8 -*-
"""
geo_under.py — 지열지대 지하(2026-12-23). 방 여섯 · 굴 셋 · 수직굴 셋. 전부 손 표. 설계: 회사/지열지대_리뉴얼_기획.md 6·8절.

  신전 뜰 계단(A) · 채석장 광차 굴(B) → 가 식은 대장간(8) → 사슬 수직굴 → 나 용암 배수로(-84) → 다 숨 쉬는 관 → 마 거인의 묘(-150)
  → 바 심연 앞마당(-196) → 상승기류를 타고 봉인의 섬(74). 샛길: 다 → 라 맹수 우리 → 투기장 승강기(C)
땅(-28 위) 속은 VOIDS 로 파고, 바다(-28~-3.5) 아래 방은 벽·바닥·천장을 상자로 짓는다. 수직굴의 바닷물은 Studio 에서 한 번 비운다(studio_run.py run tools/geo_dry.luau).
물건의 생김새는 블렌더 틀 U_…(models/kalodor_under.py), 여기는 자리. 등은 light() 로 적어 두고 맨 끝에 hang_lights() 가 벽면을 재어 붙인다
기믹 꼬리표: Forge · EmberSource · Valve · Lava(+SteamJet) · Updraft · DoorLever/OwnDoor · SnowMastLift · MineCart (GeoService · GeoView)
"""
import math
import sys

import numpy as np

import geo_giants
import geo_lib as K
import geo_pilot as Z0
import geo_props as O

NAME = "지하"
SKIP, DRESS = [], []

# ---------------------------------------------------------------- 길과 파낸 자리
PATH_A = [(-808, -3304, 78), (-714, -3304, 31), (-706, -3304, 31), (-706, -3296, 31), (-706, -3250, 8), (-706, -3240, 8), (-764, -3240, 8)]
RAIL_B = [(-1240, -3574, 78), (-1240, -3556, 78), (-1240, -3350, 22), (-1240, -3200, 8), (-1046, -3200, 8)]
FORGE = (-1040, -760, -3290, -3090, 8, 52)
DUCT = (-1040, -740, -3020, -2800, -84, -40)
CAGE = (-1360, -1240, -2420, -2300, -84, -52)
TOMB = (-1440, -1200, -2720, -2520, -150, -64)
GATE = (-1430, -1210, -2980, -2760, -196, -112)


def carve(pts, w, h, chunk=12, sky=None):
    """길을 따라 토막마다 파낼 상자. sky: 이 거리까지는 하늘이 보이게 위까지 판다"""
    out, run = [], 0.0
    for (ax, az, ah), (bx, bz, bh) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        n = max(1, round(L / chunk)) if ah != bh else 1
        for i in range(n):
            a, b = L * i / n - (w / 2 if i == 0 else 0), L * (i + 1) / n + (w / 2 if i == n - 1 else 0)
            if run == 0 and i == 0:
                a = 0
            y0, y1 = sorted((ah + (bh - ah) * i / n, ah + (bh - ah) * (i + 1) / n))
            xs, zs = sorted((ax + ux * a, ax + ux * b)), sorted((az + uz * a, az + uz * b))
            xs, zs = (xs if uz == 0 else [ax - w / 2, ax + w / 2]), (zs if ux == 0 else [az - w / 2, az + w / 2])
            out.append((*xs, *zs, y0 - 1.6, 140 if sky and run + L * (i + 1) / n <= sky else y1 + h))
        run += L
    return out


TUNNEL_A = carve(PATH_A, 18, 19, sky=40)
TUNNEL_B = carve(RAIL_B[1:], 14, 15)
VOIDS = [FORGE] + TUNNEL_A + TUNNEL_B + [
    (-912, -888, -3092, -3078, 8, 30), (-924, -876, -3080, -3032, -40, 36),                # 문 1 목 · 사슬 수직굴
    (-1297.4, -1272.6, -2387.4, -2362.6, -40, 20), (-1332, -1308, -2882, -2858, -40, 90),   # 투기장 승강기 · 상승기류 굴
]

WALKS = [
    ("A 신전 뜰 계단", [(-826, -3304, 78), (-808, -3304, 78), (-714, -3304, 31), (-706, -3304, 31), (-706, -3296, 31), (-706, -3250, 8), (-706, -3240, 8), (-762, -3240, 8), (-800, -3236, 8), (-880, -3190, 8), (-900, -3130, 8), (-900, -3072, 8)]),
    ("비상 계단", [(-917, -3070, 8), (-917, -3037, -2), (-883, -3037, -13.7), (-883, -3073, -25.4), (-917, -3073, -37.1), (-917, -3037, -48.8), (-883, -3037, -60.5), (-883, -3073, -72.2), (-917, -3073, -84), (-917, -3037, -84), (-900, -3037, -84), (-900, -3002, -84)]),
    ("배수로 골 사이", [(-900, -3010, -84), (-880, -3002, -84)]), ("배수로 싸움터", [(-930, -2886, -84), (-820, -2886, -84)]), ("배수로 끝", [(-900, -2816, -84), (-1010, -2816, -84), (-1036, -2812, -84)]),
    ("관", [(-1036, -2812, -84), (-1120, -2812, -84), (-1120, -2630, -84), (-1196, -2630, -84)]), ("우리 가는 길", [(-1180, -2630, -84), (-1180, -2400, -84), (-1262, -2400, -84)]),
    ("묘 내려가는 벽 계단", [(-1204, -2632, -84), (-1208, -2644, -84), (-1208, -2712, -113), (-1221, -2712, -113), (-1296, -2712, -150), (-1320, -2712, -150), (-1320, -2728, -150), (-1320, -2822, -196), (-1320, -2850, -196)]),
]
MOBS = [
    ("식은 대장간", -900, -3172, "SlimeClinker,SlimeFire,SlimeAshen,SlimeClinker", 180, 8), ("배수로", -870, -2886, "SlimeFire,SlimeFire,SlimeClinker", 0, -84),
    ("맹수 우리", -1310, -2335, "KingLava", 90, -84), ("거인의 묘", -1330, -2655, "SlimeMourner,SlimeAshen,SlimeAshen,SlimeMourner", 180, -150),
]
MARKERS = [("지하 식은 대장간", -775, -3240, 14, 8), ("지하 배수로", -900, -3012, 15, -84), ("지하 거인의 묘", -1290, -2690, 16, -150), ("심연 앞마당", -1320, -2826, 17, -196)]
VIEWS = [
    ("뜰_입구", -818, -3304, 78, -760, -3304, 78, 1), ("계단_내려감", -782, -3304, 65, -706, -3304, 34, 0), ("대장간_들어섬", -772, -3240, 8, -900, -3190, 26, 1), ("대장간_화로", -900, -3150, 8, -905, -3280, 24, 1),
    ("대장간_모루", -940, -3180, 8, -1012, -3128, 20, 1), ("대장간_서쪽에서", -1020, -3200, 8, -860, -3200, 24, 1), ("수직굴_위", -884, -3066, 8, -912, -3034, -16, 0), ("수직굴_계단", -917, -3040, -44, -886, -3060, -66, 0),
    ("배수로_들어섬", -900, -3012, -84, -900, -2900, -76, 1), ("배수로_싸움터", -830, -2886, -84, -1000, -2880, -70, 1), ("배수로_끝", -960, -2812, -84, -860, -2860, -72, 1), ("관_첫굽이", -1060, -2812, -84, -1120, -2812, -76, 1),
    ("관_긴복도", -1120, -2796, -84, -1120, -2640, -74, 1), ("우리", -1246, -2400, -84, -1310, -2350, -74, 1), ("우리_승강기", -1320, -2334, -84, -1285, -2375, -70, 1), ("묘_발코니", -1221, -2630, -83, -1330, -2590, -140, 0),
    ("묘_바닥", -1262, -2690, -150, -1370, -2580, -132, 1), ("묘_거인_앞", -1350, -2640, -150, -1330, -2560, -134, 1), ("묘_문", -1296, -2690, -150, -1322, -2720, -136, 1), ("앞마당_내려다봄", -1320, -2790, -181, -1320, -2980, -164, 1),
    ("앞마당", -1320, -2836, -196, -1320, -2980, -164, 1), ("심연문_앞", -1290, -2930, -196, -1325, -2980, -170, 1), ("앞마당_뒤돌아", -1340, -2960, -196, -1320, -2800, -170, 1), ("광차굴", -1240, -3330, 21, -1240, -3230, 16, 0),
]


class Floor:
    """지하 바닥 높이: 방 상자 안이면 그 바닥"""

    def __init__(self, *rooms):
        self.r = rooms

    def at(self, x, z, default=None):
        for x0, x1, z0, z1, y, *_ in self.r:
            if x0 - 9 <= x <= x1 + 9 and z0 - 9 <= z <= z1 + 9:
                return y
        return self.r[0][4]

    def add(self, *_):
        pass


def shell(P, room, doors, th=8, floor=True, c="basalt", over=0):
    """바다 밑 방의 껍데기. doors: (쪽 n·s·w·e, 시작, 끝, 아래, 위)"""
    x0, x1, z0, z1, y0, y1 = room
    P.group = "껍데기"
    if floor:
        P.box("바닥", x0 - th, x1 + th, y0 - 8, y0, z0 - th, z1 + th, c)
    if over is not None:
        P.box("천장", x0 - th, x1 + th, y1, y1 + 7, z0 - th, z1 + th, "basalt")
    for side in "nswe":
        a, b = (x0 - th, x1 + th) if side in "ns" else (z0, z1)
        at = {"n": z0 - th / 2, "s": z1 + th / 2, "w": x0 - th / 2, "e": x1 + th / 2}[side]

        def bx(p, q, lo, hi):
            if q - p > .1 and hi - lo > .1:
                v = (p, q, lo, hi, at - th / 2, at + th / 2) if side in "ns" else (at - th / 2, at + th / 2, lo, hi, p, q)
                P.box("벽", *v, c)
        for s, p, q, lo, hi in sorted((d for d in doors if d[0] == side), key=lambda d: d[1]):
            bx(a, p, y0, y1)
            bx(p, q, y0, lo)
            bx(p, q, hi, y1)
            a = q
        bx(a, b, y0, y1)


def rock(P, F, rows, top, dmax=7):
    """기둥 벽: (축, 자리, 바깥, 시작, 끝, 본보기)"""
    for n, (ax, at, out, a, b, seq) in enumerate(rows):
        Z0.wall(P, F, "지하%d" % n, ax, at, out, a, b, top, dmax, seq)


# 벽돌 벽 본보기: (폭, [(시작, 끝, 아래, 위(높이 비), 나온 깊이, 색, 재질)])
B, Bd, Bl = ("brick", "Brick"), ("brickD", "Brick"), ("brickL", "Brick")
BRICK = {
    "P": (22, [(0, 22, 0, 1, .6, *Bd), (3, 12, 0, 1, 3.4, *B), (2, 13, 0, .1, 4.4, "stoneD", "Slate"), (1.6, 13.4, .82, .9, 4.6, "stone", "Slate"), (4.6, 10.4, .3, .34, 3.8, "bronzeD", "Metal"), (13.6, 21, .52, .56, 1.4, *Bl), (14.4, 20, .12, .2, 1.8, *B)]),
    "N": (28, [(0, 28, 0, 1, .4, *Bd), (0, 5, 0, .72, 2.2, *B), (22, 28, 0, .78, 2.6, *B), (4, 23.4, .66, .76, 3, *Bl), (6.4, 20.6, .0, .06, 3.4, "stoneD", "Slate"), (8, 13, .06, .3, 1.6, "char", "Basalt"), (14.4, 19, .06, .22, 2, "charL", "Basalt"), (2, 9, .86, .92, 1.6, *B)]),
    "C": (18, [(0, 18, 0, 1, .5, *Bd), (0, 7.4, 0, .44, 2, *Bl), (6.8, 12.6, 0, .58, 3, *B), (12, 18, 0, .36, 1.8, *B), (2, 6, .56, .62, 1.4, *B), (9, 16.4, .72, .78, 1.7, *Bl)]),
    "I": (20, [(0, 20, 0, 1, .4, "charL", "Metal"), (1, 4, 0, 1, 2, "iron", "Metal"), (15, 18.4, 0, 1, 2.4, "iron", "Metal"), (4.4, 14.6, .08, .4, 1.2, "char", "Metal"), (4.8, 14.2, .5, .9, 1, "charL", "Metal"), (0, 20, .43, .47, 2.8, "bronzeD", "Metal")]),
}


def brick(P, rows, y0, y1):
    """(축, 자리, 바깥, 시작, 끝, 본보기 순서). 끝은 남는 만큼 늘여 맞춘다"""
    for ax, at, out, a, b, seq in rows:
        names = seq.split()
        k, sg, u = abs(b - a) / sum(BRICK[n[0]][0] for n in names), 1 if b > a else -1, 0.0
        for i, n in enumerate(names):
            W, t = BRICK[n[0]]
            for u0, u1, h0, h1, d, c, m in t:
                if "m" in n:
                    u0, u1 = W - u1, W - u0
                p, q = sorted((a + sg * (u + u0) * k, a + sg * (u + u1) * k))
                g = .03 * (len(P.rows) % 7)
                d0, d1 = sorted((at - out * .5, at + out * (d + g)))
                h = (y0 + (y1 - y0) * h0 - (.4 if h0 == 0 else 0), y0 + (y1 - y0) * h1 - (g if h1 < 1 else 0))
                P.box("벽돌", *((p, q, *h, d0, d1) if ax == "x" else (d0, d1, *h, p, q)), c, m)
            u += W


def stair(P, pts, w, c="stoneD", mat="Slate", deep=3, edge=None):
    """계단: 단마다 폭·색이 조금씩 다른 디딤돌, 옆에 받침 턱"""
    tone, i = (c, "stone", c, "basaltL", c), 0
    for (ax, az, ah), (bx, bz, bh) in zip(pts, pts[1:]):
        L, yaw = math.hypot(bx - ax, bz - az), math.degrees(math.atan2(bx - ax, bz - az))
        n = max(1, math.ceil(abs(bh - ah)))
        P.push(ax, 0, az, yaw)
        for s in range(n):
            y, d = ah + (bh - ah) * (s + (0 if bh < ah else 1)) / n if n > 1 else ah, L / n
            j = (0, .5, .2, .7, .1)[i % 5]
            P.box("디딤", -w / 2 + j * .4, w / 2 - (.7 - j) * .4, y - deep, y, d * s - .25, d * (s + 1) + .25, tone[i % 5], mat)
            if edge and s % 3 == 0:
                for a in (-1, 1):
                    P.box("턱", *sorted((a * (w / 2 - .2), a * (w / 2 + 1.1))), y - deep - 1, y + edge, d * s - .1, min(L, d * (s + 3)) + .1, "basaltM")
            i += 1
        P.pop()


def unit(P, name, x=0, y=0, z=0, yaw=0, s=1):
    """블렌더 틀 U_이름 하나와 안 보이는 부딪힘 상자(geo_props.HIT)"""
    O.street(P, "U_" + name, x, y, z, yaw, s)


def block(P, *v, **kw):
    """안 보이는 막이(틀이 겉모습)"""
    P.box("막이", *v, "stone", "SmoothPlastic", t=1.0, **kw)


PITCH = {"Heavy": 1.44, "Light": 1.15}                                                          # 고리 한 칸(kalodor_under.pitch)


def chain(P, x, y, z, ln, s=1, yaw=0, kind="Heavy", end=None, floor=False):
    """쇠사슬: 천장 y 에 박힌 고리판에서 아래로 ln. 고리는 짝수로 이어 틀끼리 맞물린다. end = 끝에 달 틀, floor = 바닥 고리판에 팽팽히. 끝 자리 높이를 돌려준다"""
    p = PITCH[kind]
    top = 1.5 * p + .5                                                                           # 고리판 두께까지
    n = max(2, 2 * round((ln / s - top * (2 if floor else 1)) / p / 2))
    if floor:
        s = ln / (n * p + 2 * top)
    s = round(s, 3)
    P.push(x, y, z, yaw)
    P.kit("U_Chain_Mount_" + kind, 0, -top * s, 0, 0, s)
    q = -top * s
    for c in (12, 6, 2):
        while n >= c:
            P.kit("U_Chain_%s_%d" % (kind, c), 0, q, 0, 0, s)
            q, n = q - c * p * s, n - c
    if floor or end:
        P.kit("U_Chain_Floor" if floor else "U_" + end, 0, q, 0, 0, s)
    P.pop()
    return y + q


FACE = {"n": (0, -1, 180), "s": (0, 1, 0), "w": (-1, 0, -90), "e": (1, 0, 90)}                    # 벽이 있는 쪽과 그때 틀의 돌림(등 = +z)
LIGHTS = []


def light(P, kind, x, y, z, side, s=1.5, power=1.8, rng=36):
    """벽등 자리 적기: (x, y, z) 에서 side 쪽 벽. 벽을 다 지은 뒤 hang_lights 가 붙인다"""
    LIGHTS.append((P.group, kind, x, y, z, side, s, power, rng))


def solids(P):
    r = [v for v in P.rows if v[8] and v[7] < 1]
    cf = np.array([v[6] for v in r])
    return cf[:, :3], cf[:, 3:].reshape(-1, 3, 3), np.array([v[5] for v in r]) / 2


def reach(box, at, d):
    """at 에서 d 쪽으로 처음 닿는 겉면까지(돌린 상자 포함)"""
    c, M, e = box
    o, v = np.einsum("nji,nj->ni", M, np.array(at, float) - c), np.einsum("nji,j->ni", M, np.array(d, float))
    v = np.where(np.abs(v) < 1e-9, 1e-9, v)
    a, b = (-e - o) / v, (e - o) / v
    t0, t1 = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
    t = t0[(t1 > np.maximum(t0, 0)) & (t0 > 0)]
    return float(t.min()) if len(t) else 1e9


def hang_lights(P):
    """벽등을 벽면에 붙인다: 벽판이 덮는 다섯 자리가 한 평면(차이 .12 안)인 곳을 적은 자리에서 가까운 차례로 찾는다. 못 찾으면 멈춘다"""
    box = solids(P)
    for group, kind, x, y, z, side, s, power, rng in LIGHTS:
        dx, dz, yaw = FACE[side]
        w, h = (.72, 1.6) if kind == "Sconce_Fire" else (.56, 1.3)
        for off, up in sorted(((a * .4, b * .5) for a in range(-9, 10) for b in range(-4, 7)), key=lambda v: abs(v[0]) + abs(v[1])):
            px, pz = x + off * abs(dz), z + off * abs(dx)
            d = [reach(box, (px + u * s * abs(dz), y + up + v * s, pz + u * s * abs(dx)), (dx, 0, dz)) for u, v in ((0, 0), (-w, -h * .6), (w, -h * .6), (-w, h * .6), (w, h * .6), (0, h), (0, -h))]
            if max(d) - min(d) < .12 and max(d) < 14 and reach(box, (px + dx * (d[0] - 2.2 * s), y + up - s, pz + dz * (d[0] - 2.2 * s)), (0, -1, 0)) > 6.2:
                break
        else:
            raise SystemExit("벽등이 붙을 평평한 벽이 없다: %s (%.0f, %.0f, %.0f) %s" % (group, x, y, z, side))
        P.group = group
        q = max(d)
        P.kit("U_" + kind, px + dx * q, y + up, pz + dz * q, yaw, s)
        r = q - (2.1 if kind == "Sconce_Fire" else 1.5) * s
        P.put("벽등빛", (.6, .6, .6), (px + dx * r, y + up + 1.9 * s, pz + dz * r), "lavaH", "Neon", t=1.0, hit=False, light=[255, 142, 66, rng, power], **(dict(fire=[2.4 * s / 1.5, 4]) if kind == "Sconce_Fire" else {}))
    LIGHTS.clear()


def floor_at(P, x, y, z):
    """(x, z) 에서 y 아래 첫 바닥"""
    return y - reach(solids(P), (x, y, z), (0, -1, 0))


def glow(P, x, y, z, rng=40, b=1.6, c=(255, 116, 44)):
    P.put("빛", (1, 1, 1), (x, y, z), "lava", "Neon", t=1, hit=False, light=[*c, rng, b])


def brazier(P, x, y, z, s=1.15):
    unit(P, "Brazier", x, y, z, x % 60, s)
    P.put("화로빛", (1, 1, 1), (x, y + 4.6 * s, z), "lavaH", "Neon", t=1.0, hit=False, light=[255, 142, 66, 40, 1.8], fire=[3.4, 6])


def lever(P, door, x, y, z, yaw, text, **attr):
    unit(P, "Lever", x, y, z, yaw)
    P.push(x, y, z, yaw)
    P.put("손잡이", (1.2, 1.2, 1.2), (0, 5.4, -1.8), "lavaH", "Neon", (0, 20, 0), t=1.0, hit=False, tags=["DoorLever"], attr=dict(DoorId=door, Text=text, **attr), light=[255, 170, 96, 12, .8])
    P.pop()


def door(P, name, x, y, z, w, h, c="iron", rise=None):
    """사람마다 열리는 문(x 축을 막는다)"""
    P.model(name, ["OwnDoor"], DoorId=name, Rise=rise or h - 1.5)
    P.box("문판", x - w / 2, x + w / 2, y, y + h, z - .8, z + .8, c, "Metal")                     # 움직이는 문이라 틀(kit) 대신 부품으로: 널·띠·리벳·고리
    n = round(w / 3.4)
    for i in range(n):
        a, b = x - w / 2 + w * i / n, x - w / 2 + w * (i + 1) / n
        P.box("문널", a + .1, b - .1, y + .1 + .2 * (i % 2), y + h - .1, z - 1.2 - .08 * (i % 3), z + 1.2 + .08 * (i % 3), ("charL", c, "iron")[i % 3], "CorrodedMetal")
    for k in (.09, .37, .65, .93):
        P.box("문띠", x - w / 2 + .1, x + w / 2 - .1, y + h * k - .8, y + h * k + .8, z - 1.65, z + 1.65, "bronzeD", "Metal")
        for i in range(n * 2):
            for a in (-1, 1):
                P.put("문못", (.7, .7, .7), (x - w / 2 + w * (i + .5) / n / 2, y + h * k, z + a * 1.6), "bronze", "Metal", hit=False, shape="Ball")
    for a in (-1, 1):
        P.put("문 고리판", (.5, 3.4, 3.4), (x, y + h * .51, z + a * 1.5), "bronzeD", "Metal", (0, 90, 0), shape="Cylinder", hit=False)
        P.put("문 고리판", (.7, 2.3, 2.3), (x, y + h * .51, z + a * 1.55), "charL", "Metal", (0, 90, 0), shape="Cylinder", hit=False)


# ================================================================ 입구
def entrance(P):
    P.group = "신전 뜰 입구"
    # 하늘이 보이는 도막의 난간과 무너진 문간
    for x0, x1, h in ((-810, -797, 3.4), (-796.6, -786, 2.2), (-785, -772, 3.8), (-771, -765, 5)):
        for a in (-1, 1):
            z = -3304 + a * 10.4
            P.box("난간", x0, x1, 76, 78 + h * (1 if a > 0 else .8), z - 1.5, z + 1.5, "stoneD", "Slate")
            P.box("난간머리", x0 - .3, x1 + .3, 78 + h * (1 if a > 0 else .8), 79 + h * (1 if a > 0 else .8), z - 1.9, z + 1.9, "stone", "Slate")
    for x, z, h, w in ((-812, -3291.5, 17, 5), (-812, -3316.5, 13, 5), (-766, -3292, 15, 6), (-766, -3316, 15, 6)):
        P.box("문기둥", x - w / 2, x + w / 2, 76, 78 + h, z - w / 2, z + w / 2, "col2")
        P.box("문기둥받침", x - w / 2 - .8, x + w / 2 + .8, 76, 80.4, z - w / 2 - .8, z + w / 2 + .8, "stoneD", "Slate")
        P.box("문기둥머리", x - w / 2 - .7, x + w / 2 + .7, 78 + h, 80 + h, z - w / 2 - .7, z + w / 2 + .7, "stone", "Slate")
    P.box("문들보", -769.5, -762.5, 94.9, 100, -3321, -3287, "stone", "Slate")
    P.box("문들보", -768.6, -763.2, 99.9, 104, -3316, -3294, "stoneD", "Slate")
    P.kit("U_Gate_Sign", -769.55, 97.4, -3304, 90, 1.25)                                          # 들보의 불꽃 표와 양옆에 매단 등(2026-12-24, 옛 주황 발광판 대신)
    for z in (-3310.4, -3297.6):
        P.kit("U_Lantern", -766, 94.6, z, 0, 1.3)
        P.put("등빛", (1, 1, 1), (-766, 91.6, z), "glass", "Neon", t=1.0, hit=False, light=[255, 170, 96, 24, 1.1])
    P.put("떨어진 들보", (17, 4, 4.6), (-822, 79.4, -3324), "stoneD", "Slate", (4, 24, 8))
    for x0, x1, z0, z1, h, c in ((-762, -742, -3326, -3311, 9, "col1"), (-760, -738, -3300, -3284, 7, "col0"), (-764, -748, -3313, -3297, 5.4, "col2"), (-744, -726, -3314, -3296, 4, "basaltM"), (-756, -745, -3330, -3318, 13, "col3")):
        P.box("입구 바위", x0, x1, 74, 78 + h, z0, z1, c)
        P.box("재", x0 + .8, x1 - .8, 78 + h, 78.6 + h, z0 + .8, z1 - .8, "cap", "Sand")
    stair(P, PATH_A[:2], 16)
    P.box("층계참", -715, -697, 28, 31.1, -3313, -3295.6, "stone", "Slate")
    stair(P, [(-706, -3296, 31), (-706, -3250, 8)], 16)
    P.box("굴바닥", -715, -697, 5, 8.1, -3250, -3231, "stoneD", "Slate")
    P.box("굴바닥", -765, -714, 5, 8.16, -3249, -3231, "stone", "Slate")
    # 굴 갈비(토막마다 벽돌 기둥과 보), 등
    for x, y in ((-757, 53), (-744.5, 47), (-732, 40.6), (-719.5, 34.4)):
        for a in (-1, 1):
            P.box("갈비", x - 1.6, x + 1.6, y - 4, y + 15.6, -3304 + a * 8.8 - .9, -3304 + a * 8.8 + .9, "brick", "Brick")
        P.box("갈비보", x - 1.8, x + 1.8, y + 14.6, y + 17.6, -3313.4, -3294.6, "brickD", "Brick")
    for z, y in ((-3286, 26), (-3270, 18), (-3252, 9)):
        for a in (-1, 1):
            P.box("갈비", -706 + a * 8.8 - .9, -706 + a * 8.8 + .9, y - 4, y + 16.4, z - 1.6, z + 1.6, "brick", "Brick")
        P.box("갈비보", -715.4, -696.6, y + 15.4, y + 18.4, z - 1.8, z + 1.8, "brickD", "Brick")
    for x, y, z, side in ((-748, 59.5, -3304, "n"), (-722, 46.5, -3304, "s"), (-706, 35, -3279, "e"), (-706, 23.5, -3261, "w"), (-734, 18, -3240, "s"), (-752, 18, -3240, "n")):
        light(P, "Sconce_Fire", x, y, z, side, 1.3, 1.8, 34)


def cart(P, name, x, y, z, yaw, pts):
    """광차 하나(설원 광차와 같은 크기·모양). 레일 윗면 y"""
    P.model(name, ["MineCart"], **{"P%d" % (i + 1): [a, c + .6, b] for i, (a, b, c) in enumerate(pts)})
    unit(P, "Mine_Cart", x, y + 1.72, z, yaw)                                                     # 바퀴 밑이 레일 윗면(y + .6)에 닿는다
    P.push(x, y + 1.72, z, yaw)
    P.box("바닥", -2.2, 2.2, -.1, .1, -2.4, 2.4, "woodD", "WoodPlanks", t=1.0, hit=False, prompt=["타기", "광차"])
    P.pop()


def mine(P):
    P.group = "광차 굴"
    n = 0
    for (ax, az, ah), (bx, bz, bh) in zip(RAIL_B[1:], RAIL_B[2:]):                            # 입구 앞 첫 도막은 geo_kiln 이 깔았다
        L, yaw = math.hypot(bx - ax, bz - az), math.degrees(math.atan2(bx - ax, bz - az))
        S, tilt = math.hypot(L, bh - ah), math.degrees(math.atan2(ah - bh, L))
        P.push((ax + bx) / 2, (ah + bh) / 2, (az + bz) / 2, yaw)
        for a in (-1, 1):
            P.put("레일", (.4, .5, S + .3), (a * 2, .35, 0), "iron", "Metal", (tilt, 0, 0))
        P.put("자갈", (8.6, 1.6, S + 1), (0, -.75, 0), "ashD", "Basalt", (tilt, 0, 0))
        q = -L / 2 + 2
        while q < L / 2:
            P.put("침목", (6.4, .5, 1.2), (0, -q / L * (ah - bh) + .05, q), ("woodD", "wood", "woodD")[n % 3], "WoodPlanks", (tilt, (2, -3, 0, 4)[n % 4], 0), hit=False)
            q += (5.4, 6.2, 5.8, 6.6)[n % 4]
            n += 1
        P.pop()
    # 나무 받침틀: (x, z, 바닥, 가로 방향)
    for i, (x, z, y, ax) in enumerate(((-1240, -3530, 71, "x"), (-1240, -3502, 63.4, "x"), (-1240, -3470, 54.7, "x"), (-1240, -3438, 46, "x"), (-1240, -3404, 36.8, "x"), (-1240, -3370, 27.6, "x"), (-1240, -3338, 21, "x"), (-1240, -3300, 17.4, "x"), (-1240, -3262, 13.9, "x"), (-1240, -3222, 10.2, "x"), (-1206, -3200, 8, "z"), (-1168, -3200, 8, "z"), (-1128, -3200, 8, "z"), (-1090, -3200, 8, "z"), (-1056, -3200, 8, "z"))):
        P.push(x, y, z, 0 if ax == "x" else 90)
        for a in (-1, 1):
            P.put("동발", (1.5, 15, 1.5), (a * 6.1, 5.6, 0), "wood", "WoodPlanks", (0, i * 7 % 12 - 6, a * 1.6))
        P.put("동발보", (14.4, 1.7, 1.8), (0, 12.6, 0), "woodD", "WoodPlanks", (0, 0, (1.4, -2, .6)[i % 3]))
        if i % 3 == 1:
            P.kit("U_Lantern", 4.4, 11.84 + 4.4 * math.tan(math.radians((1.4, -2, .6)[i % 3])), 0, 0, 1.1)
            P.put("등빛", (.5, .5, .5), (4.4, 9.4, 0), "lavaH", "Neon", t=1.0, hit=False, light=[255, 150, 78, 32, 1.6])
        P.pop()
    for x, z, y, s in ((-1234.6, -3486, 58, 2.6), (-1245.4, -3422, 41, 3), (-1234.8, -3320, 19.6, 2.8), (-1245, -3244, 12, 3.2), (-1186, -3194.8, 8, 2.6), (-1110, -3205, 8, 3)):
        P.put("굴 돌", (s, s * .8, s * 1.2), (x, y + s * .2, z), "col2", "Basalt", (8, x % 40, 6))
    cart(P, "광차_내려감", -1240, 78, -3574, 0, RAIL_B)
    cart(P, "광차_올라감", -1048, 8, -3200, 90, [(-1046, -3200, 8)] + RAIL_B[-2:0:-1] + [RAIL_B[0]])


# ================================================================ 가 식은 대장간
def hearth(P, x, z, tag=None):
    """거인 화로(남쪽을 본다): 벽돌 몸, 네모 아궁이, 굴뚝, 앞 턱"""
    P.push(x, 8, z)
    P.box("화로몸", -19, 19, -.5, 5, -17, 6, "stoneD", "Slate")
    for a in (-1, 1):
        P.box("화로몸", *sorted((a * 9, a * 19.4)), 4.8, 27, -17, 5, "brick", "Brick")
        P.box("화로살", *sorted((a * 17.6, a * 21)), -.4, 21, -9, 7.6, "brickD", "Brick")
        P.box("화로살", *sorted((a * 9.6, a * 12.4)), 4.6, 19, 4.6, 7, "brickL", "Brick")
        P.box("화로 쇠", *sorted((a * 12.8, a * 17)), 13, 14.4, 4.8, 6.4, "bronzeD", "Metal")
    P.box("화로이마", -13, 13, 19, 27.2, -17, 6.4, "brickL", "Brick")
    P.box("화로이마", -15.6, 15.6, 21, 23.4, 5.6, 8.2, "stone", "Slate")
    P.box("화로안", -9.2, 9.2, 4.6, 19.2, -17.2, -13, "char")
    P.box("굴뚝", -13.6, 13.6, 27, 36, -17, 1.6, "brickD", "Brick")
    P.box("굴뚝", -10.4, 10.2, 35.8, 45, -17, -2.4, "brick", "Brick")
    P.kit("U_Hearth_Coals", 0, 5, -6, 180)
    block(P, -8, 8, 5, 6.6, -12, 0)
    if tag:
        P.put("화로 불", (6, 2, 4), (0, 7.6, -7), "lavaD", "Neon", (0, 14, 0), t=1.0, hit=False, tags=["Forge"], attr=dict(Forge=tag), fire=[22, 14], light=[255, 126, 50, 60, 3])
    P.pop()


def forge(P):
    x0, x1, z0, z1, y, top = FORGE
    P.group = "가 벽"
    brick(P, [("x", z0, 1, x0, x1, "P N C P Cm N P C Nm P C Nm P"), ("x", z1, -1, x0, -913, "P N Pm C N"), ("x", z1, -1, -887, x1, "C P N Cm Pm"),
              ("z", x0, 1, z0, -3208, "P C N Pm"), ("z", x0, 1, -3192, z1, "P N C Pm"), ("z", x1, -1, z0, -3250, "C Pm"), ("z", x1, -1, -3230, z1, "P N C N Pm C")], y, top)
    P.box("천장", x0, x1, 51.4, 52.4, z0, z1, "charL")
    P.box("목", -912.5, -887.5, 28, 30.2, -3092, -3078, "brickD", "Brick")
    P.box("목바닥", -912, -888, 6, 8.2, -3092, -3077, "stone", "Slate")
    P.group = "가 천장"
    for x, w in ((-1012, 6), (-966, 5), (-918, 7), (-868, 5), (-822, 6), (-782, 5)):
        P.box("들보", x - w / 2, x + w / 2, 45.5, 51.6, z0 + 1, z1 - 1, "brickD", "Brick")
        P.box("들보 쇠", x - w / 2 - .4, x + w / 2 + .4, 44.7, 45.7, z0 + 6, z1 - 6, "iron", "Metal")
    for z in (-3252, -3138):
        P.box("가로보", x0 + 1, x1 - 1, 42.4, 45.2, z - 2, z + 2, "iron", "Metal")
    for x, z, ln, s, end in ((-966, -3252, 19, 1.25, "Chain_Hook"), (-868, -3252, 13, 1.1, "Chain_End"), (-918, -3138, 8, 1.1, "Chain_Hook"), (-1012, -3138, 10, 1.3, "Chain_Hook"), (-840, -3252, 21, 1.1, "Chain_Hook"), (-944, -3138, 20, 1.0, "Chain_End")):
        chain(P, x, 42.4, z, ln, s, x % 50, end=end)
    unit(P, "Crucible", -822, chain(P, -822, 42.4, -3138, 11, 1.2, 18), -3138, 18, 1.0)
    for x, z in ((-893, -3252), (-992, -3138)):                                                  # 가로보 밑에 늘어진 사슬(보를 따라)
        P.kit("U_Chain_Swag_A", x, 42.4 - 1.56, z, 0, 1)
    P.group = "가 기둥"
    for x, z, w, h in ((-1000, -3222, 11, 44), (-1004, -3164, 0, 0), (-800, -3206, 11, 44), (-804, -3126, 12, 44), (-958, -3112, 11, 44), (-846, -3108, 10, 44)):
        if w:
            P.box("기둥받침", x - w / 2 - 2, x + w / 2 + 2, 6, 12, z - w / 2 - 2, z + w / 2 + 2, "stoneD", "Slate")
            P.box("기둥받침", x - w / 2 - 1, x + w / 2 + 1, 11.9, 14, z - w / 2 - 1, z + w / 2 + 1, "stone", "Slate")
            P.box("큰기둥", x - w / 2, x + w / 2, 13.8, 6 + h, z - w / 2, z + w / 2, "brick", "Brick")
            for q in (.34, .62):
                P.box("기둥띠", x - w / 2 - .5, x + w / 2 + .5, 8 + h * q, 9.4 + h * q, z - w / 2 - .5, z + w / 2 + .5, "bronzeD", "Metal")
            P.box("기둥머리", x - w / 2 - 1.8, x + w / 2 + 1.8, 2 + h, 6.4 + h, z - w / 2 - 1.8, z + w / 2 + 1.8, "brickD", "Brick")
    P.group = "가 바닥"
    K.plates(P, Floor(FORGE), [
        (-1034, -1008, -3284, -3240, 8.3, "stoneD", "Slate"), (-1006, -968, -3256, -3234, 8.2, "brickD", "Brick"), (-966, -930, -3258, -3236, 8.32, "stoneD", "Slate"), (-928, -884, -3254, -3238, 8.22, "stone", "Slate"), (-880, -846, -3258, -3234, 8.32, "brickD", "Brick"), (-842, -808, -3256, -3236, 8.22, "stoneD", "Slate"), (-794, -764, -3254, -3226, 8.32, "stone", "Slate"),
        (-972, -938, -3230, -3204, 8.22, "stoneD", "Slate"), (-936, -902, -3232, -3208, 8.32, "stone", "Slate"), (-898, -866, -3230, -3204, 8.2, "brickD", "Brick"), (-862, -828, -3228, -3202, 8.32, "stoneD", "Slate"),
        (-970, -940, -3200, -3176, 8.32, "brickD", "Brick"), (-936, -906, -3204, -3180, 8.2, "stoneD", "Slate"), (-902, -874, -3200, -3172, 8.32, "stone", "Slate"), (-870, -834, -3198, -3174, 8.22, "stoneD", "Slate"),
        (-968, -934, -3172, -3152, 8.22, "stone", "Slate"), (-930, -904, -3176, -3150, 8.32, "brickD", "Brick"), (-900, -868, -3168, -3148, 8.22, "stoneD", "Slate"), (-864, -830, -3170, -3150, 8.32, "stone", "Slate"),
        (-920, -884, -3144, -3096, 8.3, "stoneD", "Slate"), (-1034, -994, -3150, -3100, 8.36, "charL"), (-990, -966, -3146, -3104, 8.24, "stoneD", "Slate"), (-826, -770, -3118, -3096, 8.24, "brickD", "Brick"), (-790, -766, -3190, -3140, 8.24, "stoneD", "Slate")])
    P.group = "가 화로"
    hearth(P, -986, -3272, "서쪽")
    hearth(P, -816, -3272, "동쪽")
    # 가운데 화로는 무너졌다
    P.push(-900, 8, -3272)
    P.box("무너진 화로", -20, 20, -.5, 5, -17, 6, "stoneD", "Slate")
    P.box("무너진 화로", -20, -9, 4.8, 24, -17, 5, "brick", "Brick")
    P.box("무너진 화로", 8, 14, 4.8, 13, -17, 4, "brick", "Brick")
    P.box("무너진 화로", 13.6, 20, 4.8, 8.6, -17, 5.4, "brickD", "Brick")
    P.box("무너진 화로", -9.4, 10, 4.6, 30, -17.2, -12, "brickD", "Brick")
    for x, y, z, a, b, c, yw, t in ((2, 7, 0, 9, 5, 6, 20, 12), (12, 2.4, 11, 8, 5, 5, -34, 18), (-4, 2, 13, 6, 4, 7, 48, -10), (20, 1.8, 15, 5, 3.6, 4, 12, 20), (4, 1.6, 20, 4, 3, 5, -16, 8)):
        P.put("벽돌 더미", (a, b, c), (x, y, z), "brickL" if a > 7 else "brick", "Brick", (t, yw, t * .6))
    P.pop()
    P.group = "가 글라디우스"
    P.push(-900, 8, -3232)
    unit(P, "Gladius", yaw=24)
    P.put("불씨 자리", (1, 1, 1), (0, 3.6, -3.4), "lava", t=1, hit=False, tags=["EmberSource"], light=[255, 104, 36, 22, 1.5])     # 칼이 꽂히며 갈라진 틈의 잔불
    P.pop()
    P.group = "가 모루"
    unit(P, "Anvil", -1012, 8, -3126, 204)
    P.push(-1012, 8, -3126, 24)
    P.put("모루빛", (1, 1, 1), (2, 22, 0), "lavaD", "Neon", t=1.0, hit=False, light=[255, 90, 40, 22, 1.1])
    unit(P, "Hammer", -3, 0, -22.9)                                                              # 자루가 모루 북쪽 모서리에 걸린다
    P.put("막이", (2.6, 30, 2.6), (-3, 18.5, -9.6), "stone", "SmoothPlastic", (45, 0, 0), t=1.0)
    P.pop()
    P.group = "가 살림"
    for x, y, z, r_, b_ in ((-986, 16, -3262, 44, 1.5), (-816, 16, -3262, 44, 1.5), (-900, 18, -3262, 40, 1.2), (-960, 34, -3200, 60, .9), (-840, 34, -3180, 60, .9), (-1010, 30, -3136, 46, 1.2), (-800, 30, -3110, 46, 1)):
        glow(P, x, y, z, r_, b_, (255, 150, 90))
    unit(P, "Quench", -1023.4, 8.2, -3181)                                                      # 광차 자리 남쪽. 물은 테두리에서 .85 아래
    unit(P, "Tool_Rack", -770.4, 8, -3136, 90)                                                   # 집게·쇠막대 걸이
    unit(P, "Tool_Rack", -769.6, 8, -3166, 90, .77)
    for x, z, s, yaw in ((-1026, -3266, 1.5, 20), (-1019, -3257, 1, 80), (-938, -3278, 1.5, 200), (-857, -3278, 1.5, 150), (-774, -3279, 1.5, 10), (-768, -3102, 1.2, 60)):
        P.kit("D_Coal_Heap", x, 8, z, yaw, s)
        block(P, x - 2.4 * s, x + 2.4 * s, 7, 8 + 2.2 * s, z - 2 * s, z + 2 * s)
    for x, z, yaw, s in ((-770, -3204, 90, 1.5), (-866, -3099, 0, 1.4), (-1030, -3226, 80, 1.5), (-1000, -3104, 20, 1.2)):   # 쇳덩이 더미
        unit(P, "Ingots", x, floor_at(P, x, 12, z), z, yaw, s)
    for x, z in ((-918, -3101), (-880, -3105)):                                                  # 수직굴 문 앞 화로
        brazier(P, x, floor_at(P, x, 12, z), z)
    P.box("굴뚝구멍", -1008, -992, 51, 51.3, -3184, -3168, "ashD", "Neon", hit=False, light=[255, 226, 196, 60, 2.6])
    for a in (-1, 1):                                                                           # 빛구멍 벽돌 테와 쇠창살(맨 네모 판으로 보였다)
        P.box("굴뚝구멍 테", *sorted((-1000 + a * 7.4, -1000 + a * 10.4)), 47.4, 51.6, -3186.4, -3165.6, "brickD", "Brick", hit=False)
        P.box("굴뚝구멍 테", -1007.4, -992.6, 47.4, 51.6, *sorted((-3176 + a * 7.4, -3176 + a * 10.4)), "brickD", "Brick", hit=False)
    for q in (-4.6, 0, 4.6):
        P.box("굴뚝구멍 창살", -1000 + q - .35, -1000 + q + .35, 48.6, 49.4, -3183.6, -3168.4, "iron", "Metal", hit=False)
        P.box("굴뚝구멍 창살", -1007.6, -992.4, 49.3, 49.9, -3176 + q - .3, -3176 + q + .3, "iron", "Metal", hit=False)
    door(P, "사슬 승강기 문", -900, 8.2, -3084, 24, 20)
    P.group = "가 문"
    lever(P, "사슬 승강기 문", -883, 8, -3097, 0, "문 열기", Need="화로", Locked=True)


# ================================================================ 사슬 수직굴
def shaft(P):
    P.group = "사슬 수직굴"
    x0, x1, z0, z1 = -924, -876, -3080, -3032
    for a, b, c, d, lo, hi in ((x0 - 6, x0, z0 - 6, z1 + 6, -92, 6), (x1, x1 + 6, z0 - 6, z1 + 6, -92, 6), (x0, x1, z0 - 6, z0, -92, 6), (x0, -912, z1, z1 + 6, -92, 6), (-888, x1, z1, z1 + 6, -92, 6), (-912, -888, z1, z1 + 6, -62, 6)):
        P.box("굴벽", a, b, lo, hi, c, d, "brickD", "Brick")
    P.box("굴바닥", x0 - 6, x1 + 6, -92, -84, z0 - 6, z1 + 6, "stoneD", "Slate")
    for i, y in enumerate((-70, -55.4, -39, -24.6, -8, 22)):                                # 벽 띠
        h = (1.6, 2.2, 1.4)[i % 3]
        for a, b, c, d in ((x0 - .3, x0 + .55, z0, z1), (x1 - .55, x1 + .3, z0, z1), (x0, x1, z0 - .3, z0 + .5)):
            P.box("벽띠", a, b, y, y + h, c, d, ("brickL", "stoneD", "bronzeD")[i % 3], ("Brick", "Slate", "Metal")[i % 3])
    P.box("위 마당", x0, x1, 5, 8.12, z0, -3063, "stone", "Slate")
    for a, b in ((-912, -908.6), (-891.4, -888)):
        P.box("마당 난간", a, b, 8, 11.6, -3064.4, -3063, "iron", "Metal")
    stair(P, [(-917, -3063, 8), (-917, -3042, -2)], 10)
    LEG = [(-917, -3037, -2), (-883, -3037, -13.7), (-883, -3073, -25.4), (-917, -3073, -37.1), (-917, -3037, -48.8), (-883, -3037, -60.5), (-883, -3073, -72.2), (-917, -3073, -84)]
    for (ax, az, ah), (bx, bz, bh) in zip(LEG, LEG[1:]):
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        P.box("굽이", ax - 5, ax + 5, ah - 3, ah + .1, az - 5, az + 5, "stone", "Slate")
        stair(P, [(ax + ux * 5, az + uz * 5, ah), (bx - ux * 5, bz - uz * 5, bh)], 10)
    for a in (-1, 1):                                                                            # 승강기 탑: 양옆 가새 기둥 여섯 마디, 앞뒤 가로보
        for i in range(6):
            unit(P, "Mast", -900 + a * 10.6, -84 + i * 116 / 6, -3052.2, 90 * a)
        for y in (-60, -30, 0, 22):
            if not (a < 0 and y == 0):
                unit(P, "Tie", -900, y, -3052.2 + a * 9.4, 0 if a > 0 else 180)
        chain(P, -900 + a * 8.3, 32, -3052.2, 116, 1, 0, floor=True)                              # 칸이 톱니로 타고 오르는 사슬
    unit(P, "Lift_Head", -900, 32, -3052.2)
    for x, y, z, side in ((-912, 19, -3071, "w"), (-888, 19, -3042, "e"), (-885, -12, -3056, "e"), (-912, -34, -3056, "w"), (-890, -4, -3042, "s"), (-888, -57, -3062, "e"), (-908, -71, -3073, "n")):
        light(P, "Sconce_Fire", x, y, z, side, 1.3, 1.8, 38)
    # 승강기(아래에 서 있음, 8.2 까지 92.2 올라간다)
    P.model("사슬 승강기", ["SnowMastLift"], Rise=92.2)
    P.put("Call_Bottom", (1, 1, 1), (-906, -80, -3041.6), "iron", t=1, hit=False)
    P.put("Call_Top", (1, 1, 1), (-906, 12, -3063.6), "iron", t=1, hit=False)
    P.model("사슬 승강기/Sn3_MastLift")
    P.kit("U_Lift_Cab", -900, -84, -3052.2)                                                      # geo_studio.py 가 이 모델 안에 넣어야 같이 움직인다
    P.box("칸바닥", -907.4, -892.6, -84.44, -84.08, -3060.2, -3044.2, "woodD", "WoodPlanks")
    for a in (-1, 1):
        block(P, *sorted((-900 + a * 7.1, -900 + a * 7.6)), -84, -79.4, -3060.2, -3044.2)
    P.put("칸등", (.6, .6, .6), (-900, -72.6, -3052.2), "lavaH", "Neon", t=1.0, hit=False, light=[255, 150, 78, 30, 1.6])


# ================================================================ 나 용암 배수로
CH = [("첫째", -2996, -2968), ("둘째", -2946, -2918), ("셋째", -2852, -2824)]
CROSSX = {"첫째": -880, "둘째": -960, "셋째": -830}


def duct(P):
    x0, x1, z0, z1, y, top = DUCT
    shell(P, DUCT, [("n", -912, -888, -84, -62), ("w", -2824, -2800, -84, -60)], floor=False, c="basaltM")
    P.group = "나 바닥"
    P.box("골바닥", x0 - 8, x1 + 8, -98, -90, z0 - 8, z1 + 8, "charL")
    for a, b, c in ((z0 - 8, -2996, "stoneD"), (-2968, -2946, "stone"), (-2918, -2852, "stoneD"), (-2824, z1 + 8, "stone")):
        P.box("둑", x0 - 8, x1 + 8, -90.5, -84, a, b, c, "Slate")
    P.group = "나 용암"
    for n, a, b in CH:
        P.box("용암", x0, x1, -89, -86, a, b, "lava", "Neon", hit=False, tags=["Lava"], attr=dict(Channel=n))
        cx = CROSSX[n]
        for s in range(5):                                                                    # 건너는 자리: 양쪽에서 내려가는 돌
            for z, sg in ((a, 1), (b, -1)):
                P.box("골디딤", cx - 8 + (s * 7 % 3) * .5, cx + 8 - (s * 5 % 3) * .5, -90.4, -85 - s, *sorted((z + sg * (s * 1.7 - .3), z + sg * (s * 1.7 + 1.9))), ("stoneD", "basaltM")[s % 2], "Slate")
        for x, w, d in ((x0 + 30, 17, 11), (x0 + 74, 12, 8), (x1 - 34, 16, 10), (x1 - 78, 11, 9), (cx + 40, 14, 9)):
            P.put("굳은 껍질", (w, 1.1, d), (x, -85.9, (a + b) / 2 + (x % 7) - 3), "crust", "CrackedLava", (0, x % 40, 0), hit=False)
        for x in (x0 + 46, cx - 30, cx + 26, x1 - 40):
            glow(P, x, -82, (a + b) / 2, 52, 1.7)
        # 동쪽 수문: 벽에서 쏟아지는 용암과 들린 쇠문
        unit(P, "Sluice", x1, -84, (a + b) / 2, 90)
        P.box("쏟아짐", x1 - 2.6, x1 + .2, -88, -69, a + 6, b - 6, "lava", "Neon", hit=False)
        P.box("쏟아짐 줄", x1 - 3, x1 - 2.4, -87, -69.4, a + 9, a + 12, "lavaH", "Neon", hit=False)
        P.box("쏟아짐 줄", x1 - 3.1, x1 - 2.5, -87, -69.6, b - 13, b - 9.4, "lavaD", "Neon", hit=False)
        # 서쪽 창살(빠지는 구멍)
        P.box("창살 이마", x0, x0 + 3, -84.4, -79, a, b, "stoneD", "Slate")
        for k in (.14, .3, .47, .63, .8):
            P.put("창살", (6.4, 1.2, 1.2), (x0 + 1.2, -87, a + (b - a) * k), "iron", "CorrodedMetal", (0, 0, 90), shape="Cylinder")
    P.group = "나 벽"
    F = Floor(DUCT)
    rock(P, F, [("z", x0, 1, z0, -2996, "8"), ("z", x0, 1, -2968, -2946, "6"), ("z", x0, 1, -2918, -2852, "4g 7"), ("z", x1, -1, z0, -2997, "8m"), ("z", x1, -1, -2967, -2947, "6"), ("z", x1, -1, -2917, -2853, "2 4gm"), ("z", x1, -1, -2823, z1, "8"),
                ("x", z1, -1, -1000, x1, "3 8 1m 5 2 7m 4g 6")], top)
    brick(P, [("x", z0, 1, x0, -913, "I C I P Im I"), ("x", z0, 1, -887, x1, "I P I C Im I I"), ("x", z1, -1, x0, -999, "I P")], y, top)
    P.group = "나 관"
    # 동벽에서 나와 방을 건너 서벽으로 들어가는 관 다섯. 1·2·4 번은 T 이음으로 내려와 둑 밑으로 들어간다(자리 표 = kalodor_under.DUCTS · DROPS)
    for i in range(5):
        P.kit("U_Pipe_Duct_%d" % (i + 1), -890, -84, -2910)
    for x, z in ((-940, -3012), (-842, -3012), (-1000, -2957), (-790, -2957), (-1022, -2866), (-764, -2866)):
        block(P, x - 3, x + 3, -84.4, -52, z - 3, z + 3)
    P.group = "나 밸브"
    for n, no, x, z, yaw in (("첫째", 1, -862, -3004, 0), ("첫째", 1, -902, -2963, 180), ("둘째", 2, -940, -2952, 0), ("둘째", 2, -980, -2912, 180), ("셋째", 3, -812, -2858, 0), ("셋째", 3, -850, -2818, 180)):
        unit(P, "Valve_%d" % no, x, -83.7, z, yaw)
        P.push(x, -83.7, z, yaw)
        P.put("밸브", (.8, 5.4, 5.4), (0, 4.2, -4.6), "bronze", "Metal", (0, 90, 0), t=1.0, shape="Cylinder", hit=False, tags=["Valve"], attr=dict(Channel=n), light=[255, 170, 96, 16, 1.2])
        P.pop()
    P.group = "나 바닥판"
    K.plates(P, F, [(-934, -912, -2914, -2888, -83.7, "stone", "Slate"), (-908, -876, -2916, -2892, -83.8, "charL"), (-872, -838, -2913, -2890, -83.7, "stoneD", "Slate"), (-834, -806, -2915, -2886, -83.8, "stone", "Slate"), (-930, -898, -2885, -2858, -83.8, "charL"), (-894, -860, -2888, -2862, -83.7, "stoneD", "Slate"), (-856, -826, -2886, -2858, -83.8, "stone", "Slate"),
                    (-1034, -1000, -2820, -2804, -83.74, "stoneD", "Slate"), (-990, -950, -2822, -2803, -83.8, "charL"), (-930, -880, -2820, -2804, -83.7, "stoneD", "Slate"), (-1010, -970, -2914, -2880, -83.74, "stoneD", "Slate"), (-790, -756, -2912, -2870, -83.74, "charL")], 1)
    P.group = "나 쇠붙이"
    for wall, z, a, s in ((x0, -2892, -1, 1), (x1, -2890, 1, .85)):                              # 벽 기둥에 박힌 큰 톱니와 맞물린 작은 톱니
        f = wall - a * 8.4
        P.box("톱니 기둥", *sorted((wall, f)), -84.4, -50, z - 4.6 * s, z + 4.6 * s, "brickD", "Brick")
        q = z + a * 11.3 * s
        P.box("톱니 기둥", *sorted((wall, f)), -84.4, -66 - 3 * s, q - 3 * s, q + 3 * s, "brick", "Brick")
        for y in (-84.4, -52.4):
            P.box("톱니 기둥띠", *sorted((wall, f - a * .5)), y, y + 2.2, z - 5.2 * s, z + 5.2 * s, "stoneD", "Slate")
        unit(P, "Gears", f, -66, z, 90 * a, s)
    for x, z, s, yaw in ((-1022, -2908, 1.3, 20), (-756, -2862, 1.2, 100), (-1031, -2857, 1.2, 60), (-749, -3010, 1.3, 200), (-1034, -3013, 1.1, 10), (-747, -2808, 1.1, 300)):
        unit(P, "Scrap", x, -84, z, yaw, s)


# ================================================================ 다 숨 쉬는 관 · 라 가는 길
def lungs(P):
    P.group = "다 껍데기"
    H = -60
    for x0, x1, z0, z1 in ((-1132, -1040, -2824, -2800), (-1132, -1108, -2800, -2642), (-1200, -1108, -2642, -2618)):
        P.box("바닥", x0, x1, -90, -84, z0, z1, "charL", "Metal")
        P.box("천장", x0 - .5, x1 + .5, H, H + 5, z0 - .5, z1 + .5, "charL", "Metal")
    for x0, x1, z0, z1, lo in ((-1138, -1048, -2830, -2824, -90), (-1138, -1132, -2824, -2642, -90), (-1108, -1048, -2800, -2794, -90), (-1108, -1102, -2794, -2612, -90), (-1192, -1132, -2648, -2642, -90), (-1132, -1102, -2618, -2612, -90), (-1172, -1132, -2618, -2612, -90), (-1200, -1188, -2618, -2612, -90), (-1188, -1172, -2618, -2612, -66)):
        P.box("벽", x0, x1, lo, H, z0, z1, "charL", "Metal")
    P.group = "다 관"
    # 바깥 넷: 배수로 쪽 북벽 → 서벽 → 묘 문 앞 북벽. 안쪽 넷: 첫 토막 남벽 → 동벽 → 우리 가는 길 앞 남벽. 가운데 하나: 천장 → 천장(kalodor_under.ROWS · lung)
    for side in ("Out", "In"):
        for i in range(4):
            P.kit("U_Pipe_Lung_%s_%d" % (side, i + 1), -1120, -84, -2720)
    P.kit("U_Pipe_Lung_Top", -1120, -84, -2720)
    for x0, x1, z0, z1 in ((-1132, -1048.6, -2824, -2817.6), (-1132, -1125.6, -2817.6, -2635.6), (-1190.6, -1125.6, -2642, -2635.6), (-1114.4, -1048.6, -2806.4, -2800), (-1114.4, -1108, -2800, -2618), (-1170.4, -1108, -2624.4, -2618)):
        block(P, x0, x1, -84, -60, z0, z1)
    P.group = "다 증기"
    J = [("x", -1086, -2812, 0), ("z", -1120, -2768, 2), ("z", -1120, -2728, 4), ("z", -1120, -2682, 0), ("x", -1160, -2630, 3)]
    for ax, x, z, ph in J:
        sx, sz = (12, 23) if ax == "x" else (23, 12)
        P.put("증기", (sx, 9, sz), (x, -79.6, z), "hotL", "Glass", t=1, hit=False, tags=["Lava", "SteamJet"], attr=dict(On=3, Off=4, Phase=ph, Drain=.06))
        unit(P, "Grate", x, -84, z, 90 if ax == "x" else 0)
        glow(P, x, -82, z, 16, .9, (255, 92, 36))
    for x, z, yaw in ((-1084, -2812, 0), (-1110, -2812, 0), (-1120, -2786, 90), (-1120, -2759, 90), (-1120, -2712, 90), (-1120, -2664, 90), (-1143.6, -2630, 0), (-1166, -2630, 0)):
        P.kit("U_Pipe_Lamp", x, -63.2, z, yaw)                                                   # 천장 관을 감싼 띠에 매달린다
        P.put("관등빛", (.6, .6, .6), (x, -67.2, z), "lavaH", "Neon", t=1.0, hit=False, light=[255, 150, 78, 30, 1.5])
    P.group = "라 가는 길"
    P.box("바닥", -1188, -1172, -90, -84, -2618, -2392, "stoneD", "Slate")
    P.box("바닥", -1240, -1188, -90, -84, -2408, -2392, "stoneD", "Slate")
    P.box("천장", -1196, -1164, -66, -60, -2612, -2384, "basalt")
    P.box("천장", -1232, -1196, -66, -60, -2416, -2384, "basalt")
    for b in ((-1196, -1188, -2612, -2408), (-1172, -1164, -2612, -2384), (-1232, -1196, -2416, -2408), (-1232, -1172, -2392, -2384)):
        P.box("벽", b[0], b[1], -90, -65.5, b[2], b[3], "basaltM")
    for i, z in enumerate((-2596, -2566, -2540, -2508, -2482, -2450, -2424)):
        P.box("갈비", -1189, -1186.6, -84, -66, z - 2, z + 2, "col1")
        P.box("갈비", -1173.4, -1171, -84, -66, z - 2.6, z + 1.8, "col2")
        P.box("갈비보", -1189, -1171, -69.4, -66, z - 1.6, z + 1.6, "basaltL")
        if i % 2:
            light(P, "Sconce_Candle", -1180, -76, z, "w", 1.35, 1.5, 32)


# ================================================================ 라 맹수 우리
def cage(P):
    x0, x1, z0, z1, y, top = CAGE
    shell(P, CAGE, [("e", -2408, -2392, -84, -66)], c="basaltM", over=None)
    P.group = "라 천장"
    for a, b, c, d in ((x0 - 8, -1298, z0 - 8, z1 + 8), (-1272, x1 + 8, z0 - 8, z1 + 8), (-1298, -1272, z0 - 8, -2388), (-1298, -1272, -2362, z1 + 8)):
        P.box("천장", a, b, top, top + 7, c, d, "basalt")
    for a, b, c, d in ((-1302, -1297.4, -2392, -2358), (-1272.6, -1268, -2392, -2358), (-1297.4, -1272.6, -2392, -2387.4), (-1297.4, -1272.6, -2362.6, -2358)):
        P.box("승강굴", a, b, -52.5, 7.6, c, d, "brickD", "Brick")
    P.group = "라 벽"
    brick(P, [("x", z0, 1, x0, x1, "P C N Cm Pm C"), ("z", x1, -1, z0, -2410, "C"), ("z", x1, -1, -2390, z1, "N P C Pm")], y, top)
    P.group = "라 우리"                                                                         # 서쪽·남쪽 벽에 쇠창살 칸 다섯
    for ax, a, b, at, out, bent in (("z", -2418, -2384, -1338, -1, 0), ("z", -2380, -2348, -1338, -1, 1), ("z", -2344, -2304, -1336, -1, 0), ("x", -1330, -1296, -2322, 1, 0), ("x", -1290, -1248, -2324, 1, 1)):
        w = b - a
        unit(P, "Cage_%d%s" % (w, "_Bent" if bent else ""), at if ax == "z" else (a + b) / 2, -84, (a + b) / 2 if ax == "z" else at, -90 if ax == "z" else 0)
        for q in (a - 1.6, b + 1.6):
            P.box("우리기둥", *((x0, at + 1.6, -84, top, q - 1.8, q + 1.8) if ax == "z" else (q - 1.8, q + 1.8, -84, top, at - 1.6, z1)), "brick", "Brick")
        P.box("우리짚", *((x0 + 2, at - 3, -84, -83.2, a + 3, b - 5) if ax == "z" else (a + 4, b - 3, -84, -83.2, at + 3, z1 - 2)), "wood", "Ground")
    for x, z, yaw, s in ((-1350, -2400, 20, 1), (-1346, -2330, -40, 1.2), (-1312, -2310, 70, .9), (-1264, -2310, 10, 1.1)):  # 물어뜯긴 통나무·밥그릇
        P.put("통나무", (9 * s, 2.4 * s, 2.4 * s), (x, -82.4, z), "woodD", "Wood", (0, yaw, 6))
        P.put("밥그릇", (3.4, 1, 3.4), (x + 5, -83.2, z + 5), "bronzeD", "Metal", (4, yaw, 0))
    for x, z, ln in ((-1322, -2392, 14), (-1258, -2350, 17), (-1316, -2344, 10), (-1256, -2412, 12)):
        chain(P, x, top, z, ln, 1.5, x % 40, "Light", "Chain_Cuff" if ln != 10 else "Chain_End")
    P.group = "라 바닥"
    K.plates(P, Floor(CAGE), [(-1334, -1304, -2416, -2392, -83.7, "arena", "Sand"), (-1332, -1302, -2388, -2362, -83.8, "stoneD", "Slate"), (-1330, -1302, -2358, -2330, -83.7, "arena", "Sand"), (-1268, -1244, -2388, -2360, -83.74, "arena", "Sand"), (-1298, -1272, -2356, -2330, -83.8, "stoneD", "Slate"), (-1300, -1272, -2416, -2392, -83.8, "stoneD", "Slate"), (-1268, -1246, -2356, -2330, -83.8, "stoneD", "Slate")], 1)
    for x, z in ((-1300.4, -2390), (-1269.6, -2390), (-1300.4, -2360), (-1269.6, -2360)):
        P.box("승강기 기둥", x - 1.2, x + 1.2, -84, -52, z - 1.2, z + 1.2, "iron", "Metal")
    for x, y_, z, side in ((-1249, -72, -2374, "e"), (-1249, -72, -2344, "e"), (-1300, -72, -2411, "n"), (-1326, -69, -2382, "w"), (-1293, -69, -2332, "s"), (-1326, -69, -2346, "w")):
        light(P, "Sconce_Fire", x, y_, z, side, 1.4, 1.7, 36)
    # 모래판 승강기: 위에서 시작. 아래에서 처음 부른 뒤부터 위에서도 탄다
    P.model("투기장 승강기", ["SnowMastLift"], Rise=92.8, StartTop=True)
    P.put("Call_Bottom", (1, 1, 1), (-1268, -80, -2375), "iron", t=1, hit=False)
    P.put("Call_Top", (1, 1, 1), (-1268, 12, -2375), "iron", t=1, hit=False)
    P.model("투기장 승강기/Sn3_MastLift")
    P.box("모래판", -1297, -1273, 7.4, 8.8, -2387, -2363, "arena", "Sand")
    P.box("모래판 밑", -1296.6, -1273.4, 5, 7.5, -2386.6, -2363.4, "woodD", "WoodPlanks")
    P.box("모래판 테", -1296.8, -1273.2, 5.6, 6.8, -2386.8, -2385.4, "iron", "Metal")
    P.box("모래판 테", -1296.8, -1273.2, 5.6, 6.8, -2364.6, -2363.2, "iron", "Metal")


# ================================================================ 마 거인의 묘
def tomb(P):
    x0, x1, z0, z1, y, top = TOMB
    shell(P, TOMB, [("e", -2642, -2618, -84, -60), ("n", -1334, -1306, -150, -124)], c="basalt")
    F = Floor(TOMB)
    P.group = "마 벽"
    rock(P, F, [("x", z1, -1, x0, x1, "A Bm A B"), ("z", x0, 1, z0, z1, "B A Bm"), ("z", x1, -1, -2616, z1, "A Bm"), ("x", z0, 1, x0, -1338, "B Am")], top, 9)
    P.group = "마 계단"
    P.box("발코니", -1226, x1 + 8, -90, -84, -2646, -2614, "stone", "Slate")
    P.box("발코니 밑", -1223, x1, -98, -89.8, -2643, -2617, "basaltM")
    P.box("발코니 받침", -1218, x1, -150, -97.6, -2640, -2621, "col1")
    for a, b, h in ((-2645, -2637, 4), (-2636, -2629, 2.4), (-2628, -2615, 4)):
        P.box("발코니 난간", -1226, -1223.6, -84, -84 + h, a, b, "stoneD", "Slate")
    P.box("발코니 난간", -1224, x1, -84, -80.4, -2616.4, -2614, "stoneD", "Slate")
    stair(P, [(-1208, -2646, -84), (-1208, -2705, -113)], 14, deep=8, edge=1.6)
    P.box("벽계단 굽이", -1221, x1, -150, -112.9, -2720, -2704.6, "stone", "Slate")
    P.box("벽계단 속", -1213, x1, -150, -114, -2696, -2645, "basaltM")
    stair(P, [(-1221, -2712, -113), (-1296, -2712, -150)], 14, deep=8, edge=1.6)
    for a, b, h in ((-1244, -1221, -124), (-1268, -1244, -136)):
        P.box("벽계단 속", a, b, -150, h - 6, -2718, -2706, "basaltM")
    geo_giants.place(P)                                                                         # 돌거인 셋: 모로 누움(남쪽 가운데) · 바로 누움(서북) · 기대앉음(동남)
    P.group = "마 바닥"
    K.plates(P, F, [(-1392, -1360, -2698, -2670, -149.7, "ashD"), (-1356, -1322, -2700, -2674, -149.8, "stoneD", "Slate"), (-1318, -1288, -2696, -2668, -149.7, "ash"), (-1284, -1250, -2694, -2670, -149.8, "ashD"), (-1390, -1356, -2666, -2640, -149.8, "stoneD", "Slate"), (-1352, -1320, -2670, -2644, -149.7, "ash"), (-1316, -1282, -2664, -2640, -149.8, "ashD"), (-1278, -1248, -2666, -2638, -149.7, "stoneD", "Slate"),
                    (-1386, -1350, -2636, -2616, -149.7, "ash"), (-1346, -1312, -2640, -2614, -149.8, "ashD"), (-1308, -1276, -2636, -2612, -149.7, "stoneD", "Slate"), (-1272, -1246, -2634, -2610, -149.8, "ash"), (-1384, -1350, -2608, -2584, -149.76, "ashD"), (-1244, -1224, -2690, -2650, -149.74, "ash")], 1)
    for a, b, c, d, h in ((-1436, -1420, -2614, -2590, 4), (-1430, -1418, -2560, -2534, 6), (-1380, -1356, -2534, -2524, 5), (-1250, -1238, -2532, -2523, 4), (-1396, -1383, -2719, -2705, 3), (-1428, -1412, -2716, -2704, 5)):
        P.box("재 언덕", a, b, -150.5, -150 + h, c, d, "ashD", "Sand")
        P.box("재 언덕", a + 2, b - 3, -150.5, -149 + h, c + 2, d - 4, "ash", "Sand")
    P.group = "마 묘비"
    for x, z, h, yaw, k in ((-1370, -2606, 12, 10, "A"), (-1354, -2612, 8.6, -14, "C"), (-1262, -2606, 10, 6, "B"), (-1246, -2614, 8, 24, "A"), (-1376, -2712, 11, -4, "B"), (-1358, -2714, 9.4, 12, "C"), (-1280, -2606, 7.4, -20, "C"), (-1238, -2640, 9.4, 88, "A")):
        s, y_ = h / 12, floor_at(P, x, -146, z)
        unit(P, "Grave_" + k, x, y_, z, yaw, s)
        P.push(x, 0, z, yaw)
        for q, w, c, e in ((2.2, -3.9, "A" if h > 9 else "B", 1.0), (-2.6, -3.7, "B", .8)):
            if q > 0 or h > 9:
                R, o = P.frames[-1]
                a = R @ np.array([q * s, 0, w * s]) + o
                P.kit("U_Candles_" + c, q * s, floor_at(P, a[0], -146, a[2]), w * s, x % 90, e)
        P.put("촛불빛", (.5, .5, .5), (2.2 * s, y_ + 2.2, -3.9 * s), "lavaH", "Neon", t=1.0, hit=False, light=[255, 150, 84, 22, 1.3 if h > 8 else .7])
        P.pop()
    for x, z, ln, s in ((-1350, -2560, 30, 1.8), (-1290, -2640, 20, 1.6), (-1404, -2590, 38, 1.5), (-1250, -2676, 26, 1.7)):
        y_ = reach(solids(P), (x, -100, z), (0, 1, 0)) - 100                                       # 울퉁불퉁한 천장의 진짜 높이
        chain(P, x, y_, z, ln, s, x % 60, end="Chain_End" if ln in (30, 26) else "Chain_Hook")
    P.group = "마 턱"                                                                           # 상승기류로만 닿는 턱: 거인의 관(冠)
    for a, b, c, d, lo, hi, col in ((x0, -1414, -2628, -2570, -112, -100, "basaltM"), (x0, -1420, -2622, -2578, -124, -111.8, "col1"), (x0, -1428, -2612, -2586, -136, -123.8, "col2")):
        P.box("턱", a, b, lo, hi, c, d, col)
    P.box("턱 돌판", x0, -1415, -100, -99.6, -2626, -2572, "stoneD", "Slate")
    unit(P, "Crown", -1427.6, -99.6, -2599, 12, .9)
    P.put("관 속 불", (1, 1, 1), (-1427.6, -96.6, -2599), "lavaH", "Neon", t=1.0, hit=False, light=[255, 150, 70, 36, 1.8], fire=[3, 5])
    updraft(P, -1404, -2599, 13, -150, -92, 46)
    door(P, "거인의 묘 문", -1320, -150, -2721, 28, 24, "charL", 23)
    P.group = "마 문"
    for x, y_, z, r_, b_ in ((-1310, -114, -2600, 60, 3.2), (-1372, -114, -2646, 60, 3.0), (-1258, -110, -2586, 60, 3.2), (-1350, -120, -2620, 60, 1.6), (-1270, -120, -2660, 60, 1.6)):
        glow(P, x, y_, z, r_, b_, (255, 168, 116))
    for a in (-1, 1):
        P.box("문설주", *sorted((-1320 + a * 14, -1320 + a * 21)), -150, -116, -2721, -2717.6, "stoneD", "Slate")
    P.box("문이마", -1343, -1297, -122, -114, -2722, -2711.4, "stone", "Slate")
    P.box("문이마", -1336, -1304, -114.2, -109, -2722, -2713, "stoneD", "Slate")
    P.box("문이마 밑돌", -1334.3, -1305.7, -126, -121.6, -2725, -2717.9, "stoneD", "Slate")          # 문 꼭대기와 문이마 사이를 막는다(문은 이 속으로 올라간다)
    P.box("문패", -1325.4, -1314.6, -121.2, -114.9, -2711.7, -2710.9, "charL", "Slate", hit=False)      # 심연 문의 글줄과 같은 무늬를 새긴 돌·청동 문패
    for a, b, y0, y1 in ((-1325.9, -1314.1, -115.4, -114.6), (-1325.9, -1314.1, -121.5, -120.7), (-1325.9, -1325.1, -120.8, -115.3), (-1314.9, -1314.1, -120.8, -115.3)):
        P.box("문패 테", a, b, y0, y1, -2711.6, -2710.4, "bronzeD", "Metal", hit=False)
    P.box("문패 글줄", -1320.2, -1319.8, -120.1, -116, -2711, -2710.6, "bronze", "Metal", hit=False)
    for a in (-1, 1):
        for q0, q1, y0, y1 in ((1.2, 1.6, -119.8, -116.4), (1.5, 4, -119.8, -119.4), (1.5, 3, -118.2, -117.8), (3.6, 4, -118.4, -116.4), (2.6, 3.7, -116.8, -116.4)):
            P.box("문패 글줄", *sorted((-1320 + a * q0, -1320 + a * q1)), y0, y1, -2711, -2710.6, "bronze", "Metal", hit=False)
    lever(P, "거인의 묘 문", -1346, -150, -2708, 0, "문 열기")
    for x, yy, z, side in ((-1212, -78, -2612, "e"), (-1212, -78, -2648, "e"), (-1222, -106, -2712, "n"), (-1346, -134, -2708, "n"), (-1294, -134, -2708, "n")):
        light(P, "Sconce_Fire", x, yy, z, side, 1.7, 1.8, 42)
    for x, z in ((-1350, -2694), (-1290, -2694)):
        brazier(P, x, floor_at(P, x, -146, z), z, 1.3)


def updraft(P, x, z, w, y0, y1, speed):
    P.put("상승기류", (w, y1 - y0, w), (x, (y0 + y1) / 2, z), "hotL", "Glass", t=1, hit=False, tags=["Updraft"], attr=dict(Speed=speed))
    for r, h, c in ((w / 2 + 2.4, .7, "stoneD"), (w / 2 + .6, 1.2, "basaltL")):
        for a in (-1, 1):
            P.box("기류 테", x - r, x + r, y0 - .5, y0 + h, *sorted((z + a * r, z + a * (r - 1.7))), c, "Slate")
            P.box("기류 테", *sorted((x + a * r, x + a * (r - 1.7))), y0 - .5, y0 + h, z - r + 1.7, z + r - 1.7, c, "Slate")
    P.box("기류 바닥", x - w / 2 + 1, x + w / 2 - 1, y0 - .4, y0 + .3, z - w / 2 + 1, z + w / 2 - 1, "lavaD", "Neon", hit=False, steam=3, light=[255, 104, 40, 40, 1.8])
    for q, t in ((.0, 20), (.3, 60), (.62, 100)):
        P.put("기류 결", (w * .16, (y1 - y0) * .3, .4), (x, y0 + (y1 - y0) * (q + .16), z), "lavaH", "Neon", (0, t, 0), t=.95, hit=False)


# ================================================================ 바 심연 앞마당
def gate(P):
    x0, x1, z0, z1, y, top = GATE
    shell(P, GATE, [("s", -1334, -1306, -174, -124)], floor=False, c="basalt", over=None)
    # 바닥: 검은 물이 고인 자리는 1.2 파여 있다(물 윗면이 둑보다 .5 아래)
    P.box("바닥 밑", x0 - 8, x1 + 8, -205, -197.2, z0 - 8, z1 + 8, "basalt")
    for a, b, c, d in ((x0 - 8, x1 + 8, z0 - 8, z0 + 16), (x0 - 8, x0 + 8, z0 + 16, -2934), (x1 - 8, x1 + 8, z0 + 16, -2934), (x0 - 8, x0 + 12, -2934, -2926), (x1 - 40, x1 + 8, -2934, -2926), (x0 - 8, x1 + 8, -2926, z1 + 8)):
        P.box("바닥", a, b, -197.4, y, c, d, "basalt")
    P.group = "바 천장"
    for a, b, c, d in ((x0 - 8, -1332, z0 - 8, z1 + 8), (-1308, x1 + 8, z0 - 8, z1 + 8), (-1332, -1308, z0 - 8, -2882), (-1332, -1308, -2858, z1 + 8)):
        P.box("천장", a, b, top, top + 7, c, d, "basalt")
    for a, b, c, d in ((-1338, -1332, -2888, -2852), (-1308, -1302, -2888, -2852), (-1332, -1308, -2888, -2882), (-1332, -1308, -2858, -2852)):
        P.box("기류굴", a, b, top - 6, -27, c, d, "col3")
    P.group = "바 목"                                                                            # 묘에서 내려오는 목(z -2760 ~ -2720)
    for a in (-1, 1):
        P.box("목벽", *sorted((-1320 + a * 14, -1320 + a * 20)), -180, -118, -2752, -2728, "basalt")
    P.box("목천장", -1340, -1300, -124, -117, -2752.5, -2727.5, "basalt")
    P.box("목바닥", -1340, -1300, -186, -176, -2752, -2728, "basalt")
    stair(P, [(-1320, -2728, -150), (-1320, -2822, -196)], 26, "stoneD", deep=9, edge=2)
    for a, b, h in ((-2796, -2770, -186), (-2770, -2752, -172)):
        P.box("계단속", -1332, -1308, -196, h, a, b, "basalt")
    F = Floor(GATE)
    P.group = "바 벽"
    rock(P, F, [("z", x0, 1, z0, z1, "A B Am"), ("z", x1, -1, z0, z1, "Bm A B"), ("x", z1, -1, x0, -1342, "B 5 2m"), ("x", z1, -1, -1298, x1, "4 A"), ("x", z0, 1, x0, -1356, "Bm 3"), ("x", z0, 1, -1284, x1, "3m B")], top, 9)
    P.group = "심연 문"
    zf = z0                                                                                      # 문 앞면 z -2980
    P.box("문틀", -1358, -1344, -197, -118, zf - 2, zf + 12, "obsid")
    P.box("문틀", -1296, -1282, -197, -118, zf - 2, zf + 12, "obsid")
    P.box("문틀", -1354, -1286, -124, -113, zf - 2, zf + 11, "obsid")
    P.box("문틀 안", -1346, -1343, -196, -124, zf, zf + 8, "dregs")
    P.box("문틀 안", -1297, -1294, -196, -124, zf, zf + 8, "dregs")
    for a in (-1, 1):                                                                              # 문짝 둘
        P.box("심연 문짝", *sorted((-1320 + a * .5, -1320 + a * 24)), -196, -124, zf - 1, zf + 3.4, "dregs")
        for y0, y1, q0, q1, d in ((-194, -176, 3, 21, 5), (-173, -152, 2.6, 21.6, 5.4), (-149, -127, 3.4, 21, 5)):
            P.box("문짝 켜", *sorted((-1320 + a * q0, -1320 + a * q1)), y0, y1, zf, zf + d, "obsid")
        for y0, y1, q0, q1 in ((-191, -179, 6, 7.2), (-191, -190, 7, 17), (-184.4, -183.2, 7, 14), (-170, -155, 16.6, 17.8), (-156.2, -155, 7, 17), (-166, -164.8, 5, 13), (-164.9, -159, 5, 6.2), (-146, -131, 8, 9.2), (-139, -137.8, 9, 18), (-132.2, -131, 9, 15)):
            P.box("문 글줄", *sorted((-1320 + a * q0, -1320 + a * q1)), y0, y1, zf + 5, zf + 5.7, "abyss", "Neon", hit=False)
        for y0, h, w, dz in ((-196, 30, 9, 20), (-196, 21, 8, 32), (-196, 13, 7, 43)):                 # 문 양옆 돌기둥 셋씩
            q = -1320 + a * (47 + dz * .5)
            P.box("검은 기둥", q - w / 2, q + w / 2, y0 - 1, y0 + h, zf + dz - w / 2, zf + dz + w / 2, "obsid")
            P.box("검은 기둥 금", q - w / 2 - .2, q + w / 2 + .2, y0 + h * .7, y0 + h * .7 + .8, zf + dz - w / 2 - .2, zf + dz + w / 2 + .2, "abyss", "Neon", hit=False)
            P.box("검은 기둥 받침", q - w / 2 - 1.6, q + w / 2 + 1.6, y0 - 1, y0 + 2, zf + dz - w / 2 - 1.6, zf + dz + w / 2 + 1.6, "basaltM")
    P.box("문틈", -1320.45, -1319.55, -196, -124, zf + 2, zf + 4.4, "abyss", "Neon", hit=False)
    for x, yy, lt in ((-1320, -172, 3), (-1320, -150, 5), (-1366, -168, 4), (-1274, -168, 4), (-1320, -122, 4)):
        P.put("문빛", (1, 1, 1), (x, yy, zf + 26), "abyss", "Neon", t=1, hit=False, light=[132, 116, 232, 60, lt])
    P.kit("U_Chain_Gate", -1320, -196, zf)                                                       # 문틀에 박혀 문을 가로지른 사슬 셋과 자물쇠
    P.box("문턱", -1352, -1288, -197, -195, zf, zf + 16, "basaltM")
    P.box("문턱", -1348, -1292, -195.1, -194, zf + 5, zf + 11, "obsid")
    P.group = "바 물가"
    P.box("검은 물", x0 + 8, x1 - 8, -197.3, -196.5, zf + 16, -2934, "dregs", "SmoothPlastic", t=.04, hit=False)
    P.box("검은 물", x0 + 12, x1 - 40, -197.3, -196.56, -2934, -2926, "dregs", "SmoothPlastic", t=.04, hit=False)
    for x, z, w, d, yaw, h in ((-1390, -2950, 12, 9, 20, .9), (-1366, -2944, 8, 10, -30, .7), (-1262, -2946, 13, 8, 12, .9), (-1236, -2956, 9, 9, 44, 1.2), (-1412, -2958, 9, 12, -14, 1.6), (-1296, -2950, 7, 6, 30, .6), (-1346, -2954, 6, 7, 8, .6)):
        P.put("물가 돌", (w, h * 2, d), (x, -196, z), "obsid", "Basalt", (0, yaw, 0))
    P.group = "바 바닥"
    K.plates(P, F, [(-1392, -1362, -2924, -2896, -195.7, "basaltM"), (-1358, -1338, -2922, -2898, -195.8, "basaltL"), (-1302, -1276, -2924, -2898, -195.7, "basaltM"), (-1272, -1248, -2920, -2894, -195.8, "basaltL"), (-1390, -1360, -2892, -2866, -195.8, "obsid"), (-1356, -1338, -2894, -2850, -195.7, "basaltM"), (-1302, -1278, -2894, -2852, -195.8, "basaltL"), (-1274, -1246, -2890, -2862, -195.7, "basaltM"), (-1388, -1360, -2862, -2838, -195.7, "basaltL"), (-1356, -1336, -2846, -2822, -195.8, "obsid"), (-1304, -1280, -2848, -2824, -195.7, "basaltM"), (-1276, -1248, -2858, -2834, -195.8, "obsid"), (-1336, -1304, -2848, -2818, -195.74, "basaltL"), (-1334, -1306, -2924, -2892, -195.74, "basaltL")], 1)
    updraft(P, -1320, -2870, 23, -196, 84, 74)
    for x, z in ((-1392, -2826), (-1248, -2826), (-1398, -2900), (-1242, -2900)):
        glow(P, x, -184, z, 46, 1.1, (120, 104, 200))
    for x, z, ln, s in ((-1376, -2850, 40, 1.6), (-1262, -2880, 52, 1.8), (-1290, -2930, 34, 1.5), (-1354, -2926, 46, 1.6)):
        chain(P, x, top, z, ln, s, x % 50, end="Chain_Hook" if ln > 45 else "Chain_End")


# 손 표: 등·돌·찌꺼기(지하 바닥에 놓인다)
class Deco:
    LAMPS = [(-940, -3150, 0), (-858, -3150, 0), (-1022, -3212, 0), (-772, -3222, 0), (-934, -3262, 0), (-862, -3262, 0)]


class DecoDuct:
    LAMPS = [(-926, -3012, 0), (-872, -3012, 0), (-1026, -2960, 0), (-760, -2952, 0), (-944, -2910, 0), (-796, -2866, 0), (-1006, -2870, 0), (-760, -2812, 0), (-934, -2804, 0)]


class DecoTomb:
    LAMPS = [(-1278, -2690, 0), (-1364, -2702, 0), (-1242, -2620, 0), (-1386, -2612, 0)]
    DREGS = [(-1407, -2712, 1.4, 20), (-1240, -2664, 1.3, -30), (-1390, -2546, 1.8, 50), (-1356, -2700, 1, 10)]


class DecoGate:
    DREGS = [(-1404, -2920, 2.2, 10), (-1240, -2934, 2, -40), (-1350, -2832, 1.2, 60), (-1286, -2812, 1.6, 24), (-1398, -2800, 2.4, -14), (-1236, -2790, 2, 36)]


def build(P):
    entrance(P)
    mine(P)
    forge(P)
    shaft(P)
    duct(P)
    lungs(P)
    cage(P)
    tomb(P)
    gate(P)
    for room, deco in ((FORGE, Deco), (DUCT, DecoDuct), (TOMB, DecoTomb), (GATE, DecoGate)):
        K.dress(P, Floor(room), deco)
    hang_lights(P)
