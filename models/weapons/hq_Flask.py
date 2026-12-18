# -*- coding: utf-8 -*-
"""
hq_Flask — 연금술사 약병 고급판(2026-12-16, 아트). 치수·쥐는 점은 옛 블렌더판(build_weapons.flasks)·WeaponDefinitions.Flask 그대로(던지기 모션 공유).
  Main(오른손) = 둥근 플라스크: 원점 = 바닥 쥐는 점. 공 유리 가운데 y 0.42 · 반지름 0.48(바닥 -0.06), 목 반지름 0.152 y 0.93~1.24, 말린 입술 y 1.26~1.336(r 0.192),
     코르크 y 1.21~1.548. 초록 빛 물약(y 0.55 까지, 가장자리 오목) · 놋쇠 우리(목 고리 · 적도 띠 · 세로 띠 넷 · 바닥 받침 · 리벳)
     · 목에 감은 노끈(코르크를 X 로 묶음) + 늘어진 끈 끝의 양피지 꼬리표.
  Off(왼손) = 원통 약병: 유리 r 0.262 · y -0.12~1.0(두꺼운 바닥 · 어깨 · 목 r 0.122 · 입술), 주황 빛 물약 y 0.4 까지, 코르크, 붉은 봉랍(도장 + 흘러내린 방울) + 노끈.
유리는 한 겹(입술에서만 안으로 말려 두께가 보인다) — 로블록스 MeshPart 는 뒷면을 안 그리므로 두 겹이면 투명도가 두 번 겹쳐 탁해진다.
묶음(약병만의 이름): FlaskGlass · FlaskPotion(초록 빛) · VialPotion(주황 빛) · FlaskCork · FlaskTwine · FlaskBrass · FlaskLabel(양피지) · VialWax(봉랍)
"""
import math

import bpy
import numpy as np

TAU = 2 * math.pi
CY, RS = 0.42, 0.48          # 플라스크 공 가운데 · 반지름


# ═════════════════════════════ 재질 ═════════════════════════════

def texmat(H, name, key, tile, metal=0.0, rough=None):
    """이미 만든 텍스처 묶음(key)으로 이 무기만의 이름의 재질."""
    O = H.O
    if name in O.MATERIALS:
        return name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]

    def img(suf):
        t = nodes.new("ShaderNodeTexImage")
        t.image = O.IMAGES[key + suf]
        return t
    links.new(img("_ALB").outputs["Color"], b.inputs["Base Color"])
    if rough is None:
        links.new(img("_RGH").outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough
    if metal:
        links.new(img("_MET").outputs["Color"], b.inputs["Metallic"])
    nm = nodes.new("ShaderNodeNormalMap")
    links.new(img("_NOR").outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], b.inputs["Normal"])
    O.MATERIALS[name] = m
    O.MATS[name] = (key, tile)
    return name


def materials(H):
    O, n = H.O, 512
    # 코르크: 잔 알갱이 + 검은 구멍
    f = O.fbm(n, 60, 401, 3)
    pores = O.band_noise(n, 90, 30, 402) > 2.0
    alb = np.repeat(np.repeat(O.C(166, 122, 76)[None, None, :], n, 0), n, 1) * (0.84 + 0.22 * f)[:, :, None]
    alb[pores] *= 0.55
    O.tex_set("FlaskCorkTex", alb, f * 0.4 - pores * 0.5, 3.0, 0.85, 0)
    print("    skin FlaskCork      평균 RGB %s" % (tuple(int(c) for c in alb.reshape(-1, 3).mean(0) * 255),))
    texmat(H, "FlaskCork", "FlaskCorkTex", 0.25)
    texmat(H, "FlaskTwine", "Rope", 0.12)
    texmat(H, "FlaskBrass", "Brass", 0.3, metal=1.0)
    g = H.flat("FlaskGlass", (200, 236, 230), 0.03, 0.0, 0.0, 0.3)
    b = H.O.MATERIALS[g].node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.2
    H.flat("FlaskPotion", (120, 230, 110), 0.25, 0.0, 3.0)
    H.flat("VialPotion", (255, 120, 60), 0.25, 0.0, 3.0)
    H.flat("FlaskLabel", (226, 208, 168), 0.85)
    H.flat("VialWax", (150, 30, 30), 0.35)


# ═════════════════════════════ 도구 ═════════════════════════════

def shell(H, name, mat, prof, seg=36, sub=1, base=(0, 0, 0)):
    """돌림체 — 면 방향을 단면 순서 그대로(위로 갈 때 바깥, 입술에서 안으로 꺾여 내려오면 안쪽을 본다). 끝이 열린 유리에 쓴다."""
    from mathutils import Matrix
    rows, c0, c1 = H.O.lathe(prof, seg, Matrix.Translation(H.R(*base)))
    H.mesh(name, mat, rows, True, c0, c1, sub, fix_normals=False)


def sph(th, al, r=RS):
    """플라스크 공 위 점(무기 공간): th = 위아래 각, al = 둘레 각(-90° = 앞 -Z)."""
    return r * math.cos(th) * math.cos(al), CY + r * math.sin(th), r * math.cos(th) * math.sin(al)


def ball(H, name, mat, c, r, seg=10):
    H.lathe(name, mat, [(0.0, -r), (r * 0.7, -r * 0.72), (r, 0.0), (r * 0.7, r * 0.72), (0.0, r)], seg, 0, base=c)


def rivet(H, c, nrm, r=0.013):
    H.lathe("Rivet", "FlaskBrass", [(0.0, -0.004), (r, -0.004), (r * 0.85, r * 0.45), (r * 0.45, r * 0.8), (0.0, r * 0.9)], 10, 0, base=c, axis=nrm)


# ═════════════════════════════ 둥근 플라스크 (Main) ═════════════════════════════

def flask(H):
    R = H.R
    D = math.radians
    # 유리: 공 → 어깨 → 목 → 말린 입술 → 안쪽 목(두께가 보인다)
    prof = [(0.0, CY - RS)] + [(RS * math.cos(D(a)), CY + RS * math.sin(D(a))) for a in range(-80, 66, 10)]
    prof += [(0.178, 0.885), (0.158, 0.915), (0.152, 0.95), (0.152, 1.24), (0.158, 1.26), (0.178, 1.275), (0.192, 1.295), (0.193, 1.318),
             (0.181, 1.332), (0.16, 1.337), (0.142, 1.331), (0.135, 1.3), (0.132, 1.2), (0.132, 1.02), (0.14, 0.95)]
    shell(H, "Glass", "FlaskGlass", prof, 36, 1)

    # 물약(초록 빛): 공 안을 y 0.55 까지, 가장자리가 유리에 붙어 오목하게 솟음 + 표면 거품 + 떠오르는 빛 방울
    ri = RS - 0.014
    lv = 0.55
    th = math.asin((lv - CY) / ri)
    prof = [(0.0, CY - ri)] + [(ri * math.cos(D(a)), CY + ri * math.sin(D(a))) for a in range(-80, int(math.degrees(th)), 12)]
    prof += [(ri * math.cos(th), lv), (ri * math.cos(th) - 0.004, lv + 0.012), (ri * math.cos(th) - 0.022, lv + 0.007), (0.36, lv + 0.002), (0.2, lv), (0.0, lv)]
    H.lathe("Potion", "FlaskPotion", prof, 32, 1)
    for x, z, r in ((0.12, -0.1, 0.026), (-0.18, 0.05, 0.02), (0.05, 0.22, 0.018), (-0.06, -0.24, 0.022), (0.28, 0.1, 0.014), (-0.3, -0.12, 0.016),
                    (0.2, -0.25, 0.012), (-0.1, 0.32, 0.013), (0.0, 0.02, 0.03)):
        H.lathe("Bubble", "FlaskPotion", [(0.0, -r * 0.2), (r, 0.0), (r * 0.72, r * 0.62), (0.0, r * 0.85)], 10, 0, base=(x, lv, z))
    for x, y, z, r in ((0.08, 0.64, -0.05, 0.014), (-0.1, 0.71, 0.06, 0.011), (0.03, 0.79, 0.04, 0.009), (-0.04, 0.86, -0.03, 0.007), (0.16, 0.68, 0.12, 0.01)):
        ball(H, "Fizz", "FlaskPotion", (x, y, z), r)

    # 코르크: 목 안에 박힌 부분 → 입술 위로 넓어진 머리
    H.lathe("Cork", "FlaskCork", [(0.0, 1.205), (0.118, 1.205), (0.124, 1.24), (0.13, 1.33), (0.142, 1.345), (0.16, 1.362), (0.166, 1.44), (0.168, 1.5),
                                  (0.161, 1.533), (0.135, 1.545), (0.0, 1.549)], 24, 1)

    # 놋쇠 우리: 어깨 고리 · 적도 띠 · 세로 띠 넷 · 바닥 받침 · 리벳
    H.lathe("Collar", "FlaskBrass", [(0.247, 0.826), (0.26, 0.829), (0.265, 0.841), (0.243, 0.862), (0.216, 0.869), (0.207, 0.858), (0.232, 0.84)], 36, 1)
    H.lathe("Equator", "FlaskBrass", [(0.482, CY - 0.022), (0.495, CY - 0.02), (0.5, CY), (0.495, CY + 0.02), (0.482, CY + 0.022), (0.481, CY)], 48, 1)
    H.lathe("Cradle", "FlaskBrass", [(0.0, -0.075), (0.1, -0.068), (0.17, -0.046), (0.216, -0.016), (0.222, -0.006), (0.205, -0.007), (0.16, -0.028),
                                     (0.09, -0.05), (0.0, -0.058)], 36, 1)
    for k in range(4):
        al = D(45 + 90 * k)
        wd = (-math.sin(al), 0.0, math.cos(al))
        st = []
        for a in range(58, -63, -8):
            t = D(a)
            nrm = (math.cos(t) * math.cos(al), math.sin(t), math.cos(t) * math.sin(al))
            st.append((R(*sph(t, al, RS + 0.008)), wd, nrm, [(0.018, 0.0), (0.016, 0.006), (-0.016, 0.006), (-0.018, 0.0), (-0.016, -0.006), (0.016, -0.006)]))
        H.sweep("Strap", "FlaskBrass", st, 0)
        for a in (0, 50, -54):
            t = D(a)
            rivet(H, sph(t, al, RS + 0.012), (math.cos(t) * math.cos(al), math.sin(t), math.cos(t) * math.sin(al)))

    # 노끈: 목에 세 바퀴 + 매듭, 코르크를 X 로 묶은 두 가닥, 늘어진 두 끝 → 꼬리표
    hel = [R(0.164 * math.cos(a), 0.965 + 0.075 * a / (3 * TAU), 0.164 * math.sin(a)) for a in [i * TAU / 16 for i in range(49)]]
    H.tube("Coil", "FlaskTwine", hel, 0.011, 6, 1)
    at = D(-100)
    H.lathe("Knot", "FlaskTwine", [(0.0, -0.024), (0.02, -0.017), (0.026, 0.0), (0.02, 0.017), (0.0, 0.024)], 10, 1,
            base=(0.176 * math.cos(at), 0.99, 0.176 * math.sin(at)), axis=(math.cos(at), 0, math.sin(at)))
    for al in (D(10), D(100)):
        side = [(0.164, 1.03), (0.162, 1.2), (0.168, 1.255), (0.2, 1.295), (0.2, 1.33), (0.176, 1.37), (0.177, 1.47), (0.166, 1.53), (0.13, 1.556), (0.06, 1.559)]
        pts = [(r * math.cos(al), y, r * math.sin(al)) for r, y in side] + [(-r * math.cos(al), y, -r * math.sin(al)) for r, y in reversed(side)]
        H.tube("Tie", "FlaskTwine", [R(*p) for p in pts], 0.0085, 6, 1)
    for da in (-0.05, 0.05):
        a = at + da
        path = [(0.178, 0.985), (0.19, 0.93)] + [(RS * math.cos(D(t)) + 0.016, CY + RS * math.sin(D(t)) + 0.01) for t in (61, 55, 48, 41, 35)]
        path[2] = (path[2][0] + 0.02, path[2][1])
        H.tube("Tail", "FlaskTwine", [R(r * math.cos(a), y, r * math.sin(a)) for r, y in path], 0.0085, 6, 1)
    # 꼬리표(양피지): 공 앞에 붙어 살짝 기운 휜 판 + 구멍 고리
    rows = []
    for i in range(6):
        t = D(34 - 20 * i / 5)
        row = []
        for j in range(5):
            a = at + D(-9 + 18 * j / 4) + 0.12 * (i / 5)
            row.append(R(*sph(t, a, RS + 0.012 + 0.006 * math.sin(math.pi * j / 4))))
        rows.append(row)
    H.mesh("Tag", "FlaskLabel", rows, False, None, None, 1, 0.006)
    H.lathe("TagEyelet", "FlaskBrass", [(0.006, -0.003), (0.012, -0.003), (0.012, 0.003), (0.006, 0.003)], 12, 0,
            base=sph(D(31.5), at, RS + 0.02), axis=(math.cos(D(31.5)) * math.cos(at), math.sin(D(31.5)), math.cos(D(31.5)) * math.sin(at)))


# ═════════════════════════════ 원통 약병 (Off) ═════════════════════════════

def vial(H):
    R = H.R
    # 유리: 둥근 바닥 모서리 → 곧은 몸 → 어깨 → 목 → 입술 → 안쪽 목. 두꺼운 바닥은 안쪽 바닥 판 하나 더
    prof = [(0.0, -0.12), (0.2, -0.12), (0.243, -0.113), (0.258, -0.097), (0.262, -0.07), (0.262, 0.2), (0.262, 0.6), (0.256, 0.648), (0.236, 0.7),
            (0.192, 0.744), (0.152, 0.775), (0.129, 0.81), (0.122, 0.85), (0.122, 0.93), (0.13, 0.945), (0.147, 0.957), (0.152, 0.975), (0.146, 0.99),
            (0.128, 0.996), (0.112, 0.98), (0.107, 0.93), (0.107, 0.84)]
    shell(H, "Glass", "FlaskGlass", prof, 32, 1)
    shell(H, "GlassBase", "FlaskGlass", [(0.25, -0.104), (0.242, -0.09), (0.21, -0.086), (0.0, -0.085)], 32, 1)
    # 물약(주황 빛) + 거품
    H.lathe("Potion", "VialPotion", [(0.0, -0.084), (0.235, -0.084), (0.248, -0.074), (0.25, 0.0), (0.25, 0.398), (0.246, 0.41), (0.232, 0.405),
                                    (0.15, 0.401), (0.0, 0.4)], 28, 1)
    for x, z, r in ((0.08, -0.06, 0.02), (-0.12, 0.04, 0.016), (0.02, 0.14, 0.014), (-0.04, -0.15, 0.012), (0.15, 0.09, 0.011)):
        H.lathe("Bubble", "VialPotion", [(0.0, -r * 0.2), (r, 0.0), (r * 0.72, r * 0.62), (0.0, r * 0.85)], 10, 0, base=(x, 0.4, z))
    # 코르크
    H.lathe("Cork", "FlaskCork", [(0.0, 0.87), (0.1, 0.87), (0.104, 0.9), (0.105, 0.985), (0.118, 1.0), (0.124, 1.06), (0.12, 1.1), (0.0, 1.104)], 20, 1)
    # 봉랍: 마개와 입술을 덮은 덩어리(아래 가장자리가 물결) + 흘러내린 방울 + 위 도장
    prof = [(0.0, 1.19, 0.0), (0.06, 1.188, 0.0), (0.112, 1.176, 0.0), (0.148, 1.135, 0.1), (0.163, 1.07, 0.3), (0.166, 1.01, 0.6), (0.16, 0.97, 0.85),
            (0.146, 0.948, 1.0), (0.128, 0.94, 1.0)]
    N = 32
    rows = []
    for r, y, w in prof[1:]:
        row = []
        for j in range(N):
            a = TAU * j / N
            drop = w * (0.012 + 0.012 * math.sin(3 * a + 1.0) + 0.008 * math.sin(7 * a + 0.4))
            row.append(R(r * math.cos(a), y - drop, r * math.sin(a)))
        rows.append(row)
    H.mesh("Wax", "VialWax", rows, True, R(0, 1.19, 0), None, 1, fix_normals=True)
    for a, ln in ((0.35, 0.1), (1.6, 0.06), (2.6, 0.13), (3.9, 0.08), (5.1, 0.11)):
        c, s = math.cos(a), math.sin(a)
        y0 = 0.955 - 0.02 * math.sin(3 * a + 1.0)
        pts = [R(0.142 * c, y0 + 0.02, 0.142 * s), R(0.134 * c, y0 - ln * 0.4, 0.134 * s), R(0.132 * c, y0 - ln * 0.8, 0.132 * s), R(0.134 * c, y0 - ln, 0.134 * s)]
        H.tube("Drip", "VialWax", pts, lambda t: 0.016 - 0.008 * t + 0.012 * max(0.0, (t - 0.7) / 0.3), 8, 1)
    H.lathe("Stamp", "VialWax", [(0.0, 1.198), (0.05, 1.197), (0.068, 1.193), (0.074, 1.186), (0.07, 1.18), (0.0, 1.18)], 24, 1)
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2
        b = TAU * (k + 1) / 3 + math.pi / 2
        H.tube("StampMark", "VialWax", [R(0.04 * math.cos(a), 1.2, 0.04 * math.sin(a)), R(0.04 * math.cos(b), 1.2, 0.04 * math.sin(b))], 0.006, 6, 0)
    # 노끈: 목 아래(어깨 위) 두 바퀴 + 짧은 두 끝
    hel = [R(0.135 * math.cos(a), 0.83 + 0.03 * a / (2 * TAU), 0.135 * math.sin(a)) for a in [i * TAU / 16 for i in range(33)]]
    H.tube("Coil", "FlaskTwine", hel, 0.0095, 6, 1)
    for da, ln in ((-0.12, 0.09), (0.12, 0.06)):
        a = -math.pi / 2 + da
        H.tube("Tail", "FlaskTwine", [R(0.14 * math.cos(a), 0.845, 0.14 * math.sin(a)), R(0.17 * math.cos(a), 0.8, 0.17 * math.sin(a)),
                                      R(0.2 * math.cos(a + da), 0.8 - ln, 0.2 * math.sin(a + da))], 0.0085, 6, 1)


def build(H):
    materials(H)
    H.piece("Flask", "Main")
    flask(H)
    H.piece("Flask", "Off")
    vial(H)
