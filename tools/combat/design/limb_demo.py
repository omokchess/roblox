# -*- coding: utf-8 -*-
"""
limb_demo.py — 숨은 윗팔·허벅지 **길이가 키마다 움직이는** 확인 사진(2026-12-13, MotionMath 머리 주석). 게임 모션 파일은 안 건드린다.

사용자 정정: 팔다리는 평소 몸에 붙어 있다가(길이 0) 공격·뛰기 같은 순간에만 길이가 늘어 떨어진다(과장).
한 장(limb_stretch.png): (가) 대기 길이 0 · (나) 깊은 런지 길이 0.3 / 0.6 / 1.0 · (다) 뛰기 한 박 다리 0.6 · 팔 0.3
× 카메라 둘(위 = 게임 옆 90°, 아래 = 앞 45°), 칸 아래에 길이 값.
검정 반투명 막대 = 안 보이는 윗팔·허벅지(길이가 있을 때만, 게임에선 안 그린다). 발은 땅(y -3)에 붙인다(몸 올림 = 큰 허벅지 길이).

  python tools/combat/design/limb_demo.py      (블렌더로 칸을 찍고 PIL 로 시트를 만든다)
  → tools/combat/out/limb_model/limb_<칸>_<카메라>.png, limb_stretch.png, limb_stretch.json
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMBAT = os.path.dirname(HERE)
OUT = os.path.join(COMBAT, "out", "limb_model")
sys.path.insert(0, COMBAT)
sys.path.insert(0, HERE)
import posecalc as pc  # noqa: E402

BLENDER = "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
# (칸 id, 제목, 팔 길이, 다리 길이, 자세 이름)
CELLS = [
    ("stand", "(가) 대기", 0.0, 0.0, "stand"),
    ("lunge03", "(나) 깊은 런지 약", 0.3, 0.3, "lunge"),
    ("lunge06", "(나) 깊은 런지 중", 0.6, 0.6, "lunge"),
    ("lunge10", "(나) 깊은 런지 강", 1.0, 1.0, "lunge"),
    ("run", "(다) 뛰기 한 박", 0.3, 0.6, "run"),
]
CAMS = [90, 45]
GROUND = -3.0


def foot_min(P, leg):
    w = pc.solve(P)[leg]
    return min(w.pt((x, y, z))[1] for x in (-0.5, 0.5) for y in (-1, 1) for z in (-0.5, 0.5))


def drop_to(P, leg):
    """leg 의 가장 낮은 모서리가 땅에 닿게 Root y 를 옮긴다"""
    P["Root"][1] += GROUND - foot_min(P, leg)


def reach_ground(P, leg, thigh_axis=0, lo=-89.0, hi=0.0):
    """leg 의 허벅지 각(thigh_axis 칸)을 찾아 그 발이 땅에 닿게(이분법: 각이 커질수록 발이 올라간다고 본다)"""
    th = "RThigh" if leg == "RLeg" else "LThigh"
    for _ in range(50):
        mid = (lo + hi) / 2
        v = list(P[th])
        v[thigh_axis] = mid
        P[th] = tuple(v)
        if foot_min(P, leg) > GROUND:
            lo = mid
        else:
            hi = mid
    return P[th]


def pose_stand(la, lt):
    # 대기: 길이 0 이라 옛 R6 서 있는 모습 그대로(팔은 살짝 벌어지고 팔꿈치 굽음)
    P = {"Root": [0.0, 0.0, 0.0, 0, 0, 0], "Torso": (0, 0, 0), "Head": (0, 0, 0),
         "RUp": (-6, 0, 8, la), "RArm": (26, 0, -4), "LUp": (-6, 0, -8, la), "LArm": (26, 0, 4),
         "RThigh": (0, 0, 3, lt), "RLeg": (0, 0, -3), "LThigh": (0, 0, -3, lt), "LLeg": (0, 0, 3)}
    drop_to(P, "RLeg")
    return P


def pose_lunge(la, lt):
    # 몸통 앞으로 비스듬히, 앞다리 허벅지 수평·종아리 수직, 뒷다리는 뒤로 길게 뻗어 발끝이 땅
    P = {"Root": [0.0, 0.0, 0.0, 0, 0, 0], "Torso": (-30, 0, 0), "Head": (14, 0, 0),
         "RThigh": (90, 0, 4, lt), "RLeg": (-90, 0, -4), "LThigh": (-45, 0, -3, lt), "LLeg": (-6, 0, 0),
         "RUp": (75, 0, 14, la), "RArm": (35, 0, 0), "LUp": (-45, 0, -14, la), "LArm": (30, 0, 0)}
    drop_to(P, "RLeg")
    reach_ground(P, "LLeg")
    return P


def pose_run(la, lt):
    # 뛰기 한 박: 오른다리 앞으로 크게, 왼다리는 뒤로 접혀 떠 있고, 팔은 반대로 흔든다(오른팔 뒤 · 왼팔 앞)
    P = {"Root": [0.0, 0.0, -0.3, 8, 0, 0], "Torso": (-14, 8, 0), "Head": (10, -8, 0),
         "RThigh": (62, 0, 3, lt), "RLeg": (-62, 0, -2), "LThigh": (-38, 0, -3, lt), "LLeg": (-75, 0, 2),
         "RUp": (-45, 0, 8, la), "RArm": (50, 0, 0), "LUp": (55, 0, -8, la), "LArm": (75, 0, 0)}
    drop_to(P, "RLeg") if foot_min(P, "RLeg") < foot_min(P, "LLeg") else drop_to(P, "LLeg")
    return P


POSE = {"stand": pose_stand, "lunge": pose_lunge, "run": pose_run}


# ── 블렌더 쪽 ─────────────────────────
def render_all():
    import bpy
    from mathutils import Vector
    import preview_motion as pm

    info = {}
    for cid, title, la, lt, pname in CELLS:
        P = POSE[pname](la, lt)
        info[cid] = {"title": title, "arm": la, "leg": lt, "pose": {k: [round(x, 2) for x in v] for k, v in P.items()}}
        for yaw in CAMS:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            pm._unit, pm._mats, pm._shapes = None, {}, {}
            pm.build(P, (0, 0, 0), None, yaw)
            base = pm.cfp(0, 0, 0) * pm.orient(0, yaw, 0)
            # 안 보이는 마디: 어깨→팔꿈치, 엉덩이→무릎(검정 반투명 막대, 길이 0 이면 안 그림)
            w = pc.solve(P)
            r = P["Root"]
            root = pc.cfp(r[0], r[1] + pc.lift(P), r[2]) * pc.orient(r[3], r[4], r[5])
            segs = [(w["Torso"].pt(pc.SHOULDER[a]), w[a].pt((0, 1, 0))) for a in ("RArm", "LArm")]
            segs += [(root.pt(pc.HIP[g]), w[g].pt((0, 1, 0))) for g in ("RLeg", "LLeg")]
            for i, (a, b) in enumerate(segs):
                d = pc.sub(b, a)
                if pc.dot(d, d) < 1e-4:
                    continue
                y = pc.norm(d)
                x = pc.norm(pc.cross(y, (0, 0, 1) if abs(y[2]) < 0.9 else (1, 0, 0)))
                z = pc.cross(x, y)
                R = tuple(tuple(v[k] for v in (x, y, z)) for k in range(3))
                cf = pm.CF(pm.Matrix(R), Vector(pc.scale(pc.add(a, b), 0.5)))
                pm.cube("Hidden%d" % i, pm.to_blender(base * cf, (0.22, math.sqrt(pc.dot(d, d)), 0.22)), (15, 15, 15), alpha=0.45)
            pm.render(os.path.join(OUT, "limb_%s_%d.png" % (cid, yaw)), 1, 0, zoom=11.5)
    json.dump(info, open(os.path.join(OUT, "limb_stretch.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ── 시트(PIL) ─────────────────────────
def sheet():
    from PIL import Image, ImageDraw, ImageFont
    cell, gap, head, foot = 360, 8, 14, 100
    font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 22)
    bold = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 18)
    W = len(CELLS) * (cell + gap) - gap
    H = head + len(CAMS) * (cell + gap) + foot
    img = Image.new("RGB", (W, H), (235, 235, 232))
    dr = ImageDraw.Draw(img)
    for j, (cid, title, la, lt, _) in enumerate(CELLS):
        x0 = j * (cell + gap)
        for k, yaw in enumerate(CAMS):
            im = Image.open(os.path.join(OUT, "limb_%s_%d.png" % (cid, yaw))).convert("RGB").resize((cell, cell))
            img.paste(im, (x0, head + k * (cell + gap)))
            dr.text((x0 + 8, head + k * (cell + gap) + 6), "게임 옆 90°" if yaw == 90 else "앞 45°", font=small, fill=(90, 90, 90))
        y = head + len(CAMS) * (cell + gap)
        dr.text((x0 + 6, y), title, font=bold, fill=(20, 20, 20))
        dr.text((x0 + 6, y + 30), "RUp·LUp 길이 %.1f" % la, font=font, fill=(20, 20, 20))
        dr.text((x0 + 6, y + 52), "RThigh·LThigh 길이 %.1f" % lt, font=font, fill=(20, 20, 20))
    img.save(os.path.join(OUT, "limb_stretch.png"))
    print("시트", os.path.join(OUT, "limb_stretch.png"), W, H)


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
        render_all()
    except ImportError:
        os.makedirs(OUT, exist_ok=True)
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.abspath(__file__)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0 or "Traceback" in r.stdout + r.stderr:
            print(r.stdout[-3000:], r.stderr[-3000:])
            sys.exit(1)
        sheet()
