# -*- coding: utf-8 -*-
"""
zfight_scan.py — 2026-10-24. 설원 마을 키트의 반짝임(z-fighting) 찾기·고치기.

사용자(2026-10-24): "겹쳐서 반짝거리는 부분들 다 체크해서 수정하고."
두 면이 같은 쪽을 보고(법선 0.01 안) 같은 평면(0.012 안)에서 넓이가 겹치면 카메라가 움직일 때 번갈아 비친다.
틀마다 모든 재질 덩이의 면을 법선·평면 칸으로 묶고, 칸 안에서 평면 위 2D 상자로 훑은 뒤 볼록 다각형을 잘라 겹친 넓이를 잰다.
빼는 것: 같은 모습이면서 무늬 없는 재질(SmoothPlastic·Neon·Glass — 반짝여도 안 보임), 땅에 닿은 밑면,
겹친 곳 바로 앞(0.03)이 다른 덩이 속인 면(광선이 처음 맞힌 자리의 면 가운데 광선 쪽을 보는 것이 있으면 속 — 겹친 면까지 본다).

fix(g): 보이는 쌍마다 두 면 중 작은 쪽(띠·장식·판)을 제 법선 쪽으로 STEP 밀어(그 덩이의 꼭짓점을 옮겨 그만큼 두꺼워짐) 앞으로 나오게 한다.
  다시 재어 0 이 될 때까지 몇 번. 뜰처럼 다른 틀(같은 자리 건물)과 겹치면 extra 로 그 틀의 면을 주고 제 면만 민다.
  build_steam_town.py · build_kit_snow.py 가 내보내기 직전에 부른다.
보고: blender -b -P models/zfight_scan.py [-- 이름...]   → tools/zfight_kit.txt (두 키트, 고친 뒤 남은 것)
"""
import os
import sys
from collections import defaultdict

from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {"Cut", "Pane", "LampPt", "Vent"}
EPS_N, EPS_D, MIN_A, STEP = 0.01, 0.012, 0.03, 0.02


def looks(skin_file="Snow_TownKit.luau"):
    """Studio 가르기 스크립트의 SKIN: 재질 이름 → (색, Studio 재질). 같은 모습이라도 무늬 있는 재질(나무·돌…)은
    면마다 무늬가 달라 겹치면 번갈아 보인다(2026-10-24 사용자 신고: 창살 십자). 무늬 없는 것만 FLAT 으로 뺀다.
    다른 키트는 내보내기 전에 Z.LOOK = Z.looks("Roman_Kit.luau") 처럼 제 표로 바꾼다(같은 이름도 키트마다 빛이 다르다)"""
    import re
    src = open(os.path.join(HERE, "..", "tools", skin_file), encoding="utf-8").read()
    return {m.group(1): (m.group(2).replace(" ", ""), m.group(3)) for m in re.finditer(r"^\t(\w+) = \{ RGB\(([\d, ]+)\), M\.(\w+)[^}]*\}", src, re.M)}


LOOK = looks()
FLAT = {"SmoothPlastic", "Neon", "Glass", "ForceField"}


def collect(g, tag, movable=True):
    """[(틀, 재질, 법선, 꼭짓점, 짝 후보?, BMFace 또는 None)]"""
    out = []
    for mat, grp in g.items():
        if mat in SKIP or not grp.bm.faces:
            continue
        grp.bm.normal_update()
        for f in grp.bm.faces:
            n = f.normal
            if n.length < 0.5:
                continue
            vs = [v.co.copy() for v in f.verts]
            ground = n.z < -0.99 and max(v.z for v in vs) < 0.05
            out.append((tag, mat, n.copy(), vs, not ground, f if movable else None))
    return out


def _clip(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        cp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        cq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if cp >= 0:
            out.append(p)
        if (cp >= 0) != (cq >= 0):
            t = cp / (cp - cq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def _area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))


def _visible(faces, bvh, poly2d, u, v, n, d):
    cx = sum(p[0] for p in poly2d) / len(poly2d)
    cy = sum(p[1] for p in poly2d) / len(poly2d)
    pts = [(cx, cy)] + [((cx + p[0]) / 2, (cy + p[1]) / 2) for p in poly2d[:4]]
    for a, b in pts:
        q = u * a + v * b + n * d + n * 0.03 + u * 0.0013 + v * 0.0017
        if q.z < 0.0:
            continue
        # 덩이 속인가: 광선을 따라가며 들어간 것보다 나온 것이 많아지면 처음부터 그 덩이 속이었다(벽 속에 또 다른 기둥이 박힌 곳도 가려낸다).
        # 진짜 법선을 쓴다(광선이 주는 법선은 늘 광선 쪽으로 뒤집힌다). 겹친 면이 여럿일 수 있어 맞은 자리 둘레 면을 다 본다
        depth, inside = 0, False
        for _ in range(24):
            hit = bvh.ray_cast(q, n, 200.0)
            if hit[0] is None:
                break
            near = {k for _, _, k, _ in bvh.find_nearest_range(hit[0], 0.004)}
            if any(faces[k][2].dot(n) > 0.02 for k in near):
                if depth == 0:
                    inside = True
                    break
                depth -= 1
            got = []        # 모서리를 맞히면 한 덩이의 두 면이 잡힌다: 꼭짓점을 나눠 쓰는 면은 하나로 센다
            for k in near:
                if faces[k][2].dot(n) < -0.02:
                    vs = {tuple(round(c, 4) for c in v) for v in faces[k][3]}
                    if not any(vs & o for o in got):
                        depth += 1
                    got.append(vs)
            q = hit[0] + n * 0.006
        if inside:
            continue
        return True
    return False


def tree(faces):
    allv, allp = [], []
    for f in faces:
        allp.append(list(range(len(allv), len(allv) + len(f[3]))))
        allv += [tuple(p) for p in f[3]]
    return BVHTree.FromPolygons(allv, allp, epsilon=0.0)


def find_pairs(faces, bvh=None):
    """보이는 반짝임 쌍 [(겹친 넓이, i, j)]"""
    bvh = bvh or tree(faces)
    buckets = defaultdict(list)
    for fi, f in enumerate(faces):
        if not f[4]:
            continue
        n = f[2]
        buckets[((round(n.x / EPS_N), round(n.y / EPS_N), round(n.z / EPS_N)), round(n.dot(f[3][0]) / EPS_D))].append(fi)
    seen, out = set(), []
    for (nk, db), lst in buckets.items():
        cand = list(lst)
        for dd in (-1, 1):
            cand += buckets.get((nk, db + dd), [])
        if len(cand) < 2:
            continue
        n0 = faces[lst[0]][2]
        u = n0.cross(Vector((0, 0, 1)) if abs(n0.z) < 0.9 else Vector((1, 0, 0))).normalized()
        v = n0.cross(u).normalized()
        P = {}
        for fi in cand:
            pts = [(p.dot(u), p.dot(v)) for p in faces[fi][3]]
            if _area(pts) < 0:
                pts = pts[::-1]
            P[fi] = (pts, min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))
        order = sorted(set(cand), key=lambda i: P[i][1])
        for ii, i in enumerate(order):
            for j in order[ii + 1:]:
                if P[j][1] >= P[i][2]:
                    break
                key = (min(i, j), max(i, j))
                if key in seen or P[j][3] >= P[i][4] or P[i][3] >= P[j][4]:
                    continue
                fa, fb = faces[i], faces[j]
                la = LOOK.get(fa[1], fa[1])
                if la == LOOK.get(fb[1], fb[1]) and la[-1] in FLAT:
                    continue
                di, dj = fa[2].dot(fa[3][0]), fb[2].dot(fb[3][0])
                if abs(di - dj) > EPS_D or (fa[2] - fb[2]).length > EPS_N * 1.5:
                    continue
                seen.add(key)
                poly = P[i][0]
                pj = P[j][0]
                for k in range(len(pj)):
                    poly = _clip(poly, pj[k], pj[(k + 1) % len(pj)])
                    if not poly:
                        break
                a = _area(poly) if len(poly) >= 3 else 0.0
                if a > MIN_A:        # 원점에서 먼 기운 면은 법선이 조금만 달라도 di 가 우연히 맞는다 → 겹친 자리에서 다시 잰다
                    c = u * (sum(p[0] for p in poly) / len(poly)) + v * (sum(p[1] for p in poly) / len(poly))
                    if abs((di - fa[2].dot(c)) / fa[2].dot(n0) - (dj - fb[2].dot(c)) / fb[2].dot(n0)) > EPS_D * 1.5:
                        continue
                if a > MIN_A and _visible(faces, bvh, poly, u, v, fa[2], di):
                    out.append((a, i, j))
    return out


LEFT = []        # 마지막 fix 뒤에 남은 쌍 (넓이, 재질, 재질, 자리, 자리)


def _around(faces, near, pad=0.15):
    """near(꼭짓점 묶음들)의 상자에 닿지 않는 면은 짝 후보에서 뺀다(가림 판정에는 그대로 쓴다)"""
    import numpy as np
    lo = np.array([[min(v[i] for v in f[3]) for i in range(3)] for f in faces])
    hi = np.array([[max(v[i] for v in f[3]) for i in range(3)] for f in faces])
    on = np.zeros(len(faces), bool)
    for vs in near:
        a, b = np.min(np.array(vs), 0) - pad, np.max(np.array(vs), 0) + pad
        on |= ((lo <= b) & (hi >= a)).all(1)
    return [f if k else (*f[:4], False, f[5]) for f, k in zip(faces, on)]


def fix(g, tag, extra=(), passes=30):
    """보이는 쌍마다 작은 쪽 면을 상대 면보다 STEP 앞으로. 아홉째 번부터는 번갈아 큰 쪽도 민다
    (작은 쪽만 밀면 다른 면과 다시 겹쳐 오가는 곳이 있다). 한 번에 다룬 쌍의 두 면은 그 번엔 다시 안 건드린다 —
    같은 평면에 줄지어 겹친 판(미끄럼틀 옆벽 마디)을 하나 걸러 하나씩 밀어야 이웃끼리 다시 맞붙지 않는다. (민 면 수, 남은 쌍 수)"""
    bvh = [None, 0]

    def mine(faces):    # extra 끼리의 쌍은 여기서 못 고친다(그 틀 차례에 고친다)
        if bvh[1] != len(faces):        # 가림 판정용 나무는 한 번만(면은 0.02 밖에 안 움직인다). 면 수가 바뀌면 다시
            bvh[:] = tree(faces), len(faces)
        return [p for p in find_pairs(faces, bvh[0]) if faces[p[1]][5] is not None or faces[p[2]][5] is not None]

    total, near = 0, None
    for ps_i in range(passes):
        faces = collect(g, tag) + list(extra)
        if near is not None:        # 둘째 번부터는 앞서 겹쳤던 자리 둘레만 짝을 찾는다(면이 수십만이면 한 번에 7초)
            faces = _around(faces, near)
        ps = mine(faces)
        if not ps:
            break
        near = [faces[k][3] for p in ps for k in p[1:]]
        held = set()
        for a, i, j in sorted(ps, reverse=True):
            mov = [k for k in (i, j) if faces[k][5] is not None and faces[k][5].is_valid]
            if not mov or i in held or j in held:
                continue
            held.update((i, j))
            pick = max if (ps_i >= 8 and ps_i % 2 == 1) else min
            k = pick(mov, key=lambda k: (faces[k][5].calc_area(), -k))
            f, n = faces[k][5], faces[k][2]
            # 꼭짓점마다 그 자리에서 상대 면 평면보다 STEP 앞까지 민다. 고정 거리로 밀면 0.01 어긋난 쌍이 반대로 넘어가
            # 다시 겹치고, 이웃 면과 같이 쓰는 꼭짓점 때문에 비스듬해진 면이 끝까지 남는다
            o = j if k == i else i
            no = faces[o][2]
            do = no.dot(faces[o][3][0])
            for vtx in f.verts:
                need = (do - no.dot(vtx.co)) / no.dot(n) + STEP
                if need > 0:
                    vtx.co += n * need
            total += 1
    faces = collect(g, tag) + list(extra)
    LEFT[:] = [(round(a, 2), faces[i][1], faces[j][1], *(tuple(round(c, 2) for c in sum(faces[k][3], Vector()) / len(faces[k][3])) for k in (i, j))) for a, i, j in mine(faces)]
    return total, len(LEFT)


def report(built):
    lines, total = [], 0
    for name, fs in built.items():
        if name.startswith("Svc_") and "Yard_" + name[4:] in built:
            continue
        if name.startswith("Yard_") and "Svc_" + name[5:] in built:
            fs = fs + built["Svc_" + name[5:]]
        ps = find_pairs(fs)
        if not ps:
            continue
        total += len(ps)
        lines.append("== %s : %d 쌍, 넓이 %.1f" % (name, len(ps), sum(p[0] for p in ps)))
        for a, i, j in sorted(ps, reverse=True)[:12]:
            c = sum(fs[i][3], Vector()) / len(fs[i][3])
            lines.append("     %.2f  %s/%s × %s/%s  at %s  n %s" % (a, fs[i][0], fs[i][1], fs[j][0], fs[j][1],
                                                              tuple(round(x, 2) for x in c), tuple(round(x, 2) for x in fs[i][2])))
    lines.insert(0, "반짝임 쌍 합계 %d (틀 %d)" % (total, len(built)))
    return lines


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    import hanok_lib as L
    import build_steam_town as T
    import build_steam as S
    import build_props as PR
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    L.clear_scene()
    built = {}
    jobs = [(n, p, f, T.G) for n, p, f in T.JOBS] + [(n, p, f, S.G) for n, p, f, _ in S.JOBS + PR.JOBS]
    svc_faces = {}
    for name, prefix, fn, G in jobs:
        if only and name not in only and not (name.startswith("Svc_") and "Yard_" + name[4:] in only):
            continue
        g = G(prefix)
        fn(g)
        extra = svc_faces.get("Svc_" + name[5:], ()) if name.startswith("Yard_") else ()
        moved, left = fix(g, name, extra)
        key = name if name not in built else "%s(%s)" % (name, prefix)      # 두 키트에 같은 이름(옛 겉모습)이 있다
        built[key] = collect(g, name, movable=False)
        if name.startswith("Svc_"):
            svc_faces[name] = built[key]
        print("  %-18s 민 면 %d, 남음 %d" % (name, moved, left))
        for grp in g.values():
            grp.bm.free()
    lines = report(built)
    out = os.path.join(HERE, "..", "tools", "zfight_kit.txt")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:60]))
