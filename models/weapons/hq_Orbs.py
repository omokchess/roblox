# -*- coding: utf-8 -*-
"""
hq_Orbs — 펄서의 떠다니는 오브 고급판(2026-12-17, 아트). 옛 build_weapons.orbs() 치수 그대로(Hand = Float — 게임이 이 조각을
  Orbit.Count(3)개 띄워 몸 둘레를 돌린다). 원점 = 공 가운데.
  유리 껍질: 반지름 0.5 한 겹(로블록스 MeshPart 는 뒷면을 안 그려 두 겹이면 탁해진다) · 위아래 극에 금 꽃잎 마개 + 꼭지(별 보석).
  속: 펄서 — 빛나는 심(반지름 0.15) + 기운 축(BEAM)으로 양쪽 빛줄기(0.46 까지) · 그 둘레 울퉁불퉁한 성운 껍질(0.24) + 빛줄기에 수직인 나선 팔 둘
      · 유리 속 떠 있는 별 티 일곱.
  궤도 띠 둘: 가운데 반지름 0.56(단면 0.536 ~ 0.585, 나비 ±0.041), 법선 (-sin30, cos30, 0) · (0, cos30, sin30) — 옛것과 같다.
      바깥면 가운데 새긴 홈 + 홈 속 금 눈금(7.5°마다) · 양 가장자리 금 테 · 30°마다 네 꼭지 별(빛)과 금 징이 번갈아
      · 두 띠가 만나는 두 곳에 금 꽃 죔쇠 + 별 보석 · 90° 자리마다 유리에 닿는 금 받침 기둥.
묶음(오브만의 이름): OrbGlass(유리) · OrbCore(심·빛줄기 — Neon) · OrbNebula(성운 — Neon 반투명) · OrbBand(검푸른 쇠 띠)
      · OrbGilt(금 장식) · OrbStar(흰 별빛 — Neon)
"""
import math

import bmesh
from mathutils import Vector

from hq_Scythe import skin
from hq_Greatsword import star_pts

TAU = 2 * math.pi
V = Vector
A = math.radians(30)
N1 = V((-math.sin(A), math.cos(A), 0.0))
N2 = V((0.0, math.cos(A), math.sin(A)))
D = N1.cross(N2).normalized()                 # 두 띠가 만나는 방향(±)
BEAM = V((0.38, 1.0, -0.22)).normalized()     # 펄서 빛줄기 축
RG = 0.5                                      # 유리 반지름

# 띠 단면 (반지름, 축 방향) — 안쪽 가운데에서 시작해 한 바퀴(닫힘): 안면 → 가장자리 → 바깥면(가운데 새긴 홈) → 가장자리
BAND = [(0.536, 0.0), (0.536, -0.03), (0.54, -0.038), (0.55, -0.041), (0.574, -0.041), (0.582, -0.037), (0.585, -0.027), (0.584, -0.013),
        (0.578, -0.0095), (0.5755, -0.004), (0.5755, 0.004), (0.578, 0.0095),
        (0.584, 0.013), (0.585, 0.027), (0.582, 0.037), (0.574, 0.041), (0.55, 0.041), (0.54, 0.038), (0.536, 0.03)]


def materials(H):
    g = H.flat("OrbGlass", (110, 220, 255), 0.04, 0.0, 0.0, 0.35)
    b = H.O.MATERIALS[g].node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.15
    H.flat("OrbCore", (170, 245, 255), 0.3, 0.0, 5.0)
    H.flat("OrbNebula", (96, 72, 236), 0.5, 0.0, 0.5, 0.5)
    H.flat("OrbStar", (235, 250, 255), 0.3, 0.0, 6.0)
    skin(H, "OrbBand", "BluedSteel", (48, 84, 150), 1.0, 0.3, 0.2)
    skin(H, "OrbGilt", "Gold", (214, 176, 96), 1.0, 0.25, 0.4)


# ═════════════════════════════ 도구 ═════════════════════════════

def frame(n, u0):
    n = n.normalized()
    u = (u0 - n * u0.dot(n)).normalized()
    return n, u, n.cross(u)


def loop_mesh(H, name, mat, n, u0, prof, seg=96, sub=0):
    """축 n 둘레로 닫힌 단면 prof [(반지름, 축 방향)] 을 돌린 고리(단면도 둘레도 닫힘 — 이음매 점은 합친다)."""
    n, u, v = frame(n, u0)
    rows = [[H.R(*((u * math.cos(TAU * j / seg) + v * math.sin(TAU * j / seg)) * r + n * a)) for j in range(seg)] for r, a in list(prof) + [prof[0]]]
    ob = H.O.mesh_obj(name, rows, True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    H.O.finish(ob, H.HOST, mat, sub, solid=0.0, offset=0.0)


def obox(H, name, mat, c, ex, ey, ez, sx, sy, sz):
    """축 셋(무기 공간 단위 벡터)으로 놓은 상자 — 반크기 sx·sy·sz."""
    def row(s):
        return [H.R(*(c + ey * s + ex * a * sx + ez * b * sz)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    H.mesh(name, mat, [row(-sy), row(sy)], True, H.R(*(c - ey * sy)), H.R(*(c + ey * sy)), sub=0)


def star4(H, name, mat, c, out, t, R_, r0, h0, h1):
    """네 꼭지 별(뾰족한 피라미드) — out = 보는 쪽, t = 한 꼭지 방향, 바닥 h0 → 테 h1 → 꼭대기."""
    out = out.normalized()
    t = (t - out * t.dot(out)).normalized()
    b = out.cross(t)
    pts = star_pts(R_, R_ * 0.3)
    rows = [[H.R(*(c + out * h + t * x * s + b * y * s)) for x, y in pts] for h, s in ((h0, 0.92), (h1, 1.0))]
    H.mesh(name, mat, rows, True, H.R(*(c + out * h0)), H.R(*(c + out * (h1 + R_ * 0.35))), sub=0)


def lobed(H, name, mat, c, axis, prof, lobes, amp, seg=40, sub=1):
    """꽃잎 꼴 돌림체(죔쇠·극 마개): 반지름에 cos(lobes·φ) 물결."""
    n, u, v = frame(axis, V((0.31, 0.17, 0.93)))
    rows, c0, c1 = [], None, None
    for i, (r, h) in enumerate(prof):
        if r < 1e-6:
            if i == 0:
                c0 = H.R(*(c + n * h))
            else:
                c1 = H.R(*(c + n * h))
            continue
        rows.append([H.R(*(c + n * h + (u * math.cos(TAU * j / seg) + v * math.sin(TAU * j / seg)) * r * (1 + amp * math.cos(lobes * TAU * j / seg))))
                     for j in range(seg)])
    H.mesh(name, mat, rows, True, c0, c1, sub)


def gem(H, name, c, n, r):
    H.lathe(name, "OrbStar", [(0.0, -0.004), (r, 0.0), (r * 0.85, r * 0.5), (r * 0.45, r * 0.85), (0.0, r * 0.95)], 8, 1, tuple(c), tuple(n))


# ═════════════════════════════ 부분 ═════════════════════════════

def glass(H):
    prof = [(0.0, -RG)] + [(RG * math.sin(t), -RG * math.cos(t)) for t in H.lin(0.0, math.pi, 22)[1:-1]] + [(0.0, RG)]
    H.lathe("Glass", "OrbGlass", prof, 40, 1)


def pole_caps(H):
    """위아래 극: 유리를 감싼 여섯 꽃잎 금 마개 + 꼭지(위 = 별 보석, 아래 = 물방울 보석)."""
    for s in (1, -1):
        ax = V((0, s, 0))
        prof = [(0.0, RG + 0.009)] + [(RG * math.sin(a) * 1.018, RG * math.cos(a) * 1.018) for a in (0.06, 0.12, 0.18, 0.22)] + \
               [(RG * math.sin(0.245), RG * math.cos(0.245) - 0.002)]
        lobed(H, "PoleCap", "OrbGilt", V((0, 0, 0)), ax, prof, 6, 0.16)
        H.lathe("Finial", "OrbGilt", [(0.0, RG), (0.042, RG + 0.006), (0.036, RG + 0.02), (0.018, RG + 0.03), (0.026, RG + 0.042),
                                      (0.03, RG + 0.054), (0.0, RG + 0.06)], 16, 1, (0, 0, 0), tuple(ax))
        if s > 0:
            star4(H, "PoleStar", "OrbStar", ax * (RG + 0.056), ax, V((1, 0, 0)), 0.034, 0, 0.0, 0.01)
        else:
            H.lathe("PoleDrop", "OrbStar", [(0.0, RG + 0.052), (0.016, RG + 0.06), (0.018, RG + 0.074), (0.01, RG + 0.09), (0.0, RG + 0.1)], 10, 1,
                    (0, 0, 0), tuple(ax))


def pulsar(H):
    H.lathe("Core", "OrbCore", [(0.0, -0.15)] + [(0.15 * math.sin(t), -0.15 * math.cos(t)) for t in H.lin(0.0, math.pi, 12)[1:-1]] + [(0.0, 0.15)],
            24, 1, (0, 0, 0), tuple(BEAM))
    for s in (1, -1):
        H.lathe("Beam", "OrbCore", [(0.0, 0.11), (0.048, 0.135), (0.03, 0.2), (0.016, 0.32), (0.006, 0.43), (0.0, 0.46)], 12, 1, (0, 0, 0), tuple(BEAM * s))
    # 성운 껍질(울퉁불퉁) — BEAM 축 둘레 위도 줄
    n, u, v = frame(BEAM, V((1, 0, 0)))
    rows = []
    for th in H.lin(0.0, math.pi, 14)[1:-1]:
        row = []
        for j in range(28):
            ph = TAU * j / 28
            r = 0.24 * (1 + 0.1 * math.sin(3 * ph + 2 * th) + 0.07 * math.sin(5 * th - 2 * ph + 1.0))
            row.append(H.R(*((u * math.cos(ph) + v * math.sin(ph)) * r * math.sin(th) - n * r * math.cos(th))))
        rows.append(row)
    H.mesh("Nebula", "OrbNebula", rows, True, H.R(*(-n * 0.235)), H.R(*(n * 0.235)), sub=1)
    # 나선 팔 둘(빛줄기에 수직인 판 안)
    for k in range(2):
        pts = []
        for t in H.lin(0.0, 1.0, 16):
            a = k * math.pi + 0.4 + 2.6 * t
            r = 0.19 + 0.23 * t
            pts.append(H.R(*((u * math.cos(a) + v * math.sin(a)) * r + n * (0.03 * math.sin(3 * t + k)))))
        H.tube("Arm", "OrbNebula", pts, lambda t: 0.045 * (1 - t) + 0.007, 8, 1)
    # 유리 속 별 티
    for i, (th, ph, r) in enumerate(((0.9, 0.3, 0.36), (2.1, 1.4, 0.4), (1.4, 2.6, 0.33), (0.5, 3.9, 0.42), (2.6, 4.6, 0.35), (1.7, 5.5, 0.43),
                                     (1.1, 1.9, 0.44))):
        p = V((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))) * r
        H.lathe("Speck", "OrbStar", [(0.0, -0.02), (0.011, 0.0), (0.0, 0.02)], 4, 0, tuple(p), (math.sin(i), 1.0, math.cos(i)))


def band(H, nrm):
    n, u, v = frame(nrm, D)                      # u = 만나는 자리(φ 0·180°)
    loop_mesh(H, "Band", "OrbBand", n, D, BAND)
    for s in (1, -1):
        loop_mesh(H, "Rim", "OrbGilt", n, D, [(0.582 + 0.0075 * math.cos(t), s * 0.043 + 0.0075 * math.sin(t)) for t in (TAU * i / 6 for i in range(6))])
    for i in range(48):
        phi = TAU * i / 48
        if abs((phi + 0.07) % (TAU / 12) - 0.07) < 0.07:          # 30° 자리(별·징) 근처는 비움
            continue
        rad = u * math.cos(phi) + v * math.sin(phi)
        tan = -u * math.sin(phi) + v * math.cos(phi)
        obox(H, "Tick", "OrbGilt", rad * 0.5765, tan, n, rad, 0.002, 0.0085, 0.0025)
    for k in range(12):
        phi = TAU * k / 12
        rad = u * math.cos(phi) + v * math.sin(phi)
        tan = -u * math.sin(phi) + v * math.cos(phi)
        if k in (0, 6):
            continue                                  # 죔쇠 자리
        if k % 2 == 1:
            star4(H, "BandStar", "OrbStar", rad * 0.576, rad, tan, 0.034, 0, 0.0, 0.013)
        else:
            H.lathe("Stud", "OrbGilt", [(0.0, 0.0), (0.015, 0.0), (0.013, 0.007), (0.007, 0.012), (0.0, 0.0135)], 10, 1, tuple(rad * 0.578), tuple(rad))
        if k in (3, 9):                               # 유리 받침 기둥
            H.lathe("Post", "OrbGilt", [(0.0, RG - 0.012), (0.02, RG - 0.006), (0.012, RG + 0.004), (0.011, 0.53), (0.016, 0.538), (0.0, 0.539)],
                    10, 1, (0, 0, 0), tuple(rad))


def clamps(H):
    for s in (1, -1):
        ax = D * s
        lobed(H, "Clamp", "OrbGilt", ax * 0.566, ax, [(0.0, 0.0), (0.066, 0.0), (0.074, 0.01), (0.07, 0.019), (0.052, 0.028), (0.03, 0.034), (0.0, 0.036)],
              8, 0.13)
        gem(H, "ClampGem", ax * 0.598, ax, 0.024)
        H.lathe("ClampPost", "OrbGilt", [(0.0, RG - 0.012), (0.024, RG - 0.006), (0.016, RG + 0.004), (0.014, 0.545), (0.0, 0.546)], 10, 1,
                (0, 0, 0), tuple(ax))


def build(H):
    materials(H)
    H.piece("Orbs", "Main")
    glass(H)
    pole_caps(H)
    pulsar(H)
    band(H, N1)
    band(H, N2)
    clamps(H)
