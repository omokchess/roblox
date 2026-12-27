# -*- coding: utf-8 -*-
"""mire_top_kit.py — 늪지대 지상 물건. (2026-12-27 사용자: "공중에 뜬 나무랑 대충 블록으로 때운 오브젝트들좀 재구성 하자")

  blender -b -P models/mire_top_kit.py              → MireTop.fbx(9MB 넘으면 _1, _2 …) · MireTop.json
  blender -b -P models/mire_top_kit.py -- 이름 …     → 그 틀만 지어 검사(파일은 안 씀)
  blender -b -P models/mire_top_kit.py -- sheet [이름 …] → models/render/mire_top.png
그다음 python tools/import_fbx.py models/MireTop*.fbx → python tools/kalodor_kit.py MireTop. 놓는 표 = tools/mire_dress.py · mire_town.py.
나무 = 맵 양식(블록 잎 덩이)을 지키되 줄기·뿌리·가지는 이어진 한 몸이고, 뿌리가 땅속 6 아래까지 내려가 비탈에서도 뜨지 않는다. 치수 표는 tools/swamp_flora.py 것을 그대로 쓴다.
약속은 mire_kit.py 와 같다: 앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y), 틀 이름 Y_이름. 사람·짐승 모양, 뼈는 두지 않는다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from mathutils import Matrix, Vector  # noqa: E402

import canyon_kit as Z  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_street as K  # noqa: E402
import kalodor_wares as W  # noqa: E402
import mire_kit as Q  # noqa: E402
import roman_lib as R  # noqa: E402
import swamp_flora as F  # noqa: E402
from kalodor_furn import ball, bx, lathe  # noqa: E402
from kalodor_relics import RX, RY, RZ, T as AT  # noqa: E402
from kalodor_street import board, frag, lash, limb, plank  # noqa: E402

PI, V, I4 = math.pi, Vector, Matrix()
SKIN = {   # 이름: (빛깔, 로블록스 재질) — tools/kalodor_kit.py 가 MireTop.json 의 _skin 으로 읽는다
    "LeafA": ((54, 74, 44), "Grass"), "LeafB": ((66, 88, 51), "Grass"), "LeafC": ((43, 61, 38), "Grass"), "ManA": ((50, 84, 48), "Grass"), "ManB": ((40, 70, 42), "Grass"), "ManC": ((61, 97, 55), "Grass"),
    "BroadA": ((62, 97, 51), "Grass"), "BroadB": ((52, 84, 46), "Grass"), "BroadC": ((45, 75, 43), "Grass"), "GiantA": ((62, 82, 46), "Grass"), "GiantB": ((75, 97, 53), "Grass"), "GiantC": ((52, 70, 42), "Grass"),
    "TrunkA": ((70, 53, 40), "Wood"), "TrunkB": ((52, 40, 31), "Wood"), "TrunkGrey": ((106, 98, 90), "Wood"), "TrunkPale": ((128, 118, 106), "Wood"), "GiantBark": ((92, 78, 62), "Wood"), "GiantDark": ((74, 62, 50), "Wood"),
    "HangMoss": ((110, 120, 90), "Grass"), "ReedA": ((104, 120, 62), "Grass"), "ReedB": ((134, 129, 74), "Grass"), "ReedHead": ((86, 58, 38), "SmoothPlastic"), "PadA": ((68, 105, 56), "SmoothPlastic"), "PadB": ((84, 120, 65), "SmoothPlastic"),
    "Petal": ((226, 172, 192), "SmoothPlastic"), "PetalCore": ((240, 212, 116), "SmoothPlastic"), "AltarA": ((94, 98, 92), "Slate"), "AltarB": ((78, 82, 78), "Slate"), "AltarC": ((112, 116, 107), "Slate"), "AltarGroove": ((52, 60, 54), "Slate"),
    "HerbG": ((92, 128, 68), "Grass"), "HerbD": ((66, 96, 54), "Grass"), "HerbP": ((134, 104, 142), "SmoothPlastic"), "HerbY": ((180, 157, 84), "SmoothPlastic"), "LidIron": ((92, 90, 92), "Metal"), "LidPale": ((132, 130, 130), "Metal"), "LidRust": ((112, 74, 54), "CorrodedMetal"),
    "PanBrass": ((160, 130, 76), "Metal"), "FlueA": ((86, 85, 80), "Slate"), "FlueB": ((68, 68, 65), "Slate"),
}
R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in SKIN.items()})
DEEP = -7.0                                                                                               # 뿌리가 내려가는 깊이
rad = math.radians


def po(r, a, z=0.0):
    return V((r * math.cos(rad(a)), r * math.sin(rad(a)), z))


# ================================================================ 나무 부품
def chunk(g, m, M, w, d, h, rnd):
    """귀가 깎인 네모 잎 덩이. 위아래가 조금 좁다"""
    c = min(w, d) * rnd.uniform(.05, .1)
    x, y = w / 2, d / 2
    ring = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    j = [(rnd.uniform(-.05, .05) * w, rnd.uniform(-.05, .05) * d) for _ in ring]
    C.loft(g, m, M, [[V(((a + p) * k, (b + q) * k, z * h)) for (a, b), (p, q) in zip(ring, j)] for z, k in ((-.5, .93), (-.34, 1), (.36, .985), (.5, .92))])


def pad(g, tones, c, w, d, h, yaw, seed, lumps=3):
    """납작한 잎층 하나: 큰 덩이 + 가장자리에 물린 작은 덩이"""
    rnd = random.Random(seed * 131 + 7)
    M = AT(*c) @ RZ(rad(yaw)) @ RX(rnd.uniform(-.05, .05)) @ RY(rnd.uniform(-.05, .05))
    chunk(g, tones[0], M, w, d, h, rnd)
    for i in range(lumps):
        a = 2 * PI * i / lumps + rnd.uniform(-.5, .5) + seed
        q = rnd.uniform(.3, .42)
        chunk(g, tones[1 + i % (len(tones) - 1)], M @ AT(math.cos(a) * w * .4, math.sin(a) * d * .4, h * rnd.uniform(-.34, .46)) @ RZ(rnd.uniform(-.6, .6)), w * q, d * q * 1.15, h * rnd.uniform(.55, .8), rnd)


def strand(g, x, y, z, l, seed, w=.5):
    """잎 밑에 엉겨 늘어진 이끼 두세 가닥(위 끝은 잎 속)"""
    rnd = random.Random(seed * 17 + 3)
    for i in range(3):
        a, q = rnd.uniform(0, 2 * PI), l * (1, .7, .52)[i]
        s = V((x + (i - 1) * w * .9 * math.cos(seed), y + (i - 1) * w * .9 * math.sin(seed), z + 1))
        C.tube(g, "HangMoss", I4, [s, s + V((.18 * math.cos(a), .18 * math.sin(a), -q * .5 - .5)), s + V((.1 * math.sin(a), .1, -q - 1))], w * (1, .7, .8)[i], .08, 5, .4)


def roots(g, m, r0, r1, z, t, angles, deep=DEEP, seg=7):
    """밑동에서 뻗어 땅으로 파고드는 뿌리"""
    for i, a in enumerate(angles):
        k = 1 + .16 * (i % 3 - 1)
        limb(g, m, [po(r0 * .3, a, z * k), po(r0 * .8, a, z * .52 * k), po(r0 + (r1 - r0) * .5, a + 5, z * .12), po(r1 * k, a + 9, deep * .35), po(r1 * k * 1.08, a + 11, deep)], [t * .75, t, t * .8, t * .6, t * .3], seg, .05, i * 1.9, 2)


def branch(g, m, pts, rs, seg=7, seed=0):
    limb(g, m, pts, rs, seg, .05, seed, 2)


# ================================================================ 나무
def cypress(i):
    _, H, T, (la, lk), brs, knees = F.CYPRESS[i]

    def f(g):
        at = lambda q: po(lk * q * q, la, H * q)  # noqa: E731
        limb(g, "TrunkA", [V((0, 0, DEEP)), V((0, 0, 0)), at(.09), at(.22), at(.5), at(.78), at(1)], [T * 1.15, T * 1.05, T * .74, T * .5, T * .43, T * .34, T * .2], 10, .06, i * 1.3, 2, .3)
        roots(g, "TrunkA", T * 1.0, T * 1.75, T * 1.9, T * .36, (12, 74, 131, 205, 262, 318))
        for k, a in enumerate(knees):
            q = po(T * 1.8 + 2.5 + k, a)
            limb(g, "TrunkB", [q + V((0, 0, DEEP)), q + V((0, 0, .4)), q + V((.1, 0, 1.6 + .5 * k)), q + V((.16, .05, 2.4 + .5 * k))], [.95, .8, .5, .12], 6, .06, k, 1)
        for b, (hf, a, L, w) in enumerate(brs):
            s = at(hf)
            mid, tip = s + po(L * .55, a, L * .32), s + po(L, a + 5, L * .4)
            branch(g, "TrunkA", [at(hf - .05), s + po(L * .2, a, L * .1), mid, tip], [T * .2, T * .19, T * .13, T * .06], 7, b)
            t = ("LeafA", "LeafB", "LeafC") if b % 3 == 0 else ("LeafB", "LeafA", "LeafC") if b % 3 == 1 else ("LeafC", "LeafA", "LeafB")
            pad(g, t, tip + V((0, 0, 1.4)), w, w * .82, 3.4, a + 12, b + i * 7, 4)
            pad(g, t[1:] + t[:1], mid + po(1.5, a - 30, 2.6), w * .72, w * .64, 3.0, a - 40, b + i * 7 + 40, 2)
            pad(g, t[2:] + t[:2], tip + po(w * .3, a + 70, 3.6), w * .55, w * .5, 2.6, a + 75, b + i * 7 + 80, 2)
            for k in range(3):
                q = tip + po(w * (.2 + .08 * k), a + 80 + 115 * k, -.1)
                strand(g, *q, 4.6 + 1.5 * ((b + k) % 3), b * 5 + k)
        pad(g, ("LeafA", "LeafB", "LeafC"), at(1) + V((0, 0, 1.0)), 13, 11, 3.2, la + 25, i + 200, 4)
        pad(g, ("LeafC", "LeafA", "LeafB"), at(1) + V((1.5, 1, 3.4)), 8, 7.5, 2.8, la + 70, i + 210, 2)
    return f


def mangrove(i):
    _, H, rts, brs = F.MANGROVE[i]

    def f(g):
        for k, a in enumerate(rts):                                                                       # 버팀뿌리: 둥글게 꺾여 물 밑 땅속까지
            y, r = 5.4 + 1.3 * (k % 3), 5.4 + .8 * (k % 3)
            limb(g, "TrunkA" if k % 3 else "TrunkB", [po(.5, a, y + .8), po(2.4, a + 3, y + .9), po(r * .82, a + 6, y - 1), po(r + .7, a + 9, .6), po(r + 1.2, a + 11, DEEP)], [.62, .52, .44, .4, .3], 7, .06, k * 1.4, 3)
            if k % 2:
                limb(g, "TrunkB", [po(r * .72, a + 5, y - .4), po(r * .62, a - 12, y - 2.6), po(r * .74, a - 18, DEEP)], [.26, .24, .18], 5, .05, k, 2)
        top = V((1, .6, H))
        limb(g, "TrunkA", [V((0, 0, 3.2)), V((0, 0, 5.2)), V((.4, .2, H * .62)), top], [.7, 1.65, 1.25, .8], 9, .07, i, 2, .3)
        for b, (a, L) in enumerate(brs):
            s = top + V((0, 0, -3 + b * .7))
            tip = s + po(L, a, L * .4)
            branch(g, "TrunkA", [s + V((0, 0, -.6)), s + po(L * .5, a - 4, L * .14), tip], [.66, .52, .3], 7, b)
            t = [("ManA", "ManC", "ManB"), ("ManC", "ManA", "ManB"), ("ManB", "ManA", "ManC")][b % 3]
            pad(g, t, tip + V((0, 0, 1.4)), 10, 9, 5.6, a + 20, b + i * 9 + 300, 5)
            pad(g, t[1:] + t[:1], tip + po(3.8, a + 80, 3), 7.5, 8, 4.8, a - 25, b + i * 9 + 330, 3)
            pad(g, t[2:] + t[:2], s + po(L * .5, a - 40, 1.6), 6.5, 6, 4.2, a + 60, b + i * 9 + 360, 2)
        pad(g, ("ManC", "ManA", "ManB"), top + V((0, 0, 3.6)), 12, 11, 6.2, 35, i + 390, 5)
        pad(g, ("ManA", "ManC", "ManB"), top + V((2, 1, 7)), 8, 7.5, 5, 80, i + 395, 3)
    return f


def dead(i):
    _, H, brs = F.DEAD[i]

    def f(g):
        at = lambda q: V((-.9 * q * q, -.6 * q, H * q))  # noqa: E731
        limb(g, "TrunkGrey", [V((0, 0, DEEP)), V((0, 0, .2)), at(.12), at(.4), at(.7), at(1.0)], [2.6, 2.5, 1.7, 1.3, 1.0, .55], 9, .08, i * 2.1, 2, .35, 3.2)
        roots(g, "TrunkGrey", 2.2, 5.0, 4.2, .8, (20, 96, 170, 236, 305))
        for b, (hf, a, L, u) in enumerate(brs):
            s = at(hf)
            mid, tip = s + po(L * .55, a, L * .35 * u), s + po(L, a - 9, L * .85 * u)
            branch(g, "TrunkGrey", [at(hf - .03), s + po(L * .22, a, L * .1 * u), mid, tip], [.78, .66, .46, .1], 7, b)
            for k, (q, da, l) in enumerate(((.5, 38, .4), (.75, -42, .3))):                                # 잔가지
                p = s.lerp(tip, q) + V((0, 0, -L * .06 * u))
                branch(g, "TrunkPale", [p, p + po(L * l * .5, a + da, L * .12), p + po(L * l, a + da * 1.2, L * .34)], [.3, .2, .04], 5, k)
            if b % 2 == 0:
                strand(g, *(mid + V((0, 0, -.9))), 5.2, b + 60, .42)
        for k, (z, a) in enumerate(((H * .2, 60), (H * .26, 85), (H * .33, 40))):                           # 줄기에 붙은 버섯
            ball(g, "TrunkPale", *po(1.5, a, z), .8 - .12 * k, .22, 9)
    return f


def broad(i):
    _, H, brs = F.BROAD[i]

    def f(g):
        at = lambda q: V((-.5 * q, .4 * q, H * .78 * q))  # noqa: E731
        limb(g, "TrunkA", [V((0, 0, DEEP)), V((0, 0, .2)), at(.16), at(.45), at(.75), at(1)], [2.7, 2.5, 1.7, 1.45, 1.2, .8], 10, .07, i, 2, .3)
        roots(g, "TrunkA", 2.3, 5.2, 3.6, .85, (0, 66, 128, 190, 250, 312))
        for b, (hf, a, L) in enumerate(brs):
            s = at(hf)
            mid, tip = s + po(L * .6, a, L * .55), s + po(L, a, L * .7)
            branch(g, "TrunkA", [at(hf - .08), s + po(L * .24, a, L * .16), mid, tip], [.95, .8, .6, .34], 7, b)
            t = [("BroadA", "BroadB", "BroadC"), ("BroadB", "BroadA", "BroadC"), ("BroadC", "BroadA", "BroadB")][b % 3]
            pad(g, t, tip + V((0, 0, 1.6)), 9.5, 8.8, 5.6, a + 15, b + i * 9 + 500, 5)
            pad(g, t[1:] + t[:1], tip + po(3, a + 70, 3.8), 7, 6.5, 4.8, a - 30, b + i * 9 + 530, 3)
            pad(g, t[2:] + t[:2], mid + V((0, 0, 2.5)), 6.5, 6, 4.4, a + 50, b + i * 9 + 560, 2)
        pad(g, ("BroadA", "BroadB", "BroadC"), at(1) + V((0, 0, 3)), 9, 8.5, 6.2, 40, i + 590, 5)
        pad(g, ("BroadB", "BroadA", "BroadC"), at(1) + V((-1, .5, 6)), 6, 6, 4.4, 75, i + 595, 3)
    return f


# ================================================================ 풀숲 · 물풀
def bush(rows, seed, blades):
    """작은 잎 덩이가 뭉친 떨기: rows = (x, y, z, 폭, 높이). 덩이 사이로 줄기와 긴 잎이 나온다"""
    def f(g):
        rnd = random.Random(seed)
        for i, (x, y, z, w, h) in enumerate(rows):
            t = [("LeafB", "LeafA"), ("LeafA", "LeafB"), ("LeafC", "LeafA")][i % 3]
            pad(g, t, (x, y, z), w, w * rnd.uniform(.8, 1), h, rnd.uniform(0, 90), seed + i, 3)
            C.tube(g, "TrunkB", I4, [(x * .3, y * .3, -2.4), (x * .8, y * .8, z)], .2, .12, 5)
        for i in range(blades):
            a, l = i * 2.4 + seed, rnd.uniform(1.8, 3.2)
            C.leaf(g, "LeafB" if i % 2 else "BroadA", AT(1.3 * math.cos(a), 1.3 * math.sin(a), -.2) @ RZ(a) @ RY(-rnd.uniform(.6, 1.1)), l * 1.3, .5, .02, -.22, 5)
    return f


def fern(g):
    """늪 고사리: 휘어 늘어진 긴 잎 열하나"""
    for i in range(11):
        a, l = i * 2.399, 3.4 - .9 * (i % 3) / 2
        up = 1.15 - .4 * (i % 3) / 2
        stem = [po(.2, math.degrees(a), -1.6), po(l * .3, math.degrees(a), l * .42 * up), po(l * .7, math.degrees(a), l * .55 * up), po(l * 1.05, math.degrees(a), l * .28 * up)]
        P = C.curve(stem, 4)
        C.tube(g, "LeafC", I4, P, .08, .03, 4)
        for k in range(4, len(P) - 1, 1):
            s = 1 - (k - 4) / (len(P) - 3)
            for e in (-1, 1):
                C.leaf(g, ("BroadA", "LeafB")[i % 2], AT(*P[k]) @ RZ(a + e * 1.15) @ RY(.18), .5 + .95 * s, .42, .015, -.12, 2)


def cattail(n, h0, spread, seed):
    """부들: 가는 대 · 긴 칼잎 · 통통한 이삭"""
    def f(g):
        rnd = random.Random(seed)
        for i in range(n):
            a, r = i * 137.5, spread * (.25 + .75 * ((i * 7) % n) / n)
            h = h0 * rnd.uniform(.78, 1.08)
            b, d = po(r, a), po(rnd.uniform(.4, 1.0), a + rnd.uniform(-30, 30))
            if i % 3 == 0:                                                                                # 이삭 달린 대
                C.tube(g, "ReedB", I4, [b + V((0, 0, -3)), b + d * .3 + V((0, 0, h * .5)), b + d + V((0, 0, h + .9))], .11, .05, 5)
                M = AT(*(b + d * .82 + V((0, 0, h - 1.5)))) @ RY(d.x * .12) @ RX(-d.y * .12)
                W.turn(g, "ReedHead", M, [(.05, 0), (.25, .12), (.29, .5), (.29, 1.2), (.22, 1.55), (.05, 1.7)], 8)
            for k in range(2):                                                                            # 칼잎
                q, l = a + 70 * k + rnd.uniform(-30, 30), h * rnd.uniform(.65, .95)
                o = po(l * rnd.uniform(.14, .34), q)
                s = b + po(.3, q)
                C.tube(g, "ReedA" if (i + k) % 3 else "ReedB", I4, C.curve([s + V((0, 0, -3)), s + o * .15 + V((0, 0, l * .5)), s + o * .7 + V((0, 0, l * .9)), s + o * 1.5 + V((0, 0, l * .84))], 2), .2, .02, 4, .28)
    return f


def lily(pads, flowers):
    """물에 뜬 둥근 잎: 한쪽이 갈라지고 가장자리가 살짝 들렸다. 꽃은 겹꽃잎"""
    def f(g):
        for i, ((x, _, y), s, yaw) in enumerate(pads):
            m, r = "PadA" if i % 2 == 0 else "PadB", s * .54
            ring = [rad(yaw + 16 + k * (328 / 17)) for k in range(18)]
            c = V((-x + r * .12 * math.cos(rad(yaw)), y + r * .12 * math.sin(rad(yaw)), .02))
            rim = [V((-x + r * math.cos(a) * (1 + .03 * math.sin(a * 5 + i)), y + r * math.sin(a), .05 + .07 * (k % 2))) for k, a in enumerate(ring)]
            mid = [V((-x, y, .02)).lerp(q, .72) + V((0, 0, .02 - q.z * .5)) for q in rim]
            vs = [c, *mid, *rim]
            n = len(rim)
            fs = [(0, 1 + k, 2 + k) for k in range(n - 1)] + [(1 + k, 1 + n + k, 2 + n + k, 2 + k) for k in range(n - 1)]
            lo = [v - V((0, 0, .1)) for v in vs]
            N = len(vs)
            edge = [0, 1, 1 + n] + [2 + n + k for k in range(n - 1)] + [n]
            fs2 = [tuple(N + v for v in reversed(q)) for q in fs] + [(b, a, a + N, b + N) for a, b in zip(edge, edge[1:] + edge[:1])]
            C.raw(g, m, I4, vs + lo, fs + fs2)
        for x, y in flowers:
            for k, (n, l, t) in enumerate(((8, 1.0, .35), (6, .78, .75), (4, .5, 1.1))):
                for i in range(n):
                    C.leaf(g, "Petal", AT(-x, y, .2 + k * .08) @ RZ(2 * PI * (i + k * .5) / n) @ RY(-t), l, .46, .02, .12, 4)
            ball(g, "PetalCore", -x, y, .42, .22, .2, 8)
    return f


def log(g):
    """쓰러진 통나무: 속이 빈 부러진 끝, 뽑힌 밑동 뿌리, 이끼, 버섯"""
    limb(g, "TrunkB", [(-9.5, 0, .9), (-4, .1, 1.0), (2, .4, .9), (9, 1, .8)], [1.7, 1.45, 1.3, 1.05], 12, .07, 2, 3, .15, 1.2, None)
    limb(g, "TrunkB", [(3, .6, 1.4), (4.6, 2.0, 2.8), (6.4, 3.4, 4.6)], [.55, .42, .12], 7, .06, 1, 2)
    for i, (a, l) in enumerate(((20, 3.4), (75, 2.8), (130, 3.2), (200, 2.6), (265, 3.0), (320, 3.6))):    # 들린 뿌리판
        d = V((0, math.cos(rad(a)), math.sin(rad(a))))
        limb(g, "TrunkA", [V((-8.8, 0, .9)), V((-10, 0, .9)) + d * l * .5, V((-10.8 + .3 * i % 2, 0, .9)) + d * l], [.9, .5, .12], 6, .07, i, 2)
    for x, y, w, d, s in ((-3, .1, 5, 2.4, 1), (3.6, .5, 3.4, 2.0, 4), (-7, 0, 2.4, 2.2, 7)):
        Q.moss(g, x, y, 1.95 if x < 0 else 1.75, w, d, .45, s)
    for i, (x, z, r) in enumerate(((-1, .9, .8), (.4, 1.3, .6), (-.4, .4, .5), (5.4, .9, .6))):
        ball(g, "CapPale", x, -1.25 + .02 * i, z, r, .2, 10)


# ================================================================ 허리 굽은 큰나무 (tools/mire_dress.py giant 와 같은 자리표)
X3 = lambda q: V((-q[0], q[2], q[1]))  # noqa: E731
TRUNK = [((0, -14, 0), 17), ((0, -2, 0), 16.4), ((-1, 14, 1), 13), ((-5, 40, 6), 10.8), ((-14, 66, 16), 9.4), ((-28, 92, 32), 8), ((-48, 114, 50), 6.6), ((-72, 130, 68), 5), ((-98, 138, 84), 2.6)]
LIMBS = [([(-12, 60, 14), (16, 88, 2), (44, 100, -10)], 4.6), ([(-26, 88, 29), (-52, 112, 6), (-74, 124, -16)], 4.2), ([(-26, 88, 29), (-14, 118, 58), (4, 133, 82)], 4.2), ([(-46, 111, 47), (-40, 142, 40), (-26, 162, 28)], 4.2), ([(-70, 128, 66), (-60, 146, 96)], 3.2), ([(-70, 128, 66), (-102, 148, 52)], 3.2)]
CROWN = [(44, 104, -10, 52, 13, 44, 8), (30, 114, 2, 38, 11, 36, 30), (58, 96, -18, 32, 9, 34, -14), (-74, 126, -18, 54, 13, 46, -10), (-62, 137, -8, 38, 12, 36, 24), (-92, 118, -26, 32, 9, 30, 12), (6, 136, 84, 54, 14, 46, 14), (-8, 147, 74, 38, 11, 36, -18), (24, 128, 94, 32, 9, 32, 34),
         (-26, 164, 26, 60, 15, 54, -8), (-36, 175, 34, 42, 12, 40, 20), (-8, 156, 14, 36, 10, 34, 44), (-58, 152, 98, 50, 13, 46, 6), (-70, 163, 90, 34, 11, 34, -22), (-104, 152, 54, 52, 13, 46, -16), (-96, 163, 62, 34, 11, 34, 18), (-100, 144, 88, 44, 12, 42, 10), (-114, 135, 96, 32, 9, 30, -30), (-46, 142, 62, 40, 10, 42, 0)]


def giant(g):
    limb(g, "GiantBark", [X3(p) for p, _ in TRUNK], [r for _, r in TRUNK], 22, .07, .7, 5, .1)
    for i, (a, l, h, t) in enumerate(((8, 42, 17, 4.6), (52, 48, 22, 5), (104, 39, 15, 4.2), (150, 36, 19, 4.6), (203, 33, 14, 4), (262, 41, 20, 5), (318, 44, 16, 4.2))):   # 버팀뿌리: 굽이치며 땅속으로
        p = lambda r, z, o=0, a=a: X3((r * math.cos(rad(a + o)), z, r * math.sin(rad(a + o))))  # noqa: E731
        limb(g, ("GiantBark", "GiantDark")[i % 2], [p(5, h + 14), p(13, h * .72), p(l * .5, h * .3, 4), p(l * .8, 2.5, 9), p(l * 1.02, -4, 12), p(l * 1.12, -11, 13)], [t * .7, t * 1.1, t * .95, t * .7, t * .5, t * .3], 12, .08, i * 1.7, 4)
        if i % 2 == 0:
            limb(g, "GiantDark", [p(l * .5, h * .28, 4), p(l * .72, 2, -10), p(l * .9, -7, -17)], [t * .5, t * .42, t * .2], 9, .08, i, 3)
    for i, (z0, z1, a) in enumerate(((4, 58, 30), (2, 66, 140), (6, 52, 215), (3, 60, 300))):              # 줄기를 감아 오르는 덧줄기
        pts = []
        for k in range(6):
            z = z0 + (z1 - z0) * k / 5
            j = max(1, next(n for n, (q, _) in enumerate(TRUNK) if q[1] > z))
            (p, r), (q, s) = TRUNK[j - 1], TRUNK[j]
            u = (z - p[1]) / (q[1] - p[1])
            c, rr = V(p).lerp(V(q), u), r + (s - r) * u
            b = rad(a + k * 26)
            pts.append(X3((c.x + rr * .96 * math.cos(b), z, c.z + rr * .96 * math.sin(b))))
        limb(g, ("GiantDark", "GiantBark")[i % 2], pts, [2.6, 2.4, 2.1, 1.8, 1.4, .7], 9, .08, i, 3)
    for i, (pts, t) in enumerate(LIMBS):
        limb(g, "GiantBark", [X3(q) for q in pts], [t, t * .72, t * .4][:len(pts)], 12, .07, i, 5)
    for i, (a, b, c, w, h, d, t) in enumerate(CROWN):
        m = [("GiantA", "GiantB", "GiantC"), ("GiantB", "GiantA", "GiantC"), ("GiantC", "GiantA", "GiantB")][i % 3]
        pad(g, m, X3((a, b, c)), w, d, h, -t, i + 700, 7)
        for k in range(3 + i % 2):                                                                        # 잎 밑에서 늘어진 이끼(잎 속에 박혀 있다)
            q = 2 * PI * k / 4 + i * 1.3
            x, y, z = X3((a + w * .33 * math.cos(q), b - h * .42, c + d * .33 * math.sin(q)))
            strand(g, x, y, z + 1, 14 + (i * 7 + k * 11) % 22, i * 5 + k, 1.3)


# ================================================================ 제단 · 바람 구멍
def pillar(h, seed, lean, broke=False):
    """바람에 깎인 돌기둥(폭 7): 층마다 다르게 패이고 한쪽으로 쓸렸다"""
    def f(g):
        rnd = random.Random(seed)
        C.loft(g, "AltarB", I4, [[V((a * 4.6 * k, b * 4.6 * k, z)) for a, b in ((-1, -.8), (-.8, -1), (.8, -1), (1, -.8), (1, .8), (.8, 1), (-.8, 1), (-1, .8))] for z, k in ((-3, 1), (1.2, 1), (1.8, .92))])
        z, i = 1.5, 0
        n = 16
        rings = []
        while z < h:
            u = z / h
            w = (3.9 - .5 * u if broke else 3.9 - 1.1 * math.sin(u * PI)) + .5 * math.sin(i * 1.9 + seed) * (i % 2)
            ring = []
            for k in range(n):
                a = 2 * PI * (k + .5) / n
                q = 1 / max(abs(math.cos(a)), abs(math.sin(a))) ** .72                                    # 모난 단면
                e = 1 - .16 * max(0, math.cos(a - 1)) * abs(math.sin(z * .5 + seed))                       # 바람받이 쪽이 패였다
                ring.append(V((w * q * e * math.cos(a) + lean * u, w * q * e * math.sin(a), z + .12 * math.sin(k * 2 + i))))
            rings.append(ring)
            z, i = z + rnd.uniform(.9, 2.2), i + 1
        if broke:
            for k, q in enumerate(rings[-1]):
                q.z += (q.x - lean) * .62 + rnd.uniform(-.35, .35)                                        # 비스듬히 부러진 면
        C.loft(g, "AltarA", I4, rings)
        for k in range(3 if h > 20 else 0):                                                                # 가로로 파인 띠
            zz = h * (.24 + .22 * k)
            u = zz / h
            w = 3.9 - 1.1 * math.sin(u * PI)
            C.loft(g, "AltarGroove", AT(lean * u, 0, zz), [[V((a * (w + .34), b * (w + .34), q)) for a, b in ((-1, -.8), (-.8, -1), (.8, -1), (1, -.8), (1, .8), (.8, 1), (-.8, 1), (-1, .8))] for q in (0, .55)])
        if not broke:                                                                                     # 머릿돌
            frag(g, "AltarC", AT(lean, 0, h - .6) @ RZ(.1), 10, 9.6, 3.2, seed, 7)
            Q.moss(g, lean + .4, .3, h + 2.5, 8.4, 7.6, .8, seed)
    return f


def dais(g):
    """제단 바닥(116 x 116): 다듬은 판돌을 한 장씩 깐 세 단. 가운데로 감겨 드는 바람길이 파였다. 윗면 = 1 · 2 · 3"""
    rnd = random.Random(4)
    for lv, (r, ox, oy, m) in enumerate(((58, 0, 0, "AltarB"), (50, -1, -1, "AltarA"), (41, 1, 1, "AltarC"))):
        inner = (49, 40, -1)[lv]
        y, i = -r, 0
        while y < r - .1:
            d = min((8.6, 11, 7.2, 9.8, 12)[i % 5], r - y)
            d = r - y if r - y - d < 4 else d
            x, k = -r, i
            while x < r - .1:
                w = min((13, 9, 16, 11, 7.6, 14)[k % 6], r - x)
                w = r - x if r - x - w < 4 else w
                if not (max(abs(x), abs(x + w)) < inner and max(abs(y), abs(y + d)) < inner):
                    q = (m, m, ("AltarA", "AltarB", "AltarA")[lv])[(i * 3 + k) % 3]
                    frag(g, q, AT(x + w / 2 + ox, y + d / 2 + oy, lv - .8 if lv else -3) @ RZ(rnd.uniform(-.004, .004)), w - .14, d - .14, (4 if not lv else 1.8) + rnd.uniform(-.07, .0), i * 11 + k, 3, .1)
                x, k = x + w, k + 1
            y, i = y + d, i + 1
    for r, w in ((30, 1.5), (20, 1.3), (10, 1.1)):                                                        # 바람길: 한 귀씩 열린 소용돌이
        for a, b, c, d in ((-r, r, -r, -r + w), (r - w, r, -r + w, r), (-r + 7, r - w, r - w, r), (-r, -r + w, -r + w, r - 7)):
            bx(g, "AltarGroove", (a + b) / 2, (c + d) / 2, 2.6, b - a, d - c, .46, 0)
    for x, y, w, d, s in ((-46, 30, 9, 6, 1), (40, 48, 12, 5, 2), (52, -30, 6, 11, 3), (-30, -54, 14, 5, 4), (-55, -12, 5, 9, 5)):
        Q.moss(g, x, y, 1.0 if max(abs(x), abs(y)) > 50 else 2.0, w, d, .5, s)


def rim(g):
    """바람 구멍 둘레 돌(구멍 20 x 20): 쓸려 닳은 돌을 두 겹으로 둘렀다"""
    rows = [(-12.4, -12.6, 9, 6.4, 2.2, .06), (-3.4, -13.4, 8.6, 6.8, 1.5, -.05), (5.6, -12.4, 8.8, 5.4, 2.6, .04), (13, -10.6, 5.6, 9, 1.7, .1), (13.6, -1.2, 6.6, 9.2, 2.4, -.06), (12.6, 8, 5.2, 8.6, 1.5, .05), (10.6, 14, 9.4, 6.2, 2.3, -.08), (1.4, 13.2, 8.6, 5.6, 1.6, .05), (-7.4, 13.8, 8.6, 6.8, 2.7, -.04), (-13.6, 9.4, 5.8, 8, 1.6, .08), (-13, .8, 5.4, 8.4, 2.5, -.05), (-14, -6.4, 6.4, 6, 1.5, .05)]
    for i, (x, y, w, d, h, a) in enumerate(rows):
        frag(g, ("AltarA", "AltarB", "AltarC")[i % 3], AT(x, y, -5) @ RZ(a), w, d, h + 5, i + 20, 7, .22)
        if i % 3 == 0:
            Q.moss(g, x, y, h - .05, w * .7, d * .7, .4, i)
    for i, (x, y, w, h) in enumerate(((-18.6, -14, 4.4, .8), (19.4, 6, 4, .7), (4, -19, 5, .9), (-9, 19.4, 4.6, .8), (18.4, -16, 3.4, .6))):
        frag(g, ("AltarB", "AltarA")[i % 2], AT(x, y, -3) @ RZ(i * .7), w, w * .8, h + 3, i + 40, 6, .3)


# ================================================================ 나루 · 말뚝 · 등
def pile(g, x, y, z0, z1, r=1.1, seed=0, rope=True):
    """물에 박은 통나무 말뚝: 밑은 젖어 검고 머리는 닳았다"""
    limb(g, "MireDark", [(x, y, z0), (x + .1, y, (z0 + z1) / 2), (x, y, z1)], [r * 1.06, r, r * .92], 10, .06, seed, 3, .1, 0, "MirePale")
    if rope:
        lash(g, (x, y, z1 - 1.8), (0, 0, 1), r * .96, 5, .11, "MireRope")


def stake(g):
    """덫 말뚝(높이 9): 끝을 뾰족하게 깎고 천 조각을 맸다"""
    limb(g, "MireDark", [(0, 0, -5), (.12, 0, 2), (.05, .1, 7), (0, .1, 9.2)], [.95, .86, .74, .08], 9, .07, 3, 2, .1)
    lash(g, (.08, .05, 5.4), (0, 0, 1), .78, 4, .1, "MireRope")
    W.sheet(g, "ClothRust", lambda u, v: V((.7 + 1.7 * u, .1 + .3 * math.sin(u * 5 + v), 5.5 - .5 * u - (.7 - .4 * u) * v)), 6, 3, .05)


def pier(g):
    """나루 한 칸(폭 22, 길이 27): 널 · 도리 · 말뚝 · 옆 난간줄. 원점 = 널 윗면"""
    y, i = -13.5, 0
    while y < 13.4:
        w = min((2.5, 2.1, 2.9, 2.3, 2.6)[i % 5], 13.5 - y)
        board(g, Q.WOODS[(i * 3) % 4], AT((.3, -.4, .1, .5)[i % 4], y + w / 2, -.35 - i % 3 * .04) @ RZ((i % 3 - 1) * .008), 21.4 - (i * 5 % 4) * .5, w - .16, .6, i, 2)
        for s in (-1, 1):
            Q.nail(g, s * 9.2, y + w / 2, .0 - i % 3 * .04, .13)
        y, i = y + w, i + 1
    for x in (-9.2, 0, 9.2):
        plank(g, "MireDark", (x, -13.6, -1.3), (x, 13.6, -1.3), 1.0, 1.2, 60 + int(x))
    for y in (-9, 6):
        plank(g, "MireDark", (-11.4, y, -2.5), (11.4, y, -2.5), 1.2, 1.2, 70 + y)
        for s in (-1, 1):
            pile(g, s * 10.9, y, -30, 3.2 + (y > 0) * .7, 1.15, y + s)
            plank(g, "MireDark", (s * 9.6, y, -8.6), (s * 3, y, -3), .7, .7, 80 + y + s, (0, 1, 0))
    for s in (-1, 1):                                                                                     # 말뚝 사이 늘어진 줄
        C.tube(g, "MireRope", I4, W.sag((s * 10.9, -9, 2.2), (s * 10.9, 6, 2.6), 1.0, 9), .13, .13, 6)


def lamp_post(g):
    """길가 초롱 장대: 돌받침 · 깎은 기둥 · 굽은 버팀 · 고리. 초롱은 따로 단다(고리 = 앞 3.8, 높이 12.2)"""
    frag(g, "MireStone", AT(0, 0, -2.4) @ RZ(.1), 3.2, 3.0, 3.1, 3, 6)
    frag(g, "MireStoneDark", AT(.1, 0, .5) @ RZ(-.12), 2.1, 2.1, .7, 5, 5)
    limb(g, "MireDark", [(0, 0, .6), (.05, 0, 7), (0, 0, 13.8)], [.62, .5, .44], 8, .05, 2, 3, .08)
    plank(g, "MireDark", (0, .9, 12.5), (0, -4.7, 12.9), .62, .72, 4)
    limb(g, "MireWood", [(0, -.2, 8.6), (0, -1.2, 10.8), (0, -3.2, 12.5)], [.26, .28, .24], 7, .05, 5, 3)
    lash(g, (0, 0, 12.5), (0, 0, 1), .5, 4, .09, "MireRope")
    lash(g, (0, 0, 8.8), (0, 0, 1), .54, 3, .09, "MireRope")
    W.torus(g, "RustIron", AT(0, -3.8, 12.3) @ RY(PI / 2), .28, .07, 12, 6)
    bx(g, "MireRoofDark", 0, 0, 13.8, 1.7, 1.7, .22, 0)


# ================================================================ 마을 표시
def big_lantern(g):
    """여관 표시: 장대 · 가로대 · 어른 키 두 배 초롱. 원점 = 가로대 높이의 장대 가운데. 초롱은 -x 11(로블록스 +x) 에 매달린다"""
    limb(g, "MireDark", [(0, 0, -60), (.1, 0, -28), (0, 0, 4.4)], [1.5, 1.35, 1.1], 10, .05, 1, 5, .06)
    plank(g, "MireDark", (3, 0, .2), (-15, 0, .6), 1.5, 1.6, 2, (0, 0, 1), 3)
    limb(g, "MireWood", [(-.4, 0, -11), (-3.4, 0, -6), (-9, 0, -.6)], [.6, .66, .5], 9, .05, 3, 4)
    for z in (-10.6, -.4):
        lash(g, (0, 0, z), (0, 0, 1), 1.25, 5, .16, "MireRope")
    lash(g, (-11, 0, .5), (1, 0, 0), .9, 4, .15, "MireRope")
    C.tube(g, "MireRope", I4, [(-11, 0, .2), (-11, 0, -4.4)], .2, .2, 7)
    M = AT(-11, 0, -15.8)
    W.turn(g, "Pane", M, [(.1, .6), (2.5, .6), (2.9, 2.2), (2.95, 5.2), (2.5, 8.2), (.1, 8.3)], 8)
    for k in range(8):                                                                                    # 배부른 살
        a = PI / 4 * k
        limb(g, "MireDark", [M @ V((q * math.cos(a), q * math.sin(a), z)) for q, z in ((2.6, .2), (3.1, 2.2), (3.15, 5.2), (2.7, 8.6))], [.2, .2, .2, .2], 6, 0, k, 2)
    for z, r in ((.2, 2.9), (2.4, 3.18), (4.6, 3.24), (6.8, 3.02), (8.5, 2.9)):
        W.torus(g, "MireDark", M @ AT(0, 0, z), r, .17, 24, 6)
    for i, (r0, r1, z) in enumerate(((6.0, 3.6, 8.5), (4.3, 2.0, 10.0), (2.5, .3, 11.4))):                # 겹지붕
        n = 12
        for k in range(n):
            a = 2 * PI * k / n + i * .2
            b = 2 * PI / n * 1.12
            C.loft(g, ("MireRoof", "MireRoofDark")[(k + i) % 3 == 0], M, [[V((r * math.cos(a + s * b / 2), r * math.sin(a + s * b / 2), zz + e)) for s, e in ((-1, 0), (1, 0), (1, .24), (-1, .24))] for r, zz in ((r0, z - .25 - k % 2 * .1), (r1, z + 1.7))])
    for k in range(9):                                                                                    # 술
        a = 2 * PI * k / 9
        C.tube(g, "ClothRust", M, [(.1 * math.cos(a), .1 * math.sin(a), .5), (.35 * math.cos(a), .35 * math.sin(a), -1.6), (.5 * math.cos(a), .5 * math.sin(a), -3.6)], .14, .07, 5)
    ball(g, "PanBrass", -11, 0, -16.2, .6, .5, 10)


def harpoons(g):
    """대장간 표시: 작살 다섯을 묶어 세운 틀(높이 46)"""
    for s in (-1, 1):
        plank(g, "MireDark", (-3.6, s * 3, 1.0), (3.6, s * 3, 1.0), 1.2, 1.5, s + 3)
        plank(g, "MireDark", (s * 3, -3.8, 2.3), (s * 3, 3.8, 2.3), 1.2, 1.3, s + 7)
        for q in (-1, 1):
            plank(g, "MireWood", (s * 3, q * 3, .2), (s * 1.3, q * 1.3, 11.4), .7, .7, s * 2 + q + 12, (0, 1, 0))
    for i, (rx, ry, h) in enumerate(((0, 0, 46), (.15, .1, 41), (-.14, .15, 43), (.1, -.17, 40), (-.15, -.1, 38))):
        M = AT(0, 0, 14) @ RZ(i * .54) @ RX(rx) @ RY(ry) @ AT(0, 0, -13.4)
        limb(g, ("MirePale", "MireWood")[i % 2], [M @ V(p) for p in ((0, 0, 0), (.06, 0, h * .5), (0, 0, h - 8.4))], [.5, .48, .4], 9, .04, i, 4)
        T = M @ AT(0, 0, h - 9)
        W.turn(g, "LidIron", T, [(.44, 0), (.6, .1), (.58, 1.6), (.36, 2.2), (.3, 3.4)], 10)              # 소켓
        for s in (-1, 1):                                                                                 # 양날 촉과 미늘
            C.loft(g, "LidPale", T, [[V((0, -.24, 2.6)), V((s * .3, 0, 2.6)), V((0, .24, 2.6))], [V((0, -.26, 4)), V((s * 1.5, 0, 3.4)), V((0, .26, 4))], [V((0, -.2, 6)), V((s * .95, 0, 6)), V((0, .2, 6))], [V((0, 0, 9.4))]])
            C.loft(g, "LidIron", T, [[V((s * .3, -.18, 3.6)), V((s * .9, -.1, 3.9)), V((s * .9, .1, 3.9)), V((s * .3, .18, 3.6))], [V((s * 2.1, 0, 1.4))]])
        lash(g, M @ V((0, 0, h - 9.4)), (M.to_3x3() @ V((0, 0, 1))), .5, 5, .09, "MireRope")
    for z, r in ((12.2, 2.5), (14.0, 2.2), (15.8, 2.5)):
        for k in range(3):
            W.torus(g, "MireRope", AT(0, 0, z + k * .42) @ RX(.03 * k), r, .26, 24, 6)


def herbs(tones, seed):
    """거꾸로 매단 약초 다발(길이 14). 원점 = 묶은 끈 위"""
    def f(g):
        rnd = random.Random(seed)
        for k in range(4):
            W.torus(g, "MireRope", AT(0, 0, -.6 - k * .34), .62 + .03 * k, .17, 14, 6)
        C.tube(g, "MireRope", I4, [(0, 0, 1.2), (0, 0, -.4)], .16, .16, 6)
        for i in range(17):
            a, q, l = i * 2.4, .35 + 1.9 * (i / 17) ** .6, rnd.uniform(8.5, 13.6)
            t = V((q * math.cos(a), q * math.sin(a), -l))
            P = C.curve([V((.3 * math.cos(a), .3 * math.sin(a), .5)), V((.4 * math.cos(a), .4 * math.sin(a), -2)), t * .62 + V((0, 0, -.6)), t], 3)
            C.tube(g, "HerbD", I4, P, .12, .05, 4)
            for k in range(3, len(P)):
                for s in (0, 2.1, 4.2):
                    b = a + s + k * .9
                    C.leaf(g, tones[(i + (k > 6)) % len(tones)] if k > 4 else "HerbD", AT(*P[k]) @ RZ(b) @ RY(.75 + .2 * (k % 2)), rnd.uniform(1.0, 1.7), .55, .02, .1, 4)
            if i % 3 == 0:                                                                                # 꽃송이
                for k in range(4):
                    ball(g, tones[0], t.x + .22 * math.cos(k * 1.6), t.y + .22 * math.sin(k * 1.6), t.z - .1 - .28 * k, .3 - .04 * k, .26, 6)
    return f


def herb_beam(g):
    """약초 대(길이 62): 깎은 통나무와 받침 둘"""
    limb(g, "MireDark", [(-31, 0, 0), (-10, 0, .25), (10, 0, .2), (31, 0, 0)], [.62, .74, .74, .6], 10, .05, 2, 5, .05, 0, "MirePale")
    for x in (-28, -9.2, 0, 9.6, 28):
        lash(g, (x, 0, .1), (1, 0, 0), .74, 4, .14, "MireRope")
    for x in (-17, 17):
        lash(g, (x, 0, .15), (1, 0, 0), .8, 6, .16, "MireRope")


def vault_lid(g):
    """금고 표시: 물에 잠겨도 안 열리는 둥근 쇠 뚜껑(반지름 10). 앞 = -y"""
    M = RX(PI / 2)
    W.turn(g, "LidIron", M, [(.1, -.4), (10, -.4), (10.2, 0), (10.1, .9), (9.5, 1.3), (8.7, 1.3), (8.5, .9), (8.0, .9), (7.6, 1.5), (4.4, 1.8), (4.1, 2.4), (2.4, 2.6), (.1, 2.6)], 40)
    W.torus(g, "LidPale", M @ AT(0, 0, 1.2), 8.25, .3, 40, 8)
    for i in range(12):
        a = 2 * PI * i / 12
        W.turn(g, "LidPale", M @ AT(9.15 * math.cos(a), 9.15 * math.sin(a), 1.2), [(.62, 0), (.62, .3), (.42, .62), (.05, .68)], 6)
    for i in range(6):                                                                                    # 방사 버팀 살
        a = 2 * PI * i / 6 + .26
        c, s = math.cos(a), math.sin(a)
        limb(g, "LidPale", [M @ V((q * c, q * s, z)) for q, z in ((3.6, 2.2), (5.6, 1.9), (7.7, 1.4))], [.5, .42, .36], 6, 0, 0, 2)
    W.torus(g, "LidRust", M @ AT(0, 0, 4.2), 3.6, .42, 28, 8)                                             # 손잡이 바퀴
    for i in range(4):
        a = PI / 2 * i + .4
        C.tube(g, "LidRust", M, [(0, 0, 3.9), (3.6 * math.cos(a), 3.6 * math.sin(a), 4.2)], .32, .28, 8)
    W.turn(g, "LidRust", M, [(1.0, 2.4), (1.1, 3.4), (.9, 4.6), (.1, 4.9)], 14)
    for z in (-4.4, 4.4):                                                                                 # 돌쩌귀
        W.turn(g, "LidRust", AT(-10.6, -.4, z - 1.4), [(.05, 0), (.8, 0), (.8, 2.8), (.05, 2.8)], 12)
        bx(g, "LidRust", -8.6, -1.2, z - .9, 4, .8, 1.8, 0)


def scale(g):
    """잡화점 표시: 큰 저울(폭 30, 높이 18). 한쪽엔 짐궤, 한쪽엔 자루"""
    frag(g, "MireStone", AT(0, 0, -1.6), 6.4, 5.2, 2.6, 2, 5)
    lathe(g, "MireWood", 0, 0, .8, [(2.2, 0), (2.2, .5), (1.3, 1.1), (1.0, 2), (.95, 8), (1.15, 8.6), (.95, 9.2), (.85, 14), (1.2, 14.6), (1.2, 15.2), (.6, 15.6)], 14)
    A = AT(0, -1.5, 16.4) @ RY(rad(7))
    for x0, x1, a, b in ((0, 15, 1.0, .42), (0, -15, 1.0, .42)):
        limb(g, "MirePale", [A @ V((x0, 0, 0)), A @ V((x1 * .55, 0, .35)), A @ V((x1, 0, -.1))], [a, a * .74, b], 9, .04, x1, 4)
    W.turn(g, "PanBrass", AT(0, -.4, 16.4) @ RX(PI / 2), [(.1, 0), (1.5, 0), (1.5, 1.9), (1.0, 2.3), (.1, 2.4)], 18)
    C.tube(g, "PanBrass", I4, [(0, -1.5, 17.2), (0, -1.5, 20.2)], .26, .06, 8)
    for s in (-1, 1):
        e = A @ V((s * 14.4, 0, -.2))
        W.torus(g, "LidIron", AT(*e) @ RX(PI / 2), .55, .13, 14, 6)
        c = V((e.x, e.y, e.z - 9))
        for k in range(3):
            a = 2 * PI * k / 3 + .5
            K.chain(g, "LidIron", e + V((0, 0, -.5)), c + V((4.1 * math.cos(a), 4.1 * math.sin(a), .3)), .1, .7, .1)
        W.turn(g, "PanBrass", AT(*c), [(.1, -1.2), (2.6, -.9), (4.2, -.1), (4.6, .5), (4.4, .55), (4.0, .1), (2.5, -.6), (.1, -.85)], 26)
        if s > 0:                                                                                         # 로블록스에선 -x: 짐궤
            for i, x in enumerate((-1.95, -.65, .65, 1.95)):
                for y in (-1.9, 1.9):
                    board(g, Q.WOODS[i], AT(c.x + x, c.y + y, c.z + 1.5) @ RX(PI / 2) @ RZ(PI / 2), 3.8, 1.2, .3, i + 5)
                board(g, Q.WOODS[(i + 1) % 4], AT(c.x + x, c.y, c.z + 3.5) @ RZ(PI / 2), 4.4, 1.22, .3, i + 15)
            for x in (-2.5, 2.5):
                board(g, "MireDark", AT(c.x + x, c.y, c.z + 1.5) @ RY(PI / 2), 3.8, 3.6, .3, 25)
            for z in (.3, 2.8):
                for y in (-2.15, 2.15):
                    board(g, "MireDark", AT(c.x, c.y + y, c.z + z) @ RX(PI / 2), 5.2, .5, .22, 30 + int(z))
        else:
            for x, y, r, h in ((-.9, .2, 1.9, 3.6), (1.5, -.7, 1.5, 2.8), (.6, 1.5, 1.4, 2.6)):
                W.turn(g, "Linen", AT(c.x + x, c.y + y, c.z - .5) @ RY(.05 * x), [(.1, 0), (r * .9, .1), (r, h * .3), (r * .86, h * .62), (r * .34, h * .84), (r * .28, h * .9), (r * .5, h * 1.06), (.1, h * .98)], 14)
                W.torus(g, "MireRope", AT(c.x + x, c.y + y, c.z - .5 + h * .87), r * .32, .12, 12, 6)


def flue(g):
    """물에 잠긴 굴뚝(높이 40, 밑 16 은 물속): 삐뚤게 쌓은 돌, 갓, 이끼"""
    rnd = random.Random(12)
    z, i = -16.0, 0
    while z < 39:
        h = rnd.uniform(2.0, 3.0)
        u = max(0, z / 40)
        w, o = 6.6 - 1.9 * u + rnd.uniform(-.12, .12), 3.2 * u ** 1.6
        for k in range(4):                                                                                # 켜마다 네 장을 돌려 물린다
            M = AT(o, 0, z) @ RZ(PI / 2 * k + (i % 2) * PI + rnd.uniform(-.02, .02))
            frag(g, ("FlueA", "FlueB", "FlueA", "FlueA", "FlueB")[(i * 3 + k) % 5], M @ AT(-w * .19 * (1 if i % 2 else -1), -w * .31, 0), w * .62, w * .38 + rnd.uniform(0, .2), h - .1, i * 4 + k, 4, .24)
        z, i = z + h, i + 1
    for k in range(4):
        frag(g, "FlueB", AT(3.3, 0, z) @ RZ(PI / 2 * k) @ AT(-.8, -1.9, 0), 4.6, 2.0, 1.5, 90 + k, 5)
    for a, zz, q in ((.4, 4.6, 3.5), (2.2, 10, 3.2), (3.9, 2.6, 3.5), (5.3, 15, 2.9)):
        Q.moss(g, q * math.cos(a) * .9, q * math.sin(a) * .9, zz, 3.4, 2.6, .9, int(zz))


def smith_flue(g):
    """대장간 돌 굴뚝(10 x 9, 높이 47)"""
    rnd = random.Random(21)
    z, i = -1.0, 0
    while z < 45:
        h = rnd.uniform(1.9, 2.8)
        k = 1 if z < 31 else .74
        w, d = 10 * k, 9 * k
        x, j = -w / 2, i
        while x < w / 2 - .1:
            q = min((3.4, 2.4, 4.2, 2.8)[j % 4], w / 2 - x)
            q = w / 2 - x if w / 2 - x - q < 1.2 else q
            for s in (-1, 1):
                frag(g, ("FlueA", "FlueB", "FlueA")[(i + j) % 3], AT(x + q / 2, s * (d / 2 - 1.1), z), q - .1, 2.2 + rnd.uniform(0, .25), h - .1, i * 7 + j + s, 4, .2)
            x, j = x + q, j + 1
        for s in (-1, 1):
            for v in (-1, 1):
                frag(g, ("FlueB", "FlueA")[(i + v) % 2], AT(s * (w / 2 - 1.1), v * (d - 4.2) / 4, z), 2.2 + rnd.uniform(0, .25), (d - 4.2) / 2 - .1, h - .1, i * 9 + s + v * 3 + 50, 4, .2)
        z, i = z + h, i + 1
    for s in (-1, 1):
        frag(g, "FlueB", AT(0, s * 2.7, z), 9.2, 2.8, 1.6, 70 + s, 5)
        frag(g, "FlueB", AT(s * 3.3, 0, z), 2.6, 2.7, 1.6, 74 + s, 4)
        frag(g, "FlueB", AT(s * 4.7, 0, 29.6), 1.6, 9.8, 1.6, 78 + s, 5)
        frag(g, "FlueB", AT(0, s * 4.3, 29.6), 8.0, 1.6, 1.6, 82 + s, 5)
    bx(g, "Soot", 0, 0, 44, 4.6, 3.6, .3, 0)


def flag_pole(g):
    """윈드헌터 깃대(높이 30): 가로대에 늘어뜨린 제비꼬리 깃과 풍향 술"""
    frag(g, "MireStone", AT(0, 0, -.6), 3.4, 3.4, 2.0, 4, 6)
    limb(g, "MirePale", [(0, 0, .5), (.12, 0, 15), (0, 0, 30)], [.56, .46, .3], 9, .04, 1, 5, .06)
    plank(g, "MireDark", (-3.4, -.5, 27.6), (3.4, -.5, 27.6), .5, .5, 3)
    lash(g, (0, -.2, 27.6), (0, 0, 1), .5, 5, .1, "MireRope")
    cut = lambda u: 1 - .22 * (1 - abs(2 * u - 1))  # noqa: E731
    W.sheet(g, "ClothGreen", lambda u, v: V(((u - .5) * 5.8 * (1 - .06 * v), -.62 - .55 * math.sin(v * 3.4 + u * 1.2) * v, 27.4 - 14.5 * v * cut(u))), 10, 16, .07)
    for z0, z1 in ((.12, .16), (.7, .74)):                                                                # 가로 띠
        W.sheet(g, "Linen", lambda u, v, a=z0, b=z1: V(((u - .5) * 5.7 * (1 - .06 * (a + (b - a) * v)), -.74 - .55 * math.sin((a + (b - a) * v) * 3.4 + u * 1.2) * (a + (b - a) * v), 27.4 - 14.5 * (a + (b - a) * v) * cut(u))), 10, 2, .05)
    for k in range(3):                                                                                    # 바람결 세 줄
        W.sheet(g, "Linen", lambda u, v, k=k: V(((u - .5) * (3.6 - k * .7), -.76 - .55 * math.sin((.34 + .1 * k) * 3.4 + u * .8) * (.34 + .1 * k), 27.4 - 14.5 * (.34 + .1 * k + .02 * math.sin(u * 7 + k)) - .34 * v)), 10, 1, .05)
    ball(g, "PanBrass", 0, 0, 30.3, .5, .56, 10)
    for s in (-1, 1):
        C.tube(g, "ClothRust", I4, [(s * 3.2, -.5, 27.4), (s * 3.3, -.6, 25.6), (s * 3.1, -.4, 23.8)], .14, .05, 5)


def roof_moss(g):
    """지붕 이끼 한 자락(10 x 5): 너와 결을 따라 흘러내린다"""
    for x, y, w, d, h, s in ((0, .4, 9.4, 3.8, .62, 1), (-2.4, -1.3, 4.4, 2.8, .5, 3), (2.7, -1.6, 3.4, 2.6, .46, 5), (.4, -2.1, 2.0, 1.8, .36, 8), (3.6, 1.2, 3.2, 2.4, .5, 11)):
        Q.moss(g, x, y, -.12, w, d, h, s)


def den_moss(g):
    """바위 턱을 타고 흘러내린 덤불과 이끼(폭 30, 높이 13): 틈이 있는 데와 없는 데가 똑같아 보인다. 원점 = 위 가운데, 앞 = -y"""
    rnd = random.Random(9)
    for i, (x, y, z, w, d, h) in enumerate(((-10.4, .4, 1.6, 9, 5, 3.4), (-3.6, -.2, 2.6, 8.6, 5.6, 3.8), (3.8, .3, 1.9, 9.4, 5.2, 3.2), (11, .5, .8, 8, 4.8, 3), (.4, .8, 4.6, 7, 4.6, 2.6))):   # 턱을 덮은 잎
        pad(g, [("LeafC", "LeafA", "LeafB"), ("LeafA", "LeafC", "LeafB"), ("LeafB", "LeafC", "LeafA")][i % 3], (x, y, z), w, d, h, rnd.uniform(-14, 14), 60 + i, 4)
    for i, (pts, r) in enumerate((([(-13.6, .8, 2), (-8.6, -.7, -1.4), (-9.4, -.5, -6.6), (-6.6, -.7, -14.6)], .62), ([(12.6, .9, 1.6), (9.4, -.8, -2.2), (11.4, -.5, -7.6), (8.2, -.9, -14.6)], .5), ([(-1.6, .6, 2.6), (2.4, -1, -.8), (7.8, -.8, -3.4), (10.4, -.4, -4.4)], .42))):
        limb(g, "TrunkB", pts, [r * .8, r, r * .8, r * .5], 7, .08, i, 5)
    for i in range(46):                                                                                   # 가운데는 땅까지, 가로 갈수록 들쭉날쭉
        x = -14.4 + 28.8 * (i * 17 % 46) / 45
        l = (12.8 - rnd.uniform(0, 3.4) * (i % 3 == 0)) if abs(x) < 7.6 else rnd.uniform(3.2, 11.8)
        y = -1.1 + .55 * (i % 4)
        C.tube(g, ("HangMoss", "LeafC", "LeafA", "HangMoss", "LeafC")[i % 5], I4, C.curve([(x, y + .6, 1.6), (x + rnd.uniform(-.5, .5), y - .4, -l * .34), (x + rnd.uniform(-.8, .8), y, -l * .7), (x + rnd.uniform(-.6, .6), y - .1, -l)], 2), rnd.uniform(.62, 1.05), .16, 5, .36)


def den_roots(g):
    """바위 무더기를 움켜쥔 뿌리(폭 26, 높이 30). 원점 = 벽 면 가운데 땅, 앞 = -y"""
    for i, (pts, r) in enumerate((([(-12, 6, 30), (-9, 1, 25), (-10, -1.2, 14), (-7, -1.4, 5), (-10, -3, -5)], 1.5), ([(-2, 7, 31), (-1, .6, 26), (2, -1.2, 15), (.6, -1.3, 6), (3.4, -3.4, -5)], 1.8), ([(8, 6, 29), (8.6, .6, 24), (6.8, -1.2, 13), (10, -1.4, 4), (9, -2.8, -5)], 1.3),
                                  ([(-9.6, -.9, 17), (-4, -1.3, 14), (1.6, -1.1, 16)], .7), ([(2, -1, 11), (6, -1.3, 8), (8, -1, 9.6)], .6))):
        limb(g, ("TrunkA", "TrunkB")[i % 2], pts, [r * k for k in (.6, 1, .95, .8, .45)][:len(pts)], 10, .08, i * 1.7, 4)


KIT = {t[0]: cypress(i) for i, t in enumerate(F.CYPRESS)}
KIT.update({t[0]: mangrove(i) for i, t in enumerate(F.MANGROVE)})
KIT.update({t[0]: dead(i) for i, t in enumerate(F.DEAD)})
KIT.update({t[0]: broad(i) for i, t in enumerate(F.BROAD)})
KIT.update(Bush_A=bush([(0, 0, 1.5, 4.6, 2.8), (-2.4, 1.3, 1.1, 3.2, 2.2), (2.1, 1.7, 1.0, 3.0, 2.0), (1.2, -1.8, .9, 2.6, 1.9), (-1.4, -1.6, 1.3, 2.4, 2.0)], 21, 9),
           Bush_B=bush([(0, 0, 1.8, 5.0, 3.2), (2.7, -.9, 1.3, 3.4, 2.5), (-2.2, -2.0, 1.3, 3.1, 2.5), (-.6, .4, 3.4, 3.0, 2.0), (-2.4, 1.6, 1.0, 2.8, 2.0), (1.4, 2.2, 1.1, 2.6, 2.0)], 34, 11), Bush_C=fern,
           Reed_A=cattail(13, 6.5, 2.6, 5), Reed_B=cattail(9, 5.0, 2.0, 8),
           Lily_A=lily([((0, 0, 0), 4.2, 10), ((4.4, 0, 2.0), 3.2, 55), ((-3.5, 0, 3.0), 2.8, 130), ((1.0, 0, -4.2), 3.0, 275)], [(1.2, .3)]), Lily_B=lily([((0, 0, 0), 3.6, 200), ((-3.8, 0, -1.4), 2.8, 65), ((2.4, 0, 3.4), 2.4, 5)], [(-3.6, -1.2)]), Log_A=log,
           Giant=giant, Pillar_A=pillar(36, 3, 1.6), Pillar_B=pillar(27, 8, -2.2), Pillar_C=pillar(15, 12, 1.0, True), Dais=dais, Wind_Rim=rim, Stake=stake, Pier=pier, Lamp_Post=lamp_post,
           Big_Lantern=big_lantern, Harpoons=harpoons, Herbs_A=herbs(("HerbP", "HerbG"), 2), Herbs_B=herbs(("HerbY", "HerbG"), 6), Herbs_C=herbs(("HerbG", "HerbD"), 9), Herb_Beam=herb_beam, Vault_Lid=vault_lid, Scale=scale, Flue=flue, Smith_Flue=smith_flue, Flag_Pole=flag_pole, Roof_Moss=roof_moss,
           Den_Moss=den_moss, Den_Roots=den_roots)
PREFIX = {"D%02d" % (i + 1): "Y_" + n for i, n in enumerate(KIT)}


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a[:1] == ["sheet"]:
        Z.KIT, Z.SHEET = KIT, os.environ.get("SHEET", "mire_top.png")
        Z.sheet(a[1:])
    else:
        K.ship(KIT, PREFIX, "Y_", "MireTop", a)
        if not a:
            import json
            p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MireTop.json")
            d = json.load(open(p, encoding="utf-8"))
            d["_skin"] = SKIN
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done")


if __name__ == "__main__":
    main()
