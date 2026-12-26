# -*- coding: utf-8 -*-
"""canyon_dungeon.py — 제니스 신전 밑 던전(2026-12-26). canyon_build.py 가 유적 다음에 부른다: build(P, L).

좌표 = 월드(내리기 전). 안뜰 계단 → 우물 계단 → 가 밀린 서고 → 나 모래시계 방 → 다 빛길 방 → 라 마른 물길 → 내리막 → 마 알현실(보스룸) → 승강기 지름길.
이야기: 일을 미룬 신. 아무도 안 읽은 돌판, 다 떨어졌는데 아무도 안 뒤집은 모래시계, 물이 끊긴 물길, 기다리다 떠난 사람들의 짐, 모래에 묻힌 빈 의자.
조각상·뼈 없음. 배치는 전부 손 표. 빛길(거울)은 src/server/GeoService.luau, 문은 DoorService, 승강기는 MastLiftService 가 움직인다."""
import math

import numpy as np

import canyon_ruin
import geo_build
from canyon_ruin import SAND, column, shelf, stones, sun, tablets
from geo_build import world_boxes
from geo_props import street

geo_build.C.update({
    "flame": (255, 200, 112), "bulb": (164, 206, 200), "dA": (112, 106, 96), "dB": (98, 93, 86), "dC": (126, 118, 104), "dD": (88, 86, 82), "rA": (166, 112, 82), "rB": (148, 96, 70), "rC": (182, 130, 96), "rD": (134, 88, 66),
    "hA": (178, 142, 106), "hB": (160, 126, 94), "hC": (192, 156, 116), "hD": (146, 112, 84), "void": (30, 24, 20), "plank": (150, 112, 74), "plankD": (122, 88, 58), "thr": (84, 66, 58), "thrL": (108, 84, 70),
})
A, B_ = -80.0, -184.0                                                       # 윗방들 바닥 · 알현실 바닥
SLATE = ("flag", "flagL", "flagD", "flag", "flagL")
WARM = ("tS", "tM", "tL", "tM", "tD")
DARK = ("flagD", "tX", "flagD", "flag", "flagD")


def cut(P, *boxes):
    """이미 놓인 부품에서 상자(x0, x1, y0, y1, z0, z1)를 파낸다: 축에 맞은 상자는 남는 조각으로 가르고, 돌아간 것은 가운데가 안이면 뺀다"""
    for b in boxes:
        lo, hi, out = b[0::2], b[1::2], []
        w0, w1, _ = world_boxes(P.rows)
        touch = ((w1 > np.array(lo) + .02) & (w0 < np.array(hi) - .02)).all(1)
        for r, t in zip(P.rows, touch):
            if not t:
                out.append(r)
                continue
            c, m, s = r[6][:3], r[6][3:], r[5]
            half = [sum(abs(m[i * 3 + k]) * s[k] for k in range(3)) / 2 for i in range(3)]
            a, e = [c[i] - half[i] for i in range(3)], [c[i] + half[i] for i in range(3)]
            if max(abs(v) for v in m) < .9999 or sorted(round(abs(v), 3) for v in m) != [0] * 6 + [1] * 3 or r[2] != "Block":
                if not all(lo[i] < c[i] < hi[i] for i in range(3)):
                    out.append(r)
                continue
            for i in (1, 0, 2):                                              # 위아래 → x → z 순서로 남는 조각을 떼어 낸다
                for p, q in ((a[i], lo[i]), (hi[i], e[i])):
                    if q - p > .05:
                        n0, n1 = list(a), list(e)
                        n0[i], n1[i] = p, q
                        d = [n1[k] - n0[k] for k in range(3)]
                        out.append(r[:5] + [[round(sum(abs(m[k * 3 + j]) * d[k] for k in range(3)), 3) for j in range(3)], [round((n0[k] + n1[k]) / 2, 3) for k in range(3)] + m] + r[7:])
                a[i], e[i] = max(a[i], lo[i]), min(e[i], hi[i])
        P.rows = out


def pave(P, x0, x1, z0, z1, y, tone=SLATE, seed=0, mat="Slate", big=1.0):
    """돌바닥: 줄마다 폭이 다르고 이음매가 어긋난다"""
    P.box("바닥 밑", x0 - 2, x1 + 2, y - 3.4, y - .5, z0 - 2, z1 + 2, "tX", SAND)
    z, i = z0, seed
    while z < z1 - .1:
        e = z + (7, 9.4, 6.2, 8.4)[i % 4] * big
        e = z1 if z1 - e < 3 else e
        x, j = x0, i * 2
        while x < x1 - .1:
            q = x + ((9, 13, 7.6, 11, 15)[j % 5] if j != i * 2 else 5 + i * 3 % 7) * big
            q = x1 if x1 - q < 3.4 else q
            P.box("바닥 돌", x + .06, q - .06, y - 1.6, y - (j * 2 + i) % 4 * .05, z + .06, e - .06, tone[(j * 3 + i) % 5], mat)
            x, j = q, j + 1
        z, i = e, i + 1


def wall(P, along, at, out, a0, a1, y0, y1, holes=(), seed=0, ch=5.5, t=4.0):
    """방 안벽: 안쪽 면 = at, 두께 t 를 out 쪽으로. holes = (시작, 끝, 문 위 높이[, 문 밑]) · 문 밑 = None 이면 뚫린 굴(문틀 없음) — 문 자리는 비우고 돌 문틀을 두른다"""
    p, q = sorted((at, at + t * out))
    put = lambda a, b, c, d, s: b - a > .4 and d - c > .4 and (stones(P, "안벽", a, b, c, d, p, q, s, ch) if along == "x" else stones(P, "안벽", p, q, c, d, a, b, s, ch, along="z"))  # noqa: E731
    u = a0
    for n, (h0, h1, top, *low) in enumerate(sorted(holes)):
        put(u, h0 - 1.6, y0, y1, seed + n)
        put(h0 - 1.6, h1 + 1.6, top + 1.8, y1, seed + n + 1)
        u = h1 + 1.6
        if low == [None]:
            continue
        i, o = sorted((at - .7 * out, at + (t + .4) * out))
        base = low[0] if low else y0
        for a, b, c, d in ((h0 - 1.6, h0, base - 1, top), (h1, h1 + 1.6, base - 1, top), (h0 - 2.6, h1 + 2.6, top, top + 1.8)):
            P.box("문틀", *((a, b, c, d, i, o) if along == "x" else (i, o, c, d, a, b)), "tL", SAND)
        P.box("문지방", *((h0, h1, base - 1.6, base - .03, p - .1, q + .1) if along == "x" else (p - .1, q + .1, base - 1.6, base - .03, h0, h1)), "tD", SAND)
        P.box("문틀 띠", *((h0 - 1.8, h1 + 1.8, top + .5, top + 1.2, i - .12, o + .12) if along == "x" else (i - .12, o + .12, top + .5, top + 1.2, h0 - 1.8, h1 + 1.8)), "pTeal", SAND, hit=False)
    put(u, a1, y0, y1, seed + 7)


def lid(P, x0, x1, z0, z1, y, beams=(), along="z", c="tD"):
    """천장: 큰 돌판 + 들보(자리 표). along = 들보가 뻗은 쪽"""
    P.box("천장", x0 - 3, x1 + 3, y, y + 3, z0 - 3, z1 + 3, c, SAND)
    for i, (v, w, h) in enumerate(beams):
        a = (v - w / 2, v + w / 2, y - h, y + .2, z0, z1) if along == "z" else (x0, x1, y - h, y + .2, v - w / 2, v + w / 2)
        P.box("들보", *a, WARM[i % 3], SAND)
        b = (v - w / 2 - .2, v + w / 2 + .2, y - h * .62, y - h * .4, z0 + .1, z1 - .1) if along == "z" else (x0 + .1, x1 - .1, y - h * .62, y - h * .4, v - w / 2 - .2, v + w / 2 + .2)
        P.box("들보 띠", *b, ("pTeal", "pRed", "pOch")[i % 3], SAND, hit=False)


def bands(P, x0, x1, z0, z1, rows, skip=()):
    """벽 물감 띠: rows = (아래, 위, 색). skip = 문 자리 (벽, 시작, 끝) 벽 = N S W E"""
    for y0, y1, c in rows:
        for side, a, b in (("N", x0, x1), ("S", x0, x1), ("W", z0, z1), ("E", z0, z1)):
            u = a
            for s, p, q in sorted((k for k in skip if k[0] == side), key=lambda k: k[1]) + [(side, b, b)]:
                if p - u > .5:
                    g = dict(N=(u, p, y0, y1, z0, z0 + .5), S=(u, p, y0, y1, z1 - .5, z1), W=(x0, x0 + .5, y0, y1, u, p), E=(x1 - .5, x1, y0, y1, u, p))[side]
                    P.box("벽 띠", *g, c, SAND, hit=False)
                u = q


def torch(P, x, y, z, face, r=40, b=2.0):
    """벽 횃불 접시(face = 벽이 있는 쪽 N S W E)"""
    P.push(x, y, z, {"N": 0, "S": 180, "W": 90, "E": -90}[face])             # 벽 = -z
    P.box("횃불 판", -1.1, 1.1, -2.2, 2.2, 0, .5, "brzD", "Metal", hit=False)
    P.put("횃불 팔", (.6, .6, 3), (0, -.6, 1.6), "brzD", "Metal", (-22, 0, 0), hit=False)
    for w, a, d, c in ((1.3, .2, .8, "brzD"), (2.1, .8, 1.5, "brz")):
        P.box("횃불 접시", -w / 2, w / 2, a, d, 3 - w / 2, 3 + w / 2, c, "Metal", hit=False)
    P.put("횃불", (.9, 1, .9), (0, 2, 3), "flame", "Neon", (0, 20, 0), hit=False, light=[255, 214, 164, r, b], fire=[4, 7])
    P.pop()


def bowl(P, x, z, top, y, r=58, b=2.2):
    """천장에서 사슬로 매단 청동 불접시"""
    k, h = 0, top
    while h > y + 5.4:
        P.box("사슬", x - (.5 if k % 2 else .16), x + (.5 if k % 2 else .16), h - 2, h, z - (.16 if k % 2 else .5), z + (.16 if k % 2 else .5), "brzD", "Metal", hit=False)
        h, k = h - 1.8, k + 1
    P.box("불접시 고리", x - .9, x + .9, y + 4.6, y + 5.6, z - .9, z + .9, "brz", "Metal", hit=False)
    for a, c in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        P.put("불접시 줄", (.3, 5.6, .3), (x + a * 1.5, y + 2.4, z + c * 1.5), "brzD", "Metal", (-c * 32, 0, a * 32), hit=False)
    for w, a, d, m in ((4.4, -1.8, -.9, "brzD"), (6.4, -1, -.1, "brz"), (7.4, -.2, .5, "brzD")):
        P.box("불접시", x - w / 2, x + w / 2, y + a, y + d, z - w / 2, z + w / 2, m, "Metal", hit=False)
    P.put("불", (3, 1.4, 3), (x, y + 1, z), "flame", "Neon", (0, 24, 0), hit=False, light=[255, 216, 168, r, b], fire=[8, 10])


def flight(P, along, u0, s, n, a, b, y, rise=1.0, tread=1.9, head=15, walls=(1, 1), solid=2.6, roof=True):
    """곧은 계단: u0 에서 s(±1) 쪽으로 n 단 내려간다. a..b = 폭. walls = (a 쪽, b 쪽) 벽을 세우나. 끝 자리와 높이를 돌려준다"""
    bx = lambda nm, p, q, c, d, e, f, col, **kw: P.box(nm, *((*sorted((p, q)), c, d, e, f) if along == "x" else (e, f, c, d, *sorted((p, q)))), col, SAND, **kw)  # noqa: E731
    for i in range(n):
        t = y - rise * (i + 1)
        bx("계단", u0 + s * tread * i, u0 + s * (tread * (i + 1) + .4), t - solid, t - i % 3 * .02, a, b, WARM[(i * 2) % 5])
    for i in range(0, n, 5):
        m = min(5, n - i)
        p, q = u0 + s * tread * i, u0 + s * tread * (i + m)
        hi, lo = y - rise * i, y - rise * (i + m)
        for on, c, d in ((walls[0], a - 3, a), (walls[1], b, b + 3)):
            if on:
                e = sorted((p, q))
                if along == "x":
                    stones(P, "계단 벽", *e, lo - 2, hi + head, c, d, i, 5.5)
                else:
                    stones(P, "계단 벽", c, d, lo - 2, hi + head, *e, i, 5.5, along="z")
        if roof:
            bx("계단 천장", p, q, hi + head - 2.4, hi + head + 4.4, a - 1, b + 1, ("tD", "tM")[i // 5 % 2])
    return u0 + s * tread * n, y - rise * n


def hall(P, along, a0, a1, b0, b1, y, h, seed=0, lamps=()):
    """복도: 바닥 · 양 벽 · 천장. along = 뻗은 쪽, b = 폭"""
    g = (a0, a1, b0, b1) if along == "x" else (b0, b1, a0, a1)
    pave(P, *g, y, WARM, seed, SAND)
    for v, o in ((b0, -1), (b1, 1)):
        wall(P, along, v, o, a0, a1, y - 1, y + h, seed=seed + o, t=3)
    P.box("복도 천장", *((g[0], g[1], y + h, y + h + 2.4, g[2] - 2, g[3] + 2) if along == "x" else (g[0] - 2, g[1] + 2, y + h, y + h + 2.4, g[2], g[3])), "tD", SAND)
    for v, side in lamps:
        torch(P, *((v, y + 8, b0 if side == "N" else b1) if along == "x" else (b0 if side == "W" else b1, y + 8, v)), side, 30, 1.6)


def gate(P, name, x, y, z, yaw, w, h, lever, text, **attr):
    """사람마다 열리는 돌문(앞 = -z, 벽 속으로 올라간다). lever = 누르는 자리(월드 x y z). 해 문양 = 빛을 받는 자리"""
    P.model(name, ["OwnDoor"], DoorId=name, Rise=h - .6)
    P.push(x, y, z, yaw)
    for s in (-1, 1):
        P.box("돌문", *sorted((s * .05, s * w / 2)), .1, h, -1, 1, "tX", "Slate")
        for a, b, c, d in ((.3, w / 2 - .2, .6, 1.8), (.3, w / 2 - .2, h - 2, h - .8), (.3, 1.2, 1.8, h - 2), (w / 2 - 1.1, w / 2 - .2, 1.8, h - 2)):
            P.box("돌문 띠", *sorted((s * a, s * b)), c, d, -1.25, 1.25, "brz", "Metal", hit=False)
    P.box("해 문양 판", -2.4, 2.4, 4.6, 9.4, -1.3, 1.3, "pOch", SAND, hit=False)
    for i in range(8):
        q = math.radians(i * 45)
        P.put("해 문양 살", (.5, 1.7, 2.8), (3.5 * math.sin(q), 7 + 3.5 * math.cos(q), 0), "brz", "Metal", (0, 0, -i * 45), hit=False)
    P.pop()
    P.group = "문 손잡이"
    P.put("손잡이", (1.2, 1.2, 1.2), lever, "pOch", "SmoothPlastic", t=1.0, hit=False, tags=["DoorLever"], attr=dict(DoorId=name, Text=text, **attr))


def drift(P, *rows, c="sand"):
    """쌓인 모래: (x0, x1, z0, z1, 바닥, 윗면) — 판 하나하나 손으로. 아래로 갈수록 넓게 겹쳐 걸어 오를 수 있게 1.3 넘지 않는 턱"""
    for i, (x0, x1, z0, z1, y0, y1) in enumerate(rows):
        P.box("모래 더미", x0, x1, y0, y1 + i % 3 * .03, z0, z1, c if i % 4 != 3 else "sandR", "Sand")


# ================================================================ 들머리: 안뜰 계단 → 우물 계단
WX, WZ, HALF, CORE = 3274, -354, 19, 6.5


def entrance(P):
    P.group = "들머리"
    for s in (-1, 1):                                                        # 뜰의 난간(북쪽만 열림)
        P.box("난간", *sorted((3242 + s * 7, 3242 + s * 8.6)), 2, 6.6, -365.4, -338.4, "tS", SAND)
        P.box("난간 덮개", *sorted((3242 + s * 6.7, 3242 + s * 9)), 6.5, 7.5, -366, -338, "tL", SAND)
        P.box("난간 기둥", *sorted((3242 + s * 6.4, 3242 + s * 9.4)), 2, 9.4, -368.6, -365.2, "tM", SAND)
        street(P, "O_Brazier_Stand", 3242 + s * 7.9, 9.4, -366.9)
    P.box("난간", 3234, 3250, 2, 6.6, -340, -338.4, "tM", SAND)
    P.box("난간 덮개", 3233.6, 3250.4, 6.5, 7.6, -340.4, -338, "tL", SAND)
    P.box("덮은 돌", 3233.4, 3250.6, .8, 3.9, -340, -320.4, "tD", SAND)
    for i in range(4):                                                       # 계단 옆벽(뜰 바닥 밑)
        a, b = -364 + i * 7.6, -364 + (i + 1) * 7.6
        for x0, x1 in ((3232, 3235), (3249, 3252)):
            stones(P, "계단 벽", x0, x1, -4 - i * 5.4 - 4, 3.6 if i < 3 else 1.2, a, b, i, 5.4, along="z")
    z, y = flight(P, "z", -364, 1, 21, 3235, 3249, 4.0, 1.0, 1.45, walls=(0, 0), roof=False)
    pave(P, 3235, 3267, z, -321.6, y, WARM, 1, SAND)
    wall(P, "x", -321.6, 1, 3235, 3267, y - 1, .8, seed=1, t=3)
    wall(P, "z", 3235, -1, z - .3, -321.6, y - 1, .8, seed=2, t=3)
    wall(P, "z", 3267, 1, -331, -321.6, y - 1, .8, seed=3, t=3)
    P.box("들머리 천장", 3232, 3270, .7, 3, -331.6, -319, "tD", SAND)
    torch(P, 3242, y + 8, -321.6, "S", 34)

    P.group = "우물"
    x0, x1, z0, z1, top = WX - HALF, WX + HALF, WZ - HALF, WZ + HALF, -2.6
    wall(P, "x", z0, -1, x0 - 3, x1 + 3, A - 1, top, [(3258, 3272, A + 14)], 0)
    wall(P, "x", z1, 1, x0 - 3, x1 + 3, A - 1, top, [(3256.6, 3266.4, y + 12, y)], 2)
    for a, b in ((A - 1, y - 1),):                                           # 남벽의 들어오는 문 밑
        stones(P, "안벽", 3255, 3268, a, b, z1, z1 + 4, 5, 5.5)
    wall(P, "z", x0, -1, z0, z1, A - 1, top, [(-371.5, -362.5, A + 12)], 1)
    wall(P, "z", x1, 1, z0, z1, A - 1, top, (), 3)
    lid(P, x0, x1, z0, z1, top, ((WX - 9, 3, 3), (WX + 9, 3, 3)))
    pave(P, x0, x1, z0, z1, A, SLATE, 2)
    at = {"SW": (x0, WX - CORE, WZ + CORE, z1), "NW": (x0, WX - CORE, z0, WZ - CORE), "NE": (WX + CORE, x1, z0, WZ - CORE), "SE": (WX + CORE, x1, WZ + CORE, z1)}
    P.box("층계참", *at["SW"][:2], y - 2.2, y, *at["SW"][2:], "tM", SAND)
    for i, (side, end) in enumerate((("W", "NW"), ("N", "NE"), ("E", "SE"), ("S", "SW"), ("W", "NW"), ("N", "NE"), ("E", "SE"))):
        along, u, s, a, b = {"W": ("z", WZ + CORE, -1, x0, WX - CORE), "N": ("x", WX - CORE, 1, z0, WZ - CORE), "E": ("z", WZ - CORE, 1, WX + CORE, x1), "S": ("x", WX + CORE, -1, WZ + CORE, z1)}[side]
        last = i == 6
        for k in range(9):                                                   # 아홉 단: 마지막 단이 다음 층계참
            t = y - 1.0 * (k + 1)
            p, q = sorted((u + s * 13 / 9 * k, u + s * (13 / 9 * (k + 1) + .4)))
            low = A - 1 if last else t - 2.2
            P.box("우물 단", *((p, q, low, t, a, b) if along == "x" else (a, b, low, t, p, q)), WARM[(k * 2 + i) % 5], SAND)
            e = (b if side in "WN" else a)                                   # 안쪽 난간(단마다 한 토막)
            g = (e - .9, e) if side in "WN" else (e, e + .9)
            P.box("우물 난간", *((p, q - .4 * (s > 0), t - 1, t + 3.2, *g) if along == "x" else (*g, t - 1, t + 3.2, p, q)), ("tL", "tS")[k % 2], SAND)
        y -= 9.0
        if not last:
            P.box("층계참", *at[end][:2], y - 2.2, y, *at[end][2:], WARM[i % 3], SAND)
    for sx in (-1, 1):                                                       # 가운데 네 기둥
        for sz in (-1, 1):
            P.box("우물 기둥", *sorted((WX + sx * (CORE - 1.6), WX + sx * (CORE + .6))), A - 1, top, *sorted((WZ + sz * (CORE - 1.6), WZ + sz * (CORE + .6))), "tL", SAND)
            for h in (-70, -48, -26):
                P.box("우물 기둥 띠", *sorted((WX + sx * (CORE - 1.9), WX + sx * (CORE + .9))), h, h + 1.6, *sorted((WZ + sz * (CORE - 1.9), WZ + sz * (CORE + .9))), "pTeal", SAND, hit=False)
    bowl(P, WX, WZ, top, -34, 46, 2)
    bowl(P, WX, WZ, -35.6, -62, 46, 2)                                      # 위 접시 바닥에서 이어 내린다
    drift(P, (3268.6, 3279.6, -359.6, -348.4, A - .4, A + .7), (3269.8, 3277.6, -358, -350.4, A, A + 1.7), (3271.4, 3275.8, -356.4, -352, A, A + 2.6))
    torch(P, 3283, A + 8, z0, "N", 34)
    P.box("문 사이 바닥", 3258, 3272, A - 1.6, A - .02, -380.2, -376.8, "tM", SAND)   # 우물과 서고 사이
    for a, b, c, d in ((3255, 3258, A - 1, A + 15), (3272, 3275, A - 1, A + 15), (3255, 3275, A + 14, A + 16)):
        P.box("문 사이", a, b, c, d, -381, -376, "tM", SAND)


# ================================================================ 가 밀린 서고
def archive(P):
    P.group = "가 밀린 서고"
    x0, x1, z0, z1, top = 3128, 3320, -528, -384, -36.0
    pave(P, x0, x1, z0, z1, A, SLATE, 0)
    wall(P, "x", z0, -1, x0 - 4, x1 + 4, A - 1, top, (), 0)
    wall(P, "x", z1, 1, x0 - 4, x1 + 4, A - 1, top, [(3258, 3272, A + 14)], 1)
    wall(P, "z", x0, -1, z0, z1, A - 1, top, (), 2)
    wall(P, "z", x1, 1, z0, z1, A - 1, top, [(-508, -492, A + 15)], 3)
    lid(P, x0, x1, z0, z1, top, ((3152, 5, 4), (3184, 5, 4), (3216, 5, 4), (3248, 5, 4), (3280, 5, 4), (3304, 5, 4)))
    P.push(0, A, 0)
    # 벽 책장(두 층): 북벽 · 서벽 · 남벽. 비어 있는 칸은 표대로
    for x, w, g in ((3141, 24, ((1, .2, .5),)), (3166, 24, ()), (3191, 24, ((3, .6, .9),)), (3216, 24, ((0, .1, .4), (2, .7, 1))), (3241, 24, ()), (3266, 24, ((2, .2, .45),)), (3291, 24, ((1, .5, .8),))):
        shelf(P, x, z0 + .4, 180, w, g)
        P.push(0, 19.7, 0)
        shelf(P, x, z0 + .4, 180, w, ((3, 0, .3), (1, .6, .8)) if x % 2 else ((2, .3, .6),))
        P.pop()
    for z, g in ((-512, ()), (-488, ((1, .3, .7),)), (-464, ((0, 0, .4),)), (-440, ()), (-416, ((3, .5, 1), (2, .5, .8)))):
        shelf(P, x0 + .4, z, -90, 22, g)
        P.push(0, 19.7, 0)
        shelf(P, x0 + .4, z, -90, 22, ((0, .4, .6),))
        P.pop()
    for x, g in ((3150, ()), (3176, ((1, .1, .4),)), (3202, ((3, .2, .6),)), (3228, ()), (3302, ((0, .5, .9),))):
        shelf(P, x, z1 - .4, 0, 22, g)
    # 방 가운데 책장 줄(등을 맞댄 둘): 들어오면 책장 골목, 돌아가면 돌판의 산
    for x, z, w in ((3246, -412, 26), (3284, -412, 26), (3246, -446, 20), (3300, -452, 26)):
        shelf(P, x - .1, z, 90, w, ((1, .3, .5),))
        shelf(P, x + .1, z, -90, w, ((2, .6, .9),))
    for x, z in ((3208, -426), (3208, -504)):
        shelf(P, x, z - .1, 0, 24, ((0, .2, .4),))
        shelf(P, x, z + .1, 180, 24, ((3, .1, .4),))
    # 받을 것 접시(넘침)와 끝낸 것 접시(하나)
    for x, z, w in ((3178, -468, 44), (3262, -478, 16)):
        P.box("접시", x - w / 2, x + w / 2, -.5, 1.0, z - w * .4, z + w * .4, "tD", SAND)
        P.box("접시 테", x - w / 2 + 1, x + w / 2 - 1, .9, 1.3, z - w * .4 + 1, z + w * .4 - 1, "brz", "Metal")
    P.push(0, 1.3, 0)
    for x, z, yaw, hs in ((3160, -481, 0, (9, 16, 24, 19, 28, 14, 20, 8, 11)), (3159, -477, 0, (14, 26, 33, 41, 30, 38, 25, 17, 9)), (3161, -473, 0, (20, 37, 46, 52, 44, 49, 31, 22, 12)), (3160, -469, 0, (26, 41, 55, 60, 57, 46, 39, 24, 15)),
                          (3161, -465, 0, (17, 34, 50, 56, 61, 48, 28, 20, 10)), (3160, -461, 0, (11, 22, 38, 43, 36, 42, 26, 13, 7)), (3162, -457, 0, (6, 15, 21, 29, 18, 24, 12, 9))):
        tablets(P, x, z, 0, *hs, yaw=yaw)
    P.push(3262, 0, -478)
    tablets(P, 0, 0, 0, 1)
    P.pop()
    P.pop()
    for i in range(12):                                                      # 돌판 산에 걸친 사다리
        P.put("사다리 칸", (5, .5, .8), (3179, 2.4 + i * 2.1, -444.6 - i * .98), "plank", "Wood", hit=False)
    for s in (-2.6, 2.6):
        P.put("사다리", (.8, 29, .8), (3179 + s, 13.4, -449.7), "plankD", "Wood", (-25, 0, 0))
    for x, z, yaw, hs in ((3218, -466, 12, (7, 13, 5)), (3224, -488, -20, (16, 9)), (3148, -500, 0, (12, 22, 8)), (3150, -436, 90, (18, 10, 14)), (3296, -514, 0, (9, 15, 6)), (3262, -515, 0, (21, 12)), (3308, -430, 90, (14, 6, 19)),
                          (3222, -396, 0, (10, 17)), (3305, -398, 90, (8, 13)), (3278, -440, 90, (5, 11)), (3190, -408, 0, (15, 24, 11)), (3160, -404, 0, (9, 13, 19))):
        tablets(P, x, z, 0, *hs, yaw=yaw)
    for x, z, t in ((3230, -474, 20), (3214, -482, -34), (3256, -462, 8), (3199, -492, 50), (3240, -500, -12)):   # 흘러내린 낱장
        P.put("흘린 돌판", (3.4, .5, 2.4), (x, .3, z), "tab", "Slate", (3, t, -4), hit=False)
    # 서기 책상
    P.box("서기 책상", 3270, 3284, 3.4, 4.4, -494, -487, "tL", SAND)
    for x in (3271, 3281):
        P.box("서기 책상 다리", x, x + 2, 0, 3.4, -493, -488, "tD", SAND)
    P.box("방석", 3275, 3279, 0, .9, -485.4, -481.6, "clothR", "Fabric", hit=False)
    P.kit("Z_Lantern_Floor", 3282, 4.4, -490, 0, .8)
    tablets(P, 3273, -491, 4.4, 5)
    for x, z in ((3238, -390), (3196, -440), (3140, -452), (3290, -470), (3236, -512), (3300, -486)):
        P.kit("Z_Lantern_Floor", x, 0, z, 0, 1.1)
    P.pop()
    for x, z in ((3265, -430), (3265, -492), (3184, -430), (3172, -505)):
        bowl(P, x, z, top, -54, 56, 2)
    torch(P, x1, A + 9, -478, "E", 40)
    hall(P, "x", 3324, 3364, -508, -492, A, 16, 0, ((3344, "N"),))


# ================================================================ 나 모래시계 방
def glass(P, x, y, z, s):
    """작은 모래시계: 위는 비고 아래만 찼다"""
    for a, b, w, c, m, t in ((0, .5, 1.5, "brzD", "Metal", 0), (.5, 1.2, 1.0, "pOch", "Sand", 0), (.5, 1.7, 1.2, "tL", "Glass", .6), (1.7, 2.1, .5, "tL", "Glass", .5), (2.1, 3.3, 1.2, "tL", "Glass", .6), (3.3, 3.8, 1.5, "brzD", "Metal", 0)):
        P.box("작은 모래시계", x - w * s / 2, x + w * s / 2, y + a * s, y + b * s, z - w * s / 2, z + w * s / 2, c, m, t=t, hit=False)


def hourglass(P):
    P.group = "나 모래시계 방"
    x0, x1, z0, z1, top = 3368, 3560, -528, -384, -26.0
    pave(P, x0, x1, z0, z1, A, WARM, 1, SAND)
    wall(P, "x", z0, -1, x0 - 4, x1 + 4, A - 1, top, (), 2)
    wall(P, "x", z1, 1, x0 - 4, x1 + 4, A - 1, top, [(3528, 3544, A + 15)], 0)
    wall(P, "z", x0, -1, z0, z1, A - 1, top, [(-508, -492, A + 15)], 1)
    wall(P, "z", x1, 1, z0, z1, A - 1, top, (), 3)
    lid(P, x0, x1, z0, z1, top, ((-506, 5, 4), (-406, 5, 4)), "x")
    bands(P, x0, x1, z0, z1, ((A, A + 3, "tX"), (A + 38, A + 39.2, "pOch"), (A + 39.6, A + 43, "pRed")), (("W", -511, -489), ("S", 3525, 3547)))
    cx, cz = 3464, -456
    P.push(cx, A, cz)
    for i, (w, h) in enumerate(((27, 1.0), (24.6, 2.0), (22, 3.0))):
        P.box("시계 단", -w, w, -1, h, -w, w, WARM[i], SAND)
    for h, w, c in ((3, 19, "brzD"), (4.6, 17.6, "brz"), (47.4, 17.6, "brz"), (49, 19, "brzD")):
        P.box("시계 판", -w, w, h, h + 1.7, -w, w, c, "Metal")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for w, a, b, c in ((1.5, 6.2, 47.5, "brz"), (2.1, 6.2, 9, "brzD"), (2.0, 25.6, 28.4, "brzD"), (2.1, 44.8, 47.5, "brzD")):
                P.box("시계 기둥", sx * 15.4 - w, sx * 15.4 + w, a, b, sz * 15.4 - w, sz * 15.4 + w, c, "Metal")
    # 유리통: 아래 여섯 켜, 목, 위 여섯 켜. 모래는 다 내려와 있다
    bulb = ((6.3, 9, 9.6), (9, 13, 12), (13, 17.4, 12.4), (17.4, 20.8, 10.6), (20.8, 23.4, 7.4), (23.4, 25.6, 4.4))
    for a, b, w in bulb + ((25.6, 28.2, 2.2),) + tuple((53.8 - b, 53.8 - a, w) for a, b, w in bulb):
        P.box("유리통", -w, w, a, b, -w, w, "bulb", "SmoothPlastic", t=.62)
    for a, b, w in ((6.3, 8.9, 9), (8.9, 12.8, 11.3), (12.8, 15.4, 11.4), (15.4, 17.2, 8.2), (17.2, 18.6, 4.6), (18.6, 19.6, 2)):
        P.box("다 떨어진 모래", -w, w, a, b, -w, w, "sand", "Sand", hit=False)
    # 바닥 눈금 스물넷(손 표: 길고 짧은 것)
    for i in range(24):
        q, l = math.radians(i * 15), 9 if i % 6 == 0 else 6 if i % 3 == 0 else 3.6
        r = 42 - l / 2
        P.put("바닥 눈금", (1.7 if i % 6 == 0 else 1.0, .6, l), (r * math.sin(q), -.2, r * math.cos(q)), "brz" if i % 3 == 0 else "brzD", "Metal", (0, i * 15, 0), hit=False)
    P.pop()
    # 깨진 곳에서 샌 모래(남서)와 구석에 몰린 모래
    drift(P, (3436, 3462, -440, -418, A - .4, A + .6), (3440, 3458, -441, -424, A, A + 1.6), (3444, 3456, -442, -429, A, A + 2.7),
          (3368, 3398, -414, -384, A - .4, A + .8), (3368, 3390, -408, -384, A, A + 1.9), (3368, 3384, -400, -384, A, A + 3), (3368, 3377, -394, -384, A, A + 4.2),
          (3530, 3560, -528, -500, A - .4, A + .7), (3538, 3560, -528, -507, A, A + 1.8), (3546, 3560, -528, -514, A, A + 3), (3552, 3560, -528, -519, A, A + 4.1))
    # 벽감 여섯: 기한이 지난 작은 모래시계들
    for x, z, yaw, w, row in ((3400, z0, 0, 26, (2.0, 1.5, 2.3, 1.7)), (3440, z0, 0, 26, (1.6, 2.2, 1.4, 2.0)), (3488, z0, 0, 26, (2.2, 1.8, 1.5)), (x1, -470, -90, 26, (1.7, 2.1, 1.6, 2.4)), (x1, -426, -90, 26, (2.3, 1.5, 1.9)),
                              (3420, z1, 180, 26, (1.8, 2.4, 1.6, 2.0)), (3476, z1, 180, 26, (2.1, 1.6, 2.2))):
        P.push(x, A, z, yaw)
        P.box("벽 선반", -w / 2, w / 2, 0, 5, 0, 5, "tD", SAND)
        P.box("벽 선반 덮개", -w / 2 - .6, w / 2 + .6, 5, 6, 0, 5.8, "tL", SAND)
        P.box("벽 선반", -w / 2, w / 2, 15.4, 16.6, 0, 4.6, "tS", SAND)
        for s in (-1, 1):
            P.box("벽 선반 기둥", *sorted((s * w / 2, s * (w / 2 - 1.8))), 6, 15.4, .1, 4.4, "tM", SAND)
        for lift, sh in ((6, 0), (16.6, 1)):
            for i, s in enumerate(row):
                glass(P, -w / 2 + 4.4 + i * (w - 8.8) / max(1, len(row) - 1) + sh * .8, lift, 2.5, s * (.9 if sh else 1))
        P.pop()
    for x, z, j in ((3384, -520, 0), (3384, -470, 1), (3384, -430, 2), (3552, -392, 1), (3514, -520, 2)):
        column(P, x, z, A, 53, 3.6, j, paint=("pRed", "pOch"))
    for x, z in ((3412, -500), (3520, -500), (3412, -410), (3516, -412)):
        bowl(P, x, z, top, -50, 58, 2.1)
    for x, z in ((3432, -484), (3500, -430), (3536, -470)):
        P.kit("Z_Lantern_Floor", x, A, z, 0, 1.1)
    hall(P, "z", -380, -340, 3528, 3544, A, 16, 2, ((-360, "E"),))


# ================================================================ 다 빛길 방
BEAM = A + 7
MIRROR = [(3440, -308, 45), (3440, -244, 90), (3528, -244, 0), (3528, -192, 135)]     # x, z, 처음 각도. 맞는 각도 135 · 135 · 135 · 45


def light(P):
    P.group = "다 빛길 방"
    x0, x1, z0, z1, top = 3368, 3560, -336, -168, -36.0
    pave(P, x0, x1, z0, z1, A, DARK, 3)
    wall(P, "x", z0, -1, x0 - 4, x1 + 4, A - 1, top, [(3528, 3544, A + 15)], 1)
    wall(P, "x", z1, 1, x0 - 4, x1 + 4, A - 1, top, (), 2)
    wall(P, "z", x0, -1, z0, z1, A - 1, top, [(-200, -184, A + 15)], 0)
    wall(P, "z", x1, 1, z0, z1, A - 1, top, (), 3)
    lid(P, x0, x1, z0, z1, top, ((3392, 4.4, 4), (3424, 4.4, 4), (3456, 4.4, 4), (3488, 4.4, 4), (3520, 4.4, 4)), c="tX")
    bands(P, x0, x1, z0, z1, ((A, A + 3, "tX"), (A + 26, A + 29, "pTeal"), (A + 29.4, A + 30.4, "pOch")), (("N", 3525, 3547), ("W", -203, -181)))
    # 빛이 드는 곳: 서벽의 청동 해 구멍
    P.push(x0, BEAM, -308, -90)
    for w, d, c, m in ((6, 1.2, "tL", SAND), (4.6, 1.8, "brz", "Metal"), (3.2, 2.2, "brzD", "Metal")):
        P.box("해 구멍", -w, w, -w, w, 0, d, c, m)
    P.box("해 구멍 빛", -1.5, 1.5, -1.5, 1.5, 2.1, 2.5, "pOch", "Neon", hit=False, tags=["LightSource"], light=[255, 226, 160, 34, 2])
    P.pop()
    for i, (x, z, yaw) in enumerate(MIRROR, 1):                              # 받침(안 돎) · 거울(돎)
        P.group = "다 빛길 방"
        P.push(x, A, z)
        for w, a, b, c, m in ((4.6, -.5, .7, "tD", SAND), (3.4, .6, 1.6, "tL", SAND), (1.3, 1.5, 3.2, "brzD", "Metal"), (2.2, 3.1, 3.7, "brz", "Metal")):
            P.box("거울 받침", -w, w, a, b, -w, w, c, m)
        for k in range(8):
            q = math.radians(k * 45)
            P.put("거울 눈금", (.5, .3, 1.6), (4 * math.sin(q), .75, 4 * math.cos(q)), "brz", "Metal", (0, k * 45, 0), hit=False)
        P.model("거울%d" % i, ["LightMirror"])
        P.push(0, 0, 0, yaw)
        P.box("거울면", -2.9, 2.9, 4.4, 9.6, -.3, .3, "flagL", "Glass")
        for a, b, c, d in ((-3.6, 3.6, 3.7, 4.5), (-3.6, 3.6, 9.5, 10.3), (-3.6, -2.8, 4.5, 9.5), (2.8, 3.6, 4.5, 9.5)):
            P.box("거울 테", a, b, c, d, -.6, .6, "brz", "Metal")
        P.pop()
        P.pop()
    P.group = "다 빛길 방"
    for j, (x, z) in enumerate(((3404, -276), (3484, -276), (3404, -218), (3484, -218))):
        column(P, x, z, A, 44, 3.8, j)
    for x, z, w, d, h in ((3464, -322, 3, 28, 11), (3500, -292, 30, 3, 13), (3390, -258, 20, 3, 9), (3464, -180, 3, 24, 12), (3548, -218, 24, 3, 10)):   # 낮은 가림벽: 엇나간 빛이 멈추는 곳
        stones(P, "가림벽", x - w / 2, x + w / 2, A - 1, A + h, z - d / 2, z + d / 2, int(h), 4, along="x" if w > d else "z")
        P.box("가림벽 덮개", x - w / 2 - .6, x + w / 2 + .6, A + h, A + h + 1.2, z - d / 2 - .6, z + d / 2 + .6, "tL", SAND)
    P.push(3420, 0, z1 - .3)                                                 # 남벽 해 문양
    sun(P, 0, A + 20, 0, 5, [(0, 9, 1.4), (180, 9, 1.4), (90, 7, 1.4), (30, 7, 1), (150, 7, 1), (60, 6, 1), (120, 6, 1)])
    P.pop()
    for x, z, s in ((3500, -336, "N"), (3410, -336, "N"), (3560, -270, "E"), (3368, -240, "W"), (3500, -168, "S"), (3390, -168, "S")):
        torch(P, x, A + 12, z, s, 46, 2.2)
    drift(P, (3536, 3560, -192, -168, A - .4, A + .7), (3544, 3560, -186, -168, A, A + 1.8), (3551, 3560, -179, -168, A, A + 2.9))
    gate(P, "사막_빛문", 3366, A, -192, -90, 16, 15, (3369.6, A + 5, -192), "문 열기", Need="빛", Locked=True)
    P.group = "다 빛길 방"
    P.put("빛 받는 곳", (1, 5.4, 5.4), (3367.6, BEAM, -192), "pOch", "SmoothPlastic", t=1.0, hit=False, tags=["LightGoal"])
    hall(P, "x", 3324, 3362, -200, -184, A, 16, 1, ((3344, "S"),))


# ================================================================ 라 마른 물길
def canal(P):
    P.group = "라 마른 물길"
    x0, x1, z0, z1, top = 3128, 3320, -326, -168, -38.0
    D1, D2 = A - 6, A - 12
    for i, (a, b, c, d) in enumerate(((3252, x1, z0, z1), (3154, 3252, z0, -256), (x0, 3232, -238, z1))):   # 물길 둘레의 바닥
        pave(P, a, b, c, d, A, SLATE, i)
    pave(P, 3232, 3252, -256, z1, D1, DARK, 1, big=.8)
    pave(P, 3166, 3232, -256, -238, D1, DARK, 2, big=.8)
    for i in range(6):                                                       # 서쪽으로 내려가는 물길 바닥
        P.box("물길 단", 3154 + i * 2, 3167, D2 - 1, D2 + 1.0 * (i + 1) - .02 * i, -256, -238, DARK[i % 5], "Slate")
    pave(P, x0, 3154, z0, -238, D2, DARK, 0, big=.8)
    for along, at, o, a, b, lo in (("z", 3252, 1, -256, z1, D1), ("x", -256, -1, 3154, 3252, D1), ("z", 3154, 1, z0, -256, D2), ("z", 3232, -1, -238, z1, D1), ("x", -238, 1, x0, 3232, D2)):   # 물길 옆벽
        holes = [(-232, -220)] if at == 3252 else []
        u = a
        for h0, h1 in holes + [(b, b)]:
            wall(P, along, at, o, u, h0, lo - 1, A - .1, seed=int(at) % 4, ch=3.2, t=2.4)
            g = (u, h0, A - .2, A + .8, *sorted((at - .4 * o, at + 2.6 * o))) if along == "x" else (*sorted((at - .4 * o, at + 2.6 * o)), A - .2, A + .8, u, h0)
            P.box("물길 갓돌", *g, "tL", SAND)
            g = (u, h0, A - 2.6, A - 2, *sorted((at - .4 * o, at + .1 * o))) if along == "x" else (*sorted((at - .4 * o, at + .1 * o)), A - 2.6, A - 2, u, h0)
            P.box("물 자국", *g, "pTeal", SAND, hit=False)                    # 예전 물 높이
            u = h1
    cut(P, (3249.8, 3264.2, D1 + .1, A + 2, -231.8, -220.2))
    for i in range(6):                                                       # 물길로 내려가는 단
        P.box("물길 내림단", 3252 + i * 2, 3254.2 + i * 2, D1 - 1, D1 + 1.0 * (i + 1), -231.8, -220.2, WARM[i % 5], SAND)
    for z in (-234.4, -217.6):
        P.box("내림단 기둥", 3251, 3254, A - 2, A + 4, z - 1.2, z + 1.2, "tM", SAND)
        P.box("내림단 기둥 머리", 3250.6, 3254.4, A + 4, A + 5, z - 1.6, z + 1.6, "tL", SAND)
    P.box("물길 다리", 3229, 3255, A - 2.4, A + .1, -200, -186, "tS", SAND)
    for z in (-200.6, -186.6):
        P.box("다리 난간", 3230, 3254, A, A + 2.6, z, z + 1.2, "tL", SAND)
    wall(P, "x", z0, -1, x0 - 4, x1 + 4, D2 - 1, top, [(3138, 3154, D2 + 15, D2)], 3)
    wall(P, "x", z1, 1, x0 - 4, x1 + 4, D1 - 1, top, (), 0)
    wall(P, "z", x0, -1, z0, z1, D2 - 1, top, (), 1)
    wall(P, "z", x1, 1, z0, z1, A - 1, top, [(-200, -184, A + 15)], 2)
    lid(P, x0, x1, z0, z1, top, ((-300, 5, 4), (-262, 5, 4), (-204, 5, 4)), "x")
    # 남벽의 물 나오던 자리: 청동 해 주둥이와 층진 돌
    P.push(3242, 0, z1)
    for w, h0, h1, d, c in ((13, A - 6, A + 4, 5, "tD"), (11, A + 4, A + 18, 3.4, "tM"), (12.4, A + 18, A + 20.4, 4.4, "tL")):
        P.box("물머리", -w, w, h0, h1, -d, 0, c, SAND)
    P.box("물 구멍", -4, 4, A + 5, A + 11, -3.8, -3, "tX", "Slate", hit=False)
    P.box("물 구멍 테", -5, 5, A + 3.6, A + 5, -6.4, -3, "brz", "Metal")
    P.box("물때", -3, 3, A - 5.8, A + 4, -5.4, -4.9, "pTeal", SAND, hit=False)
    P.pop()
    # 높은 물길(부러짐): 다리발 넷, 통 셋, 떨어진 통
    for j, x in enumerate((3308, 3276, 3244, 3206)):
        h = (24, 24, 24, 15)[j]
        stones(P, "물길 발", x - 3.4, x + 3.4, A - 1, A + h, -293, -283, j, 5)
        P.box("물길 발 머리", x - 4.4, x + 4.4, A + h, A + h + 1.6, -294, -282, "tL", SAND)
    for a, b in ((3291.6, x1), (3259.4, 3291.4), (3233, 3259.2)):
        P.box("물길 통", a, b, A + 25.6, A + 27.4, -293, -283, "tM", SAND)
        for z in (-293, -285.4):
            P.box("물길 통 옆", a, b, A + 27.3, A + 31, z, z + 2.4, "tS", SAND)
    P.put("떨어진 통", (24, 2, 10), (3221, A + 7.05, -288), "tM", SAND, (0, 4, 32))
    P.put("떨어진 통 옆", (22, 3.2, 2.2), (3219, A + 9.05, -283.6), "tS", SAND, (0, 4, 32))
    for x, z, s, t in ((3216, -276, 4.4, 20), (3209, -300, 3.6, 50), (3227, -302, 3, 10)):
        P.put("떨어진 돌", (s, s * .7, s * .8), (x, A + s * .3, z), "tD", SAND, (6, t, -5))
    # 말라붙은 물레(서쪽 못 가)
    P.push(3190, A, -194)
    for s in (-7, 7):
        stones(P, "물레 받침", s - 1.6, s + 1.6, -1, 15, -4, 4, 1, 4, along="z")
    P.box("물레 축", -10, 10, 13, 15, -1, 1, "plankD", "Wood")
    for k in range(12):
        q = math.radians(k * 30)
        P.put("물레 살", (1, 11.6, 1), (0, 14 + 5.8 * math.cos(q), 5.8 * math.sin(q)), "plank", "Wood", (math.degrees(q), 0, 0), hit=False)
        P.put("물레 테", (3.4, 1.2, 6.4), (0, 14 + 11.6 * math.cos(q), 11.6 * math.sin(q)), "plankD", "Wood", (math.degrees(q), 0, 0), hit=k % 3 == 0)
        P.put("물레 바가지", (4.6, 2.2, .6), (0, 14 + 12.8 * math.cos(q), 12.8 * math.sin(q)), "brzD", "Metal", (math.degrees(q), 0, 0), hit=False)
    P.pop()
    for name, x, z, s in (("Z_Jars_Row", 3146, -174, 1.1), ("Z_Jar_Big", 3166, -230, 1.2), ("Z_Jar_Big", 3171, -233, 1), ("Z_Jar_Stand", 3214, -172, 1), ("Z_Jar_Big", 3310, -176, 1.2), ("Z_Jar_Big", 3305, -174, .9)):
        from canyon_dress import put
        put(P, name, x, A, z, 180, s)
    for x, z in ((3290, -270), (3176, -270), (3140, -186), (3273, -240), (3212, -232), (3290, -316)):
        P.kit("Z_Lantern_Floor", x, A, z, 0, 1.1)
    P.kit("Z_Lantern_Floor", 3131, D2, -310, 0, 1.1)
    for x, z in ((3286, -240), (3196, -270), (3170, -214), (3141, -290)):
        bowl(P, x, z, top, -58, 60, 2.8)
    # 물길 끝: 들린 수문
    P.box("수문", 3138.4, 3153.6, D2 + 13, D2 + 22, z0 + .9, z0 + 2.1, "brzD", "Metal")
    for x in (3140, 3146, 3152):
        P.box("수문 살", x - .5, x + .5, D2 + 12.4, D2 + 22, z0 + .6, z0 + 2.4, "brz", "Metal", hit=False)
    for x in (3137, 3155):
        P.box("수문 틀", x - 1.2, x + 1.2, D2, D2 + 26, z0, z0 + 3, "tL", SAND)
    P.box("수문 들보", 3135, 3157, D2 + 24, D2 + 27, z0 - .1, z0 + 3.4, "tM", SAND)


# ================================================================ 내리막과 승강기
def descent(P):
    P.group = "내리막"
    y = A - 12
    pave(P, 3138, 3154, -333, -326, y, WARM, 1, SAND)
    z, y = flight(P, "z", -333, -1, 36, 3138, 3154, y, tread=1.9)
    P.group = "내리막 아래"
    pave(P, 3114, 3154, z - 17, z, y, WARM, 2, SAND)
    wall(P, "x", z - 17, -1, 3111, 3157, y - 1, y + 15, seed=1, t=3)
    wall(P, "z", 3154, 1, z - 17, z, y - 1, y + 15, seed=2, t=3)
    wall(P, "z", 3114, -1, z - 17, z, y - 1, y + 15, seed=3, t=3)
    wall(P, "x", z, 1, 3130, 3138, y - 1, y + 15, seed=0, t=3)
    P.box("참 천장", 3111, 3157, y + 14.6, y + 17, z - 19, z + 1, "tD", SAND)
    torch(P, 3134, y + 8, z - 17, "N", 40)
    e, y = flight(P, "z", z, 1, 27, 3114, 3130, y, tread=1.85)
    pave(P, 3114, 3138, e, -334, y, WARM, 0, SAND)
    wall(P, "z", 3114, -1, e, -334, y - 1, y + 15, seed=1, t=3)
    wall(P, "x", -334, 1, 3111, 3138, y - 1, y + 15, seed=2, t=3)
    P.box("참 천장", 3111, 3139, y + 14.6, y + 17, e - 1, -331, "tD", SAND)
    P.box("참 옆벽", 3130, 3138, y - 2, y + 15, e - 1, -350, "tM", SAND)
    torch(P, 3114, y + 8, -342, "W", 40)
    u, y = flight(P, "x", 3138, 1, int(round(y - B_)), -350, -334, y, tread=1.9)
    pave(P, u, 3196, -350, -334, B_, WARM, 2, SAND)
    for v, o in ((-350, -1), (-334, 1)):
        wall(P, "x", v, o, u, 3196, B_ - 1, B_ + 19, seed=2, t=3)
    P.box("문 앞 천장", u - 1, 3197, B_ + 18.6, B_ + 21, -352, -332, "tD", SAND)

    P.group = "지름길"
    lx, lz = 3188, -367                                                      # 승강기: 알현실 서벽 → 우물 바닥
    x0, x1, z0, z1 = 3180.6, 3195.4, lz - 7, lz + 7
    P.box("승강기 밑", x0 - 2, x1 + 2, B_ - 4, B_ - 1.4, z0 - 2, z1 + 2, "tX", SAND)
    for p, q, r, s, hole in ((x0 - 2.4, x0, z0 - 2.4, z1 + 2.4, 0), (x0, x1, z0 - 2.4, z0, 0), (x0, x1, z1, z1 + 2.4, 0)):
        stones(P, "승강기 벽", p, q, B_ - 2, A + 17, r, s, 1, 8, along="z" if q - p < 3 else "x")
    stones(P, "승강기 벽", x1, x1 + 1.4, B_ + 13, A - 1.7, z0, z1, 2, 8, along="z")
    P.box("승강기 천장", x0 - 2.4, x1 + 2.4, A + 16.6, A + 19, z0 - 2.4, z1 + 2.4, "tD", SAND)
    for z in (lz - 5.6, lz + 5.6):
        P.box("승강기 줄", lx - .3, lx + .3, B_, A + 17, z - .3, z + .3, "brzD", "Metal", hit=False)
    P.model("알현실 승강기", ["SnowMastLift"], Rise=A - B_, Speed=16)
    P.put("Call_Bottom", (1, 1, 1), (3204, B_ + 4, lz + 6.6), "tL", t=1.0, hit=False)
    P.put("Call_Top", (1, 1, 1), (3199.6, A + 4, lz + 3.8), "tL", t=1.0, hit=False)
    P.model("알현실 승강기/Sn3_MastLift")
    P.box("칸바닥", x0 + .5, x1 - .3, B_ - 1.2, B_ - .05, z0 + .4, z1 - .4, "woodD", "WoodPlanks")
    for z in (z0 + .4, z1 - 1.2):
        P.box("칸 난간", x0 + .5, x1 - .3, B_ + 2.6, B_ + 3.4, z, z + .8, "brz", "Metal")
        for x in (x0 + .9, lx, x1 - 1.2):
            P.box("칸 기둥", x - .4, x + .4, B_ - .1, B_ + 11, z, z + .8, "brzD", "Metal")
    P.box("칸 지붕", x0 + .5, x1 - .3, B_ + 11, B_ + 12, z0 + .4, z1 - .4, "brzD", "Metal")
    P.put("칸등", (1, 1, 1), (lx, B_ + 10.55, lz), "pOch", "Neon", hit=False, light=[255, 190, 120, 26, 1.8])
    P.group = "지름길"
    hall(P, "x", x1, 3251, lz - 4.5, lz + 4.5, A, 13, 1, ((3214, "N"), (3240, "S")))
    P.box("빗장 자루", 3206, 3207, A + 2.6, A + 7, lz + 3.4, lz + 4.4, "brz", "Metal")
    P.put("빗장 손잡이", (3.4, .8, .8), (3207.4, A + 6.4, lz + 3.6), "brzD", "Metal", (0, 0, 24), hit=False)
    gate(P, "사막_지름길", 3253, A, lz, 90, 9, 12, (3208, A + 5, lz + 2.8), "빗장 풀기")


# ================================================================ 마 알현실
def throne(P):
    P.group = "마 알현실"
    x0, x1, z0, z1, top = 3200, 3488, -480, -204, -104.0
    ax = -342
    for i, (a, b, c, d) in enumerate(((x0, x1, z0, -404), (x0, x1, -280, z1), (x0, 3224, -404, -280), (3428, x1, -404, -280))):
        pave(P, a, b, c, d, B_, (SLATE, SLATE, WARM, WARM)[i], i, big=1.5)
    # 가운데 모래밭(싸움터 204 × 124): 바닥과 같은 높이라 걸리지 않는다
    P.box("모래밭 밑", 3222, 3430, B_ - 3, B_ - .9, -406, -278, "sandR", "Sand")
    for i, (a, b, c, d) in enumerate(((3224, 3262, -404, -372), (3262, 3318, -404, -378), (3318, 3366, -404, -366), (3366, 3428, -404, -374), (3224, 3254, -372, -330), (3254, 3312, -378, -334), (3312, 3360, -366, -322), (3360, 3398, -374, -326),
                                      (3398, 3428, -374, -336), (3224, 3270, -330, -280), (3254, 3270, -334, -330), (3270, 3324, -334, -280), (3324, 3380, -322, -280), (3312, 3324, -334, -322), (3380, 3428, -326, -280), (3360, 3380, -326, -322), (3398, 3428, -336, -326), (3366, 3398, -326, -325.9))):
        P.box("모래밭", a, b, B_ - 2, B_ - .1 - i * 3 % 5 * .07, c, d, ("sand", "sandR", "sand")[i % 3], "Sand")
    wall(P, "x", z0, -1, x0 - 4, x1 + 4, B_ - 1, top, [(3296, 3332, B_ + 34, None)], 0, 8)
    wall(P, "x", z1, 1, x0 - 4, x1 + 4, B_ - 1, top, [(3372, 3404, B_ + 30, None)], 1, 8)
    wall(P, "z", x0, -1, z0, z1, B_ - 1, top, [(-371.5, -362.5, B_ + 12), (-350, -334, B_ + 17)], 2, 8)
    wall(P, "z", x1, 1, z0, z1, B_ - 1, top, (), 3, 8)
    lid(P, x0, x1, z0, z1, top, ((3224, 7, 7), (3270, 7, 7), (3316, 7, 7), (3362, 7, 7), (3408, 7, 7), (3454, 7, 7)))
    bands(P, x0, x1, z0, z1, ((B_, B_ + 4, "tX"), (B_ + 52, B_ + 54, "pOch"), (B_ + 54.6, B_ + 61, "pTeal"), (B_ + 61.6, B_ + 63, "pOch")), (("N", 3292, 3336), ("S", 3368, 3408), ("W", -375, -330)))
    # 굴 둘: 벽을 뚫고 드나든 자리. 안은 모래로 막혔고 모래가 방으로 쏟아져 나와 있다
    for a, b, z, s, h in ((3296, 3332, z0, -1, 34), (3372, 3404, z1, 1, 30)):
        P.box("굴 벽", a - 3, a, B_ - 1, B_ + h + 2, *sorted((z + s * 2, z + s * 44)), "void", "Slate")
        P.box("굴 벽", b, b + 3, B_ - 1, B_ + h + 2, *sorted((z + s * 2, z + s * 44)), "void", "Slate")
        P.box("굴 천장", a - 3, b + 3, B_ + h, B_ + h + 3, *sorted((z + s * 2, z + s * 44)), "void", "Slate")
        P.box("굴 끝", a - 3, b + 3, B_ - 1, B_ + h, *sorted((z + s * 42, z + s * 45)), "void", "SmoothPlastic")
        for i in range(9):                                                   # 안쪽으로 높아지는 모래
            P.box("굴 모래", a + .1 * i, b - .1 * i, B_ - .4, B_ + 1.1 + i * 1.2, *sorted((z + s * (i * 4 - 7), z + s * 43)), ("sand", "sandR")[i % 2], "Sand")
        for i, (u, v, c, d) in enumerate(((a - 2, a + 5, 25, h + 2.4), (a - 2, a + 11, h - 4, h + 2.4), (b - 7, b + 2, 22, h + 2.4), (b - 3, b + 2, 14, 22.2), (b - 14, b + 2, h - 3, h + 2.4), (a - 2, a + 2.4, 9, 25.2))):   # 들쭉날쭉 뜯긴 가장자리
            P.box("뜯긴 벽돌", u, v, B_ + c, B_ + d, *sorted((z - s * (.5 + i % 3 * .5), z + s * (5 + i % 2))), ("hA", "hB", "hC", "hD")[i % 4], SAND)
        for i, (u, v, w, t, k) in enumerate(((a - 7, 9, 7, 24, 3.4), (b + 6, 8, 9, -18, 4.2), (a + 9, 6, 5, 40, 2.6), (b - 8, 5, 6, 12, 2.4))):   # 뚫릴 때 튄 벽돌
            P.put("무너진 벽돌", (v, k, w), (u, B_ + k * .36, z - s * (9 + i * 3)), WARM[i], SAND, (5, t, -6))
    drift(P, (3286, 3342, -474, -452, B_ - .4, B_ + .6), (3364, 3412, -230, -210, B_ - .4, B_ + .6))
    # 큰 기둥 열둘(하나는 부러짐)
    for j, (x, z, broke) in enumerate(((3236, -416, 0), (3276, -416, 0), (3352, -416, 0), (3392, -416, 0), (3432, -416, 0), (3236, -268, 0), (3276, -268, 0), (3316, -268, 0), (3356, -268, 1), (3420, -268, 0), (3464, -416, 0), (3464, -268, 0))):
        column(P, x, z, B_, 24 if broke else 74, 5.6, j, bool(broke), (("pTeal", "pOch"), ("pRed", "pOch"))[j % 2])
    for t, x, z in ((74, 3336, -246), (62, 3318, -238)):                     # 부러진 기둥의 누운 토막
        for w, h in ((11, 7), (7, 11), (9.4, 9.4)):
            P.put("누운 기둥", (w, 16, h), (x, B_ + 4.6, z), WARM[int(w) % 5], SAND, (90, t, 0))
    # 신의 자리: 여섯 단, 큰 의자, 의자를 묻은 모래
    for i in range(6):
        P.box("자리 단", 3432 + i * 2.2, x1, B_ - 1, B_ + i + 1 - .02 * i, ax - 54 + i * 2, ax + 54 - i * 2, WARM[i % 3], SAND)
    y = B_ + 6
    P.push(3468, y, ax, 90)                                                  # 앞(-z) = 서쪽
    P.box("큰 의자", -13, 13, 0, 11, -8, 12, "thrL", SAND)
    P.box("큰 의자 앞띠", -13.3, 13.3, 7.6, 9.6, -8.4, 12, "pTeal", SAND, hit=False)
    P.box("큰 의자 등", -15, 15, 0, 56, 12, 18, "thr", SAND)
    for s in (-1, 1):                                                        # 등의 청동 테와 붉은 판
        P.box("의자 등 테", *sorted((s * 12.4, s * 15.4)), 0, 56, 11.2, 18.4, "brz", "Metal")
        P.box("의자 등 판", *sorted((s * 1, s * 11.6)), 12, 33, 11.6, 12.2, "pRed", SAND, hit=False)
        P.box("의자 등 줄", *sorted((s * 8.4, s * 9.4)), 12, 54, 11.3, 11.9, "brz", "Metal", hit=False)
    for w, a, b, c in ((16.6, 56, 58.4, "brz"), (14, 58.4, 61, "thrL"), (10, 61, 63.6, "brz")):
        P.box("의자 등 머리", -w, w, a, b, 11.4, 18.6, c, SAND)
    for s in (-1, 1):
        P.box("의자 팔", *sorted((s * 11.6, s * 17)), 0, 21, -9.6, 13, "thrL", SAND)
        P.box("의자 팔 덮개", *sorted((s * 11, s * 17.6)), 21, 23, -10.4, 13, "brz", "Metal")
        for h in (4, 9, 14):
            P.box("의자 팔 새김", *sorted((s * 12.6, s * 16)), h, h + 1.4, -10, -9.4, "pOch", SAND, hit=False)
    sun(P, 0, 44, 11.6, 7, [(0, 6, 1.4), (180, 6, 1.4), (90, 6, 1.4), (45, 6, 1.1), (135, 6, 1.1), (-45, 7, 1.1), (225, 7, 1.1), (-90, 12, 1.4)])
    P.pop()
    drift(P, (3440, 3476, ax - 26, ax + 20, y - 3, y + .9), (3446, 3480, ax - 20, ax + 15, y, y + 2.1), (3452, 3466, ax - 14, ax + 9, y + 2, y + 3.4), (3456, 3466, ax - 10, ax + 5, y + 3, y + 5.2),
          (3462, 3480, ax - 11.4, ax + 6, y + 10, y + 12.2), (3470, 3480, ax - 11.4, ax - 1, y + 11, y + 14))
    for s in (-1, 1):
        street(P, "O_Brazier_Stand", 3446, y, ax + s * 40)
        bowl(P, 3450, ax + s * 21, top, B_ + 40, 60, 3)
    # 기다리다 떠난 줄: 서쪽 문에서 북쪽 벽을 따라. 자리·짐·꺼진 등
    from canyon_dress import put
    for name, x, z, yaw, s in (("Z_Bedroll", 3212, -388, 90, 1), ("Z_Pack_Pile", 3210, -404, 90, .9), ("Z_Mat_Set", 3216, -440, 0, 1), ("Z_Bedroll", 3240, -462, 0, 1), ("Z_Pack_Pile", 3262, -468, 0, 1), ("Z_Mat_Set", 3278, -452, 0, 1),
                               ("Z_Jar_Big", 3224, -470, 0, 1.1), ("Z_Bedroll", 3352, -464, 0, 1), ("Z_Pack_Pile", 3376, -470, 0, .9), ("Z_Mat_Set", 3398, -456, 0, 1), ("Z_Bedroll", 3218, -300, 90, 1), ("Z_Jar_Big", 3208, -286, 0, 1.2),
                               ("Z_Pack_Pile", 3214, -236, 90, 1), ("Z_Mat_Set", 3240, -226, 0, 1)):
        put(P, name, x, B_, z, yaw, s)
    P.push(0, B_, 0)
    for x, z, yaw, hs in ((3204, -420, 90, (5, 9)), (3250, -476, 0, (7,)), (3290, -470, 0, (4, 8)), (3412, -474, 0, (11, 6)), (3444, -470, 0, (9, 15, 7)), (3476, -440, 90, (13, 20, 9)), (3480, -262, 90, (16, 8)), (3450, -214, 0, (10, 19, 12)),
                          (3258, -212, 0, (6, 12)), (3204, -262, 90, (8,))):
        tablets(P, x, z, 0, *hs, yaw=yaw)
    P.pop()
    for x, z in ((3256, -378), (3326, -384), (3396, -378), (3256, -306), (3326, -300), (3396, -306), (3224, -446), (3364, -446), (3224, -238), (3440, -238), (3440, -446), (3304, -232)):
        bowl(P, x, z, top, B_ + 30, 60, 2.6)
    for z in (-420, -300, -240):
        torch(P, x0, B_ + 11, z, "W", 44)
    for z in (-430, -254):
        torch(P, x1, B_ + 13, z, "E", 50, 2.2)
    gate(P, "사막_알현실", 3198, B_, ax, 90, 16, 17, (3191, B_ + 5, ax), "문 밀기")


def round_lid(P):
    """안뜰 옆으로 밀쳐 둔 둥근 돌 뚜껑(예전에 입구를 덮던 것)"""
    P.group = "들머리"
    x, z = 3269, -352
    for r, w, y, c, n in ((8.6, 2.6, 4.72, "tD", 16), (5.8, 3, 4.8, "tL", 12)):
        for j in range(n):
            q = math.radians(j * 360 / n)
            P.put("둥근 뚜껑", (2 * math.pi * r / n - .1, 1.6, w), (x + r * math.sin(q), y - .8, z + r * math.cos(q)), c if j % 2 else "tM", SAND, (0, j * 360 / n, 0))
    for j, t in enumerate((0, 45)):
        P.put("둥근 뚜껑 가운데", (8.4, 1.6, 8.4), (x, 4.04 + j * .04, z), "tS", SAND, (0, t, 0))
    for j in range(12):
        q = math.radians(j * 30)
        P.put("둥근 뚜껑 살", (.6, .3, 3.2), (x + 2.6 * math.sin(q), 4.9, z + 2.6 * math.cos(q)), "brz", "Metal", (0, j * 30, 0), hit=False)


VIEWS = [   # (이름, 선 자리 X Z, 볼 자리 X Z, 볼 높이, 사람, 바닥)
    ("던전1_뜰 입구", 3242, -390, 3242, -350, 0, 1, 4), ("던전1_우물 위", 3261, -338, 3278, -360, -44, 0, -17), ("던전1_우물 밑", 3260, -340, 3284, -366, -58, 0, A), ("던전1_서고 문", 3265, -390, 3265, -470, -66, 1, A),
    ("던전1_돌판 산", 3226, -446, 3178, -470, -62, 1, A), ("던전1_서고 북쪽", 3290, -500, 3170, -490, -62, 1, A), ("던전1_모래시계", 3392, -500, 3464, -456, -56, 1, A), ("던전1_모래시계 뒤", 3530, -410, 3464, -456, -56, 1, A),
    ("던전1_빛길", 3536, -324, 3440, -240, -70, 1, A), ("던전1_빛길 문", 3440, -200, 3366, -192, -70, 1, A), ("던전1_물길", 3306, -192, 3200, -240, -74, 1, A), ("던전1_물길 끝", 3190, -247, 3146, -290, -86, 1, A - 6), ("던전1_물길 위", 3268, -178, 3180, -270, -92, 0, A + 4), ("던전1_수문", 3146, -270, 3146, -326, -84, 1, A - 12),
    ("던전1_내리막", 3146, -346, 3146, -400, -118, 1, A - 18), ("던전1_알현실", 3212, -342, 3468, -342, -158, 1, B_), ("던전1_알현실 굴", 3330, -340, 3314, -480, -166, 1, B_), ("던전1_의자", 3400, -342, 3470, -342, -152, 1, B_), ("던전1_알현실 거꾸로", 3420, -320, 3210, -360, -160, 1, B_),
]
SPOTS = [("제니스 지하 던전", 3284, A, -342), ("알현실", 3214, B_, -342)]
WALK = [   # 걸어 보는 길(문 셋은 열렸다고 치고)
    [(3242, -386, 4), (3242, -364, 4), (3242, -333, -17), (3242, -326, -17), (3261, -326, -17), (3261, -341, -17)],
    [(3284, -342, A), (3262, -343, A), (3262, -366, A), (3265, -372, A), (3265, -420, A), (3265, -462, A), (3288, -474, A), (3297, -500, A), (3330, -500, A), (3384, -500, A), (3412, -492, A), (3426, -412, A), (3500, -404, A), (3536, -398, A), (3536, -330, A), (3536, -302, A), (3512, -262, A),
     (3512, -206, A), (3400, -192, A), (3372, -192, A)],
    [(3360, -192, A), (3300, -193, A), (3276, -194, A), (3276, -226, A), (3265, -226, A), (3242, -226, A - 6), (3242, -247, A - 6), (3170, -247, A - 6), (3141, -247, A - 12), (3146, -300, A - 12), (3146, -333, A - 12), (3146, -410, A - 48), (3122, -410, A - 48), (3122, -342, A - 75), (3138, -342, A - 75), (3192, -342, B_)],
    [(3204, -342, B_), (3300, -342, B_), (3410, -314, B_), (3430, -314, B_), (3452, -314, B_ + 6)],
]


def build(P, L):
    P.zone = "던전"
    cut(P, (3235, 3249, -24, 9, -364.4, -340), (3231.6, 3252.4, -30, 2.6, -365, -318), (3249, 3297, -90, 1, -378, -318))   # 뜰 바닥과 그 밑을 비운다
    old = canyon_ruin.TONE                                                   # 방마다 벽돌 색이 다르다
    for f, tone in ((entrance, None), (round_lid, None), (archive, None), (hourglass, None), (light, "dA dB dC dA dD dB dC"), (canal, "rA rB rC rA rD rB rA"), (descent, "rB rA rD rB rA rC rD"), (throne, "hA hB hC hA hD hB hC")):
        canyon_ruin.TONE = tuple(tone.split()) if tone else old
        f(P)
    canyon_ruin.TONE = old
    return []
