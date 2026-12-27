# -*- coding: utf-8 -*-
"""lift_kit.py — 큰산 사슬 곤돌라(채석장 78 → 화구 테두리 797). (2026-12-27 사용자: "산 꼭대기까지 금방 올라갈 수 있는 장치도 하나 놔줘")

  blender -b -P models/lift_kit.py · -- sheet · -- 이름 …      쓰는 법과 약속은 peak_kit.py 와 같다. 짓는 표 = tools/geo_peak.py 의 gondola()
사슬은 앞(-y, 북쪽)으로 갈수록 오른다: y 로 1 갈 때 SLOPE. 칸 바닥에서 사슬까지 HANG.
사슬이 통째로 움직이며 칸을 끈다(2026-12-27 사용자: "커다란 사슬에 꽂아두고, 사슬이 위로 올라갔다 내려갔다 하면서"). 그래서 고리 · 감개통 · 바퀴 · 작은 톱니가 따로다. 움직임 = src/client/ChainLiftView.luau"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import peak_kit as K0  # noqa: E402
from peak_kit import AT, C, K, PI, RX, RY, RZ, V, W, Z, blaze, bx, frag, lathe_at, plank, slab  # noqa: E402

HANG, PITCH, BAR, WIDE = 42, 8.0, 1.5, 5.4                                                            # 고리 간격(안쪽 길이) · 굵기 · 바깥 폭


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
    plank(g, "HiltIron", (0, 0, 22.6), (0, 0, 30.6), 3.4, 2.6, 50, (0, 1, 0), 0)                         # 팔: 위에서 두 갈래로 벌어져 사슬 고리를 사이에 둔다
    bx(g, "HiltBand", 0, 0, 25.4, 4.2, 3.4, 1.1, .2)
    slab(g, "HiltIron", AT(0, 0, 29.6), 9.4, 3.2, 2.6, .5)
    for s in (-1, 1):
        slab(g, "HiltIron", AT(s * 3.9, 0, 30.4), 1.5, 3.2, 14.4, .4)
        slab(g, "HiltBand", AT(s * 3.9, 0, 34.6), 2.0, 3.7, 1.1, .2)
        lathe_at(g, "HiltBand", AT(s * 4.6, 0, HANG) @ RY(s * PI / 2), [(.4, 0), (2.0, 0), (2.0, .5), (.4, .5)], 8)
    lathe_at(g, "BladeIron", AT(-6.2, 0, HANG) @ RY(PI / 2), [(.5, -1.5), (.95, 0), (1.05, .6), (1.05, 11.4), (.3, 11.4)], 14)          # 고리를 꿴 큰 쇠못: 한쪽은 뾰족하고
    lathe_at(g, "BladeOld", AT(5.1, 0, HANG) @ RY(PI / 2), [(.4, 0), (2.1, .1), (2.3, .7), (1.9, 1.5), (.6, 1.8)], 8)                 # 한쪽은 두들겨 퍼진 머리


def link(g):
    """큰 사슬 고리 하나: 원점 = 고리 가운데, 긴 쪽 = z(로블록스 위), 구멍은 x 쪽으로 뚫렸다. 위아래로 PITCH 마다 90도씩 돌려 끼운다"""
    a, b = WIDE / 2 - BAR / 2, PITCH / 2 + BAR / 2                                                       # 굵기 가운데까지의 반폭·반길이
    pts = [(a * math.cos(t), (b - a) * (1 if 0 <= t < PI else -1) + a * math.sin(t)) for t in [PI * k / 8 for k in range(16)]]
    pts = [q for q in pts[:9]] + [(-a, -(b - a))] + pts[9:] + [(a, -(b - a))]
    n, rows = len(pts), []
    for i, (y, z) in enumerate(pts):
        (y0, z0), (y1, z1) = pts[i - 1], pts[(i + 1) % n]
        d = V((0, y1 - y0, z1 - z0)).normalized()
        out = V((0, d.z, -d.y))
        q = BAR / 2 * (1 + .1 * math.sin(i * 2.3))                                                      # 닳은 자리마다 굵기가 조금 다르다
        rows.append([V((0, y, z)) + out * (q * math.cos(PI * k / 4 + PI / 8)) + V((1, 0, 0)) * (q * math.sin(PI * k / 4 + PI / 8)) for k in range(8)])
    C.loft(g, "BladeOld", AT(0, 0, 0), rows + [rows[0]])


def winch(g):
    """감개 받침: 돌 받침 위의 쇠 다리와 제동 손잡이(통 · 톱니는 따로 돈다). 통 축 높이 12"""
    for s in (-1, 1):
        frag(g, "RockC", AT(s * 11, 0, -3), 6.4, 17, 5.2, 201 + s, 5, .3)
        for y in (-1, 1):
            plank(g, "HiltIron", (s * 10.6, y * 7.4, 1.8), (s * 10.4, y * 1.0, 13), 2.0, 2.2, 205 + s + y * 2, (1, 0, 0), 0)
            bx(g, "HiltBand", s * 10.6, y * 7.4, 1.8, 3.0, 3.2, 1.0, .16)
        plank(g, "HiltIron", (s * 10.5, -4.6, 6.6), (s * 10.5, 4.6, 6.6), 1.2, 1.3, 210 + s, (1, 0, 0), 0)
        lathe_at(g, "HiltIron", AT(s * 10.4, 0, 12) @ RY(PI / 2) @ AT(0, 0, -1.3), [(1.3, 0), (2.9, 0), (2.9, 2.6), (1.3, 2.6)], 20)
    plank(g, "HiltIron", (-10.6, 8, 3.4), (10.6, 8, 3.4), 1.5, 1.5, 215, (0, 0, 1), 0)
    lathe_at(g, "HiltIron", AT(11, 9.8, 5.0) @ RY(PI / 2), [(1.2, -1), (1.2, 1.2), (.2, 1.2)], 10)
    plank(g, "HiltIron", (11.4, 9.8, 1.5), (11.4, 9.8, 5), 1.6, 1.6, 217, (1, 0, 0), 0)
    plank(g, "HiltIron", (-14, 4.4, 1), (-14, 8.6, 13), .9, 1.1, 220, (1, 0, 0), 0)                      # 제동 손잡이
    plank(g, "HullC", (-15.2, 8.7, 13.2), (-12.8, 8.7, 13.2), 1.0, 1.0, 221, (0, 0, 1), 0)
    frag(g, "RockA", AT(-14, 5, -2), 3.6, 6, 3.6, 222, 5, .2)


def drum(g):
    """감개통(원점 = 축 가운데, 축 = x): 굵은 통에 사슬이 양옆으로 감겨 있고, 가운데 홈으로 사슬이 나간다. 오른쪽에 큰 톱니"""
    X = RY(PI / 2)
    lathe_at(g, "BladeOld", AT(-8.2, 0, 0) @ X, [(6.9, 0), (6.9, 16.4)], 28)
    for s in (-1, 1):
        lathe_at(g, "HiltIron", AT(s * 8.4, 0, 0) @ X @ AT(0, 0, -.5), [(.4, 0), (10.6, 0), (10.6, 1.0), (.4, 1.0)], 36)
        for i in range(10):
            a = PI * i / 5
            lathe_at(g, "HiltBand", AT(s * 8.9, 9 * math.cos(a), 9 * math.sin(a)) @ RY(s * PI / 2), [(.6, 0), (.45, .3), (.05, .45)], 8)
        for i in range(5):
            slab(g, "HiltBand", AT(s * 8.9, 0, 0) @ RX(2 * PI * i / 5) @ AT(0, 0, 2.4), .5, 1.6, 5.4, .1)
        for k in range(12):                                                                              # 옆에 감긴 사슬 한 줄씩
            a = 2 * PI * k / 12
            Q = AT(s * 5.4, 8.2 * math.cos(a), 8.2 * math.sin(a)) @ RX(a)
            W.torus(g, "HiltIron", Q @ (RY(PI / 2) if k % 2 else RX(0)), 1.75, .55, 14, 6)
    lathe_at(g, "HiltIron", AT(-13, 0, 0) @ X, [(1.3, 0), (1.3, 28)], 14)
    cog(g, AT(14, 0, 0) @ X, 10, 1.9, 30)


def pinion(g):
    cog(g, AT(0, 0, 0) @ RY(PI / 2), 2.9, 2.0, 9, "HiltIron")
    lathe_at(g, "HiltBand", AT(-2.6, 0, 0) @ RY(PI / 2), [(.7, 0), (.7, 5)], 10)


def sheave(g):
    """꼭대기 홈 바퀴(원점 = 축 가운데, 축 = x): 굵은 고리가 앉는 넓은 홈"""
    X = RY(PI / 2)
    lathe_at(g, "HiltIron", AT(-4, 0, 0) @ X, [(6.6, 0), (9.6, 0), (9.6, .9), (8.0, 1.5), (8.0, 6.5), (9.6, 7.1), (9.6, 8), (6.6, 8), (6.6, 0)], 40)
    lathe_at(g, "HiltBand", AT(-4.6, 0, 0) @ X, [(.3, 0), (2.4, 0), (2.4, 9.2), (.3, 9.2)], 20)
    for i in range(8):
        slab(g, "BladeOld", AT(0, 0, 0) @ RX(PI * i / 4) @ AT(0, 0, 2), 5.4, 1.5, 5.2, .2)
    for s in (-1, 1):
        for i in range(8):
            a = PI * i / 4 + .2
            lathe_at(g, "HiltBand", AT(s * 4, 8.8 * math.cos(a), 8.8 * math.sin(a)) @ RY(s * PI / 2), [(.5, 0), (.4, .25), (.05, .4)], 8)


def well(g):
    """사슬이 내려가는 돌우물: 바깥 9.4, 안 6.8, 높이 4.6. 속은 새까맣다"""
    for i in range(8):
        a = PI * i / 4 + PI / 8
        slab(g, ("RockC", "RockA", "RockC", "RockB")[i % 4], AT(4.0 * math.cos(a), 4.0 * math.sin(a), -2) @ RZ(a), 1.4, 3.7, 5.6 + .3 * (i % 3), .16)
        slab(g, "RockC", AT(4.0 * math.cos(a), 4.0 * math.sin(a), 3.7 + .3 * (i % 3)) @ RZ(a), 1.8, 3.9, .8, .2)
    lathe_at(g, "HiltIron", AT(0, 0, 1.2), [(4.75, 0), (4.95, 0), (4.95, .9), (4.75, .9), (4.75, 0)], 8)
    lathe_at(g, "ObsidA", AT(0, 0, .2), [(.1, 0), (3.6, 0), (3.6, .2), (.1, .2)], 16)


def tower(g):
    """벼랑 끝 도르래탑: 네 다리가 높이 60 에서 홈 바퀴를 문다. 원점 = 두 다리 사이 바닥. 밑으로 폭 32, 높이 17 이 트인다. 바퀴는 Sheave 로 따로 돈다"""
    TOP = V((0, 1.7, 60))
    foot = {(s, e): V((s * 18.5, 5 if e > 0 else -9, 0)) for s in (-1, 1) for e in (-1, 1)}
    head = {(s, e): V((s * 7.4, 1.7 + e * 2.4, 63)) for s in (-1, 1) for e in (-1, 1)}
    at = lambda k, z: foot[k].lerp(head[k], z / 63)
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
        slab(g, "HiltIron", AT(s * 6.0, 1.7, 53), 1.6, 7.4, 14, .4)                                      # 바퀴 축을 무는 볼
        slab(g, "HiltBand", AT(s * 6.9, 1.7, 57.8), .9, 4.4, 4.4, .4)
        lathe_at(g, "BladeOld", AT(s * 7.2, 1.7, 60) @ RY(s * PI / 2), [(1.4, 0), (1.3, .8), (.3, 1)], 12)
        plank(g, "HullC", at((s, 1), 37) + V((0, 1.2, 1)), at((s, -1), 37) + V((0, -1.2, 1)), 2.6, .4, 300 + s, (0, 0, 1), 0)
        plank(g, "HiltIron", (s * 6.0, 1.7, 66.4), (s * 6.0, 1.7, 71.4), 1.4, 2.4, 304 + s, (0, 1, 0), 0)                                # 바퀴 위를 건너는 지붕틀
    slab(g, "HiltIron", AT(0, 1.7, 71), 14.4, 5.6, 1.7, .4)
    q = at((1, 1), 36).y + .9
    W.sheet(g, "Linen", lambda u, v: V(((u - .5) * 8 * (1 - .12 * v), q + .5 * math.sin(v * 5 + u * 2), 35.6 - 13 * v + (1.4 * abs(u - .5) * 2 * (v > .99)))), 10, 12, .12)   # 가로보에 건 깃발
    bx(g, "HiltIron", 0, q, 35.4, 9.2, .8, .8, .1)
    blaze(g, "HotMid", AT(0, q + .7, 28.4) @ RZ(PI) @ RX(PI / 2), 1.6, .2)


KIT = dict(Gondola=gondola, Link=link, Winch=winch, Drum=drum, Pinion=pinion, Tower=tower, Sheave=sheave, Well=well)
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
