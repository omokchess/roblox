# -*- coding: utf-8 -*-
"""geo_giants.py — 지하 '거인의 묘'에 잠든 돌거인 셋(models/kalodor_giants.py). 몹으로도 쓸 관절 모델이라 부위마다 부딪힘 상자가 자세를 따라 돈다. (2026-12-23)
틀은 tools/kalodor_kit.py 가 자세별로 모아 K_GiantA_Supine 처럼 만든다. geo_under.py 가 place(P) 를 부른다."""
import json
import os

import numpy as np

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "KalodorGiants.json"), encoding="utf-8"))
ROWS = [  # 자세, x, 바닥, z, yaw, 배율
    ("B_Side", -1310, -150, -2570, 90, 1.0),
    ("A_Supine", -1398, -150, -2664, 172, .92),
    ("A_Sit", -1232, -150, -2572, 90, 1.0),
]


def place(P):
    P.group = "마 거인"
    for pose, x, y, z, yaw, s in ROWS:
        P.kit("K_Giant%s" % pose, x, y, z, yaw, s)
        P.push(x, y, z, yaw)
        R, p = P.frames[-1]
        for part, cf in D["_poses"][pose]["parts"].items():
            M, o = np.array(cf[3:]).reshape(3, 3), np.array(cf[:3])
            for x0, x1, y0, y1, z0, z1 in D[part]["hit"]:
                c = R @ (o + M @ np.array([x0 + x1, y0 + y1, z0 + z1]) / 2) * s + p
                P.rows.append([P.zone + "/" + P.group, "막이", "Block", "Slate", [90, 86, 82], [round((b - a) * s, 3) for a, b in ((x0, x1), (y0, y1), (z0, z1))],
                               [round(float(v), 3) for v in c] + [round(float(v), 6) for v in (R @ M).reshape(9)], 1.0, True, None])
        P.pop()
