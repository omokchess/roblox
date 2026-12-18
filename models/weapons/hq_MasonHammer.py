# -*- coding: utf-8 -*-
"""
hq_MasonHammer — 월 메이슨 석공 망치 + 정 고급판(2026-12-16, 아트). 옛 build_weapons.mason() 치수·방향 그대로(모션이 그 값으로 계산됨).
  망치(Main, 원점 = 오른손): 물푸레 자루(타원 단면, -Z 로 김) y -0.52 ~ 2.5 · 둥근 끝 혹 + 쇠 마개 · 감은 가죽 -0.335~0.335 + 쇠 고리 둘
    · 머리 밑 쇠 띠 1.77~1.95 + 양옆 쇠 덧띠(놋쇠 리벳) · 머리 가운데 y 2.2(반폭 0.28, 눈 둘레 볼이 0.3 으로 부풂)
    · -Z 때리는 면: 버섯처럼 뭉개진 테(±0.33, z -0.64~-0.78) + 4×4 이 박힌 부시 해머 면(끝 z -0.82 — 정 머리에 닿는 자리, Tip 소켓 -0.8)
    · +Z 쐐기 날(z 0.6 → 1.1, 날 끝 가로 X ±0.29, 벼린 띠 밝음) · 양 볼에 놋쇠 이맛돌(키스톤) 판 + 쇠 십자 · 꼭대기에 자루 끝 + 쇠 쐐기.
  정(Off, 원점 = 왼손): 8각 강철 막대 y -0.7 ~ 0.6 · 맞아서 버섯처럼 터진 머리 0.55~0.716 · 감은 가죽 -0.19~0.19 + 쇠 고리
    + 위 가죽 손 막이 · 날 -0.7 → -1.02(X 로 넓어져 ±0.11, 벼린 띠 밝음) · 양옆 놋쇠 십자 각인.
묶음(망치): MasonIron(두드린 쇠) · MasonEdge(닳아 밝은 날·이) · MasonAsh(물푸레 자루) · MasonLeather(가죽) · MasonBrass(놋쇠 판·리벳)
묶음(정):   MasonSteel(강철 막대) · MasonIron(터진 머리·고리) · MasonEdge(날) · MasonLeather(가죽) · MasonBrass(각인)
"""
import math

import numpy as np
from mathutils import Vector

from hq_Scythe import skin
from hq_Greatsword import spiral_wrap
from hq_Odachi import oval_loft

HY = 2.2                         # 머리 가운데 높이


def grain(H, name, key, rgb, metal, rough, bump=1.0, k=1.0, turn=False):
    """skin 과 같되 텍스처 색 무늬(나뭇결·두드린 자국)도 rgb 로 물들여 쓴다(렌더 확인용 — 게임은 Skins 색·재질).
    k = 무늬 세기(0 = 평평한 색), turn = 텍스처를 90° 돌림(결이 자루 길이 방향으로)."""
    O = H.O
    if name in O.MATERIALS:
        return name
    skin(H, name, key, rgb, metal, rough, bump)
    nodes, links = O.MATERIALS[name].node_tree.nodes, O.MATERIALS[name].node_tree.links
    img = O.IMAGES[key + "_ALB"]
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    mean = px.reshape(-1, 4)[:, :3].mean(0) ** 2.2
    t = nodes.new("ShaderNodeTexImage")
    t.image = img
    mul = nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY_ADD"
    lin = [(c / 255.0) ** 2.2 for c in rgb]
    mul.inputs[1].default_value = tuple(k * c / max(float(m), 1e-4) for c, m in zip(lin, mean))
    mul.inputs[2].default_value = tuple((1 - k) * c for c in lin)
    links.new(t.outputs["Color"], mul.inputs[0])
    links.new(mul.outputs["Vector"], nodes["Principled BSDF"].inputs["Base Color"])
    if turn:
        turn_uv(H, name)
    return name


def turn_uv(H, name):
    """재질의 모든 텍스처를 90° 돌린다(상자 UV 에서 결이 가로로 누운 것을 길이 방향으로)."""
    nodes, links = H.O.MATERIALS[name].node_tree.nodes, H.O.MATERIALS[name].node_tree.links
    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.pi / 2)
    links.new(tc.outputs["UV"], mp.inputs["Vector"])
    for n in list(nodes):
        if n.type == "TEX_IMAGE":
            links.new(mp.outputs["Vector"], n.inputs["Vector"])


def chamfer_sec(W, U, c, b=0.008):
    """모서리 깎은 네모(8각) 단면 + 꼭짓점마다 작은 굴림(점 16개). W = X 반나비, U = Z 반두께, c = 깎은 몫."""
    cs = [(W, U - c), (W - c, U), (-W + c, U), (-W, U - c), (-W, -U + c), (-W + c, -U), (W - c, -U), (W, -U + c)]
    out = []
    for i, p in enumerate(cs):
        p = Vector(p)
        for q in (Vector(cs[i - 1]), Vector(cs[(i + 1) % 8])):
            d = q - p
            L = d.length
            out.append(tuple(p + d * (min(b, L * 0.45) / L)) if L > 1e-9 else tuple(p))
    return out


def octa(a, b=0.008):
    """정8각(맞모 = a) — 면이 ±X·±Z 를 본다."""
    return chamfer_sec(a, a, a * (1 - math.tan(math.pi / 8)), b)


def se_ring(H, z, hw, hh, n=5.0, seg=32, wob=0.0, cy=HY):
    """머리 단면(로블록스 X·Y, 둥근 네모 = 초타원 n) — z 에서. wob = 두드려 만든 고르지 않음."""
    out = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        c, s = math.cos(a), math.sin(a)
        f = 1 + wob * (0.6 * math.sin(3 * a + 1.3) + 0.4 * math.sin(7 * a + 4.0 * z))
        out.append(H.R(math.copysign(abs(c) ** (2 / n), c) * hw * f, cy + math.copysign(abs(s) ** (2 / n), s) * hh * f, z))
    return out


def dome(H, name, mat, c, r, n):
    """리벳 머리(둥근 못대가리). c = 무기 공간 점, n = 보는 쪽."""
    H.lathe(name, mat, [(0.0, -0.012), (r, -0.006), (r * 0.82, r * 0.55), (0.0, r * 0.8)], 8, 1, c, n)


# ═════════════════════════════ 망치 ═════════════════════════════

# 자루: (y, 반폭 X, 반두께 Z) — 끝 혹 → 가죽 밑 → 가는 목 → 눈으로 퍼짐 → 머리 위로 살짝 나옴
HANDLE = [(-0.49, 0.0, 0.0), (-0.488, 0.12, 0.135), (-0.47, 0.142, 0.158), (-0.44, 0.148, 0.164), (-0.41, 0.138, 0.152), (-0.38, 0.118, 0.134),
          (-0.34, 0.11, 0.125), (0.4, 0.103, 0.12), (0.9, 0.094, 0.113), (1.35, 0.092, 0.112), (1.65, 0.096, 0.118), (1.85, 0.1, 0.125),
          (2.0, 0.104, 0.13), (2.47, 0.104, 0.13), (2.495, 0.098, 0.122), (2.502, 0.0, 0.0)]

# 머리 몸: (z, 반폭 X, 반높이 Y, 초타원 n, 고르지 않음) — 면(-Z) 의 뭉개진 테 → 볼 → +Z 쐐기
HEAD = [(-0.779, 0.12, 0.12, 4.0, 0.0), (-0.778, 0.22, 0.22, 4.5, 0.0), (-0.775, 0.29, 0.29, 4.5, 0.01), (-0.766, 0.322, 0.322, 4.5, 0.02),
        (-0.75, 0.337, 0.337, 4.5, 0.025), (-0.728, 0.334, 0.334, 4.5, 0.025), (-0.703, 0.314, 0.314, 4.5, 0.02), (-0.676, 0.29, 0.29, 5.0, 0.01),
        (-0.635, 0.272, 0.272, 5.0, 0.005), (-0.55, 0.262, 0.266, 5.0, 0.004), (-0.38, 0.274, 0.276, 5.0, 0.004), (-0.17, 0.294, 0.28, 5.0, 0.004),
        (0.0, 0.303, 0.28, 5.0, 0.004), (0.17, 0.294, 0.279, 5.0, 0.004), (0.38, 0.274, 0.272, 5.0, 0.004), (0.56, 0.266, 0.252, 5.0, 0.004),
        (0.7, 0.27, 0.198, 5.0, 0.003), (0.82, 0.276, 0.14, 5.0, 0.002), (0.9, 0.28, 0.104, 5.0, 0.0), (0.94, 0.28, 0.084, 5.0, 0.0),
        (0.945, 0.2, 0.06, 5.0, 0.0)]

# 벼린 쐐기 날(밝은 띠) — 몸 끝을 덮는다
EDGE = [(0.855, 0.274, 0.118), (0.862, 0.283, 0.126), (0.9, 0.285, 0.108), (0.95, 0.287, 0.082), (1.0, 0.289, 0.052),
        (1.04, 0.29, 0.03), (1.075, 0.291, 0.014), (1.097, 0.292, 0.005)]


def handle_rx(y):
    return float(np.interp(y, [s[0] for s in HANDLE[1:-1]], [s[1] for s in HANDLE[1:-1]]))


def hammer(H):
    R = H.R
    # ── 자루 + 끝 쇠 마개(가운데 놋쇠 못) ──
    oval_loft(H, "Handle", "MasonAsh", [(y, rx, rz, 0.0) for y, rx, rz in HANDLE], 20, 2.2)
    oval_loft(H, "ButtCap", "MasonIron", [(-0.525, 0.0, 0.0, 0.0), (-0.524, 0.07, 0.08, 0.0), (-0.517, 0.112, 0.127, 0.0),
                                          (-0.503, 0.134, 0.15, 0.0), (-0.485, 0.14, 0.157, 0.0), (-0.47, 0.0, 0.0, 0.0)], 20, 2.2)
    dome(H, "ButtNail", "MasonBrass", (0, -0.515, 0), 0.026, (0, -1, 0))

    # ── 감은 가죽(나선 띠) + 위·아래 쇠 고리 ──
    def ring(y):
        rx, rz = 0.118, 0.137
        pts = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            n = Vector((math.cos(a) / rx, 0.0, math.sin(a) / rz)).normalized()
            pts.append((Vector((rx * math.cos(a), y, rz * math.sin(a))), n, k / 24))
        return pts
    spiral_wrap(H, "Wrap", "MasonLeather", -0.335, 0.335, ring, 0.07, 0.012)
    for y0 in (0.335, -0.395):
        oval_loft(H, "WrapRing", "MasonIron", [(y0, 0.116, 0.135, 0.0), (y0 + 0.01, 0.131, 0.151, 0.0), (y0 + 0.05, 0.131, 0.151, 0.0),
                                               (y0 + 0.06, 0.116, 0.135, 0.0)], 20, 2.2, 1, False)

    # ── 머리 밑: 양옆 쇠 덧띠(랑겟, 놋쇠 리벳) + 쇠 띠(앞뒤 리벳) ──
    for sx in (1, -1):
        rows = []
        for y in H.lin(1.48, 1.97, 8):
            off = handle_rx(y) + 0.01
            w = 0.036 if y > 1.56 else 0.008 + 0.028 * (y - 1.48) / 0.08
            rows.append([R(sx * off, y, -w), R(sx * off, y, w)])
        H.mesh("Langet", "MasonIron", rows, closed=False, sub=1, solid=0.018)
        for y in (1.58, 1.69):
            dome(H, "LangetRivet", "MasonBrass", (sx * (handle_rx(y) + 0.019), y, 0), 0.02, (sx, 0, 0))
    oval_loft(H, "Band", "MasonIron", [(1.765, 0.11, 0.128, 0.0), (1.776, 0.127, 0.147, 0.0), (1.944, 0.13, 0.15, 0.0), (1.955, 0.112, 0.132, 0.0)],
              20, 2.2, 1, False)
    for sz in (1, -1):
        dome(H, "BandRivet", "MasonBrass", (0, 1.86, sz * 0.147), 0.024, (0, 0, sz))

    # ── 머리 몸(두드린 쇠) ──
    rows = [se_ring(H, z, hw, hh, n, 32, wob) for z, hw, hh, n, wob in HEAD]
    H.mesh("Head", "MasonIron", rows, True, R(0, HY, -0.78), R(0, HY, 0.946), sub=1)
    # 벼린 쐐기 날
    H.mesh("PeenEdge", "MasonEdge", [se_ring(H, z, hw, hh, 5.0, 32) for z, hw, hh in EDGE], True, None, R(0, HY, 1.1), sub=0)
    # 놋쇠 띠 둘(면 뒤 · 쐐기 앞) — 머리 몸보다 살짝 도드라짐
    for z0 in (-0.6, 0.47):
        hw = lambda z: float(np.interp(z, [h[0] for h in HEAD], [h[1] for h in HEAD]))
        hh = lambda z: float(np.interp(z, [h[0] for h in HEAD], [h[2] for h in HEAD]))
        H.mesh("HeadBand", "MasonBrass", [se_ring(H, z0 + dz, hw(z0 + dz) + g, hh(z0 + dz) + g, 5.0, 32) for dz, g in
                                          ((-0.035, -0.004), (-0.026, 0.01), (0.026, 0.01), (0.035, -0.004))], True, sub=1)

    # ── 부시 해머 면: 4×4 피라미드 이(닳은 끝은 밝다) ──
    for i in range(4):
        for j in range(4):
            cx, cy = -0.195 + 0.13 * i, -0.195 + 0.13 * j
            h = 0.043 - 0.006 * ((i * 7 + j * 3) % 3)
            base, top = 0.06, 0.016
            sq = lambda s, z: [R(cx + s * u, HY + cy + s * v, z) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            H.mesh("Tooth", "MasonEdge", [sq(base, -0.772), sq(top, -0.774 - h)], True, R(cx, HY + cy, -0.772), R(cx, HY + cy, -0.776 - h), sub=0)

    # ── 양 볼: 놋쇠 이맛돌 판 + 쇠 십자 ──
    key = [(0.12, 0.15), (-0.12, 0.15), (-0.086, -0.15), (0.086, -0.15)]           # (z, y) 윗변이 넓은 이맛돌
    outline = []
    for i, p in enumerate(key):
        p = Vector(p)
        for q in (Vector(key[i - 1]), Vector(key[(i + 1) % 4])):
            outline.append(p + (q - p).normalized() * 0.022)
    for sx in (1, -1):
        ring_at = lambda x, s: [R(sx * x, HY + 0.005 + q.y * s, q.x * s) for q in outline]
        H.mesh("Keystone", "MasonBrass", [ring_at(0.28, 1.0), ring_at(0.303, 1.0), ring_at(0.309, 0.92)], True,
               R(sx * 0.28, HY, 0), R(sx * 0.309, HY, 0), sub=0)
        H.box("Cross", "MasonIron", (sx * 0.31, HY - 0.005, 0.0), (0.012, 0.2, 0.034))
        H.box("Cross", "MasonIron", (sx * 0.31, HY + 0.045, 0.0), (0.012, 0.034, 0.14))

    # ── 꼭대기: 자루 끝 + 쇠 쐐기 ──
    H.box("Wedge", "MasonIron", (0.0, 2.49, 0.0), (0.024, 0.03, 0.2))


# ═════════════════════════════ 정 ═════════════════════════════

# (y, X 반나비, Z 반두께, 깎은 몫) — 위(머리 속) → 8각 막대 → 날로 납작해짐
BAR = [(0.6, None, 0.072), (0.53, None, 0.075), (0.47, None, 0.085), (-0.68, None, 0.085),
       (-0.76, 0.09, 0.068, 0.035), (-0.84, 0.097, 0.046, 0.022), (-0.9, 0.102, 0.03, 0.013), (-0.925, 0.104, 0.024, 0.01)]
BIT = [(-0.885, 0.1, 0.034, 0.014), (-0.89, 0.104, 0.036, 0.015), (-0.925, 0.107, 0.027, 0.011), (-0.96, 0.109, 0.017, 0.007),
       (-0.995, 0.111, 0.007, 0.003), (-1.012, 0.112, 0.0025, 0.001), (-1.021, 0.112, 0.0006, 0.0002)]
CAP = [(0.074, 0.55), (0.082, 0.585), (0.1, 0.607), (0.13, 0.628), (0.149, 0.648), (0.153, 0.664), (0.145, 0.68), (0.122, 0.697),
       (0.085, 0.709), (0.04, 0.714)]


def chisel(H):
    R = H.R
    st = []
    for s in BAR:
        sec = octa(s[2]) if s[1] is None else chamfer_sec(s[1], s[2], s[3], min(0.008, s[2] * 0.3))
        st.append((R(0, s[0], 0), (1, 0, 0), (0, 0, 1), sec))
    H.sweep("Bar", "MasonSteel", st, sub=0)
    H.sweep("Bit", "MasonEdge", [(R(0, y, 0), (1, 0, 0), (0, 0, 1), chamfer_sec(w, u, c, min(0.008, u * 0.3))) for y, w, u, c in BIT], sub=0)

    # ── 맞아서 버섯처럼 터진 머리(테가 고르지 않게 갈라짐) ──
    rows = []
    for r, y in CAP:
        amp = 0.09 * max(0.0, (r - 0.1) / 0.053)
        row = []
        for k in range(28):
            a = 2 * math.pi * k / 28
            f = 1 + amp * (0.55 * math.sin(5 * a + 0.7) + 0.3 * math.sin(11 * a + 2.1) + 0.15 * math.sin(17 * a))
            row.append(R(r * f * math.cos(a), y - (amp * 0.08 * math.sin(5 * a + 0.7) if r > 0.12 else 0.0), r * f * math.sin(a)))
        rows.append(row)
    H.mesh("Cap", "MasonIron", rows, True, R(0, 0.55, 0), R(0, 0.716, 0), sub=1)

    # ── 감은 가죽 + 쇠 고리 + 위 가죽 손 막이 ──
    def ring(y):
        return [(Vector((0.097 * math.cos(a), y, 0.097 * math.sin(a))), Vector((math.cos(a), 0, math.sin(a))), k / 20) for k, a in
                ((k, 2 * math.pi * k / 20) for k in range(20))]
    spiral_wrap(H, "Wrap", "MasonLeather", -0.19, 0.19, ring, 0.06, 0.01)
    H.ring("WrapRing", "MasonIron", -0.205, 0.118, 0.032)
    H.lathe("Guard", "MasonLeather", [(0.088, 0.19), (0.118, 0.198), (0.138, 0.214), (0.143, 0.235), (0.134, 0.254), (0.106, 0.263), (0.086, 0.266)], 20, 1)
    H.ring("GuardStitch", "MasonIron", 0.235, 0.146, 0.008, 20)
    # 놋쇠 십자 각인(양옆 면)
    for sx in (1, -1):
        H.box("Mark", "MasonBrass", (sx * 0.086, 0.365, 0.0), (0.008, 0.11, 0.026))
        H.box("Mark", "MasonBrass", (sx * 0.086, 0.385, 0.0), (0.008, 0.026, 0.07))


def build(H):
    grain(H, "MasonIron", "Iron", (84, 82, 80), 0.85, 0.5, 0.55, 0.35)
    skin(H, "MasonEdge", "Steel", (200, 200, 196), 1.0, 0.22, 0.3)
    grain(H, "MasonAsh", "Wood", (142, 106, 68), 0.0, 0.62, 0.8, 0.5, True)
    skin(H, "MasonLeather", "Leather", (86, 54, 36), 0.0, 0.6, 0.6)
    skin(H, "MasonBrass", "Brass", (204, 166, 92), 1.0, 0.3, 0.3)
    skin(H, "MasonSteel", "Steel", (150, 152, 158), 1.0, 0.34, 0.5)
    turn_uv(H, "MasonSteel")
    H.piece("MasonHammer", "Main")
    hammer(H)
    H.piece("MasonHammer", "Off")
    chisel(H)
