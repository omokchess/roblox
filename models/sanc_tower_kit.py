# -*- coding: utf-8 -*-
"""sanc_tower_kit.py — 탑의 성역의 새 탑(2026-12-28 사용자 "탑도 새로 모델링. 지금 형태는 너무 심심함"). 놓는 곳 = tools/sanc_tower.py

  blender -b -P models/sanc_tower_kit.py · -- sheet [이름 …] · -- 이름 …     약속은 mine_kit.py 와 같다(블렌더 (x, y, z) = 로블록스 (-x, z, y))
모든 틀의 원점이 같다: 탑 가운데, 기단 윗면(로블록스 y 13). 그래서 전부 한자리에 놓으면 탑이 된다.
팔각 몸통 일곱을 쌓았고 몸통마다 짜임이 다르다: 밑동(문 넷·버팀벽 넷) → 벽감 → 세로 갈빗대 → 통짜 돌 → 뚫린 기둥층 → 네모 틀 → 뜯긴 머리. 속은 비어 밑에서 꼭대기 빛이 보인다.
겉에는 끊어진 돌계단이 두 바퀴 반 감긴다. 북동쪽(블렌더 -x -y)이 뜯겼다 — 떨어진 탑 토막이 나온 자리.
2026-12-28 2차(사용자 "높이가 낮아진 것 같고 부숴짐이 슴슴하다"): 몸통 함수의 치수는 처음 그대로 두고, 돌이 쌓이는 순간 place() 가 ① 위로 갈수록 덜 가늘고 더 높게 늘리고 ② 구멍·균열에 걸린 돌을 빼거나 밀어내고 ③ 허리(376) 위를 통째로 기울인다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sanc_kit as S  # noqa: E402
from mathutils import Matrix  # noqa: E402
from sanc_kit import A, AT, C, PI, RX, RY, RZ, V, frag, plank, quad, slab  # noqa: E402

ST = ("TStone", "TStoneL", "TStone", "TStoneL", "TStoneL", "TStone", "TStoneL")                        # 튀어나온 돌은 밝게
SW = ("TStoneD", "TStoneD", "TStoneD", "TStoneD", "TWeather", "TStoneD", "TStoneD")                    # 들어간 벽은 어둡게: 그늘에서도 짜임이 읽힌다
SP = ("TStone", "TStone", "TWeather", "TStone", "TStone", "TStone", "TStoneL")                         # 통짜 벽
E8 = math.tan(PI / 8)                                                                               # 팔각 한 면의 반폭 = 안반지름 × E8
BITE = math.atan2(-1, -1)                                                                          # 뜯긴 쪽
F8 = lambda k: RZ(k * PI / 4 + PI / 2)                                                             # 짝수 = 문 쪽(동서남북), 홀수 = 귀. 면은 -y  # noqa: E731


# ================================================================ 늘리기와 부서짐(손 표)
STRETCH = [(-99, -99, 1.0), (62, 62, 1.0), (100, 101, 1.0), (150, 156, 1.05), (232, 250, 1.14), (306, 336, 1.2), (376, 412, 1.30), (446, 512, 1.36), (604, 668, 1.36)]        # (처음 높이, 새 높이, 굵기 배)
BREAK, TILT, LIFT, CORE = 376, .14, 10, (-15.5, -15.5, 715)                                                       # 허리가 끊긴 높이 · 윗몸통이 기운 각(북동으로) · 뜬 틈 · 코어 높이
BITES = [(-2.25, 262, 62, 78), (.22, 306, 50, 60), (1.85, 196, 40, 48), (-.68, 150, 44, 46), (.95, 530, 42, 52), (-1.15, 480, 30, 46), (2.75, 366, 34, 34)]        # (방향, 높이, 반폭, 반높이). 0 = 서쪽(서문에서 보이는 쪽), 1.57 = 남, -2.36 = 북동
PLUG = [(46, 58, 30, .5, -.35, .2), (40, 62, -34, .45, .4, -.25), (34, 40, 26, .5, -.3, .3), (40, 34, 20, .4, .35, .2), (36, 30, -26, .5, .3, .25), (30, 26, 18, .45, -.4, -.2), None]        # 구멍에서 통째로 떨어져 나온 벽 한 판: (밖으로, 위로, 옆으로, 남는 크기, 숙임, 돎)
CRACKS = [((-1.45, 222), (-1.0, 258), (-.72, 300), (-.3, 326)), ((.8, 330), (1.2, 362), (1.45, 410)), ((1.6, 152), (1.3, 124), (1.42, 96), (1.2, 70)), ((-2.7, 190), (-2.95, 156), (-2.75, 118), (-3.0, 84))]    # 구멍에서 뻗은 균열
LOOSE = random.Random(9)
ON = [False]
UP = AT(0, 0, LIFT) @ AT(80 * math.cos(-2.356), 80 * math.sin(-2.356), 412) @ Matrix.Rotation(TILT, 4, V((-math.sin(-2.356), math.cos(-2.356), 0))) @ AT(-80 * math.cos(-2.356), -80 * math.sin(-2.356), -412)


def stretch(z):
    for (a, p, f), (b, q, h) in zip(STRETCH, STRETCH[1:]):
        if z < b or b == 604:
            t = (z - a) / (b - a)
            return p + (q - p) * t, f + (h - f) * min(1, t), (q - p) / (b - a)


def wound(th, z):
    """그 자리가 얼마나 다쳤나: 1 아래 = 뜯겨 나감, 1.16 아래 = 들뜸"""
    arc = lambda a: ((th - a + PI) % (2 * PI) - PI) * 74                                               # noqa: E731
    d = min(math.hypot(arc(a) / w, (z - y) / h) for a, y, w, h in BITES) + .13 * math.sin(th * 9 + z * .09) + .09 * math.sin(th * 4 - z * .21)
    for pts in CRACKS:
        for i, ((a, y), (b, q)) in enumerate(zip(pts, pts[1:])):
            x, L = arc(a), arc(a) - arc(b)
            t = max(0, min(1, (-x * -L + (z - y) * (q - y)) / (L * L + (q - y) ** 2)))
            d = min(d, math.hypot(x + L * -t, z - y - (q - y) * t) / (8.5 - 1.7 * (i + t)))
    if z > 380:
        d = min(d, abs(z - 412) / (7 + 6 * math.sin(th * 3 + 1) + 3 * math.sin(th * 7)) if math.sin(th * 3 + 1) > -.8 else 9)
    return d


def place(m, M, c, size):
    """돌 하나의 새 자리(없어지면 None). c = 돌 가운데, size = 가장 긴 변"""
    z, f, k = stretch(c.z)
    p, r, th = V((c.x * f, c.y * f, z)), math.hypot(c.x, c.y) * f, math.atan2(c.y, c.x)
    d = wound(th, z) if z > 70 and r > 12 else 9
    q, rnd, whole = Matrix(), LOOSE, None
    out = V((math.cos(th), math.sin(th), 0))
    if d < 1 and 46 < r < 100:
        for (a, y, w, h), t in zip(BITES, PLUG):
            if t and math.hypot(((th - a + PI) % (2 * PI) - PI) * 74 / w, (z - y) / h) + .1 * math.sin(th * 13 + z * .13) < t[3]:
                o, at = V((math.cos(a), math.sin(a), 0)), V((64 * math.cos(a), 64 * math.sin(a), y))
                whole = AT(*(at + o * t[0] + V((-o.y, o.x, 0)) * t[2] + V((0, 0, t[1])))) @ RZ(a) @ RZ(t[5]) @ RY(t[4]) @ RX(t[5] * .8) @ RZ(-a) @ AT(*-at)
    if whole:
        pass
    elif d < 1:
        if r < 50 or not 4.5 < size < 22 or m in ("TJoint", "TBlue") or rnd.random() > .13:
            return None
        u = rnd.random() ** 1.7                                                                     # 떨어져 나온 돌: 구멍 앞에 몰리고 멀어질수록 드물고 높다
        p += out * (10 + 60 * u) + V((rnd.uniform(-8, 8), rnd.uniform(-8, 8), rnd.uniform(-6, 10) + 60 * u))
        q = RZ(rnd.uniform(-1, 1) * (.4 + 2 * u)) @ RX(rnd.uniform(-1, 1) * (.4 + 2 * u)) @ RY(rnd.uniform(-1, 1)) @ Matrix.Scale(1.15 - .4 * u, 4)
    elif d < 1.16:                                                                                   # 가장자리: 들떠서 밀려 나온 돌
        e = (1.16 - d) * 5
        p += out * rnd.uniform(-.5, 4) * e
        q = RZ(rnd.uniform(-.2, .2) * e) @ RX(rnd.uniform(-.16, .16) * e) @ RY(rnd.uniform(-.16, .16) * e)
    elif z > 70 and size < 16 and rnd.random() < (.03 if d < 1.5 else .004):                            # 군데군데 이 빠진 자리
        return None
    if m == "TJoint" and d < 1.3:
        return None
    return (UP if c.z >= BREAK else Matrix()) @ (whole or Matrix()) @ AT(*p) @ q @ Matrix.Diagonal((f, f, k, 1)) @ AT(-c.x, -c.y, -c.z) @ M


_loft, _frag = C.loft, frag


def loft(g, m, M, rings):
    if ON[0]:
        v = [M @ V(p) for r in rings for p in r]
        lo, hi = (V([f(p[i] for p in v) for i in range(3)]) for f in (min, max))
        M = place(m, M, (lo + hi) / 2, max(hi - lo))
        if M is None:
            return
    _loft(g, m, M, rings)


def frag(g, m, M, w, d, h, *a):
    if ON[0]:
        M = place(m, M, M @ V((0, 0, h / 2)), max(w, d, h))
        if M is None:
            return
    was, ON[0] = ON[0], False
    _frag(g, m, M, w, d, h, *a)
    ON[0] = was


C.loft = loft


def broken(f, seed):
    def go(g):
        LOOSE.seed(seed)
        ON[0] = True
        f(g)
        ON[0] = False
    return go


def blk(g, m, M, w, d, h, c=.5):
    """벽돌 하나: 앞(-y) 모서리만 깎은 상자. 원점 = 앞면 아래 가운데, 깊이는 +y"""
    c = min(c, w * .2, h * .2)
    a, b = w / 2, h / 2
    quad(g, m, M @ AT(0, d, b) @ RX(PI / 2), [(a, b, 0), (a, b, d - c), (a - c, b - c, d)])


def face(g, k, a, z0, z1, depth, seed, course=7.0, L=13.0, hole=None, lean=0.0, jut=.7, w=None, tone=SP):
    """팔각 한 면의 돌벽. hole(x, z) 참이면 비운다(뚫린 데). lean = 위로 갈수록 안으로 들어가는 깊이"""
    rnd = random.Random(seed * 97 + k * 13)
    n = max(1, round((z1 - z0) / course))
    for i in range(n):
        lo, hi = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        r = a - lean * (i + .5) / n
        half = (w or r * E8)
        cuts, x = [-half], -half + L * (.5 if i % 2 else 1) * rnd.uniform(.85, 1.1)
        while x < half - L * .4:
            cuts.append(x)
            x += L * rnd.uniform(.8, 1.2)
        cuts.append(half)
        for x0, x1 in zip(cuts, cuts[1:]):
            for u, v in split(x0, x1, (lo + hi) / 2, hole):
                m = tone[rnd.randrange(7)]
                blk(g, m, F8(k) @ AT((u + v) / 2, -r - rnd.uniform(0, jut), lo), v - u, depth, hi - lo)


def split(x0, x1, z, hole):
    """구멍에 걸리는 돌은 구멍 가장자리까지만 남긴다"""
    if not hole:
        return [(x0, x1)]
    n = max(2, round((x1 - x0) / .5))
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    out, s = [], None
    for u, v in zip(xs, xs[1:]):
        if hole((u + v) / 2, z):
            if s is not None:
                out.append((s, u))
            s = None
        elif s is None:
            s = u
    if s is not None:
        out.append((s, x1))
    return [q for q in out if q[1] - q[0] > .8]


def ring(g, m, r0, r1, z0, z1, ks=range(8), c=.6, parts=2):
    """팔각 고리(이음이 딱 맞는 사다리꼴 돌): 처마 · 바닥 · 눈구멍"""
    for k in ks:
        for j in range(parts):
            t0, t1 = -1 + 2 * j / parts, -1 + 2 * (j + 1) / parts
            rows = []
            for z, q in ((z0, c), (z0 + c, 0), (z1 - c, 0), (z1, c)):
                o = r1 - q
                rows.append([V((x * r * E8, -r, z)) for x, r in ((t0, o), (t1, o), (t1, r0), (t0, r0))])
            C.loft(g, m if isinstance(m, str) else m[(k * parts + j) % len(m)], F8(k), rows)


def cornice(g, a, z, ks=range(8), out=5.0, teeth=7):
    """층과 층 사이 처마: 이 · 받침 띠 · 두꺼운 갓돌. z = 윗면"""
    ring(g, "TStoneD", a - 4, a + out * .35, z - 8.6, z - 6.2, ks, .4)
    for k in ks:
        for i in range(teeth):
            x = (i - (teeth - 1) / 2) * (2 * a * E8 / teeth)
            slab(g, "TStoneD", F8(k) @ AT(x, -a - out * .35, z - 6.3), 2.6, out * .9, 2.4, .25)
    ring(g, ("TStoneL", "TStone", "TStoneL"), a - 4, a + out, z - 4, z, ks, .7)


def eye(g, a, z, r=30.0, ks=range(8)):
    """속의 눈구멍: 밑에서 올려다보면 고리가 겹겹이 좁아진다"""
    ring(g, ("TStone", "TStoneD"), r, a - 7, z - 5, z - 1, ks, .6, 1)


def stack(g, M, w, d, z0, z1, seed, course=7.4):
    """버팀벽 한 단: 켜마다 엇갈려 쌓은 큰 돌. 원점 = 바닥 가운데, w = x 폭, d = y 깊이"""
    n = max(1, round((z1 - z0) / course))
    for i in range(n):
        lo, h = z0 + (z1 - z0) * i / n, (z1 - z0) / n
        parts = 2 if d > 16 else 1
        for j in range(parts + i % 2):
            q = parts + i % 2
            slab(g, ST[(i * 3 + j * 2 + seed) % 7] if (i * 5 + j + seed) % 8 else "TWeather", M @ AT((.18, -.2, .05)[(i + j) % 3], -d / 2 + d * (j + .5) / q, lo), w + (.3, 0, .5)[i % 3], d / q - .03, h - .04, .45)


# ================================================================ 밑동
A0, H0 = 86.0, 62.0


def portal(x, z):
    x = abs(x)
    return (x < 14 and z < 34) or (x < 10.5 and z < 40.5) or (x < 6.5 and z < 47)


def slits(x, z):
    return abs(abs(x) - 26.5) < 2 and 20 < z < 42


def base(g):
    """밑동(높이 62): 동서남북 큰 문. 문틀은 밖으로 네 겹, 위는 층진 박공"""
    for k in range(8):
        gate = k % 2 == 0
        face(g, k, A0, 0, 53, 13, 3, 7.6, 14, (lambda x, z: portal(x, z) or slits(x, z)) if gate else None, 3.0)
        if gate:
            M = F8(k)
            for i, (x, y, h) in enumerate(((16.6, 3.0, 42), (21.0, 5.4, 49), (25.4, 7.8, 38))):
                for s in (-1, 1):
                    n = round(h / 8.4)
                    for j in range(n):
                        slab(g, ST[(i + j * 2) % 7], M @ AT(s * x, -A0 - y / 2 + 1, h * j / n), 4.2, y + 4, h / n - .05, .4)
                    slab(g, "TStoneD", M @ AT(s * x, -A0 - y / 2 + .6, h), 5.6, y + 5.4, 2.4, .4)
            for i, (w, y, z) in enumerate(((40, 4.2, 44.4), (47.4, 6.2, 51.4), (34, 5.6, 57.6), (20, 5.0, 63.6), (9, 4.6, 69.4))):
                slab(g, ("TStoneL", "TStone", "TStoneD", "TStoneL", "TStone")[i], M @ AT(0, -A0 - y / 2 + 2.4, z), w, y + 5, 6.3 if i else 7, .6)
            for x, z in ((0, 58.4),):                                                                   # 박공의 푸른 정육면체 자국
                slab(g, "TBlue", M @ AT(x, -A0 - 5.9, z + 2.9) @ RY(PI / 4) @ AT(0, 0, -1.6), 3.2, 1.0, 3.2, .2)
            for s in (-1, 1):                                                                           # 문 앞 등받침
                slab(g, "TStoneD", M @ AT(s * 31, -A0 - 4.6, -.4), 6.4, 6.4, 4, .5)
                slab(g, "TStone", M @ AT(s * 31, -A0 - 4.6, 3.6), 4.6, 4.6, 6.4, .5)
                slab(g, "TStoneL", M @ AT(s * 31, -A0 - 4.6, 10), 6.6, 6.6, 1.8, .4)
                quad(g, "TAmber", M @ AT(s * 31, -A0 - 4.6, 11.8), [(1.7, 1.7, 0), (1.9, 1.9, 1.6), (.4, .4, 4.2)])
        else:
            ring(g, "TStoneD", A0 - 4, A0 + 3.4, -.5, 7, (k,), .9, 3)
    cornice(g, A0 - 3, H0, out=6.4, teeth=9)
    ring(g, ("TStoneD", "TStone", "TStoneD", "TStoneL"), 58, A0 - 7, H0 - 5, H0 - .6, range(8), .3, 3)


def hall(g):
    """속 큰방: 팔각 기둥 여덟과 테두리보, 바닥 가운데 푸른 금이 박힌 단"""
    for k in range(8):
        M = RZ(k * PI / 4 + PI / 8) @ AT(0, -67, 0)
        quad(g, "TStoneD", M, [(8.4, 8.4, -.5), (8.4, 8.4, 3), (7.2, 7.2, 4.4)])
        for i in range(6):
            slab(g, ST[(i + k * 3) % 7], M @ AT(0, 0, 4.4 + 6.9 * i), 12, 12, 6.86, .7)
            for s in (-1, 1):
                slab(g, "TJoint", M @ AT(s * 2.8, -6.05, 5.2 + 6.9 * i), 1, .4, 5.2, .1) if i % 2 else None
        quad(g, "TStoneD", M @ AT(0, 0, 45.8), [(6, 6, 0), (8.6, 8.6, 3.2), (8.6, 8.6, 5)])
        slab(g, "TStoneL", F8(k) @ AT(0, -62, 49), 44, 9, 7.4, .5)                                     # 기둥 사이 들보
        for s in (-1, 1):
            slab(g, "TStone", F8(k) @ AT(s * 15.6, -62, 44.4), 9, 7.6, 4.7, .5)
    for i, (r, z) in enumerate(((25, 0), (20.5, 1.1), (16, 2.2))):
        ring(g, ("TStone", "TStoneL") if i % 2 else ("TStoneD", "TStone"), 1.0 if i == 2 else r - 6, r, z - .6, z + 1.1, range(8), .25, 1)
    for k in range(8):
        slab(g, "TBlue", F8(k) @ AT(0, -8.6, 3.22), .5, 9.4, .16, .03)
        slab(g, "TBlue", F8(k) @ AT(0, -13.4, 3.22), 10.4, .5, .16, .03)
        slab(g, "TBlue", RZ(PI / 8) @ F8(k) @ AT(0, -18.8, 2.12), .5, 2.2, .16, .03)


def fins(ks):
    def f(g):
        """귀마다 선 버팀벽: 안으로 물러나며 세 단, 끝에 뾰족탑. 팔이 탑 몸통을 받친다. 북동쪽 것은 순례자들이 허물었다"""
        for k in ks:
            M, low = F8(k), k == 5
            for i, (r0, r1, w, z0, z1) in enumerate(((82, 134, 24, -.5, 24), (82, 125, 20, 24, 62), (84, 116, 16.4, 62, 100), (92, 112, 13, 100, 128))):
                if low and i == 3:
                    continue
                z1 = 84 if low and i == 2 else z1
                stack(g, M @ AT(0, -(r0 + r1) / 2, 0), w, r1 - r0, z0, z1 - 2.6, k + i * 2)
                if low and i == 2:
                    for q, (x, r, h) in enumerate(((-3.6, 90, 11), (3.8, 97, 7), (-2, 107, 5))):
                        frag(g, ("TStone", "TStoneD", "TWeather")[q], M @ AT(x, -r, z1 - 2.8), 8.6, 9.6, h, 40 + q, 5, .4)
                    continue
                slab(g, "TStoneL", M @ AT(0, -(r0 + r1) / 2 - .8, z1 - 2.6), w + 3, r1 - r0 + 1.6, 2.6, .6)          # 단 갓돌
                quad(g, "TStoneD", M @ AT(0, -r1 + 3.4, z1), [(w / 2, 4.4, 0), (w / 2 - .6, 1.2, 5)]) if i < 3 else None
                for s in (-1, 1):                                                                       # 옆면 깊은 홈
                    if i in (1, 2):
                        slab(g, "TJoint", M @ AT(s * (w / 2 + .2), -(r0 + r1) / 2 - 3, z0 + 6), 1.0, 7, z1 - z0 - 16, .2)
            if low:
                continue
            z = 128
            quad(g, "TStone", M @ AT(0, -102, z), [(7.4, 7.4, 0), (7.4, 7.4, 3), (5.2, 5.2, 4.6)])
            quad(g, "TStoneL", M @ AT(0, -102, z + 4.6), [(4.8, 4.8, 0), (3.6, 3.6, 30), (.5, .5, 38)])
            for q in S.Q4:
                quad(g, "TStoneD", M @ AT(0, -102, z + 3) @ q @ AT(0, -6.2, 0), [(1.5, 1.2, 0), (1.3, 1.0, 7), (.2, .2, 11)])
            n = 7                                                                                       # 받치는 팔: 활처럼 휜 이음돌
            for i in range(n):
                t0, t1 = PI / 2 * i / n, PI / 2 * (i + 1) / n
                p = [(94 - 26 * math.sin(t), 92 + 34 * (1 - math.cos(t))) for t in (t0, t1)]
                d = math.dist(*p)
                an = math.atan2(p[1][1] - p[0][1], p[0][0] - p[1][0])
                slab(g, ST[(i * 2 + k) % 7], M @ AT(0, -(p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2) @ RX(an) @ AT(0, 0, -3.4), 8.6, d + 1.2, 7.4, .5)
            plank(g, "TStoneL", tuple(M @ V((0, -96, 125))), tuple(M @ V((0, -66, 141))), 10, 4.4, 5, tuple((M.to_3x3() @ V((1, 0, 0)))), 0)
    return f


N, TURNS, TH0 = 176, 2.55, PI / 4 - .27


def stair_at(i):
    t = i / (N - 1)
    return TH0 + 2 * PI * TURNS * t, 62.6 + 440 * t, 83.5 - 29.5 * t


def near(th, z0, z1, wide=.17):
    """감긴 계단이 이 방향의 z0~z1 사이를 지나나"""
    return any(abs((stair_at(i)[0] - th + PI) % (2 * PI) - PI) < wide and z0 < stair_at(i)[1] < z1 for i in range(N))


def spike(g, k, a, z, w, h, seed, foot=9.0):
    """팔각 모서리의 귀첨탑: 벽에서 내민 까치발 위에 선 뾰족한 돌기둥"""
    if near(k * PI / 4 + PI / 8, z - foot - 4, z + h + 8):                                             # 계단이 지나는 모서리에는 안 세운다
        return
    M = RZ(k * PI / 4 + PI / 8 + PI / 2) @ AT(0, -a / math.cos(PI / 8) - w * .3, 0)
    quad(g, "TStoneD", M @ AT(0, w * .2, z - foot), [(w * .2, w * .15, 0), (w * .5, w * .55, foot * .8), (w * .5, w * .55, foot)])
    quad(g, "TStoneL", M @ AT(0, 0, z), [(w * .62, w * .62, 0), (w * .62, w * .62, 2.2), (w * .5, w * .5, 3)])
    for i in range(3):
        slab(g, ST[(i * 2 + seed) % 7], M @ AT(0, 0, z + 3 + h * .15 * i), w * .9, w * .9, h * .15 - .05, .4)
    quad(g, "TStoneD", M @ AT(0, 0, z + 3 + h * .45), [(w * .5, w * .5, 0), (w * .66, w * .66, 1.6), (w * .66, w * .66, 3)])
    quad(g, "TStone", M @ AT(0, 0, z + 6 + h * .45), [(w * .46, w * .46, 0), (w * .3, w * .3, h * .3), (.25, .25, h * .55)])


def bay(g, k, a, z, w=17.0, d=11.0, h=30.0):
    """몸통에서 내민 망루: 층진 까치발 위의 네모 방, 창 셋, 층진 지붕"""
    M = F8(k) @ AT(0, -a - d / 2 + 1.5, 0)
    for i in range(4):
        slab(g, ("TStoneD", "TStone")[i % 2], M @ AT(0, d * .12 * (3 - i), z - 13 + 3.3 * i), w * (.4 + .18 * i), d * (.76 + .12 * i) - d * .12 * (3 - i), 3.34, .4)
    slab(g, "TStoneL", M @ AT(0, 0, z), w + 3, d + 3, 2.6, .5)
    for x in (-1, 0, 1):
        for i in range(3):
            slab(g, ST[(i * 2 + x + k) % 7], M @ AT(x * (w / 2 - 1.9), -d / 2 + 2, z + 2.6 + (h - 8) / 3 * i), 3.8, 4, (h - 8) / 3 - .04, .35)
    slab(g, "TJoint", M @ AT(0, .8, z + 2.6), w - 1.4, d - 3, h - 8, .2)
    for q in (0, 1):
        slab(g, ("TStoneD", "TStone")[q], M @ AT(0, -d / 2 + 2.2, z + (2.6, h - 11.4)[q]), w - .6, 3.4, 6, .4)
    for s in (-1, 1):
        slab(g, "TStone", M @ AT(s * (w / 2 - .9), 1.4, z + 2.6), 2.2, d - 3, h - 8, .35)
    for i, (q, t) in enumerate(((2.6, 3), (.4, 3.4), (-3.4, 3.6), (-7.4, 4))):
        slab(g, ("TStoneL", "TStoneD", "TStone", "TStoneL")[i], M @ AT(0, 0, z + h - 5.4 + (0, 3, 6.4, 10)[i]), w + q, d + q, t, .5)
    quad(g, "TStone", M @ AT(0, 0, z + h + 8.6), [(2.2, 1.6, 0), (.3, .3, 11)])


# ================================================================ 몸통 일곱
def tier1(g):
    """벽감 층(62~150): 면마다 붙임기둥 넷, 깊은 벽감 셋, 가운데 벽감은 뚫린 창"""
    a = 70.0
    for k in range(8):
        M = F8(k)
        face(g, k, a, 62, 142, 10, 11, 7.3, 13, lambda x, z: abs(x) < 3 and 88 < z < 124 - abs(x), tone=SW)
        for x in (-25.6, -9, 9, 25.6):
            slab(g, "TStoneD", M @ AT(x, -a - 2, 62), 7.4, 8, 5, .5)
            for i in range(8):
                slab(g, ST[(i * 2 + k) % 7], M @ AT(x, -a - 1.7, 67 + 7.4 * i), 5.2, 6.4, 7.36, .4)
            slab(g, "TStoneD", M @ AT(x, -a - 2, 126.2), 7.2, 8.4, 3, .5)
        for i, x in enumerate((-17.3, 0, 17.3)):                                                        # 벽감 머리: 층진 아치
            for s in (-1, 1):
                slab(g, "TStoneD", M @ AT(x + s * 4.4, -a - 1.4, 118), 3.0, 5.4, 6.2, .3)
                slab(g, "TStone", M @ AT(x + s * 3.0, -a - 1.4, 123.8), 5.8, 5.6, 5.4, .3)
            slab(g, "TStoneL", M @ AT(x, -a - 1.8, 77.4), 11, 5.4, 2.4, .35)                          # 벽감 턱
            if i != 1:
                slab(g, "TWeather", M @ AT(x, -a - .5, 80), 6.6, 1.6, 37, .2)
        slab(g, "TStoneL", M @ AT(0, -a - 1.8, 129.2), 57, 7, 3.6, .5)
    for k in range(8):
        spike(g, k, a + 3.4, 150, 7.4, 40, k)
    cornice(g, a, 150, out=5.6)
    eye(g, a, 150, 36)


def tier2(g):
    """갈빗대 층(150~232): 면마다 뾰족한 세로 갈비 일곱, 사이사이 긴 틈"""
    a = 60.0
    for k in range(8):
        M = F8(k)
        face(g, k, a, 150, 224, 9, 21, 7.4, 12, lambda x, z: any(abs(x - q) < 1.3 for q in (-10.6, 10.6)) and 166 < z < 206, tone=SW)
        for i, x in enumerate((-21.2, -14.2, -7, 0, 7, 14.2, 21.2)):
            top = (206, 214, 210, 221, 210, 214, 206)[i] - (k * 3 + i) % 4
            y = 5.2 if i % 2 else 3.8
            for j in range(4):
                z0, z1 = 152 + (top - 160) * j / 4, 152 + (top - 160) * (j + 1) / 4
                slab(g, ST[(j + i * 2 + k) % 7], M @ AT(x, -a - y / 2 + 1, z0), 3.4 - .15 * j, y + 2, z1 - z0 - .05, .4)
            quad(g, "TStoneL", M @ AT(x, -a - y / 2 + 1, top - 8), [(2.1, y / 2 + 1.3, 0), (2.1, y / 2 + 1.3, 1.6), (.3, 1.2, 9)])
        for z in (172, 194):
            slab(g, "TStoneD", M @ AT(0, -a - .9, z), 2 * a * E8 + 1.4, 3.4, 2.8, .4)
    for k in (1, 3, 5, 7):
        spike(g, k, a + 2.6, 232, 8.6, 58, k + 2, 14)
        spike(g, k - 1, a + 2.6, 232, 8.6, 44, k, 14)
    cornice(g, a, 232, out=5)
    eye(g, a, 232, 32)


def tier3(g):
    """통짜 층(232~306): 위로 오므라드는 큰 돌. 면마다 깊은 네모 창 하나, 꼭대기에 톱니 담"""
    a = 57.0
    for k in range(8):
        M, z = F8(k), (252, 268)[k % 2]
        face(g, k, a, 232, 296, 12, 31, 10.7, 19, lambda x, h, z=z: abs(x) < 5 and z < h < z + 16, 5.0, 1.1)
        y = -a + 5 * (z + 8 - 232) / 64
        for s in (-1, 1):
            slab(g, "TStoneL", M @ AT(s * 6.6, y - .6, z - 1), 3.6, 5.4, 18, .5)
        slab(g, "TStoneL", M @ AT(0, y - 1, z + 16.6), 19, 6.4, 4, .6)
        slab(g, "TStoneD", M @ AT(0, y - 1.4, z - 4), 17, 6.4, 3.4, .6)
        for i in range(3):
            slab(g, ST[(i + k) % 7], M @ AT((i - 1) * 14.6, -52.6, 305.6), 7.6, 5, 7 if (k * 3 + i) % 7 else 3.4, .5)
    for k in (0, 2, 4, 6):
        bay(g, k, 53, 284, 19, 12, 34)
    cornice(g, 52, 306, (1, 3, 5, 7), out=5.4)
    eye(g, 54, 306, 28)


def tier4(g):
    """뚫린 층(306~376): 네모 기둥 열여섯 사이로 하늘이 보인다. 속에 가는 심지 탑"""
    for k in range(16):
        c = k % 2 == 0
        M = RZ(k * PI / 8 + PI / 2) @ AT(0, -(46.4 if c else 48.6), 0)
        slab(g, "TStoneD", M @ AT(0, 0, 305.6), 10, 10, 4.6, .6)
        for i in range(6):
            slab(g, ST[(i * 3 + k) % 7], M @ AT(0, 0, 310.2 + 7.5 * i), 7.4 if c else 8.4, 7.4 if c else 8.4, 7.46, .6)
        quad(g, "TStoneD", M @ AT(0, 0, 355.2), [(4, 4, 0), (5.8, 5.8, 3), (5.8, 5.8, 5)])
    ring(g, ("TStone", "TStoneL"), 40, 50.4, 360, 367.6, range(8), .5, 2)
    for k in range(8):
        face(g, k, 28, 305, 366, 6, 41, 7.6, 11, lambda x, z: abs(x) < 2.4 and 318 < z < 346, tone=SW)
    ring(g, "TStoneD", 22, 42, 365, 368, range(8), .4, 1)
    for k in range(8):
        spike(g, k, 48.6, 376, 6.6, (54, 38)[k % 2], k + 1, 10)
    cornice(g, 48, 376, out=5)


def tier5(g):
    """네모 틀 층(376~446): 굵은 돌 뼈대와 어긋 버팀, 칸 속은 깊다"""
    a = 46.0
    for k in range(8):
        M = F8(k)
        ok = lambda x, z, k=k: z < cut_top(math.atan2(-a, x) + k * PI / 4 + PI / 2)                    # noqa: E731
        face(g, k, a - 2, 376, 438, 8, 51, 7.7, 12, lambda x, z: (abs(abs(x) - 8.6) < 3.2 and 414 < z < 428) or not ok(x, z + 3.8), tone=SW)
        for x in (-17, 0, 17):
            for i in range(4):
                if ok(x, 392 + 15 * i):
                    slab(g, ST[(i + k) % 7], M @ AT(x, -a - .4, 377 + 15 * i), 5, 7, 14.95, .5)
        for i, z in enumerate((376.4, 404, 431.4)):
            for s in (-1, 1):
                if ok(s * 15, z + 7) and ok(s * 4, z + 7):
                    slab(g, ("TStoneD", "TStoneL", "TStoneD")[i], M @ AT(s * a * E8 / 2, -a - .8, z), a * E8 + 1.2, 7.2, 5, .5)
        for s in (-1, 1):
            f = 1 if (k + (s > 0)) % 2 else -1
            p, q = (s * 8.6 - 6 * f, 382.4), (s * 8.6 + 6 * f, 403.4)
            if ok(s * 8.6, 410):
                plank(g, "TStone", tuple(M @ V((p[0], -a + .2, p[1]))), tuple(M @ V((q[0], -a + .2, q[1]))), 3.4, 3.4, 3, tuple(M.to_3x3() @ V((0, 1, 0))), 0)
        for i in range(5):                                                                              # 뜯긴 자리
            x = -a * E8 + 2 * a * E8 * (i + .5) / 5
            z = cut_top(math.atan2(-a, x) + k * PI / 4 + PI / 2)
            if z < 442:
                frag(g, ("TStoneL", "TWeather", "TStone", "TStoneD")[(i + k) % 4], M @ AT(x, -a + 4.6, z - 6) @ RY((.14, -.1, .06)[i % 3]), 7, 9.6, 7 + (i * 3 + k) % 4, 170 + k * 8 + i, 5, .45)
    cornice(g, a, 446, WHOLE5, out=4.6)
    eye(g, a, 446, 26, WHOLE5)


def cut_top(th, z0=396.0, z1=604.0):
    """뜯긴 머리: 방향마다 남은 높이. 북동은 거의 바닥까지, 맞은편은 높은 칼날로 남았다"""
    d = abs((th - BITE + PI) % (2 * PI) - PI) / PI                                                     # 0 = 뜯긴 쪽, 1 = 맞은편
    return z0 + (z1 - z0) * max(0, d - .16) ** 1.25 + 9 * math.sin(th * 5) * (d > .2) + 6 * math.sin(th * 11 + 1)


WHOLE5 = [k for k in range(8) if min(cut_top(math.atan2(-46, x) + k * PI / 4 + PI / 2) for x in (-18, 0, 18)) > 450]   # 446 처마가 성한 면


def head(part):
    def f(g):
        """머리(446~584): 벽이 비스듬히 뜯겨 나갔다. 창 셋, 부러진 띠, 뜯긴 자리는 깨진 돌"""
        a = 45.0
        for k in (range(8) if part == 0 else ()):
            th = lambda x, k=k: math.atan2(-a, x) + k * PI / 4 + PI / 2                                # noqa: E731
            face(g, k, a, 446, 516, 9, 61, 7.0, 9.4, lambda x, z: z + 3.5 > cut_top(th(x)) or (k % 2 and abs(x) < 3 and 470 < z < 496), 0, .9)
        for k in (range(8) if part == 1 else ()):
            th = lambda x, k=k: math.atan2(-a, x) + k * PI / 4 + PI / 2                                # noqa: E731
            face(g, k, a, 516, 607, 9, 62, 7.0, 9.4, lambda x, z: z + 3.5 > cut_top(th(x)) or abs(x) < 2.6 and k % 2 and 528 < z < 548, 0, .9)
            half = a * E8
            for i in range(5):                                                                          # 뜯긴 자리
                x = -half + 2 * half * (i + .5) / 5
                z = cut_top(th(x))
                if z < 450:
                    continue
                frag(g, ("TStoneL", "TStone", "TWeather", "TStoneD")[(i + k) % 4], F8(k) @ AT(x, -a + 4.4, z - 5.6) @ RY((.12, -.1, .06)[i % 3]), 6.8, 9.4, 7.6 + (i * 3 + k) % 4, 200 + k * 8 + i, 5, .45)
            for z in (468, 512, 556):                                                                   # 부러진 띠: 벽이 남은 데만
                for j in range(4):
                    x = -half + 2 * half * (j + .5) / 4
                    if cut_top(th(x - half / 4)) > z + 6 and cut_top(th(x + half / 4)) > z + 6:
                        slab(g, "TStoneL" if j % 2 else "TStone", F8(k) @ AT(x, -a - .8, z), half / 2 - .05, 5, 4.6, .5)
            if k % 2 == 0:                                                                              # 세로 날개
                zt = min(cut_top(th(-3)), cut_top(th(3))) - 5
                for j in range(int((zt - 450) // 9)):
                    slab(g, ST[(j + k) % 7], F8(k) @ AT(0, -a - 2, 449 + 9 * j), 5, 6, 8.95, .5)
    return f


# ================================================================ 감긴 돌계단
GONE = [(58, 66), (112, 122), (149, 153)]                                                             # 끊긴 데


def stair(lo, hi):
    def f(g):
        """탑을 감아 오르는 돌계단: 벽에서 내민 까치발 위에 한 단씩. 세 군데 끊겼다"""
        for i in range(lo, hi):
            th, z, r = stair_at(i)
            if any(a <= i < b for a, b in GONE) or 266 < z < 334 and any(abs((th - k * PI / 2 + PI) % (2 * PI) - PI) < .2 for k in range(4)) or z + 14 > cut_top(th) and z > 380:
                continue
            edge = any(i in (a - 1, b) for a, b in GONE)
            M = RZ(th + PI / 2) @ AT(0, -r, z)
            w = 2 * PI * r * TURNS / (N - 1) + 1.1
            if edge:
                frag(g, "TStoneD", M @ AT(0, 0, -3.4), w, 10.4, 3.9, 300 + i, 5, .4)
                continue
            slab(g, ST[(i * 3) % 7], M @ AT(0, 0, -3.2), w, 11, 3.7, .35)
            if i % 3 == 0:
                slab(g, "TStoneD", M @ AT(0, 1.4, -6.2), 3.2, 8.4, 3.2, .4)
                slab(g, "TStone", M @ AT(0, 3.6, -9.2), 3.0, 4.4, 3.2, .4)
            if i % 7 != 5:
                slab(g, ("TStoneL", "TStone")[i % 2], M @ AT(0, -4.6, .4), w - .5, 1.9, 3.4 if i % 4 else 4.6, .3)
    return f


# ================================================================ 도는 고리와 조각(원점 = 제 가운데)
def hoopstone(r, spans, w, t, blue=False):
    def f(g, Q=AT(0, 0, 0)):
        """코어를 도는 부서진 돌고리"""
        for a0, a1 in spans:
            n = max(2, round((a1 - a0) * r / 9))
            for i in range(n):
                q = a0 + (a1 - a0) * (i + .5) / n
                L = (a1 - a0) * r / n
                M = Q @ RZ(q) @ AT(r, 0, -w / 2)
                if i in (0, n - 1):
                    frag(g, "TStoneD", M, t, L - .1, w * .94, int(r) + i + int(a0 * 9), 5, .42)
                    continue
                slab(g, ST[(i * 3 + int(r)) % 7], M, t, L - .06, w, .5)
                slab(g, "TStoneL", M @ AT(t * .3, 0, w * .2), t * .7, L * .62, w * .6, .4)
                if blue and i % 3 == 1:
                    slab(g, "TBlue", M @ AT(-t / 2 - .05, 0, w * .3), .5, L * .5, w * .16, .08)
    return f


def chunk(n):
    def f(g):
        """떠도는 벽 조각: 이음돌 두엇이 아직 붙어 있다"""
        for i, (x, y, z, w, d, h) in enumerate((((0, 0, -4, 12, 8, 8), (4, 1, 4, 8, 7, 6), (-5, 0, 3.8, 5, 7, 4)), ((0, 0, -3, 9, 9, 7), (-1, 0, 4, 6, 8, 5)), ((0, 0, -5, 7, 7, 10), (5, 0, -4, 5, 6, 6)))[n]):
            frag(g, ("TStoneL", "TStone", "TStoneD")[(i + n) % 3], AT(x, y, z), w, d, h, 400 + n * 5 + i, 4, .35)
    return f


SWIRL = 662                                                                                        # 이 위의 돌은 벽에 안 걸리니 코어 둘레를 돈다


def rise(n, swirl):
    def f(g):
        """뜯긴 머리에서 코어로 빨려 올라가는 돌: 아래는 벽에서 막 떨어진 큰 돌, 위로 갈수록 작고 드물게 감겨 오른다"""
        for i in range(n):
            rnd = random.Random(i * 7 + 3)
            t = rnd.random() ** 1.25
            a = BITE + rnd.uniform(-1, 1) * 3.1
            z0 = max(446, cut_top(a))
            top = stretch(z0)[0]
            p = UP @ V((61 * math.cos(a), 61 * math.sin(a), top + 5))
            b, r = a + 1.5 * t, 61 + 20 * math.sin(t * PI) - 34 * t * t
            w = rnd.uniform(7, 16) * (1.05 - .55 * t)
            at = p.lerp(V((r * math.cos(b), r * math.sin(b), CORE[2] + rnd.uniform(-34, 26))) + V((CORE[0], CORE[1], 0)), t)
            k = .25 + 2 * t
            if (at.z > SWIRL) != swirl:
                continue
            if swirl:
                at -= V(CORE)
            frag(g, ST[i % 7], AT(at.x, at.y, at.z) @ RZ(b + PI / 2) @ RX(rnd.uniform(-k, k)) @ RY(rnd.uniform(-k, k)), w * 1.25, w * .9, w * .8, 500 + i, 4, .35)
    return f


KIT = dict(Tw_Base=base, Tw_Hall=hall, Tw_Fins_A=fins((1, 3)), Tw_Fins_B=fins((5, 7)), Tw_1=tier1, Tw_2=tier2, Tw_3=tier3, Tw_4=tier4, Tw_5=tier5, Tw_Head_A=head(0), Tw_Head_B=head(1), Tw_Stair_A=stair(0, 90), Tw_Stair_B=stair(90, N), Tw_Rise=rise(130, False), Tw_Swirl=rise(130, True),
           Tw_Ring_A=hoopstone(38, ((.2, 2.3), (2.9, 4.4), (4.9, 5.9)), 8, 5, True), Tw_Ring_B=hoopstone(54, ((.5, 1.9), (2.5, 4.6), (5.2, 6.0)), 10, 6), Tw_Ring_C=hoopstone(66, ((0, 1.2), (1.9, 2.8), (3.5, 4.3), (4.9, 5.7)), 11, 7), Tw_Chunk_A=chunk(0), Tw_Chunk_B=chunk(1), Tw_Chunk_C=chunk(2))
KIT.update({n: broken(f, i) for i, (n, f) in enumerate(KIT.items()) if n not in ("Tw_Base", "Tw_Hall", "Tw_Rise", "Tw_Swirl") and n[:7] not in ("Tw_Ring", "Tw_Chun")})
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}


def whole(g, rings=True):
    for n, f in KIT.items():
        if n[:7] not in ("Tw_Ring", "Tw_Chun", "Tw_Swir"):
            f(g)
    if rings:
        for f, M in ((KIT["Tw_Ring_A"], RX(.5)), (KIT["Tw_Ring_B"], RX(-.7) @ RY(.3)), (KIT["Tw_Ring_C"], RY(.35))):
            f(g, AT(*CORE) @ M)
    quad(g, "TBlue", AT(*CORE) @ AT(0, 0, -12), [(12, 12, 0), (12, 12, 24)])


VIEW = [("멀리", (1130, 240, 60), (0, 0, 390), 40), ("뜯긴쪽", (-800, -800, 420), (0, 0, 390), 40), ("문앞", (420, 60, 20), (0, 0, 210), 20), ("남", (260, 1050, 200), (0, 0, 390), 36), ("속", (6, 0, 5), (0, .1, 600), 20), ("머리", (330, -330, 690), (0, 0, 590), 24)]


def look(out):
    """미리보기: 다 쌓은 모습을 여섯 자리에서"""
    import bpy
    from mathutils import Vector
    Z = A.Z
    Z.L.clear_scene()
    g = Z.R.G("X")
    whole(g)
    mine, _ = Z.K.finish(g)
    print("삼각형", sum(len(q.vertices) - 2 for o in mine for q in o.data.polygons))
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    d = s.display.shading
    d.light, d.color_type, d.show_cavity, d.show_shadows, d.shadow_intensity = "STUDIO", "MATERIAL", True, True, .45
    s.display.light_direction = (.5, .55, .67)
    s.world = bpy.data.worlds.new("w")
    s.world.color = (.32, .42, .55)
    d.background_type = "WORLD"
    for n, at, to, f in VIEW:
        c = bpy.data.objects.new(n, bpy.data.cameras.new(n))
        s.collection.objects.link(c)
        c.location, c.data.lens, c.data.clip_end = at, f, 5000
        c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        s.camera, s.render.resolution_x, s.render.resolution_y = c, 900, 1000
        s.render.filepath = os.path.join(out, n + ".png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    A.SKIN.update(S.A.SKIN, TWeather=((134, 132, 123), "Limestone"), TStoneD=((148, 145, 134), "Limestone"))
    if "look" in sys.argv:
        look(sys.argv[-1])
    else:
        A.ship(KIT, PREFIX, "SancTower")
