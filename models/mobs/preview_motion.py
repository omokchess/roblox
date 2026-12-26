# -*- coding: utf-8 -*-
"""
preview_motion.py — 몹 모션 미리보기: 장면 여러 장을 한 장에 붙인다. (2026-12-20)
자세·돌진·이펙트 값은 tools/combat/export_mob_motions.luau 가 진짜 연출 코드로 뽑은 JSON 을 그대로 놓는다(여기서 계산하지 않는다).
메시는 models/mobs/mobs.py 를 다시 지어 쓴다. 게임 화면처럼 몹이 왼쪽(아군 쪽)을 본다.

돌리기: blender -b -P models/mobs/preview_motion.py -- <몹Id> [yaw=25] [pitch=22] [wide=칸너비] [z=가운데 z] [out=이름]
  → models/mobs/render/motion_<몹Id>.png, 그리고 동작마다 가장 낮은 점(땅 파고듦)·가장 뜬 때를 글로 찍는다
"""
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sandworm.py" if "SandWorm" in sys.argv else "mobs.py")
A = {"__name__": "mobs", "__file__": SRC}
code = open(SRC, encoding="utf-8").read()
assert code.rstrip().endswith("\nmain()"), "mobs.py 끝이 main() 이 아니다"
exec(compile(code.rstrip()[:-len("main()")], SRC, "exec"), A)      # 모델만 빌려 쓴다(main 은 안 돌린다)
if "M" in A:
    A = {**A["M"].__dict__, **A}      # sandworm.py 는 mobs.py 를 M 으로 품는다

TILE = (520, 350)
FAR = {"VineWhip": (23, -7.4), "VineHowl": (23, -7.4), "SporeCloud": (23, -7.4), "MudSpit": (22, -7), "MudPool": (22, -7), "FrogPounce": (21, -7.4)}   # 먼 기술: 화면 너비, 가운데 z
FEET = {"Hit", "Idle", "Windup", "SporeCloud", "VineHowl", "VineWhip", "MudSpit", "MudPool"}        # 발이 땅에 있어야 하는 동작


def color(rgb, a=1.0):
    return tuple(max(0.0, c) ** 2.2 for c in rgb) + (a,)


def paint(ob, rgb, a=1.0):
    ob.color = color(rgb, a)
    return ob


def cube(me, size, at, rgb):
    ob = bpy.data.objects.new("Box", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = A["B2R"] @ Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)) @ A["B2R"]
    return paint(ob, rgb)


def matrix(v):
    """CFrame:GetComponents() 열두 수 → 4×4"""
    return Matrix(((v[3], v[4], v[5], v[0]), (v[6], v[7], v[8], v[1]), (v[9], v[10], v[11], v[2]), (0, 0, 0, 1)))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mid, opt = args[0], dict(a.split("=") for a in args[1:])
    data = json.load(open(os.path.join(HERE, "render", "_motion_%s.json" % opt.get("data", mid)), encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    A["O"].PIECES.clear()
    for key, (rgb, _) in A["COLORS"].items():
        A["H"].flat(key, rgb)
    parts, verts = {}, {}
    for _, mat, ob in (A["build"](mid, A["sandworm"]) if "sandworm" in A else A["build"](mid))["parts"]:
        parts[ob.name] = ob
        paint(ob, [c / 255 for c in A["COLORS"][mat][0]])
        co = np.empty(len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        verts[ob.name] = np.stack((-co[:, 0], co[:, 2], co[:, 1]), 1) - np.array(data["rest"][ob.name]["At"])
    assert set(parts) == set(data["rest"]), "부품 이름이 MobRigs 와 다르다"

    # ── 땅 점검 ──
    for act in data["actions"]:
        low, air = (9, 0, ""), (-9, 0)
        for fr in act["track"]:
            ys = {}
            for n, v in fr["parts"].items():
                s = np.array(v[12:15]) / np.array(data["rest"][n]["Size"])
                ys[n] = float(((verts[n] * s) @ np.array(v[6:9])).min() + v[1])
            n = min(ys, key=ys.get)
            low, air = min(low, (ys[n], fr["t"], n)), max(air, (ys[n], fr["t"]))
        print("%-11s 가장 낮음 %+.2f @%.2f %-24s 가장 뜸 %+.2f @%.2f%s" % (act["name"], *low, *air, "  ← 봐라" if low[0] < -0.12 or (act["name"] in FEET and air[0] > 0.12) else ""))
    if "check" in opt:
        return

    # ── 무대 ──
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = TILE
    sc.display.render_aa = "8"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_shadows, sh.shadow_intensity, sh.show_cavity = "STUDIO", "OBJECT", False, 0.3, True
    sc.display.light_direction = (-0.45, 0.35, 0.82)
    sh.background_type, sh.background_color = "VIEWPORT", (0.36, 0.40, 0.45)
    bpy.ops.mesh.primitive_cube_add(size=1)
    box = bpy.context.object.data
    bpy.data.objects.remove(bpy.context.object)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.5)
    ball = bpy.context.object.data
    bpy.data.objects.remove(bpy.context.object)
    cube(box, (300, 0.2, 300), (0, -0.16, 0), (0.66, 0.69, 0.64))
    for x in (-6, 0, 6):
        for z in (0, 6, -14, -20, -26):
            cube(box, (5, 0.1, 5), (x, -0.06, z), (0.74, 0.77, 0.71) if z < 0 else (0.72, 0.69, 0.69))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    txt = bpy.data.objects.new("Txt", bpy.data.curves.new("Txt", "FONT"))
    sc.collection.objects.link(txt)
    paint(txt, (0.05, 0.05, 0.05))
    txt.parent = cam

    yaw, pitch = math.radians(float(opt.get("yaw", 25))), math.radians(float(opt.get("pitch", 22)))
    away = Vector((-math.cos(yaw) * math.cos(pitch), math.sin(pitch), -math.sin(yaw) * math.cos(pitch)))
    rows, tmp = [], os.path.join(tempfile.gettempdir(), "mob_tile_%s.png" % mid)
    big = 1.0 if mid == "Freshroom" else 1.35
    for act in data["actions"]:
        row = []
        for s in act["shots"]:
            extra = []
            for n, v in act["track"][s["frame"] - 1]["parts"].items():
                rest = data["rest"][n]
                k = [b / a for a, b in zip(rest["Size"], v[12:15])]
                parts[n].matrix_world = A["B2R"] @ matrix(v) @ Matrix.Diagonal((*k, 1)) @ Matrix.Translation(-Vector(rest["At"])) @ A["B2R"]
            for v in s["fx"]:
                ob = bpy.data.objects.new("Fx", box)
                sc.collection.objects.link(ob)
                ob.matrix_world = A["B2R"] @ matrix(v) @ Matrix.Diagonal((*v[12:15], 1)) @ A["B2R"]
                extra.append(paint(ob, v[15:18], v[18]))
            for v in s["glow"]:
                ob = bpy.data.objects.new("Glow", ball)
                sc.collection.objects.link(ob)
                ob.matrix_world = A["B2R"] @ Matrix.Translation(v[:3]) @ Matrix.Scale(v[3] * 0.6, 4)
                extra.append(paint(ob, v[4:7], v[7] * 0.35))
            for x, y, z in s["allies"]:
                for dx, dy, size in ((-0.5, -2, (0.96, 2, 1)), (0.5, -2, (0.96, 2, 1)), (0, 0, (2, 2, 1)), (-1.5, 0, (0.96, 2, 1)), (1.5, 0, (0.96, 2, 1)), (0, 1.5, (1.2, 1, 1.2))):
                    extra.append(cube(box, size, (x + dx, y + dy, z), (0.70, 0.73, 0.82)))
            wide, cz = FAR.get(act["name"], (10.5 * big, None))
            wide, cz = float(opt.get("wide", wide)), float(opt["z"]) if "z" in opt else cz
            look = Vector((0, 2.6 * (wide / 10.5) ** 0.5, cz)) if cz is not None else Vector((s["at"][0], max(2.1 * big, s["at"][1] * 0.6 + 2.1 * big), s["at"][2] + (1.2 if (mid, act["name"]) == ("Freshroom", "Death") else -1.2)))      # 프레쉬룸만 뒤로 넘어진다
            R = A["H"].R
            cam.location = R(*(look + away * 60))
            cam.rotation_euler = (R(*look) - cam.location).to_track_quat("-Z", "Y").to_euler()
            cam.data.ortho_scale = wide
            cam.data.clip_end = 400
            txt.data.body = "%s %.2f%s" % (act["name"], s["t"], "  hit %.2f" % act["hit"] if act.get("hit") else " / %.2f" % act["duration"])
            txt.data.size = wide * 0.045
            txt.location = (-wide * 0.485, wide * TILE[1] / TILE[0] * 0.5 - wide * 0.045, -1)
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(tmp, check_existing=False)
            px = np.empty(TILE[0] * TILE[1] * 4, dtype=np.float32)
            im.pixels.foreach_get(px)
            row.append(px.reshape(TILE[1], TILE[0], 4))
            bpy.data.images.remove(im)
            for ob in extra:
                bpy.data.objects.remove(ob, do_unlink=True)
        rows += [row[i:i + 6] for i in range(0, len(row), 6)]
    cols = max(len(r) for r in rows)
    H, W = TILE[1] + 4, TILE[0] + 4
    sheet = np.ones((H * len(rows), W * cols, 4), dtype=np.float32)
    for j, row in enumerate(rows):
        for i, px in enumerate(row):
            y = (len(rows) - 1 - j) * H
            sheet[y:y + TILE[1], i * W:i * W + TILE[0]] = px
    out = bpy.data.images.new("Sheet", W * cols, H * len(rows))
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(HERE, "render", "%s.png" % opt.get("out", "motion_" + mid))
    out.file_format = "PNG"
    out.save()
    print("그림:", out.filepath_raw)


main()
