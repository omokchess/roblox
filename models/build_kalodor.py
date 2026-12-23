# -*- coding: utf-8 -*-
"""
build_kalodor.py — 칼로도르 건물 다시 짓기: 들어가지는 문, 살림이 찬 안, 손으로 무너뜨린 자리. (2026-12-23)

사용자: "건물 내부 퀄리티는 못해도 설원 수준", "입구 부분이 기둥으로 막힌 것도 있어", "디테일이 상당히 부족".
옛 틀(build_roman.py)은 신전 문 앞 기둥 사이가 1.8~3 이라 R6(폭 4)가 못 지나갔고 안이 비었다. 여기 판이 같은 이름으로 갈아 끼운다.
- 벽·바닥·계단·천장 = 로블록스 부품(part). 부딪히고 카메라도 막는다. 장식·지붕·가구 = 메시(부딪히지 않음), 큰 가구는 안 보이는 상자(hit).
- 문: 폭 8 이상·높이 9 이상, 문 앞 기둥 사이 7.8 이상. DOORS 에 적고 tools/kalodor_kit.py 가 스튜디오에서 막힘을 잰다.
단위 스터드, 원점 = 바닥 가운데, 앞 = -y. 가구는 kalodor_furn.py.
돌리는 법: blender -b -P models/build_kalodor.py [-- 이름 …]   → KalodorKit.fbx · KalodorKit.json · 미리보기(KAL_OUT)
"""
import json
import math
import os
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import hanok_lib as L  # noqa: E402
import kalodor_furn as F  # noqa: E402
import kalodor_halls as H  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_street as KS  # noqa: E402
import zfight_scan as Z  # noqa: E402
import kalodor_wares as W  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import ball, bx, candle, jar, lathe, log, rod  # noqa: E402

PI = math.pi
PARTS, DOORS, FURNS = [], [], []          # 지금 짓는 건물의 부품·문·놓은 가구
HALL = {"Oil_Lamp": H.candelabrum, "Chandelier": H.chandelier, "Altar": H.altar, "Lararium": H.lararium, "Tapestry": H.banner, "Rug": H.rug, "Basin": H.labrum, "Fireplace": H.hearth}      # 큰 건물 넷에서는 이 생김새로
IN_HALL = False


def hall(fn):
    """큰 건물 넷: 짓는 동안 put 이 HALL 의 생김새를 쓴다"""
    def build(g):
        global IN_HALL
        IN_HALL = True
        try:
            fn(g)
        finally:
            IN_HALL = False
    return build
# 가구의 부딪히는 상자: 폭, 깊이, 높이, 가운데 y
HIT = {"Counter": (11.4, 3, 3.4, 0), "Shelf_Goods": (8.2, 1.8, 9, -.85), "Scroll_Rack": (7.2, 1.8, 8.4, -.85), "Desk": (5.6, 2.7, 3, 0), "Chest": (4.1, 2.5, 2.4, 0),
       "Strongbox": (5, 2.6, 2, 0), "Vault_Door": (9.6, 1.6, 8.8, -.7), "Forge": (9, 5, 3.4, -2.5), "Anvil": (2.4, 1.6, 3.1, 0), "Weapon_Rack": (8, 1.6, 8.4, -.7),
       "Armor_Stand": (2.4, 2, 6.4, 0), "Grindstone": (1.8, 2.6, 3.6, 0), "Table_Long": (8, 2.8, 3, 0), "Table_Round": (3.6, 3.6, 2.9, 0), "Bed": (4, 6.8, 2.2, 0),
       "Wardrobe": (4.6, 2, 8.6, -.95), "Fireplace": (7.4, 2.9, 5.9, -1.4), "Bread_Oven": (6.2, 5.8, 5, 0), "Oil_Lamp": (1, 1, 5.4, 0), "Lararium": (4.6, 2, 8, -.95),
       "Altar": (6, 4, 3.9, 0), "Alchemy_Table": (6.6, 2.8, 3, 0), "Basin": (5, 5, 3.6, 0), "Sacks": (6.6, 2.6, 2.4, 0), "Notice": (6, .6, 7.4, 0), "Loom": (5, 1.6, 7, -.7),
       "Counter_Small": (4.4, 2.05, 3.4, 0), **{"Door_" + n: (w, .8, 10, 0) for n, w in (("Smithy", 8), ("Inn", 8), ("Herb", 8), ("Store", 8), ("Bank", 8), ("Shelter", 8), ("House", 10))}}
HIT.update(W.HITS)


# ---------------------------------------------------------------- 부품
def part(m, x0, x1, y0, y1, z0, z1, rz=0.0):
    """보이고 부딪히는 부품"""
    if x1 - x0 > .02 and y1 - y0 > .02 and z1 - z0 > .02:
        PARTS.append([m, *(round(v, 3) for v in ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)), round(math.degrees(rz), 2)])


def hit(x, y, z, w, d, h, rz=0.0):
    PARTS.append(["", *(round(v, 3) for v in (x, y, z + h / 2, w, d, h)), round(math.degrees(rz), 2)])


def door(g, x, y, z, w, h, face, t, label, room, kind="plank", **kw):
    """닫힌 문 한 틀 + 막이. DOORS = [x, y, z, 폭, 높이, 바라봄, 두께, 이름표, 방 상자[가운데 셋, 크기 셋]]. (x, y, z) = 문 밑·벽 두께 가운데, room = 벽 바깥 면 (x0, x1, y0, y1, z0, z1)"""
    DOORS.append([x, y, z, w, h, face, t, label, [round(v, 2) for v in [(room[i] + room[i + 1]) / 2 for i in (0, 2, 4)] + [room[i + 1] - room[i] for i in (0, 2, 4)]]])
    L.transformed(g, Matrix.Translation((x, y, z)) @ Matrix.Rotation(0 if face == "-y" else PI, 4, "Z"), F.door_leaf, w, h, kind, t=t, **kw)
    hit(x, y, z, w, .8, h)


def put(g, name, x, y, z=0.0, yaw=0.0, s=1.0, look=None):
    """yaw: 90 = 오른벽(+x)에 등을 댐, -90 = 왼벽. 책상·침대·탁자는 그냥 돌림. look = 같은 자리·부딪힘에 다른 생김새(kalodor_halls)"""
    if abs(yaw) == 90 and name not in ("Desk", "Bed", "Rug", "Table_Long", "Sacks"):
        yaw = -yaw
    look = look or HALL.get(name) if IN_HALL else look
    if look:
        L.transformed(g, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(s, 4), look)
    else:
        F.at(g, name, x, y, z, yaw, s)
    FURNS.append([name, x, y, z, yaw, s])
    if name in HIT:
        w, d, h, cy = HIT[name]
        a = math.radians(yaw)
        hit(x - math.sin(a) * cy * s, y + math.cos(a) * cy * s, z, w * s, d * s, h * s, a)


def wall(g, m, a, b, at, z0, H, t, holes=(), axis="x", trim="Travertine"):
    """a..b 벽. holes = [(가운데, 폭, 밑, 위)] — 밑 0 은 문. 구멍마다 돌 테와 홍예 자국"""
    def P(m_, u0, u1, v0, v1, w0, w1):
        part(m_, u0, u1, v0, v1, w0, w1) if axis == "x" else part(m_, v0, v1, u0, u1, w0, w1)

    def D(m_, u, v, z, w, d, h, **k):
        bx(g, m_, u, v, z, w, d, h, .05) if axis == "x" else bx(g, m_, v, u, z, d, w, h, .05)
    pos = a
    for c, w, lo, hi in sorted(holes):
        P(m, pos, c - w / 2, at - t / 2, at + t / 2, z0, z0 + H)
        P(m, c - w / 2, c + w / 2, at - t / 2, at + t / 2, z0 + hi, z0 + H)
        if lo:
            P(m, c - w / 2, c + w / 2, at - t / 2, at + t / 2, z0, z0 + lo)
            D(trim, c, at, z0 + lo - .3, w + 1.1, t + .8, .34)
        for s in (-1, 1):
            D(trim, c + s * (w / 2 + .28), at, z0 + lo, .6, t + .5, hi - lo)
        D(trim, c, at, z0 + hi, w + 1.6, t + .6, .8)
        D(trim, c, at, z0 + hi, .9, t + .9, 1.2)                                     # 쐐기돌
        pos = c + w / 2
    P(m, pos, b, at - t / 2, at + t / 2, z0, z0 + H)


def pane(g, x, y, z, w, h, axis="x", shut=0, lit=True):
    """창: 살·유리빛·덧문(shut = 열린 각도 쪽 ±1, 바깥 = -). (x, y) 벽 가운데, z = 창 밑"""
    def D(m, u, v, zz, ww, d, hh, rz=0.0):
        bx(g, m, x + u, y + v, zz, ww, d, hh, .04, rz=rz) if axis == "x" else bx(g, m, x + v, y + u, zz, d, ww, hh, .04, rz=-rz)
    hit(x, y, z, *((w, .6) if axis == "x" else (.6, w)), h)                                 # 창으로는 못 드나든다(들어가는 길은 문뿐)
    kind = "rect" if h > 6 else "dia"                                                        # 납틀 창(앞뒤 두 면). 네온 불빛 판은 쓰지 않는다
    L.transformed(g, Matrix.Translation((x, y, z)) @ Matrix.Rotation(0 if axis == "x" else PI / 2, 4, "Z"), W.glazing, w, h, kind, int(abs(x + y * 3)) % 7)
    if shut:
        for s in (-1, 1):
            D("Wood", s * (w * .75 + .3), shut * .95, z - .1, w * .48, .2, h + .2)
            for k in (.15, .5, .85):
                D("WoodLight", s * (w * .75 + .3), shut * 1.07, z + h * k - .1, w * .46, .1, .24)


def floor(g, x0, x1, y0, y1, z, kind="slab", hole=None):
    """바닥: slab = 두 빛깔 돌판(손으로 어긋난 줄눈), plank = 널, mosaic = 검은 띠 두른 바둑 무늬"""
    part("WoodLight" if kind == "plank" else "BasaltLight" if kind == "slab" else "Marble", x0, x1, y0, y1, z - 1, z)
    if kind == "plank":
        y, k = y0, 0
        while y < y1 - .1:
            w = min((1.25, 1.5, 1.1, 1.4)[k % 4], y1 - y)
            cut = x0 + (x1 - x0) * (.33, .62, .48, .2, .75)[k % 5]
            for a, b, m in ((x0, cut, "Wood"), (cut, x1, "WoodLight")):
                bx(g, m if (k + (a == x0)) % 3 else "Leather", (a + b) / 2, y + w / 2, z - .04, b - a - .08, w - .08, .1, .03)
            y, k = y + w, k + 1
        return
    n = 4.0 if kind == "slab" else 3.0
    nx, ny = max(1, round((x1 - x0) / n)), max(1, round((y1 - y0) / n))
    w, d = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            q = (i * 7 + j * 11 + i * j) % 9
            if kind == "slab":
                if q in (2,):                                                       # 빠진 판
                    continue
                m = ("Travertine", "BasaltLight", "MarbleDark", "BasaltLight", "Travertine", "Basalt")[q % 6]
            else:
                edge = i in (0, nx - 1) or j in (0, ny - 1)
                m = "Porphyry" if edge else ("MarbleDark" if (i + j) % 2 else "Marble")
            bx(g, m, x0 + (i + .5) * w, y0 + (j + .5) * d, z - .05, w - .1, d - .1, .1 + .012 * q, .03)


def ceiling(g, x0, x1, y0, y1, z, along="x", n=5, m="Wood"):
    """널 천장 + 들보. z = 천장 밑"""
    part("WoodLight", x0, x1, y0, y1, z, z + .5)
    for k in range(n):
        if along == "x":
            bx(g, m, (x0 + x1) / 2, y0 + (k + .5) * (y1 - y0) / n, z - .75, x1 - x0, .7, .8, .08)
        else:
            bx(g, m, x0 + (k + .5) * (x1 - x0) / n, (y0 + y1) / 2, z - .75, .7, y1 - y0, .8, .08)


def gable(g, cx, cy, z, W, D, H, along, spans=None, over=1.2, end=None, rib=1.7):
    """기와 박공. spans = 남은 지붕 토막 [(시작, 끝)](용마루 방향), 나머지는 서까래만 드러난다"""
    half, ln = (W / 2, D) if along == "y" else (D / 2, W)
    c0 = cy if along == "y" else cx
    a, L_ = math.atan2(H, half), math.hypot(half, H) + over
    lo, hi = c0 - ln / 2 - over, c0 + ln / 2 + over
    spans = spans or [(lo, hi)]

    def slab(m, s, v, dv, off, wid, t, up):
        zz = z + H / 2 + up
        v += s * .012                                                                  # 용마루에서 두 쪽이 겹치는 옆면이 반짝이지 않게
        if along == "y":
            g[m].obox(cx + s * (half / 2 + off * math.cos(a)), v, zz - off * math.sin(a), wid, dv, t, ry=s * a)
        else:
            g[m].obox(v, cy + s * (half / 2 + off * math.cos(a)), zz - off * math.sin(a), dv, wid, t, rx=-s * a)
    for s in (-1, 1):
        v = lo + .8
        while v < hi:                                                                  # 서까래(온 길이)
            slab("Wood", s, v, .5, 0, L_, .5, 0)
            v += 3.1
        for i, (p, q) in enumerate(spans):
            slab("Tile", s, (p + q) / 2, q - p, 0, L_, .5, .5)
            k = max(1, round((q - p) / rib))
            for j in range(k):
                short = (.0, .5, .15, .9, .3)[(j * 3 + i) % 5] if (j in (0, k - 1) and len(spans) > 1) else 0
                slab("Tile" if (j + i) % 4 else "PlasterRed", s, p + (j + .5) * (q - p) / k, .5, -short, L_ - short * 2, .34, .85)
            slab("Terracotta", s, (p + q) / 2, q - p + .05, L_ / 2 - .2, .5, .7, .5)          # 처마 끝 기와
    for p, q in spans:
        k = max(1, round((q - p) / 1.5))
        for j in range(k):
            v, dv = p + (j + .5) * (q - p) / k, (q - p) / k - .1
            g["Terracotta"].obox(*((cx, v) if along == "y" else (v, cy)), z + H + .95, *((1.1, dv) if along == "y" else (dv, 1.1)), .6, rx=.05 if along == "y" else 0, ry=0 if along == "y" else .05)
    if end:
        for v in (c0 - ln / 2, c0 + ln / 2):
            R.prism(g[end], [((cx if along == "y" else cy) - half, z), ((cx if along == "y" else cy) + half, z), ((cx if along == "y" else cy), z + H)], v - .5, v + .5, axis="y" if along == "y" else "x")


def hip(g, cx, cy, z, W, D, H):
    """모임지붕 + 기왓등 + 귀마루"""
    R.hip_roof(g, cx, cy, z, W, D, H, over=1.4)
    x, y, r = W / 2 + 1.4, D / 2 + 1.4, abs(W - D) / 2
    tops = [(cx - r, cy), (cx + r, cy)] if W >= D else [(cx, cy - r), (cx, cy + r)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = tops[(sx > 0) if W >= D else (sy > 0)]
            rod(g, "Terracotta", (cx + sx * x, cy + sy * y, z + .8), (t[0], t[1], z + H + .8), .4, seg=6)
    rod(g, "Terracotta", (*tops[0], z + H + .8), (*tops[1], z + H + .8), .45, seg=6)
    mn = min(x, y)
    for s in (-1, 1):                                                                 # 네 비탈의 기왓등
        for ax, ln, dp in (("x", x, y), ("y", y, x)):
            k = int(ln * 2 / 2.0)
            for j in range(k):
                u = -ln + (j + .5) * 2 * ln / k
                reach = min(1, (ln - abs(u)) / mn)
                if reach < .12:
                    continue
                e, i_ = dp, dp - mn * reach
                p0 = (cx + u, cy + s * e, z + .85) if ax == "x" else (cx + s * e, cy + u, z + .85)
                p1 = (cx + u, cy + s * i_, z + .85 + H * reach) if ax == "x" else (cx + s * i_, cy + u, z + .85 + H * reach)
                R.seg_box(g["Tile" if j % 4 else "PlasterRed"], p0, p1, .5, .3)
    for s in (-1, 1):
        bx(g, "Wood", cx, cy + s * (y - .5), z - .5, 2 * x, .5, .7, .06)
        bx(g, "Wood", cx + s * (x - .5), cy, z - .5, .5, 2 * y, .7, .06)


def stairs(g, cx, yf, top, w, n, tread, m="Marble", cheek=None):
    """앞(-y)으로 내려가는 계단. 디딤마다 코를 낸다"""
    rise = top / n
    for i in range(n):
        y0 = yf - (n - i) * tread
        part(m, cx - w / 2, cx + w / 2, y0, yf, rise * i, rise * (i + 1) - .02)
        bx(g, m, cx, y0 + .2, rise * (i + 1) - .22, w + .2, .7, .24, .06)
    if cheek:
        for s in (-1, 1):
            x = cx + s * (w / 2 + 1.5)
            part(cheek, x - 1.5, x + 1.5, yf - n * tread - .6, yf, 0, top - .4)
            bx(g, "Marble", x, yf - (n * tread + .6) / 2, top - .4, 3.5, n * tread + 1.2, .5, .1)


def col(g, x, y, z, h, r, order="tuscan", m="Marble", cap=None, broken=False):
    """기둥 + 부딪히는 상자. broken 이면 위가 부러져 있다"""
    if broken:
        lathe(g, m, x, y, z, [(r * 1.5, 0), (r * 1.5, r * .4), (r * 1.15, r * .8), (r, r), (r * .97, h)], 14)
        for k in range(5):
            a = 2 * PI * k / 5 + x
            bx(g, m, x + r * .5 * math.cos(a), y + r * .5 * math.sin(a), z + h - .3, r * .8, r * .7, r * (.5 + .3 * (k % 3)), .12, rz=a, rx=.2)
    else:
        R.column(g, x, y, z, h, r, order, m, cap, flutes=r > 1.6)
    hit(x, y, z, r * 2.1, r * 2.1, h)


def krater(g, m, x, y, z, s=1.0):
    """굽 있는 큰 단지: 홈 새긴 배 · 물결 띠 · 말린 손잡이 둘 · 월계 띠. 높이 약 5.2 s"""
    lathe(g, m, x, y, z, [(r * s, h * s) for r, h in ((1.0, 0), (1.05, .18), (.62, .34), (.4, .62), (.46, .74), (.36, .86), (.7, 1.1), (1.3, 1.7), (1.62, 2.5), (1.66, 2.9), (1.5, 3.3), (1.16, 3.6), (1.06, 3.8), (1.12, 4.4), (1.34, 4.85), (1.5, 4.95), (1.5, 5.1), (1.3, 5.12), (1.0, 4.5))], 24)
    trim = "Gold" if m == "Bronze" else "Bronze"
    for h, r in ((2.62, 1.66), (3.02, 1.65), (3.78, 1.08)):
        W.torus(g, trim, W.mat(x, y, z + h * s, 0), r * s, .05 * s, 32, 6)
    M = Matrix.Translation((x, y, z)) @ Matrix.Scale(s, 4)
    for k in range(20):                                                              # 배의 볼록한 골과 두 띠 사이 월계 잎
        Q = M @ C.RZ(2 * PI * k / 20)
        C.tube(g, m, Q, C.curve([(.62, 0, 1.1), (1.1, 0, 1.54), (1.42, 0, 2.02), (1.58, 0, 2.5)], 2), .05, .13, 6)
        for e in (-1, 1):
            C.leaf(g, trim, Q @ C.front(0, -1.66, 2.82) @ C.RZ(e * .5), .5, .2, .02, .08, 4)
    for e in (-1, 1):                                                                # 손잡이: 배에서 솟아 입술에서 말린다
        C.tube(g, trim, M, C.curve([(e * r, 0, h) for r, h in ((1.5, 3.0), (2.05, 3.12), (2.34, 3.7), (2.24, 4.5), (1.9, 5.0), (1.56, 5.06), (1.5, 4.84), (1.68, 4.8))], 4), .13, .09, 8)
        for h in (3.0,):
            H.fan(g, trim, M @ C.RZ(e * PI / 2) @ C.front(0, -1.68, 2.9), 0, 0, 0, .5, -PI / 2, 5)


def statue(g, m, s, x, y, z, plinth=3.0, arm=0.0, pm="MarbleDark"):
    """대좌에 놓인 손잡이 둘 달린 큰 단지(2026-12-23 석상 전부 없앰: 분위기와 안 맞음)"""
    w = 4.4 * s
    hit(x, y, z, w, w, plinth)
    L.transformed(g, Matrix.Translation((x, y, z)), H.urn_stand, w, plinth, pm)
    krater(g, m, x, y, z + plinth, s)


def rubble(g, pts, m="Brick"):
    """부스러기: (x, y, z, 크기, 돌림)"""
    for i, (x, y, z, s, r) in enumerate(pts):
        bx(g, (m, "Travertine", "BasaltLight")[i % 3], x, y, z - .1, s, s * .75, s * .5, .1, rx=.15 * ((i % 3) - 1), rz=math.radians(r))


def quoins(g, W, D, z0, z1, m="Travertine", h=1.5):
    """모서리 귓돌(번갈아 긴 쪽이 바뀐다)"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            z, k = z0, 0
            while z < z1 - .4:
                a, b = (2.3, 1.4) if k % 2 else (1.4, 2.3)
                bx(g, m, sx * (W / 2 - a / 2 + .95), sy * (D / 2 - b / 2 + .95), z + .06, a, b, min(h, z1 - z) - .12, .08)
                z, k = z + h, k + 1


def sign(g, x, y, z, icon):
    """벽에서 앞으로 내민 간판(벽면 y, 바깥 -y)"""
    rod(g, "Iron", (x, y, z), (x, y - 4.2, z), .1, seg=6)
    rod(g, "Iron", (x, y, z - 1.4), (x, y - 1.6, z - .05), .07, seg=6)
    for yy in (-1.6, -3.6):
        rod(g, "Iron", (x, y + yy, z), (x, y + yy, z - .5), .04, seg=5)
    bx(g, "Wood", x, y - 2.6, z - 3.3, .24, 2.9, 2.8, .06)
    for zz in (-3.35, -.72):
        bx(g, "Bronze", x, y - 2.6, z + zz, .32, 3.1, .22, .04)
    for s in (-1, 1):
        X = x + s * .16
        if icon == "bread":
            g["Bread"].obox(X, y - 2.6, z - 1.95, .1, 1.7, .9, rx=.1)
            for k in (-.45, 0, .45):
                g["Leather"].obox(X + s * .05, y - 2.6 + k, z - 1.9, .06, .1, .7, rx=.4)
        elif icon == "bed":
            g["Linen"].obox(X, y - 2.5, z - 2.2, .1, 1.9, .4)
            g["Bronze"].obox(X, y - 3.5, z - 1.95, .1, .16, 1.1)
            g["Linen"].obox(X, y - 3.2, z - 1.85, .12, .5, .3)
        else:
            R.sphere(g["Bronze"], X, y - 2.6, z - 1.95, .1, 8, 5, .8)


def awning(g, x, y, z, w, d, ms=("Fabric", "Linen"), drop=1.3):
    """줄무늬 차양(벽면 y 에서 앞으로 d)"""
    n = max(3, round(w / 1.2))
    a = math.atan2(drop, d)
    for k in range(n):
        u = x - w / 2 + (k + .5) * w / n
        g[ms[k % 2]].obox(u, y - d / 2, z - drop / 2, w / n, math.hypot(d, drop), .12, rx=a)
        R.prism(g[ms[k % 2]], [(u - w / n / 2, z - drop + .02), (u + w / n / 2, z - drop + .02), (u, z - drop - .7)], y - d - .05, y - d + .05)
    rod(g, "Wood", (x - w / 2, y - d, z - drop - .02), (x + w / 2, y - d, z - drop - .02), .1, seg=6)
    for s in (-1, 1):
        rod(g, "Iron", (x + s * (w / 2 - .2), y, z - 2.6), (x + s * (w / 2 - .2), y - d + .2, z - drop - .1), .06, seg=6)


# ================================================================ 신전
@hall
def temple_ignus(g):
    PH, HT = 5.0, 30.0
    Z = PH + .05
    part("MarbleWall", -24, 24, -30, 42, 0, PH - .02)
    for z, k in ((0, 1.2), (PH - .7, .8)):
        for s in (-1, 1):
            bx(g, "MarbleDark", s * (24 + k / 2), 6, z, k, 72 + 2 * k, .7, .1)
            bx(g, "MarbleDark", 0, 6 + s * (36 + k / 2), z, 48, k, .7, .1)
    stairs(g, 0, -30, PH, 36, 10, 1.4, cheek="MarbleDark")
    for s in (-1, 1):                                                                # 볼 위 큰 단지
        statue(g, "Bronze", .72, s * 19.5, -38, PH, 2.4, .4)
    # 현관: 가운데를 넓게(기둥 사이 16)
    for x, y in ((-21.4, -27), (-14.6, -27), (-9.8, -27), (9.8, -27), (14.6, -27), (21.4, -27), (-21.4, -19)):
        H.column(g, x, y, PH, HT, 1.9, fine=False)
        hit(x, y, PH, 4, 4, HT)
    C.attic(g, "Marble", 21.4, -19, PH, 1.9)
    C.fluted(g, "Marble", 21.4, -19, PH + 1.7, PH + 17, 1.9, 1.76, 20, 2.6)              # 부러진 채 선 기둥
    hit(21.4, -19, PH, 4, 4, 17)
    # 셀라 벽
    wall(g, "MarbleWall", -21, 21, -12, PH, HT, 3, [(0, 11, 0, 18)], trim="Gold")
    door(g, 0, -12, PH, 11, 18, "-y", 3, "이그너스 신전", (-21, 21, -13.5, 42, PH - 1, PH + 42), "bronze", post="Bronze", sill="MarbleDark")
    part("MarbleWall", -21, 21, 39, 42, PH, PH + HT)
    for s in (-1, 1):
        part("MarbleWall", *sorted((s * 18, s * 21)), -10.5, 39, PH, PH + HT)
        for y in (-4, 6, 16, 26, 36):                                                # 바깥 붙은 반기둥
            R.column(g, s * 21, y, PH, HT, 1.5, "corinthian", "MarbleWall")
    # ---- 안벽: 밑돌 · 색돌 허리판 · 돌림띠 · 벽화 · 띠 · 처마돌림
    TOP = 21.9                                                                       # 안 기둥 들보와 이어지는 높이
    RED, INK, OCH = "PlasterRed", "Soot", "PlasterOchre"
    walls = {-1: ((1, RED, H.t_tripod, 0), (11, INK, H.t_volcano, 1), (21, OCH, H.t_wreath, 3), (31, RED, H.t_torches, 2)),
             1: ((1, INK, H.t_lamp, 1), (11, RED, H.t_sun, 3), (21, OCH, H.t_forge, 2), (31, INK, H.t_krater, 0))}
    for s in (-1, 1):
        face = "-x" if s > 0 else "+x"
        u = lambda y: -y * s                                                         # 벽면 좌표의 가로
        M = H.wm(s * 18, 0, Z, face)
        a, b = sorted((u(-10.5), u(39)))
        at = lambda y, z=0.0: H.wm(s * 18, y, Z + z, face)
        H.run(g, "MarbleDark", M, a, b, 0, H.BASE, -1, -1)
        H.run(g, "Marble", M, a, b, 3.5, H.RAIL, -1, -1)
        H.crown(g, "Marble", M, a, b, 28.6, orn="Gold")
        H.run(g, "Marble", M, a, b, TOP, H.ARCHI, -1, -1)
        H.dentils(g, "Marble", M @ C.T(0, 0, .2), a + .4, b - .4, TOP + 1.12, .2, .26, .2, .26)
        for y in (-4, 6, 16, 26, 36):
            H.pilaster(g, at(y), 2.2, TOP, .55, capm="Gold", base="MarbleDark")
            H.pilaster(g, at(y, TOP + 1.54), 1.7, 28.6 - TOP - 1.54, .4, fl=3, cap=1.1)
        for k, (y, ground, theme, top) in enumerate(walls[s]):
            low = (s, y) in ((-1, 21), (1, 11))                                       # 앞에 사당이 서는 칸: 문장을 위로
            H.dado(g, at(y, 1.24), 7.4, 2.26, k + (s > 0) * 2)
            H.fresco(g, at(y, 4.3), 7.1, 13.6, ground, theme, k + (s > 0), None if not low else 9.2, 1.35 if not low else 1.15, top)
            q = at(y, 19.75)                                                          # 벽화 위 띠: 칸마다 다른 돋을새김
            H.pnl(g, "MarbleDark", q, 0, 0, 7.1, 2.3, .06)
            C.frame(g, "Marble", q, 7.2, 2.4, .16, .12)
            if k % 2:
                H.vine(g, "Gold", q @ C.T(0, 0, .06), 6.4, 2.0, 4, .05)
            else:
                H.palmettes(g, "Gold", q, -3.2, 3.2, -.62, .06, 1.3, 1.28)
            q = at(y, 26)                                                             # 맨 윗단: 얕은 틀과 둥근 장식
            C.frame(g, "Marble", q, 7.2, 3.5, .2, .14)
            K_ = (H.t_wreath, H.t_sun)[(k + (s > 0)) % 2]
            H.disc(g, "PlasterRed", q, 0, 0, 1.3, 0, .06)
            H.hoop(g, "Gold", q, 0, 0, 1.3, .08, .06)
            KS.rosette(g, "Gold", q @ C.T(0, 0, .06), 1.0, 8) if K_ is H.t_sun else H.flam(g, "Gold", q @ C.T(0, -.72, .06), .74, .08)
        for y, w in ((-8, 4.4),):                                                       # 문 쪽 짧은 벽: 가지 촛대
            H.dado(g, at(y, 1.24), w - .3, 2.26, 1)
            H.fresco(g, at(y, 4.3), w - .3, 13.6, INK if s < 0 else RED, None, 2, top=3)
            H.stalk(g, at(y, 4.3), 0, 2.6, 12.2, .11, 1)
            H.flam(g, "Copper", at(y, 16.6) @ C.T(0, 0, .11), .34)
    # 문벽 안쪽(기둥 뒤): 벽걸이 둘과 처마돌림
    M = H.wm(0, -10.5, Z, "+y")
    for s in (-1, 1):
        a, b = sorted((s * 6.3, s * 18))
        e = (0, -1) if s > 0 else (-1, 0)
        H.run(g, "MarbleDark", M, a, b, 0, H.BASE, *e)
        H.run(g, "Marble", M, a, b, 3.5, H.RAIL, *e)
        H.dado(g, M @ C.T(s * 12.2, 1.24, 0), 9.6, 2.26, 2)
        C.frame(g, "Travertine", M @ C.T(s * 12.2, 12.8, 0), 9.4, 16.4, .24, .14)
        H.pnl(g, "PlasterRed", M, s * 12.2, 12.8, 9.2, 16.2, .06)
        C.frame(g, "FabricGold", M @ C.T(s * 12.2, 12.8, .06), 8.4, 15.4, .06, .05)
        put(g, "Tapestry", s * 12.2, -10.44, Z + 7.2, 180, 1.3)
    H.run(g, "Marble", M, -18, 18, TOP, H.ARCHI, -1, -1)
    H.crown(g, "Marble", M, -18, 18, 28.6, orn="Gold")
    H.vine(g, "Gold", M @ C.T(0, 20.2, 0), 11, 2.2, 5, .06)
    for x in (-13.2, -4.4, 4.4, 13.2):
        C.frame(g, "Marble", M @ C.T(x, 26, 0), 7.6, 3.5, .2, .14)
    # ---- 바닥: 가운데 원·마름모 색돌, 양옆 바둑, 기둥 줄 따라 반암 띠
    part("Marble", -18, 18, -13.5, 39, PH - .95, Z)
    mid = lambda x, y: abs(x) < 3 or (abs(x) < 4 and 21 < y < 27)
    H.tiles(g, -9.2, 9.2, -10.4, 29.4, Z, 4.6, ("Marble", "MarbleDark", "Porphyry", "BasaltLight"), "원·겹네모·마름모", mid)
    H.tiles(g, -3.2, 3.2, -10.4, 21.4, Z, 3.2, ("MarbleDark", "MarbleDark", "Porphyry", "Porphyry"), "민판")
    for s in (-1, 1):
        H.tiles(g, *sorted((s * 12.9, s * 17.7)), -10.4, 38.6, Z, 2.4, ("Marble", "MarbleDark", "Porphyry", "BasaltLight"), "민판")
        H.strip(g, "Porphyry", *sorted((s * 9.3, s * 9.75)), -10.4, 29.4, Z)
        H.strip(g, "Porphyry", *sorted((s * 12.35, s * 12.8)), -10.4, 38.6, Z)
        H.tiles(g, *sorted((s * 9.85, s * 12.25)), -10.4, 29.4, Z, 2.4, ("Travertine", "Travertine", "BasaltLight", "Porphyry"), "마름모")
        H.tiles(g, *sorted((s * 8.4, s * 12.25)), 29.6, 38.6, Z, 2.4, ("Marble", "MarbleDark", "Porphyry", "BasaltLight"), "민판")
    for y in (-3, 7, 17, 27):                                                        # 안 기둥 두 줄
        for s in (-1, 1):
            H.column(g, s * 11, y, PH, 22, 1.15, cm="Gold", fl=18)
            hit(s * 11, y, PH, 2.4, 2.4, 22)
    for s in (-1, 1):
        H.beam(g, (s * 11, -10.4), (s * 11, 30), PH + 22, 2.0, side=0)
        H.console(g, "Marble", H.wm(s * 11, -10.5, PH + 22, "+y"), 1.7, 2.4, 1.7)
    L.transformed(g, Matrix.Translation((0, 5.4, Z + .03)), H.runner, 30, 5.0)
    put(g, "Altar", 0, 24, PH + .1, 0, 1.0)
    # ---- 제단 뒤: 이 건물의 가장 센 볼거리. 불 단 · 큰 불 그릇 · 벽감과 청동 불꽃 후광
    for i, (w, d) in enumerate(((16, 9), (13, 7.4), (10, 6))):
        y = 38.6 - d
        part("Porphyry" if i % 2 else "MarbleDark", -w / 2, w / 2, y, 38.6, PH + i, PH + i + 1)
        q = H.wm(0, y, PH + i, "-y")
        H.run(g, "Marble", q, -w / 2, w / 2, .72, [(.0, 0), (.1, .05), (.18, .12), (.18, .24), (.1, .3), (0, .31)], 1, 1)
        for s in (-1, 1):
            H.run(g, "Marble", H.wm(s * w / 2, 38.6 - d / 2, PH + i, "+x" if s > 0 else "-x"), -d / 2, d / 2, .72, [(.0, 0), (.1, .05), (.18, .12), (.18, .24), (.1, .3), (0, .31)], *((1, 0) if s > 0 else (0, 1)))
        n = 7 - i
        for k in range(n):                                                           # 단 앞면의 꽃과 불꽃
            x = (k - (n - 1) / 2) * (w - 1.4) / n
            H.rose(g, "Gold", q @ C.T(x, .36, 0), .27, 7) if (k + i) % 2 else H.flam(g, "Gold", q @ C.T(x, .1, 0), .27, .07)
    T, yb = PH + 3, 35.4
    C.tier(g, "Marble", 0, yb, T, 4.6, 4.6, C.foot(.3, .6))
    lathe(g, "Bronze", 0, yb, T + .5, [(2.1, 0), (2.2, .1), (2.2, .3), (1.7, .46), (1.2, .7), (.86, 1.2), (.74, 1.9), (.8, 2.5), (1.1, 2.7), (1.1, 2.9), (.8, 3.1), (.9, 3.4)], 32)
    for k in range(12):
        C.acanthus(g, "Bronze", Matrix.Translation((0, yb, T + .8)) @ C.RZ(2 * PI * k / 12) @ C.T(0, -1.16, 0) @ C.RX(PI / 2 - .22), 1.5, .62, .4, .05, 6, 6)
    W.torus(g, "Gold", W.mat(0, yb, T + 3.3), 1.06, .13, 32, 8)
    KS.fire_bowl(g, 0, yb, T + 3.1, 3.4, 5.0, ribs=26, tongues=9, fire=1.75)
    for k in range(12):                                                              # 전을 따라 세운 불꽃 잎
        H.fan(g, "Gold", Matrix.Translation((0, yb, T + 7.95)) @ C.RZ(2 * PI * (k + .5) / 12) @ C.front(0, -3.42, 0), 0, 0, 0, .8, n=3, spread=1.0)
    g["LampPt"].box(0, 32.4, T + 12, .6, .6, .6)
    hit(0, yb, T, 5, 4, 14)
    BW = H.wm(0, 39, Z, "-y")                                                         # 뒷벽
    H.run(g, "MarbleDark", BW, 8.2, 18, 0, H.BASE, 0, -1)
    H.run(g, "MarbleDark", BW, -18, -8.2, 0, H.BASE, -1, 0)
    H.niche(g, BW, 7.7, 12.6, 3)
    H.nimbus(g, BW @ C.T(0, 12.6, .1), 7.0)
    L.transformed(g, Matrix.Translation((0, 39, Z)), H.aedicule, 9.9, 2.95, TOP, .92)
    for s in (-1, 1):
        hit(s * 9.9, 37.9, PH, 2.7, 2.2, TOP)
    for s in (-1, 1):                                                                 # 양옆 좁은 벽화와 윗단
        q = H.wm(s * 14.9, 39, Z, "-y")
        H.dado(g, q @ C.T(0, 1.24, 0), 5.2, 2.26, 1)
        H.run(g, "Marble", q, -3.1, 3.1, 3.5, H.RAIL, -1 if s < 0 else 0, -1 if s > 0 else 0)
        H.fresco(g, q @ C.T(0, 4.3, 0), 5.0, 13.6, RED, H.t_torches if s < 0 else H.t_lamp, 1, s=.95, top=0)
        C.frame(g, "Marble", q @ C.T(0, 19.75, 0), 5.0, 2.4, .16, .12)
        H.palmettes(g, "Gold", q, -2.2, 2.2, 19.1, 0, 1.3, 1.45)
        H.run(g, "Marble", q, -3.1 - (.9 if s > 0 else 0), 3.1 + (.9 if s < 0 else 0), TOP, H.ARCHI, -1 if s < 0 else 0, -1 if s > 0 else 0)
    H.crown(g, "Marble", BW, -18, 18, 28.6, orn="Gold")
    for x, y in ((-6, 26), (6, 26), (-6, 1), (6, 1)):
        put(g, "Oil_Lamp", x, y, PH + .1, 0, 1.25)
    for x, y in ((-17.2, 21), (17.2, 11)):
        put(g, "Lararium", x, y, PH + .1, 90 if x > 0 else -90, 1.0)
    for s in (-1, 1):                                                                  # 문 옆 구석: 기름 항아리 받침
        L.transformed(g, Matrix.Translation((s * 15.4, -8.4, PH + .1)), H.oil_store)
        hit(s * 15.4, -8.4, PH, 3.4, 2.4, 3)
    # 지붕: 가운데 뒤가 뚫려 하늘빛이 떨어진다
    R.entablature(g, -23.6, 23.6, -29.6, -25, PH + HT, 5, "MarbleWall", frieze="MarbleDark")
    for s in (-1, 1):
        R.entablature(g, *sorted((s * 17.8, s * 23.6)), -25, 42, PH + HT - .03, 5, "MarbleWall", frieze="MarbleDark")
    for y in (-14, -4, 6, 16, 26, 36):
        bx(g, "Wood", 0, y, PH + HT + 1.2, 36, 1.3, 1.5, .1)
        for x in range(-15, 16, 6):
            bx(g, "Wood", x, y + 5, PH + HT + 2, .7, 9, .8, .06)
        for s in (-1, 1):                                                              # 들보 끝 까치발
            H.console(g, "WoodLight", H.wm(s * 17.8, y, PH + HT + 1.2, "-x" if s > 0 else "+x"), .9, 1.5, 1.5, False)
    R.pediment(g, 0, -29.6, -25, PH + HT + 5, 47, 11, "MarbleWall", tympanum="MarbleDark")
    gable(g, 0, 6, PH + HT + 5, 47, 70, 11, "y", [(-29, 7), (19, 42)])
    H.nimbus(g, H.wm(0, -29.1, PH + HT + 9.3, "-y"), 3.9, lite=True)
    H.cool(g)


def _temple_small(g, inside, label):
    PH, H = 3.0, 16.0
    part("Marble", -11, 11, -11, 21, 0, PH - .02)
    for z, k in ((0, .8), (PH - .5, .5)):
        for s in (-1, 1):
            bx(g, "MarbleDark", s * (11 + k / 2), 5, z, k, 32 + 2 * k, .5, .08)
            bx(g, "MarbleDark", 0, 5 + s * (16 + k / 2), z, 22, k, .5, .08)
    stairs(g, 0, -11, PH, 14, 6, 1.3, cheek=None)
    for s in (-1, 1):
        part("MarbleDark", *sorted((s * 7.2, s * 10)), -18.6, -11, 0, PH - .3)
        lathe(g, "Bronze", s * 8.6, -16.6, PH - .3, [(.7, 0), (.4, .4), (.3, 1.4), (1.1, 1.9), (1.2, 2.2)], 12)
        for k in range(3):
            lathe(g, "Glow", s * 8.6 + .3 * (k - 1), -16.6 + .2 * (k % 2), PH + 1.8, [(.2, 0), (.3, .4), (.01, 1.1 + .3 * k)], 6)
    for x in (-8.9, -5.1, 5.1, 8.9):                                                  # 가운데 사이 7.9
        col(g, x, -9, PH, H, 1.05, "ionic")
    wall(g, "Marble", -10, 10, -3, PH, H, 1.6, [(0, 8, 0, 11)], trim="MarbleDark")
    door(g, 0, -3, PH, 8, 11, "-y", 1.6, label, (-10, 10, -3.8, 20.6, PH - 1, PH + H), "bronze", post="Bronze", sill="MarbleDark")
    part("Marble", -10, 10, 19, 20.6, PH, PH + H)
    for s in (-1, 1):
        part("Marble", *sorted((s * 8.4, s * 10)), -2.2, 19, PH, PH + H)
        for y in (0, 6, 12, 18):
            bx(g, "MarbleDark", s * 10.1, y, PH, .5, 1.4, H, .08)
            bx(g, "MarbleDark", s * 8.3, y, PH, .4, 1.3, H - 1, .06)
        bx(g, "Porphyry", s * 8.3, 8.6, PH, .5, 21, 1.1, .08)
    floor(g, -8.4, 8.4, -3.8, 19, PH + .05, "mosaic")
    ceiling(g, -8.4, 8.4, -2.2, 19, PH + H - .5, "x", 5)
    R.entablature(g, -10.4, 10.4, -10.6, 21, PH + H, 2.6, "Marble", frieze="Porphyry")
    R.pediment(g, 0, -10.6, -7, PH + H + 2.6, 20.8, 5.2, "Marble", tympanum="MarbleDark")
    gable(g, 0, 5.2, PH + H + 2.6, 20.8, 31.4, 5.2, "y", end=None, over=.8)
    g["Gold"].hcyl(0, -11.0, PH + H + 4.5, 1.1, .3, axis="y", seg=14)
    inside(g, PH + .12)
    put(g, "Chandelier", 0, 7, PH + H - .5, 0, .9)


def temple_small(g):
    def inside(g, z):
        put(g, "Rug", 0, 4, z, 90, .75)
        part("Porphyry", -5, 5, 13, 19, z, z + .9)
        statue(g, "Marble", 1.0, 0, 16.4, z + .9, 1.6, .2)
        put(g, "Altar", 0, 8.8, z, 0, .55)
        put(g, "Lararium", -8.25, 8, z, -90, .9)
        put(g, "Lararium", 8.25, 8, z, 90, .9)
        for s in (-1, 1):
            put(g, "Oil_Lamp", s * 7.6, 18.2, z + 0, 0, 1.0)
            put(g, "Tapestry", s * 5.6, 18.9, z + 3, 0, .95)
            put(g, "Sacks", s * 6.1, -1.4, z, 180, .55)
    _temple_small(g, inside, "작은 신전")


def temple_archive(g):
    """둘째 작은 신전은 제국의 기록 보관소로 쓴다"""
    def inside(g, z):
        put(g, "Rug", 0, 7, z, 90, .8)
        for s in (-1, 1):
            put(g, "Scroll_Rack", s * 8.3, 3.2, z, 90 * s, .95)
            put(g, "Scroll_Rack", s * 8.3, 10.2, z, 90 * s, .95)
            put(g, "Oil_Lamp", s * 7.6, -1.4, z, 0, 1.0)
        put(g, "Desk", 0, 9.6, z, 90, 1.0)                                           # 책상은 세로로: 양옆 5, 뒤 4.5
        put(g, "Chest", -5.3, 17.9, z, 0, .8)
        put(g, "Strongbox", 5.3, 17.8, z, 0, .7)
        put(g, "Tapestry", 0, 18.9, z + 3, 0, 1.0)
        for x, y, k in ((-7.6, 14.7, 4), (7.6, 14.6, 6)):                               # 바닥에 쌓인 장부
            for i in range(k):
                bx(g, ("Leather", "Fabric", "FabricBlue", "Parchment")[i % 4], x, y, z + .3 * i, 1.3, 1.0, .28, .04, rz=.2 * math.sin(i * 2 + x))
    _temple_small(g, inside, "기록 보관소")


# ================================================================ 공공건물
@hall
def basilica(g):
    """바실리카: 신랑은 재판정(동쪽 끝 심판석), 측랑은 장터"""
    Z = 1.5
    part("BasaltLight", -47, 47, -31, 25, 0, Z - .02)
    stairs(g, 0, -31, Z, 62, 2, 1.4, "BasaltLight")
    hi = [(x, 4.5, 7, 14) for x in (-39, -26, 26, 39)]
    wall(g, "Brick", -45, 45, -22, Z, 18, 1.8, hi + [(-13, 4.5, 7, 14), (13, 4.5, 7, 14), (0, 10, 0, 13)])
    room = (-45.9, 45.9, -22.9, 22.9, Z - 1, Z + 36)
    door(g, 0, -22, Z, 10, 13, "-y", 1.8, "바실리카", room, "great")
    wall(g, "Brick", -45, 45, 22, Z, 18, 1.8, [(x, 4.5, 7, 14) for x in (-39, -26, -13, 13, 26, 39)] + [(0, 9, 0, 12)])
    door(g, 0, 22, Z, 9, 12, "+y", 1.8, "바실리카", room, "great")
    for s in (-1, 1):
        wall(g, "Brick", -21.1, 21.1, s * 45, Z, 18, 1.8, [(-14, 5, 7, 14), (14, 5, 7, 14)], axis="y")
        for y in (-14, 14):
            pane(g, s * 45, y, Z + 7, 5, 7, "y", s, lit=True)
    for x in (-39, -26, -13, 13, 26, 39):
        for y in (-22, 22):
            pane(g, x, y, Z + 7, 4.5, 7, "x", 1 if y > 0 else -1, lit=x not in (13, -39))
    quoins(g, 90, 44, Z, Z + 18)
    # ---- 바닥: 신랑은 큰 원·겹네모, 측랑은 마름모, 기둥 줄은 트래버틴
    F0 = Z + .05
    part("BasaltLight", -44.1, 44.1, -21.1, 21.1, F0 - 1, F0)
    H.tiles(g, -44.1, 44.1, -7.4, 7.4, F0, 4.9, ("Travertine", "MarbleDark", "Porphyry", "BasaltLight"), "겹네모·원·마름모", lambda x, y: x > 25 and abs(y) < 8)
    for s in (-1, 1):
        H.strip(g, "Porphyry", -44.1, 44.1, *sorted((s * 7.45, s * 7.8)), F0)
        H.tiles(g, -44.1, 44.1, *sorted((s * 7.85, s * 10.15)), F0, 3.0, ("Travertine", "Travertine", "BasaltLight", "BasaltLight"), "민판")
        H.strip(g, "Porphyry", -44.1, 44.1, *sorted((s * 10.2, s * 10.55)), F0)
        H.tiles(g, -44.1, 44.1, *sorted((s * 10.6, s * 21.1)), F0, 3.5, ("MarbleDark", "Travertine", "BasaltLight", "PlasterOchre"), "민판·마름모·민판")
    for x in (-36, -24, -12, 12, 24, 36):                                              # 신랑 기둥
        for y in (-9, 9):
            H.column(g, x, y, Z, 18, 1.3, "Travertine", "Marble", fl=18)
            hit(x, y, Z, 2.73, 2.73, 18)
    for y in (-9, 9):
        for a, b in ((-45, -9.4), (9.4, 45)) if y < 0 else ((-45, -9.4), (-9.4, 9.4), (9.4, 45)):
            part("Plaster", a, b, y - .7, y + .7, Z + 18, Z + 20)
        for a, b in ((-45, -30), (-30, 45)) if y > 0 else ((-45, 6), (16, 45)):
            wall(g, "Plaster", a, b, y, Z + 20, 9, 1.4, [(x, 3.5, 2, 7) for x in range(-39, 40, 9) if a + 2.4 < x < b - 2.4], trim="Travertine")
    part("Plaster", -9.4, 9.4, -9.7, -8.3, Z + 18, Z + 20)
    for s in (-1, 1):                                                                    # 기둥 위 들보(두 쪽 다 새김)와 높은 창 사이 벽기둥
        H.beam(g, (-44.3, s * 9), (44.3, s * 9), Z + 17.96, 1.56, m="Travertine", frieze="PlasterRed", h=2.08)
        for f in ((-1, 1)[s < 0],):
            M = H.wm(0, s * 8.3, Z, "+y" if f > 0 else "-y")
            spans = ((-44.1, 44.1),) if s > 0 else ((-44.1, -16), (-6, 44.1))              # 앞쪽 벽은 x 6~16 이 무너져 하늘이 보인다(벽면 좌표는 좌우가 뒤집힌다)
            for a, b in spans:
                H.run(g, "Travertine", M, a, b, 27.84, H.RAIL)
                H.run(g, "PlasterRed", M, a, b, 20.1, [(.05, 0), (.05, 1.1), (0, 1.12)])
            for k in range(-4, 5):
                x = k * 9 + 1.5 * 0 + 4.5
                if x < 44 and any(a + .8 < x < b - .8 for a, b in spans) and not (s > 0 and abs(-x + 30) < 1):
                    H.pilaster(g, M @ C.T(x, 20.1, 0), 1.3, 7.74, .3, "Travertine", "Bronze", fl=2, cap=1.1)
            for k in range(-4, 5):                                                       # 창 밑 띠의 꽃줄
                x = k * 9
                if any(a + 2.4 < x < b - 2.4 for a, b in spans):
                    H.swag(g, M @ C.T(x, 20.05, .05), -1.7, 1.7, .95, .5, .02, k)
    for x in (-45, 45):
        part("Plaster", x - .7, x + .7, -8.3, 8.3, Z + 18, Z + 29)
    # ---- 측랑 벽: 밑돌 · 회벽 · 허리 돌림띠 · 창 사이 벽화 · 처마돌림
    RED, INK, OCH = "PlasterRed", "Soot", "PlasterOchre"
    win = [(x, 5.5, 6.75, 14.7) for x in (-39, -26, -13, 13, 26, 39)]
    for face, y, dw, dh in (("+y", -21.1, 11, 13.7), ("-y", 21.1, 10, 12.7)):
        M = H.wm(0, y, Z, face)
        H.skin(g, "Plaster", M, -44.1, 44.1, 3.7, 17.9, win + [(0, dw, 0, dh)])
        H.skin(g, "MarbleDark", M, -44.1, 44.1, 1.0, 3.8, [(0, dw, 0, dh)], .05)
        for a, b, e in ((-44.1, -dw / 2, (-1, 0)), (dw / 2, 44.1, (0, -1))):
            H.run(g, "MarbleDark", M, a, b, 0, H.BASE, *e)
            H.run(g, "Travertine", M, a, b, 3.6, H.RAIL, *e)
        H.crown(g, "Travertine", M, -44.1, 44.1, 15.9)
    for x, y, h, w, ground, theme, k in ((-32.5, -1, 10.8, 6.2, RED, H.t_fruit, 1), (-19.5, -1, 5.7, 6.2, INK, H.t_shell, 0), (19.5, -1, 10.8, 6.2, INK, H.t_lyre, 2), (32.5, -1, 10.8, 6.2, OCH, H.t_garden, 0),
                                         (-32.5, 1, 5.7, 6.2, OCH, H.t_scrolls, 1), (-19.5, 1, 5.7, 6.2, RED, H.t_krater, 2), (19.5, 1, 5.7, 6.2, INK, H.t_arms, 0), (32.5, 1, 5.7, 6.2, RED, H.t_orrery, 1)):
        low = h < 8                                                                        # 앞에 선반이 서는 칸은 벽화를 위로
        H.fresco(g, H.wm(x, y * 21.1, Z + (9.8 if low else 4.6), "+y" if y < 0 else "-y"), w, h, ground, theme, k, None, .84 if low else 1.3, 3 if low else k, foot=not low)
    for x, w, k in ((-26, 5.2, 1), (-8, 3.3, 0), (8, 3.3, 2), (13, 5.2, 0), (19.5, 6, 1), (26, 5.2, 2), (39, 5.2, 0)):      # 앞 측랑 허리판(가구가 안 가리는 칸)
        H.dado(g, H.wm(x, -21.1, Z + 1.24, "+y") @ C.T(0, 0, .05), w, 2.3, k, "Plaster")
    for x in (-8, 8):
        H.dado(g, H.wm(x, 21.1, Z + 1.24, "-y") @ C.T(0, 0, .05), 3.3, 2.3, 1, "Plaster")
    for x in (-8, 8):                                                                       # 문 양옆 좁은 벽: 촛대 줄기
        for y in (-1, 1):
            q = H.wm(x, y * 21.1, Z, "+y" if y < 0 else "-y")
            H.fresco(g, q @ C.T(0, 4.6, 0), 3.3, 10.8, INK if x * y > 0 else RED, None, 1, top=3)
            H.stalk(g, q @ C.T(0, 4.6, 0), 0, 2.4, 9.2, .11, 1)
            H.flam(g, "Copper", q @ C.T(0, 13.9, .11), .3)
    for s in (-1, 1):                                                                       # 끝벽
        face = "-x" if s > 0 else "+x"
        M = H.wm(s * 44.1, 0, Z, face)
        H.skin(g, "Plaster", M, -21.1, 21.1, 3.7, 17.9, [(-14, 6, 6.75, 14.7), (14, 6, 6.75, 14.7)])
        H.skin(g, "MarbleDark", M, -21.1, 21.1, 1.0, 3.8, [], .05)
        for u, w, k in ((-19.1, 3, 0), (-14, 5.6, 1), (14, 5.6, 2), (19.1, 3, 1)) + (((-9.4, 2.8, 0), (9.4, 2.8, 2)) if s < 0 else ()):
            H.dado(g, M @ C.T(u, 1.24, .05), w, 2.3, k, "Plaster")
        for a, b in ((-21.1, -7.1), (7.1, 21.1)) if s > 0 else ((-21.1, 21.1),):
            H.run(g, "MarbleDark", M, a, b, 0, H.BASE, -1 if a < -20 else 0, -1 if b > 20 else 0)
            H.run(g, "Travertine", M, a, b, 3.6, H.RAIL, -1 if a < -20 else 0, -1 if b > 20 else 0)
        for a, b in ((-21.1, -9.8), (9.8, 21.1)):
            H.crown(g, "Travertine", M, a, b, 15.9, -1 if a < -20 else 0, -1 if b > 20 else 0)
        for u in (-19.1, 19.1):
            H.fresco(g, M @ C.T(u, 4.6, 0), 3.0, 10.8, INK if u < 0 else RED, None, 2, top=3)
            H.stalk(g, M @ C.T(u, 4.6, 0), 0, 2.4, 9.2, .11, 2)
            H.flam(g, "Copper", M @ C.T(u, 13.9, .11), .3)
        q = H.wm(s * 44.3, 0, Z, face)                                                      # 신랑 끝 윗벽: 큰 월계 메달과 틀
        H.run(g, "Travertine", q, -8.3, 8.3, 27.84, H.RAIL, -1, -1)
        if s > 0:                                                                          # 심판석 위: 박공 위로 월계 고리와 꽃줄
            C.wreath(g, "Gold", q @ C.T(0, 25.3, .0), 1.5, 13)
            KS.rosette(g, "Gold", q @ C.T(0, 25.3, 0), .8, 8)
            for e in (-1, 1):
                H.swag(g, q, *sorted((e * 2.0, e * 7.9)), 26.6, 1.6, .02, e + 1, s=.46)
        if s < 0:
            H.run(g, "Travertine", q, -8.3, 8.3, 18.2, [(o * 1.0, h) for o, h in H.ARCHI], -1, -1)
            C.frame(g, "Travertine", q @ C.T(0, 23.8, 0), 15.6, 6.8, .24, .16)
            H.pnl(g, "PlasterRed", q, 0, 23.8, 15.2, 6.4, .05)
            H.disc(g, "Porphyry", q, 0, 23.8, 2.5, .05, .06, 36)
            H.hoop(g, "Gold", q, 0, 23.8, 2.5, .12, .1, 36)
            C.wreath(g, "Gold", q @ C.T(0, 23.7, .11), 1.8, 13)
            KS.blaze(g, "Gold", q @ C.T(0, 22.9, .11), .9, .16)
            for e in (-1, 1):
                H.swag(g, q @ C.T(0, 21.4, .05), *sorted((e * 3.0, e * 7.2)), 4.4, 1.0, .02, e + 1, s=.42)
    M = H.wm(-44.1, 0, Z, "+x")                                                             # 환전소 뒤 벽: 세 폭
    for u, w, ground, theme, k in ((-6.0, 3.9, INK, H.t_horn, 1), (0, 6.6, RED, H.t_harbor, 2), (6.0, 3.9, INK, H.t_horn, 0)):
        if u > 0:
            theme = H.t_lamp
        H.fresco(g, M @ C.T(u, 4.6, 0), w, 12.4, ground, theme, k, None, .82 if u else 1.35, 3 if u else 2)
    for x in range(-40, 41, 10):                                                        # 지붕틀(왕대공)
        bx(g, "Wood", x, 0, Z + 28.4, .9, 18, 1.0, .08)
        bx(g, "Wood", x, 0, Z + 29.2, .8, .8, 5, .08)
        for s in (-1, 1):
            g["Wood"].obox(x, s * 3.4, Z + 31, .6, 6.4, .6, rx=-s * .62)
            bx(g, "Wood", x, s * 15.5, Z + 17.2, .8, 12.6, .9, .08)
    gable(g, 0, 0, Z + 29, 92, 19.4, 5.8, "x", [(-47.2, -8), (3, 47.2)], end="Plaster")
    a = .2
    for s in (-1, 1):                                                                   # 측랑 외쪽지붕
        for p, q in ((-46, -20), (-20, 14), (21, 46)) if s < 0 else ((-46, 8), (8, 46)):
            g["Tile"].obox((p + q) / 2, s * 15.7, Z + 19.9, q - p - .1, 14.4, .6, rx=-s * a)
            k = round((q - p) / 1.9)
            for j in range(k):
                g["Tile" if j % 4 else "PlasterRed"].obox(p + (j + .5) * (q - p) / k, s * 15.7, Z + 20.3, .5, 14.4 - .5 * (j % 3), .34, rx=-s * a)
        bx(g, "Travertine", 0, s * 22.9, Z + 17.6, 93, 1.2, .8, .1)
    # 앞 주랑: 가운데 사이 14
    for i, x in enumerate((-36, -28, -20, -8.4, 8.4, 20, 28, 36)):
        col(g, x, -27.6, Z, 14 if i != 6 else 6, 1.25, "tuscan", "Travertine", broken=i == 6)
    for p, q in ((-38, 21.6), (34.4, 38)):
        R.entablature(g, p, q, -29, -26.2, Z + 14, 2.4, "Travertine")
    g["Tile"].obox(-8, -25.6, Z + 17.2, 60, 7.4, .6, rx=.18)
    for j in range(31):
        g["Tile" if j % 4 else "PlasterRed"].obox(-37 + j * 1.94, -25.6, Z + 17.6, .5, 7.5, .34, rx=.18)
    # ---- 재판정(+x 끝): 계단 셋 → 단. 책상과 재판관 의자 사이 4.8
    for i, (x, d) in enumerate(((24.4, 7.5), (26.8, 7.0), (29.2, 6.5))):
        part("Travertine" if i % 2 else "MarbleDark", x, 44, -d, d, Z + i * .8, Z + (i + 1) * .8)
        bx(g, "Marble", x + .2, 0, Z + (i + 1) * .8 - .2, .6, d * 2 + .2, .24, .05)
        M = H.wm(x, 0, Z + i * .8, "-x")                                                # 디딤판 앞면: 청동 꽃과 월계
        n = 7 - i
        for k in range(n):
            u = (k - (n - 1) / 2) * (2 * d - 1.4) / n
            KS.rosette(g, "Bronze", M @ C.T(u, .3, 0), .2, 7) if (k + i) % 2 else C.branch(g, "Bronze", M @ C.T(u - .6, .3, 0), 1.2, 4, .26, .025)
    T = Z + 2.42
    put(g, "Rug", 37.2, 0, T + .02, 0, .95)
    put(g, "Desk", 33.6, 0, T, 90, 1.1, H.high_table)
    BACK = Matrix.Rotation(-PI / 2, 4, "Z")                                              # 등 = +x 벽
    L.transformed(g, Matrix.Translation((41.2, 0, T)) @ BACK, H.throne)
    hit(41.45, 0, T, 3, 5, 7)
    M = H.wm(44.1, 0, T, "-x")                                                           # 심판석 뒤: 벽감 속 큰 저울(이 건물의 볼거리)
    H.niche(g, M @ C.T(0, 0, .06), 3.5, 8.8, .5)
    H.big_scales(g, M @ C.T(0, 7.7, 0), .85)
    L.transformed(g, Matrix.Translation((44.1, 0, T)) @ BACK, H.aedicule, 5.2, 2.2, 14.4, .8, tymp=lambda q: C.wreath(g, "Gold", Matrix.Translation((44.1, 0, T)) @ BACK @ q @ C.T(0, .75, 0), .7, 9), k=.85)
    for s in (-1, 1):
        hit(43.1, s * 5.2, T, 2, 2.3, 14)
        put(g, "Oil_Lamp", 43, s * 8.2, Z + .05, 0, 1.3)
    for x in (8.4, 14.6, 20.8):                                                         # 방청석: 가운데 길 4.6, 줄 사이 4.7
        for s in (-1, 1):
            L.transformed(g, Matrix.Translation((x, s * 4.95, Z + .1)) @ Matrix.Rotation(PI / 2, 4, "Z"), H.bench, 5.2)
            hit(x, s * 4.95, Z, 1.5, 5.2, 1.7)
    # ---- 환전소(-x 끝 신랑): 계산대 뒤는 8.7 비고 벽에 돈궤 둘. 점원은 측랑 쪽(기둥과 끝벽 사이)으로 드나든다
    put(g, "Counter", -31.4, 0, Z + .05, -90, .95)
    put(g, "Strongbox", -42.8, 2.7, Z + .05, -90, .95)
    put(g, "Strongbox", -42.8, -2.6, Z + .05, -90, .9)
    put(g, "Rug", -22, 0, Z + .18, 0, 1.0)
    statue(g, "Marble", 1.25, -14, 0, Z + .05, 2.6, .5, "Porphyry")
    # ---- 뒤 측랑: 가게들. 계산대는 기둥 사이 가운데, 뒤로 4.6 비우고 벽 선반
    put(g, "Scroll_Rack", -40.3, 21, Z + .05, 0, 1.0)                                      # 대서소: 책상은 끝벽에, 서기는 안쪽에서 벽을 보고 쓴다
    put(g, "Desk", -42.6, 12.1, Z + .05, 90, .9)
    for x, n in ((-33.4, "Shelf_Goods"), (-25, "Shelf_Goods"), (-15.4, "Shelf_Goods"), (13.6, "Weapon_Rack"), (22.4, "Shelf_Goods"), (34.6, "Scroll_Rack")):
        put(g, n, x, 21, Z + .05, 0, 1.0)
    put(g, "Counter", -30, 13.3, Z + .05, 0, .9)
    put(g, "Counter_Small", -16.4, 13.4, Z + .05, 0, 1.0)
    put(g, "Counter", 18, 13.3, Z + .05, 0, .9)
    put(g, "Armor_Stand", 28.2, 20, Z + .05, 0, 1.0)
    put(g, "Table_Round", 32.8, 13, Z + .05, 0, .95)
    put(g, "Lararium", 41, 21, Z + .05, 0, 1.0)
    # ---- 앞 측랑: 천·항아리·쉼
    put(g, "Loom", -39, -20.9, Z + .05, 180, 1.0)
    put(g, "Rug", -32, -15, Z + .18, 0, .9)
    put(g, "Chest", -31.4, -19.8, Z + .05, 180, 1.0)
    put(g, "Counter", -18, -13.5, Z + .05, 180, .85)
    put(g, "Shelf_Goods", -18, -21, Z + .05, 180, .9)
    put(g, "Table_Long", 18, -14.6, Z + .05, 0, 1.0)
    put(g, "Sacks", 33.6, -19.7, Z + .05, 180, 1.0)
    put(g, "Notice", 13, -20.8, Z + .05, 180, .9)
    put(g, "Basin", 40.9, -18.6, Z + .05, 0, .9)
    for x in (-32, -8, 16):
        rod(g, "Iron", (x, 0, Z + 20), (x, 0, Z + 28.6), .08, seg=6)
        put(g, "Chandelier", x, 0, Z + 20.4, 0, 1.35)
    for x in (-32, -10, 14, 34):
        for y in (-15.4, 15.4):
            put(g, "Chandelier", x, y, Z + 17.2, 0, .85, H.pendant)
    H.cool(g)


@hall
def thermae(g):
    """목욕장: 가운데 큰 온탕(돔에서 빛), 왼쪽 냉탕, 오른쪽 옷방과 안마 자리"""
    W_, D, H_, Z = 64.0, 56.0, 16.0, 1.2
    part("BasaltLight", -34, 34, -36, 30, 0, Z - .02)
    stairs(g, 0, -36, Z, 30, 2, 1.3, "BasaltLight")
    wall(g, "Brick", -32, 32, -28, Z, H_, 2, [(-24, 6, 5, 12), (-13, 5, 5, 12), (0, 10, 0, 11.5), (13, 5, 5, 12), (24, 6, 5, 12)])
    door(g, 0, -28, Z, 10, 11.5, "-y", 2, "목욕장", (-33, 33, -29, 29, Z - 1, Z + 34), "great", a="Leather")
    wall(g, "Brick", -32, 32, 28, Z, H_, 2, [(x, 5, 6, 12) for x in (-20, -8, 8, 20)])
    for s in (-1, 1):
        wall(g, "Brick", -27, 27, s * 32, Z, H_, 2, [(y, 5, 6, 12) for y in (-16, 0, 16)], axis="y")
        for y in (-16, 0, 16):
            pane(g, s * 32, y, Z + 6, 5, 6, "y")
    for x in (-24, -13, 13, 24):
        pane(g, x, -28, Z + 5, 5, 7)
    for x in (-20, -8, 8, 20):
        pane(g, x, 28, Z + 6, 5, 6)
    quoins(g, W_, D, Z, Z + H_)
    F0 = Z + .05
    part("Marble", -31, 31, -27, 27, F0 - 1, F0)
    H.tiles(g, -14.4, 14.4, -27, 27, F0, 3.6, ("Marble", "MarbleDark", "Verdigris", "Porphyry"), "원·별·겹네모", lambda x, y: abs(x) < 11.2 and -3 < y < 21.2)
    for s in (-1, 1):
        H.tiles(g, *sorted((s * 14.5, s * 31)), -27, 27, F0, 3.3, ("Marble", "BasaltLight" if s < 0 else "Travertine", "FabricBlue" if s < 0 else "PlasterRed", "Verdigris" if s < 0 else "Porphyry"), "민판·마름모", lambda x, y, s=s: s < 0 and -30 < x < -17 and 1 < y < 23)
    # 지붕: 가운데 26x26 이 돔으로 열린다
    zc = Z + H_
    for x0, x1, y0, y1 in ((-31, 31, -27, -3), (-31, 31, 23, 27), (-31, -13, -3, 23), (13, 31, -3, 23)):
        part("Plaster", x0, x1, y0, y1, zc - .6, zc + .6)
    bx(g, "Travertine", 0, -28.6, zc, W_ + 2.6, 1.4, 1.0, .1)
    bx(g, "Travertine", 0, 28.6, zc, W_ + 2.6, 1.4, 1.0, .1)
    for s in (-1, 1):
        bx(g, "Travertine", s * 32.6, 0, zc, 1.4, D, 1.0, .1)
    # ---- 천장: 우물반자(가운데 앞방 · 양옆 방 · 돔 둘레), 양옆 방은 돌보와 까치발로 나눈다
    CZ = zc - .6
    H.coffers(g, -14.4, 14.4, -27, -3, CZ, 6, 5, 0, ("PlasterRed", "FabricBlue"))
    H.coffers(g, -14.4, 14.4, 23, 27, CZ, 6, 1, 1, ("PlasterRed", "FabricBlue"))
    for s in (-1, 1):
        ys = (-27, -15.9, -5.3, 5.3, 15.9, 27)
        for k in range(5):
            H.coffers(g, *sorted((s * 15.6, s * 31)), ys[k] + (.6 if k else 0), ys[k + 1] - (.6 if k < 4 else 0), CZ, 3, 2, k, ("FabricBlue", "Verdigris") if s < 0 else ("PlasterRed", "PlasterOchre"), "Travertine")
            if k:
                x, y = s * 23.3, ys[k]
                C.tier(g, "Travertine", x, y, CZ - 1.3, 15.4, 1.0, [(0, 0), (.0, .3), (.06, .34), (.06, .8), (.16, .9), (.16, 1.3)])
                for q, f in ((s * 31, "-x" if s > 0 else "+x"), (s * 15.6, "+x" if s > 0 else "-x")):
                    H.console(g, "Travertine", H.wm(q, y, CZ - 1.3, f), .9, 1.15, 1.3)
                for f in ("-y", "+y"):                                                     # 보 옆면의 청동 꽃
                    for u in (-6, -3, 0, 3, 6):
                        H.rose(g, "Bronze", H.wm(x + u, y + (-.56 if f == "-y" else .56), CZ - .73, f), .2, 6)
        H.strip(g, "Marble", *sorted((s * 13, s * 14.4)), -3, 23, CZ - .3, .3, 0)
    # 돔 껍데기: 열두 갈래(셋은 떨어져 나갔다)와 갈비
    n, c = 16, (0, 10)
    prof = [(12.6 * math.cos(PI / 2 * i / 6), 12.0 * math.sin(PI / 2 * i / 6)) for i in range(6)]
    for i in range(n):
        a = 2 * PI * (i + .5) / n
        bx(g, "Brick", c[0] + 13.3 * math.cos(a), c[1] + 13.3 * math.sin(a), zc + .62, 1.0, 5.4, 4.0, .1, rz=a)
        if i in (3, 4, 11):
            continue
        b0, b1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        vs = []
        for t in (0, .7):
            for r, h in prof:
                k = (r + t) / max(r, .01) if r > .5 else 1
                for b in (b0, b1):
                    vs.append((c[0] + (r + t) * math.cos(b), c[1] + (r + t) * math.sin(b), zc + 4.5 + h + t * (h / 12)))
        m = len(prof) * 2
        fs = [(0, m, m + 1, 1), (m - 2, m - 1, 2 * m - 1, 2 * m - 2)]
        for j in range(len(prof) - 1):
            p = j * 2
            fs += [(p, p + 1, p + 3, p + 2), (m + p + 1, m + p, m + p + 2, m + p + 3), (p, p + 2, m + p + 2, m + p), (p + 1, m + p + 1, m + p + 3, p + 3)]
        g["Plaster" if i % 2 else "Travertine"].add_mesh(vs, fs)
        H.gore(g, c, zc + 4.5, prof[:-1], i, n, (1.0, .92, .78, .56))
    solid_ribs = [i for i in range(n) if not (i in (3, 4, 11) and (i - 1) % n in (3, 4, 11))]
    for i in solid_ribs:                                                                    # 갈래 사이 갈비
        M = Matrix.Translation((c[0], c[1], zc + 4.5)) @ C.RZ(2 * PI * i / n)
        C.tube(g, "Marble", M, [((r - .05), 0, h) for r, h in prof], .3, .16, 8, .8)
    H.ring_open(g, "Marble", c[0], c[1], CZ - .3, [(13.4, 0), (12.7, 0), (12.6, .1), (12.6, .5), (12.45, .6), (12.45, .9), (12.75, 1.0), (13.4, 1.0)], 64)        # 고리: 밑턱
    H.ring_open(g, "PlasterRed", c[0], c[1], CZ + .65, [(13.0, 0), (12.75, 0), (12.75, 3.3), (13.0, 3.3)], 64)
    H.ring_open(g, "Marble", c[0], c[1], CZ + 3.9, [(13.4, 0), (12.7, 0), (12.6, .1), (12.6, .3), (12.3, .5), (12.3, .8), (12.1, .95), (12.1, 1.2), (12.7, 1.3), (13.4, 1.3)], 64)
    for i in range(16):                                                                     # 띠: 조개와 꽃줄, 갈비 밑마다 까치발
        a = 2 * PI * i / 16
        M = Matrix.Translation((c[0], c[1], CZ)) @ C.RZ(a + PI / 2) @ C.front(0, 12.72, 0)
        H.console(g, "Marble", M @ C.T(0, 3.95, 0), .8, 1.5, .8)
        M = Matrix.Translation((c[0], c[1], CZ)) @ C.RZ(a + PI / 2 + PI / 16) @ C.front(0, 12.62, 0)
        H.swag(g, M, -2.0, 2.0, 3.2, .9, .03, i, "Gold", .4)
        H.fan(g, "Gold", M, 0, 1.3, .05, .95, n=7, spread=2.4)
    for sx in (-1, 1):                                                                      # 네모와 고리 사이 귀(하늘이 새지 않게 막는다)
        for sy in (-1, 1):
            P = [(sx * 13.05, sy * 13.05), (sx * 13.05, 0)] + [(sx * 12.75 * math.cos(PI / 2 * k / 10), sy * 12.75 * math.sin(PI / 2 * k / 10)) for k in range(11)] + [(0, sy * 13.05)]
            C.loft(g, "Marble", Matrix.Translation((c[0], c[1], CZ)), [[C.Vector((*q, z)) for q in P] for z in (-.02, .5)])
    for s in (-1, 1):
        lathe(g, "Brick", s * 21, 10, zc + .5, [(7.4, 0), (7.4, 2.2)], 18)
        lathe(g, "Plaster", s * 21, 10, zc + 2.6, [(7.0 * math.cos(PI / 2 * i / 6), 6.4 * math.sin(PI / 2 * i / 6)) for i in range(6)] + [(.6, 6.4)], 18)
        lathe(g, "Bronze", s * 21, 10, zc + 9, [(.7, 0), (.3, .5), (.5, 1), (.05, 2)], 8)
    gable(g, 0, -15, zc + .6, 44, 20, 6.4, "x", end="Brick", over=.8)
    # 현관: 가운데 사이 11
    for x in (-13, -7, 7, 13):
        H.column(g, x, -33, Z, 12, 1.1, "Travertine", fl=16, fine=False)
        hit(x, -33, Z, 2.3, 2.3, 12)
    R.entablature(g, -14.6, 14.6, -34.6, -29, Z + 12, 2.2, "Travertine")
    R.pediment(g, 0, -34.6, -29, Z + 14.2, 29.6, 5, "Travertine", tympanum="Plaster")
    gable(g, 0, -31.8, Z + 14.4, 29.6, 5.4, 5, "y", over=.5)
    # ---- 온탕: 둘레 단 → 물
    for x0, x1, y0, y1 in ((-11, 11, -1, 1.4), (-11, 11, 18.6, 21), (-11, -8.6, 1.4, 18.6), (8.6, 11, 1.4, 18.6)):
        part("Marble", x0, x1, y0, y1, Z, Z + 1.3)
    for x0, x1, y0, y1 in ((-8.6, 8.6, 1.4, 3), (-8.6, 8.6, 17, 18.6), (-8.6, -7, 3, 17), (7, 8.6, 3, 17)):
        part("MarbleDark", x0, x1, y0, y1, Z, Z + .6)
    bx(g, "HotWater", 0, 10, Z + .1, 17.0, 17.0, .9, .02)
    for x0, y0, w, d in ((0, -1, 22.4, .5), (0, 21, 22.4, .5), (-11, 10, .5, 22.4), (11, 10, .5, 22.4)):
        bx(g, "Porphyry", x0, y0, Z + 1.1, w, d, .32, .06)
    for face, x, y in (("-y", 0, -1), ("+y", 0, 21), ("-x", -11, 10), ("+x", 11, 10)):       # 턱 바깥 면: 물결 소용돌이
        M = H.wm(x, y, Z, face)
        for a, b in ((-11, -4.1), (4.1, 11)) if face == "-y" else ((-11, 11),):
            H.wave(g, "Verdigris", M, a + .1, b - .1, .74, .3, 1.15)
            H.run(g, "Porphyry", M, a, b, .05, [(.06, 0), (.06, .2), (0, .26)], 1 if a == -11 else 0, 1 if b == 11 else 0)
    for k in range(4):                                                                       # 턱 안쪽 윗면: 바다빛 색돌 줄
        M = Matrix.Translation((0, 10, Z + 1.3)) @ C.RZ(PI / 2 * k)
        for i in range(15):
            u = (i - 7) * 1.3
            H.cut(g, ("Verdigris", "FabricBlue")[i % 2], M, [(u - .42, -9.8), (u, -10.22), (u + .42, -9.8), (u, -9.38)], 0, .03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            H.column(g, sx * 12.2, 10 + sy * 12.2, Z, H_ - .6, 1.2, "Marble", "Gold", fl=20)
            hit(sx * 12.2, 10 + sy * 12.2, Z, 2.52, 2.52, H_ - .6)
        L.transformed(g, Matrix.Translation((sx * 9.9, 10, Z + 1.28)) @ C.RZ(-PI / 2 if sx > 0 else PI / 2), H.spout)
        hit(sx * 9.9, 10, Z + 1.3, 1.9, 3.4, 3)
        g["Vent"].box(sx * 6.6, 10 - sx * 6.4, Z + 1.2, .6, .6, .6)                          # 김은 마주 보는 두 구석에만
    for x, y, r in ((-4.7, 5.2, .2), (3.6, 6.4, 1.1), (-1.9, 13.9, 2.0), (5.3, 13.1, .7), (.4, 9.6, 1.6)):      # 물에 띄운 등(손으로 놓은 자리)
        L.transformed(g, Matrix.Translation((x, y, Z + 1.02)) @ C.RZ(r), H.float_lamp)
    part("Marble", -4, 4, -3.4, -1, Z, Z + .65)
    H.run(g, "Porphyry", H.wm(0, -3.4, Z, "-y"), -4, 4, .5, [(.05, 0), (.05, .13), (0, .15)], 1, 1)
    # 온탕 뒤: 조개 벽감 앞의 큰 단지 분수(이 건물의 볼거리는 온탕 한 덩이)
    statue(g, "Marble", .95, 0, 23.6, Z + .05, 2.4, .3, "Porphyry")
    M = H.wm(0, 27, F0, "-y")
    H.niche(g, M @ C.T(0, 0, .04), 2.55, 7.4, 1.6, "Verdigris", None)
    C.shell(g, "Gold", M @ C.T(0, 7.2, .1), 2.4, .5, 11, .1)
    L.transformed(g, Matrix.Translation((0, 27, F0)), H.aedicule, 3.72, 1.6, 10.2, .55, k=.72)
    for s in (-1, 1):
        hit(s * 3.72, 26.2, Z, 2, 1.7, 10)
    # ---- 칸막이(가운데와 양옆, 문 폭 9)
    for s in (-1, 1):
        wall(g, "Plaster", -27, 27, s * 15, Z, H_ - .6, 1.2, [(-15, 9, 0, 11), (10, 9, 0, 11)], axis="y")
    RED, INK, OCH, SEA = "PlasterRed", "Soot", "PlasterOchre", "FabricBlue"
    gaps = ((-27, -20.1), (-9.9, 4.9), (15.1, 27))                                           # 칸막이의 문 사이 벽(y)
    for s in (-1, 1):
        for x, face, side in ((s * 14.4, "-x" if s > 0 else "+x", 0), (s * 15.6, "+x" if s > 0 else "-x", 1)):
            sg = -1 if face == "-x" else 1                                                   # 벽면 가로 = sg * y
            M = H.wm(x, 0, F0, face)
            for a, b in gaps:
                u0, u1 = sorted((sg * a, sg * b))
                H.run(g, "MarbleDark", M, u0, u1, 0, H.BASE, -1 if abs(u0) == 27 else 0, -1 if abs(u1) == 27 else 0)
                H.run(g, "Marble", M, u0, u1, 3.6, H.RAIL, -1 if abs(u0) == 27 else 0, -1 if abs(u1) == 27 else 0)
                H.skin(g, "MarbleDark", M, u0, u1, 1.0, 3.7, (), .05)
            H.crown(g, "Marble", M, -27, 27, 14.13, orn="Gold" if side == 0 else None)
            if side:
                for y, w, k in ((-23.4, 5.4, 0), (-2.5, 9.4, 1), (21.6, 6.4, 2)):            # 안쪽 방 칸막이: 촛대 줄기 벽지
                    q = H.wm(x, y, F0, face)
                    H.dado(g, q @ C.T(0, 1.24, .05), w, 2.3, k + s, "Plaster")
                    H.fresco(g, q @ C.T(0, 4.4, 0), w, 9.3, (SEA, OCH, SEA)[k] if s < 0 else (RED, INK, OCH)[k], H.t_wreath if k == 1 else None, k, s=1.1, top=0 if k == 1 else 3)
                    for e in (-1, 0, 1) if w > 8 else (0,):
                        if not (w > 8 and e == 0):
                            H.stalk(g, q @ C.T(e * 2.6, 4.4, 0), 0, 2.3, 7.6, .11, k + e)
                    if w < 8:
                        H.fan(g, "FabricGold", q @ C.T(0, 4.4, 0), 0, 7.6, .11, .6, n=5)
    central = {-1: ((-23.5, 5.4, OCH, H.t_garden, 1), (-6.3, 5.4, SEA, H.t_shell, 0), (1.4, 5.6, RED, H.t_harbor, 2), (18.2, 4.7, SEA, H.t_horn, 3)),
               1: ((-23.5, 5.4, SEA, H.t_lyre, 2), (-6.3, 5.4, RED, H.t_fruit, 3), (1.4, 5.6, SEA, H.t_orrery, 1), (18.2, 4.7, OCH, H.t_krater, 0))}
    for s, rows in central.items():
        for y, w, ground, theme, k in rows:
            q = H.wm(s * 14.4, y, F0, "-x" if s > 0 else "+x")
            H.dado(g, q @ C.T(0, 1.24, .05), w, 2.3, k, "Plaster")
            H.fresco(g, q @ C.T(0, 4.4, 0), w, 9.3, ground, theme, k, s=1.12)
    # 바깥벽 안쪽: 회벽 · 허리 · 처마돌림 · 창 사이 벽화
    for s in (-1, 1):
        M = H.wm(s * 31, 0, F0, "-x" if s > 0 else "+x")
        hs = [(y, 6, 5.75, 12.7) for y in (-16, 0, 16)]
        H.skin(g, "Plaster", M, -27, 27, 3.7, 15.3, hs)
        H.skin(g, "MarbleDark", M, -27, 27, 1.0, 3.8, (), .05)
        H.run(g, "MarbleDark", M, -27, 27, 0, H.BASE, -1, -1)
        H.run(g, "Travertine", M, -27, 27, 3.6, H.RAIL, -1, -1)
        H.crown(g, "Travertine", M, -27, 27, 14.13)
        for y, w, ground, theme, k in ((-23, 6.0, SEA, H.t_krater, 1), (-8, 6.6, RED, H.t_shell, 2), (8, 6.6, SEA, H.t_harbor, 0), (23, 6.0, OCH, H.t_lyre, 3)) if s < 0 else ((-23, 6.0, RED, H.t_wreath, 1), (-8, 6.6, SEA, H.t_garden, 2), (8, 6.6, RED, H.t_horn, 0), (23, 6.0, SEA, H.t_lamp, 3)):
            q = H.wm(s * 31, y, F0, "-x" if s > 0 else "+x")
            up = 1.2 if s > 0 and y > 0 else 0                                                # 옷장 위로
            if not up:
                H.dado(g, q @ C.T(0, 1.24, .05), w, 2.3, k, "Plaster")
            H.fresco(g, q @ C.T(0, 4.4 + up, 0), w, 9.3 - up, ground, theme, k, s=1.1)
    for y, face in ((-27, "+y"), (27, "-y")):
        M = H.wm(0, y, F0, face)
        for a, b in ((-31, -15.6), (-14.4, 14.4), (15.6, 31)):
            if y < 0:
                hs = [(x, w, 4.75, 12.7) for x, w in ((-24, 7), (-13, 6), (13, 6), (24, 7)) if a < x < b] + ([(0, 11, 0, 12.2)] if a == -14.4 else [])
            else:
                hs = [(x, 6, 5.75, 12.7) for x in (-20, -8, 8, 20) if a < x < b]
            hs = [(max(c - w / 2, a), min(c + w / 2, b), lo, hi) for c, w, lo, hi in hs]
            hs = [((p + q) / 2, q - p, lo, hi) for p, q, lo, hi in hs]
            H.skin(g, "Plaster", M, a, b, 3.7, 15.3, hs)
            for p, q in ((a, -5.5), (5.5, b)) if y < 0 and a == -14.4 else ((a, b),):
                H.skin(g, "MarbleDark", M, p, q, 1.0, 3.8, (), .05)
                H.run(g, "MarbleDark", M, p, q, 0, H.BASE, -1 if p == a else 0, -1 if q == b else 0)
                H.run(g, "Travertine", M, p, q, 3.6, H.RAIL, -1 if p == a else 0, -1 if q == b else 0)
            H.crown(g, "Travertine", M, a, b, 14.13)
    for s in (-1, 1):
        q = H.wm(s * 27, 27, F0, "-y")
        H.dado(g, q @ C.T(0, 1.24, .05), 6.4, 2.3, s + 1, "Plaster")
        H.fresco(g, q @ C.T(0, 4.4, 0), 6.4, 9.3, SEA if s > 0 else RED, H.t_garden if s < 0 else H.t_fruit, 2 + s, s=1.1)
        for x, w in ((-9.7, 2.8), (9.7, 2.8)) if s < 0 else ((-23, 8), (23, 8)):
            H.dado(g, H.wm(x, -27, F0 + 1.24, "+y") @ C.T(0, 0, .05), w, 2.3, 1, "Plaster")
    # 왼쪽(-x): 냉탕
    for x0, x1, y0, y1 in ((-30, -17, 1, 2.6), (-30, -17, 21.4, 23), (-30, -28.4, 2.6, 21.4), (-18.6, -17, 2.6, 21.4)):
        part("BasaltLight", x0, x1, y0, y1, Z, Z + 1.2)
    bx(g, "HotWater", -23.5, 12, Z + .1, 9.8, 18.8, .8, .02)
    for face, x, y, ln in (("-y", -23.5, 1, 13), ("+x", -17, 12, 22), ("+y", -23.5, 23, 13)):
        M = H.wm(x, y, Z, face)
        H.wave(g, "Marble", M, -ln / 2 + .1, ln / 2 - .1, .66, .27, 1.05)
        H.run(g, "Marble", M, -ln / 2, ln / 2, .98, [(.0, 0), (.08, .06), (.14, .12), (.14, .24), (0, .27)], 1, 1)
        H.run(g, "Marble", M, -ln / 2, ln / 2, .05, [(.06, 0), (.06, .2), (0, .26)], 1, 1)
    part("Marble", -26, -21, -.6, 1, Z, Z + .62)                                              # 디딤돌
    L.transformed(g, Matrix.Translation((-29.1, 12, Z + 1.18)) @ C.RZ(PI / 2), H.spout)
    hit(-29.2, 12, Z + 1.2, 1.7, 3.4, 3)
    for x, y, r in ((-25.4, 6.2, .4), (-21.6, 17.4, 1.3)):
        L.transformed(g, Matrix.Translation((x, y, Z + .92)) @ C.RZ(r), H.float_lamp)
    put(g, "Basin", -22.5, -14, Z + .05, 0, .9)
    for s in (-1, 1):
        L.transformed(g, Matrix.Translation((s * 30.2, -14.5 + s * .5, Z + .1)) @ C.RZ(PI / 2), H.bench, 8)
        hit(s * 30.2, -14.5 + s * .5, Z, 1.5, 8, 1.7)
    put(g, "Sacks", -20, -24.6, Z + .05, 180, .85)
    # 오른쪽(+x): 옷방·안마
    L.transformed(g, Matrix.Translation((31, 12, Z + .1)) @ C.RZ(-PI / 2), H.lockers)
    hit(30.2, 12, Z, 1.8, 21.6, 4.6)
    for y in (1.4, 17.6, 25):                                                                 # 안마대: 머리를 칸막이에 대고, 문(5.5~14.5) 앞은 비운다
        L.transformed(g, Matrix.Translation((19, y, Z + .1)), H.couch)
        hit(19, y, Z, 6.4, 2.8, 2.6)
    put(g, "Shelf_Goods", 23, -27, Z + .05, 180, 1.0)
    put(g, "Basin", 22.5, -13, Z + .05, 0, .9)
    # 들머리: 접수대·향로
    put(g, "Counter", -8.6, -16, Z + .05, 180, .85)
    put(g, "Chest", 11, -24.8, Z + .05, 180, .9)
    put(g, "Rug", 0, -17, Z + .18, 90, .95)
    for x, y in ((-5.8, -8), (5.8, -8), (-12.6, 25), (12.6, 25)):
        put(g, "Oil_Lamp", x, y, Z + .05, 0, 1.15)
    for x, y in ((0, -16), (-23, -14), (23, -14), (-23, 12), (23, 12)):
        put(g, "Chandelier", x, y, zc - (1.05 if x == 0 else .7), 0, .95, None if x == 0 else H.pendant)
    H.cool(g)


@hall
def palatium(g):
    """황궁: 옥좌의 방(가운데), 회의 탁자(왼쪽), 기록과 보물(오른쪽)"""
    PH, HT = 8.0, 30.0
    part("Basalt", -58, 58, -31, 39, 0, PH - .02)
    for z, k in ((0, 1.4), (PH - 1.2, .8)):
        for s in (-1, 1):
            bx(g, "Porphyry", s * (58 + k / 2), 4, z, k, 70 + 2 * k, 1.1, .15)
            bx(g, "Porphyry", 0, 4 + s * (35 + k / 2), z, 116, k, 1.1, .15)
    stairs(g, 0, -31, PH, 44, 14, 1.3)
    for s in (-1, 1):
        part("Porphyry", *sorted((s * 22, s * 25)), -49, -31, 0, PH + .8)
        krater(g, "Bronze", s * 23.5, -45, PH + .8, .95)
        KS.fire_bowl(g, s * 23.5, -36, PH + .8, 1.7, 3.2, ribs=16)
    for i, x in enumerate((-44, -36, -28, -20, -11, 11, 20, 28, 36, 44)):                       # 가운데 사이 17
        if i == 8:                                                                              # 부러진 채 선 기둥
            C.attic(g, "Marble", x, -27, PH, 2.2)
            C.fluted(g, "Marble", x, -27, PH + 1.95, PH + 13, 2.2, 2.05, 20, 2.4)
        else:
            H.column(g, x, -27, PH, 26, 2.2, "Marble", "Gold", fine=False)
        hit(x, -27, PH, 4.6, 4.6, 13 if i == 8 else 26)
    wins = [(x, 5, 3, 16) for x in (-38, -26, -14, 14, 26, 38)]
    wall(g, "MarbleWall", -48, 48, -22, PH, HT, 2.4, wins + [(0, 13, 0, 20)], trim="Gold")
    door(g, 0, -22, PH, 13, 20, "-y", 2.4, "황궁", (-48.2, 48.2, -23.2, 31.2, PH - 1, PH + 52), "bronze", post="Bronze", sill="Porphyry")
    for x, *_ in wins:
        pane(g, x, -22, PH + 3, 5, 13)
    part("MarbleWall", -48, 48, 28.8, 31.2, PH, PH + HT)
    for s in (-1, 1):
        part("MarbleWall", *sorted((s * 45.8, s * 48.2)), -20.8, 28.8, PH, PH + HT)
    # ---- 안벽: 밑돌 · 색돌 허리판 · 큰 색돌 판 · 벽화 · 들보 띠 · 처마돌림. 벽기둥이 칸을 나눈다
    F0, TOP = PH + .05, 24.3
    RED, INK, OCH, SEA = "PlasterRed", "Soot", "PlasterOchre", "FabricBlue"

    def bay(q, w, k, ground, theme, top=0, low=True):
        """벽 한 칸(폭 w): 아래 색돌 판 둘, 위 벽화"""
        H.dado(g, q @ C.T(0, 1.24, 0), w, 2.3, k)
        if low:
            H.dado(g, q @ C.T(0, 4.3, 0), w, 5.5, k + 1, "PlasterRed" if ground != RED else "Porphyry")
        H.fresco(g, q @ C.T(0, 10.7, 0), w, 13.2, ground, theme, k, None, 1.75 if w > 7 else .95, top)
        if not theme:
            H.stalk(g, q @ C.T(0, 10.7, 0), 0, 2.6, 11.6, .11, k)
            H.flam(g, "Copper", q @ C.T(0, 22.4, .11), .36)

    def band(M, a, b, e):
        """벽 전체를 도는 띠들"""
        H.run(g, "Porphyry", M, a, b, 0, H.BASE, *e)
        H.run(g, "Marble", M, a, b, 3.55, H.RAIL, *e)
        H.run(g, "Marble", M, a, b, 10.0, H.RAIL, *e)
        entab(M, a, b, e)

    def entab(M, a, b, e):
        H.run(g, "Marble", M, a, b, TOP, H.ARCHI, *e)
        H.pnl(g, "Porphyry", M, (a + b) / 2, TOP + 2.45, b - a - .1, 1.7, .06, 0)
        H.palmettes(g, "Gold", M, a + 1, b - 1, TOP + 1.85, .06, 1.05, 1.5)
        H.crown(g, "Marble", M, a, b, TOP + 3.4, *e, orn="Gold")
    sides = {-1: ((-8, INK, H.t_arms, 1), (4, RED, H.t_temple, 0), (16, SEA, H.t_volcano, 2)), 1: ((-8, SEA, H.t_orrery, 1), (4, RED, H.t_scrolls, 2), (16, INK, H.t_horn, 0))}
    for s in (-1, 1):
        face, sg = ("-x", -1) if s > 0 else ("+x", 1)
        M = H.wm(s * 45.8, 0, F0, face)
        band(M, *sorted((sg * -20.8, sg * 28.8)), (-1, -1))
        for y in (-14, -2, 10, 22):
            H.pilaster(g, H.wm(s * 45.8, y, F0, face), 2.6, TOP, .75, capm="Gold", base="Porphyry", cap=2.2)
        for k, (y, ground, theme, top) in enumerate(sides[s]):
            bay(H.wm(s * 45.8, y, F0, face), 8.7, k, ground, theme, top)
        for y in (-17.9, 26):
            bay(H.wm(s * 45.8, y, F0, face), 4.4, 1, RED if y > 0 else INK, None, 3)
    M = H.wm(0, 28.8, F0, "-y")
    band(M, -45.8, 45.8, (-1, -1))
    for x in (-40, -28, -16, 16, 28, 40):
        H.pilaster(g, H.wm(x, 28.8, F0, "-y"), 2.6, TOP, .75, capm="Gold", base="Porphyry", cap=2.2)
    for k, (x, ground, theme, top) in enumerate(((-22, RED, H.t_wreath, 2), (22, OCH, H.t_scales, 1), (34, RED, H.t_harbor, 0), (-34, INK, None, 3))):
        bay(H.wm(x, 28.8, F0, "-y"), 8.7, k, ground, theme, top, low=x not in (34, -34))
    for x in (-43.4, 43.4):
        bay(H.wm(x, 28.8, F0, "-y"), 3.8, 2, INK, None, 3)
    M = H.wm(0, -20.8, F0, "+y")                                                                  # 문벽: 창 위에 얕은 그림판, 문 위에 큰 월계 관
    entab(M, -45.8, 45.8, (-1, -1))
    for a, b in ((-45.8, -7.5), (7.5, 45.8)):
        H.run(g, "Porphyry", M, a, b, 0, H.BASE, -1 if a < -40 else 0, -1 if b > 40 else 0)
    for x in (-32, -20, 20, 32):
        H.pilaster(g, H.wm(x, -20.8, F0, "+y"), 2.6, TOP, .75, capm="Gold", base="Porphyry", cap=2.2)
    for k, (x, theme) in enumerate(((-38, H.t_lamp), (-26, H.t_krater), (26, H.t_lyre), (38, H.t_torches))):
        q = H.wm(x, -20.8, F0 + 17.6, "+y")
        H.fresco(g, q, 8.6, 6.3, (RED, SEA, INK, RED)[k], theme, k, None, .84, 3, foot=False)
    for x in (-12.6, 12.6):
        H.fresco(g, H.wm(x, -20.8, F0 + 17.6, "+y"), 8.4, 6.3, OCH if x < 0 else SEA, H.t_wreath if x < 0 else H.t_shell, 1, None, .84, 3, foot=False)
    q = M @ C.T(0, 22.8, 0)
    for e in (-1, 1):
        H.swag(g, q, *sorted((e * 1.6, e * 6.4)), 1.1, .9, .02, e + 1, s=.44)
    KS.rosette(g, "Gold", q @ C.T(0, .5, 0), 1.1, 10)
    # ---- 바닥: 가운데 길은 큰 원·겹네모, 기둥 줄은 반암 띠, 양옆 방은 마름모
    part("Marble", -45.8, 45.8, -23, 28.8, F0 - 1, F0)
    H.tiles(g, -13.2, 13.2, -20.8, 28.8, F0, 4.4, ("Marble", "MarbleDark", "Porphyry", "BasaltLight"), "겹네모·원·별", lambda x, y: (abs(x) < 9 and y > 15.6) or abs(x) < 3 and y < 12)
    for s in (-1, 1):
        H.strip(g, "Porphyry", *sorted((s * 13.3, s * 13.7)), -20.8, 28.8, F0)
        H.tiles(g, *sorted((s * 13.8, s * 17.2)), -20.8, 28.8, F0, 3.4, ("Travertine", "Travertine", "Porphyry", "Porphyry"), "민판·마름모")
        H.strip(g, "Porphyry", *sorted((s * 17.3, s * 17.7)), -20.8, 28.8, F0)
        H.tiles(g, *sorted((s * 17.8, s * 45.7)), -20.8, 28.8, F0, 4.7, ("Marble", "MarbleDark", "PlasterRed" if s < 0 else "BasaltLight", "Porphyry"), "민판·겹네모·원·민판")
    # ---- 천장: 우물반자와 기둥 줄 위 들보, 가운데 하늘 창(돔 고리)
    zc = PH + HT
    for x0, x1, y0, y1 in ((-46, 46, -21, -2), (-46, 46, 22, 29), (-46, -13, -2, 22), (13, 46, -2, 22)):
        part("MarbleWall", x0, x1, y0, y1, zc - 1, zc + 1)
    CZ = zc - 1
    H.coffers(g, -14.3, 14.3, -20.8, -2, CZ, 5, 3, 0, (RED, "Porphyry"))
    H.coffers(g, -14.3, 14.3, 22, 28.8, CZ, 5, 1, 1, (RED, "Porphyry"))
    for s in (-1, 1):
        H.coffers(g, *sorted((s * 16.7, s * 45.8)), -20.8, 28.8, CZ, 5, 8, 2, (SEA, RED) if s < 0 else (RED, INK))
        H.beam(g, (s * 15.5, -20.8), (s * 15.5, 28.8), PH + 26.96, 2.4, h=2.06)
        for y, f in ((-20.8, "+y"), (28.8, "-y")):
            H.console(g, "Marble", H.wm(s * 15.5, y, PH + 26.96, f), 2.0, 2.2, 1.8)
        H.strip(g, "Marble", *sorted((s * 13, s * 14.3)), -2, 22, CZ - .3, .3, 0)
    RC = 11.9                                                                                      # 하늘 창 고리: 네모 구멍을 둥글게 좁힌다
    for sx in (-1, 1):
        for sy in (-1, 1):
            P = [(sx * 13.05, sy * 12.05), (sx * 13.05, 0), (sx * RC, 0)] + [(sx * RC * math.cos(PI / 2 * k / 12), sy * RC * math.sin(PI / 2 * k / 12)) for k in range(1, 13)] + [(0, sy * 12.05)]
            C.loft(g, "Marble", Matrix.Translation((0, 10, CZ)), [[C.Vector((*q, z)) for q in P] for z in (-.02, .6)])
    H.ring_open(g, "Marble", 0, 10, CZ - .3, [(12.6, 0), (RC, 0), (RC - .1, .1), (RC - .1, .5), (RC - .3, .62), (RC - .3, 1.0), (RC, 1.1), (12.6, 1.1)], 60)
    H.ring_open(g, "Porphyry", 0, 10, CZ + .7, [(12.4, 0), (12.0, 0), (12.0, 7.6), (12.4, 7.6)], 60)
    H.ring_open(g, "Marble", 0, 10, CZ + 8.2, [(15.2, 0), (12.0, 0), (11.9, .1), (11.9, .4), (11.6, .6), (11.6, .9), (12.0, 1.0), (15.2, 1.0)], 60)
    for i in range(20):                                                                             # 드럼: 호박 유리 살창과 벽기둥이 번갈아
        a = 2 * PI * (i + .5) / 20
        M = Matrix.Translation((0, 10, CZ)) @ C.RZ(a) @ C.front(0, 11.98, 0)
        if i % 2:
            H.pilaster(g, M @ C.T(0, 1.0, 0), 1.3, 7.2, .3, capm="Gold", fl=2, cap=1.1)
        else:
            H.pnl(g, ("AmberPale", "Amber")[i % 4 // 2], M, 0, 4.5, 2.5, 5.4, .05)
            C.frame(g, "Gold", M @ C.T(0, 4.5, .05), 2.7, 5.6, .16, .12)
            for u in (-.55, .55):
                H.pnl(g, "Bronze", M, u, 4.5, .1, 5.3, .06, 0, .05)
            for v in (-1.7, -.57, .57, 1.7):
                H.pnl(g, "Bronze", M, 0, 4.5 + v, 2.4, .1, .05, 0, .05)
            for v in (-1.13, 0, 1.13):
                H.rose(g, "Gold", M @ C.T(0, 4.5 + v, .1), .28, 6)
    n = 20
    for i in range(n):
        a = 2 * PI * (i + .5) / n
        x, y = 15 * math.cos(a), 10 + 15 * math.sin(a)
        if i % 5 == 0:
            bx(g, "Amber", x, y, zc + 1, .8, 4.8, 6.4, .05, rz=a)
        else:
            bx(g, "Porphyry", x, y, zc + 1, 1.6, 4.8, 6.4, .12, rz=a)
        bx(g, "Gold", x, y, zc + 7.2, 2.2, 5, .7, .1, rz=a)
        if i in (2, 3, 12, 13, 14):
            continue
        b0, b1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        prof = [(14.4 * math.cos(PI / 2 * j / 7), 13.6 * math.sin(PI / 2 * j / 7)) for j in range(6 if i % 3 else 7)]
        vs = [((r + t) * math.cos(b), 10 + (r + t) * math.sin(b), zc + 7.8 + h + t * h / 14) for t in (0, .9) for r, h in prof for b in (b0, b1)]
        m = len(prof) * 2
        fs = [(0, m, m + 1, 1), (m - 2, m - 1, 2 * m - 1, 2 * m - 2)]
        for j in range(len(prof) - 1):
            p = j * 2
            fs += [(p, p + 1, p + 3, p + 2), (m + p + 1, m + p, m + p + 2, m + p + 3), (p, p + 2, m + p + 2, m + p), (p + 1, m + p + 1, m + p + 3, p + 3)]
        g["Marble" if i % 2 else "MarbleDark"].add_mesh(vs, fs)
        H.gore(g, (0, 10), zc + 7.8, prof, i, n, (1.0, 1.0, .92, .8, .62, .4), (RED, SEA))
        for b in (b0, b1):
            C.tube(g, "Gold", Matrix.Translation((0, 10, zc + 7.8)) @ C.RZ(b), [(r - .04, 0, h) for r, h in prof], .16, .1, 6)
    R.entablature(g, -48, 33, -29.4, -23.3, PH + 26, 4, "MarbleWall", frieze="Porphyry")
    R.pediment(g, 0, -29.4, -21, PH + 30, 38, 9, "Marble", tympanum="Porphyry")
    gable(g, 0, -25, PH + 30.4, 38, 8, 9, "y", over=.6)
    H.nimbus(g, H.wm(0, -28.95, PH + 33.4, "-y"), 3.0, lite=True)
    for s in (-1, 1):                                                                                 # 날개채
        cx = s * 53
        wall(g, "MarbleWall", -20, 28, s * 57, PH, 22, 2, [(y, 3.4, 5, 12) for y in (-12, 0, 12, 22)], axis="y", trim="Gold")
        for y in (-12, 0, 12, 22):
            pane(g, s * 57, y, PH + 5, 3.4, 7, "y", s)
        for y in (-20, 28):
            part("MarbleWall", *sorted((s * 48.2, s * 58)), y - 1, y + 1, PH, PH + 22)
        gable(g, cx, 4, PH + 22, 10.4, 50, 4.4, "y", None if s < 0 else [(-22, 8), (17, 30)], end="MarbleWall")
    # ---- 옥좌의 방
    for y in (-13, -3, 7, 17):
        for s in (-1, 1):
            H.column(g, s * 15.5, y, PH, 27, 1.7, "Porphyry", "Gold", smooth=True, bands="Gold")
            hit(s * 15.5, y, PH, 3.57, 3.57, 27)
    L.transformed(g, Matrix.Translation((0, -3.7, F0 + .04)), H.runner, 33.4, 6.0)
    for i in range(5):                                                                            # 옥좌 단: 앞면마다 다른 금 새김
        w, y0 = 22 - i * 2.6, 13.6 + i * 1.8
        part("MarbleDark" if i % 2 else "Porphyry", -w / 2, w / 2, y0, 28.6, PH + i * .8, PH + (i + 1) * .8)
        q = H.wm(0, y0, PH + i * .8, "-y")
        LIP = [(0, 0), (.08, .05), (.16, .1), (.16, .2), (.08, .26), (0, .27)]
        H.run(g, "Gold", q, -w / 2, w / 2, .55, LIP, 1, 1)
        for s in (-1, 1):
            H.run(g, "Gold", H.wm(s * w / 2, (y0 + 28.6) / 2, PH + i * .8, "+x" if s > 0 else "-x"), -(28.6 - y0) / 2, (28.6 - y0) / 2, .55, LIP, *((1, 0) if s > 0 else (0, 1)))
        n = (11, 7, 9, 6, 5)[i]
        for k in range(n):
            u = (k - (n - 1) / 2) * (w - 1.6) / n
            if i == 0:
                H.flam(g, "Gold", q @ C.T(u, .08, 0), .24, .06) if k % 2 else H.rose(g, "Gold", q @ C.T(u, .3, 0), .24, 7)
            elif i == 1:
                C.branch(g, "Gold", q @ C.T(u - .8, .28, 0), 1.6, 5, .26, .025)
            elif i == 2:
                H.fan(g, "Gold", q, u, .06, 0, .46, n=5)
            elif i == 3:
                H.wave(g, "Gold", q, u - 1.0, u + 1.0, .28, .2, .67)
            else:
                H.rose(g, "Gold", q @ C.T(u, .3, 0), .26, 8)
    T = PH + 4
    M = H.wm(0, 28.8, F0, "-y")                                                                   # 옥좌 뒤: 밤하늘 벽감 · 큰 월계 관과 불꽃 · 휘장 · 반암 기둥 두 대와 박공(이 건물의 볼거리)
    H.niche(g, M, 5.2, 15.4, 3.9, SEA, None)
    for u, v, r in ((-3.9, 9, .3), (-2.7, 12.6, .22), (-4.2, 14.6, .24), (-1.3, 10.4, .2), (0, 19.6, .26), (-1.9, 19.0, .2), (2.2, 18.9, .22), (3.4, 17.6, .28), (-3.5, 17.4, .24), (4.2, 14.9, .22), (2.8, 12.3, .26), (3.9, 8.8, .24), (1.2, 10.9, .22)):
        H.rose(g, "Gold", M @ C.T(u, v, .05), r, 5)                                               # 별(손으로 놓은 자리)
    C.wreath(g, "Gold", M @ C.T(0, 15.9, .1), 2.5, 17)
    KS.blaze(g, "Gold", M @ C.T(0, 14.7, .1), 1.5, .3)
    L.transformed(g, Matrix.Translation((0, 28.7, T)), H.drape, 10.0, 11.6)
    L.transformed(g, Matrix.Translation((0, 28.8, PH + 2.38)), H.aedicule, 6.5, 3.4, 19.4, .95)
    for s in (-1, 1):
        hit(s * 6.5, 27.7, PH, 2.7, 2.2, 22)
    L.transformed(g, Matrix.Translation((0, 25.4, T)) @ Matrix.Scale(1.42, 4), H.throne, "Marble", "MarbleDark", "FabricGold", 1.0, 7.9)
    for s in (-1, 1):
        put(g, "Tapestry", s * 11.2, 28.74, PH + 10.9, 0, 1.4)
        q = H.wm(s * 11.4, 28.8, F0, "-y")                                                        # 휘장 아래: 색돌 판 두 단
        H.dado(g, q @ C.T(0, 1.24, 0), 5.8, 2.3, s + 1)
        H.dado(g, q @ C.T(0, 4.3, 0), 5.8, 5.5, s + 2, "Porphyry")
        put(g, "Oil_Lamp", s * 5.6, 20.6, T - .8, 0, 1.4)
        for y in (-8, 12):
            statue(g, "Bronze" if y > 0 else "Marble", 1.05, s * 20.5, y, PH + .05, 2.8, .4 * (s > 0))
    hit(0, 25.6, T, 6.6, 5, 12)
    # ---- 왼쪽 -x: 회의와 군기
    put(g, "Rug", -34, 6, PH + .22, 90, 1.7)
    put(g, "Table_Long", -34, 1, PH + .1, 90, 1.25)
    put(g, "Table_Long", -34, 12, PH + .1, 90, 1.25)
    put(g, "Fireplace", -34, 28.4, PH + .1, 0, 1.35)
    put(g, "Weapon_Rack", -44.9, -8, PH + .1, -90, 1.15)
    put(g, "Weapon_Rack", -44.9, 16, PH + .1, -90, 1.15)
    put(g, "Armor_Stand", -44, 4, PH + .1, -90, 1.2)
    put(g, "Wardrobe", -26.0, 27.9, PH + .1, 0, 1.1)
    put(g, "Chest", -43.2, -19.3, PH + .1, 180, 1.1)
    put(g, "Desk", -26, -19.2, PH + .1, 180, 1.1)
    # ---- 오른쪽 +x: 기록과 보물
    for y in (-8, 4, 16):
        put(g, "Scroll_Rack", 45.1, y, PH + .1, 90, 1.12)
    put(g, "Rug", 35, 5, PH + .22, 90, 1.4)
    put(g, "Desk", 36, 4, PH + .1, 90, 1.2)
    put(g, "Desk", 30, -12, PH + .1, 0, 1.1)
    put(g, "Vault_Door", 34, 28.4, PH + .1, 0, 1.2)
    put(g, "Strongbox", 25, 26.4, PH + .1, 0, 1.2)
    put(g, "Strongbox", 42.5, 26.2, PH + .1, 0, 1.1)
    put(g, "Chest", 33, -19.3, PH + .1, 180, 1.0)
    put(g, "Lararium", 43, -20.6, PH + .1, 180, 1.1)
    for x, y in ((-32, 6), (32, 6), (0, -12)):
        rod(g, "Iron", (x, y, zc - 5), (x, y, zc - 1), .1, seg=6)
        put(g, "Chandelier", x, y, zc - 5, 0, 1.8)
    for x, y in ((-20.6, -19.2), (20.6, -19.2), (-19, 27.2), (20.2, 27.2)):
        put(g, "Oil_Lamp", x, y, PH + .1, 0, 1.3)
    H.cool(g)


# ================================================================ 집
def _upper(g, W, D, z0, FH, floors, mats, xs, ys, t=1.6):
    """들어가지 않는 위층: 벽 넷 + 창 + 층 띠"""
    for f in range(floors):
        z, m = z0 + f * FH, mats[f]
        for s in (-1, 1):
            part(m, -W / 2, W / 2, *sorted((s * (D / 2 - t), s * D / 2)), z, z + FH)
            part(m, *sorted((s * (W / 2 - t), s * W / 2)), -D / 2 + t, D / 2 - t, z, z + FH)
            for i, x in enumerate(xs):
                _win(g, x, s * D / 2, z + 3.6, s, "x", (i + f) % 3)
            for i, y in enumerate(ys):
                _win(g, y, s * W / 2, z + 3.6, s, "y", (i + f + 1) % 3)
        for zz, k, h in ((z - .3, 1.0, .5), (z + .2, .5, .3)):
            for s in (-1, 1):
                bx(g, "Travertine", 0, s * (D / 2 + k / 2 - .1), zz, W + 2 * k, k, h, .08)
                bx(g, "Travertine", s * (W / 2 + k / 2 - .1), 0, zz, k, D, h, .08)


def _win(g, u, v, z, s, axis, kind):
    """벽에 붙인 창(벽면 v, 바깥 s). kind 0 = 덧문 열림·불빛, 1 = 화분, 2 = 덧문 닫힘"""
    def D(m, du, dv, zz, w, d, h, rz=0.0):
        bx(g, m, u + du, v + s * dv, z + zz, w, d, h, .04) if axis == "x" else bx(g, m, v + s * dv, u + du, z + zz, d, w, h, .04)
    D("Soot" if kind == 2 else "Lead", 0, .02, 0, 2.6, .1, 4)
    for du in (-1.5, 1.5):
        D("Travertine", du, .1, -.2, .45, .5, 4.4)
    D("Travertine", 0, .15, 4, 3.8, .6, .5)
    D("Travertine", 0, .25, -.5, 3.9, .9, .4)
    if kind == 2:
        for du in (-.66, .66):
            D("Wood", du, .16, .05, 1.22, .16, 3.9)
            for zz in (.5, 3.1):
                D("WoodLight", du, .28, zz, 1.1, .1, .26)
    else:
        D("Wood", 0, .1, 0, .18, .16, 4)
        D("Wood", 0, .1, 1.9, 2.6, .16, .18)
        for i in range(4):                                                                   # 네온 대신 어두운 호박빛 조각
            for j in range(6):
                D(W.TONES[(i * 3 + j * 5 + int(abs(u) + z)) % len(W.TONES)], (-.98, -.4, .4, .98)[i], .08, .05 + j * .65 + (.08 if j > 2 else 0), .52, .06, .58)
        for du in (-2.4, 2.4):
            D("Wood", du, .2, -.05, 1.2, .16, 4.1)
            for zz in (.5, 3.1):
                D("WoodLight", du, .3, zz, 1.05, .1, .26)
    if kind == 1:
        D("Terracotta", 0, .75, -.1, 2.8, .8, .8)
        for k in range(5):
            D("Herb", -1.1 + k * .55, .75, .6, .5, .6, .5 + .25 * (k % 3))


def insula_a(g):
    """빵집 인술라: 1층 빵집(앞 창구로 판다), 위는 세 든 집"""
    W, D, FH = 30.0, 30.0, 12.0
    part("BasaltLight", -16, 16, -16, 16, -1, .3)
    wall(g, "Brick", -15, 15, -14.2, .3, FH - .3, 1.6, [(-8, 9, 3.6, 9), (6.5, 9, 0, 9.5)])
    door(g, 6.5, -14.2, .3, 9, 9.5, "-y", 1.6, "빵집", (-15, 15, -15, 15, -.7, 12), a="PlasterOchre", b="WoodLight", peep=True)
    part("Brick", -15, 15, 13.4, 15, .3, FH)
    for s in (-1, 1):
        wall(g, "Brick", -13.4, 13.4, s * 14.2, .3, FH - .3, 1.6, [(-6, 4, 4, 8.5), (5, 4, 4, 8.5)] if s < 0 else [(-4, 4, 4, 8.5)], axis="y")
        for y in ((-6, 5) if s < 0 else (-4,)):
            pane(g, s * 14.2, y, 4.3, 4, 4.5, "y", s)
    quoins(g, W, D, .3, FH)
    _upper(g, W, D, FH, FH, 2, ("PlasterOchre", "PlasterOchre"), (-10, -3.4, 3.4, 10), (-9, 0, 9))
    for x, y, z, w, h in ((-13, -15.06, 15, 2.6, 3), (6.8, -15.06, 26, 2.2, 1.6), (12.6, -15.06, 31, 2.8, 2.4), (-6.6, -15.06, 33.4, 2.2, 1.4)):   # 회벽이 떨어진 자리
        for k in range(4):
            bx(g, "Brick", x + .5 * (k % 2) - .3, y, z + k * h / 4, w * (.7 + .1 * (k % 3)), .12, h / 4 - .06, .03)
    zb = FH + .4                                                                      # 발코니
    part("WoodLight", -14, 14, -18.8, -15, zb, zb + .4)
    for x in range(-13, 14, 13):
        bx(g, "Wood", x, -18.4, zb + .4, .5, .5, 3.6, .06)
    for k in range(27):
        bx(g, "Wood", -13 + k, -18.5, zb + .4, .16, .16, 3.0, .02)
        if k % 4 == 1:
            g["Wood"].obox(-13 + k, -16.6, zb - 1.3, .4, 3.8, .4, rx=-.62)
    bx(g, "WoodLight", 0, -18.5, zb + 3.4, 27.6, .5, .3, .06)
    for x, m in ((-9.6, "Linen"), (-7.2, "Fabric"), (4.4, "Linen"), (9.6, "FabricBlue")):
        bx(g, m, x, -18.85, zb + .7, 2.0, .12, 3.1, .04)
    for x in (-12, 1, 12.4):
        jar(g, x, -17.6, zb + .4, 1.0)
        for k in range(5):
            rod(g, "Herb", (x, -17.6, zb + 1.7), (x + .5 * math.cos(k * 1.3), -17.6 + .5 * math.sin(k * 1.3), zb + 2.9), .12, .02, 5)
    hip(g, 0, 0, 3 * FH, W, D, 6)
    part("Brick", 8, 11, 6, 9, 3 * FH, 3 * FH + 8)
    bx(g, "Travertine", 9.5, 7.5, 3 * FH + 8, 3.8, 3.8, .6, .1)
    g["Vent"].box(9.5, 7.5, 3 * FH + 9.4, .6, .6, .6)
    awning(g, -8, -15, 10.6, 10, 4)
    awning(g, 6.5, -15, 11.4, 9.6, 3.4, ("PlasterRed", "Linen"))
    sign(g, 13, -15, 10.6, "bread")
    # 안
    floor(g, -13.4, 13.4, -15, 13.4, .35, "plank")
    ceiling(g, -13.4, 13.4, -13.4, 13.4, 11.4, "x", 6)
    z = .4
    hit(-8, -14.2, 3.9, 9, .6, 5.4)                                                          # 트인 창구(물건은 보이고 몸은 못 넘는다)
    put(g, "Counter", -1.5, -8.5, z, -90, .85)                                               # 손님(문 쪽)과 빵 굽는 쪽을 가른다. 끝은 앞벽에, 안쪽 끝은 트임
    put(g, "Bread_Oven", -9.7, 9.9, z, 0, 1.15)
    put(g, "Shelf_Pantry", -1.2, 13.3, z, 0, .95)
    put(g, "Bread_Rack", -13.3, -8.2, z, -90, 1.0)
    put(g, "Dough_Table", -9, -1.6, z, 90, 1.0)                                                # 반죽 상과 그 옆 밀가루 함
    put(g, "Flour_Bins", -12.2, -1.6, z, -90, .95)
    put(g, "Pan_Rail", -9, -1.6, 10.7, 90, .9)
    put(g, "Food_Hang", 9.4, 11.4, 10.7, 0, .8)
    put(g, "Wall_Shelf", 13.3, 3.6, z + .9, 90, .9)
    put(g, "Wall_Pegs", 6.6, 13.3, z, 0, .8)
    put(g, "Sconce", 13.3, -5.6, z + 6, 90, .9)
    put(g, "Sconce", -13.3, 5.4, z + 6, -90, .8)
    put(g, "Lantern_Hang", 9, 6, 10.7, 0, .9)
    put(g, "Mat", 6.5, -11.4, z, 0, 1.1)
    put(g, "Floor_Wear_A", 1.6, 6.2, z, 0, 1.0)
    put(g, "Floor_Ash", -8.4, 6.2, z, 0, .8)
    for s, y, n in ((-1, -6, "Sill_Bottles"), (-1, 5, "Sill_Herbs"), (1, -4, "Sill_Candle")):
        put(g, n, s * 13.5, y, 4.35, 90, .8)
    put(g, "Sacks", 9.2, 12, z, 0, 1.0)
    put(g, "Table_Long", 5.6, 1.6, z, 90, .95)
    put(g, "Lararium", 13.2, 8.8, z, 90, .8)
    put(g, "Table_Round", 11.4, -11.4, z, 0, .9)
    put(g, "Rug", 4.6, -6.4, z + .04, 90, .7)
    put(g, "Tapestry", 13.3, -2, z + 1.4, 90, .9)
    put(g, "Chandelier", 4, -3, 10.7, 0, .85)
    put(g, "Chandelier", -7.6, -3, 10.7, 0, .85)
    for x in (-11.9, -9.2):                                                             # 창구 밑 식힘판: 갓 구운 빵이 밖에서 보인다
        bx(g, "WoodLight", x, -12.3, z + 3.3, 2.5, 2.0, .2, .05)
        for zz in (.5, 1.9):
            bx(g, "WoodLight", x, -12.3, z + zz, 2.3, 1.9, .14, .04)
            for i in range(2):
                F.loaf(g, x - .55 + 1.1 * i, -12.4, z + zz + .14, .42)
        for u in (-1.1, 1.1):
            for v in (-.85, .85):
                bx(g, "Wood", x + u, -12.3 + v, z, .18, .18, 3.3, .03)
        for i in range(6):
            F.loaf(g, x - .78 + .78 * (i % 3), -12.75 + .9 * (i // 3), z + 3.5, .36 + .03 * (i % 2))
    hit(-10.55, -12.3, z, 5.2, 2.1, 3.7)


def insula_b(g):
    """하숙 인술라: 앞은 다 같이 쓰는 방, 뒤는 침대 넷"""
    W, D, FH = 26.0, 44.0, 11.5
    part("BasaltLight", -14, 14, -23, 23, -1, .3)
    wall(g, "Brick", -13, 13, -21.2, .3, FH - .3, 1.6, [(-5, 9, 0, 9.5), (7, 5, 4, 9)])
    door(g, -5, -21.2, .3, 9, 9.5, "-y", 1.6, "하숙집", (-13, 13, -22, 22, -.7, 11.5), a="Verdigris", b="WoodLight", peep=True)
    pane(g, 7, -21.2, 4.3, 5, 5, "x", -1)
    part("Brick", -13, 13, 20.4, 22, .3, FH)
    for s in (-1, 1):
        ys = (-14, -2, 11) if s < 0 else (-6, 12)
        wall(g, "Brick", -20.4, 20.4, s * 12.2, .3, FH - .3, 1.6, [(y, 4, 4, 8.5) for y in ys], axis="y")
        for y in ys:
            pane(g, s * 12.2, y, 4.3, 4, 4.5, "y", s)
    quoins(g, W, D, .3, FH)
    _upper(g, W, D, FH, 11, 3, ("PlasterRed", "PlasterRed", "PlasterOchre"), (-7, 7), (-16, -8, 0, 8, 16))
    top = FH + 33
    for x, z, w, h in ((-1, 15, 3, 3), (10.6, 26, 2.4, 2), (-11, 30, 2.4, 3)):
        for k in range(4):
            bx(g, "Brick", x + .5 * (k % 2), -22.06, z + k * h / 4, w * (.7 + .1 * (k % 3)), .12, h / 4 - .06, .03)
    zb = FH + 11.4                                                                       # 옆 발코니
    part("WoodLight", 13, 16.4, -18, 18, zb, zb + .4)
    for k in range(37):
        bx(g, "Wood", 16.1, -18 + k, zb + .4, .16, .16, 3, .02)
        if k % 6 == 3:
            g["Wood"].obox(14.6, -18 + k, zb - 1.2, 3.4, .4, .4, ry=.62)
    bx(g, "WoodLight", 16.1, 0, zb + 3.4, .5, 36.6, .3, .06)
    for y, m in ((-12, "Linen"), (-9, "FabricBlue"), (4, "Fabric"), (7, "Linen")):
        bx(g, m, 16.5, y, zb + .6, .12, 2.4, 3.2, .04)
    hip(g, 0, 0, top, W, D, 5.6)
    awning(g, -5, -22, 11.0, 10.4, 3.8, ("FabricBlue", "Linen"))
    sign(g, 2.2, -22, 10.8, "bed")
    lathe(g, "Bronze", 11, -22.6, 8.6, [(.1, 0), (.4, .2), (.4, 1.2), (.1, 1.5)], 8)
    lathe(g, "Glow", 11, -22.6, 8.9, [(.3, 0), (.3, .8)], 8)
    # 안
    floor(g, -11.4, 11.4, -22, 20.4, .35, "plank")
    ceiling(g, -11.4, 11.4, -20.4, 20.4, 10.8, "x", 8)
    z = .4
    wall(g, "Plaster", -11.4, 11.4, 1, .3, 10.5, 1, [(0, 8, 0, 9)], trim="Wood")
    put(g, "Fireplace", 11.3, -12.5, z, 90, .8)
    put(g, "Table_Round", 1.0, -14.4, z, 0, .95)
    put(g, "Table_Long", -5.6, -6.2, z, 90, .9)
    put(g, "Counter", 6.8, -6.8, z, 0, .8)                                                    # 부엌 계산대: 오른끝은 벽, 왼끝 트임, 찬장까지 4.55
    put(g, "Shelf_Pantry", 7.2, .4, z, 0, .82)
    put(g, "Pan_Rail", 6.8, -6.9, 10.1, 0, .85)
    put(g, "Wall_Pegs", -7.9, .4, z, 0, .9)
    put(g, "Key_Board", -11.3, -18.6, z + .6, -90, .7)
    put(g, "Sconce", -11.3, -5.2, z + 6, -90, .8)
    put(g, "Lantern_Hang", -5.6, -6.2, 10.1, 0, .9)
    put(g, "Mat", -5, -18.4, z, 0, 1.1)
    put(g, "Floor_Wear_A", -.6, -9.6, z, 0, .9)
    put(g, "Floor_Ash", 7.2, -12.6, z, 90, .8)
    put(g, "Broom_Corner", 10.7, -2.2, z, 90, .8)
    put(g, "Plaster_Patch", -8.4, .42, z + 6.8, 0, .8)
    put(g, "Sill_Candle", 7, -20.6, 4.35, 0, .8)
    for s, y, n in ((-1, -14, "Sill_Herbs"), (-1, -2, "Sill_Bottles"), (-1, 11, "Sill_Candle"), (1, -6, "Sill_Bottles"), (1, 12, "Sill_Herbs")):
        put(g, n, s * 11.6, y, 4.35, 90, .8)
    put(g, "Wall_Shelf", 11.3, 6.4, z + 1.4, 90, .8)
    put(g, "Sconce", -5.4, 1.6, z + 6, 180, .8)
    put(g, "Sconce", 5.4, 1.6, z + 6, 180, .8)
    put(g, "Lantern_Hang", 0, 16.6, 10.1, 0, .9)
    put(g, "Mat", -7.2, 13.4, z, 0, .7)
    put(g, "Mat", 7.2, 13.4, z, 0, .7)
    put(g, "Floor_Wear_B", 0, 5, z, 90, .9)
    put(g, "Sacks", 7, -19.3, z, 180, .9)
    for k in range(4):                                                                        # 화덕 옆 장작 더미(마구리가 방 쪽)
        for i in range(5 - k):
            y = -17.55 + .23 * k + i * .46
            log(g, (9.35 + .08 * ((i + k) % 3), y, z + .23 + k * .4), (11.3, y + .03 * (k - 1), z + .23 + k * .4), .22)
    hit(10.3, -16.65, z, 2.1, 2.5, 1.8)
    put(g, "Rug", -4.6, -14.4, z + .04, 90, .8)
    put(g, "Tapestry", -11.3, -9, z + 1.4, -90, .9)
    for x, y, r in ((-7.4, 3.3, 90), (7.4, 3.3, -90), (-7.4, 18.6, 90), (7.4, 18.6, -90)):          # 침대 넷은 네 구석, 가운데는 비운다
        put(g, "Bed", x, y, z, r, .86)
    for s in (-1, 1):
        put(g, "Chest", s * 10.4, 10.9, z, 90 * s, .62)
        put(g, "Oil_Lamp", s * 10.7, 7.2, z, 0, .9)
    put(g, "Wardrobe", -2.2, 20.3, z, 0, .8)
    put(g, "Wash_Stand", 2.2, 20.3, z, 0, .95)
    put(g, "Rug", 0, 10.4, z + .04, 90, .75)
    for y in (-11, 10.6):
        put(g, "Chandelier", 0, y, 10.1, 0, .75)


def taberna_row(g):
    """가게 줄 넷: 그릇 · 옷감 · 무구 · 먹거리. 40 x 21, 가게 하나 안 9 x 14.6. 문(폭 4.3)과 물건 내놓은 창이 번갈아 놓이고, 계산대 뒤 4.5 · 옆 틈 4.6"""
    H, Y1 = 10.5, 13.2
    part("BasaltLight", -21, 21, -7, 15, -1, .3)
    cs = ((-15, 1, "그릇 가게", "PlasterRed", "WoodLight"), (-5, -1, "옷감 가게", "Verdigris", "WoodLight"), (5, 1, "무구점", "Wood", "Leather"), (15, -1, "먹거리 가게", "PlasterOchre", "Leather"))   # (가운데, 창 쪽, …문 빛깔)
    wall(g, "PlasterOchre", -20, 20, -2, .3, H - .3, 1.2, [v for x, e, *_ in cs for v in ((x - e * 2.15, 4.3, 0, 8.4), (x + e * 2.7, 3.0, 3.1, 8.0))])
    part("PlasterOchre", -20, 20, Y1, Y1 + 1.2, .3, H)
    for x in (-20, -10, 0, 10, 20):
        part("PlasterOchre" if abs(x) == 20 else "Brick", x - .5, x + .5, -1.4, Y1, .3, H)
        R.column(g, x * .98, -6, .3, 8.2, .6, "tuscan", "Travertine", base=True)
        hit(x * .98, -6, .3, 1.3, 1.3, 8.2)
    R.entablature(g, -20.6, 20.6, -6.8, -5.2, 8.5, 1.5, "Travertine")
    gable(g, 0, 4, H, 41, 22, 5, "x", [(-21.7, 3), (9, 21.7)], end="PlasterOchre", over=.7)
    ceiling(g, -19.5, 19.5, -1.4, Y1, H - .5, "y", 12)
    part("WoodLight", -20, 20, -5.4, -2.6, H - .5, H - .1)
    z = .4
    for i, (x, e, label, a, b) in enumerate(cs):
        door(g, x - e * 2.15, -2, .3, 4.3, 8.4, "-y", 1.2, label, (x - 5 - .5 * (i == 0), x + 5 + .5 * (i == 3), -2.6, Y1 + 1.2, -.7, H), a=a, b=b)
        floor(g, x - 4.5, x + 4.5, -2.6, Y1, .35, "plank" if i % 2 else "slab")
        put(g, "Chandelier", x, 2.2, H - 1.0, 0, .5)
        put(g, "Chandelier", x, 9.2, H - 1.0, 0, .5)
        awning(g, x, -6.8, 8.6, 8.4, 3, (("Fabric", "Linen"), ("FabricBlue", "Linen"), ("PlasterRed", "FabricGold"), ("FabricGold", "Linen"))[i], 1.1)
        put(g, "Counter_Small", x + e * 2.3, 5.9, z, 0, 1.0)
        w = x + e * 2.7                                                                    # 물건 내놓은 창: 앞으로 낸 좌판, 양옆에 접은 널문, 위로 말아 올린 발
        hit(w, -2, 3.4, 3.0, .5, 4.9)
        bx(g, "WoodLight", w, -2.5, 3.36, 3.5, 2.1, .16, .04)
        for u in (-1.4, 1.4):
            rod(g, "Wood", (w + u, -2.66, 2.0), (w + u, -3.4, 3.36), .09, seg=8)
        for k in range(3):                                                                  # 창 옆에 세 겹으로 접힌 널문
            bx(g, a if k % 2 else b, w + e * (1.36 - .02 * k), -2.66 - .15 * k, 3.56, .62, .12, 4.6, .03)
            for zz in (4.2, 7.2):
                bx(g, "Iron", w + e * (1.36 - .02 * k), -2.66 - .15 * k, zz, .64, .15, .16, .02)
        rod(g, "Linen", (w - 1.4, -1.5, 7.85), (w + 1.4, -1.5, 7.85), .22, seg=12)
        for u in (-.9, .9):
            rod(g, "Leather", (w + u - .06, -1.5, 7.85), (w + u + .06, -1.5, 7.85), .24, seg=12)
    zs = 3.52                                                                              # 좌판 윗면
    for n, x, y, zz, r, k in (("Sconce", -10.55, 6, 6, 90, .7), ("Sconce", -9.45, 2, 6, -90, .7), ("Sconce", 9.45, 6, 6, 90, .7), ("Sconce", 10.55, 3, 6, -90, .7), ("Mat", -17.1, .2, .4, 0, .8), ("Mat", -2.9, .2, .4, 0, .8), ("Mat", 2.9, .2, .4, 0, .8), ("Mat", 17.1, .2, .4, 0, .8),
                              ("Wall_Shelf", -10.55, 10.4, 1.6, 90, .8), ("Wall_Shelf", -19.45, 3.4, 1.9, -90, .8), ("Wall_Pegs", -9.45, -.0, 2.4, -90, .6), ("Wall_Shelf", .55, 2.2, 1.6, -90, .8), ("Wall_Pegs", 9.45, 1.6, 1.0, 90, .8), ("Tool_Wall", .55, 9, .2, -90, .8), ("Wall_Map", 9.45, 10.2, 1.6, 90, .7),
                              ("Wall_Shelf", 19.45, 9.6, 1.6, 90, .8), ("Food_Hang", 15, 10.9, 9.2, 0, .9), ("Food_Hang", 13.2, 1.8, 9.2, 90, .7), ("Floor_Wear_A", -15, 3.2, .4, 0, .7), ("Floor_Wear_B", 5.2, 2.6, .4, 0, .8), ("Floor_Wear_A", 15.2, 9.4, .4, 0, .7),
                              ("Plaster_Patch", 19.45, 3, 6.4, 90, .7)):
        put(g, n, x, y, zz, r, k)
    put(g, "Shelf_Ware", -15, 13.1, z, 0, .95)                                                 # 그릇
    for x, y, s, m in ((-13.6, -.75, 1.5, "Terracotta"), (-12.5, -.6, 1.2, "Travertine"), (-11.3, -.7, 1.6, "Terracotta"), (-19.1, 9.6, 1.4, "Terracotta"), (-19.05, 10.7, 1.1, "Travertine")):
        jar(g, x, y, z, s, m)
    hit(-12.4, -.65, z, 3.6, 1.4, 2.2)
    for x, s, m in ((-13.3, .62, "Travertine"), (-12.6, .5, "Terracotta"), (-12.0, .66, "Terracotta")):
        jar(g, x, -2.9, zs, s, m)
    F.plate(g, -13.0, -2.1, zs, .36)
    F.plate(g, -12.1, -2.1, zs, .36, "Bronze")
    put(g, "Shelf_Cloth", -5, 13.1, z, 0, .95)                                                  # 옷감
    put(g, "Tapestry", -.55, 1.6, z + .8, 90, .95)
    put(g, "Rug", -4.6, 9, z + .04, 0, .55)
    put(g, "Chest", -7.7, -.5, z, 180, .7)
    for k, m in enumerate(("Fabric", "FabricGold", "FabricBlue", "Linen", "PlasterRed")):
        rod(g, m, (-9.05, 7.6 + .62 * k, z), (-9.2, 7.6 + .62 * k, z + 5.2 - .4 * (k % 2)), .29, seg=14)
    for k, m in enumerate(("Fabric", "FabricGold", "Linen", "FabricBlue")):
        bx(g, m, -8.35 + .64 * (k % 3), -2.85 + .1 * (k % 2), zs + (.42 if k == 3 else 0), .6 if k < 3 else 1.1, 1.1, .4, .1, rz=.08 * (k - 1))
    put(g, "Weapon_Rack", 5, 13.1, z, 0, .92)                                                   # 무구
    put(g, "Armor_Stand", 7.7, -.35, z, 180, .9)
    for x, l in ((7.0, 1.7), (7.6, 1.5), (8.2, 1.8)):                                           # 좌판 위 단검
        bx(g, "Silver", x, -2.95, zs, .16, l * .62, .06, .02)
        bx(g, "Bronze", x, -2.95 + l * .33, zs, .5, .12, .1, .02)
        rod(g, "Leather", (x, -2.95 + l * .33, zs + .07), (x, -2.95 + l * .56, zs + .07), .07, seg=8)
    put(g, "Shelf_Pantry", 15, 13.1, z, 0, .95)                                                 # 먹거리
    put(g, "Sacks", 12.5, -.6, z, 180, .6)
    for i in range(6):
        F.loaf(g, 11.5 + .78 * (i % 3), -3.1 + .75 * (i // 3), zs, .34)


def watchtower(g):
    """망루: 아래는 초소, 사다리로 망대에 오른다"""
    part("BasaltLight", -8, 8, -8, 8, -1, .3)
    wall(g, "BasaltLight", -7, 7, -6, .3, 13.7, 2, [(0, 7.6, 0, 9.4)])
    door(g, 0, -6, .3, 7.6, 9.4, "-y", 2, "망루", (-7, 7, -7, 7, -.7, 24), "heavy", sill="BasaltLight")
    part("BasaltLight", -7, 7, 5, 7, .3, 14)
    for s in (-1, 1):
        wall(g, "BasaltLight", -5, 5, s * 6, .3, 13.7, 2, [(0, 1.6, 5, 9)], axis="y")
        L.transformed(g, Matrix.Translation((s * 6, 0, 5.3)) @ Matrix.Rotation(PI / 2, 4, "Z"), W.glazing, 1.6, 4, "rect", 1)
    quoins(g, 14.0, 14.0, .3, 14, "Travertine", 1.75)
    floor(g, -5, 5, -7, 5, .35, "slab")
    for x0, x1, y0, y1 in ((-7.6, 7.6, -7.6, 2.1), (-7.6, 2.1, 2.1, 7.6), (5.7, 7.6, 2.1, 7.6), (2.1, 5.7, 5.7, 7.6)):   # 사다리 구멍 뺀 마루
        part("WoodLight", x0, x1, y0, y1, 14, 14.6)
    bx(g, "Travertine", 0, -7.6, 13.4, 16, 1, .7, .1)
    bx(g, "Travertine", 0, 7.6, 13.4, 16, 1, .7, .1)
    for s in (-1, 1):
        bx(g, "Travertine", s * 7.6, 0, 13.4, 1, 15, .7, .1)
        for u in (-4.5, 0, 4.5):
            bx(g, "Wood", s * 7.4, u, 12.6, 1.6, .5, .8, .06)
            bx(g, "Wood", u, s * 7.4, 12.6, .5, 1.6, .8, .06)
    PARTS.append(["TRUSS", 3.9, 3.9, 9.3, 2, 2, 18, 0])
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(g, "Wood", sx * 7, sy * 7, 14.6, .8, .8, 9, .08)
            g["Wood"].obox(sx * 5.8, sy * 7, 22.4, 3, .4, .4, ry=-sx * .75)
            g["Wood"].obox(sx * 7, sy * 5.8, 22.4, .4, 3, .4, rx=sy * .75)
            hit(sx * 7, sy * 7, 14.6, .8, .8, 9)
        for zz in (15.6, 17.4):
            bx(g, "WoodLight", 0, sx * 7, zz, 13.4, .3, .4, .05)
            bx(g, "WoodLight", sx * 7, 0, zz, .3, 13.4, .4, .05)
        for k in range(9):
            bx(g, "Wood", -5.6 + 1.4 * k, sx * 7, 14.6, .2, .2, 3, .02)
            bx(g, "Wood", sx * 7, -5.6 + 1.4 * k, 14.6, .2, .2, 3, .02)
        hit(0, sx * 7.1, 14.6, 14, .5, 3.4)
        hit(sx * 7.1, 0, 14.6, .5, 14, 3.4)
    hip(g, 0, 0, 23.8, 14.0, 14.0, 5.4)
    rod(g, "Wood", (0, 0, 29), (0, 0, 36), .16, seg=6)
    for k in range(4):
        g["Fabric"].box(.9 + k * .9, .1 * math.sin(k * 1.4), 34.6 - .08 * k, .92, .12, 2.2)
    c = -5.2                                                                                                       # 봉화(남서 구석)
    lathe(g, "Bronze", c, c, 14.6, [(.9, 0), (.5, .3), (.4, 1.6), (1.3, 2.2), (1.4, 2.6)], 20)
    for k in range(4):
        lathe(g, "Glow", c + .4 * math.cos(k * 1.6), c + .4 * math.sin(k * 1.6), 16.9, [(.25, 0), (.36, .5), (.01, 1.4)], 8)
    g["LampPt"].box(c, c, 18.4, .5, .5, .5)
    hit(c, c, 14.6, 2.4, 2.4, 2.4)
    for x, y in ((6.25, 2.8), (6.25, 4.5), (6.2, 6.2), (4.4, 6.25), (2.8, 6.25)):                                    # 구멍 뒤 난간에 붙여 세운 화살통
        lathe(g, "Wood", x, y, 14.6, [(.44, 0), (.56, .5), (.6, 1.1), (.55, 1.8), (.48, 2.2)], 16)
        for zz, q in ((.3, .54), (1.7, .575)):
            lathe(g, "Iron", x, y, 14.6 + zz, [(q, 0), (q + .03, .05), (q, .18)], 16)
        for k in range(7):
            a = k * 2.4 + x
            rod(g, "WoodLight", (x + .2 * math.cos(a), y + .2 * math.sin(a), 16.6), (x + .34 * math.cos(a), y + .34 * math.sin(a), 18.2 + .1 * (k % 3)), .035, seg=5)
            bx(g, ("Linen", "Fabric")[k % 2], x + .335 * math.cos(a), y + .335 * math.sin(a), 17.8 + .1 * (k % 3), .16, .03, .4, .005, rz=a)
    hit(6.25, 4.4, 14.6, 1.15, 4.6, 3.4)
    hit(4.0, 6.25, 14.6, 3.6, 1.15, 3.4)
    lathe(g, "Bronze", 3.6, -4.6, 21, [(1.2, 0), (1.1, .3), (.7, 1.4), (.3, 1.7)], 12)                               # 종
    rod(g, "Wood", (0, -4.6, 22.9), (7, -4.6, 22.9), .2, seg=6)
    put(g, "Weapon_Rack", -4.95, .4, .4, -90, .8)
    put(g, "Chest", -1.9, 4.0, .4, 0, .75)
    put(g, "Oil_Lamp", 4.4, -4.4, .4, 0, .85)
    put(g, "Chandelier", -.6, -.6, 13.9, 0, .6)


JOBS = [("Temple_Ignus", "KIg", temple_ignus), ("Temple_Small", "KSm", temple_small), ("Temple_Archive", "KAr", temple_archive), ("Basilica", "KBa", basilica), ("Thermae", "KTh", thermae),
        ("Palatium", "KPa", palatium), ("Insula_A", "KIA", insula_a), ("Insula_B", "KIB", insula_b), ("Taberna_Row", "KTa", taberna_row), ("Watchtower", "KWt", watchtower)]
VIEW = {  # 밖에서 본 카메라, 안에서 본 카메라들 [(자리, 바라볼 곳)]
    "Temple_Ignus": [((46, -92, 30), (0, 0, 20)), ((0, -26, 11), (0, 20, 12)), ((-8, 4, 12), (10, 36, 14)), ((8, 30, 11), (-8, -8, 10))],
    "Temple_Small": [((26, -46, 16), (0, 0, 11)), ((0, -10, 8.5), (0, 14, 8)), ((6, 0, 10), (-5, 16, 6))],
    "Temple_Archive": [((-26, -46, 16), (0, 0, 11)), ((0, -10, 8.5), (0, 14, 8)), ((6, 0, 10), (-5, 16, 6))],
    "Basilica": [((66, -92, 40), (0, 0, 12)), ((0, -26, 7.5), (0, 16, 9)), ((-10, -5, 8), (40, 1, 9)), ((-2, 16, 9), (-42, 12, 6)), ((40, -13, 9), (-10, 4, 9))],
    "Thermae": [((56, -92, 46), (0, 0, 14)), ((0, -34, 7), (0, 10, 7)), ((-10, -6, 9), (8, 18, 6)), ((-17, -4, 9), (-26, 20, 4)), ((17, -6, 9), (28, 18, 4))],
    "Palatium": [((70, -120, 46), (0, 0, 22)), ((0, -26, 14), (0, 22, 16)), ((-22, -18, 15), (-40, 20, 13)), ((22, -16, 15), (42, 20, 13)), ((10, 18, 18), (-14, -20, 14))],
    "Insula_A": [((34, -52, 18), (0, 0, 17)), ((6.5, -17, 6), (-4, 8, 5)), ((11, -11, 9), (-10, 10, 4)), ((-11, 4, 8), (12, 0, 4))],
    "Insula_B": [((40, -58, 22), (0, 0, 22)), ((-5, -24, 6), (3, 0, 5)), ((-9, -18, 9), (9, -4, 4)), ((0, 2.4, 7.5), (0, 20, 3))],
    "Taberna_Row": [((24, -34, 14), (0, 0, 5))],
    "Watchtower": [((26, -38, 14), (0, 0, 14)), ((0, -12, 6), (0, 4, 5)), ((4, -4, 9), (-4, 4, 3))],
}


HALLS = ("Temple_Ignus", "Basilica", "Thermae", "Palatium")      # 큰 건물 넷은 KalodorHalls_<이름>_<번호>.fbx 로 따로 낸다(KalodorKit.fbx 엔 나머지 여섯)


def solid(parts):
    """부품을 메시로(겹친 면 검사·미리보기용)"""
    pv = R.G("pv")
    for m, x, y, z, w, d, h, r in parts:
        if m:
            pv["Wood" if m == "TRUSS" else m].obox(x, y, z, w, d, h, rz=math.radians(r))
    return pv


def apart(objs, name):
    """겹친 면(반짝임)을 벌린다. 뒤집힌 덩이를 바로 한 뒤(tidy)라야 면의 앞뒤가 맞는다"""
    bms = {}
    for o in objs:
        k = o.name.split("_")[1]
        Z.LOOK[k] = Z.LOOK.get(k.split("~")[0], k)
        bms[k] = SimpleNamespace(bm=bmesh.new())
        bms[k].bm.from_mesh(o.data)
    moved, left = Z.fix(bms, name, Z.collect(solid(PARTS), "부품", movable=False), passes=12)
    print("  %s 겹친 면: 민 것 %d, 남음 %d" % (name, moved, left), *Z.LEFT[:12])
    for o in objs:
        bms[o.name.split("_")[1]].bm.to_mesh(o.data)
        bms[o.name.split("_")[1]].bm.free()
    return ["%s 겹친 면 %d" % (name, left)] if left else []


def lots(objs):
    """FBX 하나에 삼각형 17만(약 7MB)까지 담아 나눈다"""
    out, run = [[]], 0
    for o in objs:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if out[-1] and run + t > LOT:
            out, run = out + [[]], 0
        out[-1].append(o)
        run += t
    return out


LOT = 170000


def main():
    """인자 없음 = 여섯 채 → KalodorKit.fbx. 이름 = 그 건물만 지어 봄. fbx = 큰 건물(이름을 주면 그것만)을 KalodorHalls_* 로 낸다. noshot = 그림 없이"""
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ship, shots = "fbx" in args, "noshot" not in args and "fbx" not in args
    args = [a for a in args if a not in ("noshot", "fbx")]
    L.clear_scene()
    Z.LOOK = Z.looks("Roman_Kit.luau")
    out = os.environ.get("KAL_OUT", HERE)
    keep, data, bad = [], {}, []
    for name, pre, fn in JOBS:
        big = name in HALLS
        if name not in args if args else big != ship:
            continue
        PARTS.clear()
        DOORS.clear()
        FURNS.clear()
        g = R.G(pre)
        fn(g)
        pts = F.points(g)
        mine, tris = F.finish(g, 18000) if big else F.finish(g)
        if big or F.check(mine):
            KS.tidy(mine)
        if big:
            bad += apart(mine, name)
            bad += ["%s 메시 2만 넘음" % o.name for o in mine if sum(len(p.vertices) - 2 for p in o.data.polygons) > 20000]
        bad += F.check(mine)
        data[name] = {"parts": [list(p) for p in PARTS], "doors": [list(d) for d in DOORS], "furn": [list(f) for f in FURNS], **pts}
        print("  %-14s 메시 %2d  삼각형 %6d  부품 %3d  안 보이는 상자 %3d" % (name, len(mine), tris, sum(1 for p in PARTS if p[0]), sum(1 for p in PARTS if not p[0])))
        if shots:
            for o in keep:
                o.hide_render = True
            pv = solid(PARTS)                                                                # 부품은 미리보기에만
            tmp = [pv[k].finish() for k in R.PALETTE]
            for i, (a, b) in enumerate(VIEW[name]):
                L.render(out, "%s_%d" % (name, i), a, b, (960, 600))
            for o in tmp:
                bpy.data.objects.remove(o, do_unlink=True)
        if ship:
            for f in os.listdir(HERE):
                if f.startswith("KalodorHalls_%s_" % name) and f.endswith(".fbx"):
                    os.remove(os.path.join(HERE, f))
            for i, lot in enumerate(lots(mine), 1):
                f = "KalodorHalls_%s_%d.fbx" % (name, i)
                print("  %s 메시 %d %.1fMB" % (f, len(lot), KS.export(lot, os.path.join(HERE, f))))
        keep += mine
    print("@@ 이상:", bad or "없음")
    boxes = {"_hit": {"F_" + k: v for k, v in HIT.items()}}
    if args and os.environ.get("KAL_JSON"):                                                 # 몇 채만 지어 tools/geo_walk.py 로 볼 때
        json.dump({**data, **boxes}, open(os.environ["KAL_JSON"], "w", encoding="utf-8"), ensure_ascii=False)
    if ship or not args:                                                                    # 지은 건물 칸만 갈아 끼운다
        path = os.path.join(HERE, "KalodorKit.json")
        old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        json.dump({**old, **data, **boxes}, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    if not args and not ship:
        print("  KalodorKit.fbx %.1fMB" % KS.export(keep, os.path.join(HERE, "KalodorKit.fbx")))
    print("done")


if __name__ == "__main__":
    main()
