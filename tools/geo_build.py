# -*- coding: utf-8 -*-
"""
geo_build.py — 지열지대를 부품 표로 짓는다(2026-12-19). 배치표 = geo_plan_draw.py, 꾸미는 구역 = geo_pilot.py(나루·검은 기둥 협곡).

  python tools/geo_build.py          → tools/geo_out/parts.json + 검사(반짝임·길 폭·단차·부품 수)
  그다음  blender -b -P tools/geo_preview.py -- [번호,…]   (사람 눈높이로 보기)
          lune run tools/geo_pack.luau                     (Studio 에 넣을 tools/geo_out/Geothermal.rbxm)

부품 한 줄 = [무리, 이름, 모양, 재질, [r,g,b], [크기 셋], [자리 셋 + 돌림 아홉], 비침, 부딪힘, 딸린 것 또는 null]
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo_plan_draw as G  # noqa: E402

OUT = os.environ.get("GEO_DATA") or os.path.join(HERE, "geo_out")
SEA, BED = G.SEA, -28.0

# 색: 탑의 지열지대 배경(ArenaThemes/Volcano.luau)과 같은 표
C = {
    "col0": (44, 40, 41), "col1": (54, 49, 48), "col2": (66, 60, 57), "col3": (36, 33, 37),
    "ash": (92, 86, 82), "ashD": (78, 72, 69), "ashL": (108, 101, 95), "cap": (134, 125, 118),
    "basalt": (44, 40, 41), "basaltM": (58, 52, 51), "basaltL": (74, 68, 65), "sand": (62, 58, 58), "sandD": (50, 47, 48),
    "stone": (112, 106, 104), "stoneD": (88, 83, 82), "stoneL": (132, 125, 120), "marble": (156, 148, 138),
    "brick": (108, 73, 59), "brickD": (86, 57, 47), "brickL": (128, 90, 72), "tile": (122, 62, 44), "tileD": (98, 48, 36),
    "wood": (84, 62, 46), "woodD": (60, 44, 34), "woodL": (110, 84, 62), "char": (34, 30, 30), "charL": (52, 46, 44),
    "iron": (62, 60, 66), "bronze": (150, 120, 72), "bronzeD": (112, 86, 50), "rope": (134, 112, 80), "cloth": (124, 44, 34), "clothD": (92, 34, 28),
    "obsid": (26, 24, 31), "lava": (226, 66, 12), "lavaH": (236, 98, 24), "lavaD": (150, 36, 10), "crust": (92, 62, 54),
    "sulfur": (178, 156, 84), "sulfurD": (138, 112, 62), "abyss": (126, 74, 214), "dregs": (24, 21, 27), "glass": (222, 146, 72), "sea": (40, 52, 60), "arena": (138, 126, 102), "herb": (86, 104, 58), "herbD": (62, 76, 44), "hot": (78, 160, 148), "hotL": (150, 184, 170), "rime": (176, 164, 140),
}


def rot(rx, ry, rz):
    """도 단위. 먼저 ry(제자리 돌림), 그 안에서 rx·rz 기울임"""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


class Parts:
    """부품 모으는 곳. group 은 지금 무리 이름"""

    def __init__(self):
        self.rows, self.group, self.zone, self.kits, self.models = [], "땅", "섬", [], []
        self.frames = [(np.eye(3), np.zeros(3))]
        self.veil = False                                                       # 켜면 부품이 안 보이는 부딪힘·불빛 자리만 남는다(겉은 블렌더 틀)

    # 자리 하나를 기준으로 짓기: with 없이 push/pop
    def push(self, x, y, z, yaw=0):
        R, p = self.frames[-1]
        self.frames.append((R @ rot(0, yaw, 0), R @ np.array([x, y, z], float) + p))

    def pop(self):
        self.frames.pop()

    def put(self, name, size, at, color, mat="Basalt", r=(0, 0, 0), t=0.0, hit=True, shape="Block", **extra):
        """크기 · 가운데 자리 · 색 이름 · 재질 · 돌림(rx, ry, rz)"""
        if self.veil:
            mat, t = "SmoothPlastic", 1.0
        R, p = self.frames[-1]
        M = R @ rot(*r)
        c = R @ np.array(at, float) + p
        # 겹친 면이 반짝이지 않게 부품마다 크기를 조금씩 다르게(0.02~0.1 줄임)
        n = len(self.rows)
        s = [max(0.05, v - (0.02 + 0.08 * ((n * g) % 1.0) if v > 0.6 else 0.0)) for v, g in zip(size, (0.6180, 0.7549, 0.5698))]
        self.rows.append([self.zone + "/" + self.group, name, shape, mat, list(C[color] if isinstance(color, str) else color), [round(float(v), 3) for v in s],
                          [round(float(v), 3) for v in c] + [round(float(v), 6) for v in M.reshape(9)], t, hit, extra or None])

    def model(self, name, tags=(), **attr):
        """무리 하나를 꼬리표·속성 달린 모델로(승강기·광차·문). name 은 '/' 로 겹칠 수 있다. 이 뒤 부품이 여기 들어간다"""
        self.group = name
        self.models.append([self.zone, name, list(tags), attr])

    NEW = {n: "O_" + n for n in ("Brazier", "Market_Stall", "Column_Drums", "Aqueduct_Span", "Bridge_Span", "Ruin_Temple")}      # 옛 로마 틀 → models/kalodor_objects.py

    def kit(self, name, x, y, z, yaw=0, s=1):
        """로마 틀(ServerStorage.RomanKit) 하나"""
        if name in self.NEW:                                                                  # 새 틀은 메시가 안 막으므로 부딪힘 상자까지
            from geo_props import street
            return street(self, self.NEW[name], x, y, z, yaw, s)
        R, p = self.frames[-1]
        c = R @ np.array([x, y, z], float) + p
        self.kits.append([self.zone, name, *(round(float(v), 3) for v in c), round(yaw + math.degrees(math.atan2(R[0, 2], R[0, 0])), 3), s])

    def box(self, name, x0, x1, y0, y1, z0, z1, color, mat="Basalt", **kw):
        self.put(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color, mat, **kw)


def inside(b, x, z):
    return b[0] <= x <= b[1] and b[2] <= z <= b[3]


def rects(h, k, ok):
    """같은 (높이, 종류) 칸을 큰 네모로 묶는다"""
    done = ~ok
    R, Q = h.shape
    for r in range(R):
        for q in range(Q):
            if done[r, q]:
                continue
            key = (h[r, q], k[r, q])
            q1 = q
            while q1 + 1 < Q and not done[r, q1 + 1] and (h[r, q1 + 1], k[r, q1 + 1]) == key:
                q1 += 1
            r1 = r
            while r1 + 1 < R and not done[r1 + 1, q:q1 + 1].any() and (h[r1 + 1, q:q1 + 1] == key[0]).all() and (k[r1 + 1, q:q1 + 1] == key[1]).all():
                r1 += 1
            done[r:r1 + 1, q:q1 + 1] = True
            yield q, q1 + 1, r, r1 + 1, float(key[0]), int(key[1])


def ground_color(y, kind):
    if kind == 2:
        return "basaltM" if y < 100 else "basalt"
    return {8: "sand", 16: "ashD", 26: "ash", 36: "ashL", 44: "ashD", 50: "ashL", 60: "stoneD", 64: "ashL", 78: "stoneD", 74: "ash", 252: "basaltL"}.get(y, "ash")


def island(P, skip, dress, voids=()):
    """섬 전체 회색 상자: 땅·큰 덩어리·용암·길·건물 자리. skip = 땅까지 새로 까는 네모, dress = 길·건물 자리를 빼는 네모"""
    edge = lambda i: sorted({v for t in (G.GROUND, G.MASS, G.HOLES, G.MASS_IN, G.LAVA, G.ISLANDS, G.CUTS, skip, voids) for b in t for v in (b[i], b[i + 1])})
    bx, bz = edge(0), edge(2)
    xs, zs = [(a + b) / 2 for a, b in zip(bx, bx[1:])], [(a + b) / 2 for a, b in zip(bz, bz[1:])]
    h, k = G.raster(False, np.array(xs), np.array(zs))
    ok = k > 0
    for r, z in enumerate(zs):
        for q, x in enumerate(xs):
            if any(inside(b, x, z) for b in skip):
                ok[r, q] = False
    # 지하: 땅을 파낸 상자(x0, x1, z0, z1, 아래, 위). 칸마다 걸리는 상자 묶음 번호를 종류에 더해 따로 묶는다
    sets = [()]
    for r, z in enumerate(zs):
        for q, x in enumerate(xs):
            t = tuple(i for i, b in enumerate(voids) if inside(b, x, z)) if ok[r, q] else ()
            if t:
                if t not in sets:
                    sets.append(t)
                k[r, q] += 10 * sets.index(t)
    for q0, q1, r0, r1, y, kind in rects(h, k, ok):
        cut, kind = [voids[i][4:6] for i in sets[kind // 10]], kind % 10
        x0, x1, z0, z1 = bx[q0], bx[q1], bz[r0], bz[r1]
        if kind == 3:
            P.group = "용암"
            P.box("용암", x0, x1, y - 5, y, z0, z1, "lava", "Neon", hit=False, tags=["Lava"])
            P.group = "땅"
            P.box("용암바닥", x0, x1, BED, y - 5.5, z0, z1, "lavaD")
        else:
            P.group = "바위" if kind == 2 else "땅"
            low = BED
            for a, b in sorted(cut) + [(y, y)]:
                if min(a, y) - low > .3:
                    P.box("바위" if kind == 2 else "땅", x0, x1, low, min(a, y), z0, z1, ground_color(y, kind))
                low = max(low, b)
            if kind == 2 and low <= y:
                P.box("재", x0, x1, y, y + 1, z0, z1, "cap", "Sand")
    P.group = "용암"
    for n, x, z, top, low in G.FALLS:
        if any(inside(b, x, z) for b in dress) and n in ("용암 폭포", "골 끝", "큰 용암 줄기"):
            continue
        wide = 70 if n == "용암 폭포" else 24
        P.box(n, *((x - 4, x + 4, low, top, z - 35, z + 35) if wide == 70 else (x - 12, x + 12, low, top, z - 4, z + 4)), "lava", "Neon", hit=False)
    if not any(inside(b, -1320, -2870) for b in dress):
        P.put("섬 불기둥", (14, 226, 14), (-1320, 187, -2870), "lavaH", "Neon", hit=False)
    P.group = "길"
    hh, _ = G.raster(False)
    for name, w, pts in G.PATHS:
        for (ax, az, ah), (bx_, bz_, bh) in zip(pts, pts[1:]):
            L, yaw = math.hypot(bx_ - ax, bz_ - az), math.degrees(math.atan2(bx_ - ax, bz_ - az))
            n = max(1, math.ceil(L / 24 if ah == bh else abs(bh - ah)))
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                tm = (t0 + t1) / 2
                x, z, y = ax + (bx_ - ax) * tm, az + (bz_ - az) * tm, ah + (bh - ah) * tm
                if any(inside(b, x, z) for b in dress):
                    continue
                low = min(float(G.at(hh, x, z)), y - 2) - 1
                if G.at(_, x, z) == 3:                  # 용암을 건너는 다리·판
                    low = y - 3
                P.put("길_" + name, (w, y + 0.2 - low, L / n + 0.4), (x, (y + 0.2 + low) / 2, z), "stone", "Slate", (0, yaw, 0))
            if not any(inside(b, bx_, bz_) for b in dress):
                P.put("길목_" + name, (w, 3, w), (bx_, bh - 1.22, bz_), "stone", "Slate", (0, yaw, 0))
    P.group = "건물자리"
    for n, x, z, w, d, y, t, kind in G.BUILD:
        if any(inside(b, x, z) for b in dress):
            continue
        if n in G.GATES_THROUGH:
            for s in (-1, 1):
                off = (max(w, d) / 2 - 7) * s
                P.put(n, (14 if w > d else w, t, d if w > d else 14), (x + (off if w > d else 0), y + t / 2, z + (0 if w > d else off)), "brickL", "Brick")
            P.put(n, (w, t * 0.3, d), (x, y + t * 0.85, z), "brickL", "Brick")
        else:
            P.put(n, (w, t, d), (x, y + t / 2, z), {"K": "brickL", "M": "brickL", "N": "stoneL", "R": "brickD"}[kind], "Brick")


# ---------------------------------------------------------------- 검사
def world_boxes(rows):
    """부품마다 (xyz 최소, 최대), 축에 맞는가"""
    cf = np.array([r[6] for r in rows])
    s = np.array([r[5] for r in rows])
    M = cf[:, 3:].reshape(-1, 3, 3)
    e = np.einsum("nij,nj->ni", np.abs(M), s) / 2
    axis = (np.abs(M).max(axis=2) > 0.9999).all(axis=1)
    return cf[:, :3] - e, cf[:, :3] + e, axis


def flicker(rows, gap=0.012, area=0.6):
    """같은 쪽을 보는 면이 gap 안으로 겹치고 색이 다른 축 맞은 상자 쌍(눈에 보이는 윗면·옆면만)"""
    lo, hi, axis = world_boxes(rows)
    keep = np.array([a and r[2] == "Block" and r[7] < 1 for r, a in zip(rows, axis)])
    ids = np.nonzero(keep)[0]
    bad = []
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        for side in (lo, hi):
            if ax == 1 and side is lo:
                continue
            order = ids[np.argsort(side[ids, ax])]
            v = side[order, ax]
            i, k = np.arange(len(order) - 1), 1
            while len(i):                                                    # 값 순서로 k 칸 떨어진 짝을 한꺼번에(가까운 짝이 없어진 것부터 빠진다)
                i = i[i + k < len(order)]
                i = i[v[i + k] - v[i] < gap]
                a, b = order[i], order[i + k]
                w = [np.minimum(hi[a, q], hi[b, q]) - np.maximum(lo[a, q], lo[b, q]) for q in o]
                m = (w[0] > 0) & (w[1] > 0) & (w[0] * w[1] > area)
                bad += [(int(p), int(q), ax, 1 if side is hi else -1) for p, q in zip(a[m], b[m]) if rows[p][4] != rows[q][4]]
                k += 1
    return bad


def unflicker(rows, step=.06, rounds=8):
    """겹친 면: 둘 중 작은 상자의 그 면을 step 만큼 안으로 들인다. 다 풀릴 때까지 되풀이"""
    for n in range(rounds):
        bad, done = flicker(rows), set()
        for a, b, ax, s in bad:
            k = min((a, b), key=lambda i: rows[i][5][0] * rows[i][5][1] * rows[i][5][2])
            if (k, ax, s) in done:
                continue
            done.add((k, ax, s))
            r = rows[k]
            m = r[6][3 + ax * 3:6 + ax * 3]                                  # 세계 축 ax 가 상자의 어느 축인가
            q = max(range(3), key=lambda i: abs(m[i]))
            r[5][q] = round(r[5][q] - step, 4)
            r[6][ax] = round(r[6][ax] - s * step / 2, 4)
        if not bad:
            break
    return n


def walk_check(rows, pts, half=5.0, step=2.0):
    """길 가운데를 걸으며: 발판 높이(단차 ≤ 1.2) · 폭 10 안에 걸리는 것(발 위 1.3~6)"""
    lo, hi, _ = world_boxes(rows)
    hit = np.array([bool(r[8]) for r in rows])
    out, last = [], None
    for x, z, y in G.walk(pts, step):
        near = hit & (lo[:, 0] < x + half) & (hi[:, 0] > x - half) & (lo[:, 2] < z + half) & (hi[:, 2] > z - half)
        on = hit & (lo[:, 0] <= x + 1) & (hi[:, 0] >= x - 1) & (lo[:, 2] <= z + 1) & (hi[:, 2] >= z - 1) & (hi[:, 1] < y + 4)
        if not on.any():
            out.append("(%d,%d) 발판 없음" % (x, z))
            continue
        f = hi[on, 1].max()
        if last is not None and abs(f - last) > 1.45:
            out.append("(%d,%d) 단차 %.1f" % (x, z, f - last))
        last = f
        block = near & (hi[:, 1] > f + 2.6) & (lo[:, 1] < f + 6.5)
        for i in np.nonzero(block)[0]:
            out.append("(%d,%d) 걸림 %s" % (x, z, rows[i][1]))
    return out


ZONES = [m for m in ("geo_pilot", "geo_field", "geo_town", "geo_lake", "geo_spring", "geo_kiln", "geo_peak", "geo_under", "geo_detail") if os.path.exists(os.path.join(HERE, m + ".py"))]


def main():
    """구역 파일(손 표) 약속: NAME · SKIP(땅을 통째로 새로 까는 네모) · DRESS(회색 길·건물 자리를 빼는 네모) · build(P)
    · WALKS · MOBS · MARKERS[(이름, x, z, 차례[, 높이])] · VIEWS. 인자로 구역 파일 이름을 주면 그 구역만 꾸민다(나머지는 회색)."""
    import importlib
    only = [a for a in sys.argv[1:] if a.startswith("geo_")]
    zones = [importlib.import_module(m) for m in ZONES if not only or m in only]
    P = Parts()
    island(P, [b for z in zones for b in z.SKIP], [b for z in zones for b in z.SKIP + z.DRESS], [b for z in zones for b in getattr(z, "VOIDS", [])])
    grey, spots, views = len(P.rows), [], []
    for z in zones:
        P.zone, at = z.NAME, len(P.rows)
        z.build(P)
        print("%s 부품 %d 틀 %d" % (z.NAME, len(P.rows) - at, sum(k[0] == z.NAME for k in P.kits)))
        views += z.VIEWS
    import geo_sides
    import geo_traps
    if not only:
        geo_sides.widen(P, [(z.NAME, w[0], w[1]) for z in zones if z.NAME != "지하" for w in z.WALKS])
    import geo_hang
    voids = [b for z in zones for b in getattr(z, "VOIDS", [])]
    walks = [w[1] for z in zones for w in z.WALKS]
    if not only:
        geo_hang.ground(P, voids, walks)
    traps = geo_traps.seal(P, views, voids, [(w[1], z.NAME == "지하") for z in zones for w in z.WALKS]) if not only else []
    if not only:
        geo_hang.ground(P, voids, walks)                                              # 틈을 메운 돌까지 한 번 더
    unflicker(P.rows)
    lo, hi, _ = world_boxes(P.rows)
    solid = np.array([bool(r[8]) for r in P.rows])

    def ground(x, z, near=None):
        m = solid & (lo[:, 0] <= x + .3) & (hi[:, 0] >= x - .3) & (lo[:, 2] <= z + .3) & (hi[:, 2] >= z - .3)
        if near is not None:
            m &= hi[:, 1] < near + 4
        return float(hi[m, 1].max())
    for z in zones:
        for n, x, zz, foes, yaw, *y in z.MOBS:
            spots.append(dict(zone=z.NAME, tag="MobSpot", name=n, at=[x, ground(x, zz, *y) + 1, zz], yaw=yaw, attributes=dict(Enemies=foes)))
        for n, x, zz, order, *y in z.MARKERS:
            spots.append(dict(zone=z.NAME, tag="TeleportSpot", name=n, at=[x, ground(x, zz, *y) + 3, zz], yaw=0,
                              attributes=dict(Region="지열지대", SpotName=n, Order=order, **(dict(Arrival=True) if order == 1 else {}))))
    os.makedirs(OUT, exist_ok=True)
    for name, v in (("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models)):
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, separators=(",", ":"))
    from geo_shops import all_doors                                   # 드나드는 문: 가게·집 + 블렌더 건물(문 막이와 방 상자는 이 파일만 보면 된다)
    with open(os.path.join(OUT, "doors.json"), "w", encoding="utf-8") as f:
        json.dump(all_doors(P), f, ensure_ascii=False, indent=0)
    print("부품 %d (섬 회색 상자 %d) · 틀 %d · 자리 %d" % (len(P.rows), grey, len(P.kits), len(spots)))
    bad = ["반짝임 %s(%d) ↔ %s(%d) %s" % (P.rows[a][1], a, P.rows[b][1], b, P.rows[a][6][:3]) for a, b, _, _ in flicker(P.rows)]
    gates = {"%s/%s" % (m[0], m[1]) for m in P.models if {"OwnDoor", "MineCart"} & set(m[2])}   # 열리는 문과 세워 둔 광차는 뺀다
    shut = [r for r in P.rows if r[0] not in gates]
    for z in zones:
        for name, pts in z.WALKS:
            bad += ["길 %s %s" % (name, v) for v in walk_check(shut, pts)]
    bad += [v for z in zones if hasattr(z, "gondola_check") for v in z.gondola_check(P.rows)]
    bad += ["못 나오는 틈 (%.0f, %.0f) 바닥 %.1f 넓이 %.0f" % (x, zz, y, a) for _, x, zz, y, _, a in traps]
    for b in bad[:120]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
