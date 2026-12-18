# -*- coding: utf-8 -*-
"""
hq_Violin — 음악가 바이올린 + 활 고급판(2026-12-16, 아트). 치수·쥐는 점은 옛 블렌더판(build_weapons.violin)과 WeaponDefinitions.Violin 그대로
  — 사용자가 이 모델에 맞춰 모션을 손으로 짰다(활털이 줄에 닿음 · 바닥이 목에 · 왼손이 목을 쥠).
  Main(오른손) = 활: 원점 = 프로그 앞 엄지 자리. 막대 y -0.29~2.6(가운데가 활털 쪽 -Z 로 0.035 휨, 프로그 쪽 8각 → 둥글게, 반지름 0.031→0.021),
     머리 y 2.47~2.81(앞면 상아 판), 활털 z -0.16 · y 0.03~2.6, 프로그 y -0.275~0.045(눈·슬라이드·은 페룰·뒤꿈치), 감은 은실 y 0.075~0.29, 끝 단추 y -0.43.
  Off(왼손) = 바이올린: 원점 = 왼손이 쥐는 목(뒤 z ≈ 0). 몸통 y -0.21~-1.558(폭 위 0.636 · 허리 0.41 · 아래 0.772, 모서리 넷),
     윗판 -Z 가장자리 -0.085 → 가운데 -0.125(볼록), 뒤판 +0.08 → +0.115. 줄받침 y -0.91(꼭대기 z -0.222), 지판 y 0.27~-0.68(z -0.128~-0.172),
     줄감개 y 0.31·0.36·0.41·0.46(머리 x ±0.17), 스크롤 꼭대기 y ≈ 0.64, 줄걸이판 y -1.16~-1.48, 턱받침 +X(x -0.02~0.29), 끝 단추 y -1.605.
묶음(바이올린만의 이름): ViolinBow(페르남부코 막대) · ViolinEbony(흑단 — 지판·줄감개·줄걸이판·턱받침·프로그·f 구멍·퍼플링·엄지 가죽)
  · ViolinSilver(은 — 페룰·감은 실·뒤꿈치·미세 조율기·턱받침 고정쇠) · ViolinHair(활털) · ViolinPearl(자개·상아 — 프로그 눈·슬라이드·머리 판)
  · ViolinTop(가문비 윗판) · ViolinMaple(불꽃 단풍 — 뒤판·옆판·목·줄감개 통·스크롤) · ViolinBridge(줄받침·줄걸이판 턱) · ViolinString(줄)
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from wlib import rrect, smooth_outline

TAU = 2 * math.pi
V = Vector


# ═════════════════════════════ 재질 ═════════════════════════════

def texmat(H, name, alb, height, bump, rough, tile, coat=0.0, metal=0.0):
    """numpy 텍스처(알베도·높이·거칠기)로 이 무기만의 재질 — 니스 칠한 나무는 coat(겉 광택 층)."""
    O = H.O
    if name in O.MATERIALS:
        return name
    O.tex_set(name, alb, height, bump, rough, metal)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]

    def img(suf):
        t = nodes.new("ShaderNodeTexImage")
        t.image = O.IMAGES[name + suf]
        return t
    links.new(img("_ALB").outputs["Color"], b.inputs["Base Color"])
    links.new(img("_RGH").outputs["Color"], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal
    nm = nodes.new("ShaderNodeNormalMap")
    links.new(img("_NOR").outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.1
    O.MATERIALS[name] = m
    O.MATS[name] = (name, tile)
    print("    skin %-14s 평균 RGB %s" % (name, tuple(int(c) for c in (alb.reshape(-1, 3).mean(0) * 255))))
    return name


def materials(H):
    O, n = H.O, 512
    y, x = np.mgrid[0:n, 0:n] / n
    one = np.ones((n, n))
    # 가문비 윗판: 길이(v) 따라 곧은 나이테 — 호박빛 니스
    phase = x * 46 + 0.5 * O.band_noise(n, 2, 1.5, 301) + 0.12 * O.band_noise(n, 10, 5, 303, ay=6.0)
    lines = (0.5 + 0.5 * np.sin(TAU * phase)) ** 4
    fine = O.band_noise(n, 140, 50, 302, ay=10.0)
    alb = O.mix(O.C(212, 128, 52), O.C(140, 66, 24), np.clip(lines * 0.7 + 0.05 * fine + 0.06, 0, 1))
    texmat(H, "ViolinTop", alb, -lines * 0.3 + fine * 0.03, 1.2, 0.32 * one, 0.5, coat=0.6)
    # 불꽃 단풍(뒤판·옆판·목·스크롤): 가로로 비스듬히 번지는 불꽃 + 가는 결 — 붉은 갈색 니스
    warp = O.band_noise(n, 3, 2, 311)
    tri = 2 * np.abs(x - np.round(x))                     # 0 에서 거울 대칭(두 쪽 맞붙인 뒤판 — 불꽃이 V 로 만난다)
    flame = 0.5 + 0.5 * np.sin(TAU * (y * 24 + tri * 2.0) + warp * 0.8)
    fine = O.band_noise(n, 120, 40, 312, ay=12.0)
    alb = O.mix(O.C(104, 42, 16), O.C(162, 78, 32), np.clip(flame * 0.5 + 0.08 * fine + 0.22, 0, 1))
    texmat(H, "ViolinMaple", alb, fine * 0.03, 1.0, 0.3 * one, 0.6, coat=0.6)
    # 페르남부코 활대: 짙은 붉은 갈색 가는 결
    g = O.band_noise(n, 90, 30, 321, ay=10.0)
    alb = np.repeat(np.repeat(O.C(134, 58, 31)[None, None, :], n, 0), n, 1) * (0.86 + 0.12 * np.clip(g, -1.5, 1.5) / 1.5)[:, :, None]
    texmat(H, "ViolinBow", alb, g * 0.04, 1.0, 0.28 * one, 0.4, coat=0.4)
    # 활털: 길이 따라 가는 털 결
    s = O.band_noise(n, 160, 60, 331, ay=20.0)
    alb = np.repeat(np.repeat(O.C(238, 232, 216)[None, None, :], n, 0), n, 1) * (0.93 + 0.06 * np.clip(s, -1.5, 1.5) / 1.5)[:, :, None]
    texmat(H, "ViolinHair", alb, s * 0.2, 1.5, 0.55 * one, 0.2)
    H.flat("ViolinEbony", (30, 25, 23), 0.22)
    H.flat("ViolinSilver", (214, 216, 222), 0.2, 1.0)
    H.flat("ViolinPearl", (240, 236, 226), 0.12)
    H.flat("ViolinBridge", (228, 202, 152), 0.5)
    H.flat("ViolinString", (226, 218, 200), 0.25, 1.0)


# ═════════════════════════════ 모양 도구 ═════════════════════════════

def off2(P, d):
    """닫힌 2D 고리를 안쪽으로 d 만큼 줄인 고리(돌림 방향은 넓이 부호로 맞춘다)."""
    n = len(P)
    area = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n))
    s = 1 if area < 0 else -1
    out = []
    for i in range(n):
        t = (P[(i + 1) % n] - P[i - 1]).normalized()
        out.append(P[i] + V((t.y, -t.x)) * d * s)
    return out


def slab_obj(H, name, prof, axis, half, base=(0, 0, 0), bevel=0.0):
    """닫힌 윤곽(prof)을 axis 방향으로 ±half 두께로 민 판(모서리 bevel 만큼 깎음, 앞뒤는 n각 면).
    axis "X" → prof 는 (y, z) · "Y" → (x, z) · "Z" → (x, y). half 는 수 또는 f(윤곽 점) — 두께가 점마다 다른 판(줄받침)."""
    P = [V(p) for p in prof]
    In = off2(P, bevel) if bevel else P
    hs = [half(p) if callable(half) else half for p in P]

    def W(a, b, t):
        x, y, z = {"X": (t, a, b), "Y": (a, t, b), "Z": (a, b, t)}[axis]
        return H.R(base[0] + x, base[1] + y, base[2] + z)
    layers = [[W(q.x, q.y, -h) for q, h in zip(In, hs)]]
    if bevel:
        layers.append([W(p.x, p.y, -(h - bevel)) for p, h in zip(P, hs)])
        layers.append([W(p.x, p.y, h - bevel) for p, h in zip(P, hs)])
    layers.append([W(q.x, q.y, h) for q, h in zip(In, hs)])
    bm = bmesh.new()
    vv = [[bm.verts.new(p) for p in L] for L in layers]
    n = len(P)
    for a, b in zip(vv, vv[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(vv[0][::-1])
    bm.faces.new(vv[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    H.O.scol().objects.link(ob)
    return ob


def slab(H, name, mat, prof, axis, half, base=(0, 0, 0), bevel=0.0, sub=0, cuts=()):
    """slab_obj + 구멍(cuts = [(윤곽, 반두께, 기준점)] — 같은 축으로 뚫는다)."""
    ob = slab_obj(H, name, prof, axis, half, base, bevel)
    tmp = []
    for i, (cp, ch, cb) in enumerate(cuts):
        c = slab_obj(H, "%sCut%d" % (name, i), cp, axis, ch, cb)
        m = ob.modifiers.new("cut%d" % i, "BOOLEAN")
        m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"
        tmp.append(c)
    H.O.finish(ob, H.HOST, mat, sub)
    for c in tmp:
        bpy.data.objects.remove(c, do_unlink=True)
    return ob


def rbox(H, name, mat, c, size, r=0.004, axis="X"):
    """모서리 둥근 상자(가운데 c, 크기 size, 둥글기 r) — axis 방향으로 민 판."""
    a, b, t = {"X": (1, 2, 0), "Y": (0, 2, 1), "Z": (0, 1, 2)}[axis]
    return slab(H, name, mat, rrect(size[a] / 2, size[b] / 2, r, 2), axis, size[t] / 2, c, bevel=min(r, size[t] / 4))


def band(H, name, mat, y, r, h, base=(0, 0, 0), axis=(0, 1, 0), seg=16):
    """얇은 띠 고리(H.ring 은 높이 0.03 아래에서 꼬인다)."""
    return H.lathe(name, mat, [(r - 0.003, y - h / 2), (r, y - h / 4), (r, y + h / 4), (r - 0.003, y + h / 2)], seg, 0, base, axis)


def surface(ob):
    """판 오브젝트 위 점 찾기: at(x, y, side) → (무기 공간 점, 바깥 법선). side -1 = 앞(-Z)에서, +1 = 뒤(+Z)에서 쏜다."""
    me = ob.data
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def at(x, y, side=-1):
        d = V((0, -side, 0))                              # 블렌더 y = 로블록스 z
        loc, nrm, _, _ = tree.ray_cast(V((-x, side * 1.0, y)), d)
        if nrm.dot(d) > 0:
            nrm = -nrm
        return V((-loc.x, loc.z, loc.y)), V((-nrm.x, nrm.z, nrm.y))
    return at


def P3(v):
    return v.x, v.y, v.z


# ═════════════════════════════ 활 (Main, 오른손) ═════════════════════════════

STICK_Y0, STICK_Y1 = -0.29, 2.6


def camber(y):
    """활대 휨: 감은 실 위(0.3)부터 머리(2.6)까지 활털 쪽(-Z)으로 가운데 0.035."""
    return -0.035 * math.sin(math.pi * min(1.0, max(0.0, (y - 0.3) / 2.3)))


def stick_r(y):
    return 0.031 - 0.010 * H_.O.smooth(0.3, 2.6, y) ** 0.85


def octa(th, m):
    """8각(모서리가 ±22.5° 에 오게) ↔ 원 섞기, m = 8각 몫."""
    k = math.cos(math.pi / 8) / math.cos((th + math.pi / 8) % (math.pi / 4) - math.pi / 8)
    return 1 - m + m * k


def bow(H):
    R = H.R
    # ── 활대: 프로그 쪽 8각 → 둥근 막대, 끝으로 가늘어짐 ──
    st, N, SEG = [], 54, 32
    for i in range(N + 1):
        y = STICK_Y0 + (STICK_Y1 - STICK_Y0) * i / N
        z = camber(y)
        dz = (camber(y + 0.01) - camber(y - 0.01)) / 0.02
        tl = math.hypot(1.0, dz)
        m = 1.0 - H.O.smooth(0.85, 1.35, y)
        r = stick_r(y)
        sec = [(r * octa(TAU * k / SEG, m) * math.cos(TAU * k / SEG), r * octa(TAU * k / SEG, m) * math.sin(TAU * k / SEG)) for k in range(SEG)]
        st.append((R(0, y, z), (1, 0, 0), (0, -dz / tl, 1 / tl), sec))
    H.sweep("Stick", "ViolinBow", st, 0)

    # ── 머리: 백조 목처럼 솟은 머리(옆에서 본 윤곽을 X 로 민 판) + 앞면 상아 판 ──
    head = [(2.48, 0.0), (2.52, 0.019), (2.58, 0.024), (2.65, 0.03), (2.72, 0.027), (2.77, 0.01), (2.798, -0.016), (2.806, -0.045),
            (2.79, -0.1), (2.772, -0.15), (2.762, -0.176), (2.73, -0.183), (2.66, -0.182), (2.636, -0.17), (2.622, -0.14), (2.607, -0.1),
            (2.588, -0.062), (2.562, -0.034), (2.525, -0.021)]
    slab(H, "Head", "ViolinBow", smooth_outline(head, 3), "X", 0.0215, bevel=0.006)
    face = smooth_outline([(2.776, 0.004), (2.798, -0.016), (2.806, -0.045), (2.79, -0.1), (2.772, -0.15), (2.762, -0.176), (2.748, -0.186)], 3, closed=False)
    cen = V((2.7, -0.09))
    st = []
    for i, (fy, fz) in enumerate(face):
        a, b = V(face[max(i - 1, 0)]), V(face[min(i + 1, len(face) - 1)])
        t = (b - a).normalized()
        nrm = V((t.y, -t.x))
        if nrm.dot(V((fy, fz)) - cen) < 0:
            nrm = -nrm
        p = V((fy, fz)) + nrm * 0.004
        st.append((R(0, p.x, p.y), (1, 0, 0), (0, nrm.x, nrm.y), [(0.0225, 0.007), (-0.0225, 0.007), (-0.0225, -0.003), (0.0225, -0.003)]))
    H.sweep("TipPlate", "ViolinPearl", st, 0)

    # ── 활털: 프로그 페룰에서 머리 밑까지 팽팽한 납작 띠(z -0.16) ──
    sec = lambda w: [(w, 0.0), (w * 0.9, 0.0055), (-w * 0.9, 0.0055), (-w, 0.0), (-w * 0.9, -0.0055), (w * 0.9, -0.0055)]
    H.sweep("Hair", "ViolinHair", [(R(0, y, -0.16), (1, 0, 0), (0, 0, -1), sec(w)) for y, w in ((0.03, 0.024), (0.12, 0.028), (2.56, 0.028), (2.63, 0.019), (2.7, 0.016))], 0)

    # ── 프로그(흑단): 옆에서 본 윤곽 + 자개 눈(은 테) · 자개 슬라이드 · 은 페룰 · 은 뒤꿈치 ──
    frog = [(-0.25, -0.031), (-0.06, -0.031), (-0.04, -0.034), (-0.022, -0.05), (-0.007, -0.074), (0.012, -0.093), (0.032, -0.102), (0.042, -0.132), (0.044, -0.165),
            (0.038, -0.176), (-0.2, -0.176), (-0.242, -0.172), (-0.264, -0.155), (-0.274, -0.12), (-0.273, -0.07), (-0.265, -0.042)]
    slab(H, "Frog", "ViolinEbony", smooth_outline(frog, 2), "X", 0.043, bevel=0.006)
    for sx in (1, -1):
        H.lathe("FrogEye", "ViolinPearl", [(0.0, -0.003), (0.016, -0.003), (0.016, 0.002), (0.011, 0.0045), (0.0, 0.005)], 16, 0,
                base=(sx * 0.042, -0.108, -0.106), axis=(sx, 0, 0))
        H.lathe("FrogEyeRing", "ViolinSilver", [(0.0158, -0.003), (0.0215, -0.003), (0.0222, 0.0025), (0.0165, 0.004)], 16, 0,
                base=(sx * 0.042, -0.108, -0.106), axis=(sx, 0, 0))
    rbox(H, "Slide", "ViolinPearl", (0, -0.1, -0.1785), (0.066, 0.2, 0.007), 0.003, "Z")
    # 페룰: 프로그 앞 아래를 U 로 감싸는 은 띠
    U = [(-0.0455, -0.095), (-0.0455, -0.15), (-0.041, -0.173), (-0.026, -0.1805), (0.0, -0.182), (0.026, -0.1805), (0.041, -0.173), (0.0455, -0.15), (0.0455, -0.095)]
    st = []
    for i, (ux, uz) in enumerate(U):
        a, b = V(U[max(i - 1, 0)]), V(U[min(i + 1, len(U) - 1)])
        t = (b - a).normalized()
        nrm = V((t.y, -t.x))
        if nrm.dot(V((ux, uz + 0.12))) < 0:
            nrm = -nrm
        st.append((R(ux, 0.028, uz), (0, 1, 0), (nrm.x, 0, nrm.y), [(0.017, 0.0022), (-0.017, 0.0022), (-0.017, -0.0018), (0.017, -0.0018)]))
    H.sweep("Ferrule", "ViolinSilver", st, 0)
    # 뒤꿈치: 프로그 뒤 둥근 끝을 덮는 은 판
    hp = smooth_outline([(-0.19, -0.1775), (-0.242, -0.1735), (-0.265, -0.156), (-0.2755, -0.12), (-0.2745, -0.074)], 2, closed=False)
    st = []
    for i, (hy, hz) in enumerate(hp):
        a, b = V(hp[max(i - 1, 0)]), V(hp[min(i + 1, len(hp) - 1)])
        t = (b - a).normalized()
        nrm = V((t.y, -t.x))
        if nrm.dot(V((hy + 0.15, hz + 0.1))) < 0:
            nrm = -nrm
        st.append((R(0, hy, hz), (1, 0, 0), (0, nrm.x, nrm.y), [(0.0445, 0.0022), (-0.0445, 0.0022), (-0.0445, -0.002), (0.0445, -0.002)]))
    H.sweep("Heel", "ViolinSilver", st, 0)

    # ── 엄지 가죽(검은 도마뱀 가죽) + 감은 은실 ──
    H.wrap("ThumbLeather", "ViolinEbony", -0.02, 0.075, 0.0345, bump=0.0018, pitch=0.012, seg=20)
    H.wrap("Winding", "ViolinSilver", 0.075, 0.29, 0.0335, bump=0.0016, pitch=0.0075, seg=20)
    band(H, "WindRing", "ViolinSilver", 0.29, 0.036, 0.008, seg=20)

    # ── 끝 단추: 은 고리 · 흑단 · 은 고리 · 자개 눈 ──
    H.lathe("ButtonCollar", "ViolinSilver", [(0.0, -0.288), (0.033, -0.288), (0.035, -0.283), (0.035, -0.272), (0.031, -0.268), (0.0, -0.268)], 20, 1)
    H.lathe("Button", "ViolinEbony", [(0.0, -0.405), (0.031, -0.405), (0.034, -0.398), (0.034, -0.302), (0.031, -0.292), (0.0, -0.292)], 16, 0)
    H.lathe("ButtonRing", "ViolinSilver", [(0.0, -0.358), (0.0345, -0.358), (0.0355, -0.354), (0.0355, -0.343), (0.0345, -0.339), (0.0, -0.339)], 20, 1)
    H.lathe("ButtonCap", "ViolinSilver", [(0.0, -0.424), (0.022, -0.423), (0.031, -0.417), (0.034, -0.41), (0.034, -0.402), (0.0, -0.402)], 20, 1)
    H.lathe("ButtonEye", "ViolinPearl", [(0.0, -0.4265), (0.011, -0.4255), (0.013, -0.422), (0.0, -0.421)], 12, 0)


# ═════════════════════════════ 바이올린 (Off, 왼손) ═════════════════════════════

# 몸통 윤곽 오른쪽 반(x ≥ 0): 위 울림통 → 위 모서리 → 허리(C) → 아래 모서리 → 아래 울림통. 모서리 뾰족함은 조각마다 따로 매끈하게 해서 남긴다.
UPPER = [(0.0, -0.21), (0.12, -0.222), (0.22, -0.265), (0.29, -0.345), (0.318, -0.445), (0.312, -0.55), (0.294, -0.615), (0.282, -0.652), (0.286, -0.674)]
CBOUT = [(0.286, -0.674), (0.258, -0.676), (0.228, -0.69), (0.21, -0.725), (0.203, -0.79), (0.207, -0.855), (0.222, -0.898), (0.25, -0.918), (0.284, -0.921)]
LOWER = [(0.284, -0.921), (0.284, -0.94), (0.30, -0.965), (0.34, -1.005), (0.368, -1.06), (0.386, -1.135), (0.386, -1.255), (0.356, -1.37),
         (0.29, -1.462), (0.19, -1.526), (0.08, -1.552), (0.0, -1.558)]
C0 = V((0.0, -0.88))
BRIDGE_Y = -0.91


def outline():
    half = []
    for seg in (UPPER, CBOUT, LOWER):
        pts = smooth_outline(seg, 2, closed=False)
        half += pts if not half else pts[1:]
    full = half + [(-x, y) for x, y in reversed(half[1:-1])]
    return [V(p) for p in full]


def relaxed(P, it=40):
    n = len(P)
    for _ in range(it):
        P = [(P[i - 1] + P[i] * 2 + P[(i + 1) % n]) / 4 for i in range(n)]
    return P


def arch(k):
    """볼록 판 높이 몫(가운데 1 → 가장자리 0) — 넓은 고원 + 가장자리로 내려가는 곡선."""
    return math.cos(math.pi / 2 * min(1.0, k) ** 1.6)


def facing(rows, out):
    """줄들의 면이 out(블렌더 방향) 쪽을 보게 돌림 방향을 맞춘다(한 겹 면 — 로블록스는 뒷면을 안 그린다)."""
    a, b, c = rows[0][0], rows[0][1], rows[1][0]
    return rows if (b - a).cross(c - a).dot(out) > 0 else [r[::-1] for r in rows]


def plates(H, ol):
    R = H.R
    sm = relaxed(ol)

    def ring(k):
        b = H.O.smooth(0.55, 0.97, k)
        return [C0 + (s.lerp(o, b) - C0) * k for o, s in zip(ol, sm)]
    ks = [1.0, 0.975, 0.93, 0.86, 0.76, 0.62, 0.45, 0.27, 0.1]
    # 판 = 닫힌 껍질(안쪽 면 가운데 → 가장자리 → 바깥 면 → 가운데). 두께 0.014 는 Z 로(솔리디파이는 뾰족한 모서리에서 튄다)
    def plate(name, mat, zout, sgn):
        rows = [[R(p.x, p.y, zout(k) - sgn * 0.014) for p in ring(k)] for k in reversed(ks)] + [[R(p.x, p.y, zout(k)) for p in ring(k)] for k in ks]
        return H.mesh(name, mat, rows, True, R(C0.x, C0.y, zout(0) - sgn * 0.014), R(C0.x, C0.y, zout(0)), 0)
    top = plate("Top", "ViolinTop", lambda k: -(0.085 + 0.04 * arch(k)), -1)        # 윗판(가문비): 바깥면 -(0.085 + 0.04·arch)
    back = plate("Back", "ViolinMaple", lambda k: 0.08 + 0.035 * arch(k), 1)        # 뒤판(불꽃 단풍): 바깥면 0.08 + 0.035·arch
    # 옆판: 판 가장자리보다 0.009 안쪽(판이 살짝 덮는다)
    rib = off2(ol, 0.009)
    rows = [[R(p.x, p.y, z) for p in rib] for z in (-0.077, -0.03, 0.03, 0.073)]
    H.mesh("Ribs", "ViolinMaple", facing(rows, rows[0][0] - R(C0.x, C0.y, -0.077)), True, None, None, 0, 0.0, fix_normals=False)
    # 퍼플링: 가장자리 안쪽 0.011~0.016 의 검은 줄(윗판·뒤판)
    ta, ba = surface(top), surface(back)
    for nm, at, side in (("PurflingTop", ta, -1), ("PurflingBack", ba, 1)):
        rows, nz = [], None
        for d in (0.011, 0.016):
            row = []
            for p in off2(ol, d):
                q, n = at(p.x, p.y, side)
                row.append(R(*P3(q + n * 0.0012)))
                nz = n
            rows.append(row)
        H.mesh(nm, "ViolinEbony", facing(rows, R(*P3(nz)) - R(0, 0, 0)), True, None, None, 0, 0.0, fix_normals=False)
    return ta


def fholes(H, at):
    """f 구멍: 위 눈(안쪽) → S 자 줄기 → 아래 눈(바깥), 줄기 가운데 홈(줄받침 자리), 위 날개는 바깥·아래 날개는 안쪽으로."""
    R = H.R
    FP = [(0.082, -0.738), (0.09, -0.758), (0.103, -0.80), (0.118, -0.855), (0.133, -0.91), (0.147, -0.958), (0.155, -0.985)]
    path = smooth_outline(FP, 8, closed=False)
    n = len(path)
    for sx in (1, -1):
        pts = [at(sx * x, y) for x, y in path]
        st = []
        for i, (q, nrm) in enumerate(pts):
            t = i / (n - 1)
            tan = (pts[min(i + 1, n - 1)][0] - pts[max(i - 1, 0)][0]).normalized()
            lat = tan.cross(nrm).normalized()
            if lat.x * sx < 0:
                lat = -lat
            base = 0.0032 + 0.0058 * math.sin(math.pi * t) ** 0.6
            wo = base + (0.011 * (t - 0.14) / 0.16 if 0.14 < t < 0.30 else 0.0)
            wi = base + (0.011 * (0.86 - t) / 0.16 if 0.70 < t < 0.86 else 0.0)
            nick = 0.005 * max(0.0, 1 - abs(t - 0.5) / 0.035)
            wo, wi = wo + nick, wi + nick
            st.append((R(*P3(q)), P3(lat), P3(nrm), [(wo, 0.0026), (-wi, 0.0026), (-wi, -0.0015), (wo, -0.0015)]))
        H.sweep("FHole", "ViolinEbony", st, 0)
        for (q, nrm), r in ((pts[0], 0.0125), (pts[-1], 0.016)):
            H.lathe("FEye", "ViolinEbony", [(0.0, -0.0015), (r, -0.0015), (r, 0.0026), (0.0, 0.0026)], 16, 0, base=P3(q), axis=P3(nrm))


def bridge(H, at):
    """줄받침: 두 발(윗판 곡면 위) · 귀 · 허리 홈 · 하트 구멍 · 콩팥 구멍 둘 — 발 쪽 두께 0.025 → 꼭대기 0.011."""
    z0 = at(0.06, BRIDGE_Y)[0].z
    Hb = z0 + 0.222
    BR = [(0.0, 1.0), (0.03, 0.985), (0.055, 0.945), (0.068, 0.895), (0.068, 0.84), (0.06, 0.8), (0.05, 0.76), (0.046, 0.69), (0.05, 0.6),
          (0.058, 0.5), (0.068, 0.36), (0.075, 0.2), (0.079, 0.08), (0.08, 0.0), (0.046, 0.0), (0.04, 0.06), (0.026, 0.13), (0.0, 0.16)]
    half = BR + [(-x, h) for x, h in reversed(BR[1:-1])]
    prof = [(x, z0 - h * Hb) for x, h in smooth_outline(half, 2)]
    heart = []
    for k in range(28):
        t = TAU * k / 28
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        heart.append((hx * 0.00105, z0 - 0.47 * Hb - (hy + 2.5) * 0.00105))
    cuts = [(heart, 0.05, (0, BRIDGE_Y, 0))]
    for sx in (1, -1):
        a = math.radians(-24 * sx)
        kid = [(sx * 0.03 + 0.0135 * math.cos(u) * math.cos(a) - 0.0062 * math.sin(u) * math.sin(a),
                z0 - 0.77 * Hb + 0.0135 * math.cos(u) * math.sin(a) + 0.0062 * math.sin(u) * math.cos(a)) for u in [TAU * k / 18 for k in range(18)]]
        cuts.append((kid, 0.05, (0, BRIDGE_Y, 0)))
    slab(H, "Bridge", "ViolinBridge", prof, "Y", lambda p: 0.0125 - 0.007 * (z0 - p.y) / Hb, (0, BRIDGE_Y, 0), bevel=0.0018, cuts=cuts)


def neck(H):
    R = H.R
    # 목(단풍): 위는 평평(지판 밑 z -0.128), 뒤는 둥근 D — 원점에서 뒤가 z ≈ 0(왼손이 쥐는 자리), 몸통 쪽은 뒤판 단추까지 내려오는 굽(heel)
    ZT = -0.128
    st = []
    for y, hw, zb in ((-0.25, 0.056, 0.085), (-0.214, 0.056, 0.083), (-0.196, 0.055, 0.064), (-0.176, 0.054, 0.038), (-0.15, 0.053, 0.019),
                      (-0.11, 0.052, 0.007), (-0.05, 0.051, 0.0), (0.0, 0.050, -0.002), (0.1, 0.049, -0.004), (0.2, 0.048, -0.006), (0.272, 0.047, -0.008)):
        d = zb - ZT
        sec = [(hw * math.cos(a), d * math.sin(a)) for a in [math.pi * j / 10 for j in range(11)]] + [(-hw * 0.5, 0.0), (0.0, 0.0), (hw * 0.5, 0.0)]
        st.append((R(0, y, ZT), (1, 0, 0), (0, 0, 1), sec))
    H.sweep("Neck", "ViolinMaple", st, 1)
    # 뒤판 단추(목 굽이 앉는 반달)
    H.lathe("BackButton", "ViolinMaple", [(0.0, 0.0), (0.046, 0.0), (0.046, 0.011), (0.04, 0.016), (0.0, 0.016)], 20, 1, base=(0, -0.205, 0.066), axis=(0, 0, 1))
    # 지판(흑단): 줄머리 0.27 → -0.68, 넓어지며 위가 둥글다
    st = []
    for y in (0.27, 0.0, -0.3, -0.6, -0.68):
        hw = 0.045 + 0.021 * (0.27 - y) / 0.95
        st.append((R(0, y, ZT), (1, 0, 0), (0, 0, -1), [(hw, 0.0), (hw, 0.034), (hw * 0.7, 0.041), (0.0, 0.044), (-hw * 0.7, 0.041), (-hw, 0.034), (-hw, 0.0), (0.0, 0.0)]))
    H.sweep("Fingerboard", "ViolinEbony", st, 0)
    # 줄머리(흑단)
    rbox(H, "Nut", "ViolinEbony", (0, 0.277, -0.153), (0.094, 0.016, 0.05), 0.005, "X")


def pegbox(H):
    """줄감개 통(앞이 트인 U) + 스크롤(가운데로 좁아지며 2.35 바퀴, 첫 바퀴 등에 홈) + 줄감개 넷."""
    R = H.R
    st = []
    for y, w, zf, zb in ((0.255, 0.047, -0.15, -0.008), (0.3, 0.0465, -0.148, -0.009), (0.38, 0.045, -0.143, -0.011), (0.45, 0.043, -0.137, -0.012), (0.5, 0.041, -0.128, -0.013),
                          (0.525, 0.0402, -0.112, -0.014), (0.545, 0.0394, -0.08, -0.016), (0.557, 0.0386, -0.046, -0.02)):
        t = 0.01
        sec = [(w, zb - 0.012), (w, zf + 0.003), (w - 0.004, zf), (w - t, zf), (w - t, zb - t), (-(w - t), zb - t), (-(w - t), zf),
               (-(w - 0.004), zf), (-w, zf + 0.003), (-w, zb - 0.012), (-w * 0.75, zb), (w * 0.75, zb)]
        st.append((R(0, y, 0), (1, 0, 0), (0, 0, 1), sec))
    H.sweep("Pegbox", "ViolinMaple", st, 0, cap=False)
    # 스크롤
    yc, zc, r0, q, ph0, turns = 0.572, -0.068, 0.08, 0.5, math.pi / 2 + 0.55, 2.4
    N = int(turns * 26)
    st = []
    for i in range(N + 1):
        t = i / N
        ph = ph0 - t * turns * TAU
        rr = r0 * q ** (t * turns)
        ri = rr * q
        wx = 0.022 + 0.0205 * (rr / r0) ** 0.9
        g = 0.0065 * max(0.0, 1 - t * turns / 1.1)
        sec = [(wx, rr - 0.004), (0.8 * wx, rr), (0.42 * wx, rr - g), (0.0, rr - g * 1.1), (-0.42 * wx, rr - g), (-0.8 * wx, rr),
               (-wx, rr - 0.004), (-wx, ri + 0.002), (-0.85 * wx, ri), (0.85 * wx, ri), (wx, ri + 0.002)]
        st.append((R(0, yc, zc), (1, 0, 0), (0, math.cos(ph), math.sin(ph)), sec))
    H.sweep("Scroll", "ViolinMaple", st, 1)
    H.lathe("ScrollEye", "ViolinMaple", [(0.0, -0.031), (0.008, -0.031), (0.012, -0.028), (0.0135, 0.0), (0.012, 0.028), (0.008, 0.031), (0.0, 0.031)], 14, 1,
            base=(0, yc, zc), axis=(1, 0, 0))
    # 줄감개: 머리는 납작한 노(옆으로 넓게), 은 고리, 끝 은 점. (y, 머리 쪽, 노 기울기)
    ZP = -0.075
    pegs = {}
    for name, y0, s, tilt in (("D", 0.31, 1, 0.35), ("A", 0.36, -1, -0.2), ("G", 0.41, 1, 0.1), ("E", 0.46, -1, 0.4)):
        pegs[name] = y0
        H.lathe("PegShaft", "ViolinEbony", [(0.0, -0.056), (0.0065, -0.056), (0.0075, -0.05), (0.0095, 0.0), (0.011, 0.05), (0.012, 0.064), (0.0, 0.064)],
                10, 0, base=(0, y0, ZP), axis=(s, 0, 0))
        H.lathe("PegCollar", "ViolinSilver", [(0.0, 0.058), (0.0165, 0.058), (0.0175, 0.062), (0.0165, 0.066), (0.0, 0.066)], 14, 1, base=(0, y0, ZP), axis=(s, 0, 0))
        bd, td = (0, math.cos(tilt), math.sin(tilt)), (0, -math.sin(tilt), math.cos(tilt))
        st = []
        for x, a, b in ((0.064, 0.012, 0.012), (0.07, 0.016, 0.014), (0.078, 0.012, 0.0105), (0.09, 0.025, 0.0105), (0.11, 0.039, 0.0105),
                        (0.135, 0.046, 0.011), (0.155, 0.041, 0.0105), (0.166, 0.027, 0.0095), (0.172, 0.011, 0.007)):
            st.append((R(s * x, y0, ZP), bd, td, [(a * math.cos(TAU * k / 14), b * math.sin(TAU * k / 14)) for k in range(14)]))
        H.sweep("PegHead", "ViolinEbony", st, 1)
        H.lathe("PegPip", "ViolinSilver", [(0.0, 0.0), (0.0055, 0.0), (0.005, 0.0025), (0.0, 0.0035)], 10, 0, base=(s * 0.1725, y0, ZP), axis=(s, 0, 0))
    return pegs, ZP


def strings(H, pegs, zp):
    """줄 넷(G 가 +X): 줄걸이판 → 줄받침 꼭대기 → 줄머리 → 줄감개(감긴 고리)."""
    R = H.R
    for name, f, r in (("G", 1.0, 0.0062), ("D", 1 / 3, 0.0056), ("A", -1 / 3, 0.005), ("E", -1.0, 0.0042)):
        pts = [R(f * 0.028, -1.178, -0.17), R(f * 0.05, BRIDGE_Y, -0.2245 + abs(f) * 0.012), R(f * 0.03, 0.277, -0.1815),
               R(f * 0.026, 0.292, -0.168), R(f * 0.022, pegs[name], zp - 0.012)]
        H.tube("String" + name, "ViolinString", pts, r, 6, 0)
        H.lathe("Coil" + name, "ViolinString", [(0.0115, -0.008), (0.0165, -0.007), (0.0168, 0.0), (0.0165, 0.007), (0.0115, 0.008)], 12, 0,
                base=(f * 0.022, pegs[name], zp), axis=(1, 0, 0))


def tailpiece(H, at):
    R = H.R
    # 줄걸이판(흑단): 위(줄 쪽) 넓고 아래로 좁아지며 기울어 안장 쪽으로 내려간다, 가운데가 도톰
    st = []
    for y, w, th in ((-1.158, 0.046, 0.014), (-1.166, 0.062, 0.022), (-1.19, 0.066, 0.024), (-1.26, 0.064, 0.024), (-1.36, 0.054, 0.023),
                     (-1.43, 0.042, 0.022), (-1.465, 0.032, 0.02), (-1.482, 0.018, 0.014)):
        zt = -0.171 + 0.04 * (-1.166 - y) / 0.316
        st.append((R(0, y, zt), (1, 0, 0), (0, 0, -1), [(w, -th), (w, -th * 0.35), (w * 0.65, -0.002), (0.0, 0.003), (-w * 0.65, -0.002), (-w, -th * 0.35), (-w, -th)]))
    H.sweep("Tailpiece", "ViolinEbony", st, 1)
    rbox(H, "TailFret", "ViolinBridge", (0, -1.176, -0.1735), (0.112, 0.012, 0.012), 0.004, "X")
    # 미세 조율기(E 줄, -X)
    rbox(H, "Tuner", "ViolinSilver", (-0.028, -1.205, -0.176), (0.016, 0.042, 0.01), 0.003, "Y")
    H.lathe("TunerScrew", "ViolinSilver", [(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.016), (0.0105, 0.017), (0.011, 0.025), (0.0095, 0.028), (0.0, 0.028)], 14, 1,
            base=(-0.028, -1.228, -0.17), axis=(0, 0, -1))
    # 안장(흑단) · 줄걸이 끈 · 끝 단추
    sz = at(0.0, -1.54)[0].z
    rbox(H, "Saddle", "ViolinEbony", (0, -1.543, sz - 0.008), (0.084, 0.03, 0.02), 0.005, "X")
    for sx in (1, -1):
        H.tube("TailGut", "ViolinEbony", [R(sx * 0.012, -1.47, -0.14), R(sx * 0.012, -1.52, -0.118), R(sx * 0.012, -1.55, -0.104),
                                          R(sx * 0.012, -1.568, -0.08), R(sx * 0.009, -1.58, -0.03), R(sx * 0.006, -1.585, -0.005)], 0.0065, 6, 1)
    H.lathe("EndButton", "ViolinEbony", [(0.032, 0.0), (0.032, 0.006), (0.02, 0.01), (0.016, 0.02), (0.024, 0.03), (0.026, 0.042), (0.018, 0.05), (0.0, 0.052)],
            16, 1, base=(0, -1.553, 0.0), axis=(0, -1, 0))


def chinrest(H, at, ol):
    """턱받침(+X, 연주자 왼쪽): 오목한 타원 그릇 + 바깥 턱 · 발 둘 · 옆판을 무는 은 고정쇠 둘."""
    R = H.R
    cx, cy, ax, ay, rot = 0.135, -1.462, 0.15, 0.078, math.radians(-12)

    def E(k, z, lip=0.0, n=28):
        out = []
        for j in range(n):
            a = TAU * j / n
            ex, ey = ax * k * math.cos(a), ay * k * math.sin(a)
            zz = z - lip * max(0.0, math.cos(a - 0.5)) ** 1.5
            out.append(R(cx + ex * math.cos(rot) - ey * math.sin(rot), cy + ex * math.sin(rot) + ey * math.cos(rot), zz))
        return out
    # 오목한 그릇(가운데 -0.148) → 둥근 테(-0.181) + 바깥쪽(+X·아래)으로 솟은 턱(최대 0.014 더)
    prof = [(0.3, -0.149, 0.0), (0.6, -0.156, 0.003), (0.8, -0.168, 0.008), (0.91, -0.178, 0.013), (0.97, -0.181, 0.014), (1.0, -0.174, 0.01),
            (1.0, -0.153, 0.0), (0.94, -0.141, 0.0), (0.6, -0.137, 0.0)]
    H.mesh("ChinCup", "ViolinEbony", [E(k, z, lip) for k, z, lip in prof], True, R(cx, cy, -0.148), R(cx, cy, -0.136), 1)
    for fx, fy in ((0.07, -1.512), (0.205, -1.478)):
        zs = at(fx, fy)[0].z
        h = zs + 0.139
        H.lathe("ChinFoot", "ViolinEbony", [(0.0, 0.0), (0.022, 0.0), (0.02, 0.008), (0.015, 0.02), (0.016, h - 0.008), (0.024, h), (0.0, h)], 14, 1,
                base=(fx, fy, zs), axis=(0, 0, -1))
    # 고정쇠: 아래 가장자리 바깥 옆판에 세로 은 원통 + 뒤판 밑 흑단 발
    for bx in (0.07, 0.2):
        i = min((j for j in range(len(ol)) if ol[j].y < -1.4 and ol[j].x > 0), key=lambda j: abs(ol[j].x - bx))
        t = (ol[(i + 1) % len(ol)] - ol[i - 1]).normalized()
        nout = V((-t.y, t.x))
        if nout.y > 0:
            nout = -nout
        p = ol[i] + nout * 0.004
        H.lathe("Barrel", "ViolinSilver", [(0.0, -0.07), (0.009, -0.07), (0.011, -0.064), (0.0115, 0.0), (0.011, 0.064), (0.009, 0.07), (0.0, 0.07)], 12, 1,
                base=(p.x, p.y, 0.01), axis=(0, 0, 1))
        for zz in (-0.04, 0.035):
            band(H, "BarrelBand", "ViolinSilver", zz, 0.0135, 0.008, (p.x, p.y, 0.01), (0, 0, 1), 12)
        rbox(H, "ClampFoot", "ViolinEbony", (p.x - nout.x * 0.006, p.y - nout.y * 0.006, 0.09), (0.03, 0.03, 0.012), 0.004, "Z")


H_ = None


def build(H):
    global H_
    H_ = H
    materials(H)
    H.piece("Violin", "Main")
    bow(H)
    H.piece("Violin", "Off")
    ol = outline()
    at = plates(H, ol)
    fholes(H, at)
    bridge(H, at)
    neck(H)
    pegs, zp = pegbox(H)
    strings(H, pegs, zp)
    tailpiece(H, at)
    chinrest(H, at, ol)
