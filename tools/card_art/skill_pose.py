# -*- coding: utf-8 -*-
"""
skill_pose.py — 스킬 카드 그림용: 전투 모션 한 순간의 R6 캐릭터를 블렌더로 찍는다. (2026-12-11)

게임과 같은 자세 계산(tools/combat/preview_motion.py)을 그대로 쓰고, 그림만 두 장 뽑는다.
  <out>_tone.png  제 색 밝기 x 햇빛(피부 밝고 바지 어둡게) — card_skill.py 가 계단을 나눠 빗금으로 바꾼다
  <out>_line.png  Freestyle 윤곽선(흰 몸 위 검은 선)
  <out>.json      무기 조각들의 화면 자리(0~1) — 효과(파편·궤적)를 그릴 곳

돌리는 법(motions.json 은 export_motions 로 먼저):
  blender -b -P tools/card_art/skill_pose.py -- <묶음> <모션> <시각> <무기Id> <yaw> <out> [올려 보는 각 22] [옆으로 돈 각 -14]
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "combat"))
import preview_motion as pm  # noqa: E402

SIZE = 900
BODY_TONE = {"Head": 0.97, "RArm": 0.97, "LArm": 0.97, "Torso": 0.62, "RLeg": 0.34, "LLeg": 0.34}


def shade_material(name, base):
    """햇빛 x 제 색 밝기 그대로(계단은 card_skill 이 나눔)"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (base, base, base, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    emi = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs["Color"], emi.inputs[0])
    nt.links.new(emi.outputs[0], out.inputs["Surface"])
    return m


def lum_of(o):
    """preview_motion 이 준 색(선형)을 사람 눈 밝기(0~1)로"""
    try:
        c = o.material_slots[0].material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        r, g, b = (max(0.0, v) ** (1 / 2.2) for v in c[:3])
        return 0.3 * r + 0.59 * g + 0.11 * b
    except Exception:
        return 0.7


def flat_material(name, v):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs[0].default_value = (v, v, v, 1)
    nt.links.new(emi.outputs[0], out.inputs["Surface"])
    return m


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    set_name, motion, t, wid, yaw, out = a[0], a[1], float(a[2]), a[3], float(a[4]), a[5]
    elev = math.radians(float(a[6]) if len(a) > 6 else 22)   # 카메라 올려 보는 각(도)
    azim = math.radians(float(a[7]) if len(a) > 7 else -14)  # 정면에서 옆으로 돈 각(도)
    motions = json.load(open(os.path.join(pm.OUT, "motions.json"), encoding="utf-8"))
    weapons = json.load(open(os.path.join(pm.OUT, "weapons.json"), encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pm._unit, pm._mats, pm._shapes = None, {}, {}
    pose = pm.sample(pm.compile_motion(pm.pick(motions[set_name], motion)), t)
    pm.build(pose, (0, 0, 0), weapons.get(wid), yaw)
    # 로블록스 기본 얼굴: 세로 타원 눈 둘 + 웃는 입(머리 앞면 -Z)
    head = pm.cfp(0, 0, 0) * pm.orient(0, yaw, 0) * pm.solve(pose)["Head"]
    # 카드에선 작게 보이니 실제보다 조금 크게
    feat = [("EyeL", (-0.22, 0.16, -0.6), (0.15, 0.32, 0.05), 0), ("EyeR", (0.22, 0.16, -0.6), (0.15, 0.32, 0.05), 0),
            ("Smile", (0, -0.24, -0.6), (0.3, 0.08, 0.05), 0), ("SmileL", (-0.21, -0.19, -0.6), (0.16, 0.08, 0.05), -32),
            ("SmileR", (0.21, -0.19, -0.6), (0.16, 0.08, 0.05), 32)]
    for nm, at, size, rz in feat:
        pm.cube(nm, pm.to_blender(head * pm.cfp(*at) * pm.orient(0, 0, rz), size), (0, 0, 0))

    sc = bpy.context.scene
    body = set(pm.ORDER) | {"Face", "Chest"}
    objs = [o for o in sc.objects if o.type == "MESH"]
    # 로블록스 몸은 모서리가 살짝 둥글다(머리는 더)
    for o in objs:
        if o.name.split(".")[0] in pm.ORDER:
            o.data = o.data.copy()
            bev = o.modifiers.new("Bev", "BEVEL")
            bev.width = 0.16 if o.name.startswith("Head") else 0.04
            bev.segments = 8 if o.name.startswith("Head") else 3
            bev.use_clamp_overlap = True
    face = {"EyeL", "EyeR", "Smile", "SmileL", "SmileR"}
    black = flat_material("K", 0.0)
    mats = {}
    for o in objs:
        key = o.name.split(".")[0]
        if key in ("Face", "Chest"):
            o.hide_render = True
            continue
        if key in face:
            o.material_slots[0].material = black
            continue
        if key == "Head":  # 얼굴이 빗금에 묻히지 않게 머리는 종이 그대로
            o.material_slots[0].material = flat_material("HeadW", 1.0)
            continue
        # 몸은 그림용 고정 밝기(피부 밝게·윗옷 중간·바지 어둡게), 무기는 제 색 밝기
        v = BODY_TONE.get(key) or round(0.22 + 0.78 * lum_of(o), 2)
        mats.setdefault(v, shade_material("S%s" % v, v))
        o.material_slots[0].material = mats[v]
    # 땅(그림자 받이) — 톤 그림에만
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -3.02))
    ground = bpy.context.active_object
    ground.data.materials.append(shade_material("G", 0.95))
    ground.visible_camera = True

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.data.angle = math.radians(2)
    sun.rotation_euler = (math.radians(-50), 0, math.radians(-40))  # 화면 왼쪽 위 앞에서
    sc.collection.objects.link(sun)

    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("C"))
    cam.data.lens = 85
    sc.collection.objects.link(cam)
    sc.camera = cam
    # 몸 상자 전체를 감싸는 중심·크기
    pts = []
    for o in objs:
        if not o.hide_render:
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mid = (lo + hi) / 2
    span = max(hi.x - lo.x, hi.z - lo.z, hi.y - lo.y)
    dist = span * 3.4 + 8
    cam.location = mid + dist * Vector((-math.sin(azim) * math.cos(elev), math.cos(azim) * math.cos(elev), math.sin(elev)))
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()

    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            pass
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("W")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.34, 0.34, 0.34, 1)  # 그늘도 제 색이 보이게

    # 1) 명암: 땅은 그림자만 남기려고 그대로 찍고 card_skill 이 밝은 땅을 지운다
    sc.render.use_freestyle = False
    sc.render.filepath = out + "_tone.png"
    bpy.ops.render.render(write_still=True)

    # 2) 윤곽선: 흰 몸 + Freestyle, 땅은 숨김
    ground.hide_render = True
    white = flat_material("W", 1.0)
    for o in objs:
        if o.name.split(".")[0] not in face:
            o.material_slots[0].material = white
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 2.6
    ls = sc.view_layers[0].freestyle_settings.linesets[0]
    ls.select_by_visibility = True
    ls.select_crease = True
    ls.select_border = True
    ls.select_silhouette = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("LS")
    ls.linestyle.color = (0, 0, 0)
    sc.render.filepath = out + "_line.png"
    bpy.ops.render.render(write_still=True)

    marks = {}
    for o in objs:
        key = o.name.split(".")[0]
        if key in body:
            continue
        c = o.matrix_world.translation
        v = world_to_camera_view(sc, cam, c)
        marks.setdefault(key, []).append((round(v.x, 4), round(1 - v.y, 4)))
    for key in pm.ORDER:
        o = sc.objects.get(key)
        if o:
            v = world_to_camera_view(sc, cam, o.matrix_world.translation)
            marks[key] = [(round(v.x, 4), round(1 - v.y, 4))]
    v = world_to_camera_view(sc, cam, Vector((mid.x, mid.y, -3.0)))
    marks["Ground"] = [(round(v.x, 4), round(1 - v.y, 4))]
    json.dump(marks, open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("찍음", out)


main()
