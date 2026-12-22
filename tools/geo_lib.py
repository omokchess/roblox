# -*- coding: utf-8 -*-
"""
geo_lib.py — 지열지대 구역 파일(geo_field.py …)이 함께 쓰는 도구(2026-12-23). 시범 구역(geo_pilot.py)의 벽 본보기·돌판·물건을 그대로 쓴다.

  L = Land()            바닥 높이. L.at(x, z) = 배치표(geo_plan_draw)의 땅·덩어리 높이와 L.add 로 얹은 판 가운데 높은 것
  plates(P, L, 표)       바닥 판: (x0, x1, z0, z1, 윗면, 색[, 재질])
  tops(P, L, 표)         덩어리 윗면 판(재 얹힘): (x0, x1, z0, z1, 윗면)
  walls(P, L, 표)        기둥 벽: geo_pilot.WALLS 와 같은 줄 (이름, 축, 자리, 바깥 ±1, 시작, 끝, 윗면, 앞으로 나오는 한도, 본보기 순서)
  road(P, L, 점들, 폭, 첫 줄)   돌판 길: 평지는 돌판만, 오르막은 1 씩 오르는 밑돌 + 돌판. 점 = (x, z, 높이)
  dress(P, L, Z)        Z 의 손 표(LAMPS·FALLEN·SHARDS·TREES·VENTS·DREGS·CLUMPS·RUINS·CRATES·BARRELS·AMPHORAE·SIGNS·MARKS·SPANS·SPECIAL)를 놓는다
"""
import math

import geo_pilot as Z0
import geo_plan_draw as G
import geo_props as O

LAYERS = [(G.GROUND, 1), (G.MASS, 2), (G.HOLES, 0), (G.MASS_IN, 0), (G.LAVA, 0), (G.ISLANDS, 0)]


def base(x, z):
    """geo_plan_draw.raster 와 같은 순서로 한 자리의 높이(건물 빼고)"""
    h = G.SEA
    for rows, mode in LAYERS:
        for b in rows:
            if b[0] <= x <= b[1] and b[2] <= z <= b[3] and (mode != 2 or b[4] > h):
                h = b[4]
    for b in G.CUTS:
        if b[0] < x < b[1] and b[2] < z < b[3]:
            h = G.SEA
    return h


class Land:
    def __init__(self):
        self.b = []

    def add(self, x0, x1, z0, z1, y):
        self.b.append((x0, x1, z0, z1, y))

    def at(self, x, z, default=None):
        v = [b[4] for b in self.b if b[0] <= x <= b[1] and b[2] <= z <= b[3]]
        return max(v + [base(x, z)])


def plates(P, L, rows, thick=2.0):
    for x0, x1, z0, z1, y, c, *mat in rows:
        P.box("판", x0, x1, min(y - thick, L.at((x0 + x1) / 2, (z0 + z1) / 2) - 1), y, z0, z1, c, mat[0] if mat else "Basalt")
    for x0, x1, z0, z1, y, *_ in rows:
        L.add(x0, x1, z0, z1, y)


def tops(P, L, rows):
    for x0, x1, z0, z1, y in rows:
        P.box("바위윗판", x0, x1, min(y - 4, base((x0 + x1) / 2, (z0 + z1) / 2) - 2), y, z0, z1, "col1")
        P.box("재", x0 + 1, x1 - 1, y, y + .7, z0 + 1, z1 - 1, "cap", "Sand")


def walls(P, L, rows):
    for w in rows:
        Z0.wall(P, L, *w)


SIDE = ["col1", "col0", "col2", "col1", "col3", "col0", "col2", "col3"]


def road(P, L, pts, w=16, first=0, side=True):
    """길 하나. side: 오르막 밑돌을 양옆으로 조금씩 다르게 내밀어 돌기둥 노반으로 보이게"""
    k, i = w / 16, first
    group = P.group
    P.group = "길"
    for n, ((ax, az, ah), (bx, bz, bh)) in enumerate(zip(pts, pts[1:])):
        length, yaw = math.hypot(bx - ax, bz - az), math.degrees(math.atan2(bx - ax, bz - az))
        rise = abs(bh - ah)
        steps = math.ceil(rise) if rise else 0
        q = 0.0
        P.push(ax, 0, az, yaw)
        ux, uz = (bx - ax) / length, (bz - az) / length
        s = 0
        while q < length - 1.5:
            row = Z0.ROWS[i % len(Z0.ROWS)]
            d = length / steps if steps else min(row[0], length - q)
            y = ah + (bh - ah) * (s + .5) / steps if steps else ah
            mx, mz = ax + ux * (q + d / 2), az + uz * (q + d / 2)
            low = min(L.at(mx + uz * t, mz - ux * t) for t in (-w / 2 - 1, 0, w / 2 + 1))
            if steps or low < y - 1:
                e = (.9 + .35 * ((i * 7) % 5), .9 + .35 * ((i * 3 + 2) % 5)) if side else (.6, .6)
                P.box("노반", -w / 2 - e[0], w / 2 + e[1], min(low, y) - 1.5, y, q - .05, q + d + .05, SIDE[(i * 3) % 8] if y - low > 3 else "ashD")
            top = y if (steps or low < y - 1) else None
            for j, (l, r, up) in enumerate(row[1]):
                l, r = l * k, r * k
                f = top if top is not None else max(L.at(mx + uz * t + ux * e_, mz - ux * t + uz * e_) for t in (l + .5, (l + r) / 2, r - .5) for e_ in (-d * .4, 0, d * .4))
                if abs(f - y) > 1.2:
                    f = y
                P.box("길돌", l, r, f - 1.2, f + .3 + (up - .3) * (.3 if steps else 1), q + .2, q + d - .2, Z0.ROWTONE[(i * 2 + j) % len(Z0.ROWTONE)], "Slate")
            q += d
            i += 1
            s += 1
        P.pop()
    for (x, z, y), prev in zip(pts[1:-1], pts):                                          # 꺾이는 곳 판
        low = L.at(x, z)
        if low < y - .6 or prev[2] != y:
            P.box("길목", x - w / 2 - .7, x + w / 2 + .7, min(low, y) - 2, y - .04, z - w / 2 - .7, z + w / 2 + .7, "basaltM")
            P.box("길돌", x - w / 2 + 1, x + w / 2 - 1.4, y - 1, y + .27, z - w / 2 + 1.2, z + w / 2 - 1, "stoneD", "Slate")
    P.group = group


def dress(P, L, Z):
    g = lambda name: getattr(Z, name, [])

    def at(x, z, yaw=0, dy=0.0):
        P.push(x, L.at(x, z) + dy, z, yaw)
    P.group = "폐허"
    for name, x, z, yaw, ws, cols, bits in g("RUINS"):
        at(x, z, yaw)
        O.ruin(P, ws, cols, bits)
        P.pop()
    P.group = "덩이"
    for kind, x, z, yaw, k, h in g("CLUMPS"):
        y = L.at(x, z)
        P.push(x, y, z, yaw)
        O.clump(P, Z0.CLUMP[kind], k, h, 30 if y < 0 else 5)
        P.pop()

    P.group = "등불"
    for x, z, yaw in g("LAMPS"):
        at(x, z, yaw)
        O.lamp(P)
        P.pop()
    P.group = "잔해"
    for x, z, ln, w, yaw, tilt, sink, tone in g("FALLEN"):
        at(x, z, yaw)
        P.put("쓰러진 기둥", (ln, w, w), (0, w / 2 - sink, 0), Z0.TONE[tone], "Basalt", (6, 0, tilt))
        P.put("재", (ln * .8, .4, w * .7), (.4, w - sink + .05, 0), "cap", "Sand", (6, 0, tilt), hit=False)
        P.put("부러진 토막", (w * .9, w * .86, w * .94), (ln / 2 + w * .9, w * .3, w * .3), Z0.TONE[(tone + 1) % 4], "Basalt", (14, 32, 8))
        P.pop()
    for x, y, z, ln, w, yaw, tilt, tone in g("SPANS"):
        P.push(x, y, z, yaw)
        P.put("걸린 기둥", (w, w, ln), (0, 0, 0), Z0.TONE[tone], "Basalt", (tilt, 0, 4))
        P.put("재", (w * .7, .5, ln * .8), (0, w / 2 + .1, 0), "cap", "Sand", (tilt, 0, 4), hit=False)
        P.pop()
    for x, z, h, w, yaw, lean in g("SHARDS"):
        at(x, z, yaw)
        O.shard(P, h, w, lean)
        P.pop()
    for group, table, fn in (("나무", "TREES", lambda h, yaw, kind: (yaw, lambda: O.tree(P, h, kind))),
                             ("김", "VENTS", lambda s: (int(s * 37) % 50, lambda: O.vent(P, s))),
                             ("찌꺼기", "DREGS", lambda s, yaw: (yaw, lambda: O.dreg(P, s))),
                             ("물건", "CRATES", lambda s, yaw, dy: (yaw, lambda: O.crate(P, s), dy)),
                             ("물건", "BARRELS", lambda: (0, lambda: O.barrel(P))),
                             ("물건", "AMPHORAE", lambda lie, yaw: (yaw, lambda: O.amphora(P, lie))),
                             ("물건", "SIGNS", lambda yaw, arms: (yaw, lambda: O.signpost(P, arms))),
                             ("물건", "MARKS", lambda yaw: (yaw, lambda: O.marker(P)))):
        P.group = group
        for x, z, *a in g(table):
            yaw, make, *dy = fn(*a)
            at(x, z, yaw, *dy)
            make()
            P.pop()
    P.group = "볼거리"
    for name, size, pos, color, mat, r, extra in g("SPECIAL"):
        P.put(name, size, pos, color, mat, r, **extra)
