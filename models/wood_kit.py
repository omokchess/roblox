# -*- coding: utf-8 -*-
"""wood_kit.py — 숲 2판(회사/평원_숲_설계.md)의 블렌더 틀. (2026-12-28)

  blender -b -P models/wood_kit.py · -- sheet [이름 …] · -- 이름 …      약속은 mine_kit.py 와 같다(앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y)). 놓는 표 = tools/wood_dress.py · wood_town.py
큰 나무도 이 맵 나무(ForestKit)와 같은 말씨: 네모 줄기 · 네모 뿌리 · 귀 깎인 네모 잎 덩이. 가까이서 보면 껍질 판이 갈라져 있다. 사람·짐승 모양과 뼈는 없다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_kit as A  # noqa: E402
import mire_top_kit as Q  # noqa: E402
from mine_kit import AT, C, PI, RX, RY, RZ, V, slab  # noqa: E402

A.SKIN.clear()
A.SKIN.update({
    "BkA": ((98, 76, 58), "Wood"), "BkB": ((80, 61, 47), "Wood"), "BkC": ((116, 92, 69), "Wood"), "BkD": ((62, 47, 37), "Wood"), "Pith": ((168, 136, 96), "Wood"), "PithD": ((140, 110, 77), "Wood"),
    "LfA": ((60, 94, 50), "Grass"), "LfB": ((36, 62, 38), "Grass"), "LfC": ((48, 78, 44), "Grass"), "LfL": ((84, 118, 58), "Grass"), "MsA": ((86, 116, 56), "Grass"), "MsB": ((66, 94, 48), "Grass"),
    "Tm": ((142, 110, 76), "Wood"), "TmD": ((98, 74, 54), "Wood"), "TmL": ((172, 138, 98), "Wood"), "Pk": ((132, 104, 74), "WoodPlanks"), "Rp": ((186, 160, 112), "Fabric"), "RpD": ((150, 126, 88), "Fabric"),
    "Br": ((190, 150, 80), "Metal"), "Fe": ((70, 70, 72), "Metal"), "FeD": ((50, 50, 54), "Metal"), "Glow": ((255, 204, 126), "Neon"), "Vein": ((134, 226, 178), "Neon"), "Gls": ((236, 200, 130), "Glass"),
    "BoR": ((132, 62, 52), "Fabric"), "BoG": ((64, 92, 70), "Fabric"), "BoB": ((62, 78, 104), "Fabric"), "BoO": ((168, 122, 66), "Fabric"), "BoP": ((104, 76, 98), "Fabric"), "BoK": ((70, 60, 54), "Fabric"), "Paper": ((232, 222, 196), "SmoothPlastic"),
    "StA": ((150, 150, 138), "Slate"), "StB": ((122, 124, 115), "Slate"), "Red": ((164, 66, 52), "Fabric"), "Grn": ((70, 104, 66), "Fabric"), "Lin": ((214, 202, 172), "Fabric"), "Cap": ((190, 112, 70), "SmoothPlastic"), "CapL": ((222, 190, 146), "SmoothPlastic"),
})
A.R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})
I4, po = Q.I4, Q.po
BK = ("BkA", "BkB", "BkC", "BkA", "BkB")


def cube(g, m, M, w, d, h, t=1.0):
    """모 안 깎은 상자(밑면 가운데 원점, t = 윗면 비율). 껍질 판은 수가 많아 가볍게"""
    C.loft(g, m, M, [[V((x * w / 2 * k, y * d / 2 * k, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, k in ((0, 1), (h, t))])


def strand(g, m, P, R, seed=0.0, seg=8, flat=1.0, moss=()):
    """줄기 한 가닥: 이미 이은 점 P 를 따라 골이 팬 각진 관. R = 점마다 반지름, moss = 위로 이끼가 앉은 점 구간"""
    N, up, F = len(P), None, []
    for i, p in enumerate(P):
        d = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized()
        up = d.orthogonal().normalized() if up is None else (up - d * up.dot(d)).normalized()
        F.append((p, up, d.cross(up)))
    ring = lambda i, k, js: [F[i][0] + (F[i][1] * math.cos(2 * PI * j / seg) + F[i][2] * math.sin(2 * PI * j / seg) * flat) * R[i] * k * (1 + (-.13 if j % 2 else .07) + .06 * math.sin(j * 2.4 + i * .6 + seed)) for j in js]      # noqa: E731
    C.loft(g, m, I4, [ring(i, 1, range(seg)) for i in range(N)])
    for i0, i1 in moss:
        i1 = min(i1, N - 1)
        if i1 - i0 > 1:
            C.loft(g, ("MsA", "MsB")[i0 % 2], I4, [ring(i, .5 if i in (i0, i1) else 1.07, range(seg)) for i in range(i0, i1 + 1)])


def sq(g, m, pts, ws, n=2, bark=2, seed=0, flat=.86, moss=0, vein=0):
    """가지·뿌리 하나 = 서로 감기며 뻗는 줄기 여러 가닥(2026-12-28 사용자: "줄기 여러개를 그어서"). ws = 점마다 폭. 굵을수록 가닥이 많다"""
    P = C.curve([V(p) for p in pts], n)
    N, rnd, up = len(P), random.Random(seed * 13 + 5), V((0, 0, 1))
    w = []
    for i in range(N):
        k = min(int(i / n), len(ws) - 2)
        w.append(ws[k] + (ws[k + 1] - ws[k]) * (i / n - k))
    big = max(ws)
    K, rho, off = (6, .46, .56) if big > 17 else (5, .5, .5) if big > 9 else (4, .54, .46) if big > 5 else (3, .6, .4) if big > 2.4 else (1, 1, 0)
    turn = rnd.choice((-1, 1)) * rnd.uniform(.2, .34)
    F = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized()
        u = up - d * up.dot(d)
        up = d.orthogonal().normalized() if u.length < .05 else u.normalized()
        F.append((up, d.cross(up)))
    at = lambda i, a, k: P[i] + (F[i][0] * math.cos(a) * flat + F[i][1] * math.sin(a)) * w[i] / 2 * k                  # noqa: E731
    for j in range(K):
        a, r = 2 * PI * j / K + rnd.uniform(-.2, .2), rho * rnd.uniform(.86, 1.14)
        Q = [at(i, a + turn * i / n * 2 + .16 * math.sin(i * .9 + j * 2), off * (1 + .1 * math.sin(i * 1.3 + j))) for i in range(N)]
        ms = [(q, q + rnd.randrange(3, 6)) for q in (rnd.randrange(0, max(1, N - 2)),)] if moss and rnd.random() < moss * .75 and big > 5 else ()
        strand(g, m if m not in BK else BK[(BK.index(m) + j * 2 + seed) % 5], Q, [w[i] / 2 * r for i in range(N)], j + seed, 8 if big > 5 else 6, 1, ms)
        if vein and j % 2 == 0:
            strand(g, "Vein", [at(i, a + PI / K + turn * i / n * 2, .9) for i in range(N)], [w[i] * .05 for i in range(N)], j, 5)


SLOTS = [(x / 5 * 2 - 1, -1) for x in range(5)] + [(1, x / 5 * 2 - 1) for x in range(5)] + [(1 - x / 5 * 2, 1) for x in range(5)] + [(-1, 1 - x / 5 * 2) for x in range(5)]      # 네모 둘레의 스무 자리(90도 돌려도 같다): 토막끼리 가닥이 이어진다


def bark(g, z0, z1, r0, r1, seed, cols=9, moss=.06, c=.16, core="BkD"):
    """큰 줄기 한 토막(r = 반 폭): 어두운 속 + 둘레를 타고 오르는 스무 가닥. 토막 끝에서는 늘 같은 자리에 선다"""
    rnd = random.Random(seed)
    big = r0 > 25
    H = z1 - z0
    n = max(5, round(H / (r0 * .3)))
    q = .84
    ring = ((-1 + c, -1), (1 - c, -1), (1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c), (-1, -1 + c))
    C.loft(g, core, I4, [[V((x * r * q, y * r * q, z)) for x, y in ring] for z, r in ((z0, r0), (z1, r1))])
    to = [(j + 1) % 20 for j in range(20)]
    for j in range(seed % 5, 20, 7):                                                                 # 몇 가닥은 이웃을 넘어가 엇갈린다
        to[j], to[(j + 1) % 20] = to[(j + 1) % 20], to[j]
    for j in range(20):
        (ax, ay), (bx, by) = SLOTS[j], SLOTS[to[j]]
        far = (to[j] - j) % 20
        sway, fat, ph = rnd.uniform(-.05, .05), rnd.uniform(.82, 1.26), rnd.uniform(0, 6)
        P, R = [], []
        for i in range(n + 1):
            t = i / n
            k, mid = t * t * (3 - 2 * t), math.sin(PI * t)
            r = r0 + (r1 - r0) * t
            x, y = ax + (bx - ax) * k, ay + (by - ay) * k
            s = 1 / max(abs(x), abs(y)) if max(abs(x), abs(y)) < 1 else 1                                  # 모서리를 가로지르지 않고 돌아간다
            corner = 1 - .1 * max(0, min(abs(x * s), abs(y * s)) - .55) / .45
            lift = .86 + (.05 if far == 2 else -.03 if far == 0 else 0) * mid + .025 * mid * math.sin(t * 7 + ph)
            u = V((-y * s, x * s, 0)) * sway * mid * math.sin(t * 5 + ph)
            P.append(V((x * s * r * lift * corner, y * s * r * lift * corner, z0 + H * t)) + u * r)
            R.append(r * .205 * (1 + (fat - 1) * mid) * (1 + .06 * mid * math.sin(t * 9 + ph)))
        ms = [(a, a + rnd.randrange(3, 6)) for a in (rnd.randrange(1, n - 1),)] if rnd.random() < moss * 1.6 else ()
        strand(g, BK[(j * 2 + seed + j // 5) % 5], P, R, j + seed, 8 if big else 6, 1, ms)
    for i in range(6 if big else 0):                                                                    # 겉을 감고 오르는 가는 가닥
        a, d, f = rnd.uniform(0, 2 * PI), rnd.choice((-1, 1)) * rnd.uniform(.5, 1.1), rnd.uniform(.03, .065)
        P = []
        for k in range(n + 1):
            t = k / n
            q = a + d * t + .1 * math.sin(t * 8 + i)
            r = (r0 + (r1 - r0) * t) * (1.0 if .08 < t < .92 else .84) / max(abs(math.cos(q)), abs(math.sin(q))) * (1 - .12 * min(abs(math.cos(q)), abs(math.sin(q))))
            P.append(V((r * math.cos(q), r * math.sin(q), z0 + H * t)))
        strand(g, BK[(i + seed + 1) % 5], P, [r0 * f] * (n + 1), i, 6)


def clump(g, tones, c, w, d, h, seed, fine=2, tufts=0):
    """잎 덩이: 잎 끝이 들쭉날쭉 처진 잎 치마를 네 겹 포갠 둥근 지붕(침엽수와 같은 말씨). tones = (밝은 윗잎, 어두운 밑잎). fine 2 = 잎 끝이 촘촘"""
    rnd = random.Random(seed * 131 + 7)
    c = V(c)
    for k, (r, z, top, up, m) in enumerate(((1, -.1, .4, .16, 1), (.95, .04, .42, .3, 0), (.72, .2, .22, .42, 0), (.42, .36, .03, .54, 0))):
        n = max(5, round((11 if fine > 1 else 8) * (1, .95, .8, .62)[k]))
        turn, ox, oy = seed * 1.3 + k * .9, rnd.uniform(-.07, .07) * (k > 0), rnd.uniform(-.07, .07) * (k > 0)
        tip = [rnd.uniform(.84, 1.16) for _ in range(n)]
        dip = [rnd.uniform(.1, .24) for _ in range(n)]
        def ring(q, zz, jag=0, lift=0):                                                                 # noqa: ANN001,ANN202
            out = []
            for j in range(n * 2):                                                                      # noqa: B023
                a, t = PI * j / n + turn, j % 2 == 0                                                    # noqa: B023
                e = q * (1 if not jag else tip[j // 2] if t else (.74, .66, .6, .56)[k])                                   # noqa: B023
                out.append(c + V(((math.cos(a) * e + ox) * w / 2, (math.sin(a) * e + oy) * d / 2, (zz + lift - (dip[j // 2] if jag and t else 0)) * h)))      # noqa: B023
            return out
        under = [ring(r * .3, -.42)] if m else [ring(r * .62, z + .02)]
        C.loft(g, tones[m], I4, [*under, ring(r, z, 1), *([ring((r + top) / 2 * 1.06, (z + up) / 2 + .06)] if k < 2 else []), ring(top * .8, up)])


def shelf_fungus(g, M, r, m="Cap"):
    for k, (q, z) in enumerate(((1, 0), (.72, r * .55), (.5, r))):
        slab(g, (m, "CapL")[k % 2], M @ AT((k - 1) * r * .5, -r * q * .4, z), r * 1.7 * q, r * 1.1 * q, r * .24, .1 * r)


# ================================================================ 하이우드 큰 나무(반 폭 50 기준, 배율 = 반 폭 / 50)
def gi_base(seed):
    """밑동(높이 0~180): 네모 뿌리 열"""
    def f(g):
        bark(g, -14, 180, 55, 49, seed, 8, .1)
        rnd = random.Random(seed + 40)
        for i in range(12):
            a = i * 30 + rnd.uniform(-7, 7) + seed * 11
            l, h, w = rnd.uniform(94, 142), rnd.uniform(46, 96), rnd.uniform(19, 31)
            b = 50 / max(abs(math.cos(math.radians(a))), abs(math.sin(math.radians(a))))
            sq(g, BK[i % 5], [po(b * .72, a, min(168, h * 1.9)), po(b * .84, a, h * 1.25), po(b * .97, a, h * .72), po(b + (l - 50) * .34, a + 2, h * .3), po(b + (l - 50) * .7, a + 5, h * .1), po(b + l - 50, a + 9, -7)], [w * .5, w * .8, w, w * .92, w * .74, w * .4], 2, 3, i + seed, .95, .5)
        for k, (a, z, r) in enumerate(((20, 74, 9), (24, 92, 6), (200, 60, 8), (110, 110, 7), (290, 84, 9))):
            shelf_fungus(g, RZ(math.radians(a)) @ AT(0, -52, z), r)
    return f


def gi_mid(seed):
    """줄기 한 토막(높이 0~120)"""
    def f(g):
        bark(g, 0, 120, 50, 47.5, seed, 9, .05)
        rnd = random.Random(seed + 9)
        for i in range(3):                                                                            # 부러진 가지 그루터기
            a, z = i * 128 + seed * 37, 22 + i * 34
            sq(g, "BkB", [po(40, a, z - 4), po(56, a, z), po(63, a + 1, z + 4)], [15, 12.5, 11], 1, 2, i)
            M = RZ(math.radians(a + 90)) @ AT(0, -63.5, z + 4) @ RX(PI / 2)
            cube(g, "Pith", M @ AT(0, 0, -.6), 8.6, 8, 1.4)
        for k in range(3):
            shelf_fungus(g, RZ(rnd.uniform(0, 6)) @ AT(0, -51, 14 + k * 38), rnd.uniform(5, 8))
    return f


def pads(g, seed, rows):
    """잎 덩이 여럿: (x, y, z, 폭, 깊이, 두께)"""
    T = [("LfA", "LfB"), ("LfC", "LfB"), ("LfA", "LfC"), ("LfL", "LfC")]
    for i, (x, y, z, w, d, h) in enumerate(rows):
        clump(g, T[(i + seed) % 4], (x, y, z), w * 1.12, d * 1.12, h * 1.5, seed * 10 + i, 2, 22)


def gi_branch(l, seed):
    """줄기에서 옆으로 뻗은 큰 가지(-y 로). 끝마다 잎"""
    def f(g):
        k = l / 150
        sq(g, "BkA", [(0, 14, -16 * k), (0, -10 * k, -4), (5 * k, -52 * k, 10 * k), (-4 * k, -100 * k, 16 * k), (6 * k, -l, 32 * k)], [26 * k, 23 * k, 18 * k, 13 * k, 7 * k], 3, 3, seed, 1, .3)
        for i, (s, y, a, q) in enumerate(((1, -46, 50, 66), (-1, -72, 44, 62), (1, -104, 38, 44), (-1, -122, 30, 36))):
            t = math.radians(a)
            p = V((0, y * k, 11 * k))
            e = p + V((s * q * k * math.sin(t), -q * k * math.cos(t), 14 * k))
            sq(g, "BkB", [p, p.lerp(e, .5) + V((0, 0, -2 * k)), e], [11 * k, 8.4 * k, 5 * k], 2, 2, i + seed, 1)
            pads(g, seed + i, [(e.x, e.y, e.z + 6 * k, 56 * k, 50 * k, 17 * k), (e.x + s * 15 * k, e.y - 11 * k, e.z + 15 * k, 34 * k, 34 * k, 13 * k)])
        pads(g, seed + 7, [(4 * k, -l - 4 * k, 38 * k, 74 * k, 62 * k, 22 * k), (-6 * k, -l + 24 * k, 50 * k, 46 * k, 46 * k, 16 * k), (12 * k, -l - 26 * k, 30 * k, 38 * k, 36 * k, 14 * k)])
    return f


def gi_top(g):
    """우듬지(높이 0~230): 줄기가 여섯으로 갈라져 잎 지붕을 인다"""
    bark(g, 0, 62, 47.5, 42, 91, 8, .04)
    ends = []
    for i, (a, l, h, w) in enumerate(((10, 118, 96, 32), (72, 106, 118, 29), (128, 126, 88, 31), (190, 112, 112, 30), (246, 120, 92, 31), (305, 104, 124, 28))):
        e = po(l, a + 8, 40 + h)
        sq(g, BK[i % 5], [po(8, a, 34), po(28, a, 64), po(l * .6, a + 4, 52 + h * .5), e], [w * 1.1, w, w * .7, w * .4], 3, 3, i, 1, .15)
        ends.append((e, a))
        for s in (-1, 1):
            b = po(l * .55, a + 4, 48 + h * .45)
            t = po(l * .95, a + s * 24, 30 + h * .85)
            sq(g, BK[(i + 2) % 5], [b, b.lerp(t, .5) + V((0, 0, 3)), t], [w * .42, w * .34, w * .2], 2, 2, i * 2 + s, 1)
    sq(g, "BkA", [(0, 0, 50), (3, -2, 110), (-2, 3, 176)], [44, 34, 18], 3, 3, 8, 1)


def crown(k):
    """잎 지붕 덩이(폭 약 200 · 140 · 90)"""
    R = {"A": [(0, 0, 0, 176, 150, 34), (52, -34, 22, 104, 96, 30), (-58, 28, 16, 110, 92, 28), (18, 46, 34, 92, 84, 28), (-30, -44, -12, 96, 78, 24), (70, 30, -10, 76, 70, 22), (-84, -20, -6, 62, 66, 22), (0, 0, 52, 74, 70, 24)],
         "B": [(0, 0, 0, 122, 110, 28), (36, 22, 18, 76, 72, 24), (-38, -18, 14, 80, 66, 22), (10, -42, -10, 70, 56, 20), (-20, 40, -8, 66, 58, 20), (0, 4, 34, 54, 52, 20)],
         "C": [(0, 0, 0, 84, 74, 22), (24, -16, 14, 52, 50, 18), (-26, 14, 10, 50, 46, 17), (4, 6, 26, 36, 36, 14)]}[k]
    return lambda g: pads(g, "ABC".index(k) * 3 + 1, R)


# ================================================================ 쓰러진 나무(축 = x, 토막 길이 156, 폭 150, 밑 = 0)
def fa_seg(seed, hole=()):
    """누운 몸통 한 토막: 여덟 널판으로 두른 빈 통. 겉은 껍질 판, 속은 나이테 결. hole = 빠진 널판(틈)"""
    def f(g):
        rnd = random.Random(seed)
        L, R0 = 156, 75
        side = 2 * R0 * math.tan(PI / 8)
        for k in range(8):
            M = AT(0, 0, R0) @ RX(PI / 4 * k)                                                          # k = 0 이 위
            spans = [(-L / 2, L / 2)]
            if k in hole:
                spans = [(-L / 2, -L * .2), (L * .26, L / 2)]
            for a, b in spans:
                m = (a + b) / 2
                cube(g, "BkD", M @ AT(m, 0, R0 - 13), b - a, side - 1, 12.2)
                n = max(1, round((b - a) / 26))
                for i in range(n):                                                                    # 속: 결 따라 긴 널
                    for j in range(4):
                        u = a + (b - a) * (i + .5) / n
                        cube(g, ("Pith", "PithD", "PithD", "BkC")[(i * 3 + j + k) % 4], M @ AT(u, (j - 1.5) * side * .235, R0 - 13.6 - (i + j) % 3 * .5), (b - a) / n - .4, side * .226, 1.6)
                for j in range(5):                                                                    # 겉: 길게 누운 가닥(토막 끝에서는 늘 같은 자리)
                    N, ph, fat = max(4, round((b - a) / 13)), rnd.uniform(0, 6), rnd.uniform(.85, 1.2)
                    cut = [a > -L / 2, b < L / 2]
                    P = [M @ V((a + (b - a) * i / N, ((j - 2) * .2 + .05 * math.sin(PI * i / N) * math.sin(i * .8 + ph)) * side, R0 - (4.5 if k == 0 else 2.5))) for i in range(N + 1)]
                    R = [side * .125 * (1 + (fat - 1) * math.sin(PI * i / N)) * (.3 if cut[0] and i == 0 or cut[1] and i == N else 1) for i in range(N + 1)]
                    q = rnd.randrange(0, N - 2)
                    strand(g, BK[(j * 2 + k + seed) % 5], P, R, j + k, 8, 1, [(q, q + rnd.randrange(3, 6))] if rnd.random() < (.7, .5, .2, .05, 0, .05, .2, .5)[k] else ())
        for i in range(2):                                                                            # 옆구리에서 꺾인 가지
            a = (68, -74)[i]
            M = AT((-44, 38)[i], 0, R0) @ RX(math.radians(a))
            p = [M @ V((0, 0, 60)), M @ V((4, 0, 84)), M @ V((14, 3, 104 + 14 * i))]
            sq(g, "BkB", p, [24, 19, 13], 2, 2, seed + i)
    return f


def fa_root(g):
    """뽑힌 밑동(축 = x, 입은 -x 쪽): 가운데가 뚫려 있고 뿌리가 부채처럼 섰다"""
    R0 = 75
    side = 2 * R0 * math.tan(PI / 8)
    for k in range(8):
        M = AT(0, 0, R0) @ RX(PI / 4 * k)
        cube(g, "BkD", M @ AT(16, 0, R0 - 13), 62, side - .5, 15)
        for j in range(4):
            strand(g, BK[(k * 3 + j) % 5], [M @ V((-16 + i * 12, ((j - 1.5) * .25 + .03 * math.sin(i + j * 2 + k)) * side, R0 - 2)) for i in range(6)], [side * q for q in (.13, .15, .16, .15, .15, .11)], j + k)
            cube(g, ("Pith", "PithD")[(j + k) % 2], M @ AT(16, (j - 1.5) * side * .235, R0 - 13.6), 62, side * .22, 1.6)
    for i in range(15):
        a = i * 24 + (i * 7 % 5) * 3
        if 156 < a < 204:                                                                             # 땅 쪽은 짧게
            l = 40
        else:
            l = (92, 128, 104, 146, 88, 120, 110)[i % 7]
        d = V((0, math.sin(math.radians(a)), math.cos(math.radians(a))))
        c, w = V((0, 0, R0)), (25, 19, 28, 21)[i % 4]
        e = c + d * (58 + l) + V((-34 - i % 3 * 12, 0, 0))
        e.z = max(e.z, -6)
        sq(g, BK[i % 5], [c + d * 60 + V((26, 0, 0)), c + d * 76 + V((-2, 0, 0)), c + d * (66 + l * .5) + V((-24, 0, 0)), e], [w, w, w * .72, w * .3], 3, 3, i, 1, .2)
        for s in (-1, 1):
            t = d.cross(V((1, 0, 0))) * s
            b = c + d * (66 + l * .42) + V((-22, 0, 0))
            q = b + d * l * .3 + t * l * .3 + V((-16, 0, 0))
            q.z = max(q.z, -5)
            sq(g, BK[(i + 1) % 5], [b, b.lerp(q, .5) + V((-3, 0, 0)), q], [w * .5, w * .36, w * .16], 2, 1, i + s, 1)


def fa_end(g):
    """부러진 끝(+x 로 갈라짐)"""
    R0 = 75
    side = 2 * R0 * math.tan(PI / 8)
    for k in range(8):
        M = AT(0, 0, R0) @ RX(PI / 4 * k)
        for j in range(5):
            l = (34, 92, 58, 118, 22, 70, 46, 104)[(k * 3 + j * 5) % 8] * (1.25 if k in (3, 4, 5) else .8)
            w = side * .2
            q = (.5, .22, .36, .15)[(k + j) % 4]
            strand(g, BK[(k + j * 2) % 5], [M @ V((l * t - 8 * (1 - t), (j - 2) * side * .2 + 3 * math.sin(t * 4 + j + k), R0 - 5 - 3 * t)) for t in (0, .25, .5, .75, .92, 1)], [w * .62 * r for r in (1, 1.05, 1, .85, .6, q)], j + k)
            if j % 2:
                C.loft(g, "Pith", I4, [[M @ V((x, (j - 2) * side * .2 + y * w * .36 * q, R0 - 15 + z * 2 * q)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, q in ((-8, 1), (l * .4, .9), (l * .8, .1))])


# ================================================================ 뿌리
def root_over(seed, l, w, h, vein=0):
    """언덕을 넘어가는 큰 뿌리(축 = x, 양 끝은 땅속)"""
    def f(g):
        s = seed * 1.7
        sq(g, "BkA", [(-l / 2 - 8, 4 * math.sin(s), -12), (-l * .4, 0, h * .34), (-l * .2, 6 * math.sin(s + 1), h * .86), (l * .04, -4, h), (l * .26, 5 * math.cos(s), h * .7), (l * .43, 0, h * .22), (l / 2 + 8, -5, -12)], [w * .5, w * .8, w, w, w * .86, w * .7, w * .4], 3, 3, seed, .9, .55, vein)
        for i, (u, d, q) in enumerate(((-.26, 1, .3), (.02, -1, .36), (.22, 1, .26), (-.08, 1, .24), (.34, -1, .2))):
            z = h * (1 - (u * 2) ** 2) * .95
            sq(g, BK[(i + 1) % 5], [(u * l, 0, z), (u * l + 5, d * l * q * .4, z * .62), (u * l + 9, d * l * q * .8, z * .16), (u * l + 7, d * l * q, -8)], [w * .5, w * .42, w * .32, w * .16], 3, 2, seed + i, 1, .3, vein)
    return f


def root_dive(vein):
    """구덩이로 내리꽂히는 뿌리(-y 가 구덩이 쪽, 원점 = 턱 위)"""
    def f(g):
        sq(g, "BkA", [(0, 74, -10), (2, 48, 12), (-3, 20, 19), (1, -8, 12), (4, -32, -6), (0, -58, -30)], [16, 19, 22, 20, 17, 12], 3, 3, 4 + vein, .95, .4, vein)
        for i, (x, y, dx, dy) in enumerate(((0, 34, 26, 24), (0, 22, -24, 28), (0, -4, 20, -18), (2, -22, -18, -16))):
            sq(g, BK[i % 5], [(x, y, 15 if y > 0 else 6), (x + dx * .5, y + dy * .5, 11 if y > 0 else -4), (x + dx, y + dy, -8 if y > 0 else -30)], [9, 7, 3.6], 3, 2, i, 1, 0, vein)
    return f


def heart(g):
    """맥동 지하의 뿌리 매듭(높이 34, 천장에 붙는다: 원점 = 천장): 숲의 뿌리가 다 엉킨 곳. 빛 줄기가 박자를 맞춘다"""
    bark(g, -14, 3, 9, 13, 5, 4, 0, .3)
    for i in range(14):
        a = i * 25.7
        l = (20, 27, 23, 31)[i % 4]
        sq(g, BK[i % 5], [po(l + 12, a + 14, 2), po(l * .8, a + 10, -4), po(9, a, -9 - i % 3 * 2), po(5.4, a - 14, -17), po(7.6, a - 34, -23), po(3.2, a - 60, -31 + i % 3)], [4, 5, 5.4, 4.2, 3.4, 1.6], 3, 2, i, 1, 0, i % 2)
    for i in range(5):
        slab(g, "Vein", RZ(i * 1.26) @ AT(2.4, 0, -21) @ RY(.2), 2.6, 2.6, 6.4, .7)


def ceil_root(seed):
    """굴 천장에서 늘어진 뿌리 다발(원점 = 천장)"""
    def f(g):
        rnd = random.Random(seed)
        for i in range(9):
            a, q, l = i * 40 + rnd.uniform(-12, 12), rnd.uniform(1, 7), rnd.uniform(6, 17)
            sq(g, BK[i % 5], [po(q + 5, a, 1.5), po(q + 1, a + 6, -2), po(q, a + 14, -l * .6), po(q * 1.2, a + 22, -l)], [2.2, 1.8, 1.1, .35], 2, 1, i, 1)
    return f


# ================================================================ 풀·덩굴
def fern(n, seed, r=5.0):
    def f(g):
        rnd = random.Random(seed)
        for i in range(n):
            a, l = i * 360 / n + rnd.uniform(-9, 9), r * rnd.uniform(.75, 1.15)
            M = RZ(math.radians(a))
            pts = [V((l * u, 0, l * (.75 * math.sin(u * 2.3)))) for u in (0, .3, .6, .85, 1.05)]
            C.tube(g, "MsB", M, pts, .16, .06, 4)
            for k in range(7):
                u = .2 + k * .12
                z = l * .75 * math.sin(u * 2.3)
                w = l * .36 * math.sin(min(1, (1.12 - u) * 1.5) * 1.5)
                for s in (-1, 1):
                    cube(g, ("LfA", "LfL", "LfC")[(i + k) % 3], M @ AT(l * u, s * w * .5, z) @ RZ(s * .35) @ RX(s * -.3), l * .095, w, .09)
    return f


def vine(l, seed):
    """나무·바위에 드리운 덩굴(원점 = 위 끝, -y 가 앞)"""
    def f(g):
        rnd = random.Random(seed)
        for i in range(6):
            x, q = (i - 2.5) * 2.1, l * rnd.uniform(.5, 1)
            pts = [V((x + math.sin(k * 1.4 + i) * .7, -.5 - .3 * (k % 2), -q * k / 6 + .6)) for k in range(7)]
            C.tube(g, "BkB", I4, pts, .2, .1, 4)
            for k in range(int(q / 1.5)):
                p = pts[min(6, int(k * 1.5 / q * 6))].lerp(pts[min(6, int(k * 1.5 / q * 6) + 1)], .5)
                cube(g, ("LfA", "LfC", "LfL", "LfB")[(i + k) % 4], AT(p.x + (k % 2 - .5) * 1.5, p.y - .3, -k * 1.5) @ RX(.9) @ RZ(k * .9), 1.5, 1.3, .16)
    return f


def shroom(g):
    """빛 없는 큰 갈색 버섯 다섯(높이 7)"""
    for i, (x, y, h, r) in enumerate(((0, 0, 6.4, 3.1), (3.4, 1.4, 4, 2.1), (-3, 1.8, 3.4, 1.9), (1.6, -3, 2.6, 1.5), (-2.4, -2.4, 1.8, 1.1))):
        slab(g, "CapL", AT(x, y, -.5) @ RX(.05 * (i - 2)), r * .5, r * .5, h + .4, .1 * r)
        slab(g, "Cap", AT(x, y, h - .2) @ RZ(i) @ RX(.08), r * 2, r * 2, r * .42, .16 * r)
        slab(g, "Cap", AT(x, y, h + r * .2) @ RZ(i + .5) @ RX(.08), r * 1.3, r * 1.3, r * .4, .16 * r)


# ================================================================ 하이우드 소품
def w_lamp(g):
    """난간등(높이 9): 가지 기둥에 걸린 놋쇠 등"""
    sq(g, "TmD", [(0, 0, -.6), (.1, 0, 4), (-.1, .1, 8.6)], [1, .8, .7], 2, 1, 1, 1)
    sq(g, "Tm", [(0, .3, 8), (0, -1, 8.8), (0, -2.4, 8.5)], [.6, .5, .36], 2, 1, 2, 1)
    lantern(g, AT(0, -2.3, 8.2), 1.0)


def lantern(g, M, s):
    slab(g, "Br", M @ AT(0, 0, -.7 * s), 1.5 * s, 1.5 * s, .4 * s, .12 * s)
    slab(g, "Glow", M @ AT(0, 0, -2.3 * s), .9 * s, .9 * s, 1.6 * s, .12 * s)
    for x, y in ((-.6, -.6), (.6, -.6), (.6, .6), (-.6, .6)):
        cube(g, "Br", M @ AT(x * s, y * s, -2.4 * s), .16 * s, .16 * s, 1.8 * s)
    slab(g, "Br", M @ AT(0, 0, -2.7 * s), 1.4 * s, 1.4 * s, .34 * s, .1 * s)
    C.tube(g, "Fe", M, [V((0, 0, -.4 * s)), V((0, 0, .4 * s))], .08 * s, .08 * s, 5)


def w_hang(g):
    """매단 등(원점 = 거는 곳, 줄 길이 6)"""
    C.tube(g, "RpD", I4, [V((0, 0, 0)), V((0, 0, -6))], .1, .1, 5)
    lantern(g, AT(0, 0, -6), 1.25)


def rope_post(g):
    """다리 어귀 기둥(높이 11): 밧줄을 감아 맨 통나무"""
    sq(g, "Tm", [(0, 0, -5), (0, 0, 3), (0, 0, 11)], [2.4, 2.1, 1.9], 2, 1, 3, 1)
    slab(g, "TmD", AT(0, 0, 10.6), 2.6, 2.6, .9, .25)
    for z in (3.4, 5.6, 5.9, 6.3, 8.6, 9.0):
        C.tube(g, "Rp", I4, [V((1.25 * math.cos(a), 1.25 * math.sin(a), z + .04 * a)) for a in [PI / 4 * k for k in range(9)]], .24, .24, 5)


def tub(g):
    """두레 승강기의 큰 두레박(폭 20, 앞이 트임): 쇠테 두른 나무 통과 네 줄"""
    w = 10
    for i in range(10):
        slab(g, ("Pk", "TmL")[i % 2], AT(-w + 1 + i * 2, 0, -.1 + i % 3 * .03), 1.94, 2 * w - .2, .9, .08)
    for s, M in ((-1, RZ(PI / 2)), (1, RZ(-PI / 2)), (0, RZ(PI))):
        for i in range(8):
            slab(g, ("Tm", "TmL", "TmD")[i % 3], M @ AT(-w + 1.25 + i * 2.5, -w + .4, .6), 2.4, .8, 4.6 + (i * 5 % 3) * .3, .1)
        for z in (1.2, 4):
            slab(g, "Fe", M @ AT(0, -w - .1, z), 2 * w + .5, .3, .5, .05)
    for x in (-1, 1):
        for y in (-1, 1):
            slab(g, "TmD", AT(x * (w - .4), y * (w - .4), -.4), 1.6, 1.6, 12.4, .2)
            C.tube(g, "Rp", I4, [V((x * (w - .4), y * (w - .4), 11.6)), V((x * 4, y * 4, 18)), V((0, 0, 25))], .34, .34, 6)
        slab(g, "Tm", AT(x * (w - .4), 0, 11), 1, 2 * w - 1, .9, .1)
        slab(g, "Tm", AT(0, x * (w - .4), 11.1), 2 * w - 1, 1, .9, .1)
    slab(g, "Fe", AT(0, 0, 24), 2.4, 2.4, 2.2, .4)
    for x in (-1, 1):
        lantern(g, AT(x * (w - 1.8), -w + .6, 11), .9)


def pulley(g):
    """두레 바퀴(지름 26, 축 = y, 원점 = 축)"""
    n = 16
    for i in range(n):
        a = 2 * PI * (i + .5) / n
        M = RY(-a) @ AT(12, 0, 0)
        for s in (-1, 1):
            slab(g, ("Tm", "TmD")[i % 2], M @ AT(.3, s * 1.5, -2.5), 2.6, .9, 5, .12)
        slab(g, "Rp", M @ AT(-.5, 0, -2.4), 1, 1.7, 4.8, .1)
        if i % 2 == 0:
            slab(g, "TmL", RY(-a) @ AT(6.4, 0, -.6), 11.4, 1.5, 1.2, .1)
    slab(g, "TmD", AT(0, 0, -2.2), 4.4, 5.2, 4.4, .6)
    slab(g, "Fe", AT(0, 0, -.8), 1.6, 13, 1.6, .2)


# ================================================================ 큰 표시(기능 건물마다 하나)
def acorn(g, M, s, m0="Pith", m1="TmD", glow=False):
    rows = [(.2, 0), (2.4, 1), (4.2, 3.4), (4.8, 6.4), (4.7, 9)]
    C.loft(g, "Gls" if glow else m0, M, [[V((r * s * math.cos(PI / 4 * i + PI / 8), r * s * math.sin(PI / 4 * i + PI / 8), z * s)) for i in range(8)] for r, z in rows])
    for i in range(3):
        r = (5.7, 4.6, 2.9)[i]
        for k in range(12):
            slab(g, (m1, "BkC")[(k + i) % 2], M @ RZ(PI / 6 * (k + i * .5)) @ AT(r * s * .72, 0, (8.4 + i * 1.5) * s) @ RY(-.24), r * .62 * s, r * .56 * s, 1.7 * s, .2 * s)
    slab(g, "TmD", M @ AT(0, 0, 12.6 * s) @ RX(.12), 1.3 * s, 1.3 * s, 3 * s, .2 * s)


def mk_inn(g):
    """여관: 속이 밝은 큰 도토리 등(원점 = 거는 곳, 높이 22)"""
    acorn(g, AT(0, 0, -22), 1.35, glow=True)
    slab(g, "Glow", AT(0, 0, -19), 5, 5, 9, .8)
    for i in range(8):
        a = PI / 4 * i + PI / 8
        C.tube(g, "Br", I4, [V((r * 1.38 * math.cos(a), r * 1.38 * math.sin(a), z * 1.35 - 22)) for r, z in ((.3, 0), (2.5, 1), (4.3, 3.4), (4.9, 6.4), (4.8, 9))], .24, .24, 5)
    C.tube(g, "Fe", I4, [V((0, 0, -2)), V((0, 0, 1))], .4, .4, 6)


def mk_bank(g):
    """금고: 쇠띠 두르고 자물쇠 채운 큰 도토리(높이 21)"""
    acorn(g, AT(0, 0, 0), 1.6)
    for z, r in ((4.6, 4.0), (9.4, 4.86)):
        for i in range(8):
            slab(g, "Fe", RZ(PI / 4 * i) @ AT(r * 1.6 * .93 + .1, 0, z), .6, r * 1.6 * .8, 1.3, .1)
    slab(g, "Br", AT(0, -7.7, 5.6), 4.6, 1.6, 4.2, .3)
    slab(g, "FeD", AT(0, -8.6, 7.2), 1, .4, 1.4, .1)
    C.tube(g, "Fe", I4, [V((-1.5, -7.7, 9.6)), V((-1.5, -7.7, 11.6)), V((0, -7.7, 12.8)), V((1.5, -7.7, 11.6)), V((1.5, -7.7, 9.6))], .44, .44, 7)


def mk_herb(g):
    """약방: 절구에서 자라난 큰 약잎(높이 24)"""
    for i, (w, z, h) in enumerate(((7, 0, 1.6), (5, 1.6, 1.6), (8.4, 3.2, 2.2), (9.6, 5.4, 2.6))):
        slab(g, ("StB", "StA")[i % 2], AT(0, 0, z), w, w, h, .7)
    sq(g, "TmL", [(2, 0, 5), (4, -.6, 11), (6.4, -1, 17)], [1.2, 1.5, 2.2], 2, 1, 1, 1)
    for i, (a, l, t) in enumerate(((0, 15, .28), (72, 13, .5), (140, 14, .4), (215, 12, .55), (290, 14.5, .36))):
        M = RZ(math.radians(a)) @ AT(1, 0, 7) @ RY(t)
        C.tube(g, "MsB", M, [V((0, 0, 0)), V((0, 0, l))], .34, .14, 5)
        for k in range(7):
            u = .24 + k * .11
            w = 5.4 * math.sin(min(1, (1.08 - u) * 1.6) * 1.5)
            slab(g, ("LfA", "LfL", "MsA")[(i + k) % 3], M @ AT(.1, 0, l * u) @ RX(.0) @ RY(.25), .3, w, l * .13, .08)


def mk_store(g):
    """잡화: 그물에 가득 담겨 매달린 짐(원점 = 거는 곳, 높이 20)"""
    for i, (x, y, z, w, d, h, a, m) in enumerate(((-2.4, -1.4, -18, 5, 5, 4.4, .3, "TmL"), (2.8, 1, -18.4, 5, 4.6, 4.8, -.4, "Tm"), (0, 2.8, -14.4, 5.4, 4, 4, .8, "TmD"), (2.4, -2.4, -13.8, 4, 4, 3.6, .1, "Red"), (-2.8, 1, -13.6, 4.4, 4, 3.6, .5, "Grn"), (.2, -.4, -10.4, 4.2, 4.2, 3.4, 1, "Lin"), (-.4, -3.8, -17, 3.2, 3, 3.4, 1.2, "BoO"))):
        slab(g, m, AT(x, y, z) @ RZ(a) @ RX(.12 * (i % 3 - 1)), w, d, h, .4)
    for i in range(10):
        a = 2 * PI * i / 10
        for s in (-1, 1):
            C.tube(g, "Rp", I4, [V((r * math.cos(a + s * t), r * math.sin(a + s * t), z)) for r, z, t in ((.3, -20, 0), (5, -18.6, .3), (6.4, -14.5, .6), (5, -9.6, .9), (.8, -4.4, 1.2))], .16, .16, 4)
    C.tube(g, "Rp", I4, [V((0, 0, -5)), V((0, 0, 1))], .5, .4, 7)


def mk_smith(g):
    """대장간: 나무 사이로 솟은 굽은 구리 굴뚝(높이 46)"""
    n = 10
    P = [V((0, 0, 0)), V((0, 0, 12)), V((2, 0, 22)), V((-1.6, 0, 32)), V((0, 0, 42))]
    C.tube(g, "Cop", I4, C.curve(P, 4), 2.6, 2.2, n)
    for i, p in enumerate(C.curve(P, 4)):
        if i % 2 == 0:
            slab(g, "Fe", AT(p.x, p.y, p.z), 5.8, 5.8, .8, .8)
    slab(g, "StB", AT(0, 0, -1), 9, 9, 5, .6)
    slab(g, "StA", AT(0, 0, 4), 7.4, 7.4, 2.4, .5)
    for i, (w, z) in enumerate(((9.4, 43.6), (6.6, 45), (3.6, 46.4))):
        slab(g, ("Cop", "Fe")[i % 2], AT(0, 0, z), w, w, 1.3, .3)
    for x, y in ((-2, -2), (2, -2), (2, 2), (-2, 2)):
        slab(g, "Fe", AT(x, y, 41), .5, .5, 3, .05)


A.SKIN["Cop"] = ((168, 104, 70), "Metal")
A.R.PALETTE["Cop"] = "#A86846"


def mk_guild(g):
    """숲 길드: 돛대 같은 망루 장대와 긴 초록 깃발 셋(높이 58)"""
    sq(g, "Tm", [(0, 0, -4), (.4, 0, 20), (-.3, 0, 40), (0, 0, 58)], [3.4, 2.9, 2.4, 1.4], 2, 2, 2, 1)
    for i in range(12):
        slab(g, ("Pk", "TmL")[i % 2], AT(-5.5 + i, 0, 33) if False else RZ(i * PI / 6) @ AT(3.6, 0, 33), 4.4, 2.2, .7, .08)
        slab(g, "TmD", RZ(i * PI / 6) @ AT(5.6, 0, 33.4), .7, 2.4, 3.6 + i % 2 * .5, .08)
    for z, l, d, m in ((56, 24, 1, "Grn"), (50, 18, -1, "MsF"), (29, 20, 1, "Grn")):
        C.tube(g, "TmD", I4, [V((0, 0, z)), V((d * 13, 0, z + .6))], .4, .3, 6)
        for k in range(6):
            u = k / 6
            C.loft(g, m if k != 2 else "Lin", I4, [[V((d * x, .2 * math.sin(q * 5) + t, z - .4 - l * q)) for x, t in ((1.6 + q * 1.2, -.1), (12.4 - q * 1.4, -.1), (12.4 - q * 1.4, .1), (1.6 + q * 1.2, .1))] for q in (u, u + 1 / 6)])
    lantern(g, AT(0, -7, 32.6), 1.3)
    lantern(g, AT(0, 7, 32.6), 1.3)


A.SKIN["MsF"] = ((104, 128, 70), "Fabric")
A.R.PALETTE["MsF"] = "#688046"


# ================================================================ 솔르헨 동굴의 도서관
BO = ("BoR", "BoG", "BoB", "BoO", "BoP", "BoK", "BoG", "BoR")


def case(w, h, rows, seed, d=3.0, crown_=True):
    """책장(앞 = -y): 칸마다 책이 빽빽하고, 빠진 자리와 기운 책이 섞였다"""
    def f(g):
        rnd = random.Random(seed)
        slab(g, "TmD", AT(0, d * .42, 0), w, .5, h, .05)
        for x in (-w / 2 + .4, 0, w / 2 - .4) if w > 9 else (-w / 2 + .4, w / 2 - .4):
            slab(g, "Tm", AT(x, 0, 0), .8, d, h, .08)
        slab(g, "TmD", AT(0, -.1, 0), w + .3, d + .3, 1.1, .12)
        if crown_:
            slab(g, "Tm", AT(0, -.1, h - .1), w + .8, d + .8, .9, .15)
            slab(g, "TmL", AT(0, -.1, h + .75), w + .3, d + .3, .5, .1)
        ch = (h - 1.2) / rows
        half = [(-w / 2 + .85, -.45), (.45, w / 2 - .85)] if w > 9 else [(-w / 2 + .85, w / 2 - .85)]
        for r in range(rows):
            z = 1.1 + ch * r
            slab(g, "Tm", AT(0, 0, z), w - .8, d - .1, .3, .03)
            for a, b in half:
                x = a + .05
                while x < b - .3:
                    t = rnd.uniform(.38, .8)
                    q = rnd.random()
                    if x + t > b:
                        break
                    if q < .07:
                        x += rnd.uniform(.8, 2)
                        continue
                    bh, bd = ch * rnd.uniform(.56, .84), d * rnd.uniform(.55, .74)
                    m = BO[(int(x * 1.3 + r * 3 + seed)) % 8] if rnd.random() < .75 else BO[rnd.randrange(8)]
                    M = AT(x + t / 2, -.12, z + .3) @ RY(.16 if q > .94 else 0)
                    cube(g, m, M, t - .04, bd, bh)
                    if q < .4:
                        cube(g, "Br", M @ AT(0, -bd / 2 + .02, bh * .72), t - .02, .08, .16)
                    x += t + (.35 if q > .94 else 0)
    return f


def books(seed, n=7):
    """바닥에 쌓인 책 무더기"""
    def f(g):
        rnd = random.Random(seed)
        z = 0
        for i in range(n):
            t = rnd.uniform(.4, .7)
            M = AT(rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), z) @ RZ(rnd.uniform(-.5, .5) + seed)
            w, d = rnd.uniform(1.8, 2.6), rnd.uniform(1.4, 1.9)
            cube(g, BO[(i + seed) % 8], M, w, d, t)
            cube(g, "Paper", M @ AT(.05, -.06, .08), w - .02, d - .04, t - .16)
            z += t
        for i in range(3):
            a = i * 2.2 + seed
            cube(g, BO[(i * 3 + seed) % 8], AT(2.3 * math.cos(a), 2.1 * math.sin(a), 0) @ RZ(a), 1.9, 1.4, .5)
    return f


def read_desk(g):
    """긴 열람 책상(폭 20): 펼친 책 넷과 초록 갓 등 둘"""
    for y in (-1.6, 0, 1.6):
        slab(g, ("TmL", "Tm")[int(y == 0)], AT(0, y, 3.4), 20, 1.58, .5, .08)
    for x in (-8.6, 0, 8.6):
        slab(g, "TmD", AT(x, 0, 0), .9, 4, 3.5, .12)
    slab(g, "TmD", AT(0, 0, .8), 17, .7, .6, .06)
    for i, x in enumerate((-7, -2.4, 3.2, 7.4)):
        M = AT(x, (.7, -.7)[i % 2], 3.92) @ RZ((.1, 3.3, -.12, 3.0)[i])
        cube(g, BO[i * 3 % 8], M, 2.7, 1.9, .12)
        for s in (-1, 1):
            cube(g, "Paper", M @ AT(s * .64, 0, .1) @ RY(-s * .12), 1.2, 1.7, .2)
    for x in (-4.8, 5.2):
        slab(g, "Br", AT(x, 0, 3.9), 1.1, 1.1, .25, .1)
        C.tube(g, "Br", I4, [V((x, 0, 4)), V((x, 0, 6))], .12, .12, 5)
        slab(g, "Glow", AT(x, 0, 5.6), .7, .7, .5, .1)
        slab(g, "Grn", AT(x, 0, 6), 2.6, 1.4, .55, .2)


def ladder(g):
    """책장에 기댄 긴 사다리(높이 30, 위가 +y 로 기운다)"""
    M = RX(-.2)
    for x in (-1.5, 1.5):
        slab(g, "Tm", M @ AT(x, 0, 0), .45, .5, 31, .06)
    for i in range(15):
        slab(g, "TmL", M @ AT(0, 0, 1.4 + i * 2), 3, .4, .32, .04)


def globe(g):
    """도서관 한가운데 선 큰 고리 천구(높이 22): 겹친 놋쇠 고리 넷과 가운데 뿌리 구슬"""
    slab(g, "StB", AT(0, 0, 0), 11, 11, 1.4, .3)
    slab(g, "StA", AT(0, 0, 1.4), 8.4, 8.4, 1.2, .3)
    slab(g, "TmD", AT(0, 0, 2.6), 2.4, 2.4, 2.6, .3)
    for i, (r, M) in enumerate(((8.4, RX(PI / 2)), (7.7, RX(PI / 2) @ RY(.0) @ RX(.0)), (7.2, RX(.41)), (6.4, RY(1.1) @ RX(.5)))):
        M = AT(0, 0, 13.2) @ (M if i != 1 else RZ(PI / 2) @ RX(PI / 2))
        n = 24
        for k in range(n):
            slab(g, ("Br", "Br", "Cop")[k % 3], M @ RZ(2 * PI * k / n) @ AT(r, 0, -.35), .5, 2 * r * math.tan(PI / n) + .06, .7, .04)
    slab(g, "MsB", AT(0, 0, 11) @ RZ(.4), 4.2, 4.2, 4.2, 1.2)
    C.tube(g, "Br", I4, [V((0, 0, 5)), V((0, 0, 21.4))], .24, .24, 6)


def gal_rail(g):
    """책장 층의 난간(폭 12)"""
    for x in (-5.7, 0, 5.7):
        slab(g, "TmD", AT(x, 0, 0), .7, .7, 4.4, .1)
    slab(g, "Tm", AT(0, 0, 4), 12, .9, .5, .1)
    slab(g, "TmD", AT(0, 0, .7), 12, .5, .4, .05)
    for i in range(9):
        slab(g, "TmL", AT(-4.9 + i * 1.22, 0, 1), .3, .3, 3.1, .04)


KIT = dict(Gi_Base_A=gi_base(1), Gi_Base_B=gi_base(2), Gi_Mid_A=gi_mid(3), Gi_Mid_B=gi_mid(4), Gi_Mid_C=gi_mid(5), Gi_Top=gi_top, Gi_Branch_A=gi_branch(150, 1), Gi_Branch_B=gi_branch(110, 2), Gi_Branch_C=gi_branch(80, 3), Crown_A=crown("A"), Crown_B=crown("B"), Crown_C=crown("C"),
           Fa_Seg_A=fa_seg(1), Fa_Seg_B=fa_seg(2), Fa_Seg_Hole=fa_seg(3, (7,)), Fa_Seg_Gate=fa_seg(4, (3, 5)), Fa_Seg_Top=fa_seg(5, (0,)), Fa_Root=fa_root, Fa_End=fa_end, Root_A=root_over(1, 120, 20, 26), Root_B=root_over(2, 90, 14, 16), Root_C=root_over(3, 60, 10, 10), Root_V=root_over(4, 110, 16, 16, 1), Root_Dive=root_dive(0), Root_Dive_V=root_dive(1), Pulse_Heart=heart, Ceil_Root_A=ceil_root(1), Ceil_Root_B=ceil_root(2),
           Fern_A=fern(11, 1), Fern_B=fern(8, 2, 3.6), Vine_A=vine(22, 1), Vine_B=vine(13, 2), Shroom=shroom, Bough_Lamp=w_lamp, Hang_Lamp=w_hang, Rope_Post=rope_post, Tub=tub, Pulley=pulley,
           Mk_Inn=mk_inn, Mk_Bank=mk_bank, Mk_Herb=mk_herb, Mk_Store=mk_store, Mk_Smith=mk_smith, Mk_Guild=mk_guild,
           Case_High=case(14, 40, 11, 1), Case_Mid=case(14, 22, 6, 2), Case_Low=case(11, 7.4, 2, 3), Case_Tall=case(12, 58, 16, 4), Books_A=books(1), Books_B=books(4, 11), Read_Desk=read_desk, Ladder=ladder, Globe=globe, Gal_Rail=gal_rail)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    A.ship(KIT, PREFIX, "WoodKit")
