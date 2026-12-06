# -*- coding: utf-8 -*-
"""
scene_snow_field4.py — 설원 필드 4판 어댑터 (2026-12-06, 기획(지형) 부서). snow_field4_plan 표 → mapshot 장면.
돌리기: "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P tools/mapshot/scene_snow_field4.py
출력: C:\\claude\\맵사진\\설원4_필드\\ (MAPSHOT_OUT 으로 바꿈) — 위 1 · 1인칭 무작위 12 + 가장 낮은 4 · 사진판 · 지수. MAPSHOT_LATTICE 기본 8.
장면: 필드 땅(구역 높이 판) · 바닷가 벼랑 · 4판 바위 판(몸 세 톤 + 윗면 눈, 넘침 변만 0.15) · 돌 겹(톤 셋 + 눈) · 계단 디딤(돌린 상자) ·
  필드 장식·굴 입구·나무 185·마을 3판 대역(scene_snow_field3 과 같다). 옛 단 사이 바위(Rocks)는 뺀다(4판이 치운다).
미리보기와 Studio 가 다른 점: 판 흔들기(0~0.1) 없음, 장식 기울기 없음, 마을은 대역, 길은 맨 눈.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mapshot as ms  # noqa: E402
import snow_field3_plan as P  # noqa: E402
import snow_field4_plan as Q  # noqa: E402
import snow_plan4 as P4  # noqa: E402

OUT = os.environ.get("MAPSHOT_OUT", r"C:\claude\맵사진\설원4_필드")
LATTICE = float(os.environ.get("MAPSHOT_LATTICE", "8"))
SNOW, ROCK, CROCK, CROCK2 = (238, 243, 247), (85, 86, 92), (100, 110, 106), (88, 97, 95)
LAND_ROCK, ICE = (96, 104, 104), (186, 212, 228)
notes = []
t0 = time.time()

F = Q.build()
Q.check(F)
B = F.B
S = ms.Scene("설원4필드", bounds=(P.GX0, P.GX1, P.GZ0, P.GZ1))
S.region_area = float(F.land.sum())


def tint(c, f):
    return tuple(min(255, int(round(v * f))) for v in c)


# ---------------------------------------------------------------- 땅(필드 + 마을 고원) — 높이마다 바위 몸 + 눈 판 2
lv = np.round(B.G, 2)
for h in np.unique(lv[~np.isnan(lv)]):
    m = (lv == h) & ~np.isin(B.K, (P.K_SEA, P.K_CLIFF))
    rects = [(x0, x1, z0, z1) for x0, x1, z0, z1 in Q.mask_rects(m, P.GX0, P.GZ0)]
    if abs(h - P.FP.ICE) < 0.01:
        S.boxes("ground", [(a, b, h - 4, h, c, d) for a, b, c, d in rects], ICE)
        continue
    S.boxes("ground", [(a, b, -24, h - 2, c, d) for a, b, c, d in rects], LAND_ROCK)
    S.boxes("ground", [(a, b, h - 2, h, c, d) for a, b, c, d in rects], SNOW)
S.boxes("context", [(x0, x1, -24, top - 2.2, z0, z1) for x0, x1, z0, z1, top in B.cliffs], CROCK)
S.boxes("context", [(x0, x1, top - 2.2, top - 0.2, z0, z1) for x0, x1, z0, z1, top in B.cliffs], SNOW)

# ---------------------------------------------------------------- 4판 판 — Snow_Field4.luau 와 같은 꼴(몸 top-0.2, 눈 0.6 / 낮으면 1.2, 넘침 변만 0.15)
TONE = (0.94, 1.0, 1.06)
by_t, caps = ([], [], []), []
for k, (x0, x1, z0, z1, top, bot) in enumerate(F.plate):
    if top - bot <= 1.5:
        caps.append((x0, x1, bot, top, z0, z1))
        continue
    by_t[(7 * int(math.floor(x0)) + 13 * int(math.floor(z0))) % 3].append((x0, x1, bot, top - 0.2, z0, z1))
    ov = F.over[k]
    e = [0.15 if ov & b else 0.0 for b in (1, 2, 4, 8)]
    th = 1.2 if top - bot <= 4.1 else 0.6
    caps.append((x0 - e[0], x1 + e[1], top - th, top, z0 - e[2], z1 + e[3]))
for t_, rows in enumerate(by_t):
    S.boxes("rock", rows, tint(ROCK, TONE[t_]))
S.boxes("snowcap", caps, SNOW)
# 돌 겹
ST = {0: SNOW, 1: tint(ROCK, 0.86), 2: ROCK, 3: tint(ROCK, 1.14)}
sp = {}
for x0, x1, z0, z1, y0, y1, t_ in F.stone_parts:
    sp.setdefault(t_, []).append((x0, x1, y0, y1, z0, z1))
for t_, rows in sp.items():
    S.boxes("snowcap" if t_ == 0 else "rock", rows, ST[t_])
# 계단 디딤(돌린 상자): 로블록스 Y 돌림 yaw → 블렌더 z 돌림 같은 각
c_, h_, p_ = [], [], []
for k, (name, cx, cz, yaw, L, w, top, bot) in enumerate(F.stair, 1):
    c_.append((cx, -cz, (top + bot) / 2))
    h_.append(((w + (k % 2) * 0.2) / 2, L / 2, (top - bot) / 2))
    p_.append(math.radians(yaw))
S._cubes("terrace", (150, 152, 158), 0.0, c_, h_, p_)
notes.append("판 %d · 돌 상자 %d · 계단 %d" % (len(F.plate), len(F.stone_parts), len(F.stair)))

# ---------------------------------------------------------------- 필드 장식·굴 입구(돌린 상자, 기울기 무시)
GCOL = {"Snow": SNOW, "SnowCap": SNOW, "Drift": SNOW, "IceSnow": SNOW, "RockSnow": SNOW, "StoneSnow": SNOW, "Icicle": (210, 230, 240),
        "LakeRock": (52, 56, 62), "LakeRock2": (66, 70, 76), "CliffRock": (70, 74, 80), "PillarRock": (80, 84, 90), "Rock": CROCK, "Rock2": CROCK2,
        "DeadWood": (214, 210, 200), "DeadWood2": (150, 146, 140), "Burnt": (52, 46, 42), "Char": (46, 40, 36), "Char2": (60, 52, 46),
        "RuinStone": (120, 116, 110), "RuinStone2": (100, 96, 92), "Plinth": (130, 126, 120), "Plinth2": (112, 108, 104),
        "Timber": (110, 82, 58), "Plank": (120, 92, 66), "Post": (100, 76, 54), "Iron": (60, 62, 66), "Iron2": (78, 80, 84),
        "Stone": (130, 128, 124), "Stone2": (112, 110, 106), "Stone3": (146, 142, 136), "RestStone": (126, 122, 116), "FireRock": (70, 66, 62)}
skip = {"IceCrack", "LakeIce", "Soot", "Sign"}
c_, h_, p_ = {}, {}, {}
for b in P.FP.BOXES:
    g, cx, cy, cz, sx, sy, sz = b[:7]
    if g in skip:
        continue
    col = GCOL.get(g, (110, 110, 110))
    c_.setdefault(col, []).append((cx, -cz, cy))
    h_.setdefault(col, []).append((sx / 2, sz / 2, sy / 2))
    p_.setdefault(col, []).append(math.radians(b[7] if len(b) > 7 else 0.0))
for p in P.TP.parts:
    kind, cx, cy, cz, sx, sy, sz = p[:7]
    if kind in P.TUNNEL_UNDER or (len(p) > 7 and abs(p[7]) > 1e-6):
        continue
    g_ = B.G[P.cj(cz), P.ci(cx)]
    if np.isnan(g_) or cy + sy / 2 < g_ + 0.3:
        continue
    col = GCOL.get(kind, (96, 92, 88))
    c_.setdefault(col, []).append((cx, -cz, cy))
    h_.setdefault(col, []).append((sx / 2, sz / 2, sy / 2))
    p_.setdefault(col, []).append(math.radians(p[8] if len(p) > 8 else 0.0))
for col in c_:
    S._cubes("prop", col, 0.0, c_[col], h_[col], p_[col])
# 휴식처 모닥불·폐허 화덕 불빛
S.light(P.FP.rx, P.FP.ry_ + 3, P.FP.rz, (255, 170, 90), 600.0)
ch = [m for m in P.FP.MARKS if m[0] == "Ember"][0]
S.light(ch[1], ch[2] + 1, ch[3], (255, 150, 70), 500.0)

# ---------------------------------------------------------------- 나무 — 숲 키트 상자 표(models/forest/build_kit_forest.py, 원점 = 밑동, +Y 위) 잎만 눈색
KIT = {
    "Pine_A": [("Wood", (0, 1.5, 0), (4.4, 3, 4.4), 45), ("Wood", (0, 19, 0), (3, 36, 3), 0), ("LeafB", (0, 10, 0), (17, 5, 17), 0),
               ("LeafA", (0, 15, 0), (14.5, 5, 14.5), 45), ("LeafB", (0, 20, 0), (12, 5, 12), 0), ("LeafA", (0, 25, 0), (9.5, 5, 9.5), 45),
               ("LeafB", (0, 30, 0), (7, 5, 7), 0), ("LeafA", (0, 35, 0), (4.5, 5, 4.5), 45), ("LeafB", (0, 39.5, 0), (2.4, 4, 2.4), 0)],
    "Pine_B": [("Wood", (0, 1.2, 0), (3.6, 2.4, 3.6), 30), ("Wood", (0, 14, 0), (2.4, 26, 2.4), 0), ("LeafB", (0, 8, 0), (13, 4, 13), 15),
               ("LeafA", (0, 12, 0), (11, 4, 11), 60), ("LeafB", (0, 16, 0), (8.5, 4, 8.5), 15), ("LeafA", (0, 20, 0), (6, 4, 6), 60),
               ("LeafB", (0, 24, 0), (3.6, 4, 3.6), 15), ("LeafA", (0, 27.5, 0), (1.8, 3, 1.8), 60)],
    "Birch_A": [("Wood", (0, 1, 0), (3, 2, 3), 20), ("Wood", (0, 11, 0), (2, 20, 2), 0), ("Wood", (0.8, 23, 0), (1.6, 6, 1.6), 0),
                ("LeafA", (0.5, 24, 0), (9, 7, 8), 15), ("LeafB", (-2, 21, 2), (7, 5, 6), -10), ("LeafA", (2.5, 28, -1), (6, 5, 6), 40),
                ("LeafB", (3, 20, -3), (6, 4, 5), 20), ("LeafA", (0, 31, 0.5), (4, 3, 4), 0)],
}
TCOL = {"Wood": (92, 70, 52), "LeafA": (232, 240, 248), "LeafB": (196, 212, 228)}
tc, th, tp = {}, {}, {}
ALL_TREES = list(P.FP.TREES) + [(k, x, float(F.G[P.cj(z), P.ci(x)]) - 0.1, z, yaw, sc) for k, x, z, yaw, sc in Q.TREES_ADD]   # 5판 나무 2배(같은 틀)
for kind, x, y, z, yaw, sc in ALL_TREES:
    a = math.radians(yaw)
    for part, (lx, ly, lz), (sx, sy, sz), ry in KIT[kind]:
        ox, oz = (lx * math.cos(a) + lz * math.sin(a)) * sc, (-lx * math.sin(a) + lz * math.cos(a)) * sc
        tc.setdefault(part, []).append((x + ox, -(z + oz), y + ly * sc))
        th.setdefault(part, []).append((sx * sc / 2, sz * sc / 2, sy * sc / 2))
        tp.setdefault(part, []).append(math.radians(yaw + ry))
for part in tc:
    S._cubes("prop", TCOL[part], 0.0, tc[part], th[part], tp[part])
notes.append("나무 %d 그루(옛 %d + 5판 %d, 숲 키트 상자 표)" % (len(ALL_TREES), len(P.FP.TREES), len(Q.TREES_ADD)))

# ---------------------------------------------------------------- 마을 3판 대역(재지 않는다 — 필드에서 보이는 덩어리만)
CX, CZ, BASE = P4.CX, P4.CZ, P4.BASE
S.boxes("context", [(CX + t[1], CX + t[2], BASE - 0.5, BASE + t[5], CZ + t[3], CZ + t[4]) for t in P4.TERRACES], SNOW)
S.boxes("context", [(CX + b[0], CX + b[1], BASE - 0.5, BASE + b[4] - 0.2, CZ + b[2], CZ + b[3]) for _, b in P4.ALL_ROCKS], ROCK)
S.boxes("context", [(CX + b[0] - 0.15, CX + b[1] + 0.15, BASE + b[4] - 0.6, BASE + b[4], CZ + b[2] - 0.15, CZ + b[3] + 0.15) for _, b in P4.ALL_ROCKS], SNOW)
HGT = {"Sn3_Clock": 107.5, "Sn3_Inn": 36, "Sn3_Mast": 46, "Sn3_Ticket": 16, "Sn3_Gate": 22}
for name, u, v, yaw, h, fore, no, kr in P4.PADS:
    r = P4.pad_rect(name, u, v, yaw)
    y0 = BASE + h
    if name == "Sn3_Clock":
        S.boxes("building", [(CX + u - 9, CX + u + 9, y0, y0 + 70, CZ + v - 9, CZ + v + 9), (CX + u - 6, CX + u + 6, y0 + 70, y0 + 100, CZ + v - 6, CZ + v + 6)], (118, 84, 70))
        S.boxes("building", [(CX + u - 1, CX + u + 1, y0 + 100, y0 + 107.5, CZ + v - 1, CZ + v + 1)], (184, 145, 63))
    else:
        S.boxes("building", [(CX + r[0], CX + r[1], y0, y0 + HGT.get(name, 30), CZ + r[2], CZ + r[3])], (150, 146, 150))
KEEP_H = {"Figuren_HQ": (83, 75, 62), "Observatory": (52, 55, 55), "Casino_Gate": (23, 23, 18)}
for kind, x, z, yaw in P4.KEEP:
    w, d, h = KEEP_H[kind]
    S.boxes("building", [(x - w / 2, x + w / 2, BASE, BASE + h, z - d / 2, z + d / 2)], (140, 136, 142))

# ---------------------------------------------------------------- 랜드마크 · 걷는 땅
for name, x, y, z in P.lm_points(F):
    S.landmark(x, y, z)
# 잴 자리 = 맨 눈(판·돌·길 계단 밖 걷는 땅, 기존 물건 칸 빼고) — 필드 3판 어댑터와 같은 뜻이라 열림 비율을 견줄 수 있다
ok = F.land & np.isin(B.K, (P.K_GROUND, P.K_ICE)) & (F.H2 - F.G < 0.5)
walk = np.where(ok, F.H2, np.nan)
S.walk_grid(P.GX0, P.GZ0, 1.0, walk)
notes.append("장면 짓기 %.0fs, 상자 %d" % (time.time() - t0, S.nobj))
print("\n".join(notes), flush=True)

res = ms.run(S, OUT, lattice=LATTICE)

# ---------------------------------------------------------------- 사진 목표: 화면 아래 절반이 맨 눈(70% 넘음)인 사진 수, 30 안 짙은 물건
from mathutils import Vector  # noqa: E402
R = ms.Rays()
js = json.load(open(os.path.join(OUT, "설원4필드_shots.json"), encoding="utf-8"))
L = ["사진 목표: 아래 절반 맨바닥 % (70 넘으면 '아래 절반이 맨 눈') · 30 안 짙은 물건(바위·건물·소품) % (3 이상이면 '가까이 물건 보임')"]
nbare = nnear = 0
for e in js["shots"]:
    ex, ey, ez = e["eye"]
    lx, _, lz = e["look"]
    heading = math.atan2(-lz, lx)
    cat, dist, gid = R.cast(Vector(ms.rbx_to_bl(ex, ey, ez)), ms.view_dirs(heading, 64, 36))
    c = cat.reshape(36, 64)
    d = dist.reshape(36, 64)
    bare = float((c[18:] == ms.BARE).mean() * 100)
    near = float(((c == ms.THING) & (d < 30)).mean() * 100)
    if not e["label"].startswith("L"):
        nbare += bare > 70
        nnear += near >= 3
    L.append("  %-3s 아래 절반 맨바닥 %3.0f%%%s · 가까이 짙은 물건 %5.1f%%%s" % (e["label"], bare, " ← 맨 눈" if bare > 70 else "", near, " ← 없음" if near < 3 else ""))
L.append("무작위 12장: 아래 절반이 맨 눈 %d장 (목표 ≤ 2) · 가까이 짙은 물건 보임 %d장" % (nbare, nnear))
# ---------------------------------------------------------------- 비스듬한 위 사진(5판): 사용자 밀도 기준 사진과 같은 높이·각도(땅 위 약 45, 아래로 약 37°)
#   가까운 곳(기준 사진 동네 — 마을 가까운 길 계단 옆)과 먼 곳(남동·동·북·남서 끝)을 같은 틀로 찍어 밀도가 고른지 본다.
import bpy  # noqa: E402
OBL = [("가까이_동문계단", -4440, -3690, 250), ("가까이_남서길계단", -4470, -3170, 300), ("먼_남동", -3060, -2620, 315),
       ("먼_동", -2860, -3240, 45), ("먼_북", -4280, -4270, 120), ("먼_남서", -5300, -2600, 250)]
cam = bpy.context.scene.camera
sc_ = bpy.context.scene
sc_.render.resolution_x, sc_.render.resolution_y = 1280, 720
cam.data.type = "PERSP"
cam.data.sensor_fit = "VERTICAL"
cam.data.angle_y = math.radians(ms.FOV_V)
cam.data.clip_start, cam.data.clip_end = 0.3, 4000.0
obl = []
for name, tx, tz, hdg in OBL:
    g = float(np.nan_to_num(F.H2[P.cj(tz), P.ci(tx)], nan=20.0))
    a = math.radians(hdg)                      # 로블록스 xz 에서 보는 방향(0 = +x, 90 = +z)
    ex, ez = tx - 60 * math.cos(a), tz - 60 * math.sin(a)
    eye = Vector(ms.rbx_to_bl(ex, g + 45, ez))
    tgt = Vector(ms.rbx_to_bl(tx, g, tz))
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(OUT, "설원4필드_비스듬_%s.png" % name)
    sc_.render.filepath = path
    bpy.ops.render.render(write_still=True)
    obl.append((name, ms.load_png(path)))
sheet = np.full((40 + 2 * 360, 3 * 640, 3), 0.08, np.float32)
ms.put_text(sheet, "설원 필드 5판 — 비스듬한 위(땅 위 45, 아래 37°): 위 줄 가까이 2 + 먼 남동 · 아래 줄 먼 동 · 북 · 남서", 10, 10, 18)
for n, (name, im) in enumerate(obl):
    y, x = 40 + (n // 3) * 360, (n % 3) * 640
    sheet[y:y + 360, x:x + 640] = ms.half(im)
    ms.put_text(sheet, name, x + 8, y + 8, 18)
ms.save_png(sheet, os.path.join(OUT, "설원4필드_비스듬_사진판.png"))
L.append("비스듬한 위 사진 %d 장: 설원4필드_비스듬_*.png · 설원4필드_비스듬_사진판.png" % len(obl))
with open(os.path.join(OUT, "설원4필드_사진목표.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(OUT, "설원4필드_어댑터메모.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(notes) + "\n")
print("\n".join(L))
print(res)
