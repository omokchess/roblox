# -*- coding: utf-8 -*-
"""
preview.py — 전장 배경(src/client/ArenaThemes/<Id>.luau)을 게임 카메라로 그려 본다(Blender, EEVEE).

  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P tools/arena/preview.py -- Plains [quick] [cam x y z 보는x y z]
     quick = 16:9 반 크기 한 장만(고치며 볼 때) · cam = 아무 자리에서 한 장(_cam.png, 조각 확인용)
  먼저 export.luau(검사 + JSON)를 돌린다. 검사에 걸려도 그림은 그리고, 마지막에 실패(1)로 끝난다.
  나오는 것: tools/arena/out/<Id>_169 / _169_ui(카드 자리 20% 띠) / _wide / _32 / _top .png, 화면 맨바닥 비율(광선 96x54)

좌표: 로블록스 (x, y, z) → 블렌더 (x, -z, y). 뒤집힘이 없는 돌림이라 아군(-X)이 화면 왼쪽에 온다.
빛: 게임 시각 14시(해가 거의 머리 위, 앞면에는 직사광이 거의 안 든다), 안개·색은 RegionAtmosphere MOOD 를 흉내 낸 것 — 아래 MOOD 표.
"""
import json
import math
import os
import subprocess
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "arena", "out")
LUNE = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Lune.Lune_Microsoft.Winget.Source_8wekyb3d8bbwe\lune.exe")

# 테마 → 그 지역 안개·빛(RegionAtmosphere.luau 의 MOOD 에서 옮김): 짙기, 안개색, 바깥 주변광, 밝기, 색조, 채도, 대비, 번짐
MOOD = {
    "Plains": (0.22, (206, 214, 202), (152, 160, 146), 2.9, (255, 250, 240), 0.12, 0.12, 0.8),
    "Forest": (0.38, (146, 176, 142), (92, 114, 90), 2.2, (234, 252, 230), 0.05, 0.18, 1.0),
    "Desert": (0.30, (234, 212, 170), (198, 178, 138), 3.3, (255, 242, 214), 0.08, 0.16, 1.25),
    "Swamp": (0.50, (170, 170, 128), (102, 108, 82), 1.9, (246, 252, 220), -0.16, 0.10, 0.75),
    "Mine": (0.34, (200, 190, 160), (128, 120, 106), 2.4, (252, 246, 228), -0.08, 0.18, 0.9),
    "Snow": (0.38, (214, 228, 242), (182, 200, 216), 3.0, (236, 246, 255), -0.10, 0.14, 1.25),
    "Volcano": (0.42, (202, 132, 96), (132, 84, 62), 2.1, (255, 224, 200), 0.18, 0.30, 1.5),
    "Sanctuary": (0.26, (228, 216, 178), (170, 156, 118), 2.9, (255, 246, 222), 0.10, 0.16, 1.6),
}
# 눈 조절값(게임 화면과 다르면 여기만): 해 세기 = 밝기 × SUN, 안개 = 1 - exp(-거리 × 짙기^1.3 × FOG), 채도·대비는 GRADE 배
SUN, FOG, GRADE = 0.95, 0.0065, 0.6
CAMS = {"169": (1600, 900, 24.4, 34.9), "wide": (1680, 800, 21.3, 30.3), "32": (1500, 1000, 28.1, 40.2)}

# 재료 → (잡티 크기(클수록 잘다), 세기). 질감은 명암 얼룩만 흉내
GRAIN = {
    "Grass": (1.6, 0.30), "LeafyGrass": (1.1, 0.42), "Ground": (0.9, 0.28), "Mud": (0.6, 0.28), "Sand": (1.4, 0.14),
    "Slate": (0.45, 0.30), "Rock": (0.35, 0.36), "Basalt": (0.7, 0.36), "Cobblestone": (0.9, 0.36), "Limestone": (0.5, 0.2),
    "CrackedLava": (0.35, 0.5), "Wood": (1.2, 0.25), "WoodPlanks": (0.8, 0.28), "Fabric": (2.0, 0.12), "Snow": (0.7, 0.08),
}


def lin(c):
    return tuple((v / 255) / 12.92 if v <= 10.31 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c)


def bl(p):
    return Vector((p[0], -p[2], p[1]))


AX = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
CUBE = [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1), (-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)]
CUBE_F = [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (6, 7, 3, 2), (5, 6, 2, 1), (7, 4, 0, 3)]
WEDGE = [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1), (1, 1, 1), (-1, 1, 1)]  # 높은 쪽 = +Z
WEDGE_F = [(0, 1, 2, 3), (5, 4, 1, 0), (3, 2, 4, 5), (1, 4, 2), (0, 3, 5)]


def shape_mesh(kind, s):
    if kind == "Wedge":
        return [(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x, y, z in WEDGE], WEDGE_F
    if kind == "Cylinder":  # 축 = X
        n, r = 20, min(s[1], s[2]) / 2
        ring = [(math.cos(i * math.tau / n) * r, math.sin(i * math.tau / n) * r) for i in range(n)]
        v = [(-s[0] / 2, a, b) for a, b in ring] + [(s[0] / 2, a, b) for a, b in ring]
        return v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    if kind == "Ball":
        r, v, f, n, m = min(s) / 2, [], [], 16, 8
        for j in range(m + 1):
            a = math.pi * j / m
            v += [(r * math.sin(a) * math.cos(i * math.tau / n), r * math.cos(a), r * math.sin(a) * math.sin(i * math.tau / n)) for i in range(n)]
        for j in range(m):
            f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
        return v, f
    return [(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x, y, z in CUBE], CUBE_F


MATS = {}


def material(rgb, kind, alpha, mood):
    key = (tuple(rgb), kind, round(alpha, 2))
    if key in MATS:
        return MATS[key]
    density, fog = mood[0], mood[1]
    m = bpy.data.materials.new("m%d" % len(MATS))
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial")
    if kind == "Neon":
        surf = N("ShaderNodeEmission")
        surf.inputs[0].default_value = (*lin(rgb), 1)
        surf.inputs[1].default_value = 1.25
    else:
        surf = N("ShaderNodeBsdfDiffuse")
        size, amp = GRAIN.get(kind, (0.8, 0.12))
        geo, noise, ramp, mul = N("ShaderNodeNewGeometry"), N("ShaderNodeTexNoise"), N("ShaderNodeMapRange"), N("ShaderNodeVectorMath")
        noise.inputs["Scale"].default_value = size
        noise.inputs["Detail"].default_value = 4
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.3, 0.7
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 1 - amp, 1 + amp * 0.6
        mul.operation = "SCALE"
        mul.inputs[0].default_value = lin(rgb)
        L(geo.outputs["Position"], noise.inputs["Vector"])
        L(noise.outputs[0], ramp.inputs["Value"])
        L(ramp.outputs[0], mul.inputs["Scale"])
        L(mul.outputs[0], surf.inputs[0])
    last = surf.outputs[0]
    # 안개: 카메라 거리만큼 안개색으로
    cam, calc, mix, haze = N("ShaderNodeCameraData"), N("ShaderNodeMath"), N("ShaderNodeMixShader"), N("ShaderNodeEmission")
    calc.operation = "POWER"
    calc.inputs[0].default_value = math.exp(-(density ** 1.3) * FOG)
    L(cam.outputs["View Distance"], calc.inputs[1])
    haze.inputs[0].default_value = (*lin(fog), 1)
    L(calc.outputs[0], mix.inputs[0])
    L(haze.outputs[0], mix.inputs[1])
    L(last, mix.inputs[2])
    last = mix.outputs[0]
    if alpha < 1:
        clear, mix2 = N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader")
        mix2.inputs[0].default_value = alpha
        L(clear.outputs[0], mix2.inputs[1])
        L(last, mix2.inputs[2])
        last = mix2.outputs[0]
        m.surface_render_method = "BLENDED"
    L(last, out.inputs[0])
    MATS[key] = m
    return m


class Bag:
    """(재료 → 꼭짓점·면) 을 모아 물체 하나씩으로"""

    def __init__(self, mood):
        self.mood, self.data = mood, {}

    def add(self, kind, size, cf, rgb, mat, t=0.0, tag="prop"):
        v, f = shape_mesh(kind, size)
        rot = Matrix((cf[3:6], cf[6:9], cf[9:12]))
        pos = Vector(cf[:3])
        vs, fs = self.data.setdefault((tuple(rgb), mat, round(1 - t, 2), tag), ([], []))
        base = len(vs)
        vs += [AX @ (rot @ Vector(p) + pos) for p in v]
        fs += [tuple(base + i for i in q) for q in f]

    def box(self, size, pos, rgb, mat="SmoothPlastic", t=0.0, tag="actor"):
        self.add("Block", size, (*pos, 1, 0, 0, 0, 1, 0, 0, 0, 1), rgb, mat, t, tag)

    def build(self):
        for i, ((rgb, mat, alpha, tag), (vs, fs)) in enumerate(self.data.items()):
            me = bpy.data.meshes.new("b%d" % i)
            me.from_pydata(vs, [], fs)
            me.materials.append(material(rgb, mat, alpha, self.mood))
            me.validate()
            o = bpy.data.objects.new("%s_%d" % (tag, i), me)
            if alpha < 1 or mat == "Neon":
                o.visible_shadow = False
            bpy.context.scene.collection.objects.link(o)


def actors(bag):
    """격자 칸(BattleArena: 칸 5 + 틈 1, 가운데 8) · R6 인형 넷 · 슬라임 셋"""
    line = (196, 214, 236)
    for side in (-1, 1):
        for c in range(6):
            for z in (-6, 0, 6):
                x = side * (4 + 3 + 6 * c)
                bag.box((4.8, 0.04, 4.8), (x, 0.12, z), line, t=0.9)
                for dx, dz, sx, sz in ((0, 2.34, 4.8, 0.12), (0, -2.34, 4.8, 0.12), (2.34, 0, 0.12, 4.56), (-2.34, 0, 0.12, 4.56)):
                    bag.box((sx, 0.02, sz), (x + dx, 0.16, z + dz), line, "Neon", 0.45)
    skin = (234, 196, 160)
    for x, z, top, leg in ((-7, -6, (150, 52, 48), (42, 40, 48)), (-13, 0, (58, 78, 120), (40, 44, 56)), (-13, 6, (60, 58, 66), (34, 32, 36)), (-25, -6, (206, 198, 180), (92, 74, 56))):
        for dz in (-0.5, 0.5):
            bag.box((1, 2, 0.98), (x, 1, z + dz), leg)
        bag.box((1, 2, 2), (x, 3, z), top)
        for dz in (-1.5, 1.5):
            bag.box((1, 2, 1), (x, 3.02, z + dz), skin)
        bag.box((1.2, 1.2, 1.2), (x, 4.6, z), skin)
    for x, z, s, rgb in ((7, 0, 3.4, (96, 190, 110)), (13, -6, 3.4, (96, 190, 110)), (13, 6, 4.0, (206, 84, 70))):
        bag.box((s, s * 0.82, s), (x, s * 0.41 + 0.15, z), rgb, t=0.15)
        for dz in (-0.7, 0.7):
            bag.box((0.1, 0.6, 0.4), (x - s / 2, s * 0.5, z + dz), (20, 20, 24))


def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)  # 아래 줄부터, sRGB 그대로


def save(a, path):
    h, w, _ = a.shape
    img = bpy.data.images.new("out", w, h, alpha=False)
    img.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)


def grade(path, mood):
    """색조·채도·대비·번짐(게임의 후처리 자리)"""
    _, _, _, _, tint, sat, con, bloom = mood
    full = load(path)
    a = full[:, :, :3]
    h, w, _ = a.shape
    ph, pw = h + w // 8, w + w // 8  # 번짐이 반대쪽 끝으로 돌아 나오지 않게 여백
    fy, fx = np.fft.fftfreq(ph)[:, None], np.fft.rfftfreq(pw)[None]
    soft = np.exp(-2 * (math.pi * w / 110) ** 2 * (fx * fx + fy * fy))[:, :, None]
    hot = np.clip((a - 0.82) * 2.2, 0, 1)
    a = a + np.fft.irfft2(np.fft.rfft2(hot, s=(ph, pw), axes=(0, 1)) * soft, s=(ph, pw), axes=(0, 1))[:h, :w] * 0.35 * bloom
    a = a * (np.array(tint, np.float32) / 255)
    grey = a.mean(axis=2, keepdims=True)
    a = grey + (a - grey) * (1 + sat * GRADE)
    full[:, :, :3] = (a - 0.5) * (1 + con * GRADE) + 0.5
    save(full, path)


def bare_share(scene, cam_pos):
    """16:9 화면에서 아무것도 없는 바닥(이름이 '바닥' 으로 시작하는 무리)의 비율. UI 가 덮는 아래 20% 와 비워야 하는 격자 둘레는 뺀다"""
    deps = bpy.context.evaluated_depsgraph_get()
    t, hit, n = math.tan(math.radians(35)), 0, 0
    f, u = Vector((0, math.cos(math.radians(35)), -math.sin(math.radians(35)))), Vector((0, math.sin(math.radians(35)), math.cos(math.radians(35))))
    for j in range(43):
        for i in range(96):
            d = (f + u * t * (1 - (j + 0.5) / 27) + Vector((1, 0, 0)) * t * 16 / 9 * ((i + 0.5) / 48 - 1)).normalized()
            ok, at, _, _, obj, _ = scene.ray_cast(deps, cam_pos, d)
            if ok and (obj.name.startswith("actor") or (abs(at.x) < 46 and abs(at.y) < 13)):
                continue
            n += 1
            hit += bool(ok and obj.name.startswith("ground"))
    return 100 * hit / n


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    tid, quick = args[0], "quick" in args
    mood = MOOD[tid]
    check = subprocess.run([LUNE, "run", "tools/arena/export.luau", tid], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    print(check.stdout, check.stderr)
    with open(os.path.join(OUT, tid + ".json"), encoding="utf-8") as fh:
        data = json.load(fh)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16 if quick else 48
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"

    bag = Bag(mood)
    for p in data["parts"]:
        bag.add(p["shape"], p["size"], p["cf"], p["rgb"], p["material"], p["t"], "ground" if p["group"].startswith("바닥") else "prop")
    actors(bag)
    bag.build()

    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    path, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*lin(mood[2]), 1)
    mix.inputs["B"].default_value = (*lin([min(255, v * 1.04) for v in mood[1]]), 1)
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bg.inputs[0])
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = mood[3] * SUN, math.radians(1), (1, 0.96, 0.88)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = bl((-0.5, 0.84, 0.18)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(so)
    for x, y, z, r, g, b, rng, power in data["lights"]:
        li = bpy.data.lights.new("p", "POINT")
        li.energy, li.color, li.use_shadow, li.shadow_soft_size = power * rng * rng * 2, lin((r, g, b)), False, 1.0
        lo = bpy.data.objects.new("p", li)
        lo.location = bl((x, y, z))
        sc.collection.objects.link(lo)

    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    cam.clip_end = 4000

    def shoot(name, w, h, post=True):
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.filepath = os.path.join(OUT, "%s_%s.png" % (tid, name))
        bpy.ops.render.render(write_still=True)
        if post:
            grade(sc.render.filepath, mood)
        return sc.render.filepath

    if "cam" in args:
        v = [float(a) for a in args[args.index("cam") + 1:][:6]]
        cam.sensor_fit, cam.angle = "VERTICAL", math.radians(50)
        co.location = bl(v[:3])
        co.rotation_euler = (bl(v[3:]) - bl(v[:3])).to_track_quat("-Z", "Y").to_euler()
        shoot("cam", 1200, 750)
        return check.returncode

    cam.sensor_fit, cam.angle = "VERTICAL", math.radians(70)
    co.rotation_euler = (math.radians(90 - 35), 0, 0)
    for name, (w, h, ey, ez) in CAMS.items():
        if quick and name != "169":
            continue
        co.location = bl((0, ey, ez))
        p = shoot(name, w // 2 if quick else w, h // 2 if quick else h)
        if name == "169" and not quick:
            ui = load(p)
            ui[: int(h * 0.2), :, :3] = ui[: int(h * 0.2), :, :3] * 0.22 + np.array((16, 14, 18)) / 255 * 0.78
            save(ui, p.replace("_169", "_169_ui"))
    bpy.context.view_layer.update()
    print("맨바닥 %.0f%% (16:9, 격자 둘레·UI 자리 빼고)" % bare_share(sc, bl((0, 24.4, 34.9))))

    if not quick:  # 배치도: 위 = 뒤(-Z), x ±300, z -330..60 (안개 없이 = 아주 멀리서 보지 않고 직교로)
        cam.type, cam.sensor_fit, cam.ortho_scale = "ORTHO", "HORIZONTAL", 600
        co.location, co.rotation_euler = bl((0, 120, -135)), (0, 0, 0)
        shoot("top", 1500, 975, False)
    return check.returncode


if __name__ == "__main__":
    code = 1
    try:
        code = main()
    except Exception:
        import traceback

        traceback.print_exc()
    sys.stdout.flush()
    os._exit(code)
