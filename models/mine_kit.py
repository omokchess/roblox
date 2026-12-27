# -*- coding: utf-8 -*-
"""mine_kit.py — 광산(회사/광산_설계.md)의 블렌더 틀 첫 묶음: 승강기 탑 · 산 겉 문틀 · 1F 마을 · 2F 정산층. (2026-12-27)

  blender -b -P models/mine_kit.py · -- sheet [이름 …] · -- 이름 …      쓰는 법과 약속은 peak_kit.py 와 같다(앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y), 틀 이름 V_이름)
놓는 표 = tools/mine_skin.py · mine_town.py. 묵은 나무 · 녹슨 쇠 · 누런 돌 · 호박 등. 사람·짐승 모양과 뼈는 없다. 쓰는 물건처럼 보이는데 안 움직이는 것은 두지 않는다."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import peak_kit as K0  # noqa: E402
from lift_kit import hoop  # noqa: E402
from peak_kit import AT, C, K, PI, R, RX, RY, RZ, V, W, Z, bx, frag, lathe_at, plank, slab  # noqa: E402

SKIN = {
    "MWood": ((114, 92, 66), "Wood"), "MWoodD": ((84, 67, 49), "Wood"), "MWoodL": ((142, 116, 82), "Wood"), "MPlank": ((108, 88, 63), "WoodPlanks"), "MIron": ((66, 67, 70), "Metal"), "MSteel": ((158, 156, 150), "Metal"), "MIronD": ((46, 47, 51), "Metal"),
    "MRust": ((116, 76, 57), "CorrodedMetal"), "MBrass": ((158, 126, 74), "Metal"), "MStone": ((138, 128, 103), "Sandstone"), "MStoneD": ((104, 97, 80), "Sandstone"), "MStoneL": ((190, 183, 163), "Limestone"),
    "MAmber": ((255, 190, 104), "Neon"), "MGlass": ((226, 176, 104), "Glass"), "MCloth": ((134, 80, 58), "Fabric"), "MLeather": ((108, 76, 52), "Leather"), "MOre": ((104, 190, 170), "SmoothPlastic"), "MGold": ((224, 180, 88), "SmoothPlastic"), "MBlack": ((26, 24, 24), "Slate"),
}
R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in SKIN.items()})
WD = ("MWood", "MWoodL", "MWoodD", "MWood")


def rivets(g, M, pts, r=.22, m="MBrass"):
    """못대가리 줄: M 의 -y 쪽 면에 박는다"""
    for x, z in pts:
        lathe_at(g, m, M @ AT(x, 0, z) @ RX(PI / 2), [(r, 0), (r * .85, r * .55), (r * .25, r * .8)], 8)


def lantern(g, M, s=1.0):
    """네모 등: 쇠 뚜껑과 살 넷, 속에 호박빛. 원점 = 고리 꼭대기"""
    A = lambda x, y, z: M @ AT(x * s, y * s, z * s)
    W.torus(g, "MIronD", A(0, 0, -.35) @ RX(PI / 2), .3 * s, .07 * s, 12, 6)
    slab(g, "MIronD", A(0, 0, -.95), .5 * s, .5 * s, .4 * s, .06 * s)
    C.loft(g, "MIron", M, [[V((x * q * s, y * q * s, z * s)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((.95, -1.7), (.95, -1.55), (.3, -.95))])
    slab(g, "MAmber", A(0, 0, -3.35), 1.1 * s, 1.1 * s, 1.6 * s, .1 * s)
    for x in (-1, 1):
        for y in (-1, 1):
            slab(g, "MIronD", A(x * .75, y * .75, -3.6), .2 * s, .2 * s, 2.0 * s, .04 * s)
    for z in (-3.75, -2.75):
        for t in (-1, 1):
            slab(g, "MIronD", A(0, t * .77, z), 1.6 * s, .16 * s, .18 * s, .03 * s)
            slab(g, "MIronD", A(t * .77, 0, z), .16 * s, 1.6 * s, .18 * s, .03 * s)
    slab(g, "MIron", A(0, 0, -4.0), 1.9 * s, 1.9 * s, .3 * s, .08 * s)


# ================================================================ 승강기
def rail(g):
    """승강기 탑 한 마디(높이 34, 원점 = 가운데 바닥): 네 귀의 쇠기둥이 칸을 이끈다. 문 쪽(+x = 로블록스 -x)은 비운다"""
    w = 15.4
    for x in (-1, 1):
        for y in (-1, 1):
            slab(g, "MIron", AT(x * w, y * w, 0), 1.0, 1.7, 34, .1)                                     # H 형 기둥: 날개 둘에 배 하나
            slab(g, "MIronD", AT(x * w, y * (w + .75), 0), 1.7, .3, 34, .06)
            slab(g, "MIronD", AT(x * w, y * (w - .75), 0), 1.7, .3, 34, .06)
            for z in (.2, 17.2):
                slab(g, "MRust", AT(x * w, y * w, z), 2.1, 2.2, 1.5, .12)
                rivets(g, AT(x * w, y * w - 1.1, z), [(-.6, .4), (.6, .4), (-.6, 1.1), (.6, 1.1)], .14)
    for z in (.5, 17.5):
        slab(g, "MIron", AT(-w, 0, z), .9, 29, 1.0, .1)                                                # 가로대: 문 없는 세 쪽만
        for y in (-1, 1):
            slab(g, "MIron", AT(0, y * w, z), 29, .9, 1.0, .1)
    for i, (z0, z1) in enumerate(((1.4, 17.4), (18.4, 34))):                                           # 엇살 하나씩, 마디마다 엇갈려
        s = 1 if i else -1
        plank(g, "MRust", (-w, -s * 14.4, z0), (-w, s * 14.4, z1), .5, .7, 3 + i, (1, 0, 0), 0)
        for y in (-1, 1):
            plank(g, "MRust", (-s * y * 14.4, y * w, z0), (s * y * 14.4, y * w, z1), .5, .7, 7 + i, (0, 1, 0), 0)


def wheel(g):
    """도르래 바퀴(원점 = 축 가운데, 축 = y): 줄 홈이 파인 테와 살 열. StopLiftView 가 돌린다"""
    M = RX(PI / 2)
    hoop(g, "MRust", M @ AT(0, 0, -1.3), [(6.5, 0), (8.5, 0), (8.5, .5), (7.8, 1.0), (7.8, 1.6), (8.5, 2.1), (8.5, 2.6), (6.5, 2.6)], 44)
    hoop(g, "MIronD", M @ AT(0, 0, -1.45), [(6.3, 0), (7.0, 0), (7.0, 2.9), (6.3, 2.9)], 44)
    lathe_at(g, "MIronD", M @ AT(0, 0, -1.9), [(.4, 0), (1.9, 0), (1.9, .5), (1.6, .8), (1.6, 3.0), (1.9, 3.3), (1.9, 3.8), (.4, 3.8)], 20)
    lathe_at(g, "MBrass", M @ AT(0, 0, -2.6), [(.3, 0), (.75, .15), (.75, 5.05), (.3, 5.2)], 14)
    for i in range(10):
        Q = RY(2 * PI * i / 10)
        C.loft(g, "MRust", Q, [[V((x * q, y * p, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, p, z in ((.62, .95, 1.4), (.4, .6, 4), (.55, .8, 6.6))])
        for s in (-1, 1):
            lathe_at(g, "MBrass", Q @ AT(0, s * 1.4, 6.75) @ RX(-s * PI / 2), [(.24, 0), (.2, .16), (.06, .22)], 8)


def head(g):
    """승강기 탑 머리(원점 = 탑 꼭대기 가운데, 월드 y 552): 축받이 보 둘이 바퀴 자리(x 8 과 32, z 10)를 물고, 비스듬한 받침대(구상도)가 8F 지붕 모서리(x 78, y -66, z -28)로 간다"""
    for y in (-3.4, 3.4):
        plank(g, "MIron", (-17, y, 1.4), (42, y, 1.4), 2.2, 2.4, 11 + int(y), (0, 0, 1), 0)
        for x in (8, 32):                                                                             # 축받이: 삼각 다리 둘과 볼
            for d in (-1, 1):
                plank(g, "MIron", (x + d * 6.5, y, 2.4), (x + d * .9, y, 9.6), 1.2, 1.3, 13 + x + d, (0, 1, 0), 0)
            slab(g, "MIronD", AT(x, y, 8.4), 3.2, 1.7, 3.2, .3)
            lathe_at(g, "MBrass", AT(x, y + (1.1 if y > 0 else -1.1), 10) @ RX(-PI / 2 if y > 0 else PI / 2), [(1.0, 0), (.85, .4), (.2, .55)], 12)
    for x in (-15.4, 0, 15.4, 24, 40):
        slab(g, "MIron", AT(x, 0, .1), 1.5, 31.6 if abs(x) < 16 else 10, 1.3, .15)
    for y in (-15.4, 15.4):
        slab(g, "MIron", AT(0, y, 0), 32.6, 1.7, 1.5, .15)
        plank(g, "MIron", (15.4, y, 1), (30, y * .22, 1.6), 1.1, 1.2, 21 + int(y), (0, 0, 1), 0)
    for a, b, t in (((39, -3.4, 1), (76, -64, -29), 3.0), ((39, 3.4, 1), (82, -64, -29), 3.0), ((15.4, -15.4, 0), (76, -70, -29), 2.4)):      # 받침대 셋: 산머리에 박힌다
        plank(g, "MIron", a, b, t, t, 31 + int(b[0]), (0, 0, 1), 0)
        for k in (.12, .5, .86):
            p, u = V(a).lerp(V(b), k), (V(b) - V(a)).normalized()
            plank(g, "MRust", p - u * .8, p + u * .8, t + .7, t + .7, 1, (0, 0, 1), 0)
    for k in (.3, .55, .8):                                                                           # 두 받침대를 잇는 발판
        p, q = V((39, -3.4, 1)).lerp(V((76, -64, -29)), k), V((39, 3.4, 1)).lerp(V((82, -64, -29)), k)
        plank(g, "MRust", p, q, .9, 1.0, 41 + int(k * 10), (0, 0, 1), 0)
    frag(g, "MStoneD", AT(79, -67, -33), 13, 12, 7.5, 51, 5, .3)                                      # 받침대를 무는 돌
    plank(g, "MIronD", (32, 0, 18.1), (77, -66, -26), .55, .55, 5, (0, 0, 1), 0)
    plank(g, "MIronD", (8, 0, 18.0), (32, 0, 18.0), .55, .55, 6, (0, 0, 1), 0)                         # 두 바퀴 위를 건너는 줄


def cage(g):
    """승강기 칸(원점 = 바닥 가운데, 윗면 z 0): 28×28, 높이 19. 문은 +x(로블록스 -x) 가운데 16. 쇠살은 성기게: 타는 동안 밖이 보인다"""
    w, H = 13.3, 18
    for i in range(12):
        bx(g, ("MPlank", "MWood", "MPlank", "MWoodD")[i * 3 % 4], -12.1 + 2.2 * i, 0, -.6, 2.12, 26.4, .6, .05)
    for s in (-1, 1):
        slab(g, "MIron", AT(s * w, 0, -1.4), .9, 27.6, 1.5, .1)
        slab(g, "MIron", AT(0, s * w, -1.4), 27.6, .9, 1.46, .1)
        slab(g, "MIron", AT(s * 5, 0, -1.4), 1.2, 26, .78, .08)
        for y in (-1, 1):
            slab(g, "MIron", AT(s * w, y * w, -1.6), 1.3, 1.3, H + 2.4, .18)
            for z in (0, 6, 12, H - .4):
                slab(g, "MRust", AT(s * w, y * w, z), 1.7, 1.7, .8, .12)
            for z in (5.2, 11.2):                                                                      # 탑 기둥을 타는 굴림쇠
                lathe_at(g, "MIronD", AT(s * (w + .1), y * (w + .9), z) @ RY(PI / 2) @ AT(0, 0, -.5), [(.2, 0), (.7, 0), (.7, 1), (.2, 1)], 12)
        slab(g, "MIron", AT(s * w, 0, H - .2), .9, 27.6, 1.0, .1)
        slab(g, "MIron", AT(0, s * w, H - .2), 27.6, .9, .96, .1)
    walls = [(RZ(0), 0), (RZ(PI), 0), (RZ(-PI / 2), 0), (RZ(PI / 2), 1)]                                # 뒤·앞·왼·문 쪽
    for M, gate in walls:
        spans = ((-w, -8.6), (8.6, w)) if gate else ((-w, w),)
        for a, b in spans:
            n = max(1, round((b - a) / 3.3))
            for i in range(1, n):
                slab(g, "MIronD", M @ AT(a + (b - a) * i / n, -w, 0), .28, .28, H, .05)
            for z in (3.2, 8.4, 13.6):
                slab(g, "MIronD", M @ AT((a + b) / 2, -w, z), b - a, .36, .34, .05)
            slab(g, "MIron", M @ AT((a + b) / 2, -w - .1, .1), b - a, .3, 2.6, .06)                     # 발치 쇠판
            rivets(g, M @ AT((a + b) / 2, -w - .25, .1), [((i + .5) / max(1, round((b - a) / 2.4)) * (b - a) - (b - a) / 2, z) for i in range(max(1, round((b - a) / 2.4))) for z in (.4, 2.2)], .15)
        if gate:
            for x in (-8.4, 8.4):
                slab(g, "MIron", M @ AT(x, -w, 0), .8, .9, H, .1)
            slab(g, "MIron", M @ AT(0, -w, 11.6), 17.4, .8, .9, .1)
    for s in (-1, 1):                                                                                  # 지붕: 엇갈린 보와 줄을 무는 멍에
        plank(g, "MIron", (-w, s * w, H + .3), (0, 0, H + 1.6), .9, 1.0, 61 + s, (0, 0, 1), 0)
        plank(g, "MIron", (w, s * w, H + .3), (0, 0, H + 1.6), .9, 1.0, 64 + s, (0, 0, 1), 0)
    slab(g, "MRust", AT(0, 0, H + .9), 4.2, 4.2, 1.5, .3)
    W.torus(g, "MIronD", AT(0, 0, H + 3.3) @ RX(PI / 2), 1.2, .32, 16, 8)
    lantern(g, AT(0, 0, H + .9), 1.15)


def stage(g):
    """승강장 버팀대 한 짝(원점 = 산 벽 · 널마루 밑, 앞 -y 로 34 내민다): 구상도의 비스듬한 받침대"""
    slab(g, "MWood", AT(0, -17, -2.6), 2.2, 36, 2.4, .2)
    plank(g, "MWood", (0, .5, -29), (0, -28, -2.6), 2.4, 2.6, 71, (1, 0, 0), 1)
    plank(g, "MWoodD", (0, .5, -13), (0, -13, -2.8), 1.5, 1.6, 72, (1, 0, 0), 1)
    slab(g, "MIron", AT(0, .4, -31), 3.8, 1.2, 6, .2)
    for y, z in ((-28, -3.4), (-13, -3.4), (-2, -3.4)):
        slab(g, "MRust", AT(0, y, z), 2.9, 2.2, 3.4, .15)
        for s in (-1, 1):
            rivets(g, AT(s * 1.45, y, z) @ RZ(s * PI / 2), [(-.6, .8), (.6, .8), (-.6, 2.5), (.6, 2.5)], .16)


def weight(k):
    """추: 산을 거꾸로 든 네모 뿔대에 고리. 크기 셋"""
    s = (1.0, 1.7, 2.6)[k]

    def f(g):
        P = lambda q, z: [V((x * q * s, y * q * s, z * s)) for x, y in ((-1, -.92), (-.92, -1), (.92, -1), (1, -.92), (1, .92), (.92, 1), (-.92, 1), (-1, .92))]
        C.loft(g, "MIronD", AT(0, 0, 0), [P(1.0, 0), P(1.12, .12), P(1.12, .5), P(1.0, .62)])
        C.loft(g, "MIron", AT(0, 0, 0), [P(1.0, .62), P(.66, 2.5), P(.6, 2.6)])
        C.loft(g, "MBrass", AT(0, 0, 0), [P(.72, 2.24), P(.76, 2.3), P(.74, 2.5), P(.7, 2.56)])
        slab(g, "MIronD", AT(0, 0, 2.55 * s), .7 * s, .7 * s, .5 * s, .1 * s)
        W.torus(g, "MIronD", AT(0, 0, 3.45 * s) @ RX(PI / 2), .5 * s, .15 * s, 16, 8)
        for i in range(k + 1):                                                                         # 무게를 새긴 금
            slab(g, "MBrass", AT((i - k / 2) * .4 * s, -.93 * s, 1.0 * s) @ RX(-.178), .14 * s, .12 * s, .8 * s, .02 * s)
    return f


def counter(g):
    """승강기 평형추: 쇠판을 켜켜이 쌓은 틀(원점 = 가운데 바닥, 높이 20). 칸과 거꾸로 오르내린다"""
    for s in (-1, 1):
        slab(g, "MIron", AT(0, s * 7.2, 0), 1.9, .8, 20, .12)
    for z in (0, 18.8):
        slab(g, "MIron", AT(0, 0, z), 2.2, 15.4, 1.2, .15)
    for i in range(11):
        slab(g, ("MRust", "MIronD", "MRust", "MIron")[i * 3 % 4], AT((.06, -.05, 0)[i % 3], 0, 1.3 + 1.36 * i), 2.7, 13.2 - .3 * (i % 2), 1.26, .14)
    for y in (-3.4, 3.4):
        slab(g, "MIronD", AT(0, y, 16.3), .6, .6, 2.6, .08)
    W.torus(g, "MIronD", AT(0, 0, 20.9) @ RY(PI / 2), .9, .26, 16, 8)


def rack(g):
    """추 걸이(길이 26, 높이 15, 원점 = 벽 밑 가운데, 앞 -y): 들보에 쇠갈고리 여섯. 추는 따로 건다"""
    for x in (-12.4, 0, 12.4):
        slab(g, "MWood", AT(x, -1.2, 0), 1.7, 1.8, 14.6, .16)
        slab(g, "MIron", AT(x, -1.3, 0), 2.1, 2.1, 1.2, .12)
        plank(g, "MWoodD", (x, -1.4, 8.6), (x, -6.6, 13), .9, 1.0, 81 + int(x), (1, 0, 0), 1)
        slab(g, "MWood", AT(x, -4.0, 13), 1.4, 7.6, 1.3, .12)
    slab(g, "MWoodL", AT(0, -6.8, 12.8), 27.4, 1.5, 1.7, .16)
    slab(g, "MIron", AT(0, -6.8, 14.5), 27.6, 1.7, .3, .08)
    for i in range(6):
        x = -10.4 + 4.16 * i
        slab(g, "MIronD", AT(x, -6.8, 12.3), .8, 1.7, .6, .08)
        C.tube(g, "MIronD", AT(x, -6.8, 0), [(0, 0, 12.4), (0, 0, 11.4), (0, -.5, 10.9), (0, 0, 10.4), (0, .5, 10.7)], .16, .1, 8)


# ================================================================ 산 겉
def frame(w, h, big=False):
    """문틀(원점 = 문턱 가운데, 산 겉면 y 0). 안 폭 w, 안 높이 h. 두 기둥 · 겹들보 · 받침 까치발 · 등 둘"""
    t = 3.0 if big else 1.8

    def f(g):
        for s in (-1, 1):
            x = s * (w / 2 + t / 2 - .3)
            slab(g, "MStoneD", AT(s * (w / 2 + t / 2), -t * .4, -.6), t * 1.9, t * 1.7, t * .9 + .6, .3)                 # 주춧돌
            slab(g, "MWood", AT(x, -t * .35, t * .8), t, t * 1.1, h - t * .5, .16)
            slab(g, "MWoodD", AT(s * (w / 2 + t * 1.35), -t * .2, t * .8), t * .7, t * .8, h + t * .5, .14)
            for z in (h * .22, h * .72):
                slab(g, "MIron", AT(s * (w / 2 + t * .85), -t * .38, z), t * 1.95, t * 1.25, t * .42, .08)
                rivets(g, AT(s * (w / 2 + t * .85), -t * 1.0, z), [(q * t * .7, t * .21) for q in (-1, 0, 1)], .16 * t / 1.8)
            plank(g, "MWood", (x - s * .1, -t * .4, h - t * 1.9), (s * (w / 2 - t * 1.6), -t * .4, h - .1), t * .6, t * .66, 91 + s, (0, 1, 0), 1)
            slab(g, "MWoodD", AT(s * (w / 2 + t * .9), -t * 1.5, h + t * 1.55), t * .5, t * 2.6, t * .5, .1)                       # 등 걸이 팔
            plank(g, "MWoodD", (s * (w / 2 + t * .9), -t * .5, h + t * .2), (s * (w / 2 + t * .9), -t * 2.2, h + t * 1.6), t * .3, t * .34, 95 + s, (1, 0, 0), 1)
            lantern(g, AT(s * (w / 2 + t * .9), -t * 2.4, h + t * 1.6), t * .42)
        slab(g, "MWoodL", AT(0, -t * .4, h), w + t * 3.6, t * 1.25, t * .95, .18)
        slab(g, "MWood", AT(0, -t * .3, h + t * .98), w + t * 2.9, t * 1.05, t * .7, .16)
        for x in (-w * .3, w * .3):
            slab(g, "MIron", AT(x, -t * .42, h - .06), t * .5, t * 1.4, t * 1.8, .08)
            rivets(g, AT(x, -t * 1.12, h), [(0, t * .4), (0, t * 1.35)], .18 * t / 1.8)
        slab(g, "MStone", AT(0, -t * .5, -.62), w + .4, t * 1.6, .7, .12)
        if big:                                                                                    # 정문: 들보 위에 덧댄 지붕널과 한가운데 매단 큰 추
            for i in range(9):
                slab(g, WD[i * 3 % 4], AT(-w * .62 + w * 1.24 * i / 8, -t * 1.1, h + t * 1.75 + .08 * (i % 2)) @ RX(.3), w * .155, t * 3.4, .4, .06)
            plank(g, "MWoodD", (-w * .7, -t * 2.5, h + t * 1.25), (w * .7, -t * 2.5, h + t * 1.25), 1.0, 1.1, 99, (0, 0, 1), 1)
            for s in (-1, 1):
                plank(g, "MWoodD", (s * w * .62, -t * .5, h + t * .3), (s * w * .62, -t * 2.5, h + t * 1.3), .9, 1.0, 101 + s, (1, 0, 0), 1)
    return f


def window(w, h, n):
    """창틀(원점 = 창턱 가운데, 산 겉면 y 0): 돌 문설주, 나무 창살 n 칸, 유리"""
    def f(g):
        for s in (-1, 1):
            slab(g, "MStone", AT(s * (w / 2 + .7), -.3, -1.0), 1.8, 2.2, h + 2.2, .2)
        slab(g, "MStone", AT(0, -.6, -1.3), w + 4.4, 3.0, 1.5, .2)
        slab(g, "MStoneD", AT(0, -.4, h), w + 3.8, 2.4, 1.6, .2)
        slab(g, "MGlass", AT(0, .9, 0), w, .16, h, .02)
        for i in range(n + 1):
            slab(g, "MWoodD", AT(-w / 2 + w * i / n, .7, 0), .7 if i in (0, n) else .5, .8, h, .06)
        for z in (0, h * .62, h - .6):
            slab(g, "MWoodD", AT(0, .7, z), w, .74, .55, .06)
    return f


# ================================================================ 1F 마을
def daylamp(g):
    """낮등(원점 = 천장에 닿는 고리, 등 몸은 z -34 ~ -20): 네모난 큰 등 하나가 마을의 해. 쇠사슬 넷"""
    r, z0, z1 = 10, -34, -21
    slab(g, "MIronD", AT(0, 0, -1.6), 6, 6, 1.6, .3)
    for x in (-1, 1):
        for y in (-1, 1):
            plank(g, "MIronD", (x * 1.8, y * 1.8, -1.2), (x * r * .92, y * r * .92, z1 + .6), .5, .5, 111 + x + y * 3, (0, 0, 1), 0)
            slab(g, "MIron", AT(x * r, y * r, z0 - .8), 1.5, 1.5, z1 - z0 + 2.4, .2)
            slab(g, "MBrass", AT(x * r, y * r, z0 - 2.0), 2.1, 2.1, 1.4, .3)
    for z in (z0 - .6, z1 + .2):
        for s in (-1, 1):
            slab(g, "MIron", AT(s * r, 0, z), 1.2, 2 * r, 1.4, .15)
            slab(g, "MIron", AT(0, s * r, z), 2 * r, 1.2, 1.36, .15)
    slab(g, "MIron", AT(0, 0, z1 + 1.0), 2 * r + 2.6, 2 * r + 2.6, .9, .2)
    slab(g, "MIron", AT(0, 0, z1 + 1.9), 2 * r - 3, 2 * r - 3, 1.0, .3)
    slab(g, "MAmber", AT(0, 0, z0 + .8), 2 * r - 2.4, 2 * r - 2.4, z1 - z0 - .8, .3)
    for M in (RZ(0), RZ(PI / 2), RZ(PI), RZ(-PI / 2)):
        for x in (-5, 0, 5):
            slab(g, "MIronD", M @ AT(x, -r, z0), .5, .5, z1 - z0, .06)
        slab(g, "MIronD", M @ AT(0, -r, (z0 + z1) / 2), 2 * r, .5, .5, .06)
    for i in range(5):
        slab(g, "MIronD", AT(-8 + 4 * i, 0, z0 - .5), .5, 2 * r, .5, .06)


def lamp_post(g):
    """마을 등 기둥(높이 12)"""
    slab(g, "MStoneD", AT(0, 0, -.6), 2.6, 2.6, 1.6, .25)
    slab(g, "MWood", AT(0, 0, .8), .9, .9, 11.2, .12)
    slab(g, "MIron", AT(0, 0, .8), 1.3, 1.3, .8, .1)
    slab(g, "MWood", AT(0, -1.3, 11), .7, 4.2, .7, .1)
    plank(g, "MWoodD", (0, -.3, 8.6), (0, -2.4, 11.1), .4, .45, 121, (1, 0, 0), 1)
    lantern(g, AT(0, -2.8, 11), .8)


def lamp_wall(g):
    """벽등(원점 = 벽, 등 위 팔 높이): 까치발 하나와 네모 등"""
    slab(g, "MIron", AT(0, -.2, -1.6), 1.1, .4, 2.6, .08)
    slab(g, "MWoodD", AT(0, -1.5, 0), .6, 3.0, .6, .08)
    plank(g, "MIronD", (0, -.3, -1.4), (0, -2.0, .05), .3, .3, 124, (1, 0, 0), 0)
    lantern(g, AT(0, -2.5, 0), .75)


def lamp_hang(g):
    """방 안에 매다는 등(원점 = 천장): 쇠막대 하나에 네모 등"""
    slab(g, "MIronD", AT(0, 0, -.3), .9, .9, .3, .08)
    slab(g, "MIronD", AT(0, 0, -2.2), .16, .16, 2.0, .03)
    lantern(g, AT(0, 0, -2.0), .72)


def pick(g):
    """표지 · 광부 조합: 엇갈린 큰 곡괭이 둘(높이 13)"""
    slab(g, "MStoneD", AT(0, 0, -.6), 9, 4, 1.8, .3)
    for s in (-1, 1):
        M = AT(-s * 3.5, s * .5, 1.0) @ RY(s * .62)
        lathe_at(g, "MWoodL", M, [(.5, -.4), (.42, 5), (.5, 11.6), (.4, 12.4)], 12)
        slab(g, "MIron", M @ AT(0, 0, 10.6), 1.7, 1.5, 1.7, .2)
        for t in (-1, 1):
            C.loft(g, "MSteel", M @ AT(0, 0, 11.4), [[V((t * x, y * q, z + p * q)) for y, p in ((-.55, -.6), (.55, -.6), (.55, .6), (-.55, .6))][::t] for x, z, q in ((.6, 0, 1.1), (2.6, -.15, .95), (4.4, -.8, .7), (5.9, -1.9, .3), (6.3, -2.3, .08))])
    slab(g, "MBrass", AT(0, 0, 4.9), 1.7, 2.5, 2.0, .3)


def kettle(g):
    """표지 · 여관: 큰 주전자(높이 11)"""
    slab(g, "MStoneD", AT(0, 0, -.6), 7, 7, 1.4, .3)
    lathe_at(g, "MRust", AT(0, 0, .8), [(2.6, 0), (3.6, .5), (4.0, 2.0), (3.8, 3.6), (2.9, 5.0), (1.9, 5.6)], 24)
    lathe_at(g, "MIronD", AT(0, 0, 6.3), [(2.2, 0), (2.2, .4), (1.2, 1.0), (.4, 1.1), (.4, 1.5), (.7, 1.8), (.5, 2.3), (.1, 2.4)], 20)
    C.tube(g, "MRust", AT(0, 0, 0), [(3.2, 0, 3.2), (4.8, 0, 3.8), (5.6, 0, 5.4), (6.8, 0, 6.6)], .95, .5, 12)
    C.tube(g, "MIronD", AT(0, 0, 0), [(-2.6, 0, 6.0), (-3.0, 0, 9.0), (-1.2, 0, 10.8), (1.2, 0, 10.8), (3.0, 0, 9.0), (2.6, 0, 6.0)], .32, .32, 10)
    W.torus(g, "MBrass", AT(0, 0, 2.6), 4.02, .16, 24, 6)


def anvil(g):
    """표지 · 대장간: 큰 모루(높이 9). 허리에서 머리까지 한 덩어리로 이어진다"""
    slab(g, "MWoodD", AT(0, 0, -.6), 7.6, 5.6, 2.4, .3)
    B = lambda x0, x1, y, z: [V((x0, -y, z)), V((x1, -y, z)), V((x1, y, z)), V((x0, y, z))]
    C.loft(g, "MIronD", AT(0, 0, 0), [B(-3.4, 3.4, 2.4, 1.8), B(-3.4, 3.4, 2.4, 2.6), B(-1.9, 1.9, 1.4, 3.8), B(-1.7, 1.7, 1.3, 4.8), B(-3.4, 3.0, 1.9, 6.2), B(-3.6, 3.2, 2.0, 6.6), B(-3.6, 3.2, 2.0, 8.2)])
    C.loft(g, "MIron", AT(3.1, 0, 7.4) @ RY(PI / 2), [[V((a * q, b * q, z)) for a, b in ((-.8, -1.7), (.7, -1.7), (.95, 0), (.7, 1.7), (-.8, 1.7), (-.8, 0))] for q, z in ((1, 0), (.85, 1.6), (.55, 3.2), (.1, 4.6))])
    slab(g, "MIron", AT(-.2, 0, 8.2), 6.7, 3.9, .3, .08)


def flask(g):
    """표지 · 약방: 큰 유리병(높이 12)"""
    slab(g, "MStoneD", AT(0, 0, -.6), 6.4, 6.4, 1.4, .3)
    lathe_at(g, "MGlass", AT(0, 0, .8), [(2.4, 0), (3.6, .8), (3.9, 2.6), (3.2, 4.6), (1.6, 6.2), (1.1, 7.2), (1.1, 8.6), (1.5, 8.8), (1.5, 9.2)], 24)
    lathe_at(g, "MOre", AT(0, 0, 1.0), [(2.2, 0), (3.35, .8), (3.6, 2.3), (3.3, 3.4)], 20)
    lathe_at(g, "MWoodL", AT(0, 0, 9.6), [(.95, 0), (1.05, 1.3), (.9, 1.6)], 14)
    W.torus(g, "MLeather", AT(0, 0, 7.9), 1.2, .22, 16, 6)


def vault(g):
    """표지 · 금고: 네모 금고 문(12×12, 원점 = 벽 밑 가운데)"""
    slab(g, "MIron", AT(0, -.4, 0), 12.6, .9, 12.6, .2)
    slab(g, "MIronD", AT(0, -1.1, 1.3), 10, 1.0, 10, .35)
    slab(g, "MIron", AT(0, -1.7, 2.6), 7.4, .5, 7.4, .3)
    rivets(g, AT(0, -.85, 0), [(x, z) for x in (-5.7, -2.85, 0, 2.85, 5.7) for z in (.65, 11.95)] + [(x, z) for x in (-5.7, 5.7) for z in (3.4, 6.3, 9.2)], .28)
    hoop(g, "MBrass", AT(0, -2.0, 6.3) @ RX(PI / 2), [(1.7, 0), (2.1, 0), (2.1, .4), (1.7, .4)], 24)
    for i in range(4):
        slab(g, "MBrass", AT(0, -2.2, 6.3) @ RY(PI * i / 4) @ AT(0, 0, -2.7), .4, .4, 5.4, .1)
    lathe_at(g, "MBrass", AT(0, -1.9, 6.3) @ RX(PI / 2), [(.8, 0), (.7, .6), (.2, .8)], 14)
    for z in (3, 9.6):
        lathe_at(g, "MIronD", AT(5.4, -1.3, z - .9), [(.2, 0), (.6, 0), (.6, 1.8), (.2, 1.8)], 12)


def pack(g):
    """표지 · 잡화점: 큰 등짐(높이 11)"""
    slab(g, "MWoodD", AT(0, 0, -.6), 7, 5, 1.2, .2)
    P = lambda a, b, z, y=0: [V((a * math.cos(t) * (1 if abs(math.cos(t)) < .7 else .92), y + b * math.sin(t), z)) for t in [2 * PI * k / 20 for k in range(20)]]
    C.loft(g, "MLeather", AT(0, 0, .6), [P(2.7, 1.7, 0), P(3.4, 2.3, .6), P(3.6, 2.5, 3), P(3.2, 2.3, 5.8), P(2.5, 1.9, 7), P(1.6, 1.2, 7.4)])
    C.loft(g, "MCloth", AT(0, -.3, 6.6), [P(3.0, 2.5, 0), P(3.1, 2.6, .5), P(2.6, 2.1, 1.3), P(1.2, 1.0, 1.7)])
    lathe_at(g, "MCloth", AT(-4.2, 0, 9.6) @ RY(PI / 2), [(.2, 0), (1.2, .1), (1.3, 1), (1.3, 7.4), (1.2, 8.3), (.2, 8.4)], 18)
    for x in (-2.2, 2.2):
        W.torus(g, "MLeather", AT(x, 0, 9.6) @ RY(PI / 2), 1.34, .16, 18, 6)
        slab(g, "MWoodL", AT(x * .62, -2.42, 2.0), .6, .5, 5.6, .1)
        slab(g, "MBrass", AT(x * .62, -2.7, 4.2), 1.0, .3, 1.0, .1)
    slab(g, "MLeather", AT(0, -2.7, 1.4), 3.0, 1.2, 2.4, .3)


# ================================================================ 2F 정산층
def scale(g):
    """큰 저울(원점 = 받침 밑 가운데, 높이 30, 팔 폭 40): 광석을 다는 정산 홀의 표지. 접시는 V_Pan 으로 따로 단다"""
    for q, h, z in ((14, 1.4, -.4), (11, 1.4, 1.0), (8, 1.6, 2.4)):
        slab(g, "MStone" if q != 11 else "MStoneD", AT(0, 0, z), q, q, h, .3)
    C.loft(g, "MIron", AT(0, 0, 4), [[V((x * q, y * q, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((2.2, 0), (1.5, 2), (1.1, 12), (1.0, 20), (1.5, 21.5), (1.5, 22.6))])
    for z in (6.4, 14, 21.4):
        slab(g, "MBrass", AT(0, 0, z), 4.2 - z * .06, 4.2 - z * .06, .7, .14)
    for s in (-1, 1):
        plank(g, "MIron", (s * 3.2, 0, 4), (s * .9, 0, 11), .7, .8, 131 + s, (0, 1, 0), 0)
    lathe_at(g, "MBrass", AT(0, -2.0, 26) @ RX(-PI / 2), [(.5, 0), (1.4, .1), (1.4, 3.9), (.5, 4)], 18)


def beam(g):
    """큰 저울의 팔(원점 = 굴대, 폭 40)"""
    for s in (-1, 1):
        C.loft(g, "MIron", AT(0, 0, 0), [[V((s * x, y * .75, z0)) for y in (-1, 1)] + [V((s * x, y * .75, z1)) for y in (1, -1)] for x, z0, z1 in ((0, -1.5, 1.7), (6, -1.2, 1.3), (14, -.8, .8), (19, -.5, .5), (20, -.4, .4))][::1])
        slab(g, "MBrass", AT(s * 19.4, 0, -.8), 1.4, 1.9, 1.6, .2)
        W.torus(g, "MIronD", AT(s * 19.4, 0, -1.4) @ RX(PI / 2), .6, .16, 14, 6)
        for x in (5, 10, 15):
            slab(g, "MBrass", AT(s * x, 0, .5 + (15 - x) * .06), .5, 1.7, .7, .08)
    slab(g, "MBrass", AT(0, 0, 1.4), .8, .8, 4.6, .16)
    slab(g, "MIronD", AT(0, 0, -2.0), 3, 1.9, 4, .4)


def pan(g):
    """저울 접시(원점 = 매다는 고리, 접시 바닥 z -15): 폭 12"""
    for i in range(4):
        a = PI / 4 + PI / 2 * i
        plank(g, "MIronD", (0, 0, 0), (6.6 * math.cos(a), 6.6 * math.sin(a), -13.4), .28, .28, 141 + i, (0, 0, 1), 0)
    slab(g, "MBrass", AT(0, 0, -.6), 1.0, 1.0, .9, .16)
    slab(g, "MIron", AT(0, 0, -15), 11, 11, .8, .3)
    for M in (RZ(0), RZ(PI / 2), RZ(PI), RZ(-PI / 2)):
        slab(g, "MIron", M @ AT(0, -5.3, -14.4), 11.4, .6, 1.8, .12)
        slab(g, "MBrass", M @ AT(0, -5.4, -12.8), 11.7, .7, .4, .08)


def ore(g):
    """접시에 얹을 광석 무더기(폭 8)"""
    for i, (x, y, z, w, d, h, m) in enumerate(((-1.6, .4, 0, 4.4, 4.0, 3.0, "MStoneD"), (2.2, -.8, 0, 3.8, 3.6, 2.4, "MStone"), (.6, 2.2, 0, 3.4, 3.0, 2.2, "MStoneD"), (0, -.4, 2.0, 3.2, 3.0, 2.2, "MOre"), (-2.2, -2.4, 0, 2.6, 2.4, 1.7, "MOre"))):
        frag(g, m, AT(x, y, z) @ RZ(i * .7), w, d, h, 150 + i, 5, .35)


def booth(g):
    """정산 창구 한 칸(폭 15, 깊이 8, 높이 13, 앞 -y): 두꺼운 널 카운터, 쇠살 창, 작은 저울 구멍. 여섯을 잇는다"""
    slab(g, "MStoneD", AT(0, 0, -.3), 15, 7.6, 1.0, .15)
    for i in range(5):
        slab(g, WD[i * 3 % 4], AT(-6 + 3 * i, -3.2, .7), 2.9, .7, 3.4, .1)
    slab(g, "MWoodL", AT(0, -2.6, 4.1), 15, 3.4, .55, .12)
    slab(g, "MWoodD", AT(0, 2.4, .7), 15, 2.4, 3.2, .1)
    for x in (-7.2, 7.2):
        slab(g, "MWood", AT(x, -2.4, .6), 1.0, 1.2, 12.4, .12)
    slab(g, "MWood", AT(0, -2.4, 11.4), 15.2, 1.5, 1.6, .15)
    for i in range(9):
        slab(g, "MIronD", AT(-5.8 + 1.45 * i, -2.4, 6.6 if 2 < i < 6 else 4.7), .26, .26, 4.8 if 2 < i < 6 else 6.7, .04)
    slab(g, "MIron", AT(0, -2.4, 6.3), 5.0, .5, .4, .06)
    slab(g, "MIron", AT(0, -2.4, 8.9), 14, .4, .35, .05)
    slab(g, "MBrass", AT(0, -3.7, 4.65), 3.0, 1.5, .3, .1)
    slab(g, "MStoneL", AT(4.6, -3.3, 4.65) @ RZ(.2), 1.6, 2.0, .16, .02)


def table(g):
    """준비 탁자(길이 20, 폭 8, 높이 3.2): 통널 상판"""
    for i in range(4):
        slab(g, WD[(i * 3 + 1) % 4], AT(0, -3 + 2 * i, 2.7), 20 - .5 * (i % 2), 1.94, .6, .1)
    for x in (-8, 8):
        for y in (-2.8, 2.8):
            slab(g, "MWoodD", AT(x, y, 0), 1.1, 1.1, 2.8, .12)
        slab(g, "MWoodD", AT(x, 0, .7), .8, 5.6, .7, .1)
    slab(g, "MWoodD", AT(0, 0, .8), 15.6, .8, .6, .1)
    for x in (-9.4, 9.4):
        slab(g, "MIron", AT(x, 0, 2.6), .5, 8.0, .8, .08)


KIT = dict(Rail=rail, Wheel=wheel, Head=head, Cage=cage, Stage=stage, Weight_S=weight(0), Weight_M=weight(1), Weight_L=weight(2), Counterweight=counter, Weight_Rack=rack,
           Frame=frame(12, 12), Frame_Big=frame(20, 26, True), Win_Long=window(26, 10, 6), Win_Tall=window(12, 18, 3), Daylamp=daylamp, Lamp_Post=lamp_post, Lamp_Bracket=lamp_wall, Lamp_Hang=lamp_hang,
           Mark_Pick=pick, Mark_Kettle=kettle, Mark_Anvil=anvil, Mark_Flask=flask, Mark_Vault=vault, Mark_Pack=pack, Big_Scale=scale, Scale_Beam=beam, Scale_Pan=pan, Ore_Heap=ore, Booth=booth, Prep_Table=table)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}


def ship(kit, prefix, name):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a[:1] == ["sheet"]:
        Z.KIT, Z.SHEET = kit, os.environ.get("SHEET", name + ".png")
        Z.sheet(a[1:])
        return
    K.ship(kit, prefix, "V_", name, a)
    if not a:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".json")
        d = json.load(open(p, encoding="utf-8"))
        d["_skin"] = SKIN
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done")


if __name__ == "__main__":
    ship(KIT, PREFIX, "MineKit")
