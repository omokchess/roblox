# -*- coding: utf-8 -*-
"""
mobs.py — 들판·탑 몹 넷(프레쉬룸 · 다 자란 올드룸 · 덩굴늑대 · 얼굴없는 개구리)의 블렌더 메시. (2026-12-20, 아트) 사양 = 회사/몹_사양.md 3·4절.
  양식: 맵과 같은 각진 큰 덩어리 — 모서리만 한 단 깎은 단색 덩어리. 자리·크기·각은 모두 손으로 적은 표(무작위 없음).

- 모델 공간(로블록스와 같다): 원점 = 바닥 가운데, +Y 위, -Z 정면, +X = 몹의 오른쪽. 점은 (x, y, z) 로 적고 P() 가 블렌더로 옮긴다.
- 메시 하나 = 관절 × 색, 이름 "<몹Id>__<관절>__<묶음>". 묶음 = COLORS 의 키.
- 채찍 마디(WhipR1…·WhipL1…)는 쉬는 자세에서 **곧게 +Y 로 서 있다** — 늘이기(sy)가 마디 길이 방향과 맞아야 찌그러지지 않는다.
  보기 좋게 휜 모습은 자세(IDLE)로 만든다. 미리보기 사진은 IDLE 을 먹인 것이고 같은 값이 MobRigs.luau 주석에 적힌다.
- 자세 값 = 사양 4절 채널 { x, y, z, rx, ry, rz, sx, sy, sz }, 회전 차례는 CFrame.fromOrientation(Y·X·Z).

돌리기: blender -b -P models/mobs/mobs.py -- [몹Id ...] [export] [norender] [quick]
  → models/mobs/render/<몹Id>_{front,side,three,back,joint}.png · _lineup.png(넷 다 지을 때)
  export → models/mobs/Mobs.glb + src/shared/Combat/MobRigs.luau(늘 넷 다 짓는다)
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "weapons"))
import hq as H  # noqa: E402  (축 변환 R · 단색 재질 flat · O = 이어 붙이기·GLB 내보내기)

O = H.O
OUT = os.path.join(HERE, "render")

# 묶음 이름 → (색 0~255, 로블록스 재질)
SP = "SmoothPlastic"
COLORS = {
    # 프레쉬룸
    "Cap": ((158, 92, 76), SP), "CapDark": ((126, 70, 60), SP), "Spot": ((240, 228, 200), SP), "Gill": ((206, 178, 146), SP),
    "Stem": ((234, 221, 192), SP), "Mitt": ((244, 222, 196), SP), "Husk": ((186, 158, 120), SP),
    "Dot": ((44, 34, 32), SP), "Sprout": ((126, 170, 82), SP),
    # 올드룸(프레쉬룸보다 어둡고 마른 톤 — 작은 버섯만 프레쉬룸 색 그대로)
    "OldCap": ((122, 72, 60), SP), "OldRim": ((92, 56, 49), SP), "OldSpot": ((200, 186, 152), SP), "OldStem": ((186, 170, 138), SP),
    "OldFist": ((168, 148, 118), SP), "OldHusk": ((122, 101, 77), SP), "OldGill": ((146, 122, 95), SP),
    # 덩굴늑대
    "Fur": ((92, 82, 75), SP), "FurDark": ((62, 55, 53), SP), "FurPale": ((132, 119, 104), SP),
    "Vine": ((72, 104, 52), SP), "VineDark": ((50, 76, 42), SP), "Leaf": ((124, 158, 72), SP),
    "Glint": ((196, 226, 136), "Neon"), "Nose": ((32, 28, 30), SP), "Tooth": ((222, 214, 192), SP),
    # 얼굴없는 개구리
    "Skin": ((114, 130, 74), SP), "SkinDark": ((84, 100, 56), SP), "Belly": ((184, 178, 132), SP),
    "Mud": ((70, 70, 53), SP), "MudWet": ((89, 89, 67), SP), "Stone": ((132, 132, 126), SP), "Reed": ((138, 152, 74), SP),
}
# 사양 4절의 관절 이름(빠지거나 남으면 멈춘다)
WANT = {
    "Freshroom": "Body Face Cap ArmR HandR ArmL HandL LegR LegL",
    "Oldroom": "Body Face Cap ArmR HandR ArmL HandL LegR LegL",
    "VineWolf": "Body Hip Neck Face Jaw Tail1 Tail2 FR1 FR2 FL1 FL2 BR1 BR2 BL1 BL2 "
                + " ".join("Whip%s%d" % (s, i) for s in "RL" for i in range(1, 6)),
    "FacelessFrog": "Body Face Throat FR1 FR2 FL1 FL2 BR1 BR2 BR3 BL1 BL2 BL3 MudR MudL",
}

# ═════════════════════════════ 모양 도구(점 = 로블록스 모델 공간) ═════════════════════════════
MOB, XF = "", Matrix()


def use(joint):
    """이 뒤에 짓는 덩어리는 이 관절에 붙는다."""
    H.HOST = "%s__%s_" % (MOB, joint)


def turned(at, rot=(0, 0, 0)):
    """이 뒤의 점을 at 둘레로 rot(도, Y·X·Z)만큼 돌린다. turned(None) = 그대로."""
    global XF
    XF = Matrix() if at is None else Matrix.Translation(at) @ euler(*rot) @ Matrix.Translation(-Vector(at))


def euler(rx, ry, rz):
    rx, ry, rz = math.radians(rx), math.radians(ry), math.radians(rz)
    return Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(rz, 4, "Z")


def P(v):
    return H.R(*(XF @ Vector(v)))


def unP(b):
    return XF.inverted() @ Vector((-b.x, b.z, b.y))


def put(bm, mat, bevel, limit=50.0):
    """모서리를 한 단 깎아 지금 관절에 쌓는다. 이미 딴 8각 모서리(45도)는 그대로 두어 큰 면이 또렷하게 남는다."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(limit)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(mat)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(mat, me)
    O.scol().objects.link(ob)
    O.PIECES.setdefault((H.HOST, mat), []).append(ob)
    return ob


def skin(mat, rows, bevel=0.05, caps=True, limit=50.0):
    """점 줄(같은 길이, 닫힌 둘레)을 이은 몸. 양 끝은 한 면으로 막는다."""
    bm = bmesh.new()
    vv = [[bm.verts.new(P(p)) for p in row] for row in rows]
    n = len(rows[0])
    for a, b in zip(vv, vv[1:]):
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    if caps:
        bm.faces.new(vv[0])
        bm.faces.new(vv[-1])
    return put(bm, mat, bevel, limit)


def eight(hw, hh, ch):
    """모서리를 딴 네모(8각) 단면."""
    c = ch * min(hw, hh)
    return [(hw, -hh + c), (hw, hh - c), (hw - c, hh), (-hw + c, hh), (-hw, hh - c), (-hw, -hh + c), (-hw + c, -hh), (hw - c, -hh)]


def loft(mat, axis, stations, ch=0.45, bevel=0.05):
    """축을 따라 늘어놓은 8각 몸. stations = [(x, y, z, 반폭, 반깊이[, 비틀기 도])].
    axis "Y" = 단면이 눕는다(폭 X · 깊이 Z), "Z" = 단면이 선다(폭 X · 높이 Y), (x,y,z) = 길을 따라 직각(폭 방향이 그 벡터)."""
    rows = []
    pts = [Vector(s[:3]) for s in stations]
    for i, s in enumerate(stations):
        if axis == "Y":
            u, v = Vector((1, 0, 0)), Vector((0, 0, 1))
        elif axis == "Z":
            u, v = Vector((1, 0, 0)), Vector((0, 1, 0))
        else:
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = Vector(axis)
            u = (u - t * u.dot(t)).normalized()
            v = t.cross(u)
        roll = math.radians(s[5]) if len(s) > 5 else 0.0
        cu, cv = u * math.cos(roll) + v * math.sin(roll), v * math.cos(roll) - u * math.sin(roll)
        rows.append([pts[i] + cu * a + cv * b for a, b in eight(s[3], s[4], ch)])
    return skin(mat, rows, bevel)


def block(mat, at, size, rot=(0, 0, 0), top=(1.0, 1.0), lean=(0.0, 0.0), bevel=0.05):
    """깎은 덩어리 하나: 윗면을 top 배로 줄이고 lean 만큼 민다(비뚤어진 상자)."""
    M = Matrix.Translation(at) @ euler(*rot)
    hx, hy, hz = (s / 2 for s in size)
    rows = []
    for y, kx, kz, dx, dz in ((-hy, 1, 1, 0, 0), (hy, top[0], top[1], lean[0], lean[1])):
        rows.append([M @ Vector((x * hx * kx + dx, y, z * hz * kz + dz)) for x, z in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    return skin(mat, rows, bevel)


def shard(mat, base, tip, w, t, side=(1, 0, 0), belly=1.15, end=0.25, bevel=0.035):
    """털 뭉치·새싹 꼴 쐐기: 밑동(폭 w, 두께 t) → 조금 부푼 허리 → 뭉툭한 끝. side = 폭 방향."""
    a, b = Vector(base), Vector(tip)
    d = (b - a).normalized()
    s = Vector(side)
    s = (s - d * s.dot(d)).normalized()
    n = d.cross(s)
    rows = []
    for k, kw, kt in ((0, 1, 1), (0.42, belly, 0.95), (1, end, end)):
        c = a.lerp(b, k)
        rows.append([c + s * (x * w * kw / 2) + n * (y * t * kt / 2) for x, y in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    return skin(mat, rows, bevel)


def leaf(mat, base, tip, w, up=(0, 1, 0), fold=0.12):
    """접힌 잎 한 장(두께 있음): 밑 → 넓은 허리 → 끝, 가운데 골이 낮다."""
    a, b = Vector(base), Vector(tip)
    d = (b - a).normalized()
    u = Vector(up)
    u = (u - d * u.dot(d)).normalized()
    s = d.cross(u)
    rim = [a]
    for k, kw in ((0.30, 0.46), (0.68, 0.42)):
        rim.append(a.lerp(b, k) + s * w * kw + u * fold)
    rim.append(b)
    for k, kw in ((0.68, 0.42), (0.30, 0.46)):
        rim.append(a.lerp(b, k) - s * w * kw + u * fold)
    bm = bmesh.new()
    vs = [bm.verts.new(P(p)) for p in rim]
    m = a.lerp(b, 0.5)
    top, bot = bm.verts.new(P(m)), bm.verts.new(P(m - u * 0.08))
    for j in range(6):
        bm.faces.new((vs[j], vs[(j + 1) % 6], top))
        bm.faces.new((vs[(j + 1) % 6], vs[j], bot))
    return put(bm, mat, 0)


def tube(mat, pts, r, sides=6):
    """각진 덩굴 한 가닥. r = 수 또는 (처음, 끝)."""
    r0, r1 = r if isinstance(r, tuple) else (r, r)
    rows, cap = O.tube_rows([Vector(p) for p in pts], lambda t: r0 + (r1 - r0) * t, sides, False)
    return skin(mat, rows, 0)


def tree_of(obs):
    vs, fs = [], []
    for ob in obs:
        k = len(vs)
        vs += [v.co.copy() for v in ob.data.vertices]
        fs += [[k + i for i in p.vertices] for p in ob.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


def hit(tree, src, dst):
    """src 에서 dst 쪽으로 쏜 줄이 처음 닿는 곳(모델 공간 자리, 바깥 방향). 안 닿으면 None."""
    a, b = P(src), P(dst)
    loc, nor, _, _ = tree.ray_cast(a, (b - a).normalized())
    if loc is None:
        return None, None
    return unP(loc), (unP(loc + nor) - unP(loc)).normalized()


def coil(mat, on, c, n, r, sink=0.6, steps=16, sides=6):
    """몸(on)을 한 바퀴 감은 덩굴 고리: c 를 지나고 n 에 직각인 면 안에서 겉을 따라간다. 끝이 없어 '감긴' 것으로만 보인다."""
    tree = tree_of(on)
    c, n = Vector(c), Vector(n).normalized()
    u = n.cross(Vector((0, 1, 0)) if abs(n.y) < 0.8 else Vector((1, 0, 0))).normalized()
    v = n.cross(u)
    dirs = [u * math.cos(k * math.tau / steps) + v * math.sin(k * math.tau / steps) for k in range(steps)]
    pts = []
    for d in dirs:
        p, _ = hit(tree, c + d * 4, c)
        assert p is not None, "덩굴 고리가 몸에 안 닿는다 %s" % (tuple(c),)
        pts.append(p + d * r * (1 - sink))
    rows = []
    for k in range(steps):
        t = (pts[(k + 1) % steps] - pts[k - 1]).normalized()
        out = (dirs[k] - t * dirs[k].dot(t)).normalized()
        b = t.cross(out)
        rr = r * (1.0 + 0.1 * math.sin(k * 2.4))     # 굵기가 고르지 않은 덩굴
        rows.append([pts[k] + (out * math.cos(a) + b * math.sin(a)) * rr for a in (i * math.tau / sides for i in range(sides))])
    return skin(mat, rows + rows[:1], 0, caps=False)


def wind(mat, on, a, b, turns, r, start=0.0, sink=0.35, sides=5):
    """a→b 축을 따라 몸(on) 겉을 감고 올라가는 덩굴 한 가닥. 양 끝은 가늘어져 겉에 눕는다(박히지 않는다)."""
    tree = tree_of(on)
    a, b = Vector(a), Vector(b)
    t = (b - a).normalized()
    u = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.8 else Vector((1, 0, 0))).normalized()
    v = t.cross(u)
    n = max(8, int(turns * 9))
    rows = []
    pts, outs = [], []
    for k in range(n + 1):
        ang = math.radians(start) + turns * math.tau * k / n
        d = u * math.cos(ang) + v * math.sin(ang)
        c = a.lerp(b, k / n)
        p, _ = hit(tree, c + d * 3, c)
        assert p is not None, "덩굴이 몸에 안 닿는다 %s" % (tuple(c),)
        rr = r * min(1.0, 0.3 + 0.7 * min(k, n - k) / 2.0)
        pts.append((p + d * rr * (1 - sink), rr))
        outs.append(d)
    for k in range(n + 1):
        t = (pts[min(k + 1, n)][0] - pts[max(k - 1, 0)][0]).normalized()
        out = (outs[k] - t * outs[k].dot(t)).normalized()
        q = t.cross(out)
        rows.append([pts[k][0] + (out * math.cos(g) + q * math.sin(g)) * pts[k][1] for g in (i * math.tau / sides for i in range(sides))])
    return skin(mat, rows, 0)


def drape(mat, on, axis, cols, steps=7):
    """몸(on)의 윤곽을 그대로 따라 덮은 진흙 한 겹. axis = 안쪽 축의 (y, z), 각 0 = 위, 90 = 정면, 180 = 아래.
    cols = [(x, 시작 각, 끝 각, 두께)] 왼쪽 → 오른쪽(손으로 정한 들쭉날쭉한 아랫단). 두께 0 = 겉에 묻힌 가장자리. 아래로 갈수록 두껍다."""
    tree = tree_of(on)
    rows = []
    for i in range(steps + 1):
        row = []
        for x, t0, t1, th in cols:
            k = min(1.0, i / (steps - 1))
            a = math.radians(t0 + (t1 - t0) * k)
            d, c = Vector((0, math.cos(a), -math.sin(a))), Vector((x, axis[0], axis[1]))
            p, _ = hit(tree, c + d * 5, c)
            assert p is not None, "진흙이 몸에 안 닿는다 x %.2f" % x
            edge = i == 0 or i == steps or th == 0
            row.append(p + d * (-0.07 if edge else th * (0.75 + 0.6 * k)))
        rows.append(row)
    for _ in range(2):      # 녹아내린 듯 이웃끼리 한 번씩 섞는다(가장자리는 그대로)
        rows = [[p if i in (0, steps) or j in (0, len(cols) - 1) else p * 0.5 + (rows[i - 1][j] + rows[i + 1][j] + row[j - 1] + row[j + 1]) * 0.125
                 for j, p in enumerate(row)] for i, row in enumerate(rows)]
    bm = bmesh.new()
    vv = [[bm.verts.new(P(p)) for p in row] for row in rows]
    for a, b in zip(vv, vv[1:]):
        for j in range(len(cols) - 1):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    ob = put(bm, mat, 0)
    mid = ob.data.polygons[len(ob.data.polygons) // 2]
    if mid.normal.dot(mid.center - P((cols[len(cols) // 2][0], axis[0], axis[1]))) < 0:     # 열린 껍질이라 바깥을 손수 맞춘다
        ob.data.flip_normals()
    return ob


def drip(mat, top, ln, w, neck, bead, deep=0.8):
    """흘러내리다 끝이 굵게 맺힌 자락 하나: 넓은 밑동 → 가는 목 → 맺힌 방울."""
    x, y, z = top
    loft(mat, "Y", [(x, y + 0.14, z + 0.06, w * 0.8, w * 0.5), (x, y - ln * 0.08, z, w, w * deep * 0.7, 6), (x + 0.02, y - ln * 0.48, z, neck, neck * deep, 10),
                    (x + 0.02, y - ln * 0.82, z, bead, bead * 0.9, 16), (x + 0.02, y - ln, z, bead * 0.55, bead * 0.5, 20)], 0.55, 0.0)


def splat(mat, on, src, dst, rim, thick):
    """겉에 튀어 붙은 덩이: rim = 둘레 점까지의 길이(고르게 돌아가며, 제각각)."""
    p, n = hit(tree_of(on), src, dst)
    M = Matrix.Translation(p) @ Vector((0, 1, 0)).rotation_difference(n).to_matrix().to_4x4()
    ang = [k * math.tau / len(rim) for k in range(len(rim))]
    return skin(mat, [[M @ Vector((math.cos(a) * q * k, y, math.sin(a) * q * k)) for a, q in zip(ang, rim)]
                      for y, k in ((-thick * 1.6, 1.08), (thick * 0.35, 1.0), (thick, 0.62))], 0.0)


def petals(mat, c, r0, r1, table, t, belly=1.0, end=0.45, bevel=0.04):
    """가운데 c 둘레에 돌려 붙인 장: table = [(방위 도, 폭, 끝이 오르내리는 높이)], 방위 0 = 정면, 시계 방향."""
    c = Vector(c)
    for az, w, rise in table:
        a = math.radians(az)
        d = Vector((math.sin(a), 0, -math.cos(a)))
        shard(mat, c + d * r0, c + d * r1 + Vector((0, rise, 0)), w, t, (math.cos(a), 0, math.sin(a)), belly, end, bevel)


def plate(mat, on, src, dst, size, spin=0.0, thick=0.1, bevel=0.035, top=0.86):
    """겉면에 납작하게 붙은 네모 판: src→dst 줄이 닿는 면에 눕힌다."""
    p, n = hit(tree_of(on), src, dst)
    q = Vector((0, 1, 0)).rotation_difference(n).to_matrix().to_4x4()
    M = Matrix.Translation(p) @ q @ euler(0, spin, 0)
    hx, hz = size[0] / 2, size[1] / 2
    rows = [[M @ Vector((x * hx * k, y, z * hz * k)) for x, z in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for y, k in ((-thick, 1.0), (thick * 0.55, 1.0), (thick, top))]
    return skin(mat, rows, bevel)


# ═════════════════════════════ 프레쉬룸 ═════════════════════════════

# 관절 시험(히트 앤 런): 앞으로 몸을 던지며 오른손을 쭉 내민다 — 올드룸도 같은 값을 쓴다(모션을 같이 쓰는지 확인)
ROOM_TEST = {"Root": (0, 0, 0, -6), "Body": (0, 0, 0, -22, 14, 0), "Face": (0, 0, 0, 16, -10, 0), "Cap": (0, 0.04, 0, -10, 0, 8), "ArmR": (0, 0, 0, 96, 0, -10),
             "HandR": (0, 0, 0, 30, 0, 0, 12, 12, 12), "ArmL": (0, 0, 0, -62, 0, -26), "HandL": (0, 0, 0, -20), "LegR": (0, 0, 0, 34), "LegL": (0, 0, 0, -40)}


def sprout(base, h, tilt, la, lb):
    """새순 하나: 휜 줄기 + 크기가 다른 떡잎 둘. tilt = 줄기 끝이 기우는 (x, z), la·lb = 잎 길이."""
    b = Vector(base)
    top = b + Vector((tilt[0], h, tilt[1]))
    tube("Sprout", [b - Vector((0, 0.08, 0)), b.lerp(top, 0.5) + Vector((tilt[0] * -0.3, 0.02, 0)), top], (0.085, 0.06), 5)
    leaf("Sprout", top - Vector((0, 0.03, 0)), top + Vector((la, la * 0.50, -0.12)), la * 0.95, fold=0.10)
    leaf("Sprout", top - Vector((0, 0.03, 0)), top + Vector((-lb, lb * 0.80, 0.10)), lb * 0.95, fold=0.10)


def freshroom():
    joints = [
        ("Body", None, (0.0, 0.95, 0.0)),
        ("Face", "Body", (0.03, 2.08, 0.02)),
        ("Cap", "Face", (0.05, 2.80, 0.08)),
        ("ArmR", "Body", (0.66, 1.90, -0.02)),
        ("HandR", "ArmR", (1.20, 1.36, -0.14)),
        ("ArmL", "Body", (-0.62, 1.86, -0.02)),
        ("HandL", "ArmL", (-1.16, 1.26, -0.10)),
        ("LegR", None, (0.40, 0.92, 0.0)),
        ("LegL", None, (-0.42, 0.92, 0.02)),
    ]
    # 몸통: 배가 앞으로 나온 배(열매) 꼴
    use("Body")
    body = loft("Stem", "Y", [(0.00, 0.62, 0.04, 0.56, 0.50), (0.00, 0.92, 0.00, 0.86, 0.78), (0.03, 1.40, -0.07, 0.93, 0.88),
                              (0.05, 1.88, -0.02, 0.74, 0.70), (0.04, 2.24, 0.02, 0.54, 0.52)], 0.42, 0.07)
    # 갓 태어나며 찢고 나온 껍질이 엉덩이에 기저귀처럼 남았다 — 높이가 제각각인 여섯 쪽
    loft("Husk", "Y", [(0, 0.56, 0.04, 0.60, 0.55), (0, 0.74, 0.02, 0.86, 0.78), (0, 1.00, 0.00, 0.97, 0.90)], 0.42, 0.05)
    petals("Husk", (0, 0.80, 0), 0.84, 1.04, ((8, 0.72, 0.54), (68, 0.60, 0.38), (122, 0.74, 0.66), (184, 0.66, 0.42), (238, 0.62, 0.72), (304, 0.78, 0.40)), 0.20)
    # 목깃(버섯 치마): 앞의 큰 장 하나가 턱받이처럼 처진다
    petals("Gill", (0.04, 2.12, 0), 0.46, 0.98, ((-4, 0.80, -0.40), (58, 0.63, -0.28), (112, 0.59, -0.38), (172, 0.70, -0.30), (232, 0.61, -0.40), (296, 0.61, -0.26)), 0.16, 1.1, 0.80, 0.035)

    # 얼굴: 눈은 낮고 멀게(아기 비율), 오른눈이 조금 높다
    use("Face")
    loft("Stem", "Y", [(0.03, 1.98, 0.02, 0.52, 0.50), (0.03, 2.26, -0.04, 0.76, 0.72), (0.03, 2.66, -0.04, 0.80, 0.76), (0.05, 3.02, 0.04, 0.62, 0.60)], 0.40, 0.07)
    block("Dot", (0.37, 2.50, -0.795), (0.18, 0.25, 0.10), (0, 0, 4), (0.9, 1), bevel=0.03)
    block("Dot", (-0.31, 2.46, -0.795), (0.17, 0.23, 0.10), (0, 0, -3), (0.9, 1), bevel=0.03)

    # 갓: 손으로 딴 11각 테두리(한쪽이 처진다), 앞이 들리고 왼쪽으로 기운다 — 위에서 봐도 눈이 보인다
    use("Cap")
    turned((0.05, 2.80, 0.08), (13, 0, 8))
    rim = [(0.48, -1.60, 0.06), (1.26, -1.22, 0.00), (1.64, -0.42, -0.05), (1.58, 0.56, -0.02), (1.02, 1.34, 0.05), (0.10, 1.60, 0.02),
           (-0.84, 1.42, -0.06), (-1.50, 0.78, -0.14), (-1.70, -0.14, -0.12), (-1.30, -1.08, -0.02), (-0.48, -1.56, 0.06)]

    def ring(y, k, dx=0.0, dz=0.0, wave=1.0):
        return [(0.05 + x * k + dx, 2.80 + y + dy * wave, 0.08 + z * k + dz) for x, z, dy in rim]
    cap = skin("Cap", [ring(-0.10, 0.88), ring(0.00, 0.98), ring(0.32, 1.0), ring(0.74, 0.74, 0.05, 0.03, 0.6), ring(1.00, 0.36, 0.14, 0.08, 0.2)], 0.07)
    skin("Gill", [ring(-0.27, 0.46, 0, 0, 0.3), ring(-0.15, 0.80), ring(-0.06, 0.84)], 0.04)
    petals("Gill", (0.05, 2.57, 0.08), 0.66, 1.26, [((k + 0.3) * 360 / 14, 0.15, 0.09) for k in range(14)], 0.10, 1.0, 0.7, 0.0)     # 갓 밑 주름
    # 네모 점: 큰 것 둘 · 중간 셋 · 작은 것 넷 (방위 0 = 정면, 시계 방향 / 높이 / 크기 / 비틀기)
    c = Vector((0.12, 2.70, 0.10))
    for az, el, w, h, spin in ((-22, 38, 0.74, 0.62, 12), (128, 40, 0.70, 0.76, -16), (52, 30, 0.50, 0.44, 24), (222, 44, 0.52, 0.48, 8),
                               (-82, 34, 0.46, 0.56, -10), (30, 66, 0.40, 0.36, 30), (172, 24, 0.30, 0.28, 10), (84, 14, 0.28, 0.24, -8), (-52, 13, 0.30, 0.24, 6),
                               (268, 16, 0.26, 0.26, 20)):
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
        plate("Spot", [cap], c + d * 4, c, (w, h), spin, 0.09)
    sprout((1.30, 3.12, -0.30), 0.46, (0.14, -0.04), 0.60, 0.46)
    turned(None)

    # 팔: 짧고 가는 팔 끝에 벙어리장갑 같은 손 — 오른손이 조금 크다
    for s, top, mid, wr, k in ((1, (0.56, 2.00, 0.0), (0.94, 1.76, -0.06), (1.20, 1.34, -0.14), 1.0),
                               (-1, (-0.54, 1.96, 0.0), (-0.90, 1.70, -0.04), (-1.16, 1.24, -0.10), 0.92)):
        sd = "R" if s > 0 else "L"
        use("Arm" + sd)
        loft("Stem", (0, 0, 1), [top + (0.25, 0.25), mid + (0.25, 0.24), wr + (0.21, 0.20)], 0.42, 0.05)
        use("Hand" + sd)
        x, y, z = wr
        loft("Mitt", "Y", [(x - 0.02 * s, y + 0.12, z, 0.23, 0.23), (x + 0.05 * s, y - 0.12, z - 0.04, 0.42 * k, 0.40 * k, 6 * s),
                           (x + 0.10 * s, y - 0.46, z - 0.08, 0.54 * k, 0.50 * k, 10 * s), (x + 0.08 * s, y - 0.74, z - 0.06, 0.38 * k, 0.36 * k, 12 * s)], 0.45, 0.08)

    # 다리: 짧고 통통, 안짱다리
    for s, x, z, ry in ((1, 0.40, 0.00, 16), (-1, -0.42, 0.04, -10)):
        use("Leg" + ("R" if s > 0 else "L"))
        loft("Stem", "Y", [(x, 1.02, z, 0.34, 0.36), (x + 0.03 * s, 0.60, z, 0.33, 0.35), (x + 0.05 * s, 0.22, z - 0.04, 0.38, 0.42)], 0.5, 0.05)
        block("Husk", (x + 0.06 * s, 0.17, z - 0.16), (0.86, 0.34, 1.06), (0, ry, 0), (0.80, 0.74), (0, 0.10), 0.07)
    use("LegL")
    sprout((-0.62, 0.26, -0.52), 0.24, (-0.08, -0.06), 0.36, 0.28)

    idle = {"Body": (0, 0, 0, -3), "Face": (0, 0, 0, 2, 8, -5), "ArmR": (0, 0, 0, 46, 0, -4), "HandR": (0, 0, 0, 24, 0, 0),
            "ArmL": (0, 0, 0, -6, 0, -8), "HandL": (0, 0, 0, 10)}
    return 3.8, joints, idle, ROOM_TEST


# ═════════════════════════════ 올드룸(다 자란 프레쉬룸 — 관절 이름이 같아 모션을 같이 쓴다) ═════════════════════════════

def mini(base, h, k, tilt):
    """새순이 있던 자리에 돋은 작은 버섯(프레쉬룸 색 그대로). k = 갓 반지름, tilt = (rx, rz)."""
    keep = XF.copy()
    turned(base, (tilt[0], 0, tilt[1]))
    x, y, z = base
    loft("Stem", "Y", [(x, y - 0.14, z, k * 0.42, k * 0.42), (x, y + h * 0.5, z, k * 0.34, k * 0.34, 12), (x, y + h, z, k * 0.38, k * 0.38, 20)], 0.5, 0.0)
    loft("Cap", "Y", [(x, y + h - 0.04, z, k * 0.92, k * 0.88, 8), (x, y + h + k * 0.28, z, k, k * 0.96, 8), (x + 0.02, y + h + k * 0.72, z, k * 0.66, k * 0.62, 8), (x + 0.03, y + h + k * 0.90, z, k * 0.28, k * 0.28, 8)], 0.6, 0.0)
    globals()["XF"] = keep


def oldroom():
    joints = [
        ("Body", None, (0.0, 1.45, 0.28)),
        ("Face", "Body", (0.0, 3.50, -0.50)),
        ("Cap", "Face", (0.0, 4.48, -0.50)),
        ("ArmR", "Body", (1.10, 3.55, 0.02)),
        ("HandR", "ArmR", (2.02, 1.98, -0.42)),
        ("ArmL", "Body", (-1.06, 3.42, 0.06)),
        ("HandL", "ArmL", (-1.98, 1.80, -0.26)),
        ("LegR", None, (0.60, 1.35, 0.26)),
        ("LegL", None, (-0.62, 1.35, 0.32)),
    ]
    # 몸통: 가는 허리 → 넓은 어깨, 어깨가 앞으로 굽고 등이 솟았다
    use("Body")
    loft("OldStem", "Y", [(0.00, 0.95, 0.32, 0.72, 0.64), (0.00, 1.50, 0.32, 0.96, 0.84), (0.04, 2.25, 0.36, 0.90, 0.82), (0.04, 3.05, 0.30, 1.24, 1.00),
                          (0.02, 3.70, 0.06, 1.22, 0.96), (0.00, 4.15, -0.22, 0.74, 0.66)], 0.42, 0.08)
    loft("OldStem", "Y", [(0.06, 2.45, 1.00, 0.56, 0.30), (0.10, 3.15, 1.16, 0.92, 0.62), (0.08, 3.85, 0.92, 0.82, 0.64), (0.04, 4.32, 0.44, 0.44, 0.40)], 0.42, 0.07)     # 굽은 등
    # 나무껍질처럼 갈라진 결: 길이가 다른 긴 골
    for b, t, w in (((0.36, 2.96, -0.66), (0.22, 1.40, -0.52), 0.34), ((-0.34, 2.70, -0.62), (-0.42, 1.62, -0.48), 0.26), ((0.14, 3.50, 1.74), (0.10, 1.90, 1.20), 0.42),
                    ((-0.50, 3.30, 1.66), (-0.40, 2.30, 1.18), 0.28), ((0.88, 2.70, 0.50), (0.90, 1.60, 0.46), 0.28), ((-0.88, 2.50, 0.40), (-0.92, 1.70, 0.44), 0.30)):
        side = (1, 0, 0) if abs(b[0]) < 0.7 else (0, 0, 1)
        shard("OldHusk", b, t, w, 0.20, side, 1.15, 0.4, 0.035)
    # 허리에 남은 마른 껍질과 어깨를 덮은 해진 목깃
    loft("OldHusk", "Y", [(0, 0.86, 0.32, 0.74, 0.66), (0, 1.12, 0.32, 0.98, 0.86), (0, 1.42, 0.32, 1.08, 0.96)], 0.42, 0.06)
    petals("OldHusk", (0, 1.22, 0.32), 0.92, 1.20, ((-14, 0.86, 0.36), (48, 0.66, 0.60), (106, 0.74, 0.30), (160, 0.80, 0.66), (216, 0.70, 0.34), (274, 0.84, 0.52), (318, 0.50, 0.74)), 0.24)
    petals("OldGill", (0, 4.16, 0.02), 0.60, 1.52, ((44, 0.80, -0.86), (84, 0.84, -0.50), (276, 0.84, -0.54), (314, 0.74, -0.80)), 0.20, 1.1, 0.66, 0.045)
    petals("OldGill", (0.04, 4.10, 0.50), 0.70, 1.62, ((122, 0.86, -0.96), (164, 0.94, -0.62), (202, 0.90, -1.12), (240, 0.84, -0.72)), 0.20, 1.1, 0.66, 0.045)

    # 얼굴: 앞으로 내민 머리, 갓 그늘 속 작은 눈, 무거운 눈두덩, 수염처럼 처진 목깃
    use("Face")
    loft("OldStem", "Y", [(0.0, 3.12, -0.66, 0.54, 0.50), (0.0, 3.42, -0.84, 0.80, 0.72), (0.0, 3.98, -0.86, 0.86, 0.78), (0.0, 4.62, -0.62, 0.66, 0.62)], 0.40, 0.08)
    for s, dy in ((1, 0.02), (-1, -0.03)):
        block("Dot", (0.33 * s, 3.74 + dy, -1.60), (0.15, 0.15, 0.10), (0, 0, 6 * s), bevel=0.025)
        block("OldHusk", (0.36 * s, 3.93 + dy, -1.60), (0.62, 0.20, 0.30), (-10, -8 * s, -15 * s), (0.8, 0.7), bevel=0.04)
        shard("OldGill", (0.12 * s, 3.58, -1.54), (0.62 * s, 2.82 - 0.10 * s, -1.42), 0.42, 0.20, (1, 0.5 * s, 0), 1.15, 0.35, 0.04)
    shard("OldGill", (0.02, 3.44, -1.46), (-0.06, 2.50, -1.34), 0.46, 0.22, (1, 0, 0), 1.15, 0.4, 0.04)

    # 갓: 세 층이 어긋나게 겹치고 가장자리가 제각각 처진다. 정면은 이가 빠져 들려 있어 눈이 내다보인다
    use("Cap")
    at = Vector((0.0, 4.48, -0.50))
    turned(at, (7, 0, -5))
    rim = [(0.10, -2.05, 0.34), (1.10, -2.16, 0.06), (2.02, -1.50, -0.18), (2.62, -0.40, -0.06), (2.50, 0.85, -0.30), (1.62, 2.06, -0.10), (0.40, 2.62, -0.26),
           (-0.95, 2.44, -0.08), (-2.10, 1.60, -0.34), (-2.68, 0.36, -0.14), (-2.42, -0.95, -0.38), (-1.20, -2.00, -0.02)]

    def tier(mat, dx, dz, spin, table):
        M = Matrix.Rotation(math.radians(spin), 3, "Y")
        return skin(mat, [[at + Vector((dx, y + dy * w, dz)) + M @ Vector((x * k, 0, z * k)) for x, z, dy in rim] for y, k, w in table], 0.07)
    low = tier("OldRim", 0.0, 0.10, 0, ((-0.50, 0.90, 1.0), (-0.42, 0.98, 1.0), (-0.10, 1.0, 1.0), (0.30, 0.76, 0.6), (0.46, 0.50, 0.2)))
    mid = tier("OldCap", 0.12, 0.16, 100, ((0.10, 0.66, 0.5), (0.16, 0.74, 0.6), (0.42, 0.75, 0.6), (0.78, 0.54, 0.4), (0.90, 0.34, 0.2)))
    top = tier("OldCap", -0.12, 0.06, 215, ((0.72, 0.40, 0.2), (0.78, 0.47, 0.3), (1.02, 0.47, 0.3), (1.38, 0.30, 0.2), (1.50, 0.14, 0.1)))
    tier("OldGill", 0.0, 0.10, 0, ((-0.44, 0.36, 0.3), (-0.56, 0.80, 1.0), (-0.44, 0.86, 1.0)))
    petals("OldGill", at + Vector((0, -0.56, 0.1)), 0.9, 2.0, [((k + 0.4) * 360 / 16, 0.20, 0.0) for k in range(16)], 0.14, 1.0, 0.7, 0.0)
    # 바랜 네모 점: 층마다 크기가 다르다 (방위 / 높이 / 폭 / 깊이 / 비틀기)
    c = at + Vector((0, -0.3, 0.1))
    for az, el, w, h, spin in ((-30, 24, 1.00, 0.78, 10), (92, 20, 0.84, 0.94, -14), (150, 22, 1.06, 0.82, 22), (236, 18, 0.80, 0.92, -8), (8, 50, 0.60, 0.48, 16), (112, 57, 0.46, 0.50, -20),
                               (200, 57, 0.52, 0.46, 12), (-70, 56, 0.42, 0.40, 28), (40, 74, 0.46, 0.40, 10), (24, 12, 0.40, 0.32, -10), (-62, 10, 0.44, 0.36, 8), (122, 10, 0.36, 0.40, 14), (190, 10, 0.42, 0.34, -12)):
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
        plate("OldSpot", [low, mid, top], c + d * 6, c, (w, h), spin, 0.11, 0.04)
    for base, h, k, tilt in (((2.02, 4.52, -1.18), 0.44, 0.40, (-12, -22)), ((1.56, 4.62, -1.60), 0.28, 0.27, (-26, -6)), ((2.24, 4.50, -0.66), 0.24, 0.23, (6, -34))):
        mini(base, h, k, tilt)
    turned(None)

    # 팔: 몸통보다 굵고 아래로 갈수록 무겁다 — 주먹이 땅에 닿을 듯하다
    for sd, s, sh, m1, m2, wr, k in (("R", 1, (0.92, 3.68, 0.02), (1.52, 3.12, -0.10), (1.94, 2.44, -0.32), (2.02, 1.90, -0.42), 1.0),
                                     ("L", -1, (-0.88, 3.54, 0.06), (-1.48, 2.96, 0.00), (-1.90, 2.28, -0.16), (-1.98, 1.72, -0.26), 0.94)):
        use("Arm" + sd)
        loft("OldStem", (0, 0, 1), [sh + (0.50, 0.46), m1 + (0.62, 0.58), m2 + (0.68, 0.64), wr + (0.50, 0.46)], 0.42, 0.08)
        V = Vector
        shard("OldHusk", V(m1) + V((0.34 * s, 0.50, -0.20)), V(m2) + V((0.64 * s, -0.10, -0.12)), 0.50, 0.20, (0, 0, 1), 1.15, 0.45, 0.04)
        shard("OldHusk", V(m1) + V((0.10 * s, 0.10, 0.58)), V(wr) + V((0.16 * s, 0.10, 0.56)), 0.42, 0.18, (1, 0, 0), 1.1, 0.4, 0.04)
        use("Hand" + sd)
        x, y, z = wr
        loft("OldFist", "Y", [(x, y + 0.26, z, 0.46, 0.44), (x + 0.02 * s, y - 0.16, z - 0.02, 0.72 * k, 0.70 * k, 5 * s), (x + 0.06 * s, y - 0.86, z - 0.08, 0.86 * k, 0.86 * k, 9 * s),
                              (x + 0.04 * s, y - 1.48, z - 0.06, 0.70 * k, 0.70 * k, 12 * s), (x + 0.02 * s, y - 1.66, z - 0.04, 0.46 * k, 0.46 * k, 12 * s)], 0.42, 0.08)
        block("OldFist", (x - 0.46 * s, y - 0.78, z - 0.78 * k), (0.50, 0.86, 0.42), (-8, 14 * s, 14 * s), (0.75, 0.8), bevel=0.08)                # 엄지 같은 혹
        block("OldHusk", (x + 0.14 * s, y - 0.36, z - 0.58 * k), (1.02, 0.40, 0.50), (20, -8 * s, 10 * s), (0.84, 0.6), (0.06 * s, 0.04), 0.06)       # 주먹 위 굳은 껍질

    # 다리: 짧은 밑동이 뿌리처럼 갈라져 땅을 움켜쥔다
    for sd, s, x, z, roots in (("R", 1, 0.60, 0.26, ((-24, 0.46, 1.24), (22, 0.42, 1.06), (78, 0.40, 0.96), (142, 0.42, 0.84), (212, 0.34, 0.66))),
                               ("L", -1, -0.62, 0.32, ((14, 0.44, 1.10), (-34, 0.46, 1.22), (-88, 0.36, 0.92), (-150, 0.44, 0.90), (152, 0.32, 0.62)))):
        use("Leg" + sd)
        loft("OldStem", "Y", [(x, 1.52, z, 0.46, 0.48), (x + 0.05 * s, 0.92, z, 0.46, 0.48), (x + 0.10 * s, 0.34, z - 0.06, 0.58, 0.60)], 0.42, 0.06)
        for az, w, ln in roots:
            a = math.radians(az)
            d = Vector((math.sin(a), 0, -math.cos(a)))
            c = Vector((x + 0.10 * s, 0.0, z - 0.06))
            shard("OldHusk", c + d * 0.30 + Vector((0, 0.44, 0)), c + d * ln + Vector((0, 0.09, 0)), w, 0.44, (math.cos(a), 0, math.sin(a)), 1.0, 0.34, 0.05)
    use("LegL")
    mini((-0.98, 0.34, -0.52), 0.30, 0.27, (-10, 16))
    mini((-0.62, 0.30, -0.66), 0.18, 0.18, (-22, -8))

    idle = {"Body": (0, 0, 0, -4), "Face": (0, 0, 0, 3, 8, 4), "ArmR": (0, 0, 0, 10, 0, 4), "HandR": (0, 0, 0, 4), "ArmL": (0, 0, 0, -4, 0, -3), "HandL": (0, 0, 0, 6)}
    return 6.2, joints, idle, ROOM_TEST


# ═════════════════════════════ 덩굴늑대 ═════════════════════════════
WHIP = 0.72     # 채찍 마디 길이
WHIP_R = (0.21, 0.18, 0.155, 0.13, 0.105, 0.04)


def whip(side, x, y, z, leaves):
    """등에서 솟는 채찍 덩굴 — 마디 다섯, 쉬는 자세는 곧은 +Y. 마디마다 밑에 옹이(꺾여도 틈이 안 보인다)."""
    s = 1 if side == "R" else -1
    for i in range(5):
        use("Whip%s%d" % (side, i + 1))
        y0, r0, r1 = y + WHIP * i, WHIP_R[i], WHIP_R[i + 1]
        k = r0 * (1.36, 1.24, 1.34, 1.22, 1.34)[i]
        loft("VineDark", "Y", [(x, y0 - k * 0.95, z, k * 0.55, k * 0.55, 20 * i), (x, y0 - k * 0.2, z, k, k, 20 * i + 10), (x, y0 + k * 0.45, z, k * 0.9, k * 0.9, 20 * i + 20),
                               (x, y0 + k * 0.95, z, k * 0.5, k * 0.5, 20 * i + 30)], 0.5, 0.0)
        bend = 0.035 * (1 if i % 2 else -1) * s
        if i < 4:
            loft("Vine", "Y", [(x, y0 - 0.02, z, r0, r0), (x + bend, y0 + WHIP * 0.5, z + bend * 0.6, (r0 + r1) / 2, (r0 + r1) / 2, 18), (x, y0 + WHIP + 0.04, z, r1, r1, 36)], 0.55, 0.0)
        else:   # 끝마디: 오므린 새순
            loft("Vine", "Y", [(x, y0 - 0.02, z, r0, r0), (x + bend, y0 + 0.26, z, 0.09, 0.09, 10), (x, y0 + 0.50, z, 0.17, 0.15, 20), (x - bend, y0 + 0.74, z, 0.14, 0.12, 30),
                               (x - bend * 2, y0 + 1.00, z, 0.03, 0.03, 40)], 0.5, 0.0)
        for h, dx, dy, dz, w in leaves.get(i + 1, ()):
            b = Vector((x, y0 + h, z))
            leaf("Leaf", b, b + Vector((dx, dy, dz)), w)


def wolf_leg(up, dn, pts, sizes, knee, paw, rot, coils=()):
    """다리 하나: pts = 위마디 점 셋 + 아래마디 점 셋, sizes = 반폭·반깊이, knee = 꺾이는 자리, paw = 발 가운데."""
    use(up)
    upper = loft("Fur", (1, 0, 0), [p + q for p, q in zip(pts[:3], sizes[:3])], 0.5, 0.05)
    use(dn)
    k = sizes[2][0] * 1.22
    loft("Fur", (1, 0, 0), [(knee[0], knee[1] + k * 0.95, knee[2], k * 0.55, k * 0.6), (knee[0], knee[1] + k * 0.2, knee[2], k, k * 1.1),
                            (knee[0], knee[1] - k * 0.8, knee[2], k * 0.75, k * 0.85)], 0.5, 0.0)
    lower = loft("FurDark", (1, 0, 0), [p + q for p, q in zip(pts[3:], sizes[3:])], 0.5, 0.04)
    M = Matrix.Translation(paw) @ euler(*rot)
    block("FurDark", M @ Vector((0, 0, 0.06)), (0.44, 0.30, 0.50), rot, (0.8, 0.7), (0, 0.06), 0.05)
    for dx, dz, ln in ((-0.15, -0.22, 0.30), (0.0, -0.29, 0.34), (0.15, -0.21, 0.30)):
        block("FurDark", M @ Vector((dx, -0.03, dz)), (0.145, 0.24, ln), rot, (0.8, 0.7), (0, 0.04), 0.03)
    return upper, lower


def vine_wolf():
    wr, wl = (0.40, 3.30, -0.30), (-0.36, 3.28, 0.14)
    joints = [
        ("Body", None, (0.0, 2.45, -0.40)),
        ("Hip", "Body", (0.0, 2.52, 0.55)),
        ("Neck", "Body", (0.0, 2.78, -1.28)),
        ("Face", "Neck", (0.0, 2.62, -1.98)),
        ("Jaw", "Face", (0.0, 2.24, -2.16)),
        ("Tail1", "Hip", (0.0, 2.52, 1.74)),
        ("Tail2", "Tail1", (0.12, 1.74, 2.30)),
        ("FR1", None, (0.52, 2.42, -1.05)),
        ("FR2", "FR1", (0.74, 1.38, -0.86)),
        ("FL1", None, (-0.52, 2.36, -0.96)),
        ("FL2", "FL1", (-0.76, 1.46, -0.52)),
        ("BR1", None, (0.46, 2.36, 1.28)),
        ("BR2", "BR1", (0.70, 1.36, 0.84)),
        ("BL1", None, (-0.46, 2.36, 1.32)),
        ("BL2", "BL1", (-0.70, 1.40, 1.04)),
    ]
    for sd, (x, y, z) in (("R", wr), ("L", wl)):
        for i in range(5):
            joints.append(("Whip%s%d" % (sd, i + 1), "Body" if i == 0 else "Whip%s%d" % (sd, i), (x, y + WHIP * i, z)))

    # ── 가슴: 깊고 좁은 흉곽 → 홀쭉한 허리
    use("Body")
    chest = loft("Fur", "Z", [(0.02, 2.66, -1.62, 0.40, 0.46), (0.02, 2.42, -1.20, 0.66, 0.82), (0.00, 2.44, -0.55, 0.70, 0.82),
                              (-0.02, 2.56, 0.15, 0.54, 0.54), (0.0, 2.60, 0.78, 0.40, 0.36)], 0.5, 0.06)
    loft("FurPale", "Z", [(0.0, 2.10, -1.70, 0.26, 0.28), (0.0, 1.84, -1.28, 0.38, 0.36), (0.0, 1.80, -0.60, 0.36, 0.28), (0.0, 2.08, -0.02, 0.22, 0.16)], 0.5, 0.05)   # 가슴털
    # 등줄기 털: 어깨 혹이 가장 높고 뒤로 눕는다(밑동, 끝, 폭, 두께)
    for b, t, w, th in (((0.04, 3.02, -1.36), (0.06, 3.48, -0.72), 0.62, 0.34), ((-0.26, 2.98, -1.10), (-0.40, 3.34, -0.46), 0.46, 0.30),
                        ((0.30, 2.96, -1.06), (0.44, 3.30, -0.52), 0.40, 0.28), ((0.0, 3.04, -0.62), (-0.04, 3.36, 0.06), 0.50, 0.28),
                        ((0.06, 2.96, 0.00), (0.04, 3.16, 0.62), 0.42, 0.24)):
        shard("FurDark", b, t, w, th)
    # 옆구리·가슴 털 층
    for b, t, w, th, sd in (((0.60, 2.72, -0.92), (0.78, 2.16, -0.28), 0.44, 0.22, (0, 0, 1)), ((-0.60, 2.74, -0.80), (-0.78, 2.22, -0.14), 0.46, 0.22, (0, 0, 1)),
                            ((0.50, 2.50, -0.36), (0.62, 2.02, 0.22), 0.34, 0.18, (0, 0, 1)), ((-0.50, 2.46, -0.30), (-0.58, 1.96, 0.18), 0.32, 0.18, (0, 0, 1)),
                            ((0.0, 2.26, -1.66), (0.02, 1.44, -1.50), 0.42, 0.30, (1, 0, 0)), ((0.20, 1.86, -1.30), (0.24, 1.34, -0.98), 0.28, 0.22, (1, 0, 0)),
                            ((-0.16, 1.76, -0.96), (-0.20, 1.34, -0.60), 0.28, 0.20, (1, 0, 0))):
        shard("Fur" if abs(b[0]) > 0.4 else "FurPale", b, t, w, th, sd)
    # 몸통 덩굴: 엇갈려 감긴 고리 넷 + 등의 매듭(채찍이 여기서 솟는다)
    coil("Vine", [chest], (0, 2.48, -0.52), (0.10, 0.34, 1.0), 0.17)
    coil("VineDark", [chest], (0, 2.50, -0.18), (-0.16, -0.40, 1.0), 0.145)
    coil("Vine", [chest], (0, 2.56, 0.20), (0.10, 0.16, 1.0), 0.16)
    coil("VineDark", [chest], (0, 2.58, 0.52), (-0.12, -0.10, 1.0), 0.12)
    tube("Vine", [(0.62, 2.98, -0.66), (0.46, 3.22, -0.44), (0.12, 3.32, -0.16), (-0.24, 3.28, 0.02), (-0.50, 3.02, 0.30)], (0.17, 0.15))
    tube("VineDark", [(-0.58, 2.98, -0.28), (-0.42, 3.20, -0.02), (-0.10, 3.30, 0.02), (0.22, 3.30, -0.24), (0.46, 3.14, -0.02), (0.54, 2.90, 0.16)], (0.15, 0.13))
    block("VineDark", (wr[0], wr[1] - 0.14, wr[2]), (0.56, 0.34, 0.56), (8, 20, -8), (0.72, 0.72), bevel=0.06)
    block("VineDark", (wl[0], wl[1] - 0.14, wl[2]), (0.50, 0.32, 0.52), (-6, 35, 8), (0.72, 0.72), bevel=0.06)
    for b, t, w in (((0.62, 2.86, -0.56), (1.16, 2.98, -0.94), 0.44), ((-0.56, 2.80, 0.16), (-1.10, 2.66, 0.54), 0.46), ((-0.08, 3.34, -0.10), (-0.04, 3.74, -0.62), 0.42),
                    ((0.50, 2.30, 0.24), (1.00, 2.04, 0.62), 0.40)):
        leaf("Leaf", b, t, w)

    # ── 엉덩이
    use("Hip")
    hip = loft("Fur", "Z", [(0.0, 2.58, 0.30, 0.38, 0.34), (0.0, 2.54, 0.82, 0.46, 0.42), (0.02, 2.44, 1.34, 0.58, 0.54), (0.0, 2.44, 1.86, 0.36, 0.36)], 0.5, 0.06)
    for b, t, w, th in (((0.0, 2.84, 0.62), (0.04, 3.08, 1.22), 0.42, 0.24), ((-0.10, 2.86, 1.12), (-0.14, 2.98, 1.78), 0.46, 0.26), ((0.24, 2.76, 1.28), (0.34, 2.74, 1.92), 0.36, 0.24)):
        shard("FurDark", b, t, w, th)
    coil("Vine", [hip], (0, 2.50, 1.02), (0.14, -0.30, 1.0), 0.14)
    leaf("Leaf", (-0.44, 2.72, 0.98), (-0.96, 2.86, 1.40), 0.42)

    # ── 목: 앞으로 숙인 목에 갈기
    use("Neck")
    neck = loft("Fur", (1, 0, 0), [(0.0, 2.70, -1.10, 0.46, 0.56), (0.0, 2.72, -1.60, 0.46, 0.52), (0.0, 2.60, -2.12, 0.38, 0.42)], 0.5, 0.05)
    for b, t, w, th, sd in (((0.02, 3.04, -1.92), (0.04, 3.46, -1.26), 0.58, 0.32, (1, 0, 0)), ((0.28, 2.94, -1.96), (0.62, 3.14, -1.36), 0.44, 0.28, (1, 0.4, 0)),
                            ((-0.28, 2.96, -1.90), (-0.66, 3.08, -1.28), 0.46, 0.28, (1, -0.4, 0)), ((0.36, 2.66, -1.94), (0.78, 2.50, -1.38), 0.46, 0.26, (0, 1, 0)),
                            ((-0.36, 2.62, -1.96), (-0.74, 2.40, -1.42), 0.42, 0.26, (0, 1, 0)), ((0.26, 2.36, -1.90), (0.46, 1.92, -1.50), 0.40, 0.26, (1, 0, 0.6)),
                            ((-0.24, 2.34, -1.88), (-0.40, 1.86, -1.56), 0.38, 0.26, (1, 0, -0.6))):
        shard("FurDark" if b[1] > 2.8 else "Fur", b, t, w, th, sd)
    coil("Vine", [neck], (0, 2.68, -1.72), (0.22, -0.20, 1.0), 0.16, 0.2)
    leaf("Leaf", (0.40, 2.92, -1.74), (0.92, 3.18, -2.02), 0.42)

    # ── 머리: 낮게 숙인 이마 · 긴 주둥이 · 한쪽 귀가 꺾였다
    use("Face")
    loft("Fur", "Z", [(0.0, 2.60, -1.90, 0.40, 0.38), (0.0, 2.58, -2.24, 0.52, 0.42), (0.0, 2.50, -2.62, 0.42, 0.34), (0.0, 2.42, -2.80, 0.28, 0.24)], 0.45, 0.05)
    loft("FurPale", "Z", [(0.0, 2.38, -2.56, 0.30, 0.22), (0.0, 2.34, -2.92, 0.235, 0.18), (0.0, 2.30, -3.26, 0.19, 0.145)], 0.4, 0.04)
    block("Nose", (0.0, 2.41, -3.26), (0.24, 0.17, 0.18), (-8, 0, 0), (0.8, 0.8), bevel=0.04)
    loft("FurDark", "Z", [(0.0, 2.84, -1.96, 0.20, 0.14), (0.0, 2.86, -2.34, 0.20, 0.12), (0.0, 2.60, -2.86, 0.11, 0.08)], 0.4, 0.04)      # 이마 → 콧등 줄
    for s, dy in ((1, 0.02), (-1, -0.02)):
        block("Glint", (0.335 * s, 2.585 + dy, -2.665), (0.23, 0.105, 0.14), (0, -24 * s, 16 * s), bevel=0.02)
        block("FurDark", (0.33 * s, 2.70 + dy, -2.60), (0.36, 0.12, 0.30), (-14, -20 * s, 14 * s), (0.8, 0.8), bevel=0.03)                # 처진 눈두덩
        shard("Fur", (0.40 * s, 2.50, -2.22), (0.74 * s, 2.22, -1.84), 0.36, 0.22, (0, 1, 0.3))                                         # 볼털
        block("Tooth", (0.125 * s, 2.155, -3.12), (0.07, 0.16, 0.08), (180, 0, 0), (0.45, 0.45), bevel=0.012)
    shard("FurDark", (0.32, 2.84, -2.22), (0.66, 3.60, -2.06), 0.44, 0.19, (1, 0, -0.35), 1.1, 0.2)                                     # 선 귀
    shard("FurDark", (-0.32, 2.84, -2.22), (-0.66, 3.22, -2.10), 0.44, 0.19, (1, 0, 0.35), 1.1, 0.80)                                   # 꺾인 귀
    shard("FurDark", (-0.64, 3.19, -2.10), (-1.04, 2.92, -2.24), 0.34, 0.16, (1, 1, 0.5), 1.0, 0.25)
    use("Jaw")
    loft("FurPale", "Z", [(0.0, 2.20, -2.12, 0.26, 0.15), (0.0, 2.12, -2.66, 0.20, 0.10), (0.0, 2.10, -3.14, 0.15, 0.08)], 0.4, 0.035)
    block("Nose", (0.0, 2.205, -2.78), (0.24, 0.05, 0.66), (0, 0, 0), (0.8, 0.9), bevel=0.012)                                          # 입속(어두운 판)
    for s in (1, -1):
        block("Tooth", (0.10 * s, 2.20, -3.06), (0.06, 0.12, 0.07), (0, 0, 0), (0.45, 0.45), bevel=0.01)
    shard("FurPale", (0.0, 2.10, -2.50), (0.03, 1.80, -2.36), 0.24, 0.18, (1, 0, 0))                                                     # 턱수염

    # ── 꼬리: 힘없이 처진다
    use("Tail1")
    t1 = loft("Fur", (1, 0, 0), [(0.0, 2.56, 1.62, 0.17, 0.18), (0.06, 2.30, 2.04, 0.24, 0.25), (0.12, 1.70, 2.32, 0.22, 0.23)], 0.5, 0.04)
    shard("FurDark", (0.04, 2.46, 2.00), (0.10, 1.92, 2.62), 0.38, 0.22)
    wind("VineDark", [t1], (0.05, 2.34, 1.96), (0.11, 1.86, 2.24), 1.8, 0.09, 40)
    use("Tail2")
    loft("Fur", (1, 0, 0), [(0.12, 1.86, 2.28, 0.20, 0.20), (0.16, 1.36, 2.48, 0.28, 0.27), (0.12, 0.92, 2.62, 0.17, 0.18), (0.06, 0.62, 2.80, 0.05, 0.06)], 0.5, 0.04)
    shard("FurDark", (0.16, 1.66, 2.46), (0.14, 0.98, 2.88), 0.36, 0.20)

    # ── 다리: 오른앞발은 버티고, 왼앞발은 묶여서 발끝으로 짧게 디딘다
    front = [(0.33, 0.44), (0.27, 0.32), (0.19, 0.21), (0.17, 0.19), (0.135, 0.15), (0.15, 0.16)]
    back = [(0.27, 0.50), (0.27, 0.42), (0.18, 0.21), (0.17, 0.19), (0.13, 0.15), (0.14, 0.16)]
    u, d = wolf_leg("FR1", "FR2", [(0.50, 2.74, -1.14), (0.66, 2.04, -1.06), (0.74, 1.36, -0.86), (0.74, 1.40, -0.86), (0.76, 0.76, -1.14), (0.76, 0.28, -1.22)],
                    front, (0.74, 1.38, -0.86), (0.77, 0.15, -1.36), (0, -5, 0))
    use("FR1")
    shard("FurDark", (0.74, 2.46, -1.00), (0.90, 1.80, -0.62), 0.46, 0.20, (0, 0, 1))
    use("FR2")
    wind("Vine", [d], (0.75, 1.14, -0.97), (0.76, 0.52, -1.17), 1.7, 0.085, 100)
    u, d = wolf_leg("FL1", "FL2", [(-0.50, 2.68, -1.06), (-0.68, 2.04, -0.84), (-0.76, 1.44, -0.52), (-0.76, 1.48, -0.52), (-0.76, 1.02, -1.02), (-0.74, 0.46, -1.02)],
                    front, (-0.76, 1.46, -0.52), (-0.74, 0.35, -1.06), (-34, 6, 0))
    use("FL1")
    shard("FurDark", (-0.74, 2.42, -0.86), (-0.92, 1.84, -0.42), 0.46, 0.20, (0, 0, 1))
    wind("Vine", [u], (-0.60, 2.24, -0.92), (-0.74, 1.62, -0.62), 1.6, 0.115, 200)
    use("FL2")
    wind("Vine", [d], (-0.76, 1.20, -0.84), (-0.75, 0.56, -1.02), 3.2, 0.125, 0)            # 묶인 앞다리: 두 가닥이 겹겹이 엇갈린다
    wind("VineDark", [d], (-0.75, 0.50, -1.02), (-0.76, 1.12, -0.92), 2.2, 0.115, 160, 0.1)
    tube("Vine", [(-0.92, 0.84, -1.00), (-1.10, 0.66, -0.92), (-1.14, 0.34, -0.80), (-1.06, 0.10, -0.62), (-1.14, 0.08, -0.36)], (0.085, 0.05), 5)           # 늘어진 끝
    leaf("Leaf", (-1.12, 0.46, -0.84), (-1.54, 0.64, -1.06), 0.38)
    for sd, dz, dx in (("R", 0.0, 0.0), ("L", 0.22, 0.0)):
        s = 1 if sd == "R" else -1
        kz = 0.84 if s > 0 else 1.04
        ky = 1.36 if s > 0 else 1.40
        u, d = wolf_leg("B%s1" % sd, "B%s2" % sd,
                        [(0.42 * s, 2.62, 1.34 + dz * 0.2), (0.62 * s, 2.02, 1.18 + dz * 0.6), (0.70 * s, ky - 0.02, kz), (0.70 * s, ky + 0.02, kz), (0.71 * s, 0.86, 1.56 + dz),
                         (0.71 * s, 0.28, 1.40 + dz)], back, (0.70 * s, ky, kz), (0.72 * s, 0.15, 1.26 + dz), (0, -6 * s, 0))
        use("B%s1" % sd)
        shard("FurDark", (0.64 * s, 2.40, 1.30 + dz * 0.3), (0.82 * s, 1.72, 1.66 + dz * 0.5), 0.50, 0.20, (0, 0.3, 1))
        use("B%s2" % sd)
        shard("FurDark", (0.71 * s, 1.14, 1.46 + dz), (0.72 * s, 0.94, 1.86 + dz), 0.22, 0.18, (1, 0, 0))                                 # 뒤꿈치 털
        if s > 0:
            wind("Vine", [d], (0.71, 0.92, 1.50), (0.71, 0.42, 1.45), 1.6, 0.08, 60)
        else:
            use("BL1")
            wind("VineDark", [u], (-0.56, 2.16, 1.28), (-0.68, 1.60, 1.14), 1.5, 0.11, 0)

    whip("R", *wr, {1: [(0.44, 0.52, 0.22, 0.10, 0.40)], 2: [(0.50, -0.52, 0.24, -0.16, 0.40)], 4: [(0.26, 0.46, 0.24, -0.12, 0.34)]})
    whip("L", *wl, {1: [(0.50, -0.54, 0.18, 0.14, 0.42)], 3: [(0.18, 0.48, 0.24, 0.14, 0.36), (0.52, -0.44, 0.22, -0.12, 0.34)]})

    idle = {"Body": (0, 0, 0, 0, 0, 3), "Neck": (0, 0, 0, -6, -6, 0), "Face": (0, 0, 0, 8, -6, -5), "Jaw": (0, 0, 0, -6),
            "Tail1": (0, 0, 0, 0, 0, 6), "Tail2": (0, 0, 0, 14, 0, 4),
            "WhipR1": (0, 0, 0, 8, 0, -44), "WhipR2": (0, 0, 0, 4, 0, -14), "WhipR3": (0, 0, 0, -10, 0, 30), "WhipR4": (0, 0, 0, -22, 0, 38), "WhipR5": (0, 0, 0, -34, 0, 34),
            "WhipL1": (0, 0, 0, 26, 0, 34), "WhipL2": (0, 0, 0, 10, 0, 18), "WhipL3": (0, 0, 0, -24, 0, -8), "WhipL4": (0, 0, 0, -46, 0, -22), "WhipL5": (0, 0, 0, -50, 0, -24)}
    # 덩굴 채찍: 두 가닥을 앞으로 뻗고 마디 길이를 2배로
    test = {"Body": (0, -0.12, 0.1, 4), "Neck": (0, 0, 0, 14), "Face": (0, 0, 0, 10), "Jaw": (0, 0, 0, -32), "Hip": (0, 0, 0, -8), "Tail1": (0, 0, 0, 40), "Tail2": (0, 0, 0, 30),
            "FR1": (0, 0, 0, 22), "FR2": (0, 0, 0, -34), "BR1": (0, 0, 0, -26), "BR2": (0, 0, 0, 30), "BL1": (0, 0, 0, 20), "BL2": (0, 0, 0, -24), "FL1": (0, 0, 0, -14), "FL2": (0, 0, 0, 20),
            "WhipR1": (0, 0, 0, -38, 0, -12, 0, 100), "WhipR2": (0, 0, 0, -44, 0, 4, 0, 100), "WhipR3": (0, 0, 0, -30, 0, 6, 0, 100), "WhipR4": (0, 0, 0, 10, 0, 0, 0, 100), "WhipR5": (0, 0, 0, 24, 0, 0, 0, 100),
            "WhipL1": (0, 0, 0, -20, 0, 24, 0, 100), "WhipL2": (0, 0, 0, -56, 0, -10, 0, 100), "WhipL3": (0, 0, 0, -50, 0, -4, 0, 100), "WhipL4": (0, 0, 0, 16, 0, 0, 0, 100), "WhipL5": (0, 0, 0, 30, 0, 0, 0, 100)}
    return 3.4, joints, idle, test


# ═════════════════════════════ 얼굴없는 개구리 ═════════════════════════════

def frog():
    joints = [
        ("Body", None, (0.0, 1.05, 0.75)),
        ("Face", "Body", (0.0, 2.00, -0.62)),
        ("Throat", "Face", (0.0, 1.72, -0.92)),
        ("MudR", "Face", (1.36, 2.30, -1.46)),
        ("MudL", "Face", (-1.36, 2.26, -1.30)),
        ("FR1", None, (1.16, 1.62, -0.72)),
        ("FR2", "FR1", (1.90, 1.04, -0.50)),
        ("FL1", None, (-1.16, 1.58, -0.68)),
        ("FL2", "FL1", (-1.88, 1.02, -0.40)),
        ("BR1", None, (0.98, 1.08, 1.30)),
        ("BR2", "BR1", (1.88, 1.36, 0.22)),
        ("BR3", "BR2", (1.72, 0.36, 1.56)),
        ("BL1", None, (-0.98, 1.08, 1.30)),
        ("BL2", "BL1", (-1.92, 1.30, 0.34)),
        ("BL3", "BL2", (-1.76, 0.36, 1.66)),
    ]
    # ── 몸통: 넓고 납작, 어깨가 높고 엉덩이가 처진다
    use("Body")
    body = loft("Skin", "Z", [(0.0, 1.86, -1.00, 1.00, 0.66), (0.0, 1.66, -0.50, 1.34, 0.98), (0.03, 1.46, 0.35, 1.50, 1.02), (0.0, 1.14, 1.15, 1.26, 0.84),
                              (0.0, 0.84, 1.80, 0.72, 0.46)], 0.5, 0.08)
    loft("Belly", "Z", [(0.0, 1.46, -1.16, 0.80, 0.44), (0.0, 1.06, -0.70, 1.08, 0.56), (0.0, 0.80, 0.20, 1.16, 0.46), (0.0, 0.62, 1.20, 0.86, 0.34)], 0.5, 0.06)
    # 등 사마귀: 큰 것 둘 · 중간 · 작은 것
    for src, w, spin, th in (((-0.74, 5, 0.50), 0.58, 20, 0.17), ((-1.10, 5, 0.12), 0.36, 48, 0.13), ((-0.50, 5, 0.02), 0.28, 8, 0.10), ((1.06, 5, 0.96), 0.44, -12, 0.15),
                             ((1.18, 4, 0.50), 0.28, 22, 0.11), ((0.24, 5, -0.36), 0.32, 30, 0.11), ((-0.40, 5, 1.42), 0.40, -20, 0.13), ((0.24, 5, 1.36), 0.24, 10, 0.09)):
        plate("SkinDark", [body], src, (src[0] * 0.6, 1.2, src[2]), (w, w * 0.9), spin, th, 0.05, 0.62)
    splat("Mud", [body], (-0.92, 5, -0.34), (-0.60, 1.4, -0.34), (0.46, 0.30, 0.40, 0.26, 0.44, 0.34, 0.24), 0.13)        # 왼 어깨에 튄 덩이
    # 등에 얹힌 늪바닥: 진흙 턱 + 납작한 돌 셋 + 늪풀
    plate("Mud", [body], (0.34, 5, 0.44), (0.30, 1.2, 0.44), (1.30, 1.10), 14, 0.16, 0.06)
    block("Stone", (0.46, 2.66, 0.40), (0.92, 0.28, 0.74), (-14, 24, -9), (0.82, 0.78), (0.04, 0.02), 0.06)
    block("Stone", (0.28, 2.88, 0.46), (0.58, 0.22, 0.50), (-9, -14, 4), (0.80, 0.80), (-0.03, 0.0), 0.05)
    block("Stone", (-0.36, 2.32, 0.98), (0.56, 0.22, 0.46), (-24, 40, 4), (0.78, 0.78), bevel=0.05)
    for b, t, w in (((-0.14, 2.40, 0.30), (-0.40, 3.36, 0.16), 0.25), ((-0.02, 2.42, 0.44), (-0.08, 3.60, 0.68), 0.27), ((-0.26, 2.38, 0.46), (-0.74, 3.06, 0.72), 0.24),
                    ((0.88, 2.28, 0.72), (1.08, 3.06, 0.96), 0.24), ((0.98, 2.24, 0.60), (1.42, 2.80, 0.62), 0.22)):
        shard("Reed", b, t, w, 0.11, (1, 0, 0.5), 1.2, 0.15, 0.015)

    # ── 머리: 넓고 납작한 주둥이가 앞으로 낮게 나오고, 눈이 있을 자리에 혹 둘이 솟는다
    use("Face")
    skull = [loft("Skin", "Z", [(0.0, 1.98, -0.42, 1.04, 0.62), (0.0, 2.00, -0.95, 1.42, 0.62), (0.0, 1.86, -1.60, 1.46, 0.50), (0.0, 1.74, -2.16, 1.22, 0.36), (0.0, 1.68, -2.46, 0.86, 0.22)], 0.45, 0.06),
             loft("Skin", "Y", [(0.80, 2.28, -1.02, 0.54, 0.58), (0.84, 2.74, -1.02, 0.50, 0.52, 8), (0.86, 3.06, -1.00, 0.30, 0.32, 16)], 0.5, 0.05),
             loft("Skin", "Y", [(-0.80, 2.24, -1.02, 0.54, 0.58), (-0.84, 2.64, -1.02, 0.49, 0.52, -10), (-0.87, 2.92, -1.00, 0.30, 0.32, -18)], 0.5, 0.05)]
    # 얼굴 진흙: 그 윤곽을 그대로 따라 덮은 한 겹 — 아랫단은 손으로 정한 들쭉날쭉(x, 시작 각, 끝 각, 두께)
    axis = (1.80, -1.20)
    drape("Mud", skull, axis, ((-1.34, 6, 80, 0), (-1.26, -12, 88, 0.12), (-1.13, -34, 100, 0.15), (-0.98, -40, 112, 0.17), (-0.80, -42, 114, 0.18), (-0.62, -40, 106, 0.17), (-0.44, -30, 92, 0.17),
                               (-0.22, 6, 86, 0.16), (0.02, 14, 88, 0.16), (0.24, 4, 100, 0.18), (0.44, -32, 114, 0.20), (0.62, -42, 116, 0.20), (0.80, -44, 104, 0.18), (0.98, -42, 92, 0.17),
                               (1.13, -36, 88, 0.15), (1.26, -12, 92, 0.12), (1.34, 6, 78, 0)), 11)
    drape("MudWet", skull, axis, ((-0.24, 60, 70, 0), (-0.08, 50, 80, 0.22), (0.14, 38, 90, 0.27), (0.36, 22, 96, 0.29), (0.58, 6, 86, 0.29), (0.80, -8, 68, 0.28), (0.96, -10, 48, 0.25), (1.08, 2, 30, 0)), 9)      # 덜 마른 윗겹(같은 계열, 조금 밝게)
    drip("Mud", (0.52, 1.64, -2.30), 1.02, 0.30, 0.12, 0.18)        # 턱 밑까지 길게
    drip("Mud", (-0.80, 1.74, -2.24), 0.54, 0.36, 0.21, 0.24)       # 짧고 굵게
    # 양옆에 매달린 진흙(흔들리는 덩이)
    for sd, s, y, z, w, ln, k in (("R", 1, 2.02, -1.46, 0.46, 0.34, 0.15), ("L", -1, 1.98, -1.30, 0.34, 0.74, 0.12)):
        use("Mud" + sd)
        loft("Mud", "Y", [(1.42 * s, y - 0.40, z, 0.10, w * 0.42), (1.46 * s, y - 0.18, z, 0.15, w * 0.72), (1.42 * s, y + 0.10, z + 0.02, 0.14, w * 0.62), (1.27 * s, y + 0.36, z + 0.06, 0.08, w * 0.30)], 0.6, 0.0)
        drip("Mud", (1.46 * s, y - 0.36, z - 0.10 * s), ln, k * 1.5, k * 0.8, k, 1.0)

    # ── 목 주머니
    use("Throat")
    loft("Belly", "Y", [(0.0, 1.06, -1.22, 0.46, 0.30), (0.0, 1.22, -1.30, 0.78, 0.50), (0.0, 1.50, -1.32, 0.88, 0.56), (0.0, 1.80, -1.22, 0.74, 0.46)], 0.45, 0.07)

    # ── 앞다리: 안짱으로 버틴 짧은 팔, 뭉툭한 발가락 넷
    for sd, s, sh, mid, el, wr, hand, ry in (
            ("R", 1, (0.98, 1.78, -0.72), (1.48, 1.54, -0.64), (1.90, 1.04, -0.50), (1.84, 0.58, -0.86), (1.74, 0.20, -1.14), 14),
            ("L", -1, (-0.98, 1.74, -0.68), (-1.48, 1.50, -0.58), (-1.88, 1.02, -0.40), (-1.88, 0.56, -0.66), (-1.82, 0.20, -0.88), -22)):
        use("F%s1" % sd)
        loft("Skin", (0, 0, 1), [sh + (0.46, 0.44), mid + (0.42, 0.38), el + (0.28, 0.27)], 0.5, 0.06)
        block("SkinDark", (mid[0] + 0.06 * s, mid[1] + 0.30, mid[2]), (0.50, 0.24, 0.48), (0, 0, -36 * s), (0.7, 0.7), bevel=0.05)
        use("F%s2" % sd)
        arm = loft("Skin", (0, 0, 1), [(el[0], el[1] + 0.24, el[2], 0.18, 0.18), (el[0], el[1] + 0.02, el[2] + 0.02, 0.33, 0.31), wr + (0.25, 0.23), hand + (0.23, 0.21)], 0.5, 0.05)
        if s > 0:
            splat("Mud", [arm], (2.9, 1.9, -2.2), (1.87, 0.84, -0.66), (0.34, 0.20, 0.28, 0.18, 0.36, 0.24), 0.10)          # 오른 앞다리에 튄 덩이
        M = Matrix.Translation((hand[0], 0.13, hand[2])) @ euler(0, ry, 0)
        block("SkinDark", M @ Vector((0, 0.02, -0.06)), (0.62, 0.26, 0.52), (0, ry, 0), (0.7, 0.7), (0, 0.06), 0.05)
        for a, ln in ((-50, 0.38), (-16, 0.50), (17, 0.48), (52, 0.34)):
            d = Matrix.Rotation(math.radians(a), 3, "Y") @ Vector((0, 0, -1))
            shard("SkinDark", M @ (d * 0.16), M @ (d * (0.16 + ln) + Vector((0, -0.03, 0))), 0.16, 0.14, (math.cos(math.radians(a + ry)), 0, -math.sin(math.radians(a + ry))), 1.0, 1.45, 0.035)

    # ── 뒷다리: 크게 접혀 무릎이 옆으로 솟는다, 왼쪽이 조금 벌어졌다
    for sd, s, hp, mid, kn, sn, an, toe, ry in (
            ("R", 1, (0.92, 1.10, 1.36), (1.50, 1.34, 0.92), (1.88, 1.36, 0.22), (1.86, 0.86, 0.94), (1.72, 0.36, 1.56), (1.94, 0.14, 0.62), -10),
            ("L", -1, (-0.92, 1.10, 1.36), (-1.52, 1.30, 0.98), (-1.92, 1.30, 0.34), (-1.88, 0.84, 1.04), (-1.76, 0.36, 1.66), (-2.00, 0.14, 0.72), 14)):
        use("B%s1" % sd)
        loft("Skin", (0, 1, 0), [hp + (0.62, 0.52), mid + (0.68, 0.50), kn + (0.38, 0.32)], 0.5, 0.07)
        for dx, dy, dz, w in ((0.12, 0.60, 0.02, 0.44), (0.36, 0.44, -0.42, 0.28)):
            block("SkinDark", (mid[0] + dx * s, mid[1] + dy, mid[2] + dz), (w, 0.20, w * 0.9), (-8, 30, -20 * s), (0.7, 0.7), bevel=0.04)
        use("B%s2" % sd)
        loft("Skin", (0, 1, 0), [(kn[0], kn[1], kn[2] - 0.30, 0.22, 0.18), (kn[0], kn[1] - 0.02, kn[2] - 0.02, 0.43, 0.36), sn + (0.36, 0.30), an + (0.20, 0.19)], 0.5, 0.06)
        use("B%s3" % sd)
        loft("SkinDark", (1, 0, 0), [(an[0], an[1] + 0.04, an[2] + 0.22, 0.14, 0.14), (an[0], an[1], an[2], 0.26, 0.24), (toe[0] - 0.06 * s, 0.20, toe[2] + 0.30, 0.27, 0.16), (toe[0], 0.13, toe[2], 0.32, 0.12)], 0.5, 0.05)
        M = Matrix.Translation(toe) @ euler(0, ry, 0)
        for a, ln in ((-34, 0.66), (-6, 0.84), (24, 0.66)):
            d = Matrix.Rotation(math.radians(a), 3, "Y") @ Vector((0, 0, -1))
            shard("SkinDark", M @ (d * 0.04), M @ (d * ln + Vector((0, -0.04, 0))), 0.19, 0.14, (math.cos(math.radians(a + ry)), 0, -math.sin(math.radians(a + ry))), 1.0, 1.45, 0.035)
        shard("Skin", M @ Vector((0, -0.02, 0.10)), M @ Vector((0.02, -0.07, -0.56)), 0.34, 0.07, M.to_3x3() @ Vector((1, 0, 0)), 1.5, 2.3, 0.0)

    idle = {"Face": (0, 0, 0, 3, -5, 2), "Throat": (0, 0, 0, 0, 0, 0, 6, 6, 8), "MudR": (0, 0, 0, 0, 0, 2), "MudL": (0, 0, 0, 0, 0, -2)}
    # 덮치기 직전: 몸을 낮추고 목을 부풀린 채 뒷다리가 펴지기 시작한다
    test = {"Root": (0, 0.0, 0.0, 14), "Body": (0, -0.10, 0.06, 6), "Face": (0, 0, 0, 12), "Throat": (0, 0, 0, 0, 0, 0, 34, 46, 30), "MudR": (0, 0, 0, -10, 0, 22), "MudL": (0, 0, 0, -10, 0, -22),
            "FR1": (0, 0, 0, 24, 0, 14), "FR2": (0, 0, 0, -20), "FL1": (0, 0, 0, 24, 0, -14), "FL2": (0, 0, 0, -20),
            "BR1": (0, 0, 0, -40), "BR2": (0, 0, 0, 22), "BR3": (0, 0, 0, 4), "BL1": (0, 0, 0, -40), "BL2": (0, 0, 0, 22), "BL3": (0, 0, 0, 4)}
    return 3.4, joints, idle, test


BUILD = {"Freshroom": freshroom, "Oldroom": oldroom, "VineWolf": vine_wolf, "FacelessFrog": frog}


# ═════════════════════════════ 조립 · 자세 ═════════════════════════════

def bounds(obs):
    """로블록스 모델 공간의 경계 상자(가장 작은 점, 가장 큰 점)."""
    lo, hi = H.bbox(obs)
    return Vector((-hi.x, lo.z, lo.y)), Vector((-lo.x, hi.z, hi.y))


def build(mid):
    global MOB
    MOB = mid
    turned(None)
    height, joints, idle, test = BUILD[mid]()
    names = [j[0] for j in joints]
    assert sorted(names) == sorted(WANT[mid].split()), "관절 이름이 사양과 다르다: %s" % (set(names) ^ set(WANT[mid].split()))
    for i, (n, parent, _) in enumerate(joints):
        assert parent is None or parent in names[:i], "부모가 먼저 와야 한다: %s" % n
    parts = []
    for (host, mat), obs in sorted(O.PIECES.items(), key=lambda kv: (names.index(kv[0][0].split("__")[1].rstrip("_")), kv[0][1])):
        ob = O.dress(O.join(obs, "%s_%s" % (host, mat)), mat, 50 if mat.startswith("Mud") else 12)     # 진흙만 매끈하게, 나머지는 각진 면
        parts.append((host.split("__")[1].rstrip("_"), mat, ob))
    O.PIECES.clear()
    assert {p[0] for p in parts} == set(names), "부품 없는 관절: %s" % (set(names) - {p[0] for p in parts})
    count = [O.tris(p[2]) for p in parts]
    lo, hi = bounds([p[2] for p in parts if not p[0].startswith("Whip")])
    print("%s  부품 %d  삼각형 %d (가장 큰 메시 %d)  X %.2f~%.2f  Y %.2f~%.2f  Z %.2f~%.2f (채찍 빼고)" % (
        mid, len(parts), sum(count), max(count), lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
    assert max(count) <= 5000 and sum(count) <= 20000, "삼각형이 너무 많다"
    return {"id": mid, "height": height, "joints": joints, "parts": parts, "idle": idle, "test": test}


B2R = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))     # 로블록스 ↔ 블렌더(자기 자신의 역)


def pose(mob, chan, at=(0, 0, 0), turn=0.0):
    """사양 4절 채널 규칙 그대로: 자리 = 부모 공간 더하기, 회전 = 관절 자리에서, 늘이기 = 자기 부품 + 자식의 붙는 자리."""
    def c(n):
        v = tuple(chan.get(n, ())) + (0,) * 9
        return Vector(v[:3]), euler(*v[3:6]), Vector((1 + v[6] / 100, 1 + v[7] / 100, 1 + v[8] / 100))
    off, rot, _ = c("Root")
    base = Matrix.Translation(at) @ euler(0, turn, 0) @ Matrix.Translation(off) @ rot
    cf, grow, piv = {None: base}, {None: Vector((1, 1, 1))}, {None: Vector()}
    for n, parent, p in mob["joints"]:
        off, rot, sc = c(n)
        rel = Vector(p) - piv[parent]
        cf[n] = cf[parent] @ Matrix.Translation(Vector(a * b for a, b in zip(rel, grow[parent])) + off) @ rot
        grow[n], piv[n] = sc, Vector(p)
    for n, _, ob in mob["parts"]:
        M = cf[n] @ Matrix.Diagonal(grow[n].to_4d()) @ Matrix.Translation(-piv[n])
        ob.matrix_world = B2R @ M @ B2R
    bpy.context.view_layer.update()


# ═════════════════════════════ 렌더 ═════════════════════════════

def stage(quick):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                break
        except TypeError:
            continue
    sc.cycles.samples = 24 if quick else 96
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.50, 0.56, 0.64, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle = 3.1, 0.06
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = Vector((0.55, 0.75, -1.0)).to_track_quat("-Z", "Y").to_euler()     # 몹의 오른앞 위에서
    O.scol().objects.link(so)
    bpy.ops.mesh.primitive_plane_add(size=400)
    fl = bpy.context.object
    H.flat("Floor", (142, 146, 138), 0.9)
    fl.data.materials.append(O.MATERIALS["Floor"])
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    O.scol().objects.link(cam)
    sc.camera = cam
    return cam


def shoot(cam, name, eye, look, res, fov=30.0):
    """eye·look = 로블록스 모델 공간."""
    sc = bpy.context.scene
    cam.location = H.R(*eye)
    cam.rotation_euler = (H.R(*look) - H.R(*eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


def boxes(name, rgb, table):
    H.flat(name, rgb, 0.7)
    out = []
    for at, size in table:
        bpy.ops.mesh.primitive_cube_add(size=1, location=H.R(*at))
        ob = bpy.context.object
        ob.scale = (size[0], size[2], size[1])
        ob.data.materials.append(O.MATERIALS[name])
        out.append(ob)
    return out


def show(mobs, only=None):
    for m in mobs:
        for _, _, ob in m["parts"]:
            ob.hide_render = only is not None and m is not only


def render_all(mobs, quick):
    os.makedirs(OUT, exist_ok=True)
    cam = stage(quick)
    res = (620, 560) if quick else (1100, 1000)
    for m in mobs:
        show(mobs, m)
        wolf, old = m["id"] == "VineWolf", m["id"] == "Oldroom"
        mid = Vector((0, 2.6 if wolf else 3.0 if old else 1.8, -0.2 if wolf else 0.0))
        pose(m, m["idle"])
        far = {"VineWolf": 17.0, "FacelessFrog": 13.0, "Oldroom": 18.0}.get(m["id"], 11.5)
        for tag, d in (("front", (0, 0.12, -1)), ("side", (1, 0.10, 0)), ("three", (0.62, 0.60, -0.78)), ("back", (-0.55, 0.45, 0.85))):
            shoot(cam, "%s_%s" % (m["id"], tag), mid + Vector(d).normalized() * far, mid, res)
        pose(m, m["test"])
        low = min((ob.matrix_world @ v.co).z for _, _, ob in m["parts"] for v in ob.data.vertices)
        pose(m, m["test"], (0, -low, 0))
        if wolf:
            shoot(cam, "VineWolf_joint", (17, 8.5, -11), (0, 2.6, -3.2), res, 36)
        elif m["id"] == "Freshroom":
            shoot(cam, "Freshroom_joint", (9, 4.2, -7.5), (0, 1.8, -0.5), res)
        elif old:
            shoot(cam, "Oldroom_joint", (14, 6.5, -12.5), (0, 3.0, -0.6), res)
        else:
            shoot(cam, "FacelessFrog_joint", (11, 4.0, -8.8), (0, 2.1, -0.2), res)
        pose(m, {})
    if len(mobs) == len(BUILD):
        show(mobs)
        for m, x in zip(mobs, (12.2, 6.2, -0.8, -7.8)):
            pose(m, m["idle"], (x, 0, 0), 8)
        extra = boxes("Dummy", (176, 180, 190), [((17.2 + x, y, 0), size) for x, y, size in ((-0.5, 1, (0.96, 2, 1)), (0.5, 1, (0.96, 2, 1)), (0, 3, (2, 2, 1)), (-1.5, 3, (0.96, 2, 1)),
                                                                                              (1.5, 3, (0.96, 2, 1)), (0, 4.5, (1.2, 1, 1.2)))])
        extra += boxes("SlimeBox", (120, 186, 120), [((-13.4, 1.4, 0), (3.4, 2.8, 3.4))])
        shoot(cam, "_lineup", (-2.0, 28.0, -44.0), (1.8, 2.3, 0), (1500, 420) if quick else (3000, 840), 42)
        for ob in extra:
            bpy.data.objects.remove(ob, do_unlink=True)
        for m in mobs:
            pose(m, {})


# ═════════════════════════════ 내보내기 ═════════════════════════════

def num(v):
    s = "%.3f" % (round(v, 3) + 0.0)
    return s.rstrip("0").rstrip(".") if "." in s else s


def vec(v):
    return "{ %s }" % ", ".join(num(c) for c in v)


def write_rigs(mobs, path):
    L = ["--!strict",
         "-- 자동 생성: models/mobs/mobs.py(export) — 손으로 고치지 않는다. 형식 = 회사/몹_사양.md 4절.",
         "-- 축: 원점 = 바닥 가운데, +Y 위, -Z 정면, +X = 몹의 오른쪽. 쉬는 자세에서 모든 관절의 방향은 모델 공간과 같다(돌림 0).",
         "-- Parent 가 nil 인 관절은 Root(몸 전체)에 바로 붙는다: Body 와 다리 — 몸통이 숨 쉬거나 숙여도 발이 땅에 남는다.",
         "-- 채찍 마디(Whip*)의 긴 축은 +Y — 늘이기는 sy. 자세 값은 { x, y, z, rx, ry, rz, sx, sy, sz }, 회전 차례 CFrame.fromOrientation.",
         "",
         "export type Joint = { Name: string, Parent: string?, Pivot: { number } }",
         "export type Part = { Name: string, Joint: string, Color: { number }, Material: string, At: { number }, Size: { number } }",
         "export type Rig = { Height: number, Joints: { Joint }, Parts: { Part } }",
         "",
         "local MobRigs: { [string]: Rig } = {"]
    for m in mobs:
        L.append("\t-- 권장 대기 자세(미리보기 사진의 자세): " + ", ".join("%s = { %s }" % (k, ", ".join(num(x) for x in v)) for k, v in m["idle"].items()))
        L.append("\t%s = {" % m["id"])
        L.append("\t\tHeight = %s," % num(m["height"]))
        L.append("\t\tJoints = {")
        for n, parent, p in m["joints"]:
            L.append('\t\t\t{ Name = "%s", Parent = %s, Pivot = %s },' % (n, '"%s"' % parent if parent else "nil", vec(p)))
        L.append("\t\t},")
        L.append("\t\tParts = {")
        for n, mat, ob in m["parts"]:
            lo, hi = bounds([ob])
            rgb, rbx = COLORS[mat]
            L.append('\t\t\t{ Name = "%s", Joint = "%s", Color = { %d, %d, %d }, Material = "%s", At = %s, Size = %s },' % (
                (ob.name, n) + rgb + (rbx, vec((lo + hi) / 2), vec(hi - lo))))
        L += ["\t\t},", "\t},"]
    L += ["\tSandWorm = require(script.Parent.SandWormRig) :: any,", "}", "", "return MobRigs", ""]       # 샌드웜은 sandworm.py 가 따로 뽑는다
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    print("RIG:", path)


def export(mobs):
    obs = [p[2] for m in mobs for p in m["parts"]]
    for ob in obs:
        ob.hide_render = False
        ob.matrix_world = Matrix()
    org, front = O.marker("MobsOrigin_Marker"), O.marker("MobsFront_Marker")     # 원점·앞(-Z) 표지(무기 GLB 와 같은 방식)
    front.data.transform(Matrix.Translation((0, -3, 0)))
    O.export_glb(obs + [org, front], os.path.join(HERE, "Mobs.glb"))
    for ob in (org, front):
        bpy.data.objects.remove(ob, do_unlink=True)          # 미리보기에 안 찍히게
    write_rigs(mobs, os.path.join(ROOT, "src", "shared", "Combat", "MobRigs.luau"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    want = [a for a in args if a in BUILD]
    bad = set(args) - set(BUILD) - {"export", "norender", "quick"}
    assert not bad, "모르는 인수 %s" % bad
    ids = list(BUILD) if "export" in args or not want else want
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O.PIECES.clear()
    H.flat("Brass", (200, 170, 90))           # 표지 재질(O.marker 가 찾는다)
    for key, (rgb, rbx) in COLORS.items():
        H.flat(key, rgb, 0.55 if key.startswith("Mud") else 0.62, emit=1.0 if rbx == "Neon" else 0.0)
    mobs = [build(i) for i in ids]
    if "export" in args:
        export(mobs)
    if "norender" not in args:
        render_all(mobs, "quick" in args)


main()
