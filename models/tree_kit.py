# -*- coding: utf-8 -*-
"""tree_kit.py — 대륙 전체가 함께 쓰는 나무(2026-12-28 사용자: "블록으로 대충 때운 나무들도 블렌더로 작업해서 가져오고", "줄기 여러개를 그어서")

  blender -b -P models/tree_kit.py · -- sheet [이름 …]      그다음 python tools/import_fbx.py models/TreeKit.fbx → python tools/tree_swap.py
옛 상자 나무(models/forest/build_kit_forest.py)와 이름·키·폭이 같다: ServerStorage.ForestKit.<이름>. 줄기 = 감겨 오르는 가닥 여럿, 가닥 끝이 그대로 가지, 잎 = 몽글한 각진 덩이.
묶음 Wood(부딪힘) · Bough(가지) · LeafA(밝은 윗잎, 눈나무는 눈) · LeafB(어두운 밑잎). 세모꼴은 한 그루 9천 아래. 눈나무 Snow_* 는 같은 메시에 빛깔만 다르다(tools/tree_swap.py)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wood_kit as W  # noqa: E402
from wood_kit import A, C, PI, V, clump, po, strand  # noqa: E402

A.SKIN.update({"Wood": ((84, 63, 46), "Wood"), "Bough": ((74, 55, 40), "Wood"), "LeafA": ((66, 100, 54), "Grass"), "LeafB": ((38, 64, 40), "Grass"), "LeafC": ((98, 126, 62), "Grass"), "Date": ((168, 96, 44), "Fabric")})
A.R.PALETTE.update({k: "#%02X%02X%02X" % A.SKIN[k][0] for k in ("Wood", "Bough", "LeafA", "LeafB", "LeafC", "Date")})
LF = ("LeafA", "LeafB")


def trunk(g, n, r, fork, ends, roots, lean=(0, 0), turn=100, seed=0, w=.62, seg=6):
    """가닥 n 줄이 감겨 올라 fork 에서 갈라진다. r = 줄기 반지름, ends = 가지 끝 (거리, 각, 높이), roots = 뿌리 끝까지 거리"""
    rnd = random.Random(seed)
    for i in range(n):
        a = 360 / n * i + rnd.uniform(-10, 10)
        l, b, h = ends[i % len(ends)]
        o = lambda q: V((lean[0] * q, lean[1] * q, 0))                                                 # noqa: E731
        t = [r * w * k * rnd.uniform(.88, 1.12) for k in (.22, .66, 1.05, 1, .92, .84)]
        q = roots * rnd.uniform(1, 1.45)
        P = C.curve([po(q, a - 14, -1.6), po(q * .55 + r * .4, a - 7, .5), po(r * .72, a, fork * .14), po(r * .5, a + turn * .35, fork * .45) + o(.4), po(r * .46, a + turn * .75, fork * .78) + o(.75), po(r * .5, a + turn, fork) + o(1)], 2)
        R = [t[min(5, j // 2)] if j % 2 == 0 else (t[j // 2] + t[min(5, j // 2 + 1)]) / 2 for j in range(len(P))]
        strand(g, "Wood", P, R, i + seed, seg)
        s, e = P[-1], po(l, b, h) + o(1)                                                                # 가닥 끝이 그대로 가지가 된다
        P = C.curve([P[-3], s, s.lerp(e, .45) + V((0, 0, -(h - fork) * .1)), e], 2)
        strand(g, "Bough", P, [R[-1] * k for k in (.9, .95, .94, .82, .66, .5, .3)][:len(P)], i, 5)


def spray(g, c, w, d, h, seed, n=22):
    """덩이 겉으로 삐죽 나온 잎 가지(2026-12-28 사용자: "나뭇잎이 너무 심심해"): 밝은 잎은 위와 어깨, 어두운 잎은 처진 치마 끝"""
    rnd = random.Random(seed * 17 + 3)
    for i in range(n):
        a, u = 137.5 * i + seed * 40, (i + .5) / n                                                       # u 0 = 꼭대기, 1 = 치마 끝
        q, z = math.sin(u * PI * .52), .5 - .62 * u ** 1.5
        p = V(c) + V((math.cos(math.radians(a)) * q * w * .47, math.sin(math.radians(a)) * q * d * .47, z * h))
        out = po(1, a + rnd.uniform(-25, 25), (.75, .35, -.1, -.5)[min(3, int(u * 4))]).normalized()
        s, l = out.cross(V((0, 0, 1))).normalized(), min(w, d) * rnd.uniform(.16, .25)
        up = s.cross(out).normalized()
        for k in (-1, 0, 1):                                                                             # 잎 셋이 한 가지
            t = (out + s * k * .75).normalized()
            m = p + t * l * .45
            x = t.cross(up).normalized() * l * .2
            C.loft(g, ("LeafC", "LeafA", "LeafC", "LeafB")[min(3, int(u * 4))] if k else ("LeafA", "LeafC", "LeafB", "LeafB")[min(3, int(u * 4))], W.I4,
                   [[p - t * l * .1], [m + x, m + up * l * .12, m - x], [p + t * l * (1.15 if k == 0 else .9) - V((0, 0, l * .15))]])


def crown(g, rows, seed, tufts):
    for i, (x, y, z, w, d, h, f) in enumerate(rows):
        clump(g, LF, (x, y, z), w, d, h, i + seed, f, tufts)
        spray(g, (x, y, z), w, d, h, i + seed, 13 if w > 13 else 11 if w > 8 else 7)


def oak_a(g):
    trunk(g, 5, 2.5, 12.5, [(8.5, 300, 23), (8, 25, 21.5), (9, 95, 22), (7.5, 170, 24), (3, 240, 27)], 5.2, (.6, .2), 110, 1)
    crown(g, ((0, 0, 22, 19, 17, 10, 2), (6, -4, 24.6, 14, 13, 9, 1), (-7, 3.5, 23.2, 14, 13, 8, 1), (0, 1, 28.6, 13, 12, 8, 1), (-2, -7, 20.4, 12, 10, 6.6, 1), (6.4, 5.6, 21, 11, 11, 7, 1),
              (9.4, -5.2, 19.6, 11, 10, 6.4, 1), (9, 4.6, 18.2, 10.4, 9.6, 6, 1), (-1.4, 9.4, 18.8, 11.4, 10, 6.4, 1), (-9.6, -2, 18.4, 11, 10.4, 6.2, 1), (2, -10, 17.6, 10, 9, 5.8, 1), (-4.6, 4.4, 15.4, 8, 7.4, 4.6, 1), (4.2, -1.6, 15, 7.4, 7, 4.2, 1)), 1, 11)


def oak_b(g):
    trunk(g, 5, 2.2, 9, [(6.6, 20, 18), (6, 100, 17), (6.6, 200, 19), (5.5, 285, 17.6), (1.5, 330, 22)], 4.6, (-.3, .3), 95, 7)
    crown(g, ((0, 0, 18, 17, 16, 11, 2), (-4.6, 3, 20.6, 12, 11, 8.6, 1), (4.4, -3, 21.6, 12, 11, 8.4, 1), (.4, .4, 25, 10.6, 10, 7.6, 1), (3, 5.6, 16, 10, 8.6, 6, 1),
              (7, 2.4, 14.6, 9.6, 9, 5.8, 1), (-1.6, 7.2, 14, 9.4, 8.6, 5.6, 1), (-7.2, -2, 15, 9.6, 9, 5.8, 1), (1.6, -7, 13.6, 9, 8.4, 5.4, 1), (-3, 2.6, 11.6, 6.6, 6, 3.8, 1), (3.4, -2, 11.8, 6.2, 5.8, 3.6, 1)), 11, 11)


def giant(g):
    trunk(g, 8, 4.7, 32, [(12, 10, 43), (11, 58, 44.6), (13, 100, 42), (11, 150, 45), (13, 196, 43), (11, 243, 44), (12, 290, 41.6), (3, 330, 50)], 10.5, (.8, .5), 130, 3, .52, 7)
    crown(g, ((0, 0, 44.6, 29, 27, 11, 2), (8.6, -6, 47, 19, 18, 10, 1), (-9.4, 6, 46.6, 19, 17, 9.6, 1), (1, 3, 51.4, 20, 19, 9, 1), (-2, -2, 55.4, 13, 12, 6.6, 1), (4.4, 11, 42, 15, 12, 7, 1), (-7, -9.6, 41.6, 15, 13, 7, 1), (12, 5, 43.4, 13, 12, 7, 1),
              (14.4, 3, 39.4, 16, 14.6, 8, 1), (6.4, 13.4, 37.8, 15, 14, 7.6, 1), (-7, 13, 38.8, 15.6, 14, 7.8, 1), (-14.6, -1, 38.4, 16, 15, 8, 1), (-6.4, -13.4, 38, 15, 14, 7.6, 1), (8, -13, 38.8, 15.4, 14.4, 7.8, 1), (6.6, 4, 33.6, 10, 9.4, 5.6, 1), (-5.6, 5.4, 34.2, 9.4, 9, 5.2, 1), (-3.6, -6.8, 33.2, 9.8, 9, 5.4, 1), (5.6, -4.8, 28.4, 8.4, 7.8, 4.6, 1), (-5.8, 1.4, 27, 7.6, 7.2, 4.2, 1), (2.4, 6, 29.6, 8, 7.4, 4.4, 1)), 31, 13)


def birch(g):
    trunk(g, 3, 1.25, 15, [(3.4, 330, 25), (3.6, 130, 22), (2.4, 225, 28)], 2.4, (.9, 0), 80, 5, .66)
    crown(g, ((.6, 0, 24, 10.4, 9.4, 7.6, 1), (-2.2, 2.4, 21, 8.4, 7.4, 5.6, 1), (3.4, -1.4, 27.4, 7.6, 7.2, 6, 1), (3.6, -3.4, 20.4, 7, 6.4, 4.8, 1), (.8, .5, 30.4, 5.8, 5.6, 4.6, 1),
              (3.4, 3, 18.4, 6.8, 6.2, 4.6, 1), (-3, -2.2, 17.4, 6.4, 6, 4.4, 1), (1.4, -1, 15, 4.8, 4.6, 3.2, 1)), 51, 9)


def pine(h, r, tiers, seed):
    """침엽수: 뾰족한 가지가 층층이 처진 치마. 밑면은 어두운 잎, 위는 밝은 잎(눈나무에서는 쌓인 눈)"""
    def f(g):
        rnd = random.Random(seed)
        for i in range(4):
            a = i * 90 + 30
            P = C.curve([po(h * .085, a - 20, -1.4), po(h * .05, a - 8, .5), po(h * .018, a, h * .1), po(h * .012, a + 70, h * .5), po(.1, a + 120, h * .93)], 2)
            strand(g, "Wood", P, [h * k for k in (.012, .017, .022, .023, .022, .019, .015, .011, .005)], i, 5)
        z0 = h * .17
        for t in range(tiers):
            u = t / (tiers - 1)
            R, z, n = r * (1 - u) ** .82 + h * .04, z0 + (h * .96 - z0) * u ** .94, max(6, round(11 - 5 * u))
            th, c = h / tiers * 1.25, V((rnd.uniform(-.02, .02) * h, rnd.uniform(-.02, .02) * h, z)) * 1
            tips = [rnd.uniform(.86, 1.12) for _ in range(n)]
            turn = t * 1.1 + seed
            def rim(k, lift, valley):                                                                    # noqa: ANN001,ANN202,B023
                out = []
                for j in range(n * 2):                                                                  # noqa: B023
                    a, tip = PI * j / n + turn, j % 2 == 0                                              # noqa: B023
                    q = R * (tips[j // 2] if tip else valley) * k                                       # noqa: B023
                    out.append(c + V((math.cos(a) * q, math.sin(a) * q, (-R * .3 if tip else -R * .1) + lift)))      # noqa: B023
                return out
            top = lambda k, dz: [c + V((math.cos(PI * j / n + turn) * R * k, math.sin(PI * j / n + turn) * R * k, dz)) for j in range(n * 2)]      # noqa: E731,B023
            C.loft(g, "LeafB", W.I4, [top(.2, th * .1), rim(1, -R * .02, .66), top(.2, th)])
            C.loft(g, "LeafA", W.I4, [rim(.6, R * .06, .8), rim(.93, R * .085, .72), rim(.55, th * .36 + R * .07, .86), top(.16, th * 1.08)])
    return f


def bush(rows, seed):
    return lambda g: [clump(g, LF, (x, y, z), w, d, h, seed + i, 1, 8) for i, (x, y, z, w, d, h) in enumerate(rows)] and None


def log(g):
    """쓰러진 통나무(축 = y): 가닥이 벌어진 부러진 끝과 뿌리 끝"""
    for i in range(6):
        a = i * 60
        o = lambda k, y, t=0: V((math.cos(math.radians(a + t)) * k, y, 1.75 + math.sin(math.radians(a + t)) * k))      # noqa: E731,B023
        P = C.curve([o(2.5, 10.6), o(1.5, 9), o(1.02, 6, 10), o(.96, 0, 26), o(.9, -5, 40), o(1, -8.4 - i % 3 * 1.1, 46)], 2)
        strand(g, "Wood", P, [.4, .62, .84, .92, .98, .96, .94, .92, .88, .7, .3], i, 6)
    strand(g, "Bough", C.curve([V((.6, -3.4, 2.6)), V((1.8, -4.4, 4.2)), V((2.2, -6.2, 5.6))], 2), [.5, .46, .4, .3, .16], 2, 5)
    clump(g, LF, (-.9, 3, 3.3), 3.2, 4.6, 1.5, 71, 1, 4)
    clump(g, LF, (.6, -6, 3.2), 2.6, 3.2, 1.2, 72, 1, 3)


def palm(lean, seed):
    """대추야자(키 24): 마디진 줄기 + 활처럼 휜 잎 열넷(깃 조각) + 대추 송이"""
    def f(g):
        rnd = random.Random(seed)
        P = C.curve([V((0, 0, -1.5)), V((lean * .1, 0, 4)), V((lean * .42, .2, 12)), V((lean, 0, 23))], 8)
        strand(g, "Wood", P, [(1.12 - .5 * i / (len(P) - 1)) * (1.16 if i % 2 else .92) * (1.5 if i == 0 else 1.2 if i < 3 else 1) for i in range(len(P))], seed, 8)
        for i in range(5):
            strand(g, "Wood", C.curve([po(3.2, i * 72, -1.4), po(1.9, i * 72 + 6, .1), po(.7, i * 72 + 12, 2.4)], 2), [.2, .34, .46, .5, .4], i, 5)
        top = P[-1]
        for i in range(9):                                                                               # 잘라 낸 잎자루
            a = i * 40
            strand(g, "Bough", [top + po(.4, a, -2.2 + i % 3 * .7), top + po(1.15, a, -1 + i % 3 * .7)], [.3, .2], i, 5)
        for i in range(14):
            a, up, l = i * 137.5, (62, 40, 20, 6)[i % 4], rnd.uniform(8.4, 10.6)
            Q, e, p = [top + V((0, 0, .1))], math.radians(up), top + V((0, 0, .1))
            for k in range(8):
                p = p + po(l / 8 * math.cos(e), a, l / 8 * math.sin(e))
                Q.append(p)
                e -= math.radians(11 + k * 2.2)
            strand(g, "LeafB", Q, [.17 - .018 * k for k in range(9)], i, 4)
            for k in range(1, 9):
                d = (Q[k] - Q[k - 1]).normalized()
                s = d.cross(V((0, 0, 1))).normalized()
                w = 2.5 * math.sin(PI * (k + .8) / 10) + .3
                for sd in (-1, 1):
                    for m in (0, .5):
                        b = Q[k - 1].lerp(Q[k], .5 + m)
                        t = b + s * sd * w + d * w * .55 - V((0, 0, w * .32))
                        C.loft(g, "LeafA" if (k + i) % 3 else "LeafB", W.I4, [[b - d * .26, b + d * .26, b + V((0, 0, .1))], [t]])
        for a in (20, 140, 260):
            for j in range(5):
                c = top + po(1.5 + j % 2 * .4, a + j * 9, -1.2 - j * .42)
                A.C.loft(g, "Date", W.I4, [[c + V((x * .3, y * .3, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (-.4, .4)])
    return f


KIT = dict(Oak_A=oak_a, Oak_B=oak_b, Giant_A=giant, Birch_A=birch, Pine_A=pine(42, 10.6, 9, 1), Pine_B=pine(30, 8.2, 7, 4),
           Bush_A=bush([(0, 0, 1.8, 8.6, 7.6, 4.8), (2, -1, 4.2, 6.4, 5.6, 4), (-2.4, 2, 3.2, 5.6, 5.6, 4)], 81), Bush_B=bush([(0, 0, 1.2, 7.4, 5.6, 3.6), (2.5, 1, 2.3, 5.2, 4.6, 3.2), (-2.6, -1, 1.8, 4.6, 4.4, 3)], 91),
           Log_A=log, Palm_A=palm(2.6, 1), Palm_B=palm(6.4, 4))
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    A.ship(KIT, PREFIX, "TreeKit")
