# -*- coding: utf-8 -*-
"""mire_deep.py — 늪지대 지하 「수렁」(2026-12-27). mire_build.py 가 부른다: build(P, S, views, spots, doors). 자리 = mire_plan_draw.py.

떨어지는 굴(1,500) → 가라앉은 호수 → 미로(뿌리 길 · 잠긴 골목 · 진흙 골) → 긴 내림길 → 막힌 벽 앞 홀 → [막힌 벽] → 히든 보스방 → [보스 뒤 문] → 더 깊이 800 → 심연 관측실.
이야기: 늪은 삼킨 것을 버리지 않는다. 똑같은 집을 줄 맞춰 세우고, 옷을 개어 걸고, 등불을 끄지 않는다. 안으로 갈수록 집이 더 기운다.
뼈·조각상 없음. 배치는 전부 손 표. 올라오는 길 = Updraft 태그(GeoView). 떨어지는 굴도 같은 태그에 Speed 를 음수로."""
import math

import numpy as np

import canyon_build as CB
import canyon_dungeon as DUN
import geo_build as B
import mire_plan_draw as M

B.C.update({
    "w0": (74, 62, 56), "w1": (62, 52, 50), "w2": (88, 74, 64), "w3": (52, 44, 46), "wD": (40, 34, 38), "fl0": (82, 68, 56), "fl1": (70, 58, 50), "fl2": (94, 79, 64), "wet": (52, 45, 42),
    "v0": (58, 50, 62), "v1": (48, 42, 54), "v2": (70, 60, 74), "v3": (38, 33, 44), "blk0": (34, 31, 40), "blk1": (28, 25, 34), "blk2": (44, 40, 52),
    "root": (96, 80, 62), "rootD": (74, 61, 48), "rootL": (122, 104, 82), "pale": (146, 136, 118), "paleD": (116, 106, 92), "pale2": (166, 156, 136), "oldw": (104, 92, 78), "oldD": (78, 68, 58), "roofG": (70, 78, 74), "roofD": (54, 61, 60),
    "lamp": (255, 204, 128), "pane": (232, 178, 104), "fung": (142, 226, 196), "fungD": (92, 150, 134), "vio": (150, 96, 226), "vioD": (84, 52, 134), "murk": (40, 58, 54), "murkD": (28, 40, 42), "iron2": (70, 68, 66), "rust": (122, 80, 54), "linen": (178, 170, 150), "linenD": (146, 138, 120), "greenC": (78, 104, 84), "starG": (255, 232, 150), "ropeP": (142, 124, 94),
})
D, U = M.DEEP, M.U
MUD, SL, WD = "Mud", "Slate", "WoodPlanks"
EARTH, VIO, BLACK = ("w0", "w1", "w2", "w3", "w0"), ("v0", "v1", "v2", "v3", "v1"), ("blk0", "blk1", "blk2", "blk1", "blk0")
# ================================================================ 벽 본보기(폭, [(시작, 끝, 앞으로, 아래 비, 위 비)]) — 앞으로 = 방 쪽(2.6 까지)
FACE = [
    (58, [(0, 17, 1.2, 0, 1), (16, 25, 2.4, 0, .58), (24, 43, .6, 0, 1), (30, 40, 1.9, .62, 1), (42, 58.2, 1.6, 0, 1), (47, 55, 2.6, .1, .34)]),
    (73, [(0, 26, .5, 0, 1), (5, 14, 2.1, 0, .4), (15, 24, 1.6, .7, 1), (25, 38, 1.9, 0, 1), (37, 60, .9, 0, 1), (44, 57, 2.5, .44, .7), (59, 73.2, 2.0, 0, .82)]),
    (47, [(0, 12, 2.2, 0, .9), (11, 33, .8, 0, 1), (18, 27, 2.4, 0, .28), (20, 31, 1.7, .5, .76), (32, 47.2, 1.4, 0, 1)]),
    (66, [(0, 21, 1.0, 0, 1), (3, 13, 2.5, .58, 1), (20, 32, 2.3, 0, .66), (31, 52, .4, 0, 1), (38, 47, 1.8, .2, .48), (51, 66.2, 1.7, 0, 1)]),
    (81, [(0, 30, 1.4, 0, 1), (8, 20, 2.6, 0, .22), (29, 41, .5, 0, 1), (40, 58, 2.1, 0, .74), (57, 81.2, .9, 0, 1), (63, 75, 2.3, .66, 1)]),
]
HANG = [[(.05, .5, .1, .44, 3.2), (.46, .9, .5, .96, 4.6), (.1, .34, .6, .86, 2)], [(.3, .94, .06, .4, 2.6), (.04, .3, .4, .9, 4), (.56, .8, .56, .84, 5.4)], [(.12, .7, .3, .74, 3.8), (.66, .98, .04, .32, 2.2), (.02, .2, .02, .28, 1.6)]]


def bank(P, along, at, out, a0, a1, y0, y1, seed=0, tone=EARTH, mat=SL, name="굴벽", ext=2):
    """흙·바위 벽: 뒤판 + 본보기대로 튀어나온 덩이. at = 안쪽 면, out = 방 바깥쪽"""
    if a1 - a0 < .4 or y1 - y0 < .4:
        return
    g = lambda a, b, c, d, e, f: (a, b, c, d, e, f) if along == "x" else (e, f, c, d, a, b)  # noqa: E731
    p, q = sorted((at, at + out * 5))
    P.box(name + " 속", *g(a0 - ext, a1 + ext, y0 - 2, y1 + 1, p, q), tone[3], mat)
    u, i = a0 - seed * 13 % 30, seed
    while u < a1:
        L, row = FACE[i % len(FACE)]
        for k, (s, e, f, lo, hi) in enumerate(row):
            if i % 2:
                s, e = L - e, L - s
            s, e = max(a0, u + s), min(a1, u + e)
            if e - s < 1.4:
                continue
            p, q = sorted((at - out * f, at + out * 1))
            P.box(name, *g(s, e, y0 + (y1 - y0) * lo - (1 if lo == 0 else 0), y0 + (y1 - y0) * hi + (.6 if hi == 1 else 0), p, q), tone[(i * 2 + k) % 5], mat if (i + k) % 3 else MUD)
        u, i = u + L, i + 1


def roof(P, x0, x1, z0, z1, y, seed=0, tone=EARTH, big=1.0, mat=SL):
    """굴 천장: 판 + 매달린 덩이"""
    P.box("굴천장", x0 - 2, x1 + 2, y, y + 5, z0 - 2, z1 + 2, tone[1], mat)
    n, m = max(1, round((x1 - x0) / (44 * big))), max(1, round((z1 - z0) / (44 * big)))
    w, d = (x1 - x0) / n, (z1 - z0) / m
    for i in range(n):
        for j in range(m):
            for k, (a, b, c, e, h) in enumerate(HANG[(i * 2 + j + seed) % 3]):
                P.box("천장 덩이", x0 + (i + a) * w, x0 + (i + b) * w, y - h * big, y + 1, z0 + (j + c) * d, z0 + (j + e) * d, tone[(i + j + k + seed) % 5], mat)


def ground(P, x0, x1, z0, z1, y, seed=0, tone=("fl0", "fl1", "fl2", "fl1", "fl0"), mat=MUD, big=1.7):
    DUN.pave(P, x0, x1, z0, z1, y, tone, seed, mat, big)


def seg(P, name, p, q, t, color, mat="Wood", t2=None, hit=False):
    """두 점을 잇는 막대(월드)"""
    p, q = np.array(p, float), np.array(q, float)
    z = (p - q) / np.linalg.norm(p - q)
    x = np.cross((0, 1, 0) if abs(z[1]) < .95 else (1, 0, 0), z)
    x /= np.linalg.norm(x)
    P.put(name, (t, t2 or t, float(np.linalg.norm(p - q)) + t * .5), (0, 0, 0), color, mat, hit=hit)
    R = np.stack([x, np.cross(z, x), z], 1)
    P.rows[-1][6] = [round(float(v), 3) for v in (p + q) / 2] + [round(float(v), 6) for v in R.reshape(9)]


def root(P, pts, t0, t1, hit=True):
    """굵은 뿌리: 꺾은점을 잇는다. 끝으로 갈수록 가늘다"""
    n = len(pts) - 1
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(1, n - 1)
        seg(P, "뿌리", pts[i], pts[i + 1], t, ("root", "rootD", "root", "rootL")[(i + int(pts[0][0])) % 4], "Wood", t * .86, hit and t > 1.6)


def fungi(P, x, y, z, face, big=1.0, lit=True):
    """벽에 붙은 넓적버섯 다섯. face = 벽이 있는 쪽 N S W E"""
    P.push(x, y, z, {"N": 0, "S": 180, "W": 90, "E": -90}[face])
    for i, (a, b, w, d) in enumerate(((0, 0, 3.2, 2.2), (2.1, 1.7, 2.2, 1.6), (-2.3, 1.2, 2.5, 1.8), (.7, 3.3, 1.7, 1.3), (-1.2, -1.6, 1.9, 1.5))):
        P.put("버섯갓", (w * big, .5 * big, d * big), (a * big, b * big, d * big / 2 - .2), "fung" if i % 2 == 0 else "fungD", "Neon" if i % 2 == 0 else "SmoothPlastic", hit=False, **(dict(light=[150, 232, 204, 30 * big, 1.5]) if i == 0 and lit else {}))
        P.put("버섯대", (w * .3 * big, .4 * big, .7 * big), (a * big, (b - .4) * big, .3), "paleD", "SmoothPlastic", hit=False)
    P.pop()


def lantern(P, x, y, z, r=34, b=1.5, hang=0):
    """꺼지지 않는 초롱(가운데 자리)"""
    if hang:
        P.box("초롱 줄", x - .1, x + .1, y + 1.6, y + hang, z - .1, z + .1, "ropeP", "Fabric", hit=False)
    for s, h, w in ((1.5, 1.5, 2.2), (-1.7, .4, 2)):
        P.box("초롱 틀", x - w / 2, x + w / 2, y + s - h / 2 + .4, y + s + .5, z - w / 2, z + w / 2, "oldD", WD, hit=False)
    P.put("초롱 불", (1.3, 2.2, 1.3), (x, y, z), "lamp", "Neon", hit=False, light=[255, 196, 118, r, b])
    for a in (-1, 1):
        for c in (-1, 1):
            P.box("초롱 살", x + a * .8 - .1, x + a * .8 + .1, y - 1.5, y + 1.3, z + c * .8 - .1, z + c * .8 + .1, "oldD", WD, hit=False)


ZIG = ((0, .17, 1.4, 1.5), (.15, .36, -1.1, 2.1), (.33, .52, .9, 2.6), (.5, .73, -1.6, 1.8), (.7, 1, .5, .9))


def crack(P, x, y, z, l, yaw, w=.5, r=40, b=1.3, up=False):
    """꺾이며 가늘어지는 금(다섯 마디 + 곁가지 둘). up = 벽을 타고 선 금(yaw = 벽을 보는 쪽)"""
    P.push(x, y, z, yaw)
    pts = [(-.4 * w, 0)] + [(k * w * 3, e * l) for _, e, k, _ in ZIG]
    lines = [(pts[i], pts[i + 1], w * ZIG[i][3]) for i in range(5)] + [(pts[2], (pts[2][0] + l * .13, pts[2][1] + l * .1), w * .8), (pts[4], (pts[4][0] - l * .12, pts[4][1] + l * .12), w * .7)]
    for i, ((a0, b0), (a1, b1), t) in enumerate(lines):
        d, L = math.degrees(math.atan2(a1 - a0, b1 - b0)), math.dist((a0, b0), (a1, b1)) + t * .6
        m, n = (a0 + a1) / 2, (b0 + b1) / 2 - l / 2
        P.put("보랏빛 금", (t, L, .5) if up else (t, .4, L), (m, n, 0) if up else (m, 0, n), "vio", "Neon", (0, 0, -d) if up else (0, d, 0), hit=False, **(dict(light=[160, 104, 236, r, b]) if i == 2 else {}))
    P.pop()


# ================================================================ 똑같은 집(앞면만). 어디에 놓아도 판자 하나까지 같다. 다른 것은 기울기와 가라앉은 깊이뿐
def house(P, x, y, z, yaw, tilt=0.0, sink=0.0, lit=True, lean=0.0):
    """(x, z) = 벽 면 가운데, 앞 = -z(yaw 0). 폭 17, 처마까지 14"""
    R, p = P.frames[-1]
    P.frames.append((R @ B.rot(lean, yaw, tilt), R @ np.array([x, y - sink, z], float) + p))
    b = lambda n, x0, x1, y0, y1, z0, z1, c, m=WD, **k: P.box(n, x0, x1, y0, y1, z0, z1, c, m, **k)  # noqa: E731
    for i, (a, c, t, k) in enumerate(((-8.5, -6.1, 13.6, 0), (-6, -2.9, 13.9, 1), (-2.8, .2, 13.5, 0), (.3, 2.6, 13.8, 2), (2.7, 5.9, 13.6, 1), (6, 8.5, 13.9, 0))):
        b("판자벽", a, c, -4, t, -1.9 - (i % 3) * .12, 1, ("oldw", "oldD", "paleD")[k])
    for a in (-8.9, 8.1):
        b("집 기둥", a, a + 1, -4, 14.6, -2.7, .6, "oldD", "Wood")
    b("집 도리", -9.4, 9.4, 13.4, 14.6, -2.9, .4, "oldD", "Wood")
    b("집 문턱", -5, 1, -.6, .5, -3.4, -1, "paleD", "Wood")
    for i, a in enumerate((-4.3, -2.75, -1.2)):
        b("집 문", a, a + 1.5, .5, 8.7 - i % 2 * .1, -2.4, -1.8, ("oldD", "rootD", "oldD")[i])
    for a in (-5, .3):
        b("문틀", a, a + .7, .5, 9.4, -2.7, -1.7, "pale")
    b("문틀", -5, 1, 8.8, 9.7, -2.8, -1.7, "pale")
    for s, h in ((13, 3.2), (-11, 6.1)):                                      # 못 열게 가로질러 박은 널
        P.put("박은 널", (7.2, .9, .4), (-2, h, -2.75), "pale2", WD, (0, 0, s), hit=False)
    b("창 틀", 2.6, 7.4, 3.6, 8.6, -2.5, -1.7, "pale")
    b("창", 3.1, 6.9, 4.1, 8.1, -2.6, -2.3, "pane" if lit else "wD", "Neon" if lit else "Glass", hit=False, **(dict(light=[255, 190, 112, 26, 1.1]) if lit else {}))
    b("창살", 4.85, 5.15, 4.1, 8.1, -2.75, -2.4, "pale", hit=False)
    b("창살", 3.1, 6.9, 5.9, 6.2, -2.75, -2.4, "pale", hit=False)
    for i, (d, h, w) in enumerate(((-4.6, 13.3, 21), (-2.9, 14.3, 20.6), (-1.2, 15.3, 20.2))):   # 처마 세 겹
        P.put("집 지붕", (w, .7, 2.4), (0, h, d), ("roofG", "roofD", "roofG")[i], WD, (-30, 0, 0))
    b("지붕마루", -10, 10, 15.6, 16.8, -.9, 1, "roofD")
    P.frames.pop()


def door(P, x, y, z, yaw, tilt=0.0, h=8.6, c="oldD"):
    """그 집의 문짝 하나(앞 = -z)"""
    for i, a in enumerate((-1.55, 0, 1.55)):
        P.push(x, y, z, yaw)
        P.put("문짝", (1.5, h - i % 2 * .15, .7), (a * math.cos(math.radians(tilt)), h / 2 + a * math.sin(math.radians(tilt)), 0), (c, "rootD", "paleD")[i % 3 if h > 8 else 0], WD, (0, 0, tilt))
        P.pop()
    P.push(x, y, z, yaw)
    for v in (1.4, h - 1.6):
        P.put("문 가로대", (4.7, .7, .4), (-(v - h / 2) * math.sin(math.radians(tilt)), h / 2 + (v - h / 2) * math.cos(math.radians(tilt)), -.5), "pale", WD, (0, 0, tilt), hit=False)
    P.put("문고리", (.5, .5, .4), (1.5, h * .48, -.55), "rust", "Metal", hit=False)
    P.pop()


def boat(P, x, y, z, yaw, tilt=8):
    """가라앉은 거룻배: 길이 22"""
    R, p = P.frames[-1]
    P.frames.append((R @ B.rot(5, yaw, tilt), R @ np.array([x, y, z], float) + p))
    P.box("배 바닥", -2.8, 2.8, 0, .7, -9, 9, "oldD", WD)
    for s in (-1, 1):
        for i, (o, h, l) in enumerate(((3, 1.2, 9.6), (3.5, 2.3, 10.4), (3.9, 3.3, 11))):
            P.put("뱃전", (.6, 1.3, l * 2), (s * o, h, 0), ("oldw", "paleD", "oldw")[i], WD, (0, 0, -s * 16))
    for q in (-1, 1):
        P.put("이물", (6.2, 3.4, .8), (0, 2.2, q * 10.2), "oldD", WD, (q * 24, 0, 0))
        P.box("뱃자리", -3.4, 3.4, 2, 2.5, q * 4 - .9, q * 4 + .9, "paleD", WD, hit=False)
    P.put("노", (.4, .4, 13), (1.4, 3.1, -1), "pale", "Wood", (4, 18, 0), hit=False)
    P.frames.pop()


def crate(P, x, y, z, yaw, s=3.0):
    P.push(x, y, z, yaw)
    P.box("짐궤", -s / 2, s / 2, 0, s * .8, -s / 2, s / 2, "oldw", WD)
    for v in (.06, .66):
        P.box("짐궤 띠", -s / 2 - .12, s / 2 + .12, s * v, s * (v + .12), -s / 2 - .12, s / 2 + .12, "paleD", WD, hit=False)
    P.pop()


def shaft(P, x0, x1, z0, z1, y0, y1, tone, seed=0, step=92, speed=None, name="", lamps=()):
    """곧은 굴: 네 벽 + 층마다 살짝 나온 테. speed = 바람(아래로는 음수)"""
    y, i = y1, seed
    while y > y0 + 1:
        a = max(y0, y - step)
        for ax, at, o, q0, q1 in (("x", z0, -1, x0, x1), ("x", z1, 1, x0, x1), ("z", x0, -1, z0, z1), ("z", x1, 1, z0, z1)):
            p, q = sorted((at, at + o * 6))
            g = (q0 - 6, q1 + 6, a, y, p, q) if ax == "x" else (p, q, a, y, q0 - 6, q1 + 6)
            P.box("굴 통벽", *g, tone[(i + (ax == "x")) % 5], SL)
            for k, (u, v, f, lo, hi) in enumerate(((.05, .42, .5, .1, .5), (.5, .93, .8, .38, .86), (.2, .66, .35, .7, .98))):
                w = q1 - q0
                p, q = sorted((at - o * f, at + o * .5))
                b = (q0 + w * u, q0 + w * v, y - (y - a) * hi, y - (y - a) * lo)
                P.box("굴 덩이", *((*b, p, q) if ax == "x" else (p, q, b[2], b[3], b[0], b[1])), tone[(i + k + int(at)) % 5], SL if k else MUD)
        y, i = a, i + 1
    if speed:
        for a, b, v in speed:
            P.put(name or "바람", (x1 - x0, b - a, z1 - z0), ((x0 + x1) / 2, (a + b) / 2, (z0 + z1) / 2), "fung", "SmoothPlastic", t=1.0, hit=False, tags=["Updraft"], attr=dict(Speed=v))
    for v, side, c in lamps:
        at = dict(N=((x0 + x1) / 2, z0 + 1.4), S=((x0 + x1) / 2, z1 - 1.4), W=(x0 + 1.4, (z0 + z1) / 2), E=(x1 - 1.4, (z0 + z1) / 2))[side]
        (lantern if c == "l" else lambda P, x, y, z: fungi(P, x, y, z, side, 1.5))(P, at[0], v, at[1])


# ================================================================ 1. 떨어지는 굴
FALLING = [   # 벽에 삼켜진 것: (y, 벽 쪽, 종류, 벽을 따라 비낌, 기울기)
    (-90, "N", "집", 0, 9), (-150, "E", "뿌리", 4, 0), (-215, "S", "초롱", 0, 0), (-280, "W", "집", 2, -24), (-355, "N", "배", -4, 0), (-420, "E", "집", 0, 38), (-500, "S", "뿌리", -5, 0), (-560, "W", "초롱", 5, 0), (-630, "N", "집", -3, -61),
    (-700, "E", "배", 3, 0), (-775, "S", "집", 0, 88), (-850, "W", "뿌리", 0, 0), (-905, "N", "초롱", -6, 0), (-960, "E", "집", 2, 121), (-1040, "S", "배", 0, 0), (-1105, "W", "집", -2, 158), (-1170, "N", "뿌리", 5, 0), (-1230, "E", "집", 0, 180),
]


def falling(P):
    P.zone, P.group = "떨어지는 굴", "굴"
    x0, x1, z0, z1 = M.HOLE
    shaft(P, x0, x1, z0, z1, D + 190, -30, VIO, speed=[(D + 150, 4, -130), (D + 4, D + 150, -58)], name="끌어내림")
    P.group = "삼켜진 것"
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for n, (y, side, what, off, tilt) in enumerate(FALLING):
        x, z, yaw = dict(N=(cx + off, z0, 180), S=(cx + off, z1, 0), W=(x0, cz + off, -90), E=(x1, cz + off, 90))[side]
        if what == "집":
            house(P, x, y - 7 * math.cos(math.radians(tilt)), z, yaw, tilt, 0, n % 4 != 1)
        elif what == "초롱":
            dx, dz = dict(N=(0, 3), S=(0, -3), W=(3, 0), E=(-3, 0))[side]
            lantern(P, x + dx, y, z + dz, 60, 2.6, 14)
        elif what == "배":
            dx, dz = dict(N=(0, 1), S=(0, -1), W=(1, 0), E=(-1, 0))[side]
            boat(P, x + dx, y, z + dz, 90 if dz else 0, 74 if side in "NW" else -74)
        else:
            dx, dz = dict(N=(1, 0), S=(1, 0), W=(0, 1), E=(0, 1))[side]
            root(P, [(x - dx * 17, y + 22, z - dz * 17), (x - dx * 8, y + 9, z - dz * 8), (x + dx * 2, y + 3, z + dz * 2), (x + dx * 9, y - 12, z + dz * 9), (x + dx * 16, y - 26, z + dz * 16)], 4.2, 2)
            root(P, [(x - dx * 12, y + 2, z - dz * 12), (x - dx * 4, y - 9, z - dz * 4), (x + dx * 3, y - 20, z + dz * 3)], 2.4, 1.2)


# ================================================================ 2. 가라앉은 호수
WL = D - 1.0                                                                 # 물낯
ISLE = [   # 진흙 섬: (x0, x1, z0, z1, 윗면) — 아래로 겹마다 조금씩 넓어진다
    (1700, 1790, 1160, 1226, 1.6), (1720, 1760, 1176, 1206, 3), (2046, 2150, 1122, 1206, 1.4), (2090, 2140, 1130, 1176, 2.6), (1744, 1850, 1404, 1480, 1.6), (1776, 1826, 1424, 1462, 3.2), (1990, 2240, 1470, 1540, 1.2), (2080, 2200, 1494, 1532, 2.2),
    (1868, 1906, 1236, 1268, .8), (1982, 2016, 1376, 1420, 1), (1894, 1930, 1420, 1452, .9), (1660, 1696, 1300, 1352, 1.2), (2170, 2214, 1286, 1350, 1.4), (2040, 2076, 1296, 1330, .7), (1950, 1984, 1182, 1210, .6), (1920, 1960, 1466, 1500, 1),
]
SKIRT = [(3, 5, 4, 2), (5, 2, 3, 6), (2, 4, 6, 3), (4, 6, 2, 4)]


def tower(P, x, y, z, yaw, tilt, lean=6):
    """가라앉은 바람 탑: 옛 윈드헌터가 세운 것. 기울어 반쯤 잠겼다(보이는 높이 120)"""
    R, p = P.frames[-1]
    P.frames.append((R @ B.rot(lean, yaw, tilt), R @ np.array([x, y, z], float) + p))
    for i, (h0, h1, a, b) in enumerate(((-14, 24, 15, 14), (24, 52, 13, 12), (52, 78, 11, 10.2), (78, 100, 9.4, 8.6))):
        for s in (-1, 1):
            for k, (u, v) in enumerate(((-1, -.34), (-.32, .3), (.32, 1))):
                if not (i == 1 and s == 1 and k == 1) and not (i == 2 and s == -1 and k == 2):      # 떨어져 나간 판자 둘
                    P.box("탑 판자", a * u, a * v, h0, h1 - (k * 3 + i) % 2 * .6, *sorted((s * a, s * (a - 1.4))), ("oldw", "paleD", "oldD")[(k + i) % 3], WD)
                    P.box("탑 판자", *sorted((s * a, s * (a - 1.4))), h0, h1 - (k * 5 + i) % 2 * .6, a * u, a * v, ("oldD", "oldw", "paleD")[(k + i) % 3], WD)
            for q in (-1, 1):
                P.box("탑 기둥", s * a - 1.1, s * a + 1.1, h0, h1 + 1, q * a - 1.1, q * a + 1.1, "oldD", "Wood")
        P.box("탑 띠", -a - 1.4, a + 1.4, h1 - .6, h1 + 1.2, -a - 1.4, a + 1.4, "pale", WD)
        P.box("탑 창", -2, 2, h0 + 10, h0 + 17, -a - .5, -a + .3, "pane", "Neon", hit=False, light=[255, 192, 116, 46, 1.4])
        P.box("탑 창틀", -2.7, 2.7, h0 + 9.2, h0 + 10, -a - .9, -a + .3, "pale", WD, hit=False)
        P.box("탑 창틀", -2.7, 2.7, h0 + 17, h0 + 17.8, -a - .9, -a + .3, "pale", WD, hit=False)
    for i, (w, h) in enumerate(((12.5, 101), (10, 104), (7, 107), (3.6, 110))):
        P.box("탑 지붕", -w, w, h, h + 3.2, -w, w, ("roofG", "roofD")[i % 2], WD)
    P.put("날개 축", (3, 3, 9), (0, 88, -12.5), "oldD", "Wood")
    for a, l, gone in ((18, 46, 0), (108, 46, 2), (198, 21, 0), (288, 46, 3)):  # 셋째 날개는 부러졌다
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        P.put("날개 대", (1.4, l, 1.2), (s * l / 2, 88 + c * l / 2, -15.6), "pale", "Wood", (0, 0, -a))
        for k in range(int(l // 8)):
            if k != gone or not gone:
                t = 6 + k * 8
                P.put("날개 살", (8.6, .7, .7), (s * t + c * 3.4, 88 + c * t - s * 3.4, -16), "paleD", "Wood", (0, 0, -a), hit=False)
                P.put("날개 천", (7.4, 7, .3), (s * (t + 4) + c * 3.6, 88 + c * (t + 4) - s * 3.6, -16.1), "linenD", "Fabric", (0, 0, -a), hit=False)
    P.frames.pop()


def lake(P):
    P.zone, P.group = "가라앉은 호수", "방"
    x0, x1, z0, z1 = M.LAKE
    h = 190
    P.box("호수 바닥", x0 - 4, x1 + 4, D - 9, D - 4.4, z0 - 4, z1 + 4, "wet", MUD)
    P.box("늪물", x0, x1, WL - .5, WL, z0, z1, "murk", "SmoothPlastic", t=.18, hit=False)
    for ax, at, o, a, b, holes in (("x", z0, -1, x0, x1, ()), ("x", z1, 1, x0, x1, ()), ("z", x0, -1, z0, z1, ()), ("z", x1, 1, z0, z1, ((M.NECK[2], M.NECK[3], D + 30),))):
        for n, (lo, hi, back) in enumerate(((D - 6, D + 46, 0), (D + 46, D + 112, 3), (D + 112, D + h, 7))):      # 위로 갈수록 물러난 켜
            u = a
            for p, q, top in holes if n == 0 else ():
                bank(P, ax, at + o * back, o, u, p, lo, hi, n)
                bank(P, ax, at + o * back, o, p, q, top, hi, n + 2)
                u = q
            bank(P, ax, at + o * back, o, u, b, lo, hi, n + (ax == "z") * 2 + (o > 0), ext=2 + back * 2)
            if n:
                p, q = sorted((at + o * (back - 4), at + o * (back + 2)))
                g = (a, b, lo - 1.2, lo + .2, p, q) if ax == "x" else (p, q, lo - 1.2, lo + .2, a, b)
                P.box("벽 턱", *g, "w2", SL)
    P.group = "천장"
    hx0, hx1, hz0, hz1 = M.HOLE
    wx0, wx1, wz0, wz1 = M.WIND[0][1]
    cut = sorted({x0 - 8, hx0, hx1, wx0, wx1, x1 + 8})
    for a, b in zip(cut, cut[1:]):
        for c, d in {hx0: ((z0 - 8, hz0), (hz1, z1 + 8)), wx0: ((z0 - 8, wz0), (wz1, z1 + 8))}.get(a, ((z0 - 8, z1 + 8),)):
            P.box("굴천장", a, b, D + h, D + h + 6, c, d, "w1", SL)
    for i, (a, b, c, d, t) in enumerate(((1650, 1760, 1110, 1240, 22), (1740, 1880, 1150, 1260, 12), (1660, 1720, 1280, 1420, 30), (1720, 1850, 1330, 1500, 14), (1860, 1900, 1290, 1350, 9), (1980, 2020, 1280, 1366, 12), (1890, 1990, 1360, 1400, 10), (1880, 1990, 1236, 1282, 11),
                                         (2020, 2090, 1180, 1290, 18), (2140, 2230, 1110, 1260, 26), (2050, 2200, 1320, 1440, 16), (1940, 2060, 1420, 1530, 24), (1800, 1920, 1430, 1530, 19), (2160, 2236, 1440, 1536, 32), (1960, 2080, 1106, 1170, 15), (1850, 1950, 1108, 1180, 27))):
        P.box("천장 덩이", a, b, D + h - t, D + h + 1, c, d, EARTH[i % 5], SL)
        P.box("천장 덩이", a + 9, b - 14, D + h - t - 7, D + h, c + 11, d - 8, EARTH[(i + 2) % 5], MUD)
    P.group = "섬"
    for n, (a, b, c, d, t) in enumerate(ISLE):
        y, k = D + t, 0
        while y > D - 4.4:
            q = SKIRT[(n + k) % 4]
            e = [sum(SKIRT[(n + v) % 4][m] for v in range(k)) for m in range(4)]
            P.box("진흙 섬", max(x0, a - e[0]), min(x1, b + e[1]), D - 5, y - (n * .13) % .2, max(z0, c - e[2]), min(z1, d + e[3]), ("fl0", "fl2", "fl1")[(n + k) % 3], MUD)
            y, k = y - 1.15, k + 1
    P.group = "가라앉은 것"
    tower(P, 1768, D - 8, 1290, 24, -13)
    for x, z, yaw, tilt, s in ((1742, 1168, 200, 6, 0), (1802, 1442, -30, -9, 1.2), (2122, 1523, 8, 4, 0), (2196, 1318, 78, 13, 1), (2060, 1140, 150, -6, 0)):
        house(P, x, D + 1.5, z, yaw, tilt, s)
        P.push(x, D + 1.5 - s, z, yaw)                                                      # 앞면 뒤에 몸통과 지붕(섬 위의 집은 사방에서 보인다)
        for a, b, c, d, y0, y1, col in ((-8.4, 8.4, .8, 13, -5, 13.4, "oldD"), (-9.6, 9.6, -.8, 14.4, 13.2, 14.4, "roofD"), (-8.6, 8.6, 1.4, 12, 14.4, 16.4, "roofG"), (-7.6, 7.6, 3.6, 9.8, 16.4, 18.2, "roofD")):
            P.box("집 몸", a, b, y0, y1, c, d, col, WD)
        P.pop()
    for x, z, yaw, t in ((1880, 1396, 34, 9), (2012, 1236, -62, -14), (1690, 1432, 96, 12), (2156, 1404, 12, -8)):
        boat(P, x, D - 3.4, z, yaw, t)
    P.group = "뿌리"
    for pts, t0, t1 in (                                                                     # 굴 어귀에서 늘어진 뿌리
        ([(1914, D + 191, 1300), (1910, D + 168, 1294), (1902, D + 140, 1290), (1896, D + 104, 1282), (1890, D + 78, 1280)], 6, 2), ([(1964, D + 191, 1320), (1970, D + 172, 1326), (1978, D + 146, 1330), (1980, D + 116, 1340), (1988, D + 92, 1342)], 6.6, 2),
        ([(1930, D + 191, 1344), (1928, D + 170, 1350), (1920, D + 142, 1360), (1918, D + 118, 1364)], 5, 1.8), ([(1950, D + 191, 1296), (1954, D + 160, 1288), (1962, D + 128, 1284), (1960, D + 96, 1276), (1966, D + 66, 1272)], 5, 1.4),
        ([(1642, D + 120, 1180), (1660, D + 92, 1190), (1668, D + 60, 1186), (1682, D + 30, 1196), (1688, D - 4, 1200)], 9, 4), ([(2238, D + 100, 1240), (2222, D + 74, 1232), (2216, D + 44, 1236), (2202, D + 16, 1228), (2198, D - 5, 1222)], 8, 3.6),
        ([(1980, D + 110, 1538), (1970, D + 80, 1522), (1974, D + 48, 1514), (1960, D + 20, 1510), (1958, D - 5, 1506)], 8, 3.4), ([(1760, D + 96, 1102), (1770, D + 66, 1116), (1766, D + 34, 1122), (1778, D - 5, 1130)], 7, 3.4)):
        root(P, pts, t0, t1)
    P.group = "물줄기"
    for x, z, w, d in ((1922, 1298.6, 9, 1.2), (1952, 1341.4, 7, 1.2), (1918.6, 1326, 1.2, 10), (1961.4, 1308, 1.2, 8)):   # 수렁에서 함께 떨어지는 물
        P.box("물켜", x - w / 2, x + w / 2, WL - .4, D + 192, z - d / 2, z + d / 2, "murk", "SmoothPlastic", t=.4, hit=False)
    for x, z, w in ((1866, 1101.6, 16), (2060, 1538.4, 12)):
        P.box("물켜", x - w / 2, x + w / 2, WL - .4, D + 112, z - 1, z + 1, "murk", "SmoothPlastic", t=.4, hit=False)
    P.group = "빛"
    for x, y, z, f, s in ((1642, 14, 1250, "W", 2.4), (1642, 40, 1390, "W", 3), (1700, 26, 1102, "N", 2.6), (1960, 18, 1102, "N", 2.4), (2180, 34, 1102, "N", 3), (2238, 20, 1180, "E", 2.4), (2238, 30, 1420, "E", 2.8), (1860, 20, 1538, "S", 2.6), (1700, 34, 1538, "S", 3), (2000, 60, 1538, "S", 3.4), (1642, 86, 1300, "W", 4), (2238, 92, 1300, "E", 4)):
        fungi(P, x, D + y, z, f, s)
    P.put("바람 자리", (18, .6, 18), (2110, D + 3, 1150), "fungD", "SmoothPlastic", hit=False, light=[170, 240, 224, 56, 1.6])
    for i, (dx, dz) in enumerate(((-13, -9), (13, -11), (-12, 12), (14, 10))):           # 바람 기둥 둘레에 꽂은 바람개비: 올라가는 자리라는 표시
        P.box("바람개비 대", 2110 + dx - .3, 2110 + dx + .3, D, D + 11 + i, 1150 + dz - .3, 1150 + dz + .3, "pale", "Wood", hit=False)
        for a in (20, 110, 200, 290):
            c, s = math.cos(math.radians(a + i * 17)), math.sin(math.radians(a + i * 17))
            P.put("바람개비", (1.3, 3.2, .2), (2110 + dx + s * 1.7, D + 11 + i + c * 1.7, 1150 + dz - .5), ("fung", "linen")[a // 90 % 2], "Fabric", (0, 0, -a - i * 17), hit=False)
    P.group = "바람"
    P.put("바람", (20, 188, 20), (2110, D + 95, 1150), "fung", "SmoothPlastic", t=1.0, hit=False, tags=["Updraft"], attr=dict(Speed=110))
    for name, (a, b, c, d), lo, hi in M.WIND:
        P.zone, P.group = "바람 굴", name
        shaft(P, a, b, c, d, lo, hi - 8, EARTH, 2, 110, [(lo, hi - 90, 140), (hi - 90, hi + 10, 62)], "바람", [(lo + 60 + 170 * i, "NSEW"[i % 4], "f") for i in range(int((hi - lo - 80) // 170))])


def neck(P):
    P.zone, P.group = "가라앉은 호수", "목"
    x0, x1, z0, z1 = M.NECK
    ground(P, x0 - 4, x1, z0, z1, D, 2)
    for v, o in ((z0, -1), (z1, 1)):
        bank(P, "x", v, o, x0, x1, D - 1, D + 30, 3 + o)
    bank(P, "z", x1 + .5, 1, z0, 1500, D - 1, D + 30, 1)
    bank(P, "z", x1 + .5, 1, 1520, z1, D - 1, D + 30, 2)
    bank(P, "z", x1 + .5, 1, 1500, 1520, D + 22, D + 30, 2)
    roof(P, x0, x1, z0, z1, D + 30, 1)
    for x, f, z in ((2280, "N", z0 + 2), (2352, "S", z1 - 2)):
        fungi(P, x, D + 9, z, f, 1.6)
    root(P, [(2300, D + 30, 1492), (2306, D + 22, 1500), (2316, D + 24, 1516), (2322, D + 14, 1527)], 3, 2)


# ================================================================ 3. 미로
HOUSES = [   # 잠긴 골목의 똑같은 집: (칸 x, 칸 z, 붙은 벽, 기울기, 가라앉음) — 출구로 갈수록 더 기운다
    (14, 28, "W", 0, 0), (14, 26, "E", 0, .3), (14, 18.5, "W", 1.5, .6), (14.2, 18.5, "E", -2, .8), (17, 16, "N", 2.5, 1), (19.4, 16, "S", -3, 1.2), (22, 16, "N", 4, 1.2), (25, 16, "S", -5, .6), (28, 16, "N", 6, .8), (30, 13.6, "E", -7.5, 1), (30, 12, "W", 9, 1.2), (27.6, 10, "S", -11, 1.4), (27, 6, "N", 13, 1.2), (30.6, 6, "S", -15, 1.6), (33, 6, "N", 18, 2),
]
YARD = [(12.6, 20.1, "N", 0, 0), (16, 20.1, "N", 0, 0), (16.4, 23, "E", 0, 0), (12.1, 23.4, "W", 0, 0), (15.8, 24.9, "S", 0, 0)]      # 마당: 다섯 채가 서로를 본다
ROOTS = [   # 뿌리 길: (칸 x, 칸 z, 뻗은 쪽, 본보기)
    (18, 29, "x", 0), (18, 25.6, "x", 1), (17, 22, "z", 2), (11.5, 22, "z", 0), (10, 19, "x", 1), (10, 16, "x", 2), (10, 14.8, "x", 0), (14.4, 10, "z", 1), (16, 7.6, "x", 2), (16, 5, "x", 0), (18.6, 2, "z", 1), (22, 2, "z", 2), (25.4, 2, "z", 0), (30, 2, "z", 1), (33.4, 2, "z", 2), (4, 10, "x", 0), (6.6, 6, "z", 2), (4, 16.4, "x", 1),
]
ARCH = [   # 길을 가로지르는 뿌리(폭 -10~10, 바닥 0~천장 22 기준): 머리 위로 지나간다
    [[(-10, 2, -2), (-8.6, 9, -1), (-5, 15, 0), (1, 17.4, 1), (6, 14.6, 2), (9, 8, 2), (10, -1, 3)], [(-10, 14, 3), (-3, 18.4, 3), (4, 20, 1), (10, 17, 0)]],
    [[(-10, 20, -3), (-6, 15.4, -1), (0, 13.8, 1), (5.4, 16, 2), (10, 21, 3)], [(-10, -1, 4), (-9, 6, 3), (-8.4, 13, 2), (-9.4, 20, 1)], [(3, 22, -3), (4.4, 17, -2), (8.4, 11, -3), (9.6, 0, -4)]],
    [[(-10, 7, 0), (-8, 13.6, 1), (-2, 16.6, 0), (4, 15.4, -2), (8, 18.6, -3), (10, 22, -3)], [(10, -1, 0), (8.8, 5, 1), (9.2, 12, 1), (7, 17, 0), (3, 22, 0)]],
]
FUNGI = [   # 뿌리 길·곁길의 버섯 불빛: (칸 x, 칸 z, 벽, 높이, 크기)
    (18, 27.4, "E", 8, 1.5), (18, 23.6, "W", 6, 1.2), (14, 22, "N", 9, 0), (10, 20.6, "W", 7, 1.5), (10, 17.4, "E", 10, 1.3), (10, 15, "W", 5, 1.2), (12.8, 14, "N", 7, 0), (13.6, 10, "N", 7, 1.5), (16, 8.8, "E", 8, 1.4), (16, 4.2, "W", 9, 1.6), (20.4, 2, "N", 7, 1.4), (24, 2, "S", 9, 1.6), (28.8, 2, "N", 6, 1.4), (32, 2, "S", 8, 1.6),
    (4, 12, "W", 8, 1.6), (4, 8, "E", 6, 1.3), (8.6, 6, "S", 7, 1.5), (12, 4, "E", 8, 1.4), (14, 2, "N", 6, 1.3), (6, 2, "N", 9, 1.6), (4, 17, "W", 6, 1.4), (8, 28, "W", 7, 1.4), (5, 26, "S", 6, 1.3), (10, 24, "E", 8, 1.4), (3, 30, "S", 8, 1.4), (11, 30, "N", 7, 1.3), (21.6, 30, "S", 8, 1.4), (20, 20, "S", 7, 1.3), (22, 23, "W", 6, 1.5), (24, 26, "S", 7, 1.3), (20, 13, "W", 7, 1.4), (20, 8, "E", 8, 1.4), (22, 10, "N", 6, 1.2), (26, 13.6, "E", 7, 1.3), (28, 4, "W", 7, 1.4),
]
MIREHOLE = [   # 진흙 골: 끓는 진흙 못 (칸 x0, x1, z0, z1) — 못은 길 한쪽으로 치우쳐 옆으로 돌아갈 수 있다
    (25.55, 25.95, 27.2, 28.4), (26.1, 26.5, 23.4, 24.8), (25.5, 25.9, 21, 22), (28, 29.6, 19.6, 19.95), (31.9, 32.45, 16.6, 18), (31.55, 32, 13.4, 14.6), (30, 32.4, 26, 27.6), (32.6, 34, 27.4, 28.6),
]
STAKES = [   # 박아 놓은 말뚝 줄: (칸 x, 칸 z, 길이 방향, 말뚝 높이들)
    (26.42, 28.8, "z", (7, 5, 8, 6)), (25.6, 25.4, "z", (6, 8, 4, 7)), (27.2, 20.4, "x", (5, 7, 6, 9)), (30.6, 19.6, "x", (8, 5, 7, 4)), (32.4, 15.2, "z", (6, 9, 5, 7)), (29.3, 29, "x", (7, 6, 9, 5)), (33.8, 25.4, "z", (5, 8, 6, 7)),
]


def at(c, r):
    """칸 좌표(가운데가 정수) → 월드"""
    return M.M0[0] + (c + .5) * U, M.M0[1] + (r + .5) * U


def tall(c, r, m):
    for _, (a, b, e, f) in M.MROOMS:
        if a <= c <= b and e <= r <= f:
            return 46
    return 34 if m[r, c] == 3 else 22


def wallspot(c, r, side, lift=0.0):
    x, z = at(c, r)
    R = round(r) if side in "NS" else r
    Cc = round(c) if side in "WE" else c
    x, z = at(Cc, R)
    return dict(N=(x, z - 10, 180), S=(x, z + 10, 0), W=(x - 10, z, -90), E=(x + 10, z, 90))[side]


def labyrinth(P):
    m = M.maze()
    X0, Z0 = M.M0
    fy = np.where(m > 0, np.array([[D + M.level(c, r) for c in range(M.MW)] for r in range(M.MH)]), 0.0)
    cy = np.where(m > 0, np.array([[fy[r, c] + tall(c, r, m) for c in range(M.MW)] for r in range(M.MH)]), 0.0)
    P.zone = "미로"
    kind = np.where(np.isin(m, (3, 4)), m, 1)
    for n, (q0, q1, r0, r1, y, k) in enumerate(B.rects(fy, kind, m > 0)):
        P.group = "바닥"
        x0, x1, z0, z1 = X0 + q0 * U, X0 + q1 * U, Z0 + r0 * U, Z0 + r1 * U
        ground(P, x0, x1, z0, z1, y, n, *((("w3", "wet", "w1", "wet", "w3"), MUD) if k == 3 else (("fl1", "mudD", "rust", "fl1", "mudD"), MUD) if k == 4 else ()))
    for n, (q0, q1, r0, r1, y, _) in enumerate(B.rects(cy, kind, m > 0)):
        P.group = "천장"
        roof(P, X0 + q0 * U, X0 + q1 * U, Z0 + r0 * U, Z0 + r1 * U, y, n)
    P.group = "벽"
    get = lambda r, c: m[r, c] if 0 <= r < M.MH and 0 <= c < M.MW else 0  # noqa: E731
    n = 0
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):                         # 바깥을 보는 네 쪽
        A, Bq = (M.MH, M.MW) if dr else (M.MW, M.MH)
        for i in range(A):
            j = 0
            while j < Bq:
                r, c = (i, j) if dr else (j, i)
                if not get(r, c):
                    j += 1
                    continue
                other = get(r + dr, c + dc)
                key = (fy[r, c], cy[r, c], bool(other), cy[r + dr, c + dc] if other else 0, fy[r + dr, c + dc] if other else 0)
                a = j
                while j < Bq:
                    r, c = (i, j) if dr else (j, i)
                    if not get(r, c):
                        break
                    o = get(r + dr, c + dc)
                    if (fy[r, c], cy[r, c], bool(o), cy[r + dr, c + dc] if o else 0, fy[r + dr, c + dc] if o else 0) != key:
                        break
                    j += 1
                r, c = (i, a) if dr else (a, i)
                edge = (Z0 + (i + (dr > 0)) * U) if dr else (X0 + (i + (dc > 0)) * U)
                s, e = (X0 + a * U, X0 + j * U) if dr else (Z0 + a * U, Z0 + j * U)
                mouth = (dc > 0 and i == M.MW - 1) or (dc < 0 and i == 0)     # 드나드는 곳 셋
                n += 1
                if not other and not mouth:
                    bank(P, "x" if dr else "z", edge, dr + dc, s, e, key[0] - 1, key[1], n, EARTH if m[r, c] != 3 else ("w1", "w3", "w0", "wD", "w1"))
                elif other and key[1] > key[3]:                              # 천장 높이가 다른 자리: 위를 막는다
                    p, q = sorted((edge, edge + (dr + dc) * 3))
                    P.box("이맛돌", *((s, e, key[3] - .4, key[1] + 1, p, q) if dr else (p, q, key[3] - .4, key[1] + 1, s, e)), EARTH[n % 5], SL)
                if other and 0 < key[0] - key[4] <= 4.1:                     # 낮은 쪽 칸에 계단 세 단
                    for t in range(1, int(key[0] - key[4])):
                        d = (dr + dc)
                        p, q = sorted((edge - d * .2, edge + d * (int(key[0] - key[4]) - t) * 3.2))
                        P.box("흙 계단", *((s + .1, e - .1, key[4] - 1, key[4] + t, p, q) if dr else (p, q, key[4] - 1, key[4] + t, s + .1, e - .1)), ("fl2", "fl0", "fl1")[t % 3], MUD)
    # 잠긴 골목의 물(칸 높이 -4 → 물낯 -1.6)
    P.group = "물"
    low = (m > 0) & (fy == D - 4)
    for q0, q1, r0, r1, *_ in B.rects(fy, np.ones_like(m), low):
        P.box("늪물", X0 + q0 * U, X0 + q1 * U, D - 2, D - 1.6, Z0 + r0 * U, Z0 + r1 * U, "murk", "SmoothPlastic", t=.18, hit=False)
    P.group = "똑같은 집"
    for c, r, side, tilt, sink in HOUSES + YARD:
        x, z, yaw = wallspot(c, r, side)
        rr, cc = min(M.MH - 1, max(0, round(r))), min(M.MW - 1, max(0, round(c)))
        if (c, r, side, tilt, sink) in YARD:
            k = {"N": (x, Z0 + 20 * U), "S": (x, Z0 + 25 * U), "W": (X0 + 12 * U, z), "E": (X0 + 17 * U, z)}[side]
            x, z = k
        house(P, x, fy[rr, cc], z, yaw, tilt, sink)
    x, z = at(14, 22)
    for dx, dz in ((-22, -18), (24, -16), (-20, 20), (23, 22)):                 # 마당 한가운데는 비우고 네 귀에 초롱 장대
        P.box("초롱 장대", x + dx - .4, x + dx + .4, D - 5, D + 10, z + dz - .4, z + dz + .4, "oldD", "Wood")
        P.box("초롱 가로대", x + dx - .3, x + dx + 3.4, D + 9.2, D + 9.8, z + dz - .3, z + dz + .3, "oldD", "Wood", hit=False)
        lantern(P, x + dx + 2.8, D + 6.6, z + dz, 38, 1.4, 2.8)
    P.group = "뿌리"
    for n, (c, r, ax, k) in enumerate(ROOTS):
        x, z = at(c, r)
        rr, cc = min(M.MH - 1, round(r)), min(M.MW - 1, round(c))
        for i, pts in enumerate(ARCH[k]):
            s = -1 if n % 2 else 1
            q = [(x + s * a, fy[rr, cc] + b, z + d) if ax == "x" else (x + d, fy[rr, cc] + b, z + s * a) for a, b, d in pts]
            root(P, q, (4.2, 2.8, 2.2)[i], (2.4, 1.5, 1.2)[i])
    P.group = "버섯"
    for c, r, side, h, s in FUNGI:
        if s:
            x, z, _ = wallspot(c, r, side)
            dx, dz = dict(N=(0, 2), S=(0, -2), W=(2, 0), E=(-2, 0))[side]
            fungi(P, x + dx, fy[min(M.MH - 1, round(r)), min(M.MW - 1, round(c))] + h, z + dz, side, s)
    P.group = "진흙"
    for n, (a, b, c, d) in enumerate(MIREHOLE):
        x0, x1, z0, z1 = X0 + a * U, X0 + b * U, Z0 + c * U, Z0 + d * U
        y = D + M.level(int(a), int(c))
        P.box("끓는 진흙", x0, x1, y - .2, y + .35, z0, z1, "rust", MUD, hit=False)
        for i, (u, v, w) in enumerate(((.2, .3, 1.6), (.6, .2, 2.4), (.4, .7, 2), (.8, .8, 1.2), (.1, .85, 1.4))):
            P.box("진흙 방울", x0 + (x1 - x0) * u - w / 2, x0 + (x1 - x0) * u + w / 2, y, y + .5 + w * .28, z0 + (z1 - z0) * v - w / 2, z0 + (z1 - z0) * v + w / 2, ("rust", "mudD")[i % 2], MUD, hit=False)
        for s, (p, q, e, f) in enumerate(((x0 - 1.4, x0 + .3, z0 - 1, z1 + .6), (x1 - .3, x1 + 1.6, z0 - .4, z1 + 1.2), (x0, x1, z0 - 1.5, z0 + .3), (x0 - .4, x1, z1 - .3, z1 + 1.3))):
            P.box("진흙 테", p, q, y - .3, y + .8 - s * .1, e, f, ("mudD", "fl1")[s % 2], MUD)
        P.rows[-9][9] = dict(light=[232, 128, 78, 26, 1.1]) if n % 2 == 0 else P.rows[-9][9]
    for c, r, ax, hs in STAKES:
        x, z = at(c, r)
        for i, h in enumerate(hs):
            dx, dz = ((i * 3.4 - 5), (i % 2) * .8) if ax == "x" else ((i % 2) * .8, i * 3.4 - 5)
            P.put("말뚝", (1, h, 1), (x + dx, D + h / 2 - .6, z + dz), ("oldD", "root", "rootD")[i % 3], "Wood", ((i * 7 % 9) - 4, i * 23, (i * 5 % 11) - 5))
        lantern(P, x + (0 if ax == "x" else 0), D + max(hs) + 1.6, z, 30, 1.3)
    chambers(P)


def room(n):
    a, b, e, f = next(b for m, b in M.MROOMS if m == n)
    return M.M0[0] + a * U, M.M0[0] + (b + 1) * U, M.M0[1] + e * U, M.M0[1] + (f + 1) * U


def chambers(P):
    """막다른 곳과 방마다 하나씩"""
    # 별의 파편: 천장에서 떨어진 별이 바닥에 박혔다
    x0, x1, z0, z1 = room("별의 파편")
    x, z = (x0 + x1) / 2, (z0 + z1) / 2 + 8
    P.group = "별의 파편"
    for i, (a, b, c, d, h) in enumerate(((-26, -12, -20, 14, 2.6), (12, 27, -14, 20, 2.2), (-14, 16, 14, 28, 3), (-17, 13, -27, -15, 1.6), (-19, -9, 10, 22, 3.8), (9, 19, -22, -10, 2.8), (-34, -24, -8, 10, 1.3), (22, 33, -6, 12, 1.2))):   # 튀어오른 흙
        P.box("파인 자리", x + a, x + b, D - 1, D + h, z + c, z + d, ("fl2", "fl0", "fl1")[i % 3], MUD)
    P.box("파인 바닥", x - 12, x + 12, D - .5, D + .12, z - 15, z + 14, "blk0", SL)
    for i, (w, h, dx, dz, rx, ry, rz) in enumerate(((3.4, 10, 0, 0, 14, 22, -11), (2.2, 6.4, 2.4, 1.2, -9, 50, 24), (1.8, 5, -2.2, .8, 20, 5, 28), (1.3, 3.6, .6, -2.4, -31, 12, 6))):
        P.put("별의 파편", (w, h, w), (x + dx, D + h * .42, z + dz), "starG", "Neon", (rx, ry, rz), hit=False, **(dict(light=[255, 236, 170, 60, 2.2], tags=["StarShard"]) if i == 0 else {}))
    for i, (dx, dz) in enumerate(((9, -9), (-10, -6), (11, 7), (-7, 11), (3, 13))):
        P.put("별 부스러기", (.8, .8, .8), (x + dx, D + .5, z + dz), "starG", "Neon", (30, i * 31, 20), hit=False)
    # 가라앉은 배: 짐까지 그대로
    x0, x1, z0, z1 = room("가라앉은 배")
    x, z = (x0 + x1) / 2, (z0 + z1) / 2
    P.group = "가라앉은 배"
    y = D + 8
    boat(P, x + 3, y - .2, z - 6, 62, 10)
    for dx, dz, yaw, s in ((-20, -18, 12, 4), (-15, -21, -20, 3), (-21, -12, 34, 2.6), (20, 16, 8, 3.6), (22, 10, 50, 2.6)):
        crate(P, x + dx, y, z + dz, yaw, s)
    P.box("그물 말이", x + 10, x + 19, y, y + 1.6, z + 19, z + 23, "ropeP", "Fabric")
    lantern(P, x - 6, y + 13, z + 4, 46, 1.6, 33)
    # 옷가지 방: 삼킨 사람들의 옷을 빨아 개어 걸어 두었다
    x0, x1, z0, z1 = room("옷가지 방")
    P.group = "옷가지 방"
    for k, zz in enumerate((z0 + 11, z0 + 25, z0 + 39)):
        P.box("빨랫대", x0 + 5, x0 + 5.7, D, D + 9.4, zz - .35, zz + .35, "oldD", "Wood")
        P.box("빨랫대", x1 - 11.7, x1 - 11, D, D + 9.4, zz - .35, zz + .35, "oldD", "Wood")
        P.box("빨랫줄", x0 + 5, x1 - 11, D + 8.8, D + 9, zz - .1, zz + .1, "ropeP", "Fabric", hit=False)
        for i, (w, h, c) in enumerate(((3.4, 5.6, "linen"), (3, 4.4, "greenC"), (3.4, 5.6, "linenD"), (2.6, 6.2, "clothD"), (3.4, 5.6, "linen"), (3, 4.4, "greenC"), (3.4, 5.2, "linenD"), (2.4, 3.4, "linen"), (3.2, 5.8, "greenC"))[k:k + 7]):
            xx = x0 + 9.4 + i * 4.6
            P.box("걸린 옷", xx - w / 2, xx + w / 2, D + 8.9 - h, D + 9.1, zz - .22, zz + .22, c, "Fabric", hit=False)
            for s in (-1, 1):
                P.put("걸린 소매", (.9, h * .6, .4), (xx + s * (w / 2 + .5), D + 8.4 - h * .3, zz), c, "Fabric", (0, 0, s * 9), hit=False)
    for i in range(6):                                                       # 벽 쪽 선반에 줄 맞춘 신발
        P.box("신발", x0 + 6 + i * 6, x0 + 7 + i * 6, D + .1, D + .8, z1 - 5.4, z1 - 3.2, ("rust", "oldD")[i % 2], "Fabric", hit=False)
        P.box("신발", x0 + 7.4 + i * 6, x0 + 8.4 + i * 6, D + .1, D + .8, z1 - 5.4, z1 - 3.2, ("rust", "oldD")[i % 2], "Fabric", hit=False)
    lantern(P, (x0 + x1) / 2, D + 15, (z0 + z1) / 2, 44, 1.5, 31)
    # 뿌리 방: 천장을 뚫고 내려온 큰나무의 뿌리 밑동(늪 한가운데 그 나무)
    x0, x1, z0, z1 = room("뿌리 방")
    x, z = x0 + 21, (z0 + z1) / 2 + 3                                       # 길(방 가운데·동쪽)에서 비켜 서쪽에
    P.group = "뿌리 방"
    for i, (w, a, b) in enumerate(((17, 30, 48), (13, 14, 32), (10.4, 4, 16), (14, -1, 5))):
        P.put("뿌리 밑동", (w, b - a, w * .9), (x + i % 2, D + (a + b) / 2, z - i % 2), ("root", "rootD")[i % 2], "Wood", (0, 16 + i * 23, 0))
    for a, l in ((14, 21), (78, 26), (140, 20), (205, 18), (262, 28), (318, 22)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        root(P, [(x + c * 5, D + 9, z + s * 5), (x + c * 11, D + 5, z + s * 11), (x + c * l * .7, D + 2, z + s * l * .7), (x + c * l, D - 1, z + s * l)], 4, 2)
    for a in (40, 170, 290):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        P.put("버섯갓", (4, .8, 3.4), (x + c * 7.6, D + 11 + a % 5, z + s * 7), "fung", "Neon", (0, -a, 0), hit=False, light=[150, 232, 204, 48, 1.6])
    # 세 갈래 방: 우물 셋을 겹쳐 쌓은 자리(위에서 떨어진 그대로)
    x0, x1, z0, z1 = room("세 갈래 방")
    x, z = (x0 + x1) / 2 + 22, (z0 + z1) / 2 + 24
    P.group = "세 갈래 방"
    for i, (dx, dz, y, w) in enumerate(((0, 0, 0, 13), (1.4, -1, 5, 12), (-1, 1.2, 10, 12.6))):
        for a, b, c, d in ((-w / 2, w / 2, -w / 2, -w / 2 + 2.4), (-w / 2, w / 2, w / 2 - 2.4, w / 2), (-w / 2, -w / 2 + 2.4, -w / 2 + 2.4, w / 2 - 2.4), (w / 2 - 2.4, w / 2, -w / 2 + 2.4, w / 2 - 2.4)):
            P.box("우물돌", x + dx + a, x + dx + b, D + y, D + y + 4.9, z + dz + c, z + dz + d, ("rk1", "rk0", "rk3")[(i + int(a > 0)) % 3], SL)
    P.put("우물 두레박", (2.6, 2.4, 2.6), (x - 10, D + 1.1, z - 7), "oldD", WD, (0, 30, 74))
    for dx, dz in ((-46, -46), (-44, 10), (2, -48)):
        P.box("초롱 장대", x + dx - .4, x + dx + .4, D - 1, D + 11, z + dz - .4, z + dz + .4, "oldD", "Wood")
        lantern(P, x + dx, D + 12.6, z + dz, 42, 1.5)
    # 진흙 구덩이: 정예 싸움터. 가운데는 비우고 벽 쪽에만
    x0, x1, z0, z1 = room("진흙 구덩이")
    P.group = "진흙 구덩이"
    for i, (a, b, c, d, h) in enumerate(((x0, x0 + 26, z0, z0 + 14, 5), (x0, x0 + 14, z0 + 13, z0 + 30, 3), (x1 - 34, x1, z1 - 15, z1, 6), (x1 - 13, x1, z1 - 34, z1 - 14, 3.6), (x0 + 34, x0 + 62, z1 - 9, z1, 3))):
        P.box("진흙 더미", a, b, D - 1, D + h, c, d, ("mudD", "fl1", "rust")[i % 3], MUD)
        P.box("진흙 더미", a + 4, b - 5, D - 1, D + h + 3.4, c + 3, d - 2, ("fl1", "mudD", "fl0")[i % 3], MUD)
    for x, z in ((x0 + 18, z1 - 20), (x1 - 22, z0 + 18)):
        lantern(P, x, D + 14, z, 52, 1.6, 32)


# ================================================================ 4. 긴 내림길 · 막힌 벽 앞 홀
E = D - 14


def descent(P):
    P.zone, P.group = "긴 내림길", "길"
    x0, x1, z0, z1 = M.DESC
    ground(P, x0, x1, z0, 1070, D + 8, 3, ("v0", "fl1", "v2", "w1", "v0"))
    for i in range(22):                                                      # 넓은 단 스물둘로 22 내려간다
        a, b = 1070 + i * 15, 1070 + (i + 1) * 15
        ground(P, x0, x1, a, b, D + 7 - i, i, ("v0", "v1", "v2", "v1", "v0"), MUD, 2.2)
    ground(P, x0, x1, 1400, z1, E, 5, ("v0", "v1", "v2", "v3", "v0"))
    lv = [(z0, 1070, D + 8), (1070, 1180, D + 4), (1180, 1290, D - 3), (1290, 1400, D - 10), (1400, z1, E)]
    for n, (a, b, y) in enumerate(lv):
        for v, o in ((x0, -1), (x1, 1)):
            cuts = [(940, 960, D + 30), (1020, 1040, D + 30)] if o < 0 and n == 0 else [(1430, 1530, E + 40)] if o > 0 and n == 4 else []
            u = a
            for p, q, top in cuts:
                bank(P, "z", v, o, u, p, y - 8, y + 40, n, VIO)
                bank(P, "z", v, o, p, q, top, y + 40, n + 1, VIO)
                u = q
            bank(P, "z", v, o, u, b, y - 8, y + 40, n + 1, VIO)
        for q in ((x0, x1, a, b),) if n < 4 else ((x0, x1, a, 1498), (3142, x1, 1498, 1522), (x0, x1, 1522, b)):      # 마지막 칸엔 바람 구멍
            roof(P, *q, y + 40, n, VIO, 1.4)
        if n:
            P.box("이맛돌", x0, x1, y + 39, lv[n - 1][2] + 41, a - 3, a, "v3", SL)
    bank(P, "x", z0, -1, x0, x1, D + 6, D + 49, 2, VIO)
    bank(P, "x", z1, 1, x0, x1, E - 1, E + 41, 3, VIO)
    P.group = "기운 집"
    for z, side, tilt, s in ((985, "E", 20, 2), (1096, "W", -22, 2), (1138, "E", 26, 2.4), (1206, "W", -31, 2.6), (1262, "E", 36, 3), (1330, "W", -44, 3), (1384, "E", 52, 3.4)):
        y = D + 8 if z < 1070 else D + 7 - int((z - 1070) // 15)
        house(P, x0 if side == "W" else x1, y + 2.4 + abs(tilt) * .06, z, -90 if side == "W" else 90, tilt, s)
    P.group = "금"
    for i, (x, z, l, yaw) in enumerate(((3140, 1180, 34, 12), (3162, 1240, 26, -20), (3134, 1290, 30, 8), (3158, 1350, 36, -9), (3146, 1420, 40, 16), (3168, 1470, 28, -28))):   # 바닥이 갈라진 틈에서 새는 보랏빛
        y = D + 7 - int((z - 1070) // 15) if z < 1400 else E
        crack(P, x, y - .1, z + (7.5 - (z - 1070) % 15 if z < 1400 else 0), min(l, 13) if z < 1400 else l, yaw * (.4 if z < 1400 else 1), .4, 34)
    P.group = "바람"
    P.box("바람 자리", 3121, 3139, E, E + .5, 1501, 1519, "fungD", "SmoothPlastic", hit=False, light=[170, 240, 224, 44, 1.6])
    P.put("바람", (20, 42, 20), (3130, E + 21, 1510), "fung", "SmoothPlastic", t=1.0, hit=False, tags=["Updraft"], attr=dict(Speed=110))
    for i, (dx, dz) in enumerate(((12, -11), (12, 11))):
        P.box("바람개비 대", 3130 + dx - .3, 3130 + dx + .3, E, E + 10 + i, 1510 + dz - .3, 1510 + dz + .3, "pale", "Wood", hit=False)
        for a in (20, 110, 200, 290):
            c, s = math.cos(math.radians(a + i * 17)), math.sin(math.radians(a + i * 17))
            P.put("바람개비", (1.3, 3.2, .2), (3130 + dx + s * 1.7, E + 10 + i + c * 1.7, 1510 + dz - .5), ("fung", "linen")[a // 90 % 2], "Fabric", (0, 0, -a - i * 17), hit=False)
    P.group = "불"
    for x, z, y in ((3150, 990, D + 30), (3134, 1120, D + 24), (3166, 1226, D + 18), (3136, 1326, D + 10)):
        lantern(P, x, y, z, 48, 1.5, 14)


def antechamber(P):
    P.zone, P.group = "막힌 벽 앞 홀", "홀"
    x0, x1, z0, z1 = M.HALL
    nx0, nx1, nz0, _ = M.NOOK
    ground(P, x0, x1, z0, z1, E, 4, ("v0", "v1", "v2", "v3", "v0"), SL)
    bank(P, "x", z1, 1, x0, x1, E - 1, E + 46, 1, VIO)
    bank(P, "x", z0, -1, x0, nx0, E - 1, E + 46, 4, VIO)
    bank(P, "x", z0, -1, nx0, nx1, E + 40, E + 46, 1, VIO)
    bank(P, "z", x1, 1, z0, z1, E - 1, E + 46, 2, VIO)
    bank(P, "z", x0, -1, z0, 1430, E - 1, E + 46, 2, VIO)
    bank(P, "z", x0, -1, 1530, z1, E - 1, E + 46, 3, VIO)
    bank(P, "z", x0, -1, 1430, 1530, E + 40, E + 46, 3, VIO)
    roof(P, x0, x1, z0, z1, E + 46, 2, VIO, 1.6)
    P.group = "기둥"
    for i, (x, z) in enumerate(((3250, 1446), (3250, 1516), (3336, 1442), (3336, 1520), (3424, 1446), (3424, 1516), (3512, 1520))):       # 문짝을 겹쳐 세운 기둥
        P.box("흙 기둥", x - 5, x + 5, E - 1, E + 47, z - 5, z + 5, VIO[i % 5], SL)
        P.box("흙 기둥", x - 7.4, x + 6.6, E - 1, E + 3 + i % 3, z - 6.8, z + 7.2, VIO[(i + 2) % 5], MUD)
        P.box("흙 기둥", x - 7, x + 7.4, E + 40 - i % 3, E + 47, z - 7, z + 6.6, VIO[(i + 1) % 5], SL)
        s = 1 if z < 1480 else -1
        door(P, x, E + 3 + i % 2, z + s * 5.6, 180 if s > 0 else 0, (4, -7, 10, -3, 7, -12, 5)[i])
        lantern(P, x - 7.4, E + 13, z + s * 2, 40, 1.5)
        P.box("초롱 걸이", x - 7.7, x - 4.8, E + 15.2, E + 15.7, z + s * 2 - .25, z + s * 2 + .25, "oldD", "Wood", hit=False)
    P.group = "흔적"                                                          # 초대 바람의 주인을 찾으러 왔던 윈드헌터들의 자리
    for x, z, yaw, c in ((3584, 1512, 10, "greenC"), (3598, 1524, 40, "linenD"), (3570, 1526, -30, "greenC")):
        P.push(x, E, z, yaw)
        P.box("깔개", -3.4, 3.4, 0, .3, -1.8, 1.8, c, "Fabric", hit=False)
        P.box("말아 둔 담요", 2, 3.4, .3, 1.4, -1.6, 1.6, "linen", "Fabric", hit=False)
        P.pop()
    crate(P, 3608, E, 1506, 14, 3.4)
    for i, (dx, r) in enumerate(((-2, 8), (0, -5), (2, 14))):
        P.put("세워 둔 창", (.4, 14, .4), (3612 + dx, E + 6.8, 1532), "pale", "Wood", (-12, 0, r), hit=False)
        P.put("창끝", (.7, 2.2, .3), (3612 + dx - 7.6 * math.sin(math.radians(r)), E + 14.3, 1530.4), "iron2", "Metal", (-12, 0, r), hit=False)
    P.box("깃대", 3553.6, 3554.4, E, E + 22, 1424.6, 1425.4, "pale", "Wood")
    P.box("바람 깃발", 3554.4, 3562, E + 12, E + 21, 1424.9, 1425.1, "greenC", "Fabric", hit=False)


# 막힌 벽: 똑같은 문짝을 겹쳐 막았다. (줄마다 x 비낌, 기울기 넷…) — 손 표
WALLED = [[(-25, 3), (-19.5, -5), (-14, 2), (-8.6, 6), (-3, -3), (2.6, 4), (8, -6), (13.6, 1), (19, 5), (24.6, -2)], [(-23, -8), (-17, 4), (-11.4, -2), (-6, 9), (-.4, 1), (5.4, -7), (11, 5), (16.4, -4), (22, 7)],
          [(-25.4, 6), (-20, -3), (-14.6, 8), (-9, -6), (-3.6, 3), (2, -9), (7.6, 4), (13, -2), (18.6, 8), (24.4, -5)], [(-22.6, 2), (-17.2, -9), (-11.6, 5), (-6.2, -3), (-.8, 7), (4.8, -4), (10.4, 9), (16, -7), (21.6, 3)], [(-25, -4), (-19.4, 7), (-13.8, -6), (-8.4, 2), (-2.8, -8), (2.8, 5), (8.2, -3), (13.8, 6), (19.2, -7), (24.8, 4)]]


def sealed(P):
    x0, x1, z0, z1 = M.NOOK
    cx = (x0 + x1) / 2
    P.zone = "막힌 벽"
    P.model("막힌 벽", ["OwnDoor"], DoorId="늪 막힌 벽", Rise=42)
    P.box("벽 속", x0, x1, E, E + 41, z1 - 3, z1 - .6, "blk1", SL)
    for k, row in enumerate(WALLED):
        for i, (dx, t) in enumerate(row):
            door(P, cx + dx, E + k * 7.9, z1 + (.2, 1)[(i + k) % 2], 0 if False else 0, t, 8.6, ("oldD", "oldw", "rootD")[(i + k) % 3])
    P.group = "벽 앞 초롱"                                                   # 문짝마다 비추는 초롱 넷과, 틈으로 새는 보랏빛
    for x, y, z, l in ((cx - 21, E + 13, z1 + 15, 32), (cx + 19, E + 17, z1 + 13, 28), (cx - 7, E + 27, z1 + 14, 18), (cx + 9, E + 31, z1 + 16, 14)):
        lantern(P, x, y, z, 50, 2.6, l)
    crack(P, cx - 3, E + 17, z1 + 1.7, 30, 0, .5, 36, 2, True)
    P.group = "손잡이"
    P.put("손잡이", (1.2, 1.2, 1.2), (cx, E + 4, z1 + 3.4), "pale", "SmoothPlastic", t=1.0, hit=False, tags=["DoorLever"], attr=dict(DoorId="늪 막힌 벽", Text="문을 밀어 본다", Locked=True, Need="늪 히든퀘스트"))
    P.zone, P.group = "히든 보스방", "들목"
    ground(P, x0, x1, z0, z1, E, 6, BLACK, SL)
    bank(P, "z", x1, 1, z0, z1, E - 1, E + 40, 1, BLACK)
    bank(P, "x", z0, -1, x0, x1, E - 1, E + 40, 2, BLACK)
    bank(P, "z", x0, -1, 1390, z1, E - 1, E + 40, 3, BLACK)
    bank(P, "z", x0, -1, z0, 1310, E - 1, E + 40, 3, BLACK)
    bank(P, "z", x0, -1, 1310, 1390, E + 34, E + 40, 3, BLACK)
    roof(P, x0, x1, z0, z1, E + 40, 1, BLACK)
    fungi(P, x1 - 2, E + 10, 1350, "E", 2)


# ================================================================ 5. 히든 보스방(초대 바람의 주인)
def lair(P):
    P.zone, P.group = "히든 보스방", "방"
    x0, x1, z0, z1 = M.BOSS
    H = E + 134
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    ground(P, x0, x1, z0, z1, E, 2, BLACK, SL, 3.0)
    for n, (lo, hi, back) in enumerate(((E - 1, E + 44, 0), (E + 44, E + 92, 4), (E + 92, H, 9))):
        for ax, v, o, a, b in (("x", z0, -1, x0, x1), ("x", z1, 1, x0, x1), ("z", x0, -1, z0, z1), ("z", x1, 1, z0, z1)):
            u = a
            for p, q, top in ((930, 980, E + 26), (1310, 1390, E + 34)) if n == 0 and ax == "z" and o > 0 else ():
                bank(P, ax, v, o, u, p, lo, hi, n, BLACK)
                bank(P, ax, v, o, p, q, top, hi, n, BLACK)
                u = q
            bank(P, ax, v + o * back, o, u, b, lo, hi, n + 2 * (o > 0), BLACK, ext=2 + back * 2)
            if n:
                p, q = sorted((v + o * (back - 5), v + o * (back + 2)))
                P.box("벽 턱", *((a, b, lo - 1.4, lo + .2, p, q) if ax == "x" else (p, q, lo - 1.4, lo + .2, a, b)), "blk2", SL)
    roof(P, x0 - 8, x1 + 8, z0 - 8, z1 + 8, H, 1, BLACK, 2.6)
    P.group = "소용돌이"                                                      # 바닥의 네모 소용돌이: 바람이 돌며 파낸 홈. 바깥에서 가운데로
    w, d, x, z = 280, 380, x0 + 30, z0 + 60
    pts, a, b, c, e = [], x, x + w, z, z + d
    for i in range(5):
        pts += [(a, c), (b, c), (b, e), (a + 26, e)]
        a, b, c, e = a + 26, b - 26, c + 34, e - 34
        pts.append((a, c))
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        X0, X1, Zz0, Zz1 = *sorted((p[0], q[0])), *sorted((p[1], q[1]))
        P.box("소용돌이 홈", X0 - 2, X1 + 2, E - .2, E + .16, Zz0 - 2, Zz1 + 2, "vioD" if i > 12 else "v2", SL, hit=False)
    P.group = "제단"
    for i, (r, h) in enumerate(((34, 1), (27, 2), (20, 3))):
        P.box("바람 단", cx - r, cx + r, E - 1, E + h, cz - 150 - r * .8, cz - 150 + r * .8, ("blk2", "v1", "v2")[i], SL)
    P.box("바람의 주인 자리", cx - 4, cx + 4, E + 3, E + 5.4, cz - 153, cz - 147, "pale", "Wood")
    P.group = "기둥"
    for i, (x, z, r, h) in enumerate(((3244, 944, 11, 134), (3246, 1050, 9, 134), (3242, 1160, 12, 134), (3246, 1268, 9, 134), (3246, 1372, 11, 134), (3534, 1044, 10, 134), (3538, 1140, 12, 134), (3534, 1236, 9, 134), (3330, 916, 9, 134), (3452, 916, 10, 134), (3330, 1386, 10, 134), (3440, 1388, 9, 134))):
        for k, (a, b, g, ox, oz) in enumerate(((0, .16, 1.5, 0, 1), (.15, .46, 1.05, 1, 0), (.45, .72, .84, -1, 1), (.71, .9, 1.1, 0, -1), (.89, 1.02, 1.6, 1, 0))):
            P.box("바람에 깎인 기둥", x - r * g + ox, x + r * g + ox, E - 1 + h * a, E + h * b, z - r * g + oz, z + r * g + oz, BLACK[(i + k) % 5], SL)
    P.group = "찢긴 깃발"                                                     # 천장에서 드리운 윈드헌터 깃발(머리 위 30 부터)
    for i, (x, z, w, l, yaw) in enumerate(((3300, 990, 13, 62, 14), (3480, 1010, 11, 48, -22), (3290, 1110, 12, 54, 38), (3500, 1190, 14, 70, 8), (3310, 1240, 11, 44, -30), (3470, 1330, 13, 58, 26), (3390, 1330, 10, 50, -8), (3390, 960, 12, 40, 4))):
        P.push(x, H - 14, z, yaw)
        P.box("깃발 가로대", -w / 2 - 2, w / 2 + 2, -.5, .5, -.5, .5, "pale", "Wood", hit=False)
        for s in (-1, 1):
            P.box("깃발 줄", s * w / 2 - .15, s * w / 2 + .15, 0, 15, -.15, .15, "ropeP", "Fabric", hit=False)
        for k, (a, b, f) in enumerate(((-.5, -.2, .7), (-.19, .14, 1), (.15, .5, .84))):
            P.box("찢긴 깃발", w * a, w * b, -l * f, 0, -.15 - k * .05, .15, ("greenC", "murk", "greenC")[k], "Fabric", hit=False)
        P.pop()
    P.group = "빛"
    for x, y, z, r, b in ((cx, 46, cz, 60, 3), (cx, 24, cz - 150, 60, 3.4), (3280, 26, 1300, 60, 2.6), (3500, 26, 1300, 60, 2.6), (3280, 26, 1080, 60, 2.6), (3500, 26, 1080, 60, 2.6), (3280, 26, 1190, 60, 2.2), (3500, 26, 1190, 60, 2.2), (cx, 24, 1350, 60, 2.4)):
        P.put("빛 자리", (1, 1, 1), (x, E + y, z), "vio", "SmoothPlastic", t=1.0, hit=False, light=[176, 150, 236, r, b])
    for x, z, f, y in ((x0 + 2, 1000, "W", 16), (x0 + 2, 1216, "W", 26), (x1 - 2, 1090, "E", 20), (x1 - 2, 1270, "E", 14), (3390, z1 - 2, "S", 18), (3280, z0 + 2, "N", 22)):
        fungi(P, x, E + y, z, f, 2.6)


def beyond(P):
    """보스를 잡으면 열리는 길 → 더 깊이 800"""
    P.zone = "열리는 길"
    P.model("보스 뒤 문", ["OwnDoor"], DoorId="늪 보스 뒤", Rise=27)
    x = M.BOSS[1]
    P.box("보스 뒤 돌문", x - .4, x + 3, E, E + 27, 930, 980, "blk2", SL)
    for i, (a, b, c, d) in enumerate(((932, 950, 2, 12), (953, 977, 1, 9), (931, 944, 13, 25), (946, 966, 11, 24), (968, 979, 10, 25))):
        P.box("보스 뒤 돌문", x - 1.2 - i % 2 * .4, x, E + c, E + d, a, b, BLACK[i], SL)
    P.box("보랏빛 금", x - 1.9, x - 1.1, E + 1, E + 26, 951, 952, "vio", "Neon", hit=False, light=[160, 104, 236, 40, 1.4])
    P.group = "손잡이"
    P.put("손잡이", (1.2, 1.2, 1.2), (x - 4, E + 4, 955), "vio", "SmoothPlastic", t=1.0, hit=False, tags=["DoorLever"], attr=dict(DoorId="늪 보스 뒤", Text="연다", Locked=True, Need="초대 바람의 주인"))
    P.group = "길"
    a, b, c = M.AFTER
    cells = [(a[0] + 3, a[1], a[2], a[3]), (b[0], b[1], b[2], b[3]), (c[0], c[1], c[2], c[3]), ALC]
    w = WIND3
    for i, q in enumerate(cells):
        for k, g in enumerate(((q[0], q[1], q[2], w[2]), (q[0], q[1], w[3], q[3]), (q[0], w[0], w[2], w[3]), (w[1], q[1], w[2], w[3])) if q is ALC else (q,)):     # 곁방 바닥엔 바람 구멍
            ground(P, *g, E, i + k, BLACK, SL)
        roof(P, *q, E + 26, i, BLACK, .8)
    g = (E - 1, E + 26)
    for ax, v, o, p, q in (("x", a[2], -1, a[0], a[1]), ("x", a[3], 1, a[0], b[0]), ("z", a[1], 1, a[2], c[2]), ("z", b[0], -1, a[3], c[3]), ("x", c[3], 1, c[0], M.DROP2[1]), ("x", c[2], -1, c[0] + 40, ALC[0]), ("x", c[2], -1, ALC[1], M.DROP2[1]),
                           ("z", ALC[0], -1, ALC[2], ALC[3]), ("z", ALC[1], 1, ALC[2], ALC[3]), ("x", ALC[2], -1, ALC[0], ALC[1]), ("z", M.DROP2[1], 1, M.DROP2[2], M.DROP2[3])):
        bank(P, ax, v, o, p, q, *g, int(v) % 5, BLACK)
    d = M.DROP2
    roof(P, *d, E + 26, 1, BLACK, .8)
    P.group = "금"
    for x, z, l, yaw in ((3600, 958, 40, 84), (3642, 1010, 36, 6), (3660, 1072, 44, 80), (3740, 1068, 40, 96)):
        crack(P, x, E - .02, z, l, yaw, .45, 48, 1.8)
    P.zone, P.group = "더 깊은 굴", "굴"
    shaft(P, *d, M.FALL2 + 120, E - 3.6, BLACK, 1, 80, [(M.FALL2 + 90, E + 4, -130), (M.FALL2 + 4, M.FALL2 + 90, -52)], "끌어내림")
    for i in range(7):                                                       # 내려갈수록 짙어지는 보랏빛 금
        y = E - 70 - i * 92
        x, z, yaw = ((d[0] + .9, 1062 + i * 3, 90), (3790 + i * 3, d[2] + .9, 0), (d[1] - .9, 1080 - i * 3, 90), (3812 - i * 3, d[3] - .9, 0))[i % 4]
        crack(P, x, y, z, 46 + i * 6, yaw, .5 + i * .12, 44, 1.3 + i * .15, True)
    P.zone, P.group = "더 깊은 굴", "되돌아오는 바람"
    w = WIND3
    shaft(P, *w, M.FALL2 + 120, E - 3.6, BLACK, 3, 100, [(M.FALL2 + 2, E - 60, 140), (E - 60, E + 6, 60)], "바람", [(M.FALL2 + 200 + 170 * i, "NSEW"[i % 4], "f") for i in range(4)])


ALC = (3716, 3776, 984, 1050)                                               # 되돌아오는 바람이 닿는 곁방
WIND3 = (3736, 3756, 1000, 1020)


# ================================================================ 6. 심연 관측실
GLASS = (3882, 3970, 1140, 1230)
RINGS = [   # 창 아래로 보이는 심연: (깊이, 안쪽 반지름, 두께, 폭, 빠진 조각) — 둥근 우물 벽에 붙은 깨진 고리 땅
    (-70, 92, 14, 40, (1, 5)), (-150, 82, 10, 52, (3, 4, 9)), (-235, 96, 16, 38, (0, 7)), (-325, 74, 12, 60, (2, 6, 10)), (-420, 88, 14, 46, (4, 8)), (-520, 62, 12, 70, (1, 9, 11)),
]


def observatory(P):
    P.zone, P.group = "심연 관측실", "방"
    x0, x1, z0, z1 = M.VIEW
    F, h = M.FALL2, 120
    gx0, gx1, gz0, gz1 = GLASS
    for i, q in enumerate(((x0, gx0, z0, z1), (gx0, gx1, z0, gz0), (gx0, gx1, gz1, z1), (gx1, x1, z0, z1))):
        ground(P, *q, F, i, BLACK, SL, 2.4)
    for n, (lo, hi, back) in enumerate(((F - 1, F + 50, 0), (F + 50, F + h, 5))):
        for ax, v, o, a, b in (("x", z0, -1, x0, x1), ("x", z1, 1, x0, x1), ("z", x0, -1, z0, z1), ("z", x1, 1, z0, z1)):
            bank(P, ax, v + o * back, o, a, b, lo, hi, n + (o > 0), BLACK, ext=2 + back * 2)
            if n:
                p, q = sorted((v + o * (back - 6), v + o * (back + 2)))
                P.box("벽 턱", *((a, b, lo - 1.4, lo + .2, p, q) if ax == "x" else (p, q, lo - 1.4, lo + .2, a, b)), "blk2", SL)
    d, w = M.DROP2, WIND3
    cut = [x0 - 7, w[0], w[1], d[0], d[1], x1 + 7]
    for a, b in zip(cut, cut[1:]):
        for c, e in {w[0]: ((z0 - 7, w[2]), (w[3], z1 + 7)), d[0]: ((z0 - 7, d[2]), (d[3], z1 + 7))}.get(a, ((z0 - 7, z1 + 7),)):
            P.box("굴천장", a, b, F + h, F + h + 6, c, e, "blk1", SL)
    for i, (a, b, c, e, t) in enumerate(((3650, 3726, 1040, 1150, 16), (3700, 3770, 1140, 1232, 24), (3840, 3930, 966, 1070, 18), (3900, 3976, 1050, 1130, 30), (3780, 3870, 1130, 1220, 14), (3646, 3710, 966, 1030, 26))):
        P.box("천장 덩이", a, b, F + h - t, F + h + 1, c, e, BLACK[i % 5], SL)
    P.box("받이 못", d[0] - 6, d[1] + 6, F - .4, F + .12, d[2] - 6, d[3] + 6, "murkD", MUD, hit=False)
    P.group = "창"                                                            # 바닥에 난 창: 볼 수만 있다. 유리 = 굳은 심연의 껍질
    P.box("심연의 창", gx0, gx1, F - 2.4, F - .1, gz0, gz1, "vioD", "SmoothPlastic", t=.86)
    for i, (a, b, c, e) in enumerate(((gx0 - 5, gx1 + 4, gz0 - 5, gz0), (gx0 - 5, gx1 + 4, gz1, gz1 + 5), (gx0 - 5, gx0, gz0, gz1), (gx1, gx1 + 5, gz0, gz1))):
        P.box("창 테", a, b, F - 6, F + 1.1, c, e, ("blk2", "v1")[i % 2], SL)
    for i, (x, z, l, yaw) in enumerate(((3906, 1160, 40, 32), (3940, 1190, 52, -24), (3912, 1212, 30, 70), (3954, 1156, 26, 8))):
        crack(P, x, F - .22, z, l, yaw, .22, 20, .5)
    for z in (1162, 1208):
        P.put("빛 자리", (1, 1, 1), ((gx0 + gx1) / 2, F - 12, z), "vio", "SmoothPlastic", t=1.0, hit=False, light=[172, 112, 250, 60, 4])
    P.group = "심연"
    cx, cz = (gx0 + gx1) / 2, (gz0 + gz1) / 2
    for k in range(16):                                                      # 우물 벽
        a = math.radians(k * 22.5)
        P.put("심연 벽", (54, 640, 12), (cx + math.sin(a) * 132, F - 326, cz + math.cos(a) * 132), ("blk1", "blk0", "v3")[k % 3], SL, (0, math.degrees(a), 0), hit=False)
    for n, (y, r, t, w, gone) in enumerate(RINGS):
        for k in range(12):
            if k in gone:
                continue
            a = math.radians(k * 30 + n * 11)
            P.put("심연의 땅", (r * .5, t, w), (cx + math.sin(a) * (r + w / 2), F + y - k * 5 % 7, cz + math.cos(a) * (r + w / 2)), ("v1", "blk2", "v0", "v3")[(k + n) % 4], SL, (0, math.degrees(a), 0), hit=False)
            if k % 3 == n % 3:                                               # 고리 위에 부러진 신전 기둥
                P.put("심연 기둥", (5, 26 - n * 2, 5), (cx + math.sin(a) * (r + 12), F + y + t / 2 + 12 - n, cz + math.cos(a) * (r + 12)), "pale", "Marble", (0, math.degrees(a), (k * 7 % 13) - 6), hit=False)
            if k % 4 == 1:
                P.put("심연 불빛", (3, 3, 3), (cx + math.sin(a) * (r + 6), F + y + t / 2 + 3, cz + math.cos(a) * (r + 6)), "vio", "Neon", (30, 40, 0), hit=False, light=[168, 108, 244, 60, 2])
    P.box("심연 바닥빛", cx - 130, cx + 130, F - 648, F - 640, cz - 130, cz + 130, "vioD", "Neon", hit=False)
    # 순례자의 유해: 벗어 놓은 옷, 등짐, 그리고 바위에 박힌 못 한 쌍. 시신은 없다
    P.group = "순례자의 유해"
    x, z = 3706, 1164
    for i, (r, h, ox) in enumerate(((22, 1.1, 0), (15, 2.2, 1), (9, 3.3, -1))):
        P.box("유해 단", x - r + ox, x + r + ox, F - 1, F + h, z - r * .8, z + r * .8, ("blk2", "v1", "v2")[i], SL)
    y = F + 3.3
    P.box("접어 둔 옷", x - 4.4, x + 1, y, y + .9, z - 2.4, z + 2.4, "clothD", "Fabric", hit=False)
    P.box("접어 둔 옷", x - 3.8, x + .4, y + .9, y + 1.5, z - 1.9, z + 1.9, "cloth", "Fabric", hit=False)
    P.box("등짐", x - 8, x - 5, y, y + 3.6, z - 1.8, z + 1.6, "oldD", "Fabric")
    P.box("등짐 덮개", x - 8.2, x - 4.8, y + 3, y + 4, z - 2, z + 1.8, "rust", "Fabric", hit=False)
    for s in (-1, 1):                                                        # 순례자 전용 무기(겉모습): 큰 못 한 쌍
        P.put("순례자의 못", (.9, 8.4, .9), (x + 4 + s * 1.7, y + 3.6, z), "iron2", "Metal", (s * 4, 12, s * 9), hit=False, **(dict(tags=["PilgrimRelic"], light=[196, 176, 255, 44, 3.4]) if s > 0 else {}))
        P.put("못 머리", (2, .9, 2), (x + 4 + s * 1.7 - s * 9 * .07, y + 7.8, z + s * .3), "rust", "Metal", (s * 4, 12, s * 9), hit=False)
        P.put("못에 감은 천", (1.2, 1.6, 1.2), (x + 4 + s * 1.7 - s * .3, y + 5.4, z), "clothD", "Fabric", (s * 4, 12, s * 9), hit=False)
    P.group = "빛"
    for x, z, f, hh in ((x0 + 2, 1040, "W", 14), (3700, z0 + 2, "N", 18), (3860, z0 + 2, "N", 12), (x1 - 2, 1050, "E", 16), (3770, z1 - 2, "S", 14)):
        fungi(P, x, F + hh, z, f, 2.4)
    for x, z in ((3926, 1130), (3760, 1100), (3850, 1200), (3926, 1216), (3706, 1190), (3690, 1040)):
        P.put("빛 자리", (1, 1, 1), (x, F + 16, z), "vio", "SmoothPlastic", t=1.0, hit=False, light=[160, 120, 240, 60, 2.6])


DEEP_VIEWS = [   # (이름, 선 자리 x z, 볼 자리 x z, 볼 높이, 사람, 바닥)
    ("호수 떨어진 자리", 1946, 1420, 1800, 1290, D + 50, True, D), ("호수에서 목으로", 2030, 1500, 2230, 1510, D + 10, True, D + 1), ("호수 바람 기둥", 2060, 1240, 2110, 1150, D + 20, True, D),
    ("미로 어귀", 2420, 1510, 2560, 1510, D + 6, True, D), ("잠긴 골목", 2690, 1440, 2690, 1330, D + 6, True, D), ("똑같은 집 마당", 2690, 1395, 2690, 1310, D + 6, True, D - 4), ("골목 안", 2720, 1230, 2860, 1230, D + 4, True, D - 4),
    ("뿌리 길", 2610, 1340, 2610, 1200, D + 8, True, D), ("뿌리 방", 2580, 1140, 2620, 1100, D + 12, True, D), ("별의 파편", 2490, 1270, 2470, 1330, D + 5, True, D), ("가라앉은 배", 2575, 942, 2560, 962, D + 12, True, D + 8), ("옷가지 방", 2478, 1430, 2440, 1424, D + 6, False, D),
    ("진흙 골", 2930, 1480, 2930, 1340, D + 6, True, D), ("진흙 구덩이", 3000, 1465, 3060, 1440, D + 6, True, D), ("세 갈래 방", 2880, 1080, 2920, 1130, D + 8, True, D), ("긴 내림길", 3150, 1050, 3150, 1300, D - 4, True, D + 8), ("막힌 벽 앞 홀", 3210, 1480, 3560, 1470, E + 14, True, E), ("막힌 벽", 3582, 1488, 3590, 1420, E + 18, True, E),
    ("보스방", 3390, 1370, 3390, 1000, E + 26, True, E), ("보스방 옆", 3280, 1200, 3500, 1060, E + 30, True, E), ("열리는 길", 3590, 955, 3642, 1010, E + 6, True, E), ("관측실", 3680, 1010, 3900, 1190, M.FALL2 + 8, True, M.FALL2), ("심연의 창", 3926, 1134, 3926, 1190, M.FALL2 - 70, True, M.FALL2), ("순례자의 유해", 3740, 1130, 3706, 1164, M.FALL2 + 5, True, M.FALL2),
    ("떨어지는 중", 1940, 1330, 1938, 1301, -300, False, -270), ("떨어지는 중 2", 1930, 1330, 1948, 1302, -770, False, -745),
]
WALK = [[(1940, 1330, D), (1950, 1440, D), (2000, 1500, D), (2230, 1510, D), (2410, 1510, D)]] + [[(*at(c, r), D + M.level(c, r)) for c, r in p] for p in ([(0, 30), (18, 30)] + M.ROUTES[0][2][1:], [(14, 30)] + M.ROUTES[1][2][1:], [(26, 30)] + M.ROUTES[2][2][1:])] + [
    [(3130, 1030, D + 8), (3150, 1060, D + 8), (3150, 1420, E), (3170, 1480, E), (3380, 1480, E), (3580, 1480, E)], [(3590, 1400, E), (3590, 1350, E), (3520, 1350, E), (3390, 1200, E), (3500, 960, E), (3548, 955, E)], [(3570, 955, E), (3640, 955, E), (3640, 1070, E), (3770, 1070, E)],
    [(3802, 1070, M.FALL2), (3760, 1120, M.FALL2), (3730, 1160, M.FALL2)], [(3802, 1070, M.FALL2), (3746, 1010, M.FALL2)]]
SPOTS = [("수렁 바닥", 2010, D, 1398), ("미로 어귀", 2420, D, 1510), ("막힌 벽 앞", 3480, E, 1480), ("히든 보스방", 3390, E, 1300), ("심연 관측실", 3780, M.FALL2, 1130)]


def build(P, S, views, spots, doors):
    n = len(P.rows)
    for f in (falling, lake, neck, labyrinth, descent, antechamber, sealed, lair, beyond, observatory):
        f(P)
    views += [[name, x, z, y, tx, tz, ty, who] for name, x, z, tx, tz, ty, who, y in DEEP_VIEWS]
    spots += [dict(zone="가라앉은 호수", tag="TeleportSpot", name=name, at=[x, y + 3, z], yaw=0, attributes=dict(Region="늪지대", SpotName=name, Order=20 + i)) for i, (name, x, y, z) in enumerate(SPOTS)]
    gates = {"%s/%s" % (m[0], m[1]) for m in P.models if "OwnDoor" in m[2]}
    rows = [r for r in P.rows if r[8] and r[0] not in gates]
    lo, hi, _ = B.world_boxes(rows)
    bad = ["지하 길 %d %s" % (i, v) for i, w in enumerate(WALK) for v in CB.walk_check(lo, hi, w, lambda x, z: -9999, 2.6)]
    for name, (x0, x1, z0, z1), y0, y1 in (("떨어지는 굴", M.HOLE, D + 2, 30), ("더 깊은 굴", M.DROP2, M.FALL2 + 2, E + 20), ("되돌아오는 바람", WIND3, M.FALL2 + 2, E + 20), *((a, b, D + 4 if b[0] < 2200 else D - 12, d + 30) for a, b, c, d in M.WIND)):   # 떨어지고 올라가는 몸(폭 6)이 걸리면 안 된다
        a, b, c, d = x0 + 7, x1 - 7, z0 + 7, z1 - 7
        hit = (lo[:, 0] < b) & (hi[:, 0] > a) & (lo[:, 2] < d) & (hi[:, 2] > c) & (lo[:, 1] < y1) & (hi[:, 1] > y0)
        bad += ["%s 막힘 %s %s" % (name, rows[i][1], rows[i][6][:3]) for i in np.where(hit)[0]]
    print("지하 부품 %d" % (len(P.rows) - n))
    return bad
