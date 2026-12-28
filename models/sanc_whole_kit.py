# -*- coding: utf-8 -*-
"""sanc_whole_kit.py — 심연에 거꾸로 선, 부서지지 않은 완성된 탑(2026-12-28 사용자 "심연쪽 탑은 완성된 멀쩡한 탑으로 보이게 해줘"). 놓는 곳 = tools/abyss_flip.py

  blender -b -P models/sanc_whole_kit.py · -- look <폴더>
성역의 탑(sanc_tower_kit.py)을 지은 그 함수들을 부서짐 없이 돌린다: 뜯긴 데·금·끊긴 계단·기운 허리가 없고, 머리 위에 뾰족지붕과 온전한 돌고리 셋을 얹었다. 속(큰방·눈구멍)은 만들지 않는다."""
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sanc_tower_kit as T  # noqa: E402
from sanc_tower_kit import A, AT, E8, PI, RZ, S, ST, V, quad, slab  # noqa: E402
from mathutils import Matrix  # noqa: E402


def place(m, M, c, size):
    z, f, k = T.stretch(c.z)
    return AT(c.x * f, c.y * f, z) @ Matrix.Diagonal((f, f, k, 1)) @ AT(-c.x, -c.y, -c.z) @ M


T.place, T.cut_top, T.GONE, T.WHOLE5, T.eye = place, lambda *a: 612.0, [], list(range(8)), lambda *a, **k: None
F8 = T.F8


def back(f):
    """북동 버팀벽도 성하게: 성한 쪽 둘을 반 바퀴 돌려 쓴다"""
    def g(q):
        T.F8 = lambda k: F8(k + 4)
        f(q)
        T.F8 = F8
    return g


def crown(g):
    """머리 위(높이 668~): 톱니 담 · 귀첨탑 여덟 · 팔각 뾰족지붕 · 온전한 고리 셋"""
    a = 62.0
    ringf = lambda r0, r1, z0, z1, m: T.ring(g, m, r0, r1, z0, z1)                                        # noqa: E731
    ringf(a - 14, a + 9, 660, 668, "TStoneL")
    ringf(a - 10, a + 4, 668, 673, "TStoneD")
    for k in range(8):
        for j in range(5):
            slab(g, ST[(j + k) % 7], F8(k) @ AT((j - 2) * a * E8 * .4, -a - 2, 673), a * E8 * .26, 6, 8 + (j % 2) * 3, .6)
        M = F8(k) @ RZ(PI / 8) @ AT(0, -a * 1.07, 0)
        quad(g, "TStone", M @ AT(0, 0, 655), [(3, 3, 0), (7.6, 7.6, 14), (7.6, 7.6, 34), (9, 9, 36), (9, 9, 40)])
        quad(g, "TStoneL", M @ AT(0, 0, 695), [(6.4, 6.4, 0), (4.6, 4.6, 20), (.5, .5, 44)])
        for n in range(4):                                                                              # 지붕 면: 세 단으로 꺾여 솟는다
            r0, r1, z0, z1 = ((52, 40, 672, 706), (38, 27, 706, 734), (25, 13, 734, 768), (11, 1, 768, 806))[n]
            h, q = z1 - z0, math.atan2(r0 - r1, z1 - z0)
            T._loft(g, ("TStone", "TStoneL", "TStone", "TStoneL")[n], F8(k), [[V((x * r * E8, -r, z)) for x, r, z in ((-1, r, z), (1, r, z), (1, r - 5, z), (-1, r - 5, z))] if r > 6 else [V((-r * E8, -r, z)), V((r * E8, -r, z)), V((r * E8, 0, z)), V((-r * E8, 0, z))] for r, z in ((r0, z0), (r1, z1))])
            slab(g, "TStoneD", F8(k) @ RZ(PI / 8) @ AT(0, -(r0 + r1) / 2 / math.cos(PI / 8), z0) @ T.RX(-q), 3.4, 3.4, math.hypot(h, r0 - r1), .3)
    for r, z in ((52, 672), (40, 705), (27, 733), (13, 767)):
        ringf(r - 6, r + 2.4, z, z + 3.4, "TStoneL")
    slab(g, "TBlue", AT(0, 0, 806), 7, 7, 14, 1.6)                                                        # 꼭대기의 푸른 빛
    for (r, w, t), z in (((80, 9, 6), 716), ((62, 8, 5), 752), ((44, 7, 5), 784)):
        T.hoopstone(r, ((0, PI), (PI, 2 * PI)), w, t, True)(g, AT(0, 0, z))


frag0 = T.frag
RAW = dict(Tw_Base=T.base, Tw_Fins_A=T.fins((1, 3)), Tw_Fins_B=back(T.fins((1, 3))), Tw_1=T.tier1, Tw_2=T.tier2, Tw_3=T.tier3, Tw_4=T.tier4, Tw_5=T.tier5, Tw_Head_A=T.head(0), Tw_Head_B=T.head(1), Tw_Stair_A=T.stair(0, 90), Tw_Stair_B=T.stair(90, T.N))
KIT = {"Whole" + n[2:]: T.broken(f, i) for i, (n, f) in enumerate(RAW.items())}
KIT["Whole_Crown"] = crown
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    A.SKIN.update(S.A.SKIN, TWeather=((134, 132, 123), "Limestone"), TStoneD=((148, 145, 134), "Limestone"))
    if "look" in sys.argv:
        T.whole = lambda g: [f(g) for f in KIT.values()] and None
        T.VIEW = [("멀리", (1200, 240, 60), (0, 0, 400), 40), ("머리", (330, -330, 690), (0, 0, 690), 34)]
        T.look(sys.argv[-1])
    else:
        A.ship(KIT, PREFIX, "SancWhole")
