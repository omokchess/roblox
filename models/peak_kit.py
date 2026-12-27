# -*- coding: utf-8 -*-
"""peak_kit.py — 화산 「큰산」을 채우는 큰 물건. (2026-12-27 사용자: "큰 산쪽에 장식도 없고 뭣도 없으니까 너무 심심해. 채워넣어서 좀 꾸며줘")

  blender -b -P models/peak_kit.py              → PeakKit.fbx(9MB 넘으면 _1, _2 …) · PeakKit.json
  blender -b -P models/peak_kit.py -- 이름 …     → 그 틀만 지어 검사(파일은 안 씀)
  blender -b -P models/peak_kit.py -- sheet [이름 …] → models/render/peak_kit.png
그다음 python tools/import_fbx.py models/PeakKit*.fbx → python tools/kalodor_kit.py PeakKit. 놓는 표 = tools/geo_peak.py 의 BIG.
이야기: 거인들이 벼리다 두고 간 무기가 산비탈에 박혀 있다. 무기는 단색 위주, 사람·짐승 모양과 뼈는 두지 않는다.
약속은 kalodor_street.py 와 같다: 앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y), 틀 이름 V_이름. 땅에 박힌 것은 땅속 8 아래까지 내려간다(비탈에서도 안 뜨게)."""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import canyon_kit as Z  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_street as K  # noqa: E402
import kalodor_wares as W  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import ball, bx, lathe  # noqa: E402
from kalodor_relics import RX, RY, RZ, T as AT  # noqa: E402
from kalodor_street import blaze, board, chain, fire_bowl, frag, hang, lash, limb, plank  # noqa: E402

PI, V, I4 = math.pi, Vector, Matrix()
SKIN = {   # 이름: (빛깔, 로블록스 재질) — tools/kalodor_kit.py 가 PeakKit.json 의 _skin 으로 읽는다
    "BladeIron": ((86, 84, 90), "Metal"), "BladeEdge": ((134, 132, 138), "Metal"), "BladeOld": ((78, 66, 62), "CorrodedMetal"), "HiltIron": ((52, 48, 52), "Metal"), "HiltBand": ((112, 84, 50), "Metal"),
    "GripDark": ((66, 44, 36), "Leather"), "ObsidA": ((30, 26, 34), "Glass"), "ObsidB": ((50, 42, 58), "Glass"), "RockA": ((74, 69, 67), "Basalt"), "RockB": ((52, 48, 50), "Basalt"), "RockC": ((98, 93, 91), "Slate"),
    "AshCap": ((150, 144, 134), "Sand"), "HotDeep": ((168, 40, 10), "Neon"), "HotMid": ((255, 84, 24), "Neon"), "HotCore": ((255, 158, 62), "Neon"), "HullA": ((74, 56, 44), "WoodPlanks"), "HullB": ((54, 41, 34), "WoodPlanks"), "HullC": ((98, 76, 58), "Wood"),
}
R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in SKIN.items()})
rad = math.radians


# ================================================================ 부품
def stones(g, r0, r1, n, seed, h=(1.2, 3.4), mats=("RockA", "RockB", "RockC"), low=-3.0):
    """박힌 자리에서 밀려 올라온 돌: 바깥으로 기운 큼직한 덩이"""
    rnd = random.Random(seed * 71 + 5)
    for i in range(n):
        a = 2 * PI * (i + rnd.uniform(-.25, .25)) / n
        r, w, t = rnd.uniform(r0, r1), rnd.uniform(3, 5.4), rnd.uniform(2.6, 4)
        frag(g, mats[i % len(mats)], AT(r * math.cos(a), r * math.sin(a), low) @ RZ(a + PI / 2 + rnd.uniform(-.3, .3)) @ RX(-rnd.uniform(.12, .42)), w, t, rnd.uniform(*h) - low, seed + i, 5, .35)


def blade(g, M, z0, z1, w0, w1, t, m="BladeIron", edge="BladeEdge", nicks=(), n=16, end=None, fuller=True):
    """양날 몸(길이 z, 폭 x): 가운데 피홈, 이 빠진 날. nicks = [(높이, ±1, 깊이)]. end = 부러진 끝의 (왼, 오른) 높이 차"""
    hs = sorted({z0 + (z1 - z0) * i / n for i in range(n + 1)} | {h + d for h, _, q in nicks for d in (-q * .7, 0, q * .5)})
    rows, cut = [], {-1: [], 1: []}
    for z in hs:
        k = (z - z0) / (z1 - z0)
        w, e = w0 + (w1 - w0) * k, {}
        for s in (-1, 1):
            e[s] = w / 2 - sum(q for h, u, q in nicks if u == s and abs(z - h) < .01)
        up = {s: (end[0] if s < 0 else end[1]) * max(0, k - .9) * 10 if end else 0 for s in (-1, 1)}
        f = (t * .28 if fuller else t * .5)
        half = [(-e[-1], 0), (-w * .33, t * .42), (-w * .13, t * .5), (-w * .08, f), (w * .08, f), (w * .13, t * .5), (w * .33, t * .42), (e[1], 0)]
        tilt = lambda x: up[-1] + (up[1] - up[-1]) * (x / w + .5)
        rows.append([V((x, -y, z + tilt(x))) for x, y in half] + [V((x, y, z + tilt(x))) for x, y in half[-2:0:-1]])
        for s in (-1, 1):
            q = e[s]
            cut[s].append([V((s * (q + .06), 0, z + tilt(s * q))), V((s * (q - w * .1), -t * .19, z + tilt(s * q))), V((s * (q - w * .1), t * .19, z + tilt(s * q)))][::s])
    C.loft(g, m, M, rows)
    for s in (-1, 1):
        C.loft(g, edge, M, cut[s])


def wrapped(g, M, z0, z1, r, step=1.5, m="GripDark", band="HiltBand"):
    """가죽 감은 자루(축 z)"""
    lathe_at(g, m, M, [(r * .94, z0), (r * 1.06, (z0 + z1) / 2), (r * .92, z1)], 14)
    n = int((z1 - z0) / step)
    for i in range(n):
        z = z0 + (z1 - z0) * (i + .5) / n
        W.torus(g, m, M @ AT(0, 0, z) @ RX(.1), r * 1.0, r * .13, 14, 6)
    for z in (z0, (z0 + z1) / 2, z1):
        W.torus(g, band, M @ AT(0, 0, z), r * 1.04, r * .2, 16, 6)


def lathe_at(g, m, M, prof, seg=16):
    C.loft(g, m, M, [[V((r * math.cos(2 * PI * k / seg), r * math.sin(2 * PI * k / seg), z)) for k in range(seg)] for r, z in prof])


def slab(g, m, M, w, d, h, b=.3):
    """귀 깎은 상자(밑면 가운데가 원점, 어느 쪽으로든 기울일 수 있다)"""
    x, y = w / 2, d / 2
    ring = [(-x + b, -y), (x - b, -y), (x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b)]
    k = lambda q: [V((a * q, c * q, 0)) for a, c in ring]
    s = 1 - b / max(w, d)
    C.loft(g, m, M, [[p + V((0, 0, z)) for p in k(q)] for z, q in ((0, s), (b * .7, 1), (h - b * .7, 1), (h, s))])


def shard(g, m, M, r, h, seed, n=5, top=.55):
    """흑요석 기둥: 모난 몸, 비스듬히 깨진 끝"""
    rnd = random.Random(seed * 29 + 11)
    c = [(2 * PI * (i + rnd.uniform(-.2, .2)) / n, r * rnd.uniform(.8, 1.15)) for i in range(n)]
    d, rows = rnd.uniform(0, 2 * PI), []
    for z, q in ((0, .92), (h * .3, 1.0), (h * .72, .86)):
        rows.append([V((q * a * math.cos(t), q * a * math.sin(t), z)) for t, a in c])
    rows.append([V((top * a * math.cos(t), top * a * math.sin(t), h - r * .9 * (1 - math.cos(t - d)))) for t, a in c])
    C.loft(g, m, M, rows)


# ================================================================ 산에 박힌 거인의 무기
def sword_a(g):
    """거꾸로 박힌 큰 양손검: 날이 산에 반쯤 묻히고 십자와 자루가 하늘로 섰다"""
    M = RY(rad(7)) @ RX(rad(-5)) @ RZ(rad(8))
    blade(g, M, -9, 36, 6.4, 9.4, 2.0, nicks=((9.4, 1, 1.1), (17.2, -1, .8), (25.6, 1, .7), (29, -1, 1.2)))
    slab(g, "HiltIron", M @ AT(0, 0, 33.6), 8.2, 3.2, 3.0, .7)                                        # 날 밑 쇠
    H = M @ AT(0, 0, 38)
    for s in (-1, 1):                                                                                  # 십자: 끝으로 갈수록 처지고 벌어진다
        rows = []
        for x, w, d, z in ((0, 3.4, 4.0, 0), (4, 2.7, 3.2, 0), (9, 2.2, 2.6, -.5), (12.4, 2.3, 2.7, -1.3), (14.2, 3.4, 3.4, -2), (15.2, 3.0, 3.0, -2.4), (15.5, 1.4, 1.4, -2.5)):
            rows.append([V((s * x, a * d / 2, z + b * w / 2)) for a, b in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))][::-s])
        C.loft(g, "HiltIron", H, rows)
        W.torus(g, "HiltBand", H @ AT(s * 11, 0, -.9) @ RY(PI / 2), 1.5, .28, 14, 6)
    slab(g, "HiltBand", H @ AT(0, 0, -2.3), 5.6, 4.7, 4.6, .8)
    for s in (-1, 1):                                                                                  # 한가운데 불꽃 새김
        blaze(g, "HiltIron", H @ (AT(0, -2.36, -1.5) if s < 0 else AT(0, 2.36, -1.5) @ RZ(PI)) @ RX(PI / 2), 1.5, .2)
    wrapped(g, M, 40.2, 55, 1.35)
    lathe_at(g, "HiltIron", M @ AT(0, 0, 55), [(1.2, 0), (1.9, .5), (2.7, 1.8), (2.8, 3.0), (2.0, 4.2), (1.0, 4.8), (.9, 5.6), (.3, 6)], 8)
    for s in (-1, 1):                                                                                  # 십자 위에 쌓인 재
        slab(g, "AshCap", H @ AT(s * 6.4, 0, 1.0), 6.6, 1.9, .4, .3)
    stones(g, 4.6, 7.4, 8, 1)


def sword_b(g):
    """부러진 외날 칼: 위 토막이 날아간 녹슨 날만 비스듬히 박혔다"""
    M = RY(rad(-19)) @ RX(rad(6)) @ RZ(rad(-14))
    blade(g, M, -10, 30, 8.4, 9.6, 1.7, "BladeOld", "BladeIron", ((7, -1, 1.3), (12.4, 1, .8), (20.4, -1, 1.7)), 14, (4.4, -2.4))
    for z, x in ((15, 1.6), (23, -1.2)):                                                              # 버린 담금질 자국
        slab(g, "BladeIron", M @ AT(x, -.86, z) @ RX(PI / 2) @ RZ(.3), 2.4, 1.2, .16, .3)
    P = AT(11, -5, 0) @ RZ(rad(40)) @ RY(rad(74))                                                     # 떨어져 누운 끝 토막
    blade(g, P, -6, 9, 9.4, 2.2, 1.6, "BladeOld", "BladeIron", ((1, 1, .9),), 8)
    stones(g, 4.8, 7, 7, 2)


def axe(g):
    """박힌 큰 도끼: 초승달 날이 땅을 물고 자루가 비스듬히 섰다"""
    M = RX(rad(-12)) @ RY(rad(33))                                                                    # 자루 = +z, 머리는 땅 쪽. 날 = -x
    limb(g, "HullB", [M @ V((0, 0, z)) for z in (-1, 8, 20, 34, 47)], [1.35, 1.5, 1.4, 1.45, 1.6], 14, .03, .6, 4, .08, cut="HullC")
    H = M @ AT(0, 0, 3)
    n = 8
    rows = []
    for u, h, t, z0 in ((0, 3.6, 2.6, 0), (3.2, 3.4, 2.0, -.2), (6.6, 5.0, 1.3, -.7), (9.8, 8.6, .8, -1.4), (12, 11.4, .36, -1.9), (12.7, 12.0, .06, -2.0)):
        arc = 2.8 * max(0, (u - 3) / 9.7)
        f = [(-(u + arc * (1 - (2 * j / n - 1) ** 2)), z0 + h * (2 * j / n - 1)) for j in range(n + 1)]
        rows.append([V((x, -t, z)) for x, z in f] + [V((x, t, z)) for x, z in f[::-1]])
    C.loft(g, "BladeIron", H, rows)
    C.loft(g, "BladeEdge", H, [[V((-(u + arc * (1 - (2 * j / n - 1) ** 2)), s * t, z0 + h * (2 * j / n - 1))) for s, js in ((-1, range(n + 1)), (1, range(n, -1, -1))) for j in js] for u, h, t, z0, arc in ((11.0, 9.9, .64, -1.65, 2.2), (12.05, 11.3, .42, -1.9, 2.6), (12.8, 11.9, .08, -2.0, 2.85))])
    slab(g, "HiltIron", H @ AT(0, 0, -3.8), 5.4, 5.0, 7.6, .9)                                        # 눈
    C.loft(g, "BladeIron", H, [[V((x, a * d, b * w)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, d, w in ((2, 1.9, 2.6), (6, 1.5, 1.9), (9.4, .5, .6), (10.2, .1, .1))])      # 등 가시
    for z in (-3.2, 3.2):
        W.torus(g, "HiltBand", H @ AT(0, 0, z), 2.3, .5, 16, 6)
    wrapped(g, M, 30, 42, 1.5, 1.4)
    lathe_at(g, "HiltIron", M @ AT(0, 0, 46), [(1.5, 0), (2.0, .4), (2.0, 1.5), (1.2, 2.3), (.2, 2.7)], 10)
    for z in (13, 24):
        W.torus(g, "HiltIron", M @ AT(0, 0, z), 1.5, .3, 14, 6)
    stones(g, 6.4, 9.6, 7, 3, (1.6, 4.6))


def spear(g):
    """하늘을 찌르는 큰 창: 물미가 땅에 박히고 잎꼴 날이 위에 섰다. 바람에 해진 붉은 띠"""
    M = RY(rad(-10)) @ RX(rad(8))
    limb(g, "HullB", [M @ V((.3 * math.sin(z * .1), 0, z)) for z in (-8, 6, 22, 38, 54)], [1.3, 1.25, 1.2, 1.1, 1.0], 12, .025, 1.1, 4, .06)
    lathe_at(g, "HiltIron", M, [(1.7, -1), (1.8, 0), (1.6, 3), (1.3, 5)], 10)
    lathe_at(g, "HiltIron", M, [(1.35, 48), (1.6, 50), (1.5, 54), (.9, 58)], 10)
    rows = []
    for z, w, t in ((55, 1.2, 1.3), (58, 4.2, 1.5), (61, 6.4, 1.4), (65, 6.0, 1.2), (71, 3.6, .9), (76, 1.2, .5), (78, .1, .1)):
        rows.append([M @ V((a * w / 2, b * t / 2, z)) for a, b in ((-1, 0), (-.25, -1), (.25, -1), (1, 0), (.25, 1), (-.25, 1))])
    C.loft(g, "BladeIron", I4, rows)
    for s in (-1, 1):                                                                                  # 멈춤 귀
        C.loft(g, "BladeIron", M, [[V((s * x, a * .4, z + b * w)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::-s] for x, z, w in ((.8, 52, 1.0), (3.4, 53, .8), (4.6, 54.6, .3))])
    for z in (46.4, 47.2, 30, 31):
        W.torus(g, "HiltBand", M @ AT(0, 0, z), 1.25, .26, 14, 6)
    wrapped(g, M, 20, 29, 1.24, 1.3)
    for k, (z, l, w) in enumerate(((45.6, 17, 2.6), (44.6, 11, 2.0))):                                 # 띠
        W.sheet(g, "Fabric", lambda u, v, l=l, w=w, z=z, k=k: M @ V((1.1 + v * l * .8, (u - .5) * w * (1 - .3 * v) + 1.2 * math.sin(v * 5 + k * 2) * v, z - l * .55 * v * v - (.8 if v > .9 and .3 < u < .7 else 0))), 6, 18, .14)
    stones(g, 3, 5, 6, 4, (1, 2.6))


def shield(g):
    """반쯤 묻힌 큰 둥근 방패: 쇠테, 바큇살, 불꽃 박은 배꼽쇠, 찌그러지고 찢긴 한쪽"""
    M = AT(0, 1, 8.4) @ RZ(rad(6)) @ RX(rad(66))                                                      # 앞 = 위쪽 앞(-y, +z)으로 누웠다
    def rim(r, z, seg=36):
        out = []
        for k in range(seg):
            a = 2 * PI * k / seg
            d = abs((a - rad(64) + PI) % (2 * PI) - PI)
            q = r * (1 - (.24 * max(0, 1 - d / .3) if r > 9 else 0))                                       # 도끼에 찢긴 자리
            out.append(V((q * math.cos(a), q * math.sin(a), z)))
        return out
    C.loft(g, "BladeOld", M, [rim(14.6, 0), rim(15, .3), rim(14.8, .9), rim(11, 1.7), rim(6, 2.6), rim(2, 2.9)])
    for r, z, t in ((14.5, .8, .72), (9.4, 2.0, .34)):
        pts = rim(r, z, 40)
        C.tube(g, "HiltBand" if r < 12 else "HiltIron", M, pts + pts[:1], t, t, 7)
    for i in range(8):
        a = 2 * PI * i / 8 + .3
        q = 10.6 if abs((a - rad(64) + PI) % (2 * PI) - PI) < .3 else 13.6
        C.loft(g, "HiltIron", M, [[V((r * math.cos(a) - s * w * math.sin(a), r * math.sin(a) + s * w * math.cos(a), z + h)) for s, h in ((-1, -.3), (1, -.3), (1, .42), (-1, .42))] for r, w, z in ((3.4, .9, 2.8), (9, .62, 2.1), (q, .8, 1.15))])
        ball(g, "HiltBand", *(M @ V((11.6 * math.cos(a), 11.6 * math.sin(a), 2.05))), .46, seg=8) if q > 12 else None
    lathe_at(g, "HiltIron", M, [(5.0, 2.4), (5.0, 3.1), (4.2, 3.5), (3.6, 4.6), (2.4, 5.6), (1.0, 6.0)], 22)
    blaze(g, "HiltBand", M @ AT(0, -6.2, 2.5) @ AT(0, 0, .1), 1.6, .3)
    slab(g, "AshCap", AT(-1, -3.6, -1) @ RZ(.1), 24, 9, 1.7, .9)
    stones(g, 11, 15, 6, 5, (1.4, 3.4))


# ================================================================ 거인의 일감
def blade_work(g):
    """벼리다 만 거인의 칼: 돌 받침 셋에 뉘었다. 끝 삼분의 일이 아직 달아 있다. 길이 84(x)"""
    for i, x in enumerate((-27, 2, 27)):
        frag(g, ("RockC", "RockA", "RockC")[i], AT(x, 0, -1.5), 9, 15, 5.6, 20 + i, 6, .25)
        for s in (-1, 1):
            frag(g, "RockB", AT(x, s * 6.4, 3.6), 7, 3.2, 3.4, 30 + i * 2 + s, 4, .3)
    M = AT(0, 0, 5.4) @ RY(PI / 2)                                                                     # 몸 축 z → +x, 폭 x → -z … 눕혀서 납작하게
    F = M @ RZ(PI / 2)
    blade(g, F, -26, 12, 9.6, 9.2, 2.4, "BladeIron", "BladeEdge", (), 10)
    for z0, z1, w0, w1, m in ((11.6, 22, 9.24, 9.0, "HotDeep"), (21.6, 31, 9.02, 8.2, "HotMid"), (30.6, 43, 8.22, .6, "HotMid")):
        blade(g, F, z0, z1, w0, w1, 2.44, m, "HotCore" if z0 > 20 else "HotMid", (), 5)
    C.loft(g, "HiltIron", F, [[V((a * w / 2, b * t / 2, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, t in ((-40, 2.0, 1.6), (-39, 2.6, 1.9), (-27, 3.6, 2.1), (-25.4, 5.6, 2.2))])   # 슴베
    for z in (-37, -32):
        W.torus(g, "HiltIron", F @ AT(0, 0, z), 2.0, .4, 14, 6)
    for i, (x, y, r) in enumerate(((34, 8.6, .4), (38, -8, .9), (24, 10, .2))):                        # 떨어진 쇠똥
        frag(g, "RockB", AT(x, y, -.6) @ RZ(r), 4, 3, 1.9, 50 + i, 5, .4)
    g["LampPt"].box(30, 0, 12, .4, .4, .4)


def mold(g):
    """칼 거푸집: 큰 돌판에 판 칼 모양 골에 쇳물이 차 있다. 길이 66(x), 폭 22"""
    half = [(29.5, 0), (24, -3.6), (-12, -4.2), (-12, -8.6), (-15.4, -8.6), (-15.4, -1.9), (-27, -1.9), (-27, -3), (-29.6, -3), (-29.6, 0)]
    K.tier(g, "RockC", 0, 0, -2, 65, 21, [(0, 0), (.6, .4), (.6, 4), (0, 4.4)])
    for s in (-1, 1):                                                                                  # 골을 사이에 둔 두 짝
        p = [(-33, 0), (-33, -11), (33, -11), (33, 0)] + half
        ring = [V((x, y * s, 0)) for x, y in p][::s]
        C.loft(g, "RockA", AT(0, 0, 0), [[q + V((0, 0, z)) for q in ring] for z in (2.2, 5.2)])
    bx(g, "HotMid", 0, 0, 2.3, 60, 17.4, 1.9, .05)
    for x, y, w, d, r in ((14, .6, 12, 1.3, .1), (-4, -1.2, 9, 1.1, -.12), (-20, 0, 7, .9, .05), (24, -.4, 5, 1, .2)):                        # 식어 가는 껍질
        bx(g, "HotCore", x, y, 4.0, w, d, .34, .05, rz=r)
    for x, y, w, d, r in ((4, 2.4, 7, 1.6, .2), (-10, 1.6, 5, 2.2, -.3), (19, 1.8, 5, 1.2, .1), (-22, -.4, 4, 1.3, .4)):
        bx(g, "RockB", x, y, 4.0, w, d, .5, .1, rz=r)
    for x in (-24, -4, 18):                                                                            # 두 짝을 물린 쇠 꺾쇠
        for s in (-1, 1):
            bx(g, "HiltIron", x, s * 9, 5.1, 2.4, 4.2, .7, .12)
            bx(g, "HiltIron", x, s * 11.4, .4, 2.4, .8, 5.3, .12)
            ball(g, "HiltBand", x, s * 8, 5.9, .46, seg=8)
    frag(g, "RockC", AT(35, 0, -1) @ RZ(.1), 7, 9, 5.4, 61, 5, .25)                                      # 쇳물 붓는 물목
    bx(g, "HotMid", 34, 0, 4.1, 8, 3, .6, .05)
    for x, y in ((12, 0), (-16, 0)):
        g["LampPt"].box(x, y, 9, .4, .4, .4)


def gantry(g):
    """쇳물 도가니 걸이: 돌 발 위의 굵은 쇠 다리 넷, 가로보, 사슬에 매단 도가니(주둥이는 -x 쪽 거푸집으로). 높이 38"""
    for s in (-1, 1):
        for e in (-1, 1):
            frag(g, "RockC", AT(s * 15, e * 10, -3), 7, 7, 6.2, 70 + s + e * 2, 5, .25)
            plank(g, "HiltIron", (s * 15, e * 10, 2.6), (s * 13.4, e * 1.6, 33), 2.0, 2.2, 74 + s + e, (1, 0, 0), 0)
            for k in (.28, .62):
                p = V((s * 15, e * 10, 2.6)).lerp(V((s * 13.4, e * 1.6, 33)), k)
                bx(g, "HiltBand", p.x, p.y, p.z - .6, 2.7, 2.9, 1.2, .2)
        plank(g, "HiltIron", (s * 14.7, -8.4, 9), (s * 14.7, 8.4, 9), 1.2, 1.4, 80 + s, (0, 0, 1), 0)
        plank(g, "HiltIron", (s * 14.1, -4.6, 22), (s * 14.1, 4.6, 22), 1.1, 1.3, 82 + s, (0, 0, 1), 0)
    plank(g, "HiltIron", (-19, 0, 34.4), (19, 0, 34.4), 3.4, 3.2, 84, (0, 0, 1), 0)
    for x in (-18.4, -13.4, 13.4, 18.4, -2.6, 2.6):
        bx(g, "HiltBand", x, 0, 32.5, 1.1, 4.1, 3.9, .16)
    for y in (-1.2, 1.2):
        W.torus(g, "HiltIron", AT(0, y, 31.6) @ RX(PI / 2), 1.9, .5, 18, 7)
    for e in (-1, 1):
        chain(g, "HiltIron", (0, e * 1.2, 30.2), (0, e * 6.3, 20.6), .1, 2.0, .3)
    T = AT(0, 0, 9.4) @ RY(rad(-9))                                                                    # 도가니가 거푸집 쪽으로 조금 기울었다
    lathe_at(g, "BladeOld", T, [(3.4, 0), (5.4, .5), (6.7, 3), (7.2, 7), (7.3, 11), (7.9, 11.4), (7.9, 12.4), (6.5, 12.5), (6.3, 11), (6.0, 10.4)], 26)
    lathe_at(g, "HotMid", T, [(6.2, 10), (6.4, 11.3), (5.2, 11.42)], 22)
    for a in (.4, 2.2, 4.1):
        C.lump(g, "RockB", T @ AT(3.4 * math.cos(a), 3.4 * math.sin(a), 11.3), 1.5, 1.1, .4, int(a * 5))
    for z, r in ((3.4, 7.0), (8.4, 7.45)):
        W.torus(g, "HiltIron", T @ AT(0, 0, z), r, .42, 26, 7)
    for e in (-1, 1):
        slab(g, "HiltIron", T @ AT(0, e * 7.6, 5.6), 2.6, 1.0, 6.0, .3)
        W.torus(g, "HiltIron", T @ AT(0, e * 7.9, 11.2) @ RY(PI / 2), 1.3, .4, 14, 6)
        rows = [[V((-x, e * w, z)), V((-x, e * (w + .7), z)), V((-x, e * (w + .7), z + 1.6)), V((-x, e * w, z + 1.6))][::e] for x, w, z in ((6.6, 2.2, 10.6), (9.6, 1.3, 11.2), (11, 1.0, 11.4))]
        C.loft(g, "BladeOld", T, rows[::-1])
    C.loft(g, "BladeOld", T, [[V((-x, a * (w + .6), z + b)) for a, b in ((-1, -.6), (1, -.6), (1, .2), (-1, .2))] for x, w, z in ((11, 1.0, 11.2), (6.4, 2.2, 10.5))])
    C.loft(g, "HotMid", T, [[V((-x, a * w, z + b)) for a, b in ((-1, 0), (1, 0), (1, .5), (-1, .5))] for x, w, z in ((10.8, .95, 11.4), (5.6, 2.1, 10.9))])
    g["LampPt"].box(0, 0, 25, .4, .4, .4)


def furnace(g):
    """쇳물 굽는 노: 켜켜이 쌓은 돌 몸이 위로 좁아지고 앞 아궁이가 달아 있다. 높이 40, 밑 26×24"""
    rnd, z, i = random.Random(5), -3.0, 0
    bx(g, "RockB", 0, 0, -3, 15.6, 15.6, 24, .4)
    bx(g, "RockB", 0, 0, 20, 12.6, 11.6, 19.4, .3)
    side = lambda q: 26 - .62 * max(0, q) if q < 14 else 17.4 - .16 * (q - 14)
    while z < 37:
        h = rnd.uniform(3.2, 4.4)
        w = side(z)
        for f in range(4):
            u, n = -w / 2 + (1.6 if (f + i) % 2 else 0), 0
            while u < w / 2 - 1:
                l = min(rnd.uniform(4.4, 7.4), w / 2 - u)
                c = u + l / 2
                mouth = f == 0 and abs(c) < 5.6 and z < 11
                if l > 1.4 and not mouth:
                    frag(g, ("RockC", "RockA", "RockC", "RockB")[(i * 3 + n + f) % 4], RZ(f * PI / 2) @ AT(c, -w / 2 + 2 + rnd.uniform(-.3, .3), z), l - .16, 4.6, h - .12, i * 40 + f * 9 + n, 3, .16)
                u += l
                n += 1
        z, i = z + h, i + 1
    for s in (-1, 1):                                                                                  # 아궁이 옆돌과 이맛돌
        frag(g, "RockC", AT(s * 6.6, -12.4, -2), 3.4, 5.4, 11.4, 91 + s, 4, .2)
    frag(g, "RockC", AT(0, -12.3, 9), 17.4, 6, 4.4, 93, 6, .25)
    bx(g, "Soot", 0, -9.4, -1, 10.4, 3, 10.4, .1)
    bx(g, "HotDeep", 0, -11.2, .8, 9.6, 1.6, 8.0, .1)
    for x, w, h in ((-2.8, 2.6, 4.6), (.4, 3.0, 6.6), (3.3, 2.0, 3.8)):
        bx(g, "HotCore" if h > 5 else "HotMid", x, -12.1, 1, w, .9, h, .1)
    C.coals(g, 0, -13.2, 1.0, 4.4, 9, "HotMid", "Soot")
    frag(g, "RockC", AT(0, -15.4, -2.4), 14, 6, 3.6, 95, 5, .22)
    blaze(g, "HiltBand", AT(0, -15.42, 9.8) @ RX(PI / 2), 1.5, .3)
    for q in (17.2, 26, 34):                                                                             # 쇠띠
        w = side(q) + 1.3
        for f in range(4):
            M = RZ(f * PI / 2)
            slab(g, "HiltIron", M @ AT(0, -w / 2, q), w + .7, .8, 1.5, .12)
            for x in (-w * .3, 0, w * .3):
                p = M @ V((x, -w / 2 - .5, q + .75))
                ball(g, "HiltBand", *p, .42, seg=6)
    K.tier(g, "RockC", 0, 0, 37, 14.6, 14.6, [(0, 0), (1.2, 1), (1.2, 2.4), (.2, 3)])
    bx(g, "HotDeep", 0, 0, 39.6, 9, 9, .7, .05)
    g["Vent"].box(0, 0, 42, .4, .4, .4)
    g["LampPt"].box(0, -17, 6, .4, .4, .4)


# ================================================================ 산의 돌
def obsid_a(g):
    """높은 흑요석 무리(높이 27)"""
    for i, (x, y, r, h, rx, ry, m) in enumerate(((0, 0, 4.4, 34, 3, -4, "ObsidA"), (5.4, 1.4, 3.4, 26, 4, 14, "ObsidB"), (-5, 2, 3.6, 23, 2, -17, "ObsidA"), (1.4, -5, 3.0, 19, 20, 4, "ObsidB"),
                                                      (-4.4, -4.4, 2.4, 14, 22, -18, "ObsidA"), (7.4, -4.2, 2.4, 13, 20, 24, "ObsidA"), (1.8, 5.8, 2.8, 17, -22, 6, "ObsidB"))):
        shard(g, m, AT(x, y, -7) @ RY(rad(ry)) @ RX(rad(rx)), r, h, i + 1, 5 + i % 2)
    stones(g, 7.6, 10, 6, 6, (.8, 2.6), ("RockB", "RockA"))


def obsid_b(g):
    """낮고 넓은 흑요석 무리(높이 12)"""
    for i, (x, y, r, h, rx, ry, m) in enumerate(((-5, 0, 3.4, 18, 6, -10, "ObsidA"), (2, 1, 3.8, 15, -4, 8, "ObsidB"), (8, -1, 3.0, 13, 8, 20, "ObsidA"), (-1.6, -4.6, 2.6, 10, 24, -4, "ObsidB"), (-10.4, -1.6, 2.6, 11, 8, -26, "ObsidB"), (5.4, -5, 2.2, 9, 26, 14, "ObsidA"))):
        shard(g, m, AT(x, y, -5) @ RY(rad(ry)) @ RX(rad(rx)), r, h, i + 21, 5 + i % 2)
    stones(g, 9, 12, 6, 7, (.6, 2), ("RockA", "RockB"))


def obsid_c(g):
    """한 방향으로 누운 흑요석 칼바위(높이 38): 산비탈 실루엣용"""
    for i, (x, y, r, h, ry, m) in enumerate(((0, 0, 5.6, 50, 24, "ObsidA"), (-7, 1.6, 4.4, 36, 28, "ObsidB"), (7.4, -1, 4.2, 30, 20, "ObsidA"), (2, -5.4, 3.4, 22, 32, "ObsidB"), (-11.4, -2, 3.0, 20, 34, "ObsidA"))):
        shard(g, m, AT(x, y, -9) @ RY(rad(ry)) @ RX(rad(4 - i * 2)), r, h, i + 41, 5, .3)
    stones(g, 8.4, 13, 7, 8, (1, 3.4), ("RockB", "RockA"))


# ================================================================ 길가
def shrine(g):
    """오르는 이가 불씨를 얻어 가던 작은 사당: 돌단, 옆돌 둘, 맞배 지붕돌, 청동 불그릇. 폭 11, 높이 15"""
    K.tier(g, "RockC", 0, 0, -3, 12, 10, [(0, 0), (.5, .3), (.5, 3.8), (0, 4.2)], ((-1, -1, 4, .5), (1, 1, 4, .4)))
    K.tier(g, "RockA", 0, .4, 1.1, 10, 8.4, [(0, 0), (.3, .2), (.3, 1.0), (0, 1.3)])
    for s in (-1, 1):
        frag(g, "RockC", AT(s * 4, .8, 2.3), 2.0, 5.6, 7.8, 101 + s, 3, .16)
        bx(g, "HiltBand", s * 4, -2.1, 3.0, 1.0, .3, 6.2, .08)
    frag(g, "RockA", AT(0, 3.4, 2.3), 8, 1.6, 7.8, 103, 3, .14)
    slab(g, "RockC", AT(0, .4, 10), 11.2, 8, 1.2, .2)
    for s in (-1, 1):                                                                                  # 지붕돌 두 짝
        slab(g, "RockA", AT(s * 2.9, .4, 12.35) @ RY(s * rad(27)), 6.8, 8.8, .9, .16)
    C.loft(g, "RockC", I4, [[V((-5, y, 11.1)), V((5, y, 11.1)), V((0, y, 13.6))] for y in (-3.2, 4)])
    slab(g, "HiltBand", AT(0, .4, 14.1), 1.0, 9.2, .7, .14)
    blaze(g, "HiltBand", AT(0, -3.24, 11.3) @ RX(PI / 2), .95, .2)
    blaze(g, "HiltBand", AT(0, 2.56, 5.6) @ RX(PI / 2), 1.5, .2)
    lathe(g, "RockC", 0, -.6, 2.3, [(1.5, 0), (1.5, .3), (.9, .6), (.8, 1.5), (1.4, 1.9), (1.4, 2.2)], 12)
    fire_bowl(g, 0, -.6, 4.4, 1.7, 1.3, "HotMid", 14, 5, 1.0, "HiltBand")
    for x in (-5, 5):                                                                                  # 앞에 놓고 간 기름 단지
        lathe(g, "Terracotta", x * .82, -4.1, 1.1, [(.3, 0), (.62, .4), (.66, .9), (.36, 1.4), (.44, 1.6)], 12)
    g["LampPt"].box(0, -1.6, 7, .4, .4, .4)


def gate(g):
    """산문: 거친 돌기둥 둘에 큰 이맛돌 둘, 쇠사슬과 붉은 기. 속 폭 22, 속 높이 21(길 위에 선다)"""
    for s in (-1, 1):
        z = -4
        for i, (w, d, h, o) in enumerate(((10, 11, 9, 0), (8.6, 9.4, 7.4, .3), (7.8, 8.8, 6.6, -.3), (7.2, 8.0, 6.4, .2))):
            frag(g, ("RockC", "RockA", "RockC", "RockA")[i], AT(s * (15.6 + o * .6), o, z) @ RZ(s * .03 * (i - 1)), w, d, h, 110 + i * 2 + s, 6, .2)
            z += h - .1
        slab(g, "HiltIron", AT(s * 15.6, 0, 11.4), 9.0, 9.8, 1.3, .2)
        for x in (-2.6, 0, 2.6):
            ball(g, "HiltBand", s * 15.6 + x, -5.0, 12.05, .5, seg=8)
        hang(g, s * 15.6, -4.9, 21.4, 4.4, 9.2, "Fabric", "HiltBand")
        W.torus(g, "HiltIron", AT(s * 11.6, -3.9, 20.2) @ RY(PI / 2), 1.2, .34, 14, 6)
    frag(g, "RockC", AT(-7.6, .2, 25) @ RY(rad(.8)), 24, 9, 6.4, 121, 7, .22)
    frag(g, "RockA", AT(11.8, -.3, 25.1) @ RY(rad(-1)), 14.6, 8.4, 6, 122, 6, .22)
    frag(g, "RockA", AT(1.6, .2, 31), 20, 7.4, 4.2, 123, 7, .28)
    slab(g, "HiltIron", AT(4.3, 0, 24.6), 2.2, 9.8, 7.2, .3)                                            # 두 돌을 묶은 쇠띠
    blaze(g, "HiltBand", AT(-6, -4.36, 26.2) @ RX(PI / 2), 2.2, .5)
    chain(g, "HiltIron", (-11.6, -3.9, 19.2), (11.6, -3.9, 19.2), -.01 + 3.2, 1.5, .24)
    for x, w in ((-10, 7), (6, 9)):
        slab(g, "AshCap", AT(x * .6, .2, 35.1 if x > 0 else 31.3), w, 5.6, .5, .4)


def rail(g):
    """벼랑 난간: 돌 발에 박은 쇠말뚝 셋과 처진 사슬 두 줄. 길이 16(x), 높이 5"""
    for i, x in enumerate((-7.6, 0, 7.6)):
        frag(g, ("RockC", "RockA", "RockC")[i], AT(x, 0, -2.4), 2.6, 2.6, 3.3, 130 + i, 4, .25)
        slab(g, "HiltIron", AT(x, 0, .6) @ RY(rad((2, -3, 1)[i])), .8, .8, 4.0, .12)
        lathe(g, "HiltIron", x, 0, 4.5, [(.5, 0), (.72, .25), (.6, .6), (.1, 1.0)], 8)
        for z in (2.2, 4.0):
            W.torus(g, "HiltBand", AT(x, 0, z), .62, .14, 12, 5)
    for a in (-7.6, 0):
        for z, d in ((4.0, .9), (2.2, .8)):
            chain(g, "HiltIron", (a + .5, 0, z), (a + 7.1, 0, z), d, .85, .12)


def wreck(g):
    """검은 모래에 올라앉아 허리가 부러진 배: 뱃머리 쪽 반만 남았다. 길이 46(뱃머리 = +x), 왼쪽(-y)으로 기울었다"""
    M = AT(0, 0, .6) @ RX(rad(-17)) @ RY(rad(-4))
    st = [(-22, 7.6, 0), (-14, 8.2, 0), (-5, 8.2, .1), (4, 7.6, .4), (12, 6.0, 1.2), (18, 3.8, 2.6), (22, 1.5, 4.6), (24.4, .35, 7)]     # (x, 반폭, 밑 높이)
    top = lambda x: 11 + max(0, x - 4) ** 1.4 * .075
    def hull(x, w, b, u):                                                                              # u 0 = 용골 1 = 뱃전
        a = u * PI / 2
        return (w * math.sin(a) ** .7, b + (top(x) - b) * (1 - math.cos(a)) ** .85 if u else b)
    ends = {-1: (0, 0, 1, 0, 2, 1, 0, 1, 2), 1: (0, 0, 0, 1, 0, 1, 1, 0, 1)}                            # 판자마다 부러진 자리(몇 번째 칸부터 남았나)
    for s in (-1, 1):
        for k in range(9):
            rows = []
            for j, (x, w, b) in enumerate(st):
                if j < ends[s][k]:
                    continue
                if j == ends[s][k]:
                    x -= (k * 37 % 5) * .7
                p, q = hull(x, w, b, k / 9), hull(x, w, b, (k + 1.12) / 9)
                rows.append([M @ V(c) for c in ((x, s * p[0], p[1]), (x, s * q[0], q[1]), (x, s * (q[0] - .45), q[1] + .12), (x, s * (p[0] - .45), p[1] + .4))][::s])
            C.loft(g, ("HullA", "HullB", "HullA", "HullA", "HullB")[(k + (s > 0)) % 5], I4, rows)
        limb(g, "HullC", [M @ V((x, s * (w + .1), top(x) + .3)) for x, w, _ in st[1:]], [.62] * (len(st) - 1), 8, .02, .4, 3, .05)          # 뱃전 난간
        for x, w, b in st[1:6]:                                                                          # 안쪽 갈비목
            C.tube(g, "HullC", M, C.curve([(x + 1, s * hull(x, w - .7, b + .5, u)[0], hull(x, w - .7, b + .5, u)[1]) for u in (.05, .35, .65, .97)], 4), .42, .34, 6)
    limb(g, "HullB", [M @ V((x, 0, b - .6)) for x, _, b in [(-26, 0, .3)] + st] + [M @ V((26.4, 0, 14.6)), M @ V((25.6, 0, 19)), M @ V((22.8, 0, 21))], [.9] * 9 + [.8, .7, .5], 9, .03, .2, 3, .04)     # 용골 → 말린 뱃머리
    for x in (-12, -3, 6, 13):                                                                           # 갑판 들보와 남은 널
        w = 7.4 if x < 8 else 5.2
        plank(g, "HullC", M @ V((x, -w, 8.6)), M @ V((x, w, 8.6)), .9, .9, x + 90, M.to_3x3() @ V((0, 0, 1)))
    for i, (x0, x1, y) in enumerate(((-13, 14, -4.6), (-4, 15, -2.9), (-13.4, 7, -1.2), (2, 16.6, .5), (-6, 14, 2.2), (4, 13.4, 3.9))):
        plank(g, ("HullA", "HullC")[i % 2], M @ V((x0, y, 9.3)), M @ V((x1, y, 9.3)), 1.5, .4, i + 140, M.to_3x3() @ V((0, 0, 1)), 2)
    mast = [M @ V((-1, .4, 1)), M @ V((-1.4, .2, 12)), M @ V((-2.4, -.4, 21)), M @ V((-3.4, -.8, 26))]
    limb(g, "HullC", mast, [1.0, .95, .85, .8], 12, .03, .7, 4, .05, 2.2)                               # 부러진 돛대와 걸린 돛
    P, Q = M @ V((-2, -11, 19)), M @ V((-2.4, 9.6, 21.6))
    limb(g, "HullB", [P, P.lerp(Q, .5), Q], [.42, .55, .4], 8, .02, .2, 3)
    lash(g, P.lerp(Q, .52), (Q - P).normalized(), 1.0, 5, .18, "Straw")
    W.sheet(g, "Linen", lambda u, v: P.lerp(Q, .06 + u * .6) + V((1.5 * math.sin(v * 2.6) + .3 * math.sin(u * 14), .3 * math.sin(v * 7), -(11 - 4 * abs(math.sin(u * 7.3))) * v - .4)), 18, 10, .12)
    C.loft(g, "HiltBand", M, [[V((x, a * w, z + b * h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, z, w, h in ((21, 3.4, 1.0, 1.2), (26, 2.6, .9, 1.0), (30.4, 1.9, .8, .9), (31, 1.8, .4, .4))])          # 들이받는 청동 부리
    for z in (-1, 0, 1):
        slab(g, "HiltBand", M @ AT(29.4, 0, 1.2 + z * .8), 3, 2.3, .34, .08)
    slab(g, "AshCap", AT(-2, -4.6, -2.4) @ RZ(.06), 48, 13, 3.4, 1.6)                                     # 배를 문 모래
    for i, (x, y, l, r) in enumerate(((-28, 4, 9, .4), (-30, -5, 7, -.7), (-20, -12, 8, .15))):           # 떨어져 나온 판자
        board(g, "HullB", AT(x, y, .5) @ RZ(r) @ RX(.12), l, 1.5, .45, 150 + i)


def spout(g):
    """용암 물목: 벼랑 끝에 놓인 닳은 돌 홈. 폭 16, 앞(-y)으로 9 내민다"""
    frag(g, "RockA", AT(0, -2, -3.4), 15, 16, 3.6, 160, 5, .2)
    for s in (-1, 1):
        for i, (y, h) in enumerate(((3.4, 4.4), (-2, 5.2), (-7.2, 3.6))):
            frag(g, ("RockC", "RockA", "RockC")[i], AT(s * 6.4, y, -1) @ RZ(s * .05 * (i - 1)), 3.6, 5.6, h, 162 + i + s * 5, 4, .24)
        slab(g, "HiltIron", AT(s * 6.4, -7.4, .6), 4.1, 1.2, 1.4, .16)
    bx(g, "HotMid", 0, -2.4, .1, 9.6, 14.4, 1.3, .1)
    bx(g, "HotCore", -.6, -2.6, 1.3, 3.4, 13, .24, .05)


KIT = dict(Sword_A=sword_a, Sword_B=sword_b, Axe=axe, Spear=spear, Shield=shield, Blade_Work=blade_work, Mold=mold, Gantry=gantry, Furnace=furnace, Obsid_A=obsid_a, Obsid_B=obsid_b, Obsid_C=obsid_c,
           Shrine=shrine, Gate=gate, Rail=rail, Wreck=wreck, Spout=spout)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a[:1] == ["sheet"]:
        Z.KIT, Z.SHEET = KIT, os.environ.get("SHEET", "peak_kit.png")
        Z.sheet(a[1:])
        return
    K.ship(KIT, PREFIX, "V_", "PeakKit", a)
    if not a:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PeakKit.json")
        d = json.load(open(p, encoding="utf-8"))
        d["_skin"] = SKIN
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done")


if __name__ == "__main__":
    main()
