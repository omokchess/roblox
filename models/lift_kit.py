# -*- coding: utf-8 -*-
"""lift_kit.py — 큰산 사슬 곤돌라(채석장 78 → 화구 테두리 797). (2026-12-27 사용자: "산 꼭대기까지 금방 올라갈 수 있는 장치도 하나 놔줘")

  blender -b -P models/lift_kit.py · -- sheet · -- 이름 …      쓰는 법과 약속은 peak_kit.py 와 같다. 짓는 표 = tools/geo_peak.py 의 gondola()
사슬은 앞(-y, 북쪽)으로 갈수록 오른다: y 로 1 갈 때 SLOPE. 칸 바닥에서 사슬까지 HANG."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import peak_kit as K0  # noqa: E402
from peak_kit import AT, C, K, PI, RX, RY, RZ, V, W, Z, blaze, bx, frag, lathe_at, plank, slab  # noqa: E402

SLOPE, HANG = 717.2 / 482, 42
TH = math.atan(SLOPE)


def wheel(g, M, r, w, m="BladeOld", rim="HiltIron", spokes=8):
    """홈 바퀴(축 = M 의 z)"""
    lathe_at(g, rim, M @ AT(0, 0, -w / 2), [(r - .9, 0), (r + .5, 0), (r + .5, w * .22), (r - .3, w * .4), (r - .3, w * .6), (r + .5, w * .78), (r + .5, w), (r - .9, w), (r - .9, 0)], 32)
    lathe_at(g, "HiltBand", M @ AT(0, 0, -w * .7), [(.2, 0), (r * .24, 0), (r * .24, w * 1.4), (.2, w * 1.4)], 18)
    for i in range(spokes):
        slab(g, m, M @ RZ(2 * PI * i / spokes) @ AT(0, r * .2, 0) @ RX(-PI / 2), r * .16, w * .5, r * .72, .08)


def cog(g, M, r, w, n, m="BladeOld"):
    lathe_at(g, m, M @ AT(0, 0, -w / 2), [(r * .66, 0), (r, 0), (r, w), (r * .66, w), (r * .66, 0)], n * 2)
    for i in range(n):
        slab(g, m, M @ RZ(2 * PI * i / n) @ AT(0, r - .1, 0) @ RX(-PI / 2), PI * r / n * .9, w, r * .16 + .2, .12)
    for i in range(6):
        slab(g, m, M @ RZ(PI * i / 3) @ RX(-PI / 2), r * .16, w * .6, r * .7, .08)
    lathe_at(g, "HiltBand", M @ AT(0, 0, -w * .8), [(.2, 0), (r * .2, 0), (r * .2, w * 1.6), (.2, w * 1.6)], 16)


def gondola(g):
    """쇳덩이 나르던 짐칸: 널바닥 17×17(윗면 z 0), 옆은 못 박은 쇠판, 앞뒤는 가운데 9 만 열림. 네 귀 기둥이 멍에로 모이고, 긴 팔이 사슬 위 바퀴 둘을 문다"""
    for i in range(11):
        bx(g, ("HullA", "HullC", "HullA", "HullB")[(i * 3) % 4], -7.7 + 1.54 * i, 0, -.5, 1.48, 16.6, .5, .05)
    for s in (-1, 1):
        bx(g, "HiltIron", s * 8.4, 0, -1.2, .7, 17.4, 1.5, .1)
        bx(g, "HiltIron", 0, s * 8.4, -1.2, 17.4, .7, 1.18, .1)
        bx(g, "HiltIron", s * 4, 0, -1.2, 1.1, 16.4, .72, .06)
        for i in range(4):                                                                              # 옆 쇠판 넉 장: 한 장씩 어긋나게 겹쳤다
            slab(g, ("BladeOld", "BladeIron", "BladeOld", "BladeOld")[i], AT(s * (8.42 + .12 * (i % 2)), -6.2 + 4.14 * i, .2), .34, 4.3, 4.1 + .3 * (i % 2), .1)
            for y in (-1.7, 1.7):
                for z in (.8, 3.6):
                    lathe_at(g, "HiltBand", AT(s * (8.6 + .12 * (i % 2)), -6.2 + 4.14 * i + y, z) @ RY(s * PI / 2), [(.26, 0), (.2, .14), (.05, .2)], 8)
        bx(g, "HiltIron", s * 8.4, 0, 4.6, .8, 17.4, .6, .12)
        for y in (-1, 1):
            bx(g, "HiltIron", s * 6.6, y * 8.4, .1, 3.0, .36, 4.0, .1)                                   # 앞뒤 귀판
            bx(g, "HiltIron", s * 6.6, y * 8.4, 4.0, 3.6, .7, .5, .1)
            frag_post = (s * 8.3, y * 8.3)
            bx(g, "HiltIron", *frag_post, -.9, 1.3, 1.3, 13.2, .2)
            for z in (0, 6.4, 11.4):
                bx(g, "HiltBand", *frag_post, z, 1.7, 1.7, .7, .12)
            plank(g, "HiltIron", (s * 8.3, y * 8.3, 12), (s * 1.4, y * 1.4, 21.4), 1.0, 1.1, 5 + s + y * 3, (0, 0, 1), 0)
        for i in range(5):                                                                              # 난간 위 엇살
            y = -7.6 + 3.04 * i
            plank(g, "HiltIron", (s * 8.4, y, 5.1), (s * 8.4, y + 3.04, 8.4), .3, .3, 20 + i, (1, 0, 0), 0)
            plank(g, "HiltIron", (s * 8.4, y + 3.04, 5.1), (s * 8.4, y, 8.4), .3, .3, 30 + i, (1, 0, 0), 0)
        bx(g, "HiltIron", s * 8.4, 0, 8.3, .5, 16.4, .5, .1)
        bx(g, "HiltIron", s * 8.3, 0, 11.9, .7, 16.6, .7, .1)
        bx(g, "HiltIron", 0, s * 8.3, 11.9, 16.6, .7, .7, .1)
        W.torus(g, "HiltBand", AT(s * 8.3, 0, 12.2), 1.3, .3, 14, 6)
        lathe_at(g, "HiltIron", AT(s * 5.2, 0, 9.2), [(.2, 3.6), (.24, 2.4), (1.0, 1.9), (1.2, 1.5), (.9, 1.4)], 10)                       # 등 둘
        lathe_at(g, "HotCore", AT(s * 5.2, 0, 9.2), [(.3, 1.4), (.62, 1.0), (.56, .3), (.2, 0)], 10)
        bx(g, "HiltIron", s * 5.2, 0, 12.7, .4, .4, 2.6, .05)
        plank(g, "HiltIron", (s * 8.3, 0, 12.4), (s * 4.0, 0, 15.2), .5, .5, 41 + s, (0, 1, 0), 0)
    slab(g, "HiltIron", AT(0, 0, 20), 5, 5, 3.6, .7)                                                    # 멍에
    slab(g, "HiltBand", AT(0, 0, 21), 5.5, 5.5, 1.2, .5)
    for y in (-1, 1):
        blaze(g, "HotMid", (AT(0, y * 2.6, 21.1) @ (RZ(PI) if y > 0 else RZ(0))) @ RX(PI / 2), .5, .2)
    plank(g, "HiltIron", (0, 0, 22), (4.6, 0, 28), 2.6, 2.2, 50, (0, 1, 0), 0)                           # 사슬을 비켜 오르는 팔
    plank(g, "HiltIron", (4.6, 0, 27), (4.6, 0, 46.4), 2.8, 1.6, 51, (0, 1, 0), 0)
    for z in (28, 33.4, 38.8):
        bx(g, "HiltBand", 4.6, 0, z, 2.2, 3.4, .9, .16)
    M = AT(0, 0, HANG) @ RX(-TH)                                                                        # 사슬을 따라 누운 자리(y = 사슬 방향)
    slab(g, "HiltIron", M @ AT(4.4, 0, 2.6), 1.2, 15, 3.2, .4)
    for y in (-5, 5):
        wheel(g, M @ AT(0, y, 4.3) @ RY(PI / 2), 2.5, 2.4, spokes=6)
        slab(g, "HiltBand", M @ AT(-1.8, y, 4.3) @ RY(PI / 2), 1.0, 1.0, 7, .2)
        slab(g, "HiltIron", M @ AT(3.6, y, -2.6), 2.2, 1.4, 5.4, .2)                                    # 밑에서 받치는 갈고리
        slab(g, "HiltIron", M @ AT(.6, y, -3.4), 5.6, 1.4, 1.0, .2)


def winch(g):
    """감개: 돌 받침 위의 쇠 볼 둘, 사슬 감긴 통(축 = x, 높이 8), 옆에 큰 톱니와 제동 손잡이. 사슬은 앞(-y)으로 나간다"""
    for s in (-1, 1):
        frag(g, "RockC", AT(s * 6.6, 0, -3), 6.4, 13, 5.0, 201 + s, 5, .3)
        for y in (-1, 1):
            plank(g, "HiltIron", (s * 6.2, y * 5.4, 1.6), (s * 6.0, y * .8, 9), 1.6, 1.8, 205 + s + y * 2, (1, 0, 0), 0)
            bx(g, "HiltBand", s * 6.2, y * 5.4, 1.6, 2.4, 2.6, .8, .16)
        lathe_at(g, "HiltIron", AT(s * 6, 0, 8) @ RY(PI / 2) @ AT(0, 0, -1.1), [(.3, 0), (2.4, 0), (2.4, 2.2), (.3, 2.2)], 20)
        lathe_at(g, "HiltIron", AT(s * 4.5, 0, 8) @ RY(PI / 2) @ AT(0, 0, -.35), [(.3, 0), (6.0, 0), (6.0, .7), (.3, .7)], 32)
        for i in range(8):
            a = PI * i / 4
            lathe_at(g, "HiltBand", AT(s * 4.9, 5 * math.cos(a), 8 + 5 * math.sin(a)) @ RY(s * PI / 2), [(.4, 0), (.3, .2), (.05, .3)], 8)
    plank(g, "HiltIron", (-6.2, 5.4, 3), (6.2, 5.4, 3), 1.2, 1.2, 215, (0, 0, 1), 0)
    lathe_at(g, "BladeOld", AT(-4.4, 0, 8) @ RY(PI / 2), [(3.6, 0), (3.6, 8.8)], 24)
    for i in range(5):                                                                                  # 감긴 사슬: 두 줄씩 도는 고리
        x = -3.4 + 1.7 * i
        for k in range(14):
            a = 2 * PI * (k + .25 * i) / 14
            Q = AT(x, 4.3 * math.cos(a), 8 + 4.3 * math.sin(a)) @ RX(a + PI / 2)
            W.torus(g, "HiltIron", Q @ (RY(PI / 2) if k % 2 else RX(0)), .72, .24, 10, 5)
    lathe_at(g, "HiltIron", AT(-9.6, 0, 8) @ RY(PI / 2), [(1.0, 0), (1.0, 20.4)], 14)
    cog(g, AT(10, 0, 8) @ RY(PI / 2), 6.2, 1.4, 22)
    cog(g, AT(10, 6.6, 3.0) @ RY(PI / 2), 2.0, 1.5, 8, "HiltIron")
    lathe_at(g, "HiltIron", AT(7, 6.6, 3.0) @ RY(PI / 2), [(.5, 0), (.5, 4.6)], 10)
    plank(g, "HiltIron", (-9.4, 3.4, 1), (-9.4, 6.8, 9.6), .7, .9, 220, (1, 0, 0), 0)                    # 제동 손잡이
    plank(g, "HullC", (-10.4, 6.9, 9.8), (-8.4, 6.9, 9.8), .8, .8, 221, (0, 0, 1), 0)
    frag(g, "RockA", AT(-9.4, 4, -2), 3, 5, 3.4, 222, 5, .2)


def tower(g):
    """벼랑 끝 도르래탑: 앞(+y, 벼랑)으로 기운 네 다리가 높이 57 에서 홈 바퀴를 문다. 원점 = 두 다리 사이 바닥. 밑으로 폭 29, 높이 17 이 트인다"""
    TOP = V((0, 7, 57.2))
    foot = {(s, e): V((s * 17, 5 if e > 0 else -9, 0)) for s in (-1, 1) for e in (-1, 1)}
    head = {(s, e): V((s * 4.2, 7 + e * 1.6, 60)) for s in (-1, 1) for e in (-1, 1)}
    at = lambda k, z: foot[k].lerp(head[k], z / 60)
    for k, p in foot.items():
        frag(g, "RockC", AT(p.x, p.y, -3), 6.6, 5.6, 5.4, 240 + k[0] + k[1] * 2, 5, .3)
        plank(g, "HiltIron", p, head[k], 2.2, 2.4, 245 + k[0] + k[1] * 2, (1, 0, 0), 0)
        for z in (3, 19, 37, 52):
            q = at(k, z)
            bx(g, "HiltBand", q.x, q.y, q.z - .6, 3.0, 3.2, 1.2, .2)
    for z in (19, 37):                                                                                  # 가로보와 엇살
        for e in (-1, 1):
            plank(g, "HiltIron", at((-1, e), z), at((1, e), z), 1.6, 1.7, 260 + int(z) + e, (0, 0, 1), 0)
        for s in (-1, 1):
            plank(g, "HiltIron", at((s, -1), z), at((s, 1), z), 1.3, 1.4, 270 + int(z) + s, (0, 0, 1), 0)
    for z0, z1 in ((19, 37), (37, 55)):
        for s in (-1, 1):
            plank(g, "HiltIron", at((s, -1), z0), at((-s, -1), z1), .9, .9, 280 + int(z0) + s, (0, 1, 0), 0)
            plank(g, "HiltIron", at((s, -1), z0), at((s, 1), z1), .8, .8, 290 + int(z0) + s, (1, 0, 0), 0)
    for s in (-1, 1):
        slab(g, "HiltIron", AT(s * 3.4, 7, 52.6), 1.4, 6.6, 9.6, .4)                                     # 바퀴를 무는 볼
        slab(g, "HiltBand", AT(s * 4.2, 7, 55.4), .8, 4.0, 3.8, .4)
        plank(g, "HullC", at((s, 1), 37) + V((0, 1.2, 1)), at((s, 1), 37) + V((0, -4, 1)), 2.6, .4, 300 + s, (0, 0, 1), 0)
    wheel(g, AT(*TOP) @ RY(PI / 2), 6, 3.2, spokes=10)
    lathe_at(g, "HiltBand", AT(-5.4, 7, 57.2) @ RY(PI / 2), [(.2, 0), (1.0, 0), (1.0, 10.8), (.2, 10.8)], 14)
    slab(g, "HiltIron", AT(0, 7, 61.6), 11, 6.6, 1.8, .4)
    W.sheet(g, "Linen", lambda u, v: V(((u - .5) * 7 * (1 - .12 * v), 6.4 + .5 * math.sin(v * 5 + u * 2), 36.2 - 13 * v + (1.4 * abs(u - .5) * 2 * (v > .99)))), 10, 12, .12)   # 가로보에 건 깃발
    bx(g, "HiltIron", 0, 6.4, 36, 8.2, .7, .7, .1)
    blaze(g, "HotMid", AT(0, 7.1, 29) @ RZ(PI) @ RX(PI / 2), 1.5, .2)


KIT = dict(Gondola=gondola, Winch=winch, Tower=tower)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a[:1] == ["sheet"]:
        Z.KIT, Z.SHEET = KIT, os.environ.get("SHEET", "lift_kit.png")
        Z.sheet(a[1:])
        return
    K.ship(KIT, PREFIX, "V_", "LiftKit", a)
    if not a:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "LiftKit.json")
        d = json.load(open(p, encoding="utf-8"))
        d["_skin"] = K0.SKIN
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done")


if __name__ == "__main__":
    main()
