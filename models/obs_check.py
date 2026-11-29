# -*- coding: utf-8 -*-
"""
obs_check.py — 2026-11-29 아트. 천문대(Observatory, 2판 키트)를 설원 3판 검사에 넣는 연결(figuren_check.py 와 같은 꼴).
  PLAY_MOD=models/obs_check.py  "$BL" -b -P models/snow3/playcheck.py   → models/render/playcheck_Observatory.txt
  HOLES_MOD=models/obs_check.py HOLES_OUT=models/render/obs_holes.txt "$BL" -b -P models/snow3/holes.py
  "$BL" -b -P models/obs_check.py -- sweep   → 망원경(Observatory_Scope)이 극축 둘레로 한 바퀴 돌 때 회랑 난간 높이(z ≤ 17.6)에서 닿는 가장 먼 반지름
둥근 방이라 틈은 지름·둘레 방향으로 잰다(INFO polar), 걸을 바닥은 mask(아래 = 방 안, 위 = 회랑 부채꼴).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_steam_town as TOWN  # noqa: E402  (먼저 — build_steam_obs·inside 가 서로 부르는 순서)
import build_steam_obs as O  # noqa: E402
from build_steam_inside import DOORWAY  # noqa: E402

NAME = "Observatory"
PREFIX = "Obs"
ZF, ZG = O.Z_FL, O.Z_GAL
WINS_EXTRA = O.WINS_WORLD          # 둥근 벽 창(build 가 채운다)


def build(g):
    O.observatory(g)
    DOORWAY(-4.0, 4.0, -22.6, -20.4, ZF, 9.0)
    try:                          # holes.py 문 판정: 쌍여닫이 문(폭 8, 높이 9.7, 벽 바깥면 y -22.5) — 2판 키트는 lib.door_open 을 안 써서 직접 적는다
        import lib as K3
        K3.DOOR_INFO[NAME] = [((0.0, -O.RO), 8.0, O.DOOR_TOP - O.Z_PL, -1, "x")]
    except ImportError:
        pass
    if os.environ.get("HOLES_MOD"):   # 구멍 검사만: 지붕은 따로 도는 돔(Observatory_Dome) — 돔을 얹고, 일부러 트인 틈(별 보는 자리)은 그 조각으로 막아 둔다
        O.observatory_dome(g)
        shell = O._hemi_shell_obj("chk_shell", O.DOME_RO, O.DOME_RI, O.DOME_CZ)
        keep = O._box_obj("chk_keep", -O.SLIT, O.SLIT, -O.DOME_RO - 2, O.SLIT_BACK_Y, O.DOME_CZ - 1, O.DOME_CZ + O.DOME_RO + 2)
        O.boolean_into(g, "Verdigris", shell, [keep], "INTERSECT")


def P(a, r, z=None):
    a = math.radians(a)
    return (r * math.cos(a), r * math.sin(a)) if z is None else (r * math.cos(a), r * math.sin(a), z)


def _gallery(X, Y):
    import numpy as np
    r = np.hypot(X, Y)
    a = np.degrees(np.arctan2(Y, X)) % 360
    return (r >= O.R_GAL + 0.3) & (r <= O.RI) & (a >= O.A_TOP - 1.0) & (a <= O.A_END)


INFO = {
    "floor": ZF, "inside": (-O.RI, O.RI, -O.RI, O.RI), "walk": ((0.0, -18.5), (0.0, -8.0)),
    "polar": (0.0, 0.0), "mask": lambda X, Y: X * X + Y * Y <= O.RI ** 2,
    "targets": [("계단 발치", P(310, 16.25), ZF, 3.0), ("책상 앞", P(213.5, 15.0), ZF, 3.0), ("태양계 모형 앞", (0.0, 10.5), ZF, 3.0),
                ("책장 앞", P(172, 16.0), ZF, 3.0), ("별지도 앞", P(246, 16.0), ZF, 3.0),
                ("회랑 가운데", P(150, 15.75), ZG, 3.0), ("회랑 끝", P(240, 15.75), ZG, 3.0)],
    "floors": [{"name": "회랑", "floor": ZG, "inside": (-O.RI, O.RI, -O.RI, O.RI), "walk": (P(47, 15.75), P(120, 15.75)),
                "polar": (0.0, 0.0), "mask": _gallery}],
    "doorways": [(-4.0, 4.0, -22.6, -20.4, ZF)],
    "hole_seeds": [(0, -12, ZF + 4.5), (0, 9, ZF + 4.5), (10, -2, ZF + 4.5), (-10, -8, ZF + 4.5), P(150, 15.75, ZG + 4.5), P(230, 15.75, ZG + 4.5),
                   P(70, 15.75, ZG + 4.5), P(355, 16.25, 7.6 + 4.5)],
}


def sweep():
    """망원경 몸을 극축(H 를 지나는 P) 둘레로 5° 씩 돌려, z ≤ 17.6 인 꼭짓점의 가장 먼 수평 반지름"""
    from mathutils import Matrix
    TOWN.L.clear_scene()
    g = TOWN.G("ObsScope")
    O.observatory_scope(g)
    vs = [v.co.copy() for grp in g.values() for v in grp.bm.verts]
    best = 0.0
    for k in range(72):
        m = Matrix.Translation(O.H) @ Matrix.Rotation(math.radians(5 * k), 4, O.P) @ Matrix.Translation(-O.H)
        for v in vs:
            w = m @ v
            if w.z <= 17.6:
                best = max(best, math.hypot(w.x, w.y))
    print("SWEEP 망원경이 z ≤ 17.6 에서 닿는 가장 먼 반지름 %.2f (회랑 난간 안면 %.2f)" % (best, O.R_GAL))


if "--" in sys.argv and "sweep" in sys.argv[sys.argv.index("--") + 1:]:
    sweep()
