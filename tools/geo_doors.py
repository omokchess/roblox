# -*- coding: utf-8 -*-
"""geo_doors.py — 새 건물(build_kalodor.py)의 문마다 앞 12 · 안 4 스터드, 폭 5 · 높이 6 상자에 걸리는 부품이 있나 (스튜디오 없이).
  python tools/geo_build.py && python tools/geo_doors.py"""
import json
import math
import os

import numpy as np

import geo_build as B

HERE = os.path.dirname(os.path.abspath(__file__))
kit = json.load(open(os.path.join(HERE, "..", "models", "KalodorKit.json"), encoding="utf-8"))
kit.pop("_hit")


def load(n):
    return json.load(open(os.path.join(B.OUT if hasattr(B, "OUT") else os.path.join(HERE, "geo_out"), n), encoding="utf-8"))


rows, kits = load("parts.json"), load("kits.json")
lo, hi, _ = B.world_boxes(rows)
n = bad = 0
for zone, name, x, y, z, yaw, s in kits:
    c, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for dx, dy, dz, w, h, face in kit.get(name, {}).get("doors", ()):
        n += 1
        q, a = np.array([-dx, dz, dy]) * s, -1 if face == "-y" else 1                 # 로블록스 틀 좌표
        pts = np.array([[q[0] + u, q[1] + v, q[2] + a * t] for u in (-2.5, 0, 2.5) for v in (1.3, 3.5, 6) for t in range(-4, 13)])
        pts = np.stack([x + c * pts[:, 0] + si * pts[:, 2], y + pts[:, 1], z - si * pts[:, 0] + c * pts[:, 2]], 1)
        hit = {rows[i][1] + str([round(v, 1) for v in (lo[i] + hi[i]) / 2]) for p in pts for i in np.nonzero(((lo < p) & (hi > p)).all(1))[0] if rows[i][8]}
        if hit:
            bad += 1
            print("%s (%g,%g) 문 %s ← %s" % (name, x, z, [round(float(v), 1) for v in pts[4 + 17 * 4]], ", ".join(sorted(hit))))
print("문 %d · 막힌 문 %d" % (n, bad))
