# -*- coding: utf-8 -*-
"""
limb_demo.py — 숨은 윗팔·허벅지 비율 시안(2026-12-13, MotionMath 머리 주석). 게임 모션 파일은 안 건드린다.

윗팔 길이 Lu · 허벅지 길이 Lt 세 벌 × 자세 셋((가) 대기 · (나) 깊은 런지 · (다) 두 손 대검 내려치기 직전)
× 카메라 둘(게임 옆 90° · 앞 45°)을 찍고 한 장(limb_options.png)으로 모은다.
검정 반투명 막대 = 안 보이는 윗팔·허벅지(게임에선 안 그린다). 발은 땅(y -3)에 붙인다.

  python tools/combat/design/limb_demo.py      (블렌더로 칸을 찍고 PIL 로 시트를 만든다)
  → tools/combat/out/limb_model/limb_<벌>_<자세>_<카메라>.png, limb_options.png, limb_options.json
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
SETS = [("A", "작게", 0.6, 0.6), ("B", "중간", 1.0, 1.0), ("C", "사람 비율", 1.2, 1.8)]
POSES = [("stand", "(가) 대기"), ("lunge", "(나) 깊은 런지"), ("over", "(다) 대검 내려치기 직전")]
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


def pose_stand():
    # 그림 (가): 짧은 윗팔이 어깨에서 조금 벌어져 내려오고 팔꿈치가 살짝 굽어 팔뚝은 허리 옆
    P = {"Root": [0.0, 0.0, 0.0, 0, 0, 0], "Torso": (0, 0, 0), "Head": (0, 0, 0),
         "RUp": (-6, 0, 8), "RArm": (26, 0, -4), "LUp": (-6, 0, -8), "LArm": (26, 0, 4),
         "RThigh": (0, 0, 3), "RLeg": (0, 0, -3), "LThigh": (0, 0, -3), "LLeg": (0, 0, 3)}
    drop_to(P, "RLeg")
    return P, None


def pose_lunge():
    # 그림 (나): 몸통 앞으로 비스듬히, 앞다리 허벅지 수평·종아리 수직, 뒷다리는 뒤로 길게 뻗어 발끝이 땅
    P = {"Root": [0.0, 0.0, 0.0, 0, 0, 0], "Torso": (-30, 0, 0), "Head": (14, 0, 0),
         "RThigh": (90, 0, 4), "RLeg": (-90, 0, -4), "LThigh": (-45, 0, -3), "LLeg": (-6, 0, 0),
         "RUp": (75, 0, 14), "RArm": (35, 0, 0), "LUp": (-45, 0, -14), "LArm": (30, 0, 0)}
    drop_to(P, "RLeg")
    reach_ground(P, "LLeg")
    return P, None


def pose_over(weapons):
    # 두 손 대검을 머리 위 뒤로 젖혀 든 내려치기 직전. 오른발 앞, 몸통 살짝 뒤로.
    # 쥔 점 = 머리 뒤 위, 팔이 닿는 거리의 95% 높이(벌마다 팔 길이가 달라서). 팔꿈치는 앞·바깥·조금 위
    import twohand as th
    P = {"Root": [0.0, 0.0, 0.0, 0, 0, 0], "Torso": (10, 0, 0), "Head": (-8, 0, 0),
         "RUp": (0, 0, 0), "LUp": (0, 0, 0),
         "RThigh": (24, 0, 4), "RLeg": (-24, 0, -4), "LThigh": (-16, 0, -4), "LLeg": (4, 0, 4)}
    drop_to(P, "RLeg")
    reach_ground(P, "LLeg")
    gy = 0.5 + math.sqrt((0.95 * (pc.UPPER_ARM + pc.FOREARM)) ** 2 - 1.4 ** 2 - 0.9 ** 2)
    eR, eL, _ = th.two_hand(P, (0.1, gy, 0.9), (0, 0.3, 1), (0, 1, -0.3), left_y=-0.6,
                            poleR=(1, 0.3, -1), poleL=(-1, 0.3, -1))
    assert max(eR, eL) < 0.05, (eR, eL)
    return P, weapons.get("Greatsword")


def measures(P):
    w = pc.solve(P)
    top = max(w["Head"].pt((x * 0.625, 0.6, z * 0.6))[1] for x in (-1, 1) for z in (-1, 1))
    return round(top - GROUND, 2)


# ── 블렌더 쪽 ─────────────────────────
def render_all():
    import bpy
    from mathutils import Vector
    import preview_motion as pm

    weapons = json.load(open(os.path.join(COMBAT, "out", "weapons.json"), encoding="utf-8"))
    info = {}
    for sid, label, lu, lt in SETS:
        pc.UPPER_ARM, pc.THIGH = lu, lt
        poses = {"stand": pose_stand(), "lunge": pose_lunge(), "over": pose_over(weapons)}
        info[sid] = {"label": label, "Lu": lu, "Lt": lt, "height": measures(poses["stand"][0]),
                     "poses": {k: {kk: [round(x, 2) for x in vv] for kk, vv in P.items()} for k, (P, _) in poses.items()}}
        for pid, (P, weapon) in poses.items():
            for yaw in CAMS:
                bpy.ops.wm.read_factory_settings(use_empty=True)
                pm._unit, pm._mats, pm._shapes = None, {}, {}
                pm.build(P, (0, 0, 0), weapon, yaw)
                base = pm.cfp(0, 0, 0) * pm.orient(0, yaw, 0)
                # 안 보이는 마디: 어깨→팔꿈치, 엉덩이→무릎(검정 반투명 막대)
                w = pc.solve(P)
                r = P["Root"]
                root = pc.cfp(r[0], r[1] + lt, r[2]) * pc.orient(r[3], r[4], r[5])
                segs = [(w["Torso"].pt(pc.SHOULDER[a]), w[a].pt((0, 1, 0))) for a in ("RArm", "LArm")]
                segs += [(root.pt(pc.HIP[g]), w[g].pt((0, 1, 0))) for g in ("RLeg", "LLeg")]
                for i, (a, b) in enumerate(segs):
                    d = pc.sub(b, a)
                    y = pc.norm(d)
                    x = pc.norm(pc.cross(y, (0, 0, 1) if abs(y[2]) < 0.9 else (1, 0, 0)))
                    z = pc.cross(x, y)
                    R = tuple(tuple(v[k] for v in (x, y, z)) for k in range(3))
                    cf = pm.CF(pm.Matrix(R), Vector(pc.scale(pc.add(a, b), 0.5)))
                    pm.cube("Hidden%d" % i, pm.to_blender(base * cf, (0.22, math.sqrt(pc.dot(d, d)), 0.22)), (15, 15, 15), alpha=0.45)
                pm.render(os.path.join(OUT, "limb_%s_%s_%d.png" % (sid, pid, yaw)), 1, 0, zoom=11.5)
    json.dump(info, open(os.path.join(OUT, "limb_options.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ── 시트(PIL) ─────────────────────────
def sheet():
    from PIL import Image, ImageDraw, ImageFont
    info = json.load(open(os.path.join(OUT, "limb_options.json"), encoding="utf-8"))
    cell, gap, head, foot = 330, 8, 70, 62
    font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 22)
    bold = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    W = len(POSES) * (2 * cell + gap) + (len(POSES) - 1) * 24
    H = head + len(SETS) * (cell + foot + gap)
    img = Image.new("RGB", (W, H), (235, 235, 232))
    dr = ImageDraw.Draw(img)
    for j, (pid, pname) in enumerate(POSES):
        x0 = j * (2 * cell + gap + 24)
        dr.text((x0 + 8, 8), pname, font=bold, fill=(20, 20, 20))
        if j < len(POSES) - 1:
            dr.text((x0 + 8, 40), "왼 = 게임 옆 90°   오른 = 앞 45°", font=font, fill=(90, 90, 90))
    for i, (sid, label, lu, lt) in enumerate(SETS):
        y0 = head + i * (cell + foot + gap)
        for j, (pid, _) in enumerate(POSES):
            for k, yaw in enumerate(CAMS):
                im = Image.open(os.path.join(OUT, "limb_%s_%s_%d.png" % (sid, pid, yaw))).convert("RGB").resize((cell, cell))
                img.paste(im, (j * (2 * cell + gap + 24) + k * (cell + gap), y0))
        d = info[sid]
        txt = ("%s 벌 · %s   Lu(윗팔) %.1f · Lt(허벅지) %.1f   서 있는 키 %.2f 스터드(머리 끝, 옛 R6 5.1)   "
               "HRP 그대로(땅 위 3) · 몸통 +%.1f(RootJoint Transform) · 머리 끝 HRP 위 %.2f · 문 구멍 6.5 여유 %+.2f"
               % (sid, label, lu, lt, d["height"], lt, d["height"] - 3, 6.5 - d["height"]))
        dr.text((8, y0 + cell + 14), txt, font=font, fill=(20, 20, 20))
    dr.text((W - 640, 40), "검정 반투명 막대 = 안 보이는 윗팔·허벅지(게임에선 안 그림)", font=font, fill=(90, 90, 90))
    img.save(os.path.join(OUT, "limb_options.png"))
    print("시트", os.path.join(OUT, "limb_options.png"), W, H)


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
