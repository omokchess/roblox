# -*- coding: utf-8 -*-
"""geo_walk.py — 실내를 사람이 다 지나다닐 수 있나(스튜디오 없이, 2026-12-23. 사용자: "카운터가 벽에 붙어서 사람이 못 지나다니는 문제").
  python tools/geo_walk.py [이름 …] [그림]      건물 = models/KalodorKit.json, 가게·집 = geo_out(GEO_DATA) 의 parts·kits·doors.json
방 바닥을 0.5 칸으로 나누고 충돌 상자를 몸 반지름 2 로 부풀려, 문 안쪽 2.6(들어와 서는 자리)에서 번지듯 채운다. 오를 수 있는 턱 1.5, 머리 위 5.
0.5 칸이라 폭 4.5 이상이면 반드시 지나가고 4 미만은 반드시 막힌다. 막힘 = 계산대 뒤가 안 닿거나 깊이 4.5 미만 · 가구 앞이 안 닿음 · 닿지 않는 빈 바닥 2×2 이상."""
import json
import math
import os
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("GEO_DATA") or os.path.join(HERE, "geo_out")
KIT = os.environ.get("KAL_JSON") or os.path.join(HERE, "..", "models", "KalodorKit.json")
CELL, BODY, STEP, HEAD, IN = .5, 2.0, 1.5, 5.0, 2.6
FREE = {"Table_Long", "Table_Round", "Altar", "Basin", "Sacks", "Anvil", "Bed", "Desk", "Oil_Lamp", "Grindstone", "Armor_Stand", "Chest", "Strongbox", "Alchemy_Table",
        "Smith_Bench", "Coal_Bin", "Quench_Tub", "Blade_Stand", "Tavern_A", "Tavern_B", "Herb_Bench", "Still", "Stall_Food", "Stall_Goods", "Grain_Barrels", "Tool_Barrel", "Cargo_Pile", "Beam_Scale", "Chart_Table", "Anchor_Coil",
        "Pack_Heap", "Laundry", "Hearth_Seats", "Foot_Tub", "Coin_Table", "Rope_Posts", "Wait_Bench", "Dough_Table"}   # 어느 쪽에서든 닿으면 되는 것
UPPER = {"Watchtower": (1.2, -.6, 14.6)}                                  # 사다리로 오르는 층: 내려서는 자리와 바닥 높이
FLAT = {*("Door_" + d for d in ("Smithy", "Inn", "Herb", "Store", "Bank", "Shelter", "House")), "Rug", "Tapestry", "Chandelier", "Herb_Rack", "Oil_Lamp", "Flour_Bins"}                               # 앞에 설 일이 없는 것(부딪힘은 그대로 센다)


class Room:
    """boxes = [가운데 u, v, 반 폭, 반 깊이, 폭 방향(단위) u, v, 밑, 위, 가구인가]. 평면 (u, v) = 블렌더 (x, y) 또는 로블록스 (x, z)"""

    def __init__(self, name, boxes, door, out, area, items, thick):
        self.name, self.b, self.items = name, np.array(boxes, float), items
        self.u0, self.u1, self.v0, self.v1 = area
        self.nu, self.nv = round((self.u1 - self.u0) / CELL), round((self.v1 - self.v0) / CELL)
        self.floor, self.memo = door[2], {}
        self.start = (door[0] - out[0] * (thick / 2 + IN), door[1] - out[1] * (thick / 2 + IN))

    def cell(self, u, v):
        return int((u - self.u0) // CELL), int((v - self.v0) // CELL)

    def at(self, c):
        return self.u0 + (c[0] + .5) * CELL, self.v0 + (c[1] + .5) * CELL

    def gap(self, u, v):
        """상자마다 점까지 수평 거리"""
        d = np.array([u, v]) - self.b[:, :2]
        a = np.abs(d[:, 0] * self.b[:, 4] + d[:, 1] * self.b[:, 5]) - self.b[:, 2]
        c = np.abs(-d[:, 0] * self.b[:, 5] + d[:, 1] * self.b[:, 4]) - self.b[:, 3]
        return np.hypot(np.maximum(a, 0), np.maximum(c, 0))

    def stand(self, c, h):
        """높이 h 에서 칸 c 로 옮겨 서면 (발 높이, 몸이 들어가나, 빈 바닥인가)"""
        k = (c, round(h, 1))
        if k not in self.memo:
            g, b = self.gap(*self.at(c)), self.b
            on = (g == 0) & (b[:, 8] == 0) & (b[:, 7] <= h + STEP)
            s = b[on, 7].max() if on.any() else None
            if s is None or s < self.floor - 3:
                self.memo[k] = (None, False, False)
            else:
                tall = (b[:, 7] > s + np.where(b[:, 8] > 0, .3, 2.0)) & (b[:, 6] < s + HEAD)
                self.memo[k] = (s, not (tall & (g < BODY)).any(), not (tall & (g == 0)).any())
        return self.memo[k]

    def flood(self):
        s0 = self.cell(*self.start)
        h, ok, _ = self.stand(s0, self.floor + .5)
        self.reach = {}
        if not ok:
            return
        self.reach[s0], q = h, deque([s0])
        while q:
            c = q.popleft()
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n in self.reach or not (0 <= n[0] < self.nu and 0 <= n[1] < self.nv):
                    continue
                h, ok, _ = self.stand(n, self.reach[c])
                if ok:
                    self.reach[n] = h
                    q.append(n)

    def check(self):
        self.flood()
        bad, self.dead = [], set()
        if not self.reach:
            return ["문 안쪽에 설 자리가 없다"]
        pts = np.array([self.at(c) for c in self.reach])
        for n, u, v, fu, fv, w, d in self.items:                                     # (fu, fv) = 가구 앞 방향, (u, v) = 부딪힘 상자 가운데
            if n in FLAT or not w:                                                    # 부딪힘 없는 벽·바닥·천장 꾸밈
                continue

            def near(a, b, t=.75):                                                    # 상자 면에서 몸 하나 떨어진 자리에 설 수 있나
                e = d / 2 if abs(a) else w / 2
                p = np.array([u + (a * fu - b * fv) * (e + BODY + .25), v + (a * fv + b * fu) * (e + BODY + .25)])
                return np.hypot(*(pts - p).T).min() < t
            if n.startswith("Counter"):
                if not near(-1, 0):
                    bad.append("계산대(%.1f, %.1f) 뒤가 안 닿는다" % (u, v))
                back = min(self.depth(u + t * fv, v - t * fu, -fu, -fv, d / 2) for t in (-w / 2 + 1, 0, w / 2 - 1))
                if back < 4.5:
                    bad.append("계산대(%.1f, %.1f) 뒤 깊이 %.1f" % (u, v, back))
                if not near(1, 0):
                    bad.append("계산대(%.1f, %.1f) 앞이 안 닿는다" % (u, v))
            elif not (near(1, 0) or n in FREE and (near(-1, 0) or near(0, 1) or near(0, -1))):
                bad.append("%s(%.1f, %.1f) 앞이 안 닿는다" % (n, u, v))
        cover = np.zeros((self.nu, self.nv), bool)
        r = int((BODY + .3) / CELL)
        for i, j in self.reach:
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if math.hypot(a, b) * CELL <= BODY + .3 and 0 <= i + a < self.nu and 0 <= j + b < self.nv:
                        cover[i + a, j + b] = True
        self.left = np.zeros_like(cover)
        for i in range(self.nu):
            for j in range(self.nv):
                if not cover[i, j]:
                    s, _, empty = self.stand((i, j), self.floor)
                    self.left[i, j] = empty and s is not None and s >= self.floor - 1
        n, done = round(2 / CELL), np.zeros_like(cover)
        for i in range(self.nu - n + 1):
            for j in range(self.nv - n + 1):
                if self.left[i:i + n, j:j + n].all():
                    if not done[max(0, i - 6):i + n + 6, max(0, j - 6):j + n + 6].any():
                        bad.append("닿지 않는 빈 바닥 (%.1f, %.1f)" % self.at((i + n // 2, j + n // 2)))
                    done[i:i + n, j:j + n] = True
        return bad

    def depth(self, u, v, du, dv, e):
        """계산대 뒷면에서 뒤로 비어 있는 깊이(최대 12)"""
        t = e + .1
        while t < e + 12:
            g, b = self.gap(u + du * t, v + dv * t), self.b
            if ((g == 0) & (b[:, 7] > self.floor + 2) & (b[:, 6] < self.floor + HEAD)).any():
                break
            t += .1
        return round(t - e, 1)

    def show(self):
        for j in reversed(range(0, self.nv, 2)):
            row = ""
            for i in range(self.nu):
                c = (i, j)
                s, _, empty = self.stand(c, self.floor + .5)
                row += "o" if c == self.cell(*self.start) else "." if c in self.reach else "X" if self.left[i, j] else "'" if empty else "#"
            print("%7.1f %s" % (self.at((0, j))[1], row))


def buildings():
    kit = json.load(open(KIT, encoding="utf-8"))
    hit = kit.pop("_hit")
    face = {"-y": (0, -1), "+y": (0, 1), "-x": (-1, 0), "+x": (1, 0)}
    for name, d in kit.items():
        boxes = [[x, y, w / 2, dd / 2, math.cos(math.radians(r)), math.sin(math.radians(r)), z - h / 2, z + h / 2, m in ("", "TRUSS")] for m, x, y, z, w, dd, h, r in d["parts"]]
        items = []
        for n, x, y, z, yaw, s in d["furn"]:
            w, dd, h, cy = hit.get("F_" + n, (0, 0, 0, 0))
            a = math.radians(yaw)
            items.append((n, x - math.sin(a) * cy * s, y + math.cos(a) * cy * s, math.sin(a), -math.cos(a), w * s, dd * s))
        seen = set()
        for x, y, z, w, h, f, t, label, (cx, cy, cz, sx, sy, sz) in d["doors"]:
            area = (cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2)
            mine = [i for i in items if area[0] < i[1] < area[1] and area[2] < i[2] < area[3]]
            yield Room("%s %s%s" % (name, label, " (다른 문)" if label in seen else ""), boxes, (x, y, z), face[f], area, mine, t)
            seen.add(label)
            if name in UPPER:
                u = UPPER[name]
                yield Room("%s %s 위층" % (name, label), boxes, (u[0], u[1] - IN, u[2]), (0, -1), area, [], 0)


def shops():
    def load(n):
        return json.load(open(os.path.join(OUT, n + ".json"), encoding="utf-8"))
    kit = json.load(open(KIT, encoding="utf-8"))
    hit, rows, kits = kit["_hit"], load("parts"), load("kits")
    for label, x, y, z, yaw, w, h, t, (cx, cy, cz, sx, sy, sz, ry) in load("doors"):
        if any(k[1] in kit and math.hypot(k[2] - cx, k[4] - cz) < 60 and label in str(kit[k[1]]["doors"]) for k in kits):
            continue                                                                       # 건물 10채는 위에서 봤다
        if round(ry) % 180:
            sx, sz = sz, sx
        area, boxes, items = (cx - sx / 2, cx + sx / 2, cz - sz / 2, cz + sz / 2), [], []

        def inside(a, b, m=0):
            return area[0] - m < a < area[1] + m and area[2] - m < b < area[3] + m
        for r in rows:
            if not r[8] or abs(r[6][0] - cx) > 60 + r[5][0] / 2 + r[5][2] / 2 or abs(r[6][2] - cz) > 60 + r[5][0] / 2 + r[5][2] / 2:
                continue
            (a, b, c), M = r[6][:3], np.array(r[6][3:]).reshape(3, 3)
            if abs(M[1, 1]) > .999:
                boxes.append([a, c, r[5][0] / 2, r[5][2] / 2, M[0, 0], M[2, 0], b - r[5][1] / 2, b + r[5][1] / 2, r[7] >= 1])
            else:
                e = np.abs(M) @ np.array(r[5]) / 2
                boxes.append([a, c, e[0], e[2], 1, 0, b - e[1], b + e[1], r[7] >= 1])
        for _, n, a, b, c, q, s, *_ in kits:
            if n.startswith("F_") and inside(a, c) and abs(b - y) < 12:
                w_, d_, h_, o = hit.get(n, (0, 0, 0, 0))
                q = math.radians(q)
                u, v = a + math.sin(q) * o * s, c + math.cos(q) * o * s
                if w_:
                    boxes.append([u, v, w_ * s / 2, d_ * s / 2, math.cos(q), -math.sin(q), b, b + h_ * s, True])
                items.append((n[2:], u, v, -math.sin(q), -math.cos(q), w_ * s, d_ * s))
        o = math.radians(yaw)
        yield Room(label, boxes, (x, z, y), (-math.sin(o), -math.cos(o)), area, items, t)


def main():
    pick = [a for a in sys.argv[1:] if a != "그림"]
    n, total, last = 0, 0, None
    for gen in (buildings,) if os.environ.get("KAL_JSON") else (buildings, shops):
        for r in gen():
            if pick and not any(p in r.name for p in pick):
                continue
            bad = r.check()
            if bad and bad == last:
                print("%-28s 위와 같다" % r.name)
                continue
            last = bad
            n, total = n + 1, total + len(bad)
            print("%-28s 닿는 칸 %5d  계산대 %d  %s" % (r.name, len(r.reach), sum(i[0].startswith("Counter") for i in r.items), "막힘 %d" % len(bad) if bad else "좋음"))
            for b in bad:
                print("    !", b)
            if "그림" in sys.argv and r.reach:
                r.show()
    print("방 %d · 막힌 곳 %d" % (n, total))
    return total


def demo():
    """칸막이 하나로 검사가 맞는지: 틈 4.5 는 지나가고 3.9 는 막힌다"""
    for gap, want in ((4.5, True), (3.9, False)):
        b = [[0, 0, 10, 10, 1, 0, -1, 0, 0], [-10 + (20 - gap) / 2, 0, (20 - gap) / 2, .5, 1, 0, 0, 9, 0], *([s * 10.5, 0, .5, 11, 1, 0, 0, 9, 0] for s in (-1, 1)), *([0, s * 10.5, 11, .5, 1, 0, 0, 9, 0] for s in (-1, 1))]
        r = Room("시험", b, (0, -10, 0), (0, -1), (-11, 11, -11, 11), [], 1)
        bad = r.check()
        assert (not bad) == want, (gap, bad)


if __name__ == "__main__":
    demo()
    sys.exit(1 if main() else 0)
