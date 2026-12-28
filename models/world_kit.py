# -*- coding: utf-8 -*-
"""world_kit.py — 숲의 세계수(2026-12-28). 손 표 = tools/world_tree.py. blender -b -P models/world_kit.py · -- look <폴더>
원점 = 줄기 가운데, 마을 땅 높이. 줄기는 아홉 큰 가닥이 서로 감기며 오르고, 가닥 하나하나가 땅에서는 뿌리로, 위에서는 가지로 풀린다(사용자 "줄기 여러개를 그어서")."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "tools")]
import wood_kit as W  # noqa: E402
import world_tree as T  # noqa: E402
from wood_kit import A, BK, C, I4, PI, V, clump, sq, strand  # noqa: E402

B = lambda p: V((-p[0], p[1], p[2]))                                         # 설계도(동, 남, 높이) → 블렌더  # noqa: E731
NS, TWIST = 9, 1.9                                                          # 큰 가닥 수 · 땅에서 갈림까지 감기는 각(라디안)


def rad(h):
    for (a, r), (b, q) in zip(T.TRUNK, T.TRUNK[1:]):
        if h <= b:
            return r + (q - r) * max(0, (h - a) / (b - a))
    return T.TRUNK[-1][1]


def twist(h):
    return TWIST * h / 520 + .16 * math.sin(h * .013)


def trunk(z0, z1, last=False):
    def f(g):
        n = round((z1 - z0) / 15)
        hs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
        ring = lambda h, k: [V((math.cos(2 * PI * j / 18 + twist(h)) * rad(h) * k, math.sin(2 * PI * j / 18 + twist(h)) * rad(h) * k, h)) for j in range(18)]              # noqa: E731
        C.loft(g, "BkD", I4, [ring(h, .8) for h in hs])                                            # 어두운 속
        rnd = random.Random(4)
        for j in range(NS):
            a0, ph = 2 * PI * j / NS + rnd.uniform(-.08, .08), rnd.uniform(0, 6)
            c = lambda h: (a0 + twist(h) + .07 * math.sin(h * .021 + ph), rad(h) * (.72 + .05 * math.sin(h * .017 + ph)))                  # noqa: E731,B023  큰 가닥의 가운데
            for q in range(7):                                                                      # 큰 가닥 하나 = 가는 줄기 일곱이 다시 꼬인 것
                P, R = [], []
                for h in hs:
                    a, r = c(h)
                    b = 2 * PI * q / 6 + h * .0125 + j
                    k = rad(h) * (0 if q == 6 else .155 + .02 * math.sin(h * .03 + q))
                    P.append(V((math.cos(a) * r - math.sin(a) * k * math.sin(b) * 1.15 + math.cos(a) * k * math.cos(b), math.sin(a) * r + math.cos(a) * k * math.sin(b) * 1.15 + math.sin(a) * k * math.cos(b), h)))
                    R.append(rad(h) * (.2 if q == 6 else .128 + .022 * math.sin(h * .024 + q * 2 + j)))
                ms = [(s, s + 5) for s in (rnd.randrange(1, max(2, n - 5)),)] if rnd.random() < .3 and z0 < 200 else ()
                strand(g, BK[(q * 2 + j) % 5], P, R, q + j, 7, 1, ms)
            if j % 2 == 0:                                                                          # 가닥 사이 깊은 골에 비치는 맥
                a1 = a0 + PI / NS
                strand(g, "Vein", [V((math.cos(a1 + twist(h)) * rad(h) * .84, math.sin(a1 + twist(h)) * rad(h) * .84, h)) for h in hs], [1.5 + .5 * math.sin(h * .05 + j) for h in hs], j, 5)
        for i in range(7):                                                                          # 겉을 비스듬히 감아 오르는 덩굴 줄기
            a, d, w = i * .9 + .3, (-1) ** i * (1.1 + .25 * (i % 3)), 3.4 + i % 3 * 1.5
            strand(g, BK[(i + 2) % 5], [V((math.cos(a + d * h / 260) * rad(h) * 1.03, math.sin(a + d * h / 260) * rad(h) * 1.03, h)) for h in hs], [w] * len(hs), i, 6)
    return f


def roots(ks):
    def f(g):
        for k in ks:
            rows = T.root(k)
            sq(g, BK[k % 5], [B(p) for p in rows], [p[3] for p in rows], 4, 2, k + 3, .92, 1)
            if k % 3 != 1:                                                                          # 등을 타고 흐르는 가는 맥
                N = C.curve([V(B(p)) for p in rows[1:]], 4)
                strand(g, "Vein", [p + V((0, 0, .47 * (rows[1][3] + (rows[-1][3] - rows[1][3]) * i / (len(N) - 1)))) for i, p in enumerate(N)], [.9] * len(N), k, 5)
            a, (e, m) = T.ROOTS[k][0], [V(B(rows[i])) for i in (4, 3)]                              # 끝에서 갈라지는 잔뿌리
            for s in (-1, 1) if k > 1 else ():
                t = math.radians(a + s * (34 + k * 7 % 12))
                L = 60 + k * 13 % 34
                d = V((-math.cos(t), math.sin(t), 0))
                b = m.lerp(e, .5)
                sq(g, BK[(k + 2) % 5], [b, b + d * L * .5 + V((0, 0, -4)), V((*(b + d * L).xy, -8))], [rows[4][3] * .62, rows[4][3] * .46, 7], 3, 2, k * 2 + s, .92, 1)
    return f


def leaf(g, p, w, h, seed, up=0):
    TONE = (("LfA", "LfB"), ("LfC", "LfB"), ("LfA", "LfC"), ("LfL", "LfC"))
    rnd = random.Random(seed * 17 + 3)                                                              # 큰 잎 지붕 하나 = 작은 잎 덩이 아홉을 둥글게 포갠 것
    for i in range(6):
        a, r = (0, 0) if i == 5 else (i * 2 * PI / 5 + seed, w * .31 * rnd.uniform(.88, 1.14))
        q = w * rnd.uniform(.5, .6)
        clump(g, TONE[(seed + i) % 4], (p.x + math.cos(a) * r, p.y + math.sin(a) * r * .92, p.z + up + (-.12 if i < 5 else .42) * h + rnd.uniform(-.1, .1) * h), q, q * rnd.uniform(.86, 1.1), q * .42, seed * 9 + i, 1)


def bough(ks):
    def f(g):
        for k in ks:
            a, z0, L, z1, w = T.BOUGHS[k]
            s = (-1) ** k
            P = [B(T.pt(a - 9 * s, 18, z0 - 70)), B(T.pt(a - 4 * s, 70, z0 + 8)), B(T.pt(a + 3 * s, L * .42, z0 + (z1 - z0) * .5)), B(T.pt(a - 3 * s, L * .74, z0 + (z1 - z0) * .72)), B(T.pt(a, L, z1))]
            sq(g, BK[k % 5], P, [w, w * .96, w * .7, w * .46, w * .2], 4, 3, k + 20, .95, .7)
            for i, (t, da, q, up) in enumerate(((1, 40, .5, 40), (1, -44, .46, 26), (2, 34, .42, 44), (2, -36, .4, 52), (3, 30, .26, 34))):
                b = P[t + 1].lerp(P[t], .5) if t < 3 else P[3]
                c = math.radians(a + da * s)
                e = b + V((-math.cos(c), math.sin(c), 0)) * L * q + V((0, 0, up))
                ww = w * (.46, .42, .34, .3, .26)[i]
                sq(g, BK[(k + i + 1) % 5], [b, b.lerp(e, .5) + V((0, 0, -8)), e], [ww, ww * .72, ww * .3], 3, 2, k * 7 + i, .95)
                leaf(g, e, 150 - i * 9, 44, k * 6 + i, 10)
                leaf(g, e.lerp(b, .34) + V((18 * s, -14, 0)), 104, 36, k * 6 + i + 3, 34)
            leaf(g, P[4], 176, 50, k * 5 + 1, 8)
            leaf(g, P[4] + V((26 * s, 30, 0)), 112, 38, k * 5 + 2, 44)
            leaf(g, P[3], 150, 46, k * 5 + 4, 54)
            for i in range(3):                                                                      # 잎 밑으로 늘어진 덩굴
                p = P[3].lerp(P[4], .2 + i * .33)
                strand(g, "LfB", [p + V((i * 9 - 9, 6, -6)), p + V((i * 10 - 9, 8, -42 - i * 9)), p + V((i * 9 - 8, 5, -84 - i * 16))], [3.4, 2.4, .8], i, 5)
    return f


def crown(part):
    """줄기 끝에서 곧게 솟은 우듬지와 겹겹 잎 지붕(900)"""
    def f(g):
        if part == 0:
            for i, (a, r, h, w) in enumerate(((30, 60, 770, 58), (150, 74, 800, 54), (268, 66, 742, 56), (100, 14, 850, 50))):
                sq(g, BK[i % 5], [B(T.pt(a, 22, 440)), B(T.pt(a + 20, 40, 560)), B(T.pt(a + 8, r * .8, 660)), B(T.pt(a, r, h))], [w, w * .9, w * .62, w * .28], 5, 3, i + 50, .95, .5)
            return
        for i, (a, r, h, w) in enumerate(((0, 0, 846, 230), (70, 120, 800, 210), (190, 130, 806, 214), (310, 124, 796, 206), (20, 214, 742, 196), (92, 220, 752, 200), (140, 226, 736, 190), (228, 218, 750, 200), (268, 214, 738, 192), (340, 224, 748, 196), (55, 40, 780, 190), (250, 50, 776, 190))):
            leaf(g, B(T.pt(a, r, h)), w, 58, i + 90)
            leaf(g, B(T.pt(a + 20, r + 20, h + 34)), w * .56, 40, i + 110)
    return f


KIT = dict(Wt_Low=trunk(-20, 175), Wt_Mid=trunk(175, 350), Wt_Up=trunk(350, 530))
KIT.update({"Wt_Root_" + "ABCD"[i]: roots(ks) for i, ks in enumerate(((0, 2, 11), (1, 3, 4), (5, 6, 7), (8, 9, 10)))})
KIT.update({"Wt_Bough_" + "ABCDE"[i]: bough((i * 2, i * 2 + 1)) for i in range(5)})
KIT.update(Wt_Crown_A=crown(0), Wt_Crown_B=crown(1))
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    if "look" in sys.argv:
        import sanc_tower_kit as S
        S.whole = lambda g: [f(g) for f in KIT.values()] and None
        S.VIEW = [("w1", (-1250, 1250, 120), (0, 0, 420), 30), ("w2", (-60, -470, 8), (0, 0, 150), 20), ("w3", (420, -900, 1300), (0, 0, 560), 32), ("w4", (300, -700, 30), (0, 0, 330), 24)]
        W.SPREAD = 0
        S.look(sys.argv[-1])
    else:
        W.ship(KIT, PREFIX, "WorldKit") if hasattr(W, "ship") else A.ship(KIT, PREFIX, "WorldKit")
