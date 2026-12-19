# -*- coding: utf-8 -*-
"""
symbols/lib.py — 스킬 상징 그림(정물)의 블렌더 쪽 공용 도구. (2026-12-18)

symbols/<스킬 Id>.py 가 build() 로 정물 하나를 놓으면, 여기서 카메라를 칸에 맞추고 Cycles 로 한 번 찍어
명암·법선·깊이·물체 번호·빗금 방향을 npz 하나로 내보낸다. 펜 그림으로 바꾸는 쪽은 ../symbol_ink.py.

직접 돌릴 일은 없다(symbol_ink.py 가 부른다):
  blender -b -P tools/card_art/symbols/lib.py -- <Id> <out.npz>

장면 규칙: z 위, 카메라는 -Y 쪽에서 본다, 땅은 z=0, 빛은 왼쪽 위 앞.
빗금 방향: 재질마다 axis(축) — 그 축에 수직으로 썬 단면선을 따라 빗금이 돈다. 꽃잎처럼 결이 따로 있으면 hd 로 준다.
"""
import importlib
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

RW, RH = 1536, 1080   # 최종 512x360 의 3배
MATS = []             # 재질별 펜 설정(번호 = pass_index - 1)
OPT = dict(az=0, el=18, lens=85, fill=0.95, sun=3.0, amb=0.45, sky=0.6, samples=48, ground=True, frame=None)


# ── 수학 ──────────────────────────────────────────


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise3(P, f=1.0, seed=0):
    """부드러운 3차원 값 잡음(-1~1)"""
    q = np.asarray(P, np.float64) * f + seed * 17.31
    i = np.floor(q).astype(np.int64)
    t = q - i
    t = t * t * (3 - 2 * t)
    out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        k = i + o
        h = (k[..., 0] * 73856093 ^ k[..., 1] * 19349663 ^ k[..., 2] * 83492791 ^ seed * 2654435) & 0x7FFFFFFF
        h = (h * 1103515245 + 12345 & 0x7FFFFFFF) ^ h >> 13
        v = (h * 1103515245 + 12345 & 0x7FFFFFFF) / 0x7FFFFFFF * 2 - 1
        w = np.where(o, t, 1 - t)
        out = out + v * w[..., 0] * w[..., 1] * w[..., 2]
    return out


def fbm3(P, f=1.0, seed=0, oct=4):
    return sum(noise3(P, f * 2 ** k, seed + k) * 0.5 ** k for k in range(oct)) / 1.6


def spline(pts, n=60, closed=False):
    """손 좌표 몇 개를 지나는 부드러운 곡선(Catmull-Rom)"""
    p = np.asarray(pts, np.float64)
    m = len(p)
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    segs = m if closed else m - 1
    t = np.linspace(0, segs, n, endpoint=not closed)
    i = np.minimum(t.astype(int), segs - 1)
    u = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def unit(v):
    v = np.asarray(v, np.float64)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def rot(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))


def seg_dist(P, pts):
    """점들 P(..., k) 에서 꺾은선 pts 까지 거리와 그 자리(0~1)"""
    P = np.asarray(P, np.float64)
    pts = np.asarray(pts, np.float64)
    best = np.full(P.shape[:-1], 1e9)
    at = np.zeros(P.shape[:-1])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for k in range(len(pts) - 1):
        a, d = pts[k], pts[k + 1] - pts[k]
        t = np.clip(((P - a) @ d) / (d @ d + 1e-12), 0, 1)
        dd = np.linalg.norm(P - a - t[..., None] * d, axis=-1)
        hit = dd < best
        best = np.where(hit, dd, best)
        at = np.where(hit, (L[k] + t * (L[k + 1] - L[k])) / L[-1], at)
    return best, at


# ── 재질 ──────────────────────────────────────────


def mat(name, tone=0.7, rough=0.5, metal=0.0, axis=(0, 0, 1), hd=False, sep=1.0, red=False, line=1.0, hatch=True, glow=0.0,
        crease=True):
    """tone 제 색 밝기, axis 빗금 축, hd=True 면 메시의 hd 속성을 빗금 방향으로, sep 빗금 간격 배수,
    line 윤곽 굵기 배수, red 강조색, hatch=False 면 빗금 없이 윤곽만(불꽃), crease=False 면 안쪽 꺾임선 없음"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (tone, tone, tone, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if glow:
        p.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        p.inputs["Emission Strength"].default_value = glow
    if hd:
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "hd"
        src = a.outputs["Vector"]
    else:
        g = nt.nodes.new("ShaderNodeNewGeometry")
        c = nt.nodes.new("ShaderNodeVectorMath")
        c.operation = "CROSS_PRODUCT"
        c.inputs[0].default_value = axis
        nt.links.new(g.outputs["Normal"], c.inputs[1])
        src = c.outputs[0]
    e = nt.nodes.new("ShaderNodeVectorMath")
    e.operation = "MULTIPLY_ADD"
    e.inputs[1].default_value = (0.5, 0.5, 0.5)
    e.inputs[2].default_value = (0.5, 0.5, 0.5)
    nt.links.new(src, e.inputs[0])
    o = nt.nodes.new("ShaderNodeOutputAOV")
    o.aov_name = "hdir"
    nt.links.new(e.outputs[0], o.inputs["Color"])
    MATS.append(dict(name=name, sep=sep, red=red, line=line, hatch=hatch, crease=crease))
    m.pass_index = len(MATS)
    return m


# ── 메시 ──────────────────────────────────────────


def mesh(name, V, F, m, hd=None, smooth=True, solid=0.0, sub=0):
    V = np.asarray(V, np.float32).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    if isinstance(F, np.ndarray):
        k = F.shape[1]
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
        me.update(calc_edges=True)
        me.validate()
    else:
        me.from_pydata(V.tolist(), [], F)
        me.update()
    if hd is not None:
        a = me.attributes.new("hd", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", unit(np.asarray(hd).reshape(-1, 3)).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth))
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.pass_index = len(bpy.context.scene.collection.objects)
    if solid:
        s = ob.modifiers.new("S", "SOLIDIFY")
        s.thickness = abs(solid)
        s.offset = -1 if solid > 0 else 1
    if sub:
        s = ob.modifiers.new("Sub", "SUBSURF")
        s.levels = s.render_levels = sub
    return ob


def grid_faces(nv, nu, cu=False, cv=False):
    i = np.arange(nv * nu).reshape(nv, nu)
    if cu:
        i = np.hstack([i, i[:, :1]])
    if cv:
        i = np.vstack([i, i[:1]])
    return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


def grid(name, P, m, cu=False, cv=False, hd=None, keep=None, **kw):
    """P[nv, nu, 3] 곡면. cu/cv 이어 붙임, hd 'u'/'v' = 그 줄을 따라 빗금, keep[nv, nu] 거짓인 자리는 뚫음"""
    nv, nu = P.shape[:2]
    F = grid_faces(nv, nu, cu, cv)
    if keep is not None:
        F = F[keep.ravel()[F].all(1)]
    H = None
    if hd:
        ax = 1 if hd == "u" else 0
        if (cu and hd == "u") or (cv and hd == "v"):
            H = np.roll(P, -1, ax) - np.roll(P, 1, ax)
        else:
            H = np.gradient(P, axis=ax)
    return mesh(name, P, F, m, hd=H, **kw)


def lathe(name, prof, m, n=96, at=(0, 0, 0), R=None, smooth_prof=0, **kw):
    """(반지름, 높이) 줄을 z 축 둘레로 돌린다"""
    prof = np.asarray(prof, np.float64)
    if smooth_prof:
        prof = spline(prof, smooth_prof)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.maximum(prof[:, 0], 1e-4)[:, None]
    P = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(prof[:, 1:2], n, 1)], -1)
    if R is not None:
        P = P @ np.asarray(R).T
    return grid(name, P + np.asarray(at), m, cu=True, hd="u", **kw)


def tube(name, pts, r, m, n=12, hd="u", closed=False, flat=1.0, **kw):
    """줄을 따라가는 관. r 은 수 또는 줄마다 값. 끝은 오므려 막는다"""
    p = np.asarray(pts, np.float64)
    r = np.broadcast_to(np.asarray(r, np.float64), (len(p),)).copy()
    T = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0))
    nrm = np.cross(T[0], [0, 0, 1.0])
    if np.linalg.norm(nrm) < 1e-3:
        nrm = np.cross(T[0], [1.0, 0, 0])
    N = [unit(nrm)]
    for k in range(1, len(p)):
        v = N[-1] - T[k] * (N[-1] @ T[k])
        N.append(unit(v))
    N = np.array(N)
    B = np.cross(T, N)
    if not closed:
        p = np.vstack([p[:1], p, p[-1:]])
        N, B = np.vstack([N[:1], N, N[-1:]]), np.vstack([B[:1], B, B[-1:]])
        r = np.concatenate([[1e-4], r, [1e-4]])
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + flat * np.sin(a)[None, :, None] * B[:, None])
    return grid(name, P, m, cu=True, cv=closed, hd=hd, **kw)


def ball(name, at, r, m, n=24, sq=(1, 1, 1), noise=0.0, seed=0, **kw):
    v = np.linspace(0, np.pi, n)
    u = np.linspace(0, 2 * np.pi, n * 2, endpoint=False)
    D = np.stack([np.sin(v)[:, None] * np.cos(u), np.sin(v)[:, None] * np.sin(u), np.repeat(np.cos(v)[:, None], n * 2, 1)], -1)
    rr = r * (1 + noise * fbm3(D, 1.7, seed)[..., None]) if noise else r
    return grid(name, D * rr * np.array(sq) + np.asarray(at), m, cu=True, **kw)


def rock(name, at, r, m, seed, cuts=16, sq=(1, 1, 0.75)):
    """깨진 돌조각: 공을 평면 몇 장으로 깎는다"""
    rng = np.random.default_rng(seed)
    v = np.linspace(0, np.pi, 60)
    u = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    D = np.stack([np.sin(v)[:, None] * np.cos(u), np.sin(v)[:, None] * np.sin(u), np.repeat(np.cos(v)[:, None], 120, 1)], -1)
    s = np.ones(D.shape[:2])
    for _ in range(cuts):
        n = unit(rng.normal(size=3))
        s = np.minimum(s, rng.uniform(0.5, 0.75) / np.maximum(D @ n, 1e-3))
    return grid(name, D * s[..., None] * r * np.array(sq) + np.asarray(at), m, cu=True, smooth=False)


# ── 찍기 ──────────────────────────────────────────


def frame(cam, sc):
    """정물 전체가 칸에 꽉 차게 렌즈·치우침을 맞춘다(땅 제외)"""
    dg = bpy.context.evaluated_depsgraph_get()
    if OPT["frame"]:
        pts = np.asarray(OPT["frame"], np.float64)
    else:
        ps = []
        for o in sc.objects:
            if o.type == "MESH" and o.name != "Ground" and not o.get("noframe"):
                me = o.evaluated_get(dg).to_mesh()
                v = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", v)
                ps.append(v.reshape(-1, 3))
        pts = np.vstack(ps).astype(np.float64)
    mid = (pts.min(0) + pts.max(0)) / 2
    span = np.linalg.norm(pts.max(0) - pts.min(0))
    az, el = math.radians(OPT["az"]), math.radians(OPT["el"])
    d = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    cam.data.sensor_width = 36
    dist = span * OPT["lens"] / 36 * 1.1
    cam.location = Vector(mid + d * dist)
    cam.rotation_euler = Vector(-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    M = np.array(cam.matrix_world.inverted())
    q = pts @ M[:3, :3].T + M[:3, 3]
    x, y = q[:, 0] / -q[:, 2], q[:, 1] / -q[:, 2]
    # 화면 폭 = 36/lens(탄젠트), 세로 = 그 RH/RW
    k = max((x.max() - x.min()), (y.max() - y.min()) * RW / RH) / OPT["fill"]
    cam.data.lens = 36 / k
    cam.data.shift_x = (x.max() + x.min()) / 2 / k
    cam.data.shift_y = (y.max() + y.min()) / 2 / k
    bpy.context.view_layer.update()
    return k, M


def render(out):
    import OpenImageIO as oiio
    sc = bpy.context.scene
    if OPT["ground"]:
        g = mat("Ground", 0.9, 0.9, axis=(0, 1, 0))
        MATS[-1]["ground"] = True
        ob = mesh("Ground", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], g, smooth=False)
        ob.pass_index = 30000
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    k, M = frame(cam, sc)
    az = math.radians(OPT["az"])
    Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    # 왼쪽 위 앞의 주광 + 넓은 창빛(금속 반사띠) + 오른쪽 뒤 약한 테두리빛
    to = Rz @ unit(OPT.get("light", (-0.62, -0.55, 0.85)))
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = OPT["sun"]
    sun.data.angle = math.radians(6)
    sun.rotation_euler = Vector(-to).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector(unit(Rz @ np.array([-0.75, -0.25, 0.6])))
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    e = rmp.color_ramp.elements
    a, s = OPT["amb"], OPT["sky"]
    e[0].position, e[0].color = 0.0, (a * 0.35,) * 3 + (1,)
    e[1].position, e[1].color = 1.0, (a + s,) * 3 + (1,)
    for pos, v in ((0.42, a * 0.5), (0.6, a), (0.82, a + s * 0.9)):
        q = e.new(pos)
        q.color = (v, v, v, 1)
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = -1
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    nt.links.new(dot.outputs["Value"], mp.inputs["Value"])
    nt.links.new(mp.outputs[0], rmp.inputs[0])
    nt.links.new(rmp.outputs[0], bg.inputs[0])

    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for dv in pr.devices:
        dv.use = dv.type != "CPU"
    cy = sc.cycles
    cy.device = "GPU"
    cy.samples = OPT["samples"]
    cy.use_denoising = True
    cy.max_bounces = 4
    cy.filter_width = 1.0
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = RW, RH, 100
    r.film_transparent = True
    vl = sc.view_layers[0]
    vl.use_pass_normal = vl.use_pass_z = vl.use_pass_object_index = vl.use_pass_material_index = True
    vl.aovs.add().name = "hdir"
    sc.view_settings.view_transform = "Standard"
    im = r.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format = "OPEN_EXR_MULTILAYER"
    im.color_depth = "32"
    r.filepath = out[:-4] + ".exr"
    bpy.ops.render.render(write_still=True)

    ch = {}
    inp = oiio.ImageInput.open(r.filepath)
    sub = 0
    while inp.seek_subimage(sub, 0):
        sp = inp.spec()
        px = np.asarray(inp.read_image(sub, 0, 0, sp.nchannels, oiio.FLOAT)).reshape(sp.height, sp.width, sp.nchannels)
        part = sp.get_string_attribute("name", "")
        for i, nm in enumerate(sp.channelnames):
            ch[nm if "." in nm else part + "." + nm] = px[..., i]
        sub += 1
    inp.close()
    os.remove(r.filepath)

    def get(key, sfx):
        for nm, v in ch.items():
            if key in nm and nm.split(".")[-1] == sfx:
                return v
        raise KeyError((key, sfx, sorted(ch)))

    def first(key):
        return next(v for nm, v in ch.items() if key in nm)

    rgb = np.stack([get("Combined", c) for c in "RGB"], -1)
    alpha = get("Combined", "A")
    ob = np.rint(first("Object Index" if any("Object Index" in n for n in ch) else "IndexOB")).astype(np.int32)
    ma = np.rint(first("Material Index" if any("Material Index" in n for n in ch) else "IndexMA")).astype(np.int32)
    z = first("Depth")
    N = np.stack([get("Normal", c) for c in "XYZ"], -1)
    H = np.stack([get("hdir", c) for c in "RGB"], -1) * 2 - 1
    R = M[:3, :3]
    Nc = N @ R.T           # 카메라 기준 법선
    Hc = unit(H) @ R.T
    xs = ((np.arange(RW) + 0.5) / RW - 0.5 + cam.data.shift_x) * k
    ys = ((0.5 - (np.arange(RH) + 0.5) / RH) * RH / RW + cam.data.shift_y) * k
    X, Y = np.meshgrid(xs, ys)

    def proj(t):
        return np.stack([t[..., 0] + X * t[..., 2], -(t[..., 1] + Y * t[..., 2])], -1)

    Bc = np.cross(Nc, Hc)
    return dict(lum=rgb.mean(-1), alpha=alpha, ob=ob, ma=ma, z=z, N=Nc, d1=proj(Hc),
                d2=proj(0.45 * Hc + 0.9 * Bc), d3=proj(0.6 * Hc - 0.8 * Bc))


def main():
    sid, out = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.modules["lib"] = sys.modules["__main__"]   # 장면 파일의 import lib 이 이 파일을 다시 읽지 않게
    f = importlib.import_module(sid).build() or render(out)
    f = {k: (v.astype(np.float32 if k in ("z", "lum") else np.float16) if v.dtype.kind == "f" else v) for k, v in f.items()}
    np.savez(out, meta=json.dumps(dict(mats=MATS, opt={k: v for k, v in OPT.items() if k != "frame"})), **f)
    print("찍음", sid)


if __name__ == "__main__":
    main()
