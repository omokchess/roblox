# -*- coding: utf-8 -*-
"""geo_doors.py — 문(doors.json: 가게·집 + 블렌더 건물)마다 바깥 앞 12 · 안쪽 4.6 스터드, 폭 4 · 높이 6 에 걸리는 부품이 있나 (스튜디오 없이). 닫힌 문짝 자체는 뺀다.
  python tools/geo_build.py && python tools/geo_doors.py"""
import json
import math
import os

import numpy as np

import geo_build as B


def load(n):
    return json.load(open(os.path.join(B.OUT, n + ".json"), encoding="utf-8"))


rows, doors = load("parts"), load("doors")
lo, hi, _ = B.world_boxes(rows)
bad = 0
for label, x, y, z, yaw, w, h, t, room in doors:
    a = math.radians(yaw)
    out, side = np.array([-math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)])
    pts = np.array([np.array([x, y + v, z]) + out * k + side * u for u in (-2, 0, 2) for v in (1.6, 3.5, 6) for k in [*np.arange(-t / 2 - 4.6, -t / 2 - .2, .5), *np.arange(t / 2 + .3, t / 2 + 12, .5)]])
    hit = {rows[i][1] + str([round(float(v), 1) for v in (lo[i] + hi[i]) / 2]) for p in pts for i in np.nonzero(((lo < p) & (hi > p)).all(1))[0] if rows[i][8]}
    if hit:
        bad += 1
        print("%s (%.1f, %.1f, %.1f) ← %s" % (label, x, y, z, ", ".join(sorted(hit))))
print("문 %d · 막힌 문 %d" % (len(doors), bad))
