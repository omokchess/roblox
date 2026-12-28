# -*- coding: utf-8 -*-
"""pit_kit.py — 절화 「가라앉은 도성」의 기능 건물 여덟 채와 문·담(2026-12-29). 치수 = tools/pit_town.py
  blender -b -P models/pit_kit.py · -- look <이름> <폴더>
건물마다 실루엣이 다르고, 저마다 큰 역할 물건이 하나 붙는다: 주막 = 술독과 호리병 · 약방 = 약탕기와 약장 벽 · 잡화 = 큰 부채와 차양 · 대장간 = 가마 굴뚝과 모루 · 전장 = 큰 엽전 · 척수관 = 엇건 당파와 그물 · 지부 = 등대와 깃발 · 궁 = 푸른 기와 두 겹.
기와는 수키와를 한 줄씩 올렸고 처마는 귀에서 들린다. 약속은 mine_kit.py 와 같다(앞 = -y)."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "tools")]
import mine_kit as A  # noqa: E402
import pit_town as T  # noqa: E402
from mine_kit import AT, C, PI, RX, RY, RZ, V, slab  # noqa: E402
from peak_kit import I4, lathe_at as lathe  # noqa: E402

A.SKIN.clear()
A.SKIN.update({
    "Tile": ((74, 78, 76), "Slate"), "TileD": ((60, 63, 62), "Slate"), "TileE": ((104, 106, 100), "Slate"), "Blue": ((52, 88, 96), "Slate"), "BlueD": ((42, 72, 80), "Slate"), "Blk": ((44, 44, 48), "Slate"), "BlkD": ((34, 34, 38), "Slate"), "Lime": ((206, 200, 184), "Limestone"),
    "Red": ((132, 62, 48), "Wood"), "RedD": ((98, 48, 40), "Wood"), "Tim": ((112, 82, 58), "Wood"), "TimD": ((76, 56, 42), "Wood"), "TimL": ((156, 122, 84), "Wood"), "Chr": ((62, 54, 50), "Wood"), "ChrD": ((44, 39, 37), "Wood"), "Pl": ((150, 116, 80), "WoodPlanks"), "PlD": ((104, 78, 56), "WoodPlanks"),
    "Teal": ((70, 116, 104), "Wood"), "Och": ((190, 144, 74), "Wood"), "Wht": ((216, 208, 188), "Plastic"), "WhtG": ((188, 186, 178), "Plastic"), "Pap": ((236, 222, 188), "SmoothPlastic"), "Grn": ((104, 122, 88), "Plastic"),
    "St": ((168, 162, 146), "Limestone"), "StD": ((136, 131, 119), "Slate"), "StL": ((198, 193, 178), "Limestone"), "Bri": ((112, 108, 104), "Slate"), "BriD": ((92, 89, 87), "Slate"), "BriR": ((140, 92, 74), "Slate"),
    "Fe": ((72, 72, 76), "Metal"), "FeD": ((46, 46, 50), "Metal"), "Br": ((196, 156, 82), "Metal"), "BrD": ((142, 110, 58), "Metal"), "Glow": ((255, 196, 116), "Neon"), "Hot": ((255, 112, 40), "Neon"),
    "Ong": ((94, 62, 46), "SmoothPlastic"), "OngD": ((70, 46, 36), "SmoothPlastic"), "Cer": ((186, 178, 160), "SmoothPlastic"), "Rope": ((178, 152, 106), "Fabric"), "CRed": ((160, 58, 48), "Fabric"), "CBlu": ((58, 84, 120), "Fabric"), "CGrn": ((84, 118, 78), "Fabric"), "COch": ((202, 154, 78), "Fabric"), "CWht": ((226, 216, 192), "Fabric"),
    "HbA": ((98, 128, 66), "Fabric"), "HbB": ((150, 134, 74), "Fabric"), "HbC": ((140, 82, 62), "Fabric"),
})
A.R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})
rad = math.radians


def bx(g, m, x0, x1, y0, y1, z0, z1):
    """상자(축에 나란한)"""
    C.loft(g, m, I4, [[V((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for z in (z0, z1)])


def rib(g, m, P, w, h, dz=0.0, top=.7):
    """길을 따라가는 네모 띠(위가 좁다): 마루·평고대"""
    P = [V(p) for p in P]
    rings = []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        s = V((-d.y, d.x, 0))
        s = s.normalized() if s.length > 1e-4 else V((1, 0, 0))
        n = d.cross(s).normalized()
        n = n if n.z > 0 else -n
        b = p + n * dz
        rings.append([b - s * w / 2, b + s * w / 2, b + s * w / 2 * top + n * h, b - s * w / 2 * top + n * h])
    C.loft(g, m, I4, rings)


# ================================================================ 지붕
def giwa(g, cx, cy, z, W, D, H, skirt=.52, lift=1.9, tone=("Tile", "TileD"), wall=None, pitch=1.62, gab="Wht", yaw=0, teal="Teal", raft="RedD", rz=1.5):
    """기와지붕(마루 = x). W·D = 처마 끝까지 온 폭·온 깊이. skirt = 옆 치마 깊이 / 앞 깊이(0 = 맞배, 1 = 우진각). wall = 서까래가 시작하는 벽선 (반 폭, 반 깊이)"""
    n0 = {k: len(v.verts) for k, v in ()} if 0 else None                                          # noqa: F841
    M = AT(cx, cy, z) @ RZ(yaw)
    wx, dy = W / 2, D / 2
    xg = wx - dy * skirt
    prof = lambda t: H * (.6 * t + .4 * t * t)                                                     # noqa: E731
    up = lambda u, t: lift * u ** 5 * (1 - t) ** 2                                                 # noqa: E731
    front = lambda x, y: prof(1 - abs(y) / dy) + up(abs(x) / wx, 1 - abs(y) / dy)                    # noqa: E731
    side = lambda x, y: prof((wx - abs(x)) / dy) + up(abs(y) / dy, (wx - abs(x)) / dy)               # noqa: E731
    RING = ((-.5, -.62), (-.5, 0), (-.24, .05), (-.17, .4), (.17, .4), (.24, .05), (.5, 0), (.5, -.62))

    def strip(m, at, along, p, a, b, f):
        """기와 한 줄: along = 0 이면 y 를 따라(앞뒤 비탈), 1 이면 x 를 따라(옆 비탈)"""
        rings, n = [], max(2, round(abs(b - a) / 2.2))
        for i in range(n + 1):
            v = a + (b - a) * i / n
            c = f(at, v) if along == 0 else f(v, at)
            rings.append([M @ (V((at + q * p, v, c + e)) if along == 0 else V((v, at + q * p, c + e))) for q, e in RING])
        C.loft(g, m, I4, rings)
        v, c = a, f(at, a) if along == 0 else f(a, at)
        s = 1 if a > 0 else -1
        for r, e, q in ((.42, .16, "TileE"), (.24, .24, tone[1])):                                       # 막새
            c0 = V((at, v + s * e, c + .2)) if along == 0 else V((v + s * e, at, c + .2))
            ring = lambda o: [M @ (c0 + (V((math.cos(j * PI / 4) * r, o * s, math.sin(j * PI / 4) * r)) if along == 0 else V((o * s, math.cos(j * PI / 4) * r, math.sin(j * PI / 4) * r)))) for j in range(8)]      # noqa: E731,B023
            C.loft(g, q, I4, [ring(-.3), ring(0)])
    n = round(W / pitch)
    p = W / n
    ww, wd = wall or (wx - 4, dy - 4)
    for i in range(n):
        x = -wx + p * (i + .5)
        dx = wx - abs(x)
        for s in (-1, 1):
            end = 0 if abs(x) <= xg else dy - dx
            m = tone[(i * 7 + (s > 0)) % 5 == 0]
            strip(m, x, 0, p, s * dy, s * max(.02, end - .3), front)
            y1 = max(wd - .6, end + .4) if abs(x) > xg else wd - .6
            if dy - .9 > y1:                                                                     # 서까래
                a, b = V((x, s * (dy - .7), front(x, dy - .7) - 1.0)), V((x, s * y1, front(x, y1) - 1.1))
                C.tube(g, raft, M, [a, b], .3, .3, 6)
                C.tube(g, teal, M, [a + (a - b).normalized() * .06, a], .31, .31, 6)
    if skirt:
        n = max(2, round(D / pitch))
        q = D / n
        for i in range(n):
            y = -dy + q * (i + .5)
            for s in (-1, 1):
                e = max(xg, wx - (dy - abs(y)))
                strip(tone[(i * 5 + (s > 0)) % 6 == 0], y, 1, q, s * wx, s * (e - .3), side)
                x1 = max(ww - .6, e + .4)
                if wx - .9 > x1:
                    a, b = V((s * (wx - .7), y, side(wx - .7, y) - 1.0)), V((s * x1, y, side(x1, y) - 1.1))
                    C.tube(g, raft, M, [a, b], .3, .3, 6)
                    C.tube(g, teal, M, [a + (a - b).normalized() * .06, a], .31, .31, 6)
    for s in (-1, 1):                                                                             # 평고대
        rib(g, raft, [M @ V((-wx + .3 + (W - .6) * i / 14, s * (dy - .35), front(-wx + .3 + (W - .6) * i / 14, dy) - 1.0)) for i in range(15)], .5, .5, 0, 1)
        if skirt:
            rib(g, raft, [M @ V((s * (wx - .35), -dy + .3 + (D - .6) * i / 10, side(wx, -dy + .3 + (D - .6) * i / 10) - 1.0)) for i in range(11)], .5, .5, 0, 1)
    top = prof(1)
    k = min(1.25, max(.8, H / 9))
    R = [V((x, 0, top - .25 + .55 * k * abs(x / xg) ** 3)) for x in [-xg - .5 + (2 * xg + 1) * i / 10 for i in range(11)]]      # 용마루: 층층 기와에 흰 강회 줄
    for dz, w, h, m in ((0, 1.9, .5, tone[1]), (.5, 1.5, .22, "Lime"), (.72, 1.6, .42, tone[0]), (1.14, 1.4, .2, "Lime"), (1.34, 1.7, .5, tone[1])):
        rib(g, m, [M @ (p + V((0, 0, dz * k))) for p in R], w * k, h * k, 0, .9)
    for s in (-1, 1):                                                                             # 망와: 위로 말린 머릿기와
        b = R[0 if s < 0 else -1]
        C.loft(g, tone[1], M, [[b + V((s * (o + a * w), c * d, e)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o, w, d, e in ((-.6 * k, .9 * k, .8 * k, -.4), (-.5 * k, .85 * k, .75 * k, 1.5 * k), (.1 * k, .7 * k, .65 * k, 2.5 * k), (.8 * k, .35 * k, .5 * k, 3.2 * k))])
        slab(g, "Lime", M @ AT(b.x - s * .3 * k, 0, b.z + .5 * k), 1.0 * k, 1.7 * k, .24, .04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            y0 = dy - (wx - xg)                                                                    # 치마가 만나는 자리
            pts = [V((sx * (xg - .1), sy * y0 * i / 5, front(xg, y0 * i / 5) + .1)) for i in range(6)]       # 내림마루
            if skirt < .02:
                pts = [V((sx * (xg - .5), sy * (dy - .4) * i / 7, front(xg, (dy - .4) * i / 7) + .1)) for i in range(8)]
            for dz, w, h, m in ((0, 1.3, .6, tone[1]), (.6, 1.1, .18, "Lime"), (.78, 1.25, .4, tone[0])):
                rib(g, m, [M @ p for p in pts], w * k, h * k, dz * k, .9)
            if skirt > .02:
                hip = [V((sx * (xg + (wx - xg - .3) * t), sy * (y0 + (dy - y0 - .3) * t), 0)) for t in [i / 7 for i in range(8)]]      # 추녀마루
                for q in hip:
                    q.z = min(front(q.x, q.y), side(q.x, q.y)) + .12
                for dz, w, h, m in ((0, 1.3, .55, tone[1]), (.55, 1.1, .18, "Lime"), (.73, 1.2, .36, tone[0])):
                    rib(g, m, [M @ p for p in hip], w * k, h * k, dz * k, .9)
                e = hip[-1]
                C.loft(g, tone[1], M, [[e + V((sx * o + a * w, sy * o + c * w, h)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o, w, h in ((-.5, .6, 0), (-.2, .5, 1.3), (.35, .22, 2.1))])
                C.tube(g, raft, M, [e + V((sx * .5, sy * .5, -1.5)), V((sx * (ww - .4), sy * (wd - .4), e.z - 1.2 + H * .14))], .55, .6, 6)     # 추녀
        if xg > ww * .2:                                                                          # 박공 벽
            y0 = dy - (wx - xg) if skirt > .02 else dy - .8
            x, zb = sx * (xg - .9), (side(xg - .9, 0) - .4 if skirt > .02 else front(xg, dy) - .9)
            ys = [-y0 + 2 * y0 * i / 12 for i in range(13)]
            ring = lambda o: [M @ V((x + o, y, max(zb, front(xg - .9, y) - .5))) for y in ys] + [M @ V((x + o, y0, zb - .6)), M @ V((x + o, -y0, zb - .6))]      # noqa: E731,B023
            C.loft(g, gab, I4, [ring(-.35), ring(.35)])
            o = sx * .5
            for y in (-y0 * .5, 0, y0 * .5):                                                         # 풍판 살과 가로대
                h = front(xg - .9, y) - .6 - zb
                if h > .8:
                    slab(g, raft, M @ AT(x + o, y, zb), .5, .5, h, .05)
            slab(g, raft, M @ AT(x + o, 0, zb + .1), .56, y0 * 1.8, .6, .05)
            if H > 7:
                lathe(g, "Och", M @ AT(x + o * 1.3, 0, zb + (front(xg, 0) - zb) * .42) @ RY(sx * PI / 2), [(1.1, 0), (1.1, .2), (.7, .28)], 12)
                lathe(g, teal, M @ AT(x + o * 1.3, 0, zb + (front(xg, 0) - zb) * .42) @ RY(sx * PI / 2), [(.62, .2), (.5, .4)], 10)
    bx_ = lambda a, b, c, d: [M @ V(q) for q in ((a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0))]           # 지붕 속(벽 위를 막는다)  # noqa: E731
    C.loft(g, raft, I4, [[q + V((0, 0, h)) for q in bx_(-ww, ww, -wd, wd)] for h in (prof(1 - wd / dy) - 1.5, prof(1 - wd / dy) - .9)])


# ================================================================ 몸
def base(g, W, D, F, over=2.6, stair=9.0, m=("St", "StL", "StD"), steps=None, deep=1.15):
    """돌 기단: 켜마다 이음이 어긋난 막돌, 위는 넓은 갑석, 앞에 돌계단"""
    w, d = W + over, D + over
    bx(g, m[2], -w + .5, w - .5, -d + .5, d - .5, -1, F - .4)
    rows = max(1, round((F - .5) / 1.5))
    h = (F - .5) / rows
    rnd = random.Random(int(W * 7 + D))
    for r in range(rows):
        for side in range(4):
            L = w if side % 2 == 0 else d
            u, i = -L + (.0 if side % 2 == 0 else .6), 0
            while u < L - .1:
                e = min(L, u + rnd.uniform(2.2, 4.4))
                e = L if L - e < 1.2 else e
                y = -(d if side % 2 == 0 else w)
                slab(g, m[(i * 2 + r + side) % 3], RZ(PI / 2 * side) @ AT((u + e) / 2, y + .55 + .12 * r, r * h - (.8 if r == 0 else 0)), e - u - .08, 1.3, h - .05 + (.8 if r == 0 else 0), .14)
                u, i = e, i + 1
    for side in range(4):
        L, y = (w + .3, -d - .1) if side % 2 == 0 else (d - 1.4, -w - .1)
        n = max(2, round(L / 3.6))
        for i in range(n):
            slab(g, m[(i + side) % 2], RZ(PI / 2 * side) @ AT(-L + 2 * L * (i + .5) / n, y + 1.2, F - .5), 2 * L / n - .06, 2.6, .5, .08)
    bx(g, m[2], -w + 2, w - 2, -d + 2, d - 2, F - .5, F - .08)
    n = steps or max(1, round(F / .75))
    for i in range(n):
        slab(g, m[(i + 1) % 3], AT(0, -d - (n - i - .5) * deep, -1), stair, deep + .5, 1 + F * (i + 1) / (n + 1), .1)
    if F > 1.6:
        for s in (-1, 1):
            C.loft(g, m[1], AT(s * (stair / 2 + .5), 0, 0), [[V((x, -d + .2, -1)), V((x, -d - n * deep - .3, -1)), V((x, -d - n * deep - .3, .5)), V((x, -d + .2, F + .1))] for x in (-.5, .5)])


def post(g, x, y, z0, z1, r=.62, m="Red", stone="StL"):
    slab(g, stone, AT(x, y, z0 - .1), r * 3.2, r * 3.2, .5, .12)
    lathe(g, m, AT(x, y, z0 + .3), [(r * 1.08, 0), (r * 1.04, (z1 - z0) * .4), (r * .9, z1 - z0 - .3)], 10)


def bracket(g, x, y, z, n=2, s=1.0, turn=0, ms=("Teal", "Och", "Red")):
    """공포: 십자로 엇갈려 커지는 팔과 네모 받침"""
    M = AT(x, y, z) @ RZ(turn) @ AT(0, 0, 0)
    slab(g, ms[1], M, 1.3 * s, 1.3 * s, .5 * s, .1)
    for i in range(n):
        h = (.5 + i * .85) * s
        w = (2.3 + i * 1.1) * s
        slab(g, ms[0], M @ AT(0, 0, h), w, .55 * s, .5 * s, .1)
        slab(g, ms[2], M @ AT(0, 0, h + .02), .55 * s, w + .5 * s, .46 * s, .1)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)):
            slab(g, ms[1], M @ AT(a * (w / 2 - .3 * s), b * (w / 2 - .05 * s), h + .48 * s), .6 * s, .6 * s, .38 * s, .08)


def band(g, a, b, y, z, m="Teal", ends="Och", mid="Red", h=1.0, turn=0):
    """창방: 가운데 청록, 양 끝 황토·주홍 머리초"""
    M = RZ(turn)
    slab(g, m, M @ AT((a + b) / 2, y, z), b - a, .9, h, .08)
    for s, q in ((-1, a), (1, b)):
        for k, (o, w, c) in enumerate(((1.0, .5, ends), (1.7, .4, mid), (2.3, .3, "Wht"))):
            if b - a > 6:
                slab(g, c, M @ AT(q - s * o, y, z - .03), w, .96, h + .06, .03)


def lattice(g, M, w, h, nx, nz, m="Tim", pap="Pap", rim=.34, cross=False):
    """창살 창(가운데 창호지, 안팎으로 살). 원점 = 밑 가운데"""
    slab(g, pap, M @ AT(0, 0, .1), w - .2, .14, h - .2, .02)
    for s in (-1, 1):
        slab(g, m, M @ AT(s * (w / 2 - rim / 2), 0, 0), rim, .62, h, .04)
        slab(g, m, M @ AT(0, 0, 0 if s < 0 else h - rim), w, .6, rim, .04)
        for i in range(1, nx):
            slab(g, m, M @ AT(-w / 2 + w * i / nx, s * .15, rim), .13, .14, h - 2 * rim, .02)
        for i in range(1, nz):
            slab(g, m, M @ AT(0, s * .15, h * i / nz - .06), w - 2 * rim, .15, .13, .02)
    if cross:
        for s in (-1, 1):
            for q in (-1, 1):
                slab(g, m, M @ AT(0, s * .16, h / 2) @ RY(q * math.atan2(w, h)) @ AT(0, 0, -math.hypot(w, h) * .46), .14, .14, math.hypot(w, h) * .92, .02)


def panel(g, M, w, h, kind, st):
    """기둥 사이 한 칸(원점 = 밑 가운데, 앞 = -y). kind: wall 회벽 · win 살창 · high 높은 살창 · door 문구멍 · board 널벽 · brick 전돌 · bars 쇠창살 · cab 약장 · open 트임"""
    tm, wl, low = st["tim"], st["wall"], st["low"]
    if kind == "open":
        return
    if kind == "door":
        dw, dh = T.DOOR
        for s in (-1, 1):
            if w - dw > .6:
                slab(g, wl, M @ AT(s * (w + dw) / 4, 0, 0), (w - dw) / 2, .7, h, .02)
            slab(g, tm, M @ AT(s * (dw / 2 + .3), 0, 0), .6, 1.1, dh + .5, .06)
        slab(g, tm, M @ AT(0, 0, dh), w, 1.1, .7, .06)
        if h - dh > 1.6:
            lattice(g, M @ AT(0, 0, dh + .7), w - .2, h - dh - .8, 8, 2, tm)
        else:
            slab(g, wl, M @ AT(0, 0, dh + .6), w, .7, h - dh - .6, .02)
        return
    if kind == "brick":
        slab(g, "BriD", M, w, .9, h, .03)
        n = round(h / .85)
        for i in range(n):
            k = round(w / 2.1)
            for j in range(k + 1):
                a, b = max(-w / 2, -w / 2 + (j - .5 * (i % 2)) * w / k), min(w / 2, -w / 2 + (j + 1 - .5 * (i % 2)) * w / k)
                if b - a > .3 and (i * 3 + j * 7) % 5 < 4:
                    slab(g, "Bri" if (i + j * 2) % 4 else "BriR", M @ AT((a + b) / 2, -.42, h * i / n), b - a - .08, .3, h / n - .08, .03)
        return
    if kind == "board":
        n = round(w / 1.4)
        for i in range(n):
            slab(g, ("PlD", "Pl", "PlD", st["tim"])[(i * 3) % 4], M @ AT(-w / 2 + w * (i + .5) / n, (i % 2) * .08, 0), w / n - .03, .7, h, .04)
        for z in (h * .18, h * .74):
            slab(g, tm, M @ AT(0, -.42, z), w, .3, .6, .05)
        return
    if kind == "bars":
        slab(g, "ChrD", M @ AT(0, .5, 0), w, .3, h, .02)
        for z in (.2, h * .5, h - .8):
            slab(g, "FeD", M @ AT(0, -.2, z), w, .5, .5, .04)
        n = round(w / .9)
        for i in range(n + 1):
            C.tube(g, "Fe", M, [V((-w / 2 + w * i / n, -.2, 0)), V((-w / 2 + w * i / n, -.2, h))], .15, .15, 6)
        return
    sill = {"wall": 0, "win": h * .3, "high": h * .55, "cab": 0}[kind]
    if kind == "cab":                                                                                # 약장: 서랍이 줄줄이
        slab(g, "TimD", M, w, .9, h, .04)
        nx, nz = round(w / 1.25), round(h / 1.15)
        for i in range(nx):
            for j in range(nz):
                x, z = -w / 2 + w * (i + .5) / nx, h * j / nz
                slab(g, ("TimL", "Tim", "TimL", "Och")[(i * 3 + j * 2) % 4], M @ AT(x, -.5, z + .06), w / nx - .12, .3, h / nz - .12, .04)
                slab(g, "Br", M @ AT(x, -.7, z + h / nz * .4), .2, .2, .2, .05)
        return
    if low == "stone" and kind != "wall":
        for i in range(3):
            for j in range(4):
                slab(g, ("St", "StD", "StL")[(i + j * 2) % 3], M @ AT(-w / 2 + w * (j + .5) / 4, -.1, sill * i / 3), w / 4 - .06, .9, sill / 3 - .05, .1)
    elif sill:
        slab(g, "PlD" if low == "board" else wl, M, w, .7, sill, .02)
        for i in range(4 if low == "board" else 0):
            slab(g, "Pl", M @ AT(-w / 2 + w * (i + .5) / 4, -.1, .5), w / 4 - .3, .7, sill - .9, .06)
    slab(g, tm, M @ AT(0, 0, max(0, sill - .25)), w, 1.0, .5, .05)
    if kind == "wall":
        slab(g, wl, M, w, .7, h, .02)
        slab(g, tm, M @ AT(0, 0, h * .56), w, .9, .5, .05)
        if low == "stone":
            for i in range(3):
                for j in range(4):
                    slab(g, ("St", "StD", "StL")[(i * 2 + j) % 3], M @ AT(-w / 2 + w * (j + .5) / 4, -.12, h * .4 * i / 3), w / 4 - .06, .9, h * .4 / 3 - .05, .1)
        else:
            slab(g, tm, M @ AT(0, 0, .02), w, .9, .5, .05)
        slab(g, tm, M @ AT(0, 0, h * .56), .4, .86, h * .44, .04)
        return
    wh = h - sill - .9
    ww = min(w - 1.2, 5.4)
    for s in (-1, 1):
        slab(g, wl, M @ AT(s * (w + ww) / 4, 0, sill), (w - ww) / 2, .7, h - sill, .02)
    slab(g, wl, M @ AT(0, 0, h - .9), ww, .7, .9, .02)
    lattice(g, M @ AT(0, -.06, sill + .2), ww, wh - .1, max(3, round(ww / .8)), max(3, round(wh / .9)), tm, cross=st.get("cross"))


def body(g, bays, D, F, H, front, back, sides, st, r=.62, tiers=2, out=0):
    """기둥·창방·공포·벽 네 면. sides = 옆 칸 종류(앞→뒤)"""
    W = bays[-1]
    c0, c1 = F, F + H
    ys = [-D + 2 * D * i / len(sides) for i in range(len(sides) + 1)]
    ps = {(x, s * D) for x in bays for s in (-1, 1)} | {(s * W, y) for y in ys for s in (-1, 1)}
    for x, y in sorted(ps):
        post(g, x, y, c0, c1, r, st["post"])
        if tiers and st.get("dan", 1):
            bracket(g, x, y, c1 + .9, tiers, .92, 0 if abs(y) == D else PI / 2, st.get("ms", ("Teal", "Och", "Red")))
    for (a, b), kf, kb in zip(zip(bays, bays[1:]), front, back):
        for s, k in ((-1, kf), (1, kb)):
            M = AT((a + b) / 2, s * D, c0) @ RZ(0 if s < 0 else PI)
            panel(g, M, b - a - r * 1.6, H, k, st)
    for (a, b), k in zip(zip(ys, ys[1:]), sides):
        for s in (-1, 1):
            panel(g, AT(s * W, (a + b) / 2, c0) @ RZ(-PI / 2 * -s), b - a - r * 1.6, H, k, st)
    for s in (-1, 1):
        for a, b in zip(bays, bays[1:]):
            band(g, a, b, s * D, c1 - .2, st.get("band", "Teal"), *st.get("ends", ("Och", "Red")))
        for a, b in zip(ys, ys[1:]):
            band(g, a, b, s * W, c1 - .2, st.get("band", "Teal"), *st.get("ends", ("Och", "Red")), turn=-PI / 2)
        slab(g, st["tim"], AT(0, s * D, c1 + .8), 2 * W + 1.6, 1.5, .4, .06)
        slab(g, st["tim"], AT(s * W, 0, c1 + .8), 1.5, 2 * D + 1.6, .4, .06)
    n = round(2 * W / 2)                                                                             # 마루널과 천장
    for i in range(n):
        x0, x1 = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n
        bx(g, st.get("floor", ("Pl", "PlD", "Pl"))[i % 3], x0 + .03, x1 - .03, -D, D, c0 - .3, c0 + .02 * (i % 3))
        bx(g, st.get("ceil", ("Pl", "PlD"))[i % 2], x0, x1, -D + .2, D - .2, c1 - .1 + .05 * (i % 2), c1 + .5)
    for x in bays[1:-1]:
        C.tube(g, st["tim"], I4, [V((x, -D + .3, c1 - .75)), V((x, 0, c1 - .55)), V((x, D - .3, c1 - .75))], .62, .62, 8)
    if tiers:
        h = .9 + .5 + tiers * .85
        for s in (-1, 1):                                                                            # 공포 사이 포벽
            slab(g, st["wall"], AT(0, s * (D - .2), c1 + 1.2), 2 * W - .4, .5, h - .6, .02)
            slab(g, st["wall"], AT(s * (W - .2), 0, c1 + 1.2), .5, 2 * D - .4, h - .6, .02)
    return c1 + (.9 + .5 + tiers * .85 * .92 if tiers else 1.2)


# ================================================================ 물건
def lantern(g, x, y, z, m=("CRed", "CBlu"), s=1.0, rope=1.2):
    """청사초롱: 위아래 두 빛깔 천, 속은 등빛. (x, y, z) = 매단 고리"""
    M = AT(x, y, z - rope) @ RZ(.4)
    C.tube(g, "Rope", I4, [V((x, y, z)), V((x, y, z - rope))], .07, .07, 5)
    for h, r in ((0, .35), (-.28, .95)):
        slab(g, "TimD", M @ AT(0, 0, h * s - .2), r * 2 * s, r * 2 * s, .26 * s, .05)
    slab(g, m[0], M @ AT(0, 0, -1.7 * s), 1.6 * s, 1.6 * s, 1.3 * s, .1)
    slab(g, m[1], M @ AT(0, 0, -2.7 * s), 1.6 * s, 1.6 * s, 1.0 * s, .1)
    slab(g, "Glow", M @ AT(0, 0, -1.86 * s), 1.64 * s, 1.64 * s, .26 * s, .1)
    slab(g, "TimD", M @ AT(0, 0, -2.95 * s), 1.8 * s, 1.8 * s, .26 * s, .05)
    slab(g, m[0], M @ AT(0, 0, -4.4 * s), .3 * s, .3 * s, 1.5 * s, .05)


def jar(g, x, y, z, r, h, m="Ong", lid=True):
    lathe(g, m, AT(x, y, z), [(r * .52, 0), (r * .78, h * .16), (r, h * .5), (r * .96, h * .68), (r * .66, h * .88), (r * .6, h * .93), (r * .74, h * .97), (r * .74, h)], 18)
    lathe(g, "OngD", AT(x, y, z), [(r * 1.005, h * .53), (r * 1.03, h * .55), (r * 1.0, h * .58)], 18)
    if lid:
        lathe(g, "OngD", AT(x, y, z + h), [(r * .84, 0), (r * .84, h * .04), (r * .5, h * .1), (r * .16, h * .12), (r * .16, h * .17), (r * .05, h * .18)], 16)


def gourd(g, M, s=1.0, m="Och", tie="CRed"):
    lathe(g, m, M, [(.1 * s, 0), (2 * s, .4 * s), (2.7 * s, 1.9 * s), (2.3 * s, 3.5 * s), (1.15 * s, 4.5 * s), (1.6 * s, 5.5 * s), (1.35 * s, 6.5 * s), (.6 * s, 7.1 * s), (.5 * s, 7.8 * s)], 16)
    lathe(g, tie, M, [(1.3 * s, 4.2 * s), (1.45 * s, 4.5 * s), (1.3 * s, 4.8 * s)], 14)
    lathe(g, "TimD", M, [(.62 * s, 7.7 * s), (.62 * s, 8.4 * s), (.3 * s, 8.7 * s)], 10)
    for q in (-1, 1):
        C.tube(g, tie, M, [V((q * .4 * s, -1.3 * s, 4.4 * s)), V((q * 1.0 * s, -2.7 * s, 3 * s)), V((q * .8 * s, -3.0 * s, .9 * s))], .22 * s, .3 * s, 6)


def railing(g, a, b, y, z, m="Red", h=3.2, turn=0, mid="Teal"):
    M = RZ(turn)
    n = max(1, round((b - a) / 3.6))
    slab(g, m, M @ AT((a + b) / 2, y, z + h - .3), b - a + .4, .55, .42, .08)
    slab(g, m, M @ AT((a + b) / 2, y, z + .1), b - a, .5, .4, .05)
    slab(g, mid, M @ AT((a + b) / 2, y, z + h * .56), b - a, .3, .3, .04)
    for i in range(n + 1):
        x = a + (b - a) * i / n
        slab(g, m, M @ AT(x, y, z), .5, .5, h + .3, .08)
        if i < n:
            for t in (.33, .67):
                slab(g, mid, M @ AT(x + (b - a) / n * t, y, z + .4), .26, .24, h * .56 - .3, .03)


def bundle(g, x, y, z, i, s=1.0):
    """거꾸로 매단 약초 다발"""
    m = ("HbA", "HbB", "HbC", "HbA", "HbB")[i % 5]
    C.tube(g, "Rope", I4, [V((x, y, z)), V((x, y, z - .6))], .06, .06, 4)
    lathe(g, "TimL", AT(x, y, z - 1.5 * s), [(.2 * s, 0), (.26 * s, .5 * s), (.4 * s, .9 * s)], 6)
    for k in range(5):
        a = k * 1.26 + i
        C.tube(g, m, I4, [V((x, y, z - 1.3 * s)), V((x + math.cos(a) * .4 * s, y + math.sin(a) * .4 * s, z - 2.2 * s)), V((x + math.cos(a) * .62 * s, y + math.sin(a) * .62 * s, z - (3.2 + k % 3 * .3) * s))], .16 * s, .3 * s, 5)


def awning(g, x0, x1, y, z, d, drop, ms, poles=True):
    """줄무늬 천 차양"""
    n = round((x1 - x0) / 1.5)
    w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + w * i, x0 + w * (i + 1)
        P = [(0, 0), (d * .5, -drop * .62), (d, -drop), (d + .06, -drop - .9 - (i % 2) * .15)]
        C.loft(g, ms[i % len(ms)], I4, [[V((a, y - u, z + v)), V((b, y - u, z + v)), V((b, y - u, z + v + .14)), V((a, y - u, z + v + .14))] for u, v in P])
    for x in (x0 + .3, x1 - .3) if poles else ():
        C.tube(g, "TimL", I4, [V((x, y - d + .1, z - drop - .1)), V((x, y - d + .1, 0))], .2, .22, 7)


def trident(g, M, L=17, s=1.0):
    """당파: 세 갈래 창"""
    C.tube(g, "TimD", M, [V((0, 0, 0)), V((0, 0, L))], .34 * s, .3 * s, 8)
    for z in (1, L * .5, L - .6):
        lathe(g, "BrD", M @ AT(0, 0, z), [(.42 * s, 0), (.46 * s, .3), (.42 * s, .7)], 10)
    C.loft(g, "Fe", M, [[V((x * w, y * w * .45, z)) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for w, z in ((.4 * s, L), (.75 * s, L + 1.5 * s), (.5 * s, L + 4 * s), (.03, L + 6 * s))])
    for q in (-1, 1):
        P = [(0, .6), (1.5, .9), (2.3, 2), (2.2, 3.2), (1.8, 4.6)]
        for (a, b), (c, d), w0, w1 in zip(P, P[1:], (.42, .44, .42, .34), (.44, .42, .34, .03)):
            C.loft(g, "Fe", M, [[V((q * (e + x * w * .6) * s, y * w * .5 * s, L + (h + z * w * .5) * s)) for x, y, z in ((-1, 0, .4), (0, -1, 0), (1, 0, -.4), (0, 1, 0))] for e, h, w in ((a, b, w0), (c, d, w1))])


def coin(g, M, r, m="Br", rim="BrD"):
    """엽전(앞뒤 = y): 둥근 테, 네모 구멍"""
    n, k = 32, r * .27
    sq = lambda a: k / max(abs(math.cos(a)), abs(math.sin(a)))                                       # noqa: E731
    for r0, r1, t, c in ((r, r * .86, .1, rim), (r * .87, None, .065, m)):
        for i in range(n):
            a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n
            q = lambda u, R, y: V((math.cos(u) * R, y, math.sin(u) * R))                             # noqa: E731
            i0, i1 = (r1, r1) if r1 else (sq(a), sq(b))
            C.loft(g, c, M, [[q(a, i0, y), q(a, r0, y), q(b, r0, y), q(b, i1, y)] for y in (-t * r, t * r)])
    for s in (-1, 1):
        slab(g, rim, M @ AT(s * (k + r * .03), 0, -k - r * .06), r * .07, r * .2, 2 * k + r * .12, .02)
        slab(g, rim, M @ AT(0, 0, s * (k + r * .03) - r * .035), 2 * k, r * .2, r * .07, .02)
    for x, z in ((0, .62), (0, -.62), (.62, 0), (-.62, 0)):                                             # 새긴 획(글자 느낌만)
        for dx, dz, w, h in ((0, .1, .26, .05), (0, 0, .05, .26), (0, -.08, .2, .05)):
            slab(g, rim, M @ AT((x + dx) * r, 0, (z + dz - h / 2) * r), w * r, r * .16, h * r, .02)


PLAIN = dict(post="Red", tim="RedD", wall="Wht", low="wall")


# ================================================================ 주막
def inn(g):
    s = T.SIZE["Inn"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    st = dict(post="Red", tim="RedD", wall="Wht", low="board", band="Teal")
    base(g, W, D, F, 3.2, 10)
    z = body(g, bays, D, F, H, ("win", "win", "door", "win", "win"), ("win", "wall", "wall", "wall", "win"), ("win", "wall"), st, tiers=1)
    giwa(g, 0, 0, z, 2 * W + 11, 2 * D + 10, 8, 1, 1.6, wall=(W, D))
    u = z + 4.6                                                                                       # 다락 누마루: 사방이 트이고 초롱이 줄지어 걸렸다
    bx(g, "RedD", -12.4, 12.4, -6.4, 6.4, u - 3.4, u - .5)
    for i in range(13):
        bx(g, ("Pl", "PlD")[i % 2], -13 + 2 * i, -11.05 + 2 * i, -7, 7, u - .5, u + .02 * (i % 2))
    for x in (-12, -4, 4, 12):
        for y in (-6, 6):
            post(g, x, y, u, u + 8, .5)
            bracket(g, x, y, u + 8.7, 1, .8)
    for y in (-6, 6):
        railing(g, -12, 12, y, u)
        band(g, -12.4, 12.4, y, u + 7.8)
    for q in (-1, 1):
        railing(g, -6, 6, q * 12, u, turn=PI / 2)
        band(g, -6, 6, q * 12, u + 7.8, turn=PI / 2)
    lattice(g, AT(0, 1.6, u), 15, 7.6, 12, 5, "RedD")
    giwa(g, 0, 0, u + 10.1, 34, 21, 7.4, .5, 1.6, wall=(12, 6))
    for x in (-9.6, -6.4, -2, 2, 6.4, 9.6):
        lantern(g, x, -7.6, u + 7.8, ("CRed", "CRed") if int(x * 5) % 2 else ("CRed", "COch"))
    for x in (-15.4, -8.4, 8.4, 15.4):
        lantern(g, x, -D - 3.4, F + H + 1.2, ("CRed", "COch"), 1.15, .8)
    jar(g, -13.6, -D - 6.4, -.4, 3.5, 8.2)                                                             # 큰 술독: 붉은 마름모 종이
    slab(g, "CRed", AT(-13.6, -D - 9.86, 1.8) @ RX(.02) @ RY(PI / 4) @ AT(0, 0, .6), 2.6, .16, 2.6, .05)
    jar(g, -19.2, -D - 5.4, -.4, 2.4, 5.4)
    jar(g, -18.6, -D - 9.6, -.4, 1.8, 3.8)
    lathe(g, "Och", AT(-13.6, -D - 6.4, 7.7) @ RX(.5) @ AT(.8, 0, .4), [(.9, 0), (1.3, .5), (1.4, 1.1)], 12)                 # 조롱박 바가지
    slab(g, "TimD", AT(13, -D - 3, F + H + 3.8), 1.1, 10, 1.1, .1)                                      # 내민 들보에 매단 큰 호리병
    C.tube(g, "Rope", I4, [V((13, -D - 7, F + H + 4)), V((13, -D - 7, F + H - .4))], .16, .16, 6)
    gourd(g, AT(13, -D - 7, F + H - 9), 1.0)
    K = AT(W + 5.4, 3, 0)                                                                             # 부엌 곁채와 굴뚝
    bx(g, "St", W + 1.4, W + 9.6, -3, 9, -1, 1.2)
    for a, b in ((-4, -6), (4, -6), (4, 6), (-4, 6)):
        post(g, W + 5.4 + a, 3 + b, 1.2, 9, .45)
    panel(g, K @ AT(0, -6, 1.2), 7, 7.6, "board", st)
    panel(g, K @ AT(4, 0, 1.2) @ RZ(PI / 2), 11, 7.6, "wall", st)
    panel(g, K @ AT(0, 6, 1.2) @ RZ(PI), 7, 7.6, "wall", st)
    giwa(g, W + 5.4, 3, 9, 17, 12, 4, 0, .5, yaw=PI / 2, wall=(6, 4))
    for i in range(7):
        slab(g, ("Bri", "BriR", "BriD")[i % 3], AT(W + 12, 7, -1 + i * 2.4), 3.4 - i * .16, 3.4 - i * .16, 2.4, .12)
    slab(g, "TileD", AT(W + 12, 7, 15.8), 4.2, 4.2, .7, .2)


# ================================================================ 약방
def herb(g):
    s = T.SIZE["Herb"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    st = dict(post="Tim", tim="TimD", wall="Grn", low="board", band="Tim", ends=("CGrn", "Och"), ms=("Tim", "TimL", "Tim"))
    base(g, W, D, F, 3, 10)
    z = body(g, bays, D, F, H, ("cab", "win", "door", "cab", "win"), ("wall",) * 5, ("win", "wall"), st, tiers=1)
    giwa(g, 0, 0, z, 2 * W + 11, 2 * D + 11, 10.4, .5, 1.8, wall=(W, D), gab="Grn", raft="TimD", teal="CGrn")
    y0 = -D - 9                                                                                       # 오른쪽 앞으로 내민 누마루: 약재 채반을 말린다
    for x in (8.4, 17.6):
        for y in (y0 - 4.4, y0 + 4.4):
            lathe(g, "StD", AT(x, y, -1), [(1.1, 0), (.8, 6.4)], 8)
            post(g, x, y, 5.6, 13.4, .5, "Tim")
            bracket(g, x, y, 14.2, 1, .8, 0, ("Tim", "TimL", "Tim"))
    for i in range(6):
        bx(g, ("Pl", "PlD")[i % 2], 7.6 + 1.8 * i, 9.34 + 1.8 * i, y0 - 5.2, y0 + 5.2, 5, 5.5)
    for y in (y0 - 4.6, y0 + 4.6):
        slab(g, "TimD", AT(13, y, 4.1), 11, .9, .9, .08)
        band(g, 8, 18, y, 13.2, "Tim", "CGrn", "Och")
    railing(g, 8.4, 17.6, y0 - 4.6, 5.5, "Tim", 3, 0, "CGrn")
    for q in (8.2, 17.8):
        railing(g, y0 - 4.4, y0 + 4.4, -q, 5.5, "Tim", 3, PI / 2, "CGrn")
        band(g, y0 - 4.6, y0 + 4.6, -q, 13.2, "Tim", "CGrn", "Och", turn=PI / 2)
    giwa(g, 13, y0 + .6, 15, 17, 16.4, 6.6, .5, 1.3, wall=(4.6, 4.6), yaw=PI / 2, gab="Grn", raft="TimD", teal="CGrn")
    for i, (x, y) in enumerate(((10.6, y0 - 2.6), (15.2, y0 - 2.4), (12.8, y0 + 1.4), (15.8, y0 + 2.4))):               # 채반
        for k in range(3):
            lathe(g, ("TimL", "Rope")[k % 2], AT(x, y, 5.6 + k * 1.3), [(1.9, 0), (2.1, .3), (1.8, .34)], 14)
            lathe(g, ("HbA", "HbC", "HbB")[(i + k) % 3], AT(x, y, 5.9 + k * 1.3), [(1.7, 0), (1.3, .26), (.4, .36)], 9)
            for a in range(3):
                C.tube(g, "TimD", I4, [V((x + 1.7 * math.cos(a * 2.1), y + 1.7 * math.sin(a * 2.1), 5.6 + k * 1.3)), V((x + 1.7 * math.cos(a * 2.1), y + 1.7 * math.sin(a * 2.1), 6.9 + k * 1.3))], .08, .08, 4)
    for i in range(15):                                                                               # 처마 밑 약초 다발
        x = -20.5 + i * 1.75
        if abs(x) > 4 or 1:
            bundle(g, x, -D - 3.7, F + H + 1.5, i, 1.05)
    x, y = -11.4, -D - 8                                                                               # 큰 약탕기: 벽돌 화덕 위, 종이 덮개를 끈으로 묶었다
    for i in range(10):
        a = rad(i * 36 + 90)
        if i not in (0,):
            slab(g, ("BriR", "Bri", "BriD")[i % 3], AT(x, y, -1) @ RZ(a) @ AT(3.3, 0, 0), 1.5, 2.1, 3.4, .14)
    lathe(g, "Hot", AT(x, y, -.2), [(2.4, 0), (2.2, 1.2), (.6, 1.7)], 10)
    lathe(g, "Cer", AT(x, y, 2.2), [(2.0, 0), (3.5, .9), (4.0, 2.7), (3.3, 4.4), (2.3, 5.1), (2.3, 5.6), (2.6, 5.9)], 22)
    lathe(g, "CWht", AT(x, y, 8.0), [(2.75, -.7), (2.8, 0), (2.3, .5), (.8, .8)], 16)
    lathe(g, "CRed", AT(x, y, 7.6), [(2.7, 0), (2.92, .16), (2.7, .32)], 16)
    C.tube(g, "Cer", I4, [V((x - 3.6, y, 5.0)), V((x - 5.6, y - .6, 5.7)), V((x - 7.0, y - 1, 6.0))], .75, .95, 10)
    C.tube(g, "Cer", I4, [V((x + 3.2, y, 6)), V((x + 4.6, y - .3, 7.0)), V((x + 5.2, y - .5, 7.9))], .8, .5, 10)
    x, y = -19.6, -D - 6                                                                              # 약절구
    lathe(g, "St", AT(x, y, -.6), [(1.7, 0), (1.9, .5), (1.1, 1.2), (1.3, 2.0), (2.3, 3.6), (2.3, 4), (1.8, 4), (1.4, 3.2)], 14)
    C.tube(g, "TimL", I4, [V((x, y, 2.8)), V((x + 1.5, y - .5, 7))], .5, .34, 8)


# ================================================================ 잡화 저자
def store(g):
    s = T.SIZE["Store"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    st = dict(post="Tim", tim="TimD", wall="Wht", low="board", band="COch", ends=("CRed", "CBlu"), ms=("Tim", "Och", "Tim"), dan=0)
    base(g, W, D, F, 2.2, 9, steps=2)
    z = body(g, bays, D, F, H, ("win", "win", "door", "win", "win"), ("wall", "win", "wall", "win", "wall"), ("wall", "win"), st, tiers=0)
    giwa(g, 0, 0, z, 2 * W + 8, 2 * D + 9, 8.6, 0, .9, wall=(W, D), raft="TimD", teal="COch")
    M4 = (("CRed", "CWht"), ("COch", "CWht"), ("CBlu", "CWht"), ("CGrn", "CWht"))
    goods = random.Random(12)
    for i, (a, b) in enumerate(((-21.6, -13.2), (-12.8, -4.6), (4.6, 12.8), (13.2, 21.6))):                                # 좌판 넷: 층층이 놓은 물건
        awning(g, a, b, -D - .7, F + H - .6, 7, 2.6, M4[i])
        x, w = (a + b) / 2, b - a - 1
        for k, (y, h) in enumerate(((-D - 5.8, 2.4), (-D - 4.0, 3.7), (-D - 2.2, 5.0))):
            slab(g, ("Pl", "PlD")[k % 2], AT(x, y, h), w, 1.9, .3, .05)
            slab(g, "TimD", AT(x, y - .8, -.6), w, .3, h + .6, .04)
            for j in range(5):
                q = x - w / 2 + w * (j + .5) / 5
                kk = (i * 3 + j + k) % 6
                if i == 0:                                                                           # 옹기와 그릇
                    jar(g, q, y, h + .3, .62 + .1 * (kk % 3), 1.2 + .3 * (kk % 2), ("Ong", "Cer", "OngD")[kk % 3], kk % 2 == 0)
                elif i == 1:                                                                         # 옷감 두루마리
                    lathe(g, ("CRed", "CBlu", "CGrn", "COch", "CWht", "CRed")[kk], AT(q, y - .7, h + .85) @ RX(-PI / 2), [(.55, 0), (.55, 1.5)], 10)
                    lathe(g, ("CBlu", "COch", "CWht", "CRed", "CGrn", "CWht")[kk], AT(q + .1, y - .7, h + 1.8) @ RX(-PI / 2), [(.42, 0), (.42, 1.5)], 10)
                elif i == 2:                                                                         # 채소·곡식 바구니
                    lathe(g, "Rope", AT(q, y, h + .3), [(.6, 0), (.85, .7), (.9, .8)], 10)
                    for m in range(5):
                        lathe(g, ("HbA", "HbC", "Och")[(kk + m) % 3], AT(q + goods.uniform(-.4, .4), y + goods.uniform(-.4, .4), h + .85), [(.1, 0), (.36, .24), (.1, .56)], 6)
                else:                                                                                # 갓·부채·등
                    if kk % 2:
                        lathe(g, "Blk", AT(q, y, h + .3), [(.95, 0), (.95, .06), (.46, .1), (.4, .9), (.1, .94)], 14)
                    else:
                        slab(g, ("CRed", "COch", "CGrn")[kk % 3], AT(q, y, h + .3), 1.1, .9, .9, .16)
                        slab(g, "Rope", AT(q, y, h + .3), .2, .94, .96, .03)
    for x in (-17.4, -8.8, 8.8, 17.4):
        lantern(g, x, -D - 4.4, F + H - 2.4, ("COch", "CRed"), .9, .5)
    P = AT(0, -D - 2, 0)                                                                              # 솟을 현관과 큰 부채 간판
    for q in (-1, 1):
        post(g, q * 5, -D - 4.6, .4, F + H + 1.6, .55, "Tim")
        slab(g, "TimD", AT(q * 5, -D - 2.4, F + H + .6), .9, 5, .9, .06)
    band(g, -5.4, 5.4, -D - 4.6, F + H + 1.4, "COch", "CRed", "CBlu")
    giwa(g, 0, -D - 1.2, F + H + 2.6, 15.6, 12, 4.6, 0, .5, wall=(4, 3), yaw=0, raft="TimD", teal="COch")
    zf, yf, R = F + H + 9.4, -D - 5.6, 9.4
    bx(g, "TimD", -4.2, 4.2, yf + .3, yf + 1.2, zf - 5.6, zf - 4.6)
    for q in (-3.6, 3.6):
        slab(g, "TimD", AT(q, yf + .8, zf - 7.6), .6, .6, 5, .05)
    n = 15
    for i in range(n):                                                                               # 접부채: 한 살마다 꺾인 종이
        a, b = rad(14 + 152 * i / n), rad(14 + 152 * (i + 1) / n)
        m = (a + b) / 2
        q = lambda u, r, y: V((math.cos(u) * r, yf + y, zf - 4 + math.sin(u) * r))                     # noqa: E731,B023
        for u, v, ya, yb in ((a, m, 0, -.5), (m, b, -.5, 0)):
            C.loft(g, "CWht" if 4 <= i <= 10 else "CRed", I4, [[q(u, R * .42, ya + o), q(u, R, ya + o), q(v, R, yb + o), q(v, R * .42, yb + o)] for o in (0, .22)])
            C.loft(g, "COch", I4, [[q(u, R * .94, ya + o), q(u, R * 1.02, ya + o), q(v, R * 1.02, yb + o), q(v, R * .94, yb + o)] for o in (-.06, .28)])
    for i in range(n + 1):
        a = rad(14 + 152 * i / n)
        C.tube(g, "TimD" if i in (0, n) else "Tim", I4, [V((0, yf + .3, zf - 4)), V((math.cos(a) * R * 1.03, yf + .3, zf - 4 + math.sin(a) * R * 1.03))], .26 if i in (0, n) else .14, .3 if i in (0, n) else .12, 5)
    lathe(g, "Br", AT(0, yf - .3, zf - 4) @ RX(-PI / 2), [(.7, 0), (.7, .9)], 12)
    for k, (a, h, r) in enumerate(((70, .68, 1.0), (96, .74, 1.3), (118, .64, .8))):                      # 부채에 그린 꽃 세 송이
        c = V((math.cos(rad(a)) * R * h, yf - .62, zf - 4 + math.sin(rad(a)) * R * h))
        for j in range(5):
            slab(g, "CRed", AT(*c) @ RY(j * 1.257) @ AT(0, 0, r * .3), r * .7, .12, r * .8, .2)


# ================================================================ 대장간
def smith(g):
    s = T.SIZE["Smith"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    st = dict(post="Chr", tim="ChrD", wall="WhtG", low="stone", band="Chr", ends=("FeD", "BrD"), dan=0)
    base(g, W, D, F, 2, 9, ("StD", "St", "Bri"), 1)
    z = body(g, bays, D, F, H, ("win", "win", "door", "win", "wall"), ("wall",) * 5, ("wall", "wall"), st, .7, 0)
    giwa(g, 0, 0, z, 2 * W + 9, 2 * D + 10, 10, 0, .8, ("Blk", "BlkD"), (W, D), gab="ChrD", raft="ChrD", teal="FeD")
    bx(g, "ChrD", -8, 8, -3, 3, z + 7, z + 11.6)                                                        # 연기 빠지는 솟은 지붕
    for i in range(7):
        for q in (-1, 1):
            slab(g, "Chr", AT(-7 + i * 2.33, q * 3.1, z + 8.6) @ RX(q * .5), 2.2, .3, 2.6, .04)
    giwa(g, 0, 0, z + 11.4, 21, 11, 4, 0, .4, ("Blk", "BlkD"), (7, 3), gab="ChrD", raft="ChrD", teal="FeD")
    x, y = -W - 8, 0                                                                                  # 가마: 벽돌을 돌려 쌓은 큰 굴뚝, 아궁이에 불
    rows = [(7.6, 0), (7.6, 5), (7.2, 9), (5.6, 13), (4.4, 17), (3.7, 23), (3.3, 30), (3.1, 37)]
    lathe(g, "BriD", AT(x, y, -1), [(r - .4, h + (0 if i == 0 else 1)) for i, (r, h) in enumerate(rows)], 16)
    h, k = 0, 0
    while h < 37:
        r = next(a + (b - a) * (h - p) / (q - p) for (a, p), (b, q) in zip(rows, rows[1:]) if h <= q)
        n = max(9, round(2 * PI * r / 2.6))
        for i in range(n):
            a = 2 * PI * (i + .5 * (k % 2)) / n
            face = abs((a - 3 * PI / 2 + PI) % (2 * PI) - PI) * r
            if h < 8 and face < 3.2 or (i * 5 + k * 3) % 11 == 0:
                continue
            slab(g, ("BriR", "Bri", "BriR", "BriD", "BriR")[(i * 2 + k) % 5], AT(x, y, h - .5) @ RZ(a) @ AT(r - .3, 0, 0), .9, 2 * PI * r / n - .12, 1.42, .1)
        h, k = h + 1.5, k + 1
    for h, r in ((10.6, 7), (24, 4.2), (36.8, 3.9)):
        lathe(g, "FeD", AT(x, y, h), [(r - .5, 0), (r, .1), (r, .9), (r - .5, 1)], 20)
    slab(g, "Hot", AT(x, y - 6.6, .6), 4.4, .6, 5, .8)
    for q in (-1, 1):
        slab(g, "St", AT(x + q * 3.3, y - 7.4, -1), 1.7, 2.2, 7, .2)
    for i in range(7):
        a = rad(20 + 140 * i / 6)
        slab(g, ("St", "StD")[i % 2], AT(x, y - 7.4, 5.6) @ RY(PI / 2 - a) @ AT(0, 0, 2.7), 1.5, 2.2, 1.7, .15)
    C.tube(g, "Fe", I4, [V((x + 6, y + 3, 7)), V((-W + 1, y + 3, 7.8))], 1.5, 1.5, 12)
    L = V((15.6, -D - 8.4, 0))                                                                        # 큰 모루와 망치
    lathe(g, "TimD", AT(*L) @ AT(0, 0, -1), [(3.9, 0), (3.6, 1), (3.4, 3.4)], 14)
    lathe(g, "FeD", AT(*L), [(3.7, 1.2), (3.75, 1.3), (3.7, 1.8)], 16)
    Q = AT(*L) @ AT(0, 0, 2.4) @ RZ(.35)
    C.loft(g, "Fe", Q, [[V((a * w, b * d, h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, d, h in ((3, 2, 0), (2.8, 1.8, .7), (1.5, 1.1, 1.5), (1.5, 1.1, 2.3), (3.2, 1.5, 3.1), (3.4, 1.6, 3.4), (3.4, 1.6, 5))])
    C.loft(g, "Fe", Q, [[V((e, b * d, 4.2 + a * h)) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))] for e, d, h in ((3.3, 1.5, .8), (5, 1.1, .7), (6.6, .5, .5), (7.4, .1, .3))])
    slab(g, "Hot", Q @ AT(-1.2, -.1, 5) @ RZ(.3), 4.2, .7, .3, .1)
    N = Q @ AT(.6, .2, 5) @ RY(-.5)
    C.tube(g, "TimL", Q, [V((3.6, .6, 6.6)), V((-7.4, 1.4, 12.6))], .42, .5, 9)
    slab(g, "FeD", Q @ AT(3.2, .6, 5.2) @ RY(.5) @ AT(0, 0, 0), 2.4, 2.4, 4.4, .3)
    del N
    for i in range(5):                                                                                # 벽에 기댄 칼날
        x = 6 + i * 2.2
        C.loft(g, ("Fe", "FeD")[i % 2], AT(x, -D - 1.6, F) @ RX(-.16), [[V((a * w, b * .16, h)) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))] for w, h in ((.2, 0), (.5, 2.4), (.62, 6 + i % 3 * .7), (.03, 8 + i % 3 * .7))])
    slab(g, "Chr", AT(10.4, -D - 1.3, F + 4.4), 11.4, .7, .5, .06)


# ================================================================ 전장(은행)
def bank(g):
    s = T.SIZE["Bank"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    st = dict(post="FeD", tim="ChrD", wall="Bri", low="stone", band="Chr", ends=("Br", "FeD"), dan=0, floor=("StL", "St", "StD"))
    base(g, W, D, F, 3.4, 10, ("Bri", "St", "BriD"))
    body(g, bays, D, F, H, ("brick", "door", "brick"), ("brick",) * 3, ("brick", "brick"), st, .8, 0)
    z = F + H + 1.2
    for x in (-W, W):                                                                                 # 귀돌
        for y in (-D, D):
            for i in range(8):
                slab(g, ("StL", "St")[i % 2], AT(x, y, F + H * i / 8), 2.6 if i % 2 else 3.2, 3.2 if i % 2 else 2.6, H / 8 - .06, .14)
    for x in (-9, 9):                                                                                 # 높은 쇠창살 창
        panel(g, AT(x, -D - .5, F + 8.4), 4.2, 3.6, "bars", st)
        slab(g, "StL", AT(x, -D - .7, F + 7.8), 5.4, 1.4, .6, .1)
        slab(g, "StL", AT(x, -D - .7, F + 12), 5.4, 1.4, .8, .1)
    dw, dh = T.DOOR
    for q in (-1, 1):                                                                                 # 쇠 문틀과 못
        slab(g, "Fe", AT(q * (dw / 2 + .9), -D - .5, F), 1.3, 1.5, dh + 1.8, .12)
        for i in range(6):
            lathe(g, "Br", AT(q * (dw / 2 + .9), -D - 1.2, F + 1 + i * 1.6) @ RX(PI / 2), [(.3, 0), (.24, .2), (.06, .28)], 8)
    slab(g, "Fe", AT(0, -D - .5, F + dh + .6), dw + 3, 1.5, 1.2, .12)
    giwa(g, 0, 0, z, 2 * W + 11, 2 * D + 11, 7.6, 1, 1.5, wall=(W, D), raft="ChrD", teal="BrD")
    u = z + 4.4                                                                                       # 위층: 낮은 금고탑
    bx(g, "BriD", -10, 10, -7, 7, u - 3, u + 7)
    for sd in range(4):
        L, d = (10, 7) if sd % 2 == 0 else (7, 10)
        for i in range(8):
            for j in range(9):
                if (i * 3 + j * 5) % 7 and not (2 < i < 7 and abs(-L + 2 * L * (j + .5) / 9) < 2.6):
                    slab(g, ("Bri", "BriR", "BriD")[(i + j) % 3], RZ(PI / 2 * sd) @ AT(-L + 2 * L * (j + .5 * (i % 2) + .25) / 9.3, -d - .1, u - .6 + i * .95), 2 * L / 9.4 - .1, .5, .86, .05)
        panel(g, RZ(PI / 2 * sd) @ AT(0, -d - .3, u + 1.8), 4.4, 3.6, "bars", st)
    for x in (-10, 10):
        for y in (-7, 7):
            slab(g, "St", AT(x, y, u - 3), 1.9, 1.9, 10.4, .16)
    slab(g, "Chr", AT(0, 0, u + 6.8), 21.6, 15.6, 1, .1)
    giwa(g, 0, 0, u + 7.6, 30, 24, 7.4, .5, 1.6, wall=(10, 7), raft="ChrD", teal="BrD")
    coin(g, AT(0, -D - 6.4, z + 5.6) @ RX(-.06), 5.6)                                                    # 큰 엽전
    for q in (-1, 1):
        slab(g, "FeD", AT(q * 3.4, -D - 5.2, z - 1), .8, .8, 6, .08)
        slab(g, "FeD", AT(q * 3.4, -D - 2.6, z + 2) @ RX(-.2), .7, 6, .7, .08)
    for q in (-1, 1):                                                                                 # 문 양옆의 엽전 꾸러미
        C.tube(g, "CRed", I4, [V((q * 6.6, -D - 4.6, F + H)), V((q * 6.6, -D - 4.6, F + 2.2))], .16, .16, 6)
        for i in range(9):
            coin(g, AT(q * 6.6, -D - 4.6, F + 3.6 + i * 1.12) @ RZ(.5 * i) @ RX(PI / 2 + .1 * (-1) ** i), 1.25) if i % 3 == 1 else lathe(g, ("Br", "BrD")[i % 2], AT(q * 6.6, -D - 4.6, F + 3.4 + i * 1.12), [(1.2, 0), (1.25, .1), (1.25, .5), (1.2, .6)], 14)
        slab(g, "CRed", AT(q * 6.6, -D - 4.6, F + .4), .5, .5, 2.6, .1)


# ================================================================ 척수관
def spine(g):
    s = T.SIZE["Spine"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    st = dict(post="ChrD", tim="ChrD", wall="WhtG", low="stone", band="Chr", ends=("RedD", "FeD"), ms=("Chr", "RedD", "ChrD"), cross=True)
    base(g, W, D, F, 3.4, 11, ("StD", "Bri", "St"))
    z = body(g, bays, D, F, H, ("bars", "high", "door", "high", "bars"), ("wall",) * 5, ("high", "high"), st, .74, 2)
    BL = ("Blk", "BlkD")
    giwa(g, 0, 0, z, 2 * W + 12, 2 * D + 12, 10.6, .5, 2.2, BL, (W, D), gab="ChrD", raft="ChrD", teal="RedD")
    y = -D - 7                                                                                        # 앞으로 내민 문루
    for q in (-1, 1):
        post(g, q * 6.4, y, .4, F + H + 1, .7, "ChrD")
        bracket(g, q * 6.4, y, F + H + 1.8, 2, .9, 0, st["ms"])
        slab(g, "Chr", AT(q * 6.4, (y - D) / 2, F + H + .2), 1, 7, 1, .06)
    band(g, -7, 7, y, F + H + .8, "Chr", "RedD", "FeD")
    giwa(g, 0, y + 2.6, F + H + 4.2, 23, 17, 7, .5, 1.6, BL, (6, 4.4), gab="ChrD", raft="ChrD", teal="RedD", yaw=0)
    B = AT(0, y - 6.6, F + H + 8.6)                                                                    # 엇건 당파와 그물 두른 둥근 방패
    for q in (-1, 1):
        trident(g, B @ AT(0, q * .4, 0) @ RY(q * .72) @ AT(0, 0, -9), 16, 1.25)
    lathe(g, "ChrD", B @ AT(0, -.6, 0) @ RX(PI / 2), [(4.4, 0), (4.4, .7), (3.6, 1.1)], 24)
    lathe(g, "Fe", B @ AT(0, -.5, 0) @ RX(PI / 2), [(4.7, 0), (4.8, .5), (4.3, 1.0), (4.2, .9)], 24)
    lathe(g, "RedD", B @ AT(0, -1.5, 0) @ RX(PI / 2), [(1.5, 0), (1.3, .8), (.3, 1.2)], 14)
    for i in range(-3, 4):
        for q in (-1, 1):
            L = math.sqrt(max(0, 4.1 ** 2 - (i * 1.15) ** 2))
            C.tube(g, "Rope", B @ AT(0, -1.8, 0) @ RY(q * PI / 4), [V((i * 1.15, 0, -L)), V((i * 1.15, -.2, 0)), V((i * 1.15, 0, L))], .12, .12, 5)
    slab(g, "ChrD", AT(0, y - 5.6, F + H + 3.4), 1.4, 1.4, 6, .1)
    slab(g, "ChrD", AT(0, y - 3, F + H + 4.2), 1.2, 6, 1.1, .1)
    for q in (-1, 1):                                                                                 # 거마창
        for x in (13, 20.4):
            K = AT(q * x, -D - 9.4, 0)
            C.tube(g, "ChrD", K, [V((-3.4, 0, 2.4)), V((3.4, 0, 2.4))], .46, .46, 8)
            for i in range(5):
                for e in (-1, 1):
                    a = K @ AT(-2.8 + 1.4 * i, 0, 2.4) @ RX(e * .8)
                    C.tube(g, "Chr", a, [V((0, 0, -3.7)), V((0, 0, 3))], .26, .22, 6)
                    lathe(g, "Fe", a @ AT(0, 0, 3), [(.28, 0), (.24, .5), (.02, 1.7)], 6)
        for i in range(3):                                                                            # 우리 칸 앞 쇠사슬
            pass
        lantern(g, q * 9.4, -D - 3.8, F + H + .4, ("CRed", "Blk"), 1.2, .8)


# ================================================================ 플레인 지부
def guild(g):
    s = T.SIZE["Guild"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    BU = ("Blue", "BlueD")
    st = dict(post="Tim", tim="TimD", wall="Wht", low="stone", band="CBlu", ends=("Och", "CWht"), ms=("CBlu", "Och", "Tim"))
    base(g, W, D, F, 3.4, 12)
    z = body(g, bays, D, F, H, ("win", "win", "door", "win", "win"), ("win", "wall", "wall", "wall", "win"), ("win", "win"), st, .68, 1)
    giwa(g, 0, 0, z, 2 * W + 11, 2 * D + 11, 10, 1, 1.9, BU, (W, D), raft="TimD", teal="CBlu")
    u = z + 6.2                                                                                       # 망루: 위에 등대처럼 큰 등
    for lv, (w, d, h) in enumerate(((8, 7, 9), (6.2, 5.4, 8.4))):
        bx(g, "TimD", -w - .6, w + .6, -d - .6, d + .6, u - 2.6, u)
        for x in (-w, 0, w):
            for y in (-d, d):
                post(g, x, y, u, u + h, .5, "Tim")
        if lv == 0:
            for sd in range(4):
                L, q = (w, d) if sd % 2 == 0 else (d, w)
                panel(g, RZ(PI / 2 * sd) @ AT(0, -q, u), 2 * L - .8, h, "wall" if sd == 0 else "win", st)
        else:
            for sd in range(4):
                L, q = (w, d) if sd % 2 == 0 else (d, w)
                railing(g, -L, L, -q, u, "Tim", 3, PI / 2 * sd, "CBlu")
            slab(g, "Br", AT(0, 0, u), 4, 4, .8, .2)
            slab(g, "Glow", AT(0, 0, u + .8), 3.4, 3.4, 4.6, .5)
            for q in range(4):
                slab(g, "BrD", RZ(PI / 2 * q + PI / 4) @ AT(2.5, 0, u + .6), .4, .4, 5.2, .05)
            slab(g, "Br", AT(0, 0, u + 5.4), 4.2, 4.2, .7, .2)
        for y in (-d, d):
            band(g, -w, w, y, u + h - .3, "CBlu", "Och", "CWht")
        for x in (-w, w):
            band(g, -d, d, x, u + h - .3, "CBlu", "Och", "CWht", turn=PI / 2)
        giwa(g, 0, 0, u + h + .8, 2 * w + 9, 2 * d + 9, 6 if lv == 0 else 7.4, 1, 1.4, BU, (w, d), raft="TimD", teal="CBlu")
        u += h + 5.4
    zb = z + 14.6                                                                                     # 큰 깃발 둘과 별 표식
    star = lambda M, r: [C.loft(g, "Och", M, [[V((0, y, 0)), V((math.cos(a) * r * k, y, math.sin(a) * r * k)), V((math.cos(a + PI / 8) * r * .3, y, math.sin(a + PI / 8) * r * .3))] for y in (0, .18)]) or C.loft(g, "Och", M, [[V((0, y, 0)), V((math.cos(a - PI / 8) * r * .3, y, math.sin(a - PI / 8) * r * .3)), V((math.cos(a) * r * k, y, math.sin(a) * r * k))] for y in (0, .18)]) for i in range(8) for a, k in ((PI / 4 * i, 1 if i % 2 == 0 else .62),)]      # noqa: E731
    slab(g, "CBlu", AT(0, -8, zb - 8.4), 7.2, .24, 8.6, .04)
    star(AT(0, -8.32, zb - 4.2), 3.1)
    for q in (-1, 1):
        x, y = q * 15.4, -D - 7
        slab(g, "St", AT(x, y, -1), 3.4, 3.4, 2.4, .3)
        C.tube(g, "TimD", I4, [V((x, y, 0)), V((x, y, 27))], .42, .3, 8)
        lathe(g, "Br", AT(x, y, 27), [(.5, 0), (.8, .5), (.5, 1.2), (.04, 2.4)], 10)
        slab(g, "TimD", AT(x, y - .5, 25), 6.4, .4, .4, .05)
        P = [(-3, 25), (-3, 11), (0, 8.6), (3, 11), (3, 25)]
        C.loft(g, "CBlu", I4, [[V((x + a, y - .8 + o - .25 * math.sin(b * .4), b)) for a, b in P] for o in (0, .16)])
        slab(g, "CWht", AT(x, y - .98, 12.6), 6.1, .3, .5, .04)
        star(AT(x, y - 1.25, 19), 2.5)
        lantern(g, q * 8, -D - 3.6, F + H + .6, ("CBlu", "CWht"), 1.2, .8)
    K = AT(-11.6, -D - 7.4, 0)                                                                         # 의뢰 게시판
    for q in (-1, 1):
        post(g, -11.6 + q * 0, -D - 7.4, 0, .1, .1) if 0 else slab(g, "TimD", K @ AT(q * 4.6, 0, -1), .9, .9, 10, .1)
    slab(g, "PlD", K @ AT(0, .1, 2.6), 9, .4, 5.4, .06)
    for i, (x, zz, w, h) in enumerate(((-3, 5.2, 1.7, 2.2), (-.8, 4.9, 1.9, 2.6), (1.4, 5.5, 1.5, 1.9), (3.3, 5, 1.4, 2.4), (-2.6, 3, 2.1, 1.7), (.2, 2.9, 1.5, 1.7), (2.6, 3, 2.2, 1.6))):
        slab(g, "Pap", K @ AT(x, -.2, zz) @ RY(.04 * (-1) ** i), w, .1, h, .02)
        slab(g, "CRed", K @ AT(x, -.28, zz + h - .4), .24, .14, .24, .04)
    giwa(g, -11.6, -D - 7.4, 8.8, 13, 5.4, 2.6, 0, .4, BU, (4, 1), pitch=1.3, raft="TimD", teal="CBlu")


# ================================================================ 궁
def palace(g):
    s = T.SIZE["Palace"]
    W, D, F, H, bays = s["W"], s["D"], s["F"], s["H"], s["bays"]
    BU = ("Blue", "BlueD")
    st = dict(post="Red", tim="RedD", wall="Wht", low="board", band="Teal", ends=("Och", "CRed"), cross=True, floor=("StL", "St", "StL"))
    for k, (o, z0, z1) in enumerate(((13, 0, 2.7), (8.4, 2.7, 5.4))):                                       # 월대 두 단
        w, d = W + o, D + o
        for sd in range(4):
            L, q = (w, d) if sd % 2 == 0 else (d, w)
            n = round(L / 2.6)
            for i in range(n):
                slab(g, ("St", "StL", "StD", "St")[(i * 3 + k + sd) % 4], RZ(PI / 2 * sd) @ AT(-L + 2 * L * (i + .5) / n, -q + .9, z0 - (1 if k == 0 else 0)), 2 * L / n - .06, 1.8, z1 - z0 - .6 + (1 if k == 0 else 0), .14)
            slab(g, "StL", RZ(PI / 2 * sd) @ AT(0, -q + 1.3, z1 - .6), 2 * L + .6, 3, .6, .12)
            for a, b in ((-L + .6, -9 if sd == 0 else L - .6), *(((9, L - .6),) if sd == 0 else ())):            # 돌난간
                m = max(1, round((b - a) / 6))
                for i in range(m + 1):
                    x = a + (b - a) * i / m
                    slab(g, "StL", RZ(PI / 2 * sd) @ AT(x, -q + .8, z1), .9, .9, 3, .12)
                    lathe(g, "St", RZ(PI / 2 * sd) @ AT(x, -q + .8, z1 + 3), [(.5, 0), (.62, .4), (.3, 1), (.05, 1.3)], 8)
                slab(g, "St", RZ(PI / 2 * sd) @ AT((a + b) / 2, -q + .8, z1 + 1.9), b - a, .5, .5, .08)
        bx(g, "St", -w + 2, w - 2, -d + 2, d - 2, z1 - .9, z1 - .05)
        n = 4
        for i in range(n):
            slab(g, ("StL", "St")[i % 2], AT(0, -d - (n - i - .5) * 1.3, z0 - 1), 16, 1.9, 1 + (z1 - z0) * (i + 1) / (n + 1), .1)
        for q in (-1, 1):
            C.loft(g, "StL", AT(q * 8.7, 0, 0), [[V((x, -d + .3, z0 - 1)), V((x, -d - n * 1.3 - .4, z0 - 1)), V((x, -d - n * 1.3 - .4, z0 + .6)), V((x, -d + .3, z1 + .5))] for x in (-.7, .7)])
    G = type("Up", (), {})                                                                            # noqa: F841
    base2 = F - 5.4
    for side in range(4):
        L, q = (W + 3.4, D + 3.4) if side % 2 == 0 else (D + 3.4, W + 3.4)
        n = round(L / 2.4)
        for i in range(n):
            slab(g, ("StL", "St")[(i + side) % 2], RZ(PI / 2 * side) @ AT(-L + 2 * L * (i + .5) / n, -q + 1.3, 5.3), 2 * L / n - .06, 2.6, base2, .1)
    bx(g, "St", -W - 1.6, W + 1.6, -D - 1.6, D + 1.6, 5.3, F - .1)
    for i in range(3):
        slab(g, ("StL", "St", "StL")[i], AT(0, -D - 3.4 - (2.5 - i) * 1.2, 5), 14, 1.8, .3 + base2 * (i + 1) / 4, .1)
    z = body(g, bays, D, F, H, ("win", "win", "win", "door", "win", "win", "win"), ("wall", "wall", "win", "wall", "win", "wall", "wall"), ("win", "win", "win"), st, 1.0, 3)
    giwa(g, 0, 0, z, 2 * W + 18, 2 * D + 18, 13, 1, 3.0, BU, (W, D), pitch=1.9)
    u = z + 8.4                                                                                        # 위층
    w, d = 26, 9.4
    bx(g, "RedD", -w, w, -d, d, u - 4, u + .4)
    ub = (-26, -17.4, -8.7, 0, 8.7, 17.4, 26)
    for x in ub:
        for y in (-d, d):
            post(g, x, y, u, u + 8.4, .8)
            bracket(g, x, y, u + 9.2, 2, .95)
    for a, b in zip(ub, ub[1:]):
        for y, t in ((-d, 0), (d, PI)):
            lattice(g, AT((a + b) / 2, y, u + 1.6) @ RZ(t), b - a - 1.6, 6.4, 9, 6, "RedD", cross=True)
            slab(g, "Teal", AT((a + b) / 2, y, u), b - a - 1.6, .7, 1.6, .05)
        for y in (-d, d):
            band(g, a, b, y, u + 8.2)
    for q in (-1, 1):
        lattice(g, AT(q * w, 0, u + 1.6) @ RZ(q * PI / 2), 2 * d - 1.6, 6.4, 14, 6, "RedD", cross=True)
        slab(g, "Teal", AT(q * w, 0, u), .7, 2 * d - 1.6, 1.6, .05)
        band(g, -d, d, q * w, u + 8.2, turn=PI / 2)
    for y in (-d, d):
        slab(g, "Wht", AT(0, y * .98, u + 9.2), 2 * w - .5, .5, 2.6, .02)
    giwa(g, 0, 0, u + 11.6, 2 * w + 17, 2 * d + 17, 13, .46, 2.8, BU, (w, d), pitch=1.9)
    for x in (-32.5, -21.5, -10.5, 10.5, 21.5, 32.5):
        lantern(g, x, -D - 4.6, F + H + 1.2, ("CRed", "COch"), 1.5, .8)
    slab(g, "TimD", AT(0, -D - 2.6, F + H - 2.4) @ RX(.18), 13, .7, 4.6, .1)                                 # 현판: 꽃 문장
    slab(g, "Blk", AT(0, -D - 3.0, F + H - 1.9) @ RX(.18), 11.6, .6, 3.6, .06)
    for x in (-3.8, 0, 3.8):
        c = AT(x, -D - 3.4, F + H - .3) @ RX(.18)
        for j in range(5):
            slab(g, "Br", c @ RY(j * 1.257) @ AT(0, 0, .3), .8, .3, 1.1, .2)
        lathe(g, "CRed", c @ RX(PI / 2), [(.4, 0), (.3, .3)], 8)


# ================================================================ 문·담
def gate(g):
    """성문: 세 칸, 가운데로 지나간다(폭 12 · 높이 11). 원점 = 바닥 가운데"""
    for x in (-13, -6.6, 6.6, 13):
        for y in (-3.4, 3.4):
            post(g, x, y, 0, 12.4, .72)
            bracket(g, x, y, 13.2, 1, .95)
    for q in (-1, 1):
        for i in range(4):
            for j in range(3):
                slab(g, ("St", "StD", "StL")[(i + j * 2) % 3], AT(q * (7.6 + 2.2 * j), 0, i * 1.5 - (1 if i == 0 else 0)), 2.1, 3.4, 1.44 + (1 if i == 0 else 0), .14)
        slab(g, "Wht", AT(q * 9.8, 0, 6), 5.6, .8, 6.4, .02)
        slab(g, "RedD", AT(q * 9.8, 0, 9), 5.8, 1, .5, .05)
        for y in (-3.4, 3.4):
            band(g, min(q * 6.6, q * 13), max(q * 6.6, q * 13), y, 12.2)
        band(g, -3.4, 3.4, q * 13, 12.2, turn=PI / 2)
        for i in range(5):                                                                            # 안으로 열어 젖힌 널문
            slab(g, ("Red", "RedD")[i % 2], AT(q * 6.0, .8 + i * 1.12, .3), .5, 1.08, 10.4, .05)
        for z in (2.6, 8):
            slab(g, "FeD", AT(q * 5.7, 3, z), .3, 5.6, .7, .04)
    for y in (-3.4, 3.4):
        band(g, -6.6, 6.6, y, 12.2)
    for i in range(14):
        bx(g, ("Pl", "PlD")[i % 2], -13 + i * 1.857, -11.2 + i * 1.857, -3.4, 3.4, 13, 13.3)
    giwa(g, 0, 0, 15, 35, 16, 7, .5, 1.7, wall=(13, 3.4))
    for x in (-9.8, 9.8):
        lantern(g, x, -4.8, 13.4, s=1.2, rope=.6)


def gate_palace(g):
    """궁문: 돌 홍예 셋 위에 누각"""
    for q in range(-1, 3):                                                                            # 돌기둥 넷
        x = -12 + 12 * (q + .5) - .0
        for i in range(8):
            for y in (-3.4, 0, 3.4):
                slab(g, ("St", "StL", "StD")[(i * 2 + q + int(y)) % 3], AT((x - 0) * 1.32, y, i * 1.45 - (1 if i == 0 else 0)), 5.2 + (i % 2) * .3, 3.3, 1.4 + (1 if i == 0 else 0), .14)
    for x in (-15.8, 0, 15.8):
        for i in range(9):
            a = PI * (i + .5) / 9
            for y in (-3.6, 0, 3.6):
                slab(g, ("StL", "St")[i % 2], AT(x * 1.0, y, 7.6) @ RY(PI / 2 - a) @ AT(0, 0, 4.9), 2.0, 3.6, 2.0, .12)
    bx(g, "St", -27, 27, -5.2, 5.2, 13.6, 16)
    for s in (-1, 1):
        for i in range(18):
            slab(g, ("StL", "St", "StD")[(i * 2 + s) % 3], AT(-25.5 + 3 * i, s * 5.2, 13.4), 2.9, 1, 2.6, .12)
    for x in (-20, -10, 0, 10, 20):
        for y in (-3.6, 3.6):
            post(g, x, y, 16, 24, .6)
            bracket(g, x, y, 24.8, 1, .9)
    for s in (-1, 1):
        railing(g, -20, 20, s * 3.6, 16)
        railing(g, -3.6, 3.6, s * 20, 16, turn=PI / 2)
        for a in (-20, -10, 0, 10):
            band(g, a, a + 10, s * 3.6, 23.8)
        band(g, -3.6, 3.6, s * 20, 23.8, turn=PI / 2)
    giwa(g, 0, 0, 26.4, 52, 18, 8, .5, 2.2, ("Blue", "BlueD"), (20, 3.6))


def wall(g):
    """담 한 칸(길이 20): 막돌 굽 · 회벽 · 기와 갓"""
    for i in range(3):
        n = 6
        for j in range(n):
            slab(g, ("St", "StD", "StL")[(i * 2 + j) % 3], AT(-10 + 20 * (j + .5) / n, 0, i * 1.3 - (1 if i == 0 else 0)), 20 / n - .06, 2.4 - i * .1, 1.26 + (1 if i == 0 else 0), .16)
    slab(g, "Wht", AT(0, 0, 3.9), 20, 1.6, 3.6, .02)
    for x in (-10, -3.4, 3.4, 10):
        slab(g, "RedD", AT(max(-9.75, min(9.75, x)), 0, 3.9), .5, 1.8, 3.6, .04)
    giwa(g, 0, 0, 7.6, 20, 4.8, 2, 0, 0, ("Blue", "BlueD"), (9.9, .8), pitch=1.4)


KIT = dict(Pit_Inn=inn, Pit_Herb=herb, Pit_Store=store, Pit_Smith=smith, Pit_Bank=bank, Pit_Spine=spine, Pit_Guild=guild, Pit_Palace=palace, Pit_Gate=gate, Pit_GateP=gate_palace, Pit_Wall=wall)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    if "look" in sys.argv:
        import sanc_tower_kit as S
        n, out = sys.argv[-2:]
        q = 2.1 if n in ("Palace", "GateP") else 1.0
        S.whole = lambda g: KIT["Pit_" + n](g)
        S.VIEW = [(n + "_a", (46 * q, -78 * q, 34 * q), (0, 0, 14 * q), 34), (n + "_b", (-34 * q, -58 * q, 8 * q), (0, 0, 13 * q), 28)]
        S.look(out)
    else:
        A.ship(KIT, PREFIX, "PitKit")
