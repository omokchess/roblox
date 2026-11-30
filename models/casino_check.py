# -*- coding: utf-8 -*-
"""
casino_check.py — 2026-11-30 아트. 경매장(Casino_Gate + Casino_Under, 2판 키트)을 설원 3판 검사에 넣는 연결(obs_check.py 와 같은 꼴).
  PLAY_MOD=models/casino_check.py  "$BL" -b -P models/snow3/playcheck.py   → models/render/playcheck_Casino_Gate.txt
  HOLES_MOD=models/casino_check.py HOLES_OUT=models/render/casino_holes.txt "$BL" -b -P models/snow3/holes.py
정자와 땅 밑을 한 덩이로 짓고, 메시만 H(바닥 판 밑 → z 0)만큼 올린다: 두 검사는 'z ≤ 0.15 = 땅'(뜬 물건) · 'z ≥ 0 만 훑음'(구멍)이라
땅 밑 방이 그대로면 다 땅에 닿은 것으로 · 안 훑은 것으로 셈된다. 걷기(충돌 상자)는 올리지 않은 좌표, 구멍 검사 눈 자리는 올린 좌표.
"""
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_steam_town as TOWN  # noqa: E402  (먼저)
import build_steam_under as U  # noqa: E402

NAME = "Casino_Gate"
PREFIX = "Cas"
CUT = 1.0
H = -U.ZB                       # 29.5
HOLES = bool(os.environ.get("HOLES_MOD"))


def build(g):
    import bmesh
    U.casino_gate(g)
    U.casino_under(g)
    for grp in g.values():
        if grp.bm.verts:
            bmesh.ops.translate(grp.bm, vec=(0.0, 0.0, H), verts=list(grp.bm.verts))
    try:                          # holes.py 문 판정: 정자 문(폭 9.6) — 올린 높이를 덮게 h 를 크게(문 밑 높이 표가 없으면 z0 = 2 로 본다)
        import lib as K3
        K3.DOOR_INFO[NAME] = [((0.0, -U.GO + 0.5), 9.6, H + U.ZDOOR + 2.0, -1, "x")]
    except ImportError:
        pass


def _wn(f):
    return Vector((0, 1, 0)) if f[1] == "y" else Vector((1, 0, 0))


WINS_EXTRA = [(Vector((cx - (0.5 if f == "+x" else -0.5 if f == "-x" else 0), cy - (0.5 if f == "+y" else 0), z0 + h / 2 + H)), _wn(f), w, h)
              for cx, cy, z0, w, h, f in U.GATE_WINS]

ZU, ZL1, ZL2, ZG = U.ZU, U.ZL1, U.ZL2, U.Z_LAND
dz = H if HOLES else 0.0


def _l2(s):
    return {"name": "둘째 계단참(%s)" % ("오른" if s > 0 else "왼"), "floor": ZL2 + dz,
            "inside": tuple(sorted((s * U.XB0, s * U.XC1))) + (U.YS, U.YC0),
            "walk": ((s * 12.0, -2.4), (s * 20.0, -3.0))}


INFO = {
    "floor": ZU + dz, "inside": (-25.0, 53.0, 24.4, 63.6), "walk": ((-18.0, 33.0), (0.0, 45.0)),
    "targets": [("환전 창구 앞", (0.0, 33.5), ZU + dz, 3.0), ("바 앞", (-17.0, 52.5), ZU + dz, 3.0), ("무대 앞", (18.0, 51.0), ZU + dz, 3.0),
                ("행운의 바퀴 앞", (0.0, 57.5), ZU + dz, 3.0), ("오른 계단 발치", (20.0, 28.0), ZU + dz, 3.0), ("슬롯 줄 앞", (-18.0, 46.0), ZU + dz, 3.0),
                ("오른 슬롯 앞", (19.0, 52.0), ZU + dz, 3.0), ("경매장 통로", (31.0, 44.0), ZU + dz, 3.0), ("경매대 앞", (41.0, 44.0), ZU + dz, 3.0),
                ("진열장 앞", (40.5, 35.5), ZU + dz, 3.0), ("진열장 앞(북)", (40.5, 51.0), ZU + dz, 3.0)],
    "floors": [{"name": "정자", "floor": ZG + dz, "inside": (-U.GI, U.GI, -13.0, U.YA0), "walk": ((0.0, -12.0), (0.0, -5.5))},
               {"name": "첫 계단참", "floor": ZL1 + dz, "inside": (-U.XB1, U.XB1, U.YL1, U.YN), "walk": ((0.0, 12.0), (0.0, 19.0)),
                "free": (-3.0, 3.0, 12.0, 16.0)},
               _l2(1), _l2(-1)],
    "doorways": [(U.MX1, 26.0, 39.0, 49.0, ZU + dz), (-U.WA, U.WA, -U.GO, -U.GI, ZG + dz)],
    "hole_seeds": [(0.0, 45.0, ZU + H + 4.5), (0.0, 33.0, ZU + H + 4.5), (-17.0, 46.0, ZU + H + 4.5), (17.0, 46.0, ZU + H + 4.5),
                   (40.0, 44.0, ZU + H + 4.5), (40.0, 36.0, ZU + H + 4.5), (-17.0, 59.8, ZU + H + 4.5), (17.0, 60.0, ZU + H + 1.4 + 4.5),
                   (0.0, 27.6, ZU + H + 4.5), (0.0, 15.0, ZL1 + H + 4.5), (15.0, -3.0, ZL2 + H + 4.5), (-15.0, -3.0, ZL2 + H + 4.5),
                   (20.0, 14.0, U.z_fc(14.0) + H + 4.5), (-20.0, 14.0, U.z_fc(14.0) + H + 4.5), (0.0, -6.0, ZG + H + 4.5),
                   (0.0, 2.0, ZG + H + 4.5), (49.0, 44.0, ZU + H + 1.4 + 4.5)],
}
