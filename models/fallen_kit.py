# -*- coding: utf-8 -*-
"""fallen_kit.py — 쓰러진 나무의 겉(2026-12-29). 손 표 = tools/fallen_tree.py. blender -b -P models/fallen_kit.py · -- look <폴더>
큰 가닥 열하나(가닥마다 가는 줄기 다섯)가 몸통을 감고 가며, 한쪽 끝은 그대로 뽑힌 뿌리 부채로, 다른 끝은 찢긴 속살로 풀린다. 구멍 둘레에서는 결이 옹이처럼 비켜 돈다. 속 빈 통(던전)은 Fw_In_*: 축 = x, 토막 길이 156, 밑 = 0."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "tools")]
import fallen_tree as T  # noqa: E402
import wood_kit as W  # noqa: E402
from wood_kit import A, AT, BK, C, I4, PI, RX, RZ, V, clump, slab, sq, strand  # noqa: E402

A.SKIN["Soil"] = ((104, 84, 60), "Slate")
A.R.PALETTE["Soil"] = "#68543C"
B = lambda p, v, h: V((T.AT[0] - p, v, h))                                                          # noqa: E731
NS, S0, S1 = 11, 1512, 2496
rad = math.radians
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, t)))                                  # noqa: E731


def big(s):
    for (a, r), (b, q) in zip(T.R, T.R[1:]):
        if s <= b:
            return r + (q - r) * max(0, (s - a) / (b - a))
    return T.R[-1][1]


def ang(j, s):
    """큰 가닥 j 가 p = s 에서 서는 방위(라디안, 등 = 0). 구멍 앞뒤로 비켜 돈다"""
    raw = lambda s: 2 * PI * j / NS + 1.5 * (s - S0) / 1000 + .09 * math.sin(s * .012 + j * 1.7)       # noqa: E731
    a = raw(s)
    for c, l, at, half in T.EYES:
        w = 1 - ease((abs(s - c) - l - 4) / 120)
        if w > 0:
            H, base = rad(half + 15) * w, rad(at) + 2 * PI * math.floor((raw(c) - rad(at)) / (2 * PI))
            a = base + H + (a - base) * (1 - H / PI)
    return a


def oct_(a):
    return 1 / math.cos((a + PI / 8) % (PI / 4) - PI / 8)


def side(a):
    a = abs((a + PI) % (2 * PI) - PI)
    return ease((math.degrees(a) - 20) / 42)


def strandpos(j, q, s):
    """큰 가닥 j 의 가는 줄기 q → (방위, 반지름, 굵기)"""
    a = ang(j, s)
    u, b = side(a), 2 * PI * q / 5 + s * .011 * (-1) ** j + j
    r = 7.6 + 5.6 * u + (1 + u) * .8 * math.sin(s * .02 + q * 2 + j)
    c = (69.4 + (big(s) - 88.4) * u + u * 5.5 * math.sin(b)) * oct_(a)
    return a + math.cos(b) * (20 - 4 * u) / 84, c + (big(s) - 97) * u * .3, r


def around(s, a, r):
    return B(s, r * math.sin(a), 75 + r * math.cos(a))


def trunk(js):
    def f(g):
        rnd = random.Random(js[0] + 9)
        n = round((S1 - S0) / 17)
        for j in js:
            L, fwd, turn = T.ROOT[j]
            for q in range(5):
                P, R, top = [], [], []
                a0, r0, w0 = strandpos(j, q, S0)
                deg = math.degrees(a0) % 360
                if 146 < deg < 214:                                                                 # 굴 입구 앞 땅: 짧게 말려 들어간다
                    P, R = [around(S0 - 12, a0, r0 - 2)], [3]
                else:                                                                               # 뿌리 부채: 다섯 줄기가 길이도 휨도 다르게 풀린다
                    k, da = (1, .72, .9, .58, .8)[q], rad(turn * (.4 + q * .28) + (q - 2) * 7)
                    way = [(S0 - 16 - fwd * k * 1.05 - q * 4, a0 + da * 1.25, L * k, .16), (S0 - 14 - fwd * k * .82, a0 + da, L * k * .84, .5), (S0 - 12 - fwd * k * .4, a0 + da * .62, r0 + (L * k - r0) * .52, .84), (S0 - 14, a0 + da * .22, r0 + (L * k - r0) * .2, 1.12), (S0 - 6, a0, r0 + 3, 1.14)]
                    pts = []
                    for s, a, r, w in way:
                        p = around(s, a, r)
                        p.z = max(p.z, 5 + w * 4)
                        pts.append(p)
                    P = C.curve(pts, 3)
                    for p in P:                                                                     # 빈터 길(v 100~130) 위로는 문처럼 넘어간다
                        if 66 < p.y < 160 and p.z < 44:
                            p.z = 44
                    ws = [w for *_, w in way]
                    R = [w0 * 1.16 * (ws[min(4, i // 3)] + (ws[min(4, i // 3 + 1)] - ws[min(4, i // 3)]) * (i % 3) / 3) for i in range(len(P))]
                    if q in (0, 2):                                                                 # 잔뿌리
                        for t, sg in ((4, 1), (6, -1), (3, -1)):
                            d = (P[t - 2] - P[t]).normalized()
                            e = P[t] + d * L * .16 + d.cross(V((1, 0, 0))) * sg * L * .17 + V((L * .08, 0, -6))
                            e.z = max(e.z, 4)
                            sq(g, BK[(j + t) % 5], [P[t], P[t].lerp(e, .5) + V((4, 0, 3)), e], [R[t] * 1.1, R[t] * .8, 1.6], 3, 1, j * 5 + t, 1)
                for i in range(n + 1):
                    s = S0 + (S1 - S0) * i / n
                    a, r, w = strandpos(j, q, s)
                    P.append(around(s, a, r))
                    R.append(w)
                    top.append(abs((a + PI) % (2 * PI) - PI) < 1.25)
                aE, rE, wE = strandpos(j, q, S1)
                down = 1.25 if 110 < math.degrees(aE) % 360 < 250 else .85
                l = (150, 64, 112, 38, 88)[(q * 2 + j) % 5] * down                                     # 부러진 끝: 길이가 다 다른 가시로 찢긴다
                out = (.3, .12, .2, .04, .16)[(q + j) % 5]
                for t, w in ((.3, 1.02), (.58, .82), (.82, .5), (1, .1)):
                    p = around(S1 + l * t, aE + .1 * t * (-1) ** q, rE + l * out * t * t)
                    p.z = max(p.z, 8)
                    P.append(p)
                    R.append(wE * w)
                off = len(P) - 4 - len(top)
                ms = []
                for i in range(1, n - 4):                                                            # 등과 어깨에 앉은 이끼
                    if top[i] and top[i + 4] and rnd.random() < .11 and (not ms or off + i > ms[-1][1] + 1):
                        ms.append((off + i, off + i + rnd.randrange(3, 6)))
                strand(g, BK[(q * 2 + j) % 5], P, R, q + j, 7, 1, ms)
                if q % 2 == 0:                                                                       # 찢긴 안쪽의 밝은 속살
                    strand(g, ("Pith", "PithD")[j % 2], [around(S1 + l * t, aE + .05, rE - 7 + l * out * t * t * .8) for t in (-.1, .3, .62, .86)], [wE * k for k in (.8, .74, .5, .1)], q, 6)
    return f


def soil(g):
    """뿌리가 움켜쥔 채 뽑혀 나온 흙과 돌"""
    rnd = random.Random(3)
    for i in range(46):
        a = rad(-138 + 276 * i / 45)
        r = (106, 124, 114, 132, 110, 140)[i % 6]
        if i > 34 or r * math.cos(a) < -58:                                                            # 길 쪽과 땅속은 비운다
            continue
        w = rnd.uniform(20, 32) * (1 if r < 130 else .7)
        slab(g, "Soil" if i % 7 else "StB", AT(*around(S0 - 14 + rnd.uniform(-8, 8), a, r)) @ RX(-a + rnd.uniform(-.3, .3)) @ RZ(rnd.uniform(-.3, .3)) @ AT(0, 0, -w * .4), rnd.uniform(16, 26), w, w * .8, 5)
    for i in range(20):                                                                             # 흙에서 늘어진 실뿌리
        a, r = rad(-100 + 200 * i / 19), 120 + i * 13 % 44
        p = around(S0 - 26, a, r)
        l = min(p.z - 8, 26 + i * 17 % 34)
        if abs(p.y) > 40 and l > 8:
            strand(g, BK[i % 5], [p, p + V((3, 2, -l * .5)), p + V((1, -1, -l))], [1.7, 1.2, .4], i, 5)


def limb(rows, seed, twigs=1):
    """큰 가지 하나 + 옆가지"""
    def f(g):
        pts = [B(*r[:3]) for r in rows]
        sq(g, BK[seed % 5], pts, [r[3] for r in rows], 5, 3, seed + 60, .95, .7)
        rnd = random.Random(seed)
        for i in range(1, len(rows) - 1):
            for sg in (-1, 1)[: 1 + (i % 2)] if twigs else ():
                b, d = pts[i].lerp(pts[i + 1], .3), (pts[i + 1] - pts[i]).normalized()
                w = rows[i][3]
                n = d.cross(V((0, 0, 1)))
                n = n.normalized() if n.length > .1 else V((0, 1, 0))
                e = b + (d * .8 + n * sg * (-1) ** (i + seed) * rnd.uniform(.7, 1) + V((0, 0, .5 if rows[i + 1][2] > rows[i][2] else .25))) * w * 1.9
                sq(g, BK[(i + seed + 1) % 5], [b, b.lerp(e, .5) + V((0, 0, w * .16)), e], [w * .52, w * .36, w * .1], 3, 2, seed * 3 + i, 1)
                sq(g, BK[(i + seed) % 5], [b.lerp(e, .5) + V((0, 0, w * .14)), e + d * w * .9 + V((0, 0, -w * .1))], [w * .3, w * .07], 3, 1, seed + i, 1)
    return f


def limbs(ks):
    return lambda g: [limb(T.LIMBS[k], k)(g) for k in ks] and None


def crown(g):
    for i, rows in enumerate(T.CROWN):
        limb(rows, i + 10, i)(g)
    p, v, h, w = T.CROWN[0][0]
    for i in range(16):                                                                             # 우듬지 쪽 찢긴 밑동
        a, l = i * PI / 8, (44, 16, 30, 58, 22, 38)[i % 6]
        r = w * (.2 if i % 3 == 2 else .4)
        c = lambda t: B(p - l * t + 6, v + math.sin(a) * r + 8 * t, max(9, h + math.cos(a) * r * (1 + .1 * t)))              # noqa: E731,B023
        strand(g, ("Pith", "PithD")[i % 2] if i % 3 == 2 else BK[i % 5], [c(0), c(.4), c(.75), c(1)], [w * .11, w * .1, w * .06, .8], i, 6)


def green(g):
    for i, (p, v, h, w) in enumerate(T.LEAF):
        for k in range(4):
            a = k * 2.1 + i
            r = w * .3 * (k > 0)
            clump(g, (("LfA", "LfB"), ("LfC", "LfB"), ("LfL", "LfC"))[(i + k) % 3], B(p + math.cos(a) * r, v + math.sin(a) * r, h + (6 if k == 0 else -w * .05 * k)), w * (.72 if k == 0 else .5), w * (.66 if k == 0 else .46), w * .3, i * 7 + k, 1)
    for i, (p, a, l) in enumerate(((1640, 62, 46), (1742, 74, 60), (1862, 66, 38), (1940, 58, 52), (2010, 70, 64), (2200, 64, 42), (2330, 60, 58), (2440, 72, 50), (1600, -64, 52), (1760, -70, 62), (1806, -60, 40), (1930, -66, 56), (2040, -72, 48), (2240, -62, 60), (2350, -70, 44), (2450, -60, 54))):      # 옆구리로 늘어진 덩굴
        for k in range(3):
            s, t = p + k * 7 - 7, rad(a)
            b = around(s, t, big(s) * oct_(t) + 2)
            q = l * (1, .7, .86)[k]
            y = V((0, (1 if a > 0 else -1), 0))
            strand(g, ("LfB", "LfC", "MsB")[k], [b - y * 6 + V((0, 0, 6)), b + y * 3, b + y * 5 + V((k - 1, 0, -q * .5)), b + y * 3 + V((1 - k, 0, -q))], [1.6, 1.8, 1.4, .4], i + k, 5)
            for m in range(4):
                W.cube(g, ("LfA", "LfL")[m % 2], AT(*(b + y * 5 + V(((m % 2) * 3 - 1.5, 0, -q * (.15 + m * .22))))) @ RX(.5 if a > 0 else -.5) @ RZ(m), 4.4, 1.2, 5, .3)
    for i, (p, a, w) in enumerate(T.SHELF):                                                          # 선반 버섯: 반달 갓을 어긋나게
        t = rad(a)
        b, y = around(p, t, big(p) * oct_(t) - 6), (1 if a > 0 else -1)
        for k, (dx, dz, q) in enumerate(((0, 0, 1), (w * .55, w * .34, .62), (-w * .5, -w * .32, .7))):
            ring = lambda r, z: [b + V((dx + math.cos(PI * m / 8) * r * w * q * .62, y * math.sin(PI * m / 8) * r * w * q * .78, dz + z)) for m in range(9)] + [b + V((dx - w * q * .3, -y * 4, dz + z)), b + V((dx + w * q * .3, -y * 4, dz + z))]      # noqa: E731,B023
            C.loft(g, "CapL", I4, [ring(.86, -w * .1), ring(1, 0)])
            C.loft(g, "Cap", I4, [ring(1.03, 0), ring(.9, w * .1), ring(.5, w * .16)])


def inside(seed, hole=()):
    """빈 통 한 토막: 여덟 널판. 겉은 어두운 바탕, 속은 나이테 결. hole = 빠진 널판"""
    def f(g):
        L, R0 = 156, 75
        w = 2 * R0 * math.tan(PI / 8)
        for k in range(8):
            M = AT(0, 0, R0) @ RX(PI / 4 * k)                                                       # k = 0 이 위
            for a, b in [(-L / 2, -L * .2), (L * .26, L / 2)] if k in hole else [(-L / 2, L / 2)]:
                W.cube(g, "BkD", M @ AT((a + b) / 2, 0, R0 - 13), b - a, w - 1, 12.2)
                n = max(1, round((b - a) / 26))
                for i in range(n):
                    for j in range(4):
                        W.cube(g, ("Pith", "PithD", "PithD", "BkC")[(i * 3 + j + k + seed) % 4], M @ AT(a + (b - a) * (i + .5) / n, (j - 1.5) * w * .235, R0 - 13.6 - (i + j) % 3 * .5), (b - a) / n - .4, w * .226, 1.6)
    return f


KIT = {"Fw_Trunk_" + "ABCD"[i]: trunk(js) for i, js in enumerate(((0, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10)))}
KIT.update(Fw_In_A=inside(1), Fw_In_B=inside(2), Fw_In_Hole=inside(3, (7,)), Fw_In_Gate=inside(4, (3, 5)), Fw_In_Top=inside(5, (0,)), Fw_Soil=soil, Fw_Limb_A=limbs((0, 1)), Fw_Limb_B=limbs((2, 3)), Fw_Limb_C=limbs((4, 5)), Fw_Crown=crown, Fw_Green=green)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    if "look" in sys.argv:
        import sanc_tower_kit as S

        def whole(g):
            for n, f in KIT.items():
                "_In_" in n or f(g)
        S.whole = whole
        S.VIEW = [("f1", (900, 700, 330), (100, 0, 90), 30), ("f2", (760, 260, 60), (440, 0, 110), 24), ("f3", (-1050, 620, 300), (-420, 0, 90), 32), ("f4", (60, 520, 60), (-20, 0, 90), 24), ("f5", (300, -900, 260), (0, 0, 90), 28), ("f6", (780, 0, 90), (300, 0, 90), 24)]
        S.look(sys.argv[-1])
    else:
        A.ship(KIT, PREFIX, "FallenKit")
