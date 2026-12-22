# -*- coding: utf-8 -*-
"""
hq.py — 무기 고급판(칼리스토 망치 수준, 2026-12-16) 공용 도구. 무기 하나 = models/weapons/hq_<무기Id>.py 의 build(H).
  사용자: "무기 전체적으로 칼리스토 망치 수준의 퀄리티는 가지도록 리모델링" — 기준: models/build_callisto_hammer.py
  (돌림체 곡면 + 서브디비전, 금 테·고리·띠, 보석 받침, 감은 가죽 결, 재질 묶음 4~6개).

무기 공간(로블록스, WeaponDefinitions 와 같다): 원점 = 쥐는 점, +Y = 손잡이 → 날·머리, -Z = 날이 향하는 쪽, X = 옆.
  점은 늘 R(x, y, z) 로 적는다(블렌더 (-x, z, y) — 내보낼 때 되돌아온다).
메시 이름 = <무기Id>_<Main|Off>_<묶음>, 묶음 = 재질 이름(영문·숫자만) — WeaponDefinitions 의 Skins 키와 같다.

돌리기: blender -b -P models/weapons/build_hq.py -- [무기Id ...] [export] [norender]
  → models/weapons/render/hq/<Id>_q34.png · _side.png, export 면 models/weapons/WeaponsHQ[_<Id>...].glb
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(HERE)
sys.path.insert(0, MODELS)
import build_callisto_outfit as O  # noqa: E402  (텍스처·재질·돌림체·관·이어 붙이기·GLB 내보내기)

lin, smooth, orient, lathe_rows, tube_rows = O.lin, O.smooth, O.orient, O.lathe, O.tube_rows
HOST = None   # 지금 짓는 조각 "<무기Id>_<Main|Off>"


def piece(wid, part="Main"):
    """이 뒤에 짓는 메시는 이 조각에 들어간다."""
    global HOST
    HOST = "%s_%s" % (wid, part)


def R(x, y, z):
    """로블록스 무기 공간 → 블렌더."""
    return Vector((-x, z, y))


# ═════════════════════════════ 재질 ═════════════════════════════
# 칼리스토 것(O.MATS): Leather · GloveLeather · SoleLeather · Brass · Gold · Pearl · Porcelain · Velvet · Silk · Suede · Tweed · Poplin · Twill
#                     Steel · BluedSteel · Glow(파란 빛)
# 여기서 더함(텍스처): DarkSteel(검게 그을린 강철) · Iron(두드린 쇠) · Wood · DarkWood · Bone · Rope
# 평면 재질은 flat(이름, (r,g,b 0~255), 거칠기, 금속, 빛=0, 알파=1) 로 무기 파일에서 바로 만든다(유리·빛·꽃잎 등).

def _wood(key, dark, light, seed):
    n = 512
    g = O.band_noise(n, 26, 18, seed, ax=14.0)
    rings = 0.5 + 0.5 * np.sin(g * 4.0)
    fine = O.band_noise(n, 120, 60, seed + 1, ax=20.0)
    alb = O.mix(O.C(*dark), O.C(*light), np.clip(rings * 0.8 + 0.1 * fine, 0, 1))
    O.tex_set(key, alb, rings * 0.25 + fine * 0.05, 2.0, np.clip(0.55 + 0.1 * rings, 0, 1), 0)


def make_extra_textures():
    n = 512
    h = O.band_noise(n, 60, 40, 211, ax=16.0)
    O.tex_set("DarkSteel", np.repeat(np.repeat(O.C(58, 60, 68)[None, None, :], n, 0), n, 1) * (0.9 + 0.1 * h)[:, :, None], h * 0.15, 1.5, np.clip(0.3 + 0.06 * h, 0, 1), 1)
    dents = O.fbm(n, 10, 221, 3)
    O.tex_set("Iron", np.repeat(np.repeat(O.C(92, 88, 84)[None, None, :], n, 0), n, 1) * (0.82 + 0.2 * dents)[:, :, None], dents * 0.5, 2.5, np.clip(0.45 + 0.15 * (1 - dents), 0, 1), 1)
    _wood("Wood", (78, 50, 30), (128, 86, 52), 231)
    _wood("DarkWood", (34, 24, 18), (66, 46, 32), 241)
    b = O.fbm(n, 30, 251, 3)
    O.tex_set("Bone", np.repeat(np.repeat(O.C(226, 214, 190)[None, None, :], n, 0), n, 1) * (0.9 + 0.1 * b)[:, :, None], b * 0.2, 1.5, np.clip(0.45 + 0.1 * b, 0, 1), 0)
    y, x = np.mgrid[0:n, 0:n] / n
    twist = (0.5 + 0.5 * np.cos(2 * np.pi * (x * 3 + y * 24))) ** 1.5
    O.tex_set("Rope", np.repeat(np.repeat(O.C(176, 146, 96)[None, None, :], n, 0), n, 1) * (0.75 + 0.3 * twist)[:, :, None], twist, 3.0, 0.9, 0)
    for key, tile in (("DarkSteel", 0.8), ("Iron", 0.8), ("Wood", 1.2), ("DarkWood", 1.2), ("Bone", 0.6), ("Rope", 0.3)):
        O.MATS[key] = (key, tile)


def flat(name, rgb, rough=0.5, metal=0.0, emit=0.0, alpha=1.0):
    """텍스처 없는 재질(유리·빛·꽃잎·실 등). 같은 이름을 두 번 부르면 처음 것을 쓴다."""
    if name in O.MATERIALS:
        return name
    col = tuple((c / 255.0) ** 2.2 for c in rgb) + (1.0,)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = col
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        b.inputs["Transmission Weight"].default_value = 0.9
    O.MATERIALS[name] = m
    O.MATS[name] = (None, 1.0)
    return name


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O.PIECES.clear()
    O.make_textures()
    make_extra_textures()
    O.make_materials()


# ═════════════════════════════ 모양 도구 ═════════════════════════════
# 모두 HOST(piece 로 정한 조각)에 쌓인다. mat = 재질 = 묶음 이름. sub = 서브디비전 단계(0 = 각진 그대로).

def mesh(name, mat, rows, closed=True, cap0=None, cap1=None, sub=1, solid=0.0, fix_normals=True):
    """점 줄들(rows, 각 줄 같은 길이)을 이어 붙인 면. 면 방향은 fix_normals 가 바깥으로 다시 맞춘다."""
    ob = O.mesh_obj(name, rows, closed, cap0, cap1)
    if fix_normals:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        # 끝이 열린 관은 recalc 가 안쪽을 바깥으로 고를 때가 있다(2026-12-23 검집·자루 가죽의 속이 비쳐 보임) → 가운데에서 본 부피가 음수면 뒤집는다
        c = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
        if sum((f.calc_center_median() - c).dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
    O.finish(ob, HOST, mat, sub, solid=solid, offset=0.0)
    return ob


def lathe(name, mat, profile, seg=16, sub=1, base=(0, 0, 0), axis=(0, 1, 0), twist=0.0):
    """돌림체: profile = [(반지름, 축 위치)] — 축은 무기 공간 axis(기본 +Y), base 에서 시작. 반지름 0 인 끝 = 막음."""
    M = Matrix.Translation(R(*base)) @ orient(R(*axis)) @ Matrix.Rotation(twist, 4, "Z")
    rows, c0, c1 = O.lathe(profile, seg, M)
    return mesh(name, mat, rows, True, c0, c1, sub)


def ring(name, mat, y, r, h, seg=18, base=(0, 0, 0), axis=(0, 1, 0)):
    """축 둘레 테(금 고리 등) — 가운데 y, 반지름 r, 높이 h."""
    return lathe(name, mat, [(r - 0.02, y - h / 2), (r, y - h / 2 + 0.015), (r, y + h / 2 - 0.015), (r - 0.02, y + h / 2)], seg, 1, base, axis)


def wrap(name, mat, y0, y1, r, bump=0.012, pitch=0.045, seg=16, base=(0, 0, 0), axis=(0, 1, 0)):
    """감은 가죽·끈 손잡이 — 감은 결이 물결로 도드라진다(칼리스토 망치 GripLow 와 같은 방식)."""
    prof = [(r - 0.015, y0)]
    n = max(2, int((y1 - y0) / pitch))
    for i in range(n + 1):
        prof.append((r + bump * (1 if i % 2 == 0 else -1), y0 + (y1 - y0) * i / n))
    prof.append((r - 0.015, y1))
    return lathe(name, mat, prof, seg, 1, base, axis)


def tube(name, mat, pts, radius, seg=8, sub=1, round_start=True):
    """점(무기 공간 Vector 들 — R() 로 만든 것)을 잇는 관. radius 는 수 또는 f(t 0~1)."""
    O.add_tube(name, HOST, mat, pts, radius, seg, sub, round_start)


def gem(name, center, r, normal=(0, 0, -1), mat="Glow", setmat="Gold", seg=12, prongs=8):
    """보석(반구) + 금 받침(별 꼴 판). center = R(...) 점, normal = 무기 공간 방향(보석이 보는 쪽)."""
    M = Matrix.Translation(center) @ orient(R(*normal))
    rows, c0, c1 = O.lathe([(0.0, -r * 0.3)] + [(r * math.cos(a), r * math.sin(a) * 0.9) for a in (0.0, 0.5, 0.9, 1.25)] + [(0.0, r * 0.95)], seg, M)
    O.finish(O.mesh_obj(name, rows, True, c0, c1), HOST, mat, 1)
    if setmat:
        pts, top = [], []
        for k in range(prongs):
            rr = r * (1.9 if k % 2 == 0 else 0.95)
            a = k * 2 * math.pi / prongs
            pts.append(M @ Vector((rr * math.cos(a), rr * math.sin(a), -0.01)))
            top.append(M @ Vector((rr * 0.85 * math.cos(a), rr * 0.85 * math.sin(a), 0.035)))
        O.finish(O.mesh_obj(name + "Set", [pts, top], True, M @ Vector((0, 0, -0.02)), M @ Vector((0, 0, 0.04))), HOST, setmat, 0)


def blade_section(af, ab, t, bevel=0.4, back="edge", spine=0.8):
    """칼날 단면(나비 방향 w, 두께 방향 u) 점 8개 — af = 앞날(-Z 쪽) 반나비, ab = 뒤 반나비, t = 반두께.
    bevel = 날 세운 면이 나비에서 차지하는 몫. back = "edge"(양날) | "spine"(외날 — 등이 평평, 두께 t*spine)."""
    fb = af * (1 - bevel)
    if back == "edge":
        bb = ab * (1 - bevel)
        return [(af, 0.0), (fb, t), (0.0, t), (-bb, t), (-ab, 0.0), (-bb, -t), (0.0, -t), (fb, -t)]
    return [(af, 0.0), (fb, t), (0.0, t), (-ab, t * spine), (-ab - t * 0.3, 0.0), (-ab, -t * spine), (0.0, -t), (fb, -t)]


def sweep(name, mat, stations, sub=1, cap=True):
    """칼날·낫날처럼 단면을 길을 따라 늘어놓은 몸.
    stations = [(중심 R(...), 앞날 방향(무기 공간 3-튜플), 두께 방향(무기 공간 3-튜플), 단면 점들)] — 단면은 blade_section 이나 [(w,u)] 직접.
    첫·끝 단면은 cap 이면 가운데 점으로 막는다(끝을 뾰족하게 하려면 마지막 단면을 아주 작게)."""
    rows = []
    for c, wdir, udir, sec in stations:
        w, u = R(*wdir).normalized(), R(*udir).normalized()
        rows.append([c + w * a + u * b for a, b in sec])
    c0 = c1 = None
    if cap:
        c0 = sum((p for p in rows[0]), Vector()) / len(rows[0])
        c1 = sum((p for p in rows[-1]), Vector()) / len(rows[-1])
    return mesh(name, mat, rows, True, c0, c1, sub)


def box(name, mat, center, size, rot=(0, 0, 0), sub=0):
    """상자(무기 공간 가운데·크기·회전(도, Y·X·Z 순)) — 덧판 같은 단순 덩어리. sub 로 둥글린다."""
    sx, sy, sz = (s / 2 for s in size)
    rx, ry, rz = (math.radians(a) for a in rot)
    Rm = (Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z"))
    def P(x, y, z):
        v = Rm @ Vector((x, y, z))
        return R(center[0] + v.x, center[1] + v.y, center[2] + v.z)
    rows = [[P(-sx, y, -sz), P(sx, y, -sz), P(sx, y, sz), P(-sx, y, sz)] for y in (-sy, sy)]
    return mesh(name, mat, rows, True, P(0, -sy, 0), P(0, sy, 0), sub)


# ═════════════════════════════ 마무리 · 렌더 · 내보내기 ═════════════════════════════

def collect():
    """쌓인 조각을 (조각, 재질)마다 하나로 잇고 재질·UV·부드러운 면을 입힌다 → [(이름, 블렌더 오브젝트, 삼각형 수)]."""
    out = []
    for (host, mat), parts in sorted(O.PIECES.items()):
        ob = O.dress(O.join(parts, "%s_%s" % (host, mat)), mat, 35)
        out.append(ob)
    O.PIECES.clear()
    return out


def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for o in objs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            lo = Vector((min(lo[i], p[i]) for i in range(3)))
            hi = Vector((max(hi[i], p[i]) for i in range(3)))
    return lo, hi


def report(wid, objs):
    """조각마다 로블록스 무기 공간 크기(설계도 Part 정의와 견줄 것)와 메시마다 삼각형 수(2만 넘으면 경고)."""
    for part in ("Main", "Off"):
        mine = [o for o in objs if o.name.startswith("%s_%s_" % (wid, part))]
        if not mine:
            continue
        lo, hi = bbox(mine)
        # 블렌더 (bx, by, bz) = 로블록스 (-x, z, y)
        print("  %s.%s  X %.2f~%.2f  Y %.2f~%.2f  Z %.2f~%.2f" % (wid, part, -hi.x, -lo.x, lo.z, hi.z, lo.y, hi.y))
        for o in mine:
            t = O.tris(o)
            print("    %-34s %6d tri%s" % (o.name, t, "  !!! 2만 넘음" if t > 20000 else ""))


def render(wid, objs):
    """Main(왼쪽)과 Off(오른쪽)를 나란히, 옆(side — 칼날 넓이가 보이는 X 방향)과 3/4(q34) 두 장."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    if not scene.world:
        world = bpy.data.worlds.new("W")
        scene.world = world
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.36, 0.44, 1)
        for nm, loc, e in (("Key", (-4, -6, 6), 600), ("Rim", (5, 5, 4), 400), ("Fill", (6, -4, -1), 150)):
            ld = bpy.data.lights.new(nm, "AREA")
            ld.energy, ld.size = e, 4
            lo = bpy.data.objects.new(nm, ld)
            lo.location = loc
            lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            O.scol().objects.link(lo)
    main = [o for o in objs if "_Main_" in o.name]
    off = [o for o in objs if "_Off_" in o.name]
    shift = Vector()
    if off and main:
        lo, hi = bbox(main)
        lo2, hi2 = bbox(off)
        shift = Vector((0, hi.y - lo2.y + 0.6, 0))   # 블렌더 +y = 두 카메라 모두 화면 오른쪽
        for o in off:
            o.location += shift
        bpy.context.view_layer.update()
    lo, hi = bbox(objs)
    mid = (lo + hi) / 2
    size = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    tall = (hi.z - lo.z) >= max(hi.x - lo.x, hi.y - lo.y)
    scene.render.resolution_x, scene.render.resolution_y = (700, 1000) if tall else (1000, 700)
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if cam.name not in O.scol().objects:
        O.scol().objects.link(cam)
    cam.data.lens = 50
    scene.camera = cam
    out = os.path.join(HERE, "render", "hq")
    os.makedirs(out, exist_ok=True)
    for tag, d in (("side", (1.0, -0.12, 0.1)), ("q34", (0.72, -0.72, 0.35))):
        d = Vector(d).normalized()
        # 가로 화면(1000×700)에 높이가 비슷한 것(오브·약병)은 위아래가 잘리므로 높이에 맞춰 물러선다(2026-12-17)
        cam.location = mid + d * size * (1.75 if tall else max(1.75, 1.75 * (hi.z - lo.z) / (0.7 * size)))
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out, "%s_%s.png" % (wid, tag))
        bpy.ops.render.render(write_still=True)
    for o in off:
        o.location -= shift
    bpy.context.view_layer.update()
    for o in objs:
        o.hide_render = True


def export(objs, path):
    for o in objs:
        o.hide_render = False
    # 앞(-Z) 표지: 스튜디오가 GLB 를 세로축으로 반 바퀴 돌려 가져오는 때가 있다(2026-12-18) — WeaponMeshes 가 이걸 보고 되돌린다
    front = O.marker("WeaponsFront_Marker")
    front.data.transform(Matrix.Translation((0, -3, 0)))
    O.export_glb(objs + [O.marker("WeaponsOrigin_Marker"), front], path)
