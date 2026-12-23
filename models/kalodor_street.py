# -*- coding: utf-8 -*-
"""
kalodor_street.py — 칼로도르(지열지대) 길·광장 구조물 틀. (2026-12-23)

사용자: "전체적인 구조물, 가구 등에 디테일이 상당히 부족한 편이야. 블렌더 써서 작업해줘."
단위 스터드(캐릭터 키 5), 원점 = 바닥 가운데, 앞 = -y. 블렌더 (x, y, z) = 로블록스 (-x, z, y).
STREET[이름] = 짓는 함수(g). 이름 앞에 S_ 를 붙여 P.kit("S_이름") 으로 놓는다. 부딪히는 상자는 tools/geo_props.py 의 HIT 표.
양식: 각진 덩어리(매끈한 곡면·구 금지), 이음새·쇠장식·닳은 모서리·재 쌓인 윗면. 등불(LampPt)은 넣지 않는다(빛은 geo_props 가 단다).
돌리는 법: blender -b -P models/kalodor_street.py [-- 이름 …]  → 미리보기(STREET_OUT) + 이름이 없으면 KalodorStreet.fbx · .json
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import bx, check, finish, lathe, points  # noqa: E402

PI = math.pi


# ---------------------------------------------------------------- 도형
def hexa(g, m, lo, hi):
    """아래 네 점 + 위 네 점(같은 차례)"""
    g[m].add_mesh([*lo, *hi], [(3, 2, 1, 0), (4, 5, 6, 7), *((i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4))])


def fr(g, m, x, y, z, w, d, h, w2=None, d2=None, dx=0.0, dy=0.0, rz=0.0, rx=0.0, ry=0.0):
    """밑면 w×d, 윗면 w2×d2(어긋남 dx, dy)인 각진 덩이. (x, y, z) = 밑면 가운데"""
    w2, d2 = w * .82 if w2 is None else w2, d * .82 if d2 is None else d2
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    q = ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))
    hexa(g, m, [M @ Vector((a * w, b * d, 0)) for a, b in q], [M @ Vector((a * w2 + dx, b * d2 + dy, h)) for a, b in q])


def ash(g, x, y, z, w, d, h=.22, rz=0.0):
    """윗면에 쌓인 재: 낮고 비뚠 더미"""
    fr(g, "Sand", x, y, z - .05, w, d, h + .05, w * .72, d * .6, w * .05, -d * .06, rz)


def bar(g, m, a, b, w, t=None):
    R.seg_box(g[m], a, b, w, t or w)


def loft(g, m, rings, sink=0.0):
    """고리(점 목록)를 아래부터 잇는다. 양 끝은 가운데 점으로 막는다. sink = 위 끝 가운데를 아래로 꺼뜨림(부러진 단면)"""
    n = len(rings[0])
    vs = [v for r in rings for v in r]
    mid = [sum((Vector(v) for v in r), Vector()) / n for r in (rings[0], rings[-1])]
    vs += [mid[0], mid[1] - Vector((0, 0, sink))]
    fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    q = (len(rings) - 1) * n
    fs += [((k + 1) % n, k, len(vs) - 2) for k in range(n)] + [(q + k, q + (k + 1) % n, len(vs) - 1) for k in range(n)]
    g[m].add_mesh(vs, fs)


WOB = (1, .84, 1.12, .9, 1.05, .8, 1.08)


def chunk(g, m, a, b, r0, r1, n=5, tw=0.0, jag=0.0):
    """나무 토막 하나: a→b 로 가는 울퉁한 n각 기둥. jag = 끝이 갈라져 삐죽한 길이"""
    a, b = Vector(a), Vector(b)
    z = (b - a).normalized()
    x = z.cross(Vector((.31, .9, .2))).normalized()
    y = z.cross(x)

    def ring(p, r, up=0.0):
        return [p + (x * math.cos(tw + 2 * PI * k / n) + y * math.sin(tw + 2 * PI * k / n)) * r * WOB[(k + int(tw * 3)) % 7] + z * up * (1 if k % 2 else .25) for k in range(n)]
    vs = ring(a, r0) + ring(b, r1, jag) + [a, b - z * jag * .4]
    fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    fs += [((k + 1) % n, k, 2 * n) for k in range(n)] + [(n + k, n + (k + 1) % n, 2 * n + 1) for k in range(n)]
    g[m].add_mesh(vs, fs)


def pil(g, m, ax, at, a, z, w, h, t, c=.1):
    """벽면에 붙은 다듬돌 하나(모서리가 접힌 12면). ax = 벽이 보는 쪽 '-y' '+y' '-x' '+x', at = 벽면 자리, a = 가운데"""
    s = -1 if ax[0] == "-" else 1
    f = (lambda u, o, v: (u, at + s * o, v)) if ax[1] == "y" else (lambda u, o, v: (at + s * o, u, v))
    q = ((-1, 0), (1, 0), (1, 1), (-1, 1))
    hexa(g, m, [f(a + i * w / 2, -.12, z + j * h) for i, j in q], [f(a + i * (w / 2 - c), t, z + (h - c if j else c)) for i, j in q])


def face(g, mats, ax, at, a0, a1, z0, z1, ch=1.6, bw=2.6, t=.22, k0=0, ok=None, c=.1, gap=19):
    """다듬돌 벽면. ok(a, z, w, h) 가 거짓이면 그 돌은 없다(아치 구멍·무너진 윗단). gap = 몇째마다 돌이 빠져 속이 보이나"""
    n = max(1, round((z1 - z0) / ch))
    ch = (z1 - z0) / n
    for i in range(n):
        k = max(1, round((a1 - a0) / bw))
        w = (a1 - a0) / k
        cut = [a0, *(a0 + w * (j + .5) for j in range(k)), a1] if i % 2 else [a0 + w * j for j in range(k + 1)]
        for j, (p, q) in enumerate(zip(cut, cut[1:])):
            v = i * 7 + j * 5 + k0
            if v % gap == 3 or (ok and not ok((p + q) / 2, z0 + i * ch, q - p, ch)):
                continue
            pil(g, mats[v % len(mats)], ax, at, (p + q) / 2, z0 + i * ch + .03, q - p - .07, ch - .06, t * (.7 + .15 * (v % 4)), c)


def star(x, y, z, r, fl, dent=.86, turn=0.0):
    """홈 판 기둥의 단면: 봉우리와 골이 번갈아"""
    return [(x + r * (dent if k % 2 else 1) * math.cos(PI * k / fl + turn), y + r * (dent if k % 2 else 1) * math.sin(PI * k / fl + turn), z) for k in range(2 * fl)]


def shaft(g, m, x, y, z, h, r0, r1, fl=10, drums=4, broken=False):
    """홈 기둥 몸: 토막(북)마다 이음새가 패이고 조금씩 돌아가 있다. broken = 윗단이 비스듬히 부러짐"""
    for i in range(drums):
        a, b = z + h * i / drums, z + h * (i + 1) / drums
        ra, rb = r0 + (r1 - r0) * i / drums, r0 + (r1 - r0) * (i + 1) / drums
        t = .05 * ((i * 3) % 4 - 1.5) if i else 0
        ox, oy = x + (.03 * (i % 3 - 1)) * r0, y + (.03 * ((i * 2) % 3 - 1)) * r0
        rings = [star(ox, oy, a, ra * .93, fl, .9, t), star(ox, oy, a + .12 * r0, ra, fl, .86, t)]
        if broken and i == drums - 1:
            top = star(ox, oy, b, rb, fl, .9, t)
            top = [(px, py, pz - h / drums * (.5 + .4 * math.cos(2 * PI * (k // 3 * 3) / len(top) + 1) + .06 * (k // 3 % 3) - .05 * (k % 2))) for k, (px, py, pz) in enumerate(top)]
            loft(g, m, rings + [top], .5 * r0)
        else:
            loft(g, m, rings + [star(ox, oy, b - .12 * r0, rb, fl, .86, t), star(ox, oy, b, rb * .93, fl, .9, t)])


def bricks(g, x, y, z, r, h):
    """부러진 기둥 속에서 솟은 벽돌 심"""
    for i, (dx, dy, w, d, k, rz) in enumerate(((0, 0, 1.0, .9, 1, .2), (.34, .2, .6, .7, .72, .5), (-.38, -.1, .56, .62, .55, -.3), (-.05, .4, .7, .5, .42, .1))):
        bx(g, "Brick", x + dx * r, y + dy * r, z, w * r, d * r, h * k, 0, rz=rz)


def voussoir(g, mats, cx, z, r, t, y0, y1, n, key=None):
    """쐐기돌 아치. 가운데 돌(key)은 크게 나온다"""
    for i in range(n):
        a0, a1 = PI * i / n + .012, PI * (i + 1) / n - .012
        k = i == n // 2
        ro, o = r + t * (1.3 if k else 1 + .1 * (i % 2)), .3 if k else .1 * (i % 2)
        q = [(cx + rr * math.cos(a), z + rr * math.sin(a)) for rr, a in ((r, a0), (ro, a0), (ro, a1), (r, a1))]
        m = key if (key and k) else mats[i % len(mats)]
        hexa(g, m, [(u, y0 - o, v) for u, v in q], [(u, y1 + o, v) for u, v in q])


def spandrel(g, m, cx, z, r, top, y0, y1, n=8):
    """아치 위 속채움(볼록 조각들)"""
    for i in range(n):
        xs = [cx - r + 2 * r * k / n for k in (i, i + 1)]
        zs = [z + math.sqrt(max(0, r * r - (x - cx) ** 2)) for x in xs]
        q = [(xs[0], zs[0]), (xs[1], zs[1]), (xs[1], top), (xs[0], top)]
        hexa(g, m, [(u, y0, v) for u, v in q], [(u, y1, v) for u, v in q])


def rubble(g, rows):
    """떨어진 돌: (재질, x, y, 폭, 깊이, 높이, 돌림[, 기울기])"""
    for m, x, y, w, d, h, rz, *t in rows:
        t = t[0] if t else .1
        fr(g, m, x, y, -.12, w, d, h, w * .84, d * .8, w * .04, 0, rz, t, -t * .6)
        if w > 1.6:
            ash(g, x, y, h * .93, w * .6, d * .55, .16, rz + .3)


# ---------------------------------------------------------------- 등
def lamp(g):
    """길가 청동 화로 등: 두 단 돌받침 · 사자발 셋 · 홈 기둥 · 여덟모 접시와 불꽃. 높이 8.9"""
    fr(g, "Basalt", 0, 0, -.6, 3.3, 3.3, 1.2, 3.1, 3.1)
    bx(g, "BasaltLight", 0, 0, .6, 2.6, 2.6, .42, .08)
    for k in range(3):                                                                       # 사자발 셋
        a = 2 * PI * k / 3 - PI / 2
        c, s = math.cos(a), math.sin(a)
        bar(g, "Bronze", (.5 * c, .5 * s, 2.3), (1.0 * c, 1.0 * s, 1.75), .3, .26)
        bar(g, "Bronze", (.98 * c, .98 * s, 1.85), (.88 * c, .88 * s, 1.1), .28, .24)
        fr(g, "Bronze", .98 * c, .98 * s, 1.0, .5, .42, .26, .3, .3, rz=a)
    loft(g, "BasaltLight", [star(0, 0, z, r, 7, .82) for z, r in ((1.0, .56), (1.5, .62), (5.5, .5))])
    lathe(g, "Bronze", 0, 0, 2.25, [(.66, 0), (.82, .1), (.82, .26), (.62, .36)], 8)
    lathe(g, "Bronze", 0, 0, 4.9, [(.54, 0), (.74, .12), (.74, .3), (.56, .42)], 8)
    lathe(g, "Bronze", 0, 0, 5.4, [(.5, 0), (.78, .2), (.5, .5), (.72, .7), (1.5, 1.05), (1.72, 1.5), (1.84, 1.55), (1.84, 1.78), (1.5, 1.78), (1.36, 1.3)], 8)
    for k in range(4):                                                                       # 까치발과 접시 귀
        a = PI / 2 * k + PI / 8
        c, s = math.cos(a), math.sin(a)
        bar(g, "Bronze", (.6 * c, .6 * s, 5.1), (1.42 * c, 1.42 * s, 6.55), .16, .2)
        fr(g, "Bronze", 1.72 * c, 1.72 * s, 7.1, .44, .36, .5, .16, .2, rz=a)
    for x, y, w, rz, m in ((-.6, -.4, .95, .3, "Basalt"), (.55, -.5, .9, .9, "Lava"), (.6, .5, 1.0, .2, "Basalt"), (-.5, .6, .9, 1.2, "Lava"), (0, 0, 1.0, .6, "Lava")):
        fr(g, m, x, y, 6.75, w, w * .9, .55, w * .6, w * .6, rz=rz)
    for x, y, h, w, dx, rz in ((0, 0, 1.75, .8, .16, .3), (.42, .22, 1.15, .52, -.14, .9), (-.4, -.18, 1.25, .5, .2, 1.3)):   # 각진 불꽃 혀
        fr(g, "Lava", x, y, 7.15, w, w * .8, h * .45, w * 1.1, w * .9, dx * .4, .05, rz)
        fr(g, "Lava", x + .02, y, 7.15 + h * .44, w * 1.06, w * .86, h * .56, .06, .06, dx, -.1, rz)


def lamp_wall(g):
    """벽등: 청동 판·까치발·네모 접시(등 = y 0)"""
    bx(g, "BasaltLight", 0, -.12, -1.6, 1.3, .3, 3.0, .06)
    fr(g, "Bronze", 0, -.3, -1.2, .8, .2, 2.2, .5, .16)
    bar(g, "Bronze", (0, -.3, -.8), (0, -1.5, -.1), .2, .26)
    bar(g, "Bronze", (0, -.3, .5), (0, -1.3, .05), .14)
    fr(g, "Bronze", 0, -1.6, -.1, .8, .8, .5, 1.6, 1.6)
    for a, b in ((0, -.74), (0, .74), (-.74, 0), (.74, 0)):
        bx(g, "Bronze", a, -1.6 + b, .4, 1.62 if not a else .14, .14 if not a else 1.36, .26, 0)
    for x, y, w, rz, m in ((-.3, -1.8, .7, .3, "Soot"), (.3, -1.5, .7, .8, "Lava"), (-.1, -1.3, .6, .1, "Lava")):
        fr(g, m, x, y, .3, w, w, .36, w * .6, w * .6, rz=rz)
    fr(g, "Lava", 0, -1.6, .55, .5, .42, .9, .05, .05, .12, 0, .5)


# ---------------------------------------------------------------- 기둥
def col_base(g, r=1.3):
    """주춧돌 + 두 턱. 돌려주는 값 = 기둥 몸이 시작하는 높이"""
    bx(g, "MarbleDark", 0, 0, -.8, 4.1, 4.1, 1.5, .12)
    bx(g, "MarbleDark", .03, -.02, .68, 3.5, 3.5, .34, .1, rz=.02)
    lathe(g, "Marble", 0, 0, 1.0, [(r * 1.22, 0), (r * 1.32, .14), (r * 1.2, .3), (r * 1.1, .5), (r * 1.0, .6)], 10)
    for x, y, w, d, rz in ((-1.55, -1.5, 1.0, .8, .4), (1.6, .6, .7, 1.7, .1)):
        ash(g, x, y, .7 if abs(x) > 1.58 else .69, w, d, .16, rz)
    return 1.55


def col_cap(g, z, r=1.12, leaves=True):
    """기둥머리: 목띠·잎·네모 판. 높이 1.95"""
    lathe(g, "Marble", 0, 0, z, [(r * .98, 0), (r * 1.1, .1), (r * .98, .2), (r * .96, .3), (r * 1.36, .95), (r * 1.4, 1.15)], 12)
    if leaves:
        for k in range(8):
            a = PI / 4 * k + PI / 8
            fr(g, "Marble", r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), z + .28, .16, .5, .66, .26, .3, .3, 0, a)
    bx(g, "MarbleDark", 0, 0, z + 1.12, 3.3, 3.3, .4, .1)
    bx(g, "MarbleDark", .02, 0, z + 1.5, 3.8, 3.8, .45, .1, rz=-.015)


def column_full(g):
    """온전한 홈 기둥. 높이 17.4(town h=15)"""
    z = col_base(g)
    shaft(g, "Marble", 0, 0, z, 13.95, 1.3, 1.1)
    col_cap(g, 15.45)


def broken(g, h, drums):
    z = col_base(g)
    shaft(g, "Marble", 0, 0, z, h - z, 1.3, 1.3 - .012 * h, drums=drums, broken=True)
    top = z + (h - z) * (1 - .55 / drums)
    bricks(g, .1, .05, top - 1.2, 1.25, 1.2 + (h - top) * .3)
    ash(g, -.45, -.3, top - .1, .9, .8, .3, .4)


def drum_piece(g, x, y, ln, rz, r=1.25, m="Marble"):
    """누운 기둥 토막: 홈 몸 + 부러진 면의 속 벽돌"""
    M = Matrix.Translation((x, y, r * .84)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "Y")
    e = ln / 2
    rings = [star(0, 0, z, q, 10, .87) for z, q in ((-e, r * .92), (-e + .14, r), (e - .5, r * .98))]
    rings.append([(a, b, e - .5 * ((k * 3) % 4) / 3 - .15) for k, (a, b, _) in enumerate(star(0, 0, 0, r * .95, 10, .9))])
    loft(g, m, [[M @ Vector(v) for v in rr] for rr in rings], 0)
    c, s = math.cos(rz), math.sin(rz)
    fr(g, "Brick", x + c * (e - .55), y + s * (e - .55), r * .34, .9, r * 1.05, r * .95, .8, r * .9, rz=rz)
    ash(g, x - c * ln * .08, y - s * ln * .08, r * 1.72, ln * .6, r * .8, .22, rz)


def column_mid(g):
    """부러진 기둥(높이 11) + 발치의 토막"""
    broken(g, 11, 3)
    drum_piece(g, -3.9, 1.8, 4.6, -.66)
    rubble(g, (("MarbleDark", -1.4, -2.9, 1.3, 1.0, .7, .5), ("Marble", 2.9, .9, .9, .8, .5, 1.1)))


def column_high(g):
    """높이 부러진 기둥(14.6) + 토막"""
    broken(g, 14.6, 4)
    drum_piece(g, -4.6, 2.4, 4.4, -.66)
    rubble(g, (("MarbleDark", 1.2, -3, 1.5, 1.1, .8, .3), ("Marble", -2.6, -2.4, .8, .8, .5, .9)))


def column_stub(g):
    """밑동만 남은 기둥(6.4)"""
    broken(g, 6.4, 2)
    rubble(g, (("Marble", 2.7, -1.4, 1.5, 1.2, .9, .4), ("MarbleDark", 1.6, -2.8, .9, .7, .5, 1.2), ("Brick", -2.7, 1.4, .8, .5, .4, .2)))


def beam_piece(g, x0, x1, ends):
    """들보 한 도막: 두 띠·돌림띠·이빨돌·갓. ends = (왼쪽 성한가, 오른쪽 성한가)"""
    ln, cx = x1 - x0, (x0 + x1) / 2
    bx(g, "Marble", cx, 0, 0, ln, 3.0, .55, .08)
    bx(g, "Marble", cx + .02, 0, .53, ln + .1, 3.24, .5, .06)
    bx(g, "MarbleDark", cx, 0, 1.0, ln - .1, 2.9, .5, .04)
    n = round(ln / 1.1)
    for i in range(n):
        if (i * 5) % 11 == 4:
            continue
        for s in (-1, 1):
            fr(g, "Marble", x0 + ln * (i + .5) / n, s * 1.55, 1.12, .55, .5, .4, .55, .5)
    bx(g, "Marble", cx, 0, 1.48, ln + (.5 if all(ends) else .1), 3.9, .42, .1)
    ash(g, cx - ln * .16, .3, 1.88, ln * .52, 2.6, .3, .02)
    ash(g, cx + ln * .3, -.4, 1.88, ln * .26, 2.0, .22, -.1)
    for good, x, s in ((ends[0], x0, -1), (ends[1], x1, 1)):
        if not good:                                                                          # 부러진 끝: 속 벽돌과 삐죽한 돌
            for y, z, w, d, h, r in ((-.7, .1, 1.5, 1.2, .8, .2), (.6, .5, 2.0, 1.3, .9, -.15), (-.2, 1.0, 1.0, 1.6, .5, .3)):
                fr(g, "Brick" if z < .3 else "MarbleDark", x + s * .2, y, z, w, d, h, w * .6, d * .8, s * w * .1, 0, r)


def column_beam(g):
    """기둥 둘(가운데 거리 14)을 잇는 들보. 길이 17.6, 높이 1.9"""
    beam_piece(g, -8.8, 8.8, (True, True))
    for x in (-7, 7):                                                                          # 기둥 위 쇠 꺾쇠
        for s in (-1, 1):
            bx(g, "Iron", x + .1, s * 1.64, .3, 1.3, .12, .2, 0)


def beam_half(g):
    """한쪽 기둥에만 남은 들보: 기둥은 원점, 부러진 끝은 +x"""
    beam_piece(g, -1.9, 4.3, (True, False))


def drum(g):
    """기둥 토막 하나(누움)"""
    drum_piece(g, 0, 0, 3.4, .1, 1.3)


def column_fallen(g):
    """쓰러져 토막난 기둥: 토막 셋이 한 줄로, 뒤집힌 기둥머리"""
    drum_piece(g, -3.4, .1, 3.6, -.06, 1.35)
    drum_piece(g, .5, .3, 3.3, .12, 1.3)
    drum_piece(g, 4.5, 1.2, 3.4, .42, 1.25)
    bx(g, "MarbleDark", 8, .8, -.1, 3.2, 3.2, .5, .1, rz=.6, rx=.08)
    lathe(g, "Marble", 8, .8, .38, [(1.5, 0), (1.45, .2), (1.02, .8), (1.06, 1.0)], 12)
    for k in range(6):
        a = PI / 3 * k
        fr(g, "Marble", 8 + 1.3 * math.cos(a), .8 + 1.3 * math.sin(a), .4, .3, .5, .6, .16, .3, -.2, 0, a)
    rubble(g, (("MarbleDark", -1.6, -1.8, 1.3, .9, .6, .3), ("Marble", 2.6, -1.4, 1.0, .8, .5, 1), ("Brick", 2.4, 2.4, .8, .5, .4, .4), ("MarbleDark", 6.2, -1.2, 1.2, 1, .6, .7)))


# ---------------------------------------------------------------- 난간
def rail_post(g):
    """난간 기둥(높이 5.1)"""
    bx(g, "MarbleDark", 0, 0, -1, 2.7, 2.7, 1.8, .1)
    bx(g, "MarbleDark", 0, 0, .78, 2.1, 2.1, 3.3, .08)
    for ax in ("-y", "+y", "-x", "+x"):                                                         # 판 새김 + 마름모
        pil(g, "Marble", ax, -1.05 if ax[0] == "-" else 1.05, 0, 1.15, 1.5, 2.5, .1, .16)
        s = -1 if ax[0] == "-" else 1
        q = [(0, 1.75), (.36, 2.4), (0, 3.05), (-.36, 2.4)]
        f = (lambda u, o, v: (u, s * o, v)) if ax[1] == "y" else (lambda u, o, v: (s * o, u, v))
        hexa(g, "Bronze", [f(u, 1.1, v) for u, v in q], [f(u * .6, 1.26, 2.4 + (v - 2.4) * .6) for u, v in q])
    bx(g, "Marble", 0, 0, 4.06, 2.5, 2.5, .3, .08)
    bx(g, "MarbleDark", 0, 0, 4.34, 3.0, 3.0, .42, .12)
    fr(g, "Marble", 0, 0, 4.74, 2.3, 2.3, .36, 1.1, 1.1)
    ash(g, -.7, .7, 4.75, 1.2, 1.0, .2, .3)


def rail_post_broken(g):
    """부러진 난간 기둥(2.8)"""
    bx(g, "MarbleDark", 0, 0, -1, 2.7, 2.7, 1.8, .1)
    fr(g, "MarbleDark", -.3, 0, .78, 1.5, 2.1, 2.1, 1.0, 1.7, -.2, .1)
    fr(g, "MarbleDark", .7, -.2, .78, .75, 1.7, 1.1, .5, 1.3, .1, 0)
    fr(g, "Brick", -.1, .1, 1.5, 1.2, 1.2, 1.1, .8, .8, .1, 0, .2)
    ash(g, .6, .3, 1.8, .7, 1.0, .2)
    rubble(g, (("Marble", 1.7, -1.7, 1.2, .9, .6, .5), ("MarbleDark", -1.5, -1.9, .8, .7, .4, 1.1)))


def rail_span(g, ln):
    n = round(ln / 1.5)
    bx(g, "MarbleDark", 0, 0, -1, ln, 1.9, 1.5, .08)
    bx(g, "Marble", 0, 0, .48, ln, 1.4, .34, .06)
    for i in range(n):
        x = -ln / 2 + ln * (i + .5) / n
        if (i * 7 + n) % 13 == 5:                                                                # 빠진 살 자리: 밑동만
            fr(g, "MarbleDark", x, 0, .8, .6, .6, .5, .4, .5, .06, 0)
            continue
        fr(g, "Marble", x, 0, .8, .62, .62, .3, .42, .42)
        fr(g, "Marble", x, 0, 1.08, .4, .4, .55, .72, .72)
        fr(g, "Marble", x, 0, 1.62, .72, .72, .75, .34, .34)
        fr(g, "Marble", x, 0, 2.36, .36, .36, .38, .62, .62)
    k = 2 if ln > 10 else 1
    for i in range(k):                                                                           # 갓돌: 이음새마다 쇠 꺾쇠
        bx(g, "MarbleDark", -ln / 2 + ln * (i + .5) / k, .03 * (i * 2 - 1), 2.7, ln / k - .05, 1.7, .36, .08)
        bx(g, "Marble", -ln / 2 + ln * (i + .5) / k, 0, 3.05, ln / k - .1, 2.0, .5, .12)
    ash(g, -ln * .2, .1, 3.54, ln * .36, 1.3, .2, .02)
    ash(g, ln * .27, -.2, 3.54, ln * .2, .9, .16, -.06)


def rail_broken(g):
    """무너진 난간 한 칸(길이 9, 높이 2)"""
    bx(g, "MarbleDark", 0, 0, -1, 9, 1.9, 1.5, .08)
    bx(g, "Marble", -1, 0, .48, 7, 1.4, .34, .06)
    for x, h in ((-3.9, 1.3), (-2.5, 1.7), (-1.1, .8), (1.7, .5)):
        fr(g, "Marble", x, 0, .8, .62, .62, .3, .42, .42)
        fr(g, "Marble", x, 0, 1.08, .4, .4, h * .55, .66, .66, .04, 0)
    fr(g, "Marble", -3.2, .1, 2.2, 2.6, 1.8, .5, 2.2, 1.4, -.1, 0, .06, 0, .1)
    fr(g, "Marble", 2.6, -1.3, .1, 3.2, 1.5, .5, 2.9, 1.3, 0, 0, .3, .3)
    rubble(g, (("MarbleDark", .4, 1.6, 1.3, .9, .7, .5), ("Marble", 4, .9, .9, .8, .5, 1.1), ("Brick", 1, -2, .8, .5, .4, .3)))
    ash(g, 2.6, .1, .78, 2.6, 1.1, .2)


def bridge_rail(g):
    """다리 난간 한 칸(길이 40): 막힌 판에 X 살, 다섯 기둥. 옛 다리의 부서진 난간을 덮어씌운다"""
    bx(g, "Travertine", 0, 0, -.2, 40, 1.7, .7, .08)
    for i, (a, b) in enumerate(((-18.8, -13), (-11, -1), (1, 11), (13, 18.8))):
        ln, c = b - a, (a + b) / 2
        bx(g, "MarbleDark", c, 0, .4, ln, 1.0, 2.6, .03)
        k = round(ln / 3.2)
        for j in range(k):
            x, w = a + ln * (j + .5) / k, ln / k - .3
            for s in (-1, 1):
                for u in (-1, 1):
                    bar(g, "Travertine", (x - w / 2 * u, s * .52, .7), (x + w / 2 * u, s * .52, 2.8), .3, .16 if u > 0 else .22)
                fr(g, "Bronze", x, s * .56, 1.5, .62, .36, .5, .4, .2)
                bx(g, "Travertine", x - w / 2 - .15, s * .52, .5, .3, .24, 2.5, 0)
        bx(g, "Travertine", c, 0, 2.96, ln, 1.5, .42, .1)
        ash(g, c - ln * .1, 0, 3.36, ln * .5, 1.0, .2, .01)
    for i, x in enumerate((-19.4, -12, 0, 12, 19.4)):
        w = 1.2 if abs(x) > 19 else 1.9
        bx(g, "Travertine", x, 0, -.2, w, 2.0, 4.2, .1)
        bx(g, "MarbleDark", x, 0, 3.98, w + .3, 2.3, .4, .1)
        if abs(x) < 19:
            fr(g, "Travertine", x, 0, 4.36, 1.5, 1.5, .7 if i != 2 else .4, .5, .5)
            for s in (-1, 1):
                fr(g, "Bronze", x, s * 1.0, 1.5, 1.0, .3, 1.2, .6, .16)


# ---------------------------------------------------------------- 살림
def bush(g, x, y, z, h, k):
    """마른 덤불: 꺾인 가지 여섯 + 남은 잎 덩이"""
    for i in range(6):
        a = PI / 3 * i + k
        r, q = .5 + .16 * ((i * 5 + int(k * 7)) % 4), h * (.7 + .1 * ((i * 3) % 4))
        p = (x + .16 * math.cos(a), y + .16 * math.sin(a), z)
        m = (x + r * math.cos(a), y + r * math.sin(a), z + q * .55)
        t = (x + r * 1.7 * math.cos(a + .4), y + r * 1.7 * math.sin(a + .4), z + q)
        bar(g, "Wood", p, m, .17)
        bar(g, "Wood", m, t, .1)
        bar(g, "Wood", m, (m[0] + .5 * math.cos(a - 1), m[1] + .5 * math.sin(a - 1), z + q * .95), .08)
        if i % 2 == int(k) % 2:
            fr(g, "Sand", *t[:2], t[2] - .3, .6, .5, .5, .3, .24, rz=a)
            fr(g, "Herb", m[0], m[1], m[2] + .1, .7, .5, .45, .3, .3, rz=-a)


def planter(g, w, d):
    """돌 화단: 막돌 테 + 갓돌 + 마른 흙과 덤불"""
    bx(g, "Basalt", 0, 0, -.6, w - .5, d - .5, 1.9, .05)
    for ax, at, a in (("-y", -d / 2 + .25, w), ("+y", d / 2 - .25, w), ("-x", -w / 2 + .25, d), ("+x", w / 2 - .25, d)):
        face(g, ("MarbleDark", "BasaltLight", "MarbleDark"), ax, at if ax[0] == "+" else at, -a / 2 + .25, a / 2 - .25, -.5, 1.35, .92, 1.7, .25, int(a), None, .12, 23)
    for s in (-1, 1):                                                                             # 갓돌: 귀퉁이 하나는 깨져 떨어졌다
        n = round(w / 3)
        for i in range(n):
            if s > 0 and i == n - 1:
                continue
            bx(g, "MarbleDark", -w / 2 + w * (i + .5) / n, s * (d / 2 - .45), 1.34 + .03 * (i % 2), w / n - .06, 1.0, .4, .1, rz=.012 * (i % 3 - 1))
        n = max(1, round((d - 1.8) / 3))
        for i in range(n):
            bx(g, "MarbleDark", s * (w / 2 - .45), -d / 2 + .93 + (d - 1.86) * (i + .5) / n, 1.36, 1.0, (d - 1.86) / n - .06, .4, .1)
    bx(g, "Soot", 0, 0, 1.2, w - 1.7, d - 1.7, .34, .1)
    for x, y, a, b, h, rz in ((-.2, .1, .4, .5, .4, .2), (.22, -.12, .34, .4, .3, -.3)):
        fr(g, "Soot", x * w, y * d, 1.5, a * w, b * d, h, a * w * .4, b * d * .4, rz=rz)
    for i, (x, y, h) in enumerate(((-.3, -.12, 2.6), (-.05, .14, 3.4), (.22, -.1, 2.2), (.32, .16, 2.8))):
        bush(g, x * w, y * d, 1.6, h, i * .8)
    fr(g, "MarbleDark", w / 2 + .5, d / 2 + .3, -.1, 1.7, 1.0, .5, 1.5, .8, rz=.5, rx=.12)
    ash(g, -w * .2, -d / 2 + .5, 1.76, w * .3, .7, .14)


def bench(g):
    """돌 의자: 앉는 판 둘·소용돌이 다리·쇠 꺾쇠. 폭 8.2 높이 2.5"""
    for x, w, z in ((-2.06, 4.06, 1.9), (2.06, 4.06, 1.86)):
        bx(g, "Marble", x, 0, z, w, 2.4, .42, .12)
        bx(g, "MarbleDark", x, 0, z - .22, w - .3, 2.0, .24, .04)
    for x in (-3.0, 0, 3.0):
        bx(g, "MarbleDark", x, 0, -.4, 1.2, 2.1, .7, .08)
        fr(g, "MarbleDark", x, 0, .28, .8, 1.5, .8, .7, 1.1)
        fr(g, "MarbleDark", x, 0, 1.06, .7, 1.1, .64, .9, 1.9)
        for s in (-1, 1):
            fr(g, "Marble", x, s * .82, .28, .9, .5, .55, .7, .3, 0, -s * .1)
    for y in (-.6, .6):
        bx(g, "Iron", 0, y, 2.24, .9, .16, .1, 0)
    ash(g, -2.4, .4, 2.3, 2.4, 1.2, .14, .1)
    ash(g, 3.2, -.3, 2.27, 1.2, 1.1, .14, -.2)
    fr(g, "Marble", 4.1, -1.5, -.05, .8, .6, .4, .6, .4, rz=.6)


def wheel(g, x, y, r=2.1):
    """살바퀴: 테 열 토막·쇠테·살 여덟·굴통"""
    n = 10
    for i in range(n):
        a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n
        for m, r0, r1, t in (("Wood", r - .34, r - .06, .22), ("Iron", r - .08, r, .26)):
            q = [(x + rr * math.cos(c), r + rr * math.sin(c)) for rr, c in ((r0, a), (r1, a), (r1, b), (r0, b))]
            hexa(g, m, [(u, y - t, v) for u, v in q], [(u, y + t, v) for u, v in q])
    for i in range(8):
        a = PI / 4 * i + .2
        bar(g, "WoodLight", (x + .2 * math.cos(a), y, r + .2 * math.sin(a)), (x + (r - .3) * math.cos(a), y, r + (r - .3) * math.sin(a)), .17, .2)
    R.seg_cyl(g["Wood"], (x, y - .42, r), (x, y + .42, r), .42, .42, 8)
    R.seg_cyl(g["Iron"], (x, y - .52, r), (x, y + .52, r), .2, .2, 6)


def cart_body(g):
    """짐수레: 끌채는 +x(로블록스 -x) 쪽"""
    for i in range(5):
        bx(g, "WoodLight" if i % 2 else "Wood", -.05 * (i % 2), -1.88 + .94 * i, 2.66 + .02 * (i % 3), 8.2, .9, .24, .04)
    for y in (-1.6, 1.6):
        bx(g, "Wood", .4, y, 2.26, 9.6, .36, .42, .05)
        bar(g, "Wood", (4.6, y, 2.45), (9.8, y * .86, 1.1), .32, .34)
        for z, x in ((3.1, 0), (3.72, .1), (4.34, -.1)):
            bx(g, "WoodLight", x, y * 1.45, z, 8.1, .16, .54, .03)
        for x in (-3.7, -1.2, 1.3, 3.8):
            bx(g, "Wood", x, y * 1.54, 2.4, .3, .22, 2.7, .03)
            bx(g, "Iron", x, y * 1.62, 3.3, .14, .1, .14, 0)
    bx(g, "Wood", 9.4, 0, 1.0, .3, 3.2, .3, .05)
    for z in (3.1, 3.74):
        bx(g, "WoodLight", 3.96, 0, z, .16, 4.5, .56, .03)
    R.seg_cyl(g["Iron"], (-.6, -3.3, 2.1), (-.6, 3.3, 2.1), .14, .14, 6)
    bx(g, "Wood", -.6, 0, 1.9, .5, 4.4, .4, .04)
    for y in (-2.9, 2.9):
        wheel(g, -.6, y)
    bar(g, "Iron", (-4.0, -2.0, 2.7), (-4.0, 2.0, 2.7), .12)


def cart_full(g):
    """짐 실은 수레: 돌덩이·자루·통나무"""
    cart_body(g)
    for m, x, y, w, d, h, rz in (("BasaltLight", 2.2, .7, 2.6, 2.3, 1.9, .2), ("Basalt", .2, -.7, 2.4, 2.4, 2.3, .6), ("BasaltLight", -1.9, .6, 2.5, 2.2, 1.6, -.3), ("Basalt", -3, -1.0, 1.7, 1.6, 1.5, .3), ("BasaltLight", 2.6, -1.3, 1.6, 1.4, 1.3, .8)):
        fr(g, m, x, y, 2.86, w, d, h, w * .66, d * .7, w * .08, -.1, rz)
        fr(g, m, x - w * .2, y + .2, 2.86 + h * .6, w * .6, d * .6, h * .6, w * .3, d * .36, 0, 0, rz + .5)
    fr(g, "Lava", .3, -.9, 5.14, .5, .12, .1, .4, .06, rz=.7)
    for i, y in enumerate((-.5, .4)):
        bar(g, "Leather", (-4.1, y * 3, 4.6), (4.0, y * 3.6, 4.9), .14)


def crate(g):
    """나무 상자 3.6: 널·테·쇠 귀"""
    s = 3.6
    e = s / 2
    bx(g, "Wood", 0, 0, .06, s - .3, s - .3, s - .3, 0)
    for ax in ("-y", "+y", "-x", "+x"):
        at = (e - .16) * (-1 if ax[0] == "-" else 1)
        for i in range(3):
            pil(g, "WoodLight", ax, at, 0, .34 + .98 * i, s - .5, .94, .08 + .02 * ((i + len(ax)) % 2), .05)
    for i in range(4):
        bx(g, "WoodLight", -e + .5 + (s - 1) * (i + .5) / 4 - 0, 0, s - .28, (s - 1) / 4 - .05, s - .5, .18, 0)
    for z in (.0, s - .42):                                                                        # 가로 테
        for v in (-1, 1):
            bx(g, "Wood", 0, v * (e - .13), z, s, .3, .42, 0)
            bx(g, "Wood", v * (e - .13), 0, z, .3, s - .6, .42, 0)
    for x in (-1, 1):
        for y in (-1, 1):
            bx(g, "Wood", x * (e - .16), y * (e - .16), .4, .34, .34, s - .8, 0)
            for z in (-.03, s - .47):
                bx(g, "Iron", x * (e - .22), y * (e - .22), z, .52, .52, .5, 0)


def crate_stack(g):
    """상자 셋 + 자루: 폭 7 높이 6.6"""
    for x, y, z, rz, k in ((-1.7, .2, 0, .1, 1), (2.1, .5, 0, -.2, .86), (-1.2, .3, 3.62, .45, .8)):
        L.transformed(g, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(k, 4), crate)
    for x, y, z, s in ((1.4, -2.1, 0, 1.0), (2.2, .4, 3.1, .85)):
        fr(g, "Linen", x, y, z, 1.7 * s, 1.5 * s, .8 * s, 1.9 * s, 1.7 * s, rz=.3)
        fr(g, "Linen", x, y, z + .78 * s, 1.88 * s, 1.66 * s, .7 * s, .6 * s, .5 * s, .1, 0, .3)
        fr(g, "Linen", x + .1, y, z + 1.44 * s, .44 * s, .36 * s, .36 * s, .7 * s, .6 * s, 0, 0, .3)


def barrel(g):
    """나무통: 널 열 쪽 · 쇠테 셋 · 들어간 뚜껑. 높이 3.6 지름 2.5"""
    n = 10
    for i in range(n):
        a, b = 2 * PI * i / n + .015, 2 * PI * (i + 1) / n - .015
        p = [[(rr * math.cos(c), rr * math.sin(c), z) for rr, c in ((r - .2, a), (r, a), (r, b), (r - .2, b))] for z, r in ((0, 1.02), (1.8, 1.26), (3.6, 1.02))]
        m = "Wood" if i % 2 else "WoodLight"
        hexa(g, m, p[0], p[1])
        hexa(g, m, p[1], p[2])
    for z in (.1, 3.3):
        lathe(g, "Wood", 0, 0, z, [(.96, 0), (.96, .12)], 10)
    for z, r0, r1 in ((.4, 1.1, 1.14), (1.66, 1.29, 1.29), (2.94, 1.14, 1.1)):
        lathe(g, "Iron", 0, 0, z, [(r0, 0), (r1, .26)], 10)
    fr(g, "Iron", .3, .2, 3.4, .5, .4, .14, .3, .3)


def amphora(g):
    """항아리(암포라): 각진 배·두 손잡이·칠한 띠. 높이 3.9"""
    lathe(g, "Terracotta", 0, 0, 0, [(.34, 0), (.4, .14), (.3, .24), (.66, .9), (.86, 1.6), (.8, 2.2), (.34, 2.75), (.28, 3.35), (.46, 3.5), (.46, 3.7), (.3, 3.7), (.24, 3.4)], 9)
    lathe(g, "Basalt", 0, 0, 1.5, [(.87, 0), (.885, .12), (.865, .3)], 9)
    lathe(g, "Brick", 0, 0, 2.02, [(.85, 0), (.77, .24)], 9)
    for k in (-1, 1):
        bar(g, "Terracotta", (k * .26, 0, 3.3), (k * .82, 0, 3.05), .16, .22)
        bar(g, "Terracotta", (k * .8, 0, 3.12), (k * .68, 0, 2.2), .16, .22)


def amphora_lying(g):
    """누운 항아리와 깨진 조각. 아가리는 -x(로블록스 +x)"""
    M = Matrix.Translation((1.7, 0, .84)) @ Matrix.Rotation(-PI / 2 - .06, 4, "Y") @ Matrix.Rotation(.3, 4, "Z")
    L.transformed(g, M, amphora)
    for x, y, rz in ((-2.5, .7, .4), (-2.9, -.5, 1.2), (-1.9, -1.2, 2)):
        fr(g, "Terracotta", x, y, -.02, .6, .45, .12, .4, .3, rz=rz, rx=.2)
    fr(g, "Soot", -2.5, .1, -.02, 1.4, .8, .07, 1.1, .5, rz=.2)


def amphora_group(g):
    """항아리 무더기: 선 것 넷, 기댄 것 하나, 나무 받침"""
    bx(g, "Wood", 0, .2, 0, 4.6, .3, .3, .04)
    bx(g, "Wood", 0, 1.5, 0, 4.6, .3, .3, .04)
    for x, y, k, t, rz in ((-1.5, .9, 1, 0, .3), (.3, 1.0, .92, 0, 1.1), (1.9, .8, 1.04, 0, 2.2), (-.6, -.9, .86, 0, .7), (1.5, -.9, .9, -.32, 0)):
        L.transformed(g, Matrix.Translation((x, y, .02)) @ Matrix.Rotation(t, 4, "X") @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(k, 4), amphora)


def tent(g, cloth):
    """천막 가게: 처진 줄무늬 천·당김줄·말뚝, 안에 탁자와 물건·앉을 자리. 폭 12.5 깊이 9.7, 앞(-y)이 낮다"""
    W, D = 12.5, 9.7
    for x in (-W / 2, W / 2):
        for y, h in ((-D / 2, 7.3), (D / 2, 9.3)):
            bar(g, "Wood", (x, y, -.4), (x * .99, y, h + .5), .36)
            lathe(g, "Bronze", x * .99, y, h + .45, [(.2, 0), (.26, .16), (.06, .5)], 6)
            s, t = (1 if x > 0 else -1), (1 if y > 0 else -1)
            bar(g, "Leather", (x, y, h), (x + s * 1.9, y + t * 1.4, .3), .09)
            bar(g, "Wood", (x + s * 1.9, y + t * 1.4, -.3), (x + s * 2.1, y + t * 1.55, .7), .22)
    n, m = 7, 5
    y0, y1 = -D / 2 - 1.1, D / 2 + .7

    def z(u, v):                                                                                   # 천 높이: 앞뒤 기울기 + 처짐
        return 7.1 + 2.35 * v - 1.0 * math.sin(PI * min(1, max(0, v))) * (.55 + .45 * math.sin(PI * u)) - .25 * math.sin(PI * u)
    for i in range(n):
        for j in range(m):
            p = [(a, b, z(a, b)) for a, b in ((i / n, j / m), ((i + 1) / n, j / m), ((i + 1) / n, (j + 1) / m), (i / n, (j + 1) / m))]
            p = [(-W / 2 - .5 + (W + 1) * a, y0 + (y1 - y0) * b, c) for a, b, c in p]
            hexa(g, "Linen" if i % 2 else cloth, [(a, b, c) for a, b, c in p], [(a, b, c + .16) for a, b, c in p])
        a = -W / 2 - .5 + (W + 1) * (i + .5) / n                                                   # 앞 드림천
        q = z((i + .5) / n, 0)
        w = (W + 1) / n
        hexa(g, "Linen" if i % 2 else cloth, [(a - .5 * w * .3, y0 - .12, q - 1.4 + .2 * (i % 3)), (a + .5 * w * .3, y0 - .12, q - 1.4 + .2 * (i % 3)), (a + .5 * w * .3, y0, q - 1.4 + .2 * (i % 3)), (a - .5 * w * .3, y0, q - 1.4 + .2 * (i % 3))],
             [(a - w / 2, y0 - .06, q + .1), (a + w / 2, y0 - .06, q + .1), (a + w / 2, y0 + .06, q + .1), (a - w / 2, y0 + .06, q + .1)])
    for i in range(4):                                                                              # 탁자
        bx(g, "WoodLight" if i % 2 else "Wood", .4, -1.05 + .7 * i, 2.5, 8.2, .66, .24, .04)
    for x in (-3.2, 4.0):
        bar(g, "Wood", (x, -1.1, 0), (x, 1.0, 2.5), .26)
        bar(g, "Wood", (x, 1.1, 0), (x, -1.0, 2.5), .26)
    bar(g, "Wood", (-3.2, 0, 1.1), (4.0, 0, 1.1), .22)
    L.transformed(g, Matrix.Translation((3.4, .3, 2.72)) @ Matrix.Scale(.5, 4), amphora)
    L.transformed(g, Matrix.Translation((2.5, .5, 2.72)) @ Matrix.Scale(.42, 4), amphora)
    lathe(g, "Bronze", .9, 0, 2.72, [(.3, 0), (.7, .35), (.78, .6), (.68, .6), (.4, .3)], 8)
    for i, (c, rz) in enumerate(((cloth, .1), ("Linen", -.08), (cloth, .2))):
        fr(g, c, -.7, .1, 2.72 + .32 * i, 1.5, 1.1, .32, 1.4, 1.0, rz=rz)
    fr(g, "Wood", -2.4, 0, 2.72, 1.4, 1.2, .5, 1.6, 1.4)
    for x, y in ((-2.7, -.2), (-2.2, .2), (-2.5, .35), (-2.05, -.3)):
        fr(g, "Terracotta", x, y, 3.1, .44, .44, .3, .26, .26, rz=x)
    bx(g, "WoodLight", 2.6, 3.0, 1.0, 3.2, 1.1, .24, .05)                                              # 뒤 앉을 자리
    for x in (1.4, 3.8):
        bx(g, "Wood", x, 3.0, 0, .3, .9, 1.0, .03)
    fr(g, cloth, 2.4, 3.0, 1.24, 1.8, 1.1, .2, 1.6, .9)


def woodpile(g):
    """장작더미: 말뚝 넷 사이 각진 토막 여섯 줄 + 도끼 박힌 모탕. 길이(y) 9"""
    k = 0
    for row, xs in enumerate(((-1.75, -.6, .6, 1.75), (-1.2, 0, 1.2), (-1.7, -.55, .62, 1.72), (-.9, .3, 1.3))):
        for x in xs:
            z, ln, o = .55 + row * .92, 8.2 + .3 * ((k * 5) % 4), .25 * ((k * 3) % 4 - 1.5)
            chunk(g, "Wood", (x, o - ln / 2, z), (x + .05 * (k % 3 - 1), o + ln / 2, z), .6, .55, 6, .5 * k)
            for s in (-1, 1):
                chunk(g, "WoodLight", (x, o + s * (ln / 2 - .1), z), (x + .02, o + s * (ln / 2 + .05), z), .44, .4, 6, .5 * k)
            k += 1
    for x in (-2.55, 2.55):
        for y in (-2.8, 2.8):
            bar(g, "Wood", (x, y, -.4), (x * 1.05, y, 4.5), .3)
    ash(g, -.2, .6, 3.95, 1.8, 5, .22, .05)
    chunk(g, "Wood", (4.2, -2.6, -.2), (4.2, -2.6, 1.7), 1.05, .95, 7, .4)
    chunk(g, "WoodLight", (4.2, -2.6, 1.68), (4.2, -2.6, 1.76), .8, .78, 7, .4)
    bar(g, "Wood", (4.1, -2.5, 2.1), (5.7, -1.5, 3.6), .18)
    fr(g, "Iron", 4.15, -2.5, 1.7, .2, .9, .7, .34, .6, rz=.56)


def scaffold(g):
    """비계(폭 23): 밧줄로 묶은 통나무 기둥, 널 발판 두 층, 사다리, 도르래와 벽돌 든 바구니. 앞 = -y, 벽은 +y"""
    w = 23
    for i, x in enumerate((-w / 2, 0, w / 2)):
        for y, h in ((-3.4, 16.4), (0, 18)):
            chunk(g, "Wood", (x, y, -.5), (x + .12 * (i - 1), y, h * .52), .4, .36, 6, i)
            chunk(g, "Wood", (x + .12 * (i - 1), y, h * .5), (x, y + .1, h + .4 * i), .36, .3, 6, i + .4)
            for z in (6.5, 12.7):
                lathe(g, "Leather", x + .06 * (i - 1), y, z, [(.5, 0), (.52, .4)], 6)
        for z in (6.4, 12.6):
            bar(g, "Wood", (x, -4.1, z + .2), (x, .8, z + .2), .34)
    for z in (6.75, 12.95):
        for y in (-3.4, 0):
            bar(g, "Wood", (-w / 2 - .8, y - .32, z - .2), (w / 2 + .8 if z < 10 else w * .14, y - .32, z - .2), .26)
    for j, y in enumerate((-3.2, -2.3, -1.4, -.5)):                                                   # 발판 널: 길이가 제각각
        for z, a, b in ((6.95, -w / 2 - 1.3 + .4 * (j % 2), .4), (6.95 + .02, .2, w / 2 + .5 + .4 * ((j + 1) % 2)), (13.15, -w / 2 - .7 + .3 * (j % 3), w * .1 + .7 * (j % 2))):
            bx(g, "WoodLight" if (j + int(a)) % 2 else "Wood", (a + b) / 2, y, z, b - a, .82, .22, .04, rz=.004 * (j - 1))
    bar(g, "Wood", (-w / 2, -3.9, .4), (-.4, -3.9, 12.4), .26)
    bar(g, "Wood", (w / 2, -3.9, .4), (.4, -3.9, 12.4), .26)
    bar(g, "Wood", (-w / 2, -3.4, 15.4), (w * .1, -3.4, 15.6), .22)
    for s in (-.85, .85):                                                                              # 사다리(위층 발판 쪽)
        bar(g, "Wood", (-w / 2 + 3 + s, -6.6, -.2), (-w / 2 + 3 + s, -3.9, 14.4), .24)
    for k in range(11):
        t = (k + .7) / 11.4
        bar(g, "WoodLight", (-w / 2 + 2.1, -6.6 + 2.7 * t, -.2 + 14.6 * t), (-w / 2 + 3.9, -6.6 + 2.7 * t, -.2 + 14.6 * t), .16)
    bar(g, "Wood", (0, .2, 17.6), (0, -6.4, 17.9), .32)                                                  # 도르래
    R.seg_cyl(g["Iron"], (-.2, -6.0, 17.3), (.2, -6.0, 17.3), .5, .5, 8)
    bar(g, "Leather", (0, -6.45, 17.4), (0, -6.45, 10.6), .1)
    fr(g, "Leather", 0, -6.45, 9.0, 1.1, 1.1, 1.2, 1.6, 1.6)
    for s in (-1, 1):
        bar(g, "Leather", (s * .7, -6.45, 10.1), (0, -6.45, 11.2), .08)
    for i in range(3):
        fr(g, "Brick", -.4 + .4 * i, -6.45 + .2 * (i % 2), 9.9, .5, .9, .5, .46, .86, rz=.2 * i)
    for i in range(12):                                                                                   # 발판 위 벽돌 줄
        bx(g, "Brick", -w * .34 + 1.1 * (i % 4) + .2 * (i // 4), -1.7 + .02 * i, 7.2 + .5 * (i // 4), 1.0, .6, .46, .04, rz=.04 * (i % 3 - 1))
    fr(g, "Wood", w * .2, -1.6, 7.2, 1.5, 1.2, .8, 2.1, 1.8)
    fr(g, "MarbleDark", w * .2, -1.6, 7.7, 1.6, 1.3, .3, 1.2, .9)


def banner_pole(g):
    """빨랫줄 깃대(높이 16.5)"""
    for x, y, w, h, rz in ((.7, .4, 1.3, .8, .3), (-.6, .7, 1.2, .9, 1), (-.2, -.8, 1.4, .7, .5)):
        fr(g, "MarbleDark", x, y, -.3, w, w * .9, h + .3, w * .7, w * .6, rz=rz)
    chunk(g, "Wood", (0, 0, -.6), (.06, 0, 8.4), .48, .4, 6)
    chunk(g, "Wood", (.06, 0, 8.2), (0, 0, 16.2), .4, .3, 6, .5)
    for z in (3, 8.1, 14.9):
        lathe(g, "Iron", .03, 0, z, [(.5, 0), (.5, .3)], 6)
    lathe(g, "Bronze", 0, 0, 16.1, [(.36, 0), (.46, .2), (.2, .45), (.32, .7), (.02, 1.3)], 6)
    R.seg_box(g["Iron"], (0, -.7, 15.5), (0, .7, 15.5), .16, .16)


def banner(g, cloth, trim, cut):
    """줄에 거는 깃발(원점 = 줄 높이, 천은 y 로 폭 3). cut = 끝 모양"""
    n = 4
    for i in range(n):
        y0, y1 = -1.5 + 3 * i / n, -1.5 + 3 * (i + 1) / n
        w0, w1 = (.12 if i % 2 else -.12), (-.12 if i % 2 else .12)
        b0, b1 = [(-3.4, -4.1, -3.2, -3.9, -3.3), (-3.0, -3.6, -4.3, -3.6, -3.0), (-3.8, -3.2, -3.9, -2.6, -3.5)][cut][i:i + 2]
        for m, za, zb, o in ((cloth, (-.1, -.1), (b0, b1), .05), (trim, (-.55, -.55), (-.95, -.95), .09)):
            hexa(g, m, [(w0 - o, y0, zb[0]), (w1 - o, y1, zb[1]), (w1 + o, y1, zb[1]), (w0 + o, y0, zb[0])], [(w0 - o, y0, za[0]), (w1 - o, y1, za[1]), (w1 + o, y1, za[1]), (w0 + o, y0, za[0])])
    q = [(0, -1.3), (.55, -2.0), (0, -2.7), (-.55, -2.0)]
    hexa(g, trim, [(-.17, a, b) for a, b in q], [(.17, a, b) for a, b in q])
    for y in (-1.25, 0, 1.25):
        bx(g, "Leather", 0, y, -.3, .3, .2, .42, 0)


def signpost(g):
    """갈림길 표지 기둥(높이 10): 돌무더기 밑·쇠테·청동 불꽃 꼭지"""
    for x, y, w, h, rz in ((.8, .5, 1.6, 1.0, .3), (-.8, .6, 1.5, 1.3, 1), (-.3, -.9, 1.7, .9, .6), (.7, -.7, 1.2, 1.4, .1)):
        fr(g, "MarbleDark", x, y, -.4, w, w * .9, h + .4, w * .66, w * .6, .05, 0, rz)
    chunk(g, "Wood", (0, 0, -.5), (.05, 0, 5), .56, .5, 5, .3)
    chunk(g, "Wood", (.05, 0, 4.8), (0, 0, 9.6), .5, .42, 5, .7)
    for z in (1.6, 4.2, 9.1):
        lathe(g, "Iron", .03, 0, z, [(.6, 0), (.6, .26)], 6)
    fr(g, "Bronze", 0, 0, 9.5, 1.0, 1.0, .3, .8, .8)
    fr(g, "Bronze", 0, 0, 9.78, .4, .4, .5, .7, .7, rz=.4)
    fr(g, "Bronze", 0, 0, 10.26, .7, .7, .9, .06, .06, .12, 0, .4)
    ash(g, -.8, .6, 1.25, .9, .7, .14, 1)


def sign_arm(g):
    """표지 팔(길이 6.5, -y 로 뻗는다. 원점 = 기둥 속): 갈라진 널 둘·쇠띠·화살 끝"""
    for z, a, b, m in ((-.72, .5, -5.0, "WoodLight"), (.03, .7, -5.2, "Wood")):
        bx(g, m, -.72, (a + b) / 2, z, .3, a - b, .7, .05)
    hexa(g, "WoodLight", [(-.86, -4.95, -.74), (-.58, -4.95, -.74), (-.58, -6.4, .0), (-.86, -6.4, .0)], [(-.86, -4.95, .74), (-.58, -4.95, .74), (-.58, -6.38, .06), (-.86, -6.38, .06)])
    for y in (-.1, -4.6):
        bx(g, "Iron", -.72, y, -.8, .4, .3, 1.6, .03)
    for y, z in ((-1.4, .3), (-2.4, .3), (-3.4, .3)):                                                  # 새긴 불꽃 표
        fr(g, "Bronze", -.9, y, z - .5, .1, .5, .42, .1, .62)
        fr(g, "Bronze", -.9, y, z - .1, .1, .6, .5, .08, .06, 0, .1)
    bar(g, "Iron", (-.6, .3, -1.6), (-.66, -1.6, -.76), .14)


def marker(g):
    """순간이동 표석: 두 단·네 귀 말뚝·빛나는 문자가 새겨진 검은 선돌, 청동 화로. 높이 11"""
    for w, z, h, m in ((9, -.6, 1.5, "BasaltLight"), (6.6, .88, .9, "MarbleDark")):
        bx(g, "Basalt", 0, 0, z, w - .5, w - .5, h - .1, .05)
        for ax in ("-y", "+y", "-x", "+x"):
            face(g, (m, "BasaltLight", m), ax, (w / 2 - .25) * (-1 if ax[0] == "-" else 1), -w / 2 + .25, w / 2 - .25, max(z, -.1), z + h, h, 2.2, .24, int(w), None, .1, 41)
        k = 3
        for i in range(k):
            for j in range(k):
                if (i, j) != (1, 1):
                    bx(g, m if (i + j) % 2 else "MarbleDark", (i - 1) * w / k, (j - 1) * w / k, z + h - .1, w / k - .06, w / k - .06, .16 + .03 * ((i * 2 + j) % 3), .05)
    for x in (-1, 1):
        for y in (-1, 1):
            k = 3.0 + .5 * x * y
            fr(g, "Basalt", x * 3.75, y * 3.75, .8, 1.3, 1.3, k - .8, 1.0, 1.0)
            bx(g, "Bronze", x * 3.75, y * 3.75, k - .1, 1.24, 1.24, .26, .05)
            fr(g, "Basalt", x * 3.75, y * 3.75, k + .14, .96, .96, .7, .2, .2)
    fr(g, "Basalt", 0, 0, 1.8, 3.1, 2.8, .7, 2.8, 2.5)
    fr(g, "Basalt", 0, 0, 2.45, 2.7, 2.3, 6.6, 2.2, 1.9)
    for s in (-1, 1):                                                                                  # 문자: 네온 홈
        y = lambda z: s * (1.17 - .03 * (z - 2.4))
        for z, w, x in ((7.6, 1.2, 0), (6.7, .5, -.4), (6.7, .3, .45), (5.8, 1.0, .1), (4.9, .4, .4), (4.9, .6, -.35), (4.0, 1.2, 0)):
            bx(g, "Rune", x, y(z), z, w, .14, .16, 0)
        for x, z, h in ((-.55, 5.9, 1.7), (.6, 5.0, 1.8), (0, 4.1, 1.7), (.05, 6.8, .8)):
            bx(g, "Rune", x, y(z + h / 2), z, .15, .16, h, 0)
        for z in (3.5, 8.4):
            bx(g, "Bronze", 0, 0, z, 2.86 - .07 * (z - 2.4), 2.5 - .06 * (z - 2.4), .3, .05)
    lathe(g, "Bronze", 0, 0, 9.0, [(.8, 0), (1.0, .2), (.8, .4), (1.5, .85), (1.7, 1.3), (1.4, 1.3), (1.2, .95)], 8)
    for x, y, w, rz in ((-.4, .3, .9, .3), (.4, -.3, .9, .9)):
        fr(g, "Soot", x, y, 9.9, w, w, .4, w * .6, w * .6, rz=rz)
    for x, y, h, w, dx, rz in ((0, 0, 1.9, .9, .18, .3), (.45, .3, 1.2, .6, -.14, .9), (-.45, -.2, 1.3, .55, .2, 1.3)):
        fr(g, "Rune", x, y, 10.1, w, w * .8, h * .45, w * 1.1, w * .9, dx * .4, .05, rz)
        fr(g, "Rune", x, y, 10.1 + h * .44, w * 1.06, w * .86, h * .56, .06, .06, dx, -.1, rz)
    ash(g, -2.4, 1.6, 1.84, 1.5, 2.6, .18, .1)
    ash(g, 3.4, -.6, .98, .9, 3.6, .16)


# ---------------------------------------------------------------- 나무
def branch(g, pts, rs, twigs=(), ashes=()):
    """꺾인 가지: 토막마다 비틀림이 다르고 끝은 갈라져 부러졌다. twigs = (어디서(0~1), 방향, 길이)"""
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        d = (b - a).normalized() * rs[i] * .4
        last = i == len(pts) - 2
        chunk(g, "Soot", a - d, b, rs[i], rs[i + 1], 5 if rs[i] > .5 else 4, i * 1.1 + pts[0][2], rs[i + 1] * 2.2 if last else 0)
        if last and rs[i + 1] > .24:
            chunk(g, "Wood", b - d, b + d * 1.4, rs[i + 1] * .55, rs[i + 1] * .3, 4, .6)
    for i, v, ln in twigs:
        a = Vector(pts[int(i)]).lerp(Vector(pts[int(i) + 1]), i % 1)
        v = Vector(v).normalized()
        m = a + v * ln * .55
        e = m + (v + Vector((.25, -.2, .45))).normalized() * ln * .5
        chunk(g, "Soot", a, m, .24, .17, 4, i)
        chunk(g, "Soot", m, e, .16, .07, 4, i + 1, .12)
    for i, w, ln in ashes:                                                                          # 가지 윗면의 재
        a, b = Vector(pts[int(i)]), Vector(pts[int(i) + 1])
        p, d = a.lerp(b, i % 1), (b - a).normalized()
        r = rs[int(i)] * (1 - i % 1) + rs[int(i) + 1] * (i % 1)
        up = (Vector((0, 0, 1)) - d * d.z).normalized()
        bar(g, "Sand", p - d * ln / 2 + up * r * .86, p + d * ln / 2 + up * r * .86, w, .22)


def trunk(g, pts, rs, scar):
    """줄기: 토막 + 갈라진 껍질 판 + 벼락 맞아 벌어진 속살(scar = 방향 각, 아래, 위)"""
    n = len(pts) - 1
    for i in range(n):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        d = (b - a).normalized() * .35
        last = i == n - 1
        chunk(g, "Soot", a - d, b, rs[i], rs[i + 1], 7, i * .9, 1.5 if last else 0)
        if last:
            chunk(g, "Wood", b - d * 2, b + d * 1.6, rs[-1] * .6, rs[-1] * .34, 5, .3, .4)

    def on(z):
        for i in range(n):
            if pts[i][2] <= z <= pts[i + 1][2]:
                t = (z - pts[i][2]) / (pts[i + 1][2] - pts[i][2])
                return Vector(pts[i]).lerp(Vector(pts[i + 1]), t), rs[i] + (rs[i + 1] - rs[i]) * t
        return Vector(pts[-1]), rs[-1]
    top = pts[-1][2] - 1.2
    for k in range(20):                                                                              # 껍질 판: 세로로 길쭉, 층층이 엇갈려
        z0 = .6 + (top - 3) * ((k * 7) % 20) / 20
        a = k * 2.4
        if abs((a - scar[0] + PI) % (2 * PI) - PI) < .5 and scar[1] - 1.5 < z0 < scar[2]:
            continue
        ln = 1.6 + .5 * (k % 4)
        (p, r), (q, s) = on(z0), on(min(top, z0 + ln))
        c = Vector((math.cos(a), math.sin(a), 0))
        R.seg_box(g["Basalt"], p + c * r * .9, q + c * (s * .9 + .05), .3, .5 + .12 * (k % 3), c)
    c = Vector((math.cos(scar[0]), math.sin(scar[0]), 0))
    zs = [scar[1] + (scar[2] - scar[1]) * t for t in (0, .33, .66, 1)]
    for z0, z1, w in ((zs[0], zs[1], .5), (zs[1] - .1, zs[2], .72), (zs[2] - .1, zs[3], .4)):
        (p, r), (q, s) = on(z0), on(z1)
        R.seg_box(g["Wood"], p + c * r * .9, q + c * s * .9, w, .34, c)


def roots(g, rows):
    """뿌리: (방향 각, 길이, 굵기)"""
    for i, (a, ln, r) in enumerate(rows):
        c, s = math.cos(a), math.sin(a)
        b = a + (.35 if i % 2 else -.35)
        p = [(.7 * c, .7 * s, 1.7), (1.7 * c, 1.7 * s, .7), (1.7 * c + (ln - 1.7) * .6 * math.cos(b), 1.7 * s + (ln - 1.7) * .6 * math.sin(b), .35), (ln * math.cos(b * .7 + a * .3), ln * math.sin(b * .7 + a * .3), -.5)]
        for j in range(3):
            chunk(g, "Soot", p[j], p[j + 1], r * (1 - .22 * j), r * (.8 - .22 * j), 5, i + j * .8)
        bar(g, "Sand", Vector(p[1]) + Vector((0, 0, r * .72)), Vector(p[2]) + Vector((0, 0, r * .55)), r * .8, .2)


def tree_a(g):
    """불탄 고목 가: 두 갈래로 크게 벌린 가지"""
    trunk(g, [(0, 0, -1), (.1, 0, 2.2), (.4, .1, 6.4), (.2, .3, 10.6), (.9, .2, 14.6), (1.5, .1, 18.4)], [1.9, 1.35, 1.15, 1.02, .8, .52], (-1.3, 3, 11))
    roots(g, ((.1, 4.6, .7), (1.5, 3.8, .6), (2.7, 4.4, .66), (4.0, 3.6, .62), (5.3, 4.3, .6)))
    branch(g, [(.1, .2, 10.2), (-2.4, .6, 12.4), (-4.6, .3, 15.6), (-5.0, .7, 19.4)], [.74, .6, .44, .24], ((1.4, (-1, -.4, .3), 2.6), (2.3, (.6, .6, .8), 2.4), (.7, (-.4, 1, .5), 2.0)), ((.6, .8, 2.0), (1.5, .6, 1.8)))
    branch(g, [(.5, .2, 12.2), (2.9, -.6, 13.4), (5.0, -.4, 16.2), (5.4, -1.0, 19.0)], [.66, .54, .38, .22], ((1.3, (1, .3, .2), 2.6), (2.4, (-.5, .3, 1), 2.0), (1.0, (.1, -1, .4), 2.2)), ((.5, .74, 1.9), (1.4, .54, 1.6)))
    branch(g, [(1.1, .2, 15.4), (.2, 2.0, 17.4), (.5, 3.0, 20.2)], [.5, .38, .2], ((1.2, (-1, .3, .5), 2.0),), ((.5, .5, 1.3),))
    branch(g, [(.4, 0, 7.4), (.9, -1.8, 8.2)], [.5, .34])


def tree_b(g):
    """불탄 고목 나: 한쪽으로 기운 줄기, 부러져 늘어진 큰 가지"""
    trunk(g, [(0, 0, -1), (-.1, 0, 2.4), (.5, -.2, 6.0), (1.5, -.1, 9.8), (2.0, .2, 13.4), (1.8, .3, 16.4)], [2.0, 1.4, 1.2, 1.0, .82, .6], (1.7, 2.4, 9.5))
    roots(g, ((.5, 4.0, .62), (1.9, 4.5, .7), (3.2, 5.0, .74), (4.6, 3.9, .6), (5.8, 3.6, .56)))
    branch(g, [(1.6, 0, 10.4), (-.8, .3, 12.0), (-3.2, .9, 12.4), (-5.4, .5, 14.4), (-5.8, .9, 17.4)], [.76, .64, .5, .36, .2], ((1.5, (-.2, 1, .7), 2.4), (2.5, (-.6, -.8, .5), 2.6), (3.4, (.8, .3, .7), 1.9)), ((.6, .8, 1.8), (1.5, .74, 2.0), (2.5, .5, 1.6)))
    branch(g, [(2.0, .2, 13.0), (3.8, .4, 15.2), (4.2, .2, 18.2), (5.0, .5, 20.6)], [.58, .44, .32, .18], ((1.4, (1, -.4, .3), 2.4), (2.2, (-1, .2, .6), 1.8)), ((.5, .56, 1.4),))
    branch(g, [(1.3, -.4, 9.2), (2.2, -2.4, 9.6), (2.7, -3.6, 7.4), (2.5, -4.0, 4.4)], [.6, .5, .34, .16], ((1.4, (.8, -.6, -.4), 1.8),), ((.5, .66, 1.4),))


def tree_c(g):
    """불탄 고목 다: 짧고 굵은 그루, 가지 둘"""
    trunk(g, [(0, 0, -1), (0, 0, 2.6), (-.3, .1, 6.2), (.1, 0, 9.6), (.8, -.2, 12.6)], [2.2, 1.65, 1.42, 1.2, .9], (-1.9, 2, 11))
    roots(g, ((0, 4.8, .8), (1.2, 4.0, .66), (2.4, 4.6, .76), (3.8, 4.2, .7), (5.1, 4.7, .7)))
    branch(g, [(.3, 0, 10.4), (2.6, .5, 13.0), (3.2, .2, 16.4), (4.6, .6, 19.2)], [.82, .64, .46, .24], ((1.3, (1, .5, .2), 2.6), (2.4, (-.7, .2, .8), 2.2), (1.8, (-.3, -1, .4), 2.0)), ((.6, .8, 2.0), (2.4, .4, 1.4)))
    branch(g, [(-.2, .1, 8.0), (-2.6, -.5, 9.8), (-4.0, -.2, 12.8), (-3.7, -.6, 16.0)], [.76, .6, .42, .22], ((1.3, (-1, .4, .4), 2.4), (2.3, (.6, -.7, .7), 2.2)), ((.5, .8, 2.0), (1.4, .56, 1.6)))
    branch(g, [(.0, -.8, 6.4), (.3, -2.6, 7.4), (.1, -3.4, 9.6)], [.56, .42, .24], ((1.4, (1, -.2, .5), 1.6),), ((.5, .56, 1.2),))


# ---------------------------------------------------------------- 큰 것
def tower_faces(g, mats, x0, x1, y0, y1, z0, z1, sides, k0=0, ok=None, ch=1.7, bw=2.7):
    for ax in sides:
        at = {"-y": y0, "+y": y1, "-x": x0, "+x": x1}[ax]
        a, b = (x0, x1) if ax[1] == "y" else (y0, y1)
        face(g, mats, ax, at, a, b, z0, z1, ch, bw, .26, k0 + len(ax) * 3 + (at > 0), ok and (lambda u, z, w, h, ax=ax: ok(ax, u, z, w, h)))


def slit(g, ax, at, a, z, h=3.0, dark="Soot"):
    """활 구멍: 검은 속 + 돌 틀"""
    s = -1 if ax[0] == "-" else 1
    o = at + s * .22

    def b(m, u, zz, w, hh, t):
        bx(g, m, *((u, o) if ax[1] == "y" else (o, u)), zz, *((w, t) if ax[1] == "y" else (t, w)), hh, .03)
    b(dark, a, z, .7, h, .34)
    for q in (-.7, .7):
        b("MarbleDark", a + q, z - .1, .6, h + .3, .7)
    b("MarbleDark", a, z - .5, 2.2, .5, .9)
    b("MarbleDark", a, z + h, 2.2, .6, .9)


def hang(g, x, y, z1, w, h, cloth="Fabric", trim="Bronze", s=-1):
    """벽에 늘어뜨린 깃발(앞 = s*y): 청동 봉·주름·제비꼬리·불꽃 표"""
    bar(g, "Bronze", (x - w / 2 - .4, y, z1 + .1), (x + w / 2 + .4, y, z1 + .1), .22)
    n = 4
    for i in range(n):
        a, b = x - w / 2 + w * i / n, x - w / 2 + w * (i + 1) / n
        o0, o1 = (.14 * (i % 2), .14 * ((i + 1) % 2))
        e0, e1 = z1 - h + 1.3 * abs(i - 2) / 2 * -1 + 1.3, z1 - h + 1.3 * abs(i - 1) / 2 * -1 + 1.3
        hexa(g, cloth, [(a, y + s * o0, e0), (b, y + s * o1, e1), (b, y + s * (o1 + .12), e1), (a, y + s * (o0 + .12), e0)], [(a, y + s * o0, z1), (b, y + s * o1, z1), (b, y + s * (o1 + .12), z1), (a, y + s * (o0 + .12), z1)])
    for zz, hh in ((z1 - 1.1, .3), (z1 - h + 2.0, .3)):
        bx(g, trim, x, y + s * .2, zz, w * .98, .2, hh, 0)
    c = z1 - h * .5
    for q in ([(0, -1.0), (.55, -.2), (0, .3), (-.55, -.2)], [(-.3, .1), (.3, .1), (.1, 1.2), (-.05, 1.2)]):
        hexa(g, trim, [(x + u * w * .5, y + s * .1, c + v) for u, v in q], [(x + u * w * .5, y + s * .32, c + v) for u, v in q])


def crenel(g, m, x0, x1, y0, y1, z, sides, n=4, gone=()):
    """총안: sides 마다 n 개. gone = 무너진 번호"""
    k = 0
    for ax in sides:
        a, b = (x0, x1) if ax[1] == "y" else (y0, y1)
        at = {"-y": y0 + .7, "+y": y1 - .7, "-x": x0 + .7, "+x": x1 - .7}[ax]
        for i in range(n):
            u = a + .9 + (b - a - 1.8) * i / (n - 1)
            if k not in gone:
                w = (1.8, 1.3) if ax[1] == "y" else (1.3, 1.8)
                p = (u, at) if ax[1] == "y" else (at, u)
                bx(g, m, *p, z, *w, 2.0, .1)
                bx(g, "Travertine", *p, z + 1.96, w[0] + .3, w[1] + .3, .34, .08)
                if k % 2:
                    ash(g, *p, z + 2.28, w[0] * .8, w[1] * .8, .2)
            k += 1


def gate(g):
    """성문: 쐐기돌 아치(폭 17.2, 꼭대기 20) · 걷어 올린 쇠창살 · 성한 탑(+x = 로블록스 -x) · 무너진 탑(-x) · 깃발"""
    S, D, ZS, RR = ("MarbleDark", "Travertine", "MarbleDark", "MarbleDark"), 5.0, 11.4, 8.6
    top = lambda x: 27.6 if x > -3 else 25.2 if x > -7.5 else 22.4                                     # 왼쪽으로 갈수록 무너졌다
    for s in (-1, 1):
        bx(g, "Brick", s * 10.9, 0, -2, 4.4, 2 * D - .1, 24.0, 0)
        fr(g, "BasaltLight", s * 11.0, 0, -2, 5.4, 2 * D + 2.4, 4.6, 4.9, 2 * D + 1.6)
        bx(g, "MarbleDark", s * 11.0, 0, 2.5, 4.9, 2 * D + 1.3, .5, .1)
        bx(g, "Travertine", s * 10.6, 0, ZS - 1.0, 4.6, 2 * D + 1.2, .9, .12)                          # 아치 받침돌
        face(g, S, "-x" if s > 0 else "+x", s * 8.72, -D + .1, D - .1, 3.0, ZS - 1.0, 1.7, 2.6, .14, 5)
    spandrel(g, "Brick", 0, ZS, RR + 1.0, 21.9, -D + .05, D - .05, 10)
    for x0, x1, z1 in ((-7.4, -3, 25), (-3, 13.1, 27.4)):
        bx(g, "Brick", (x0 + x1) / 2, 0, 21.8, x1 - x0, 2 * D - .5, z1 - 21.8, 0)
    voussoir(g, ("Travertine", "MarbleDark"), 0, ZS, RR, 2.1, -D - .35, D + .35, 13, "Travertine")

    def ok(a, z, w, h):
        if z + h > top(a) + .3:
            return False
        near = min(math.hypot(max(0, abs(a) - w / 2), z + v - ZS) for v in (0, h)) if z + h > ZS else 99
        return near > RR + 1.75 and (abs(a) > RR or z + h > ZS)
    for ax in ("-y", "+y"):
        at = -D if ax == "-y" else D
        for a0, a1 in ((-13, -8.75), (8.75, 13)):
            face(g, S, ax, at, a0, a1, 3.0, 20.9, 2.0, 2.2, .3, 2, ok)
        face(g, S, ax, at, -8.7, 8.7, 13.1, 20.9, 1.3, 1.9, .3, 4, ok)
        face(g, S, ax, at, -13, 13, 21.9, 27.5, 1.85, 3.2, .26, 7, ok)
        s = -1 if ax == "-y" else 1
        for x0, x1 in ((-13.1, -8.2), (-8.1, -2.2), (2.3, 7.6), (7.7, 13.1)):                               # 돌림띠
            bx(g, "Travertine", (x0 + x1) / 2, at + s * .3, 21.0, x1 - x0 - .08, 1.2, .45, .1)
            bx(g, "MarbleDark", (x0 + x1) / 2, at + s * .2, 21.44, x1 - x0 - .08, .9, .5, .06)
        q = [(-1.7, 24.2), (0, 25.6), (1.7, 24.2), (1.3, 21.6), (0, 20.4), (-1.3, 21.6)]                    # 쐐기돌 위 청동 방패 = 여섯모
        loft(g, "Bronze", [[(u * k, at + s * d, 23 + (v - 23) * k) for u, v in q] for k, d in ((1, .2), (1, .75), (.8, .85), (.12, 1.3))])
        for s2, x in ((1, 11.0), (-1, -11.0)):
            hang(g, x, at + s * .75, 17.6, 2.9, 10.5, s=s)
    crenel(g, "MarbleDark", -3, 13, -D, D, 27.5, ("-y", "+y"), 5, (3, 5))
    for x, w, z in ((5, 14, 27.45), (-5.2, 3.6, 25.05), (-10.4, 4.0, 22.05)):
        ash(g, x, .2, z, w, 7, .3)
    for x in range(-5, 6):                                                                                    # 쇠창살
        u = x * 1.36
        z1 = ZS + math.sqrt(RR * RR - u * u) + .3
        z0 = 15.4 + (.5 if x % 2 else 0)
        if z1 - z0 > .6 and x != 3:
            bx(g, "Iron", u, 0, z0, .36, .36, z1 - z0, .04)
            fr(g, "Iron", u, 0, z0 - .9, .06, .06, .92, .42, .42)
    for z in (16.2, 18.0):
        w = math.sqrt(max(0, RR * RR - (z - ZS) ** 2))
        bx(g, "Iron", 0, 0, z, 2 * w, .5, .34, .04)
    # 성한 탑: 가운데 (20, 0), 14 × 14, 높이 31
    x0, x1, y0, y1 = 13.3, 26.7, -6.9, 6.9
    fr(g, "BasaltLight", 20, 0, -2, 15.4, 15.8, 6.2, 14.3, 14.7)
    bx(g, "MarbleDark", 20, 0, 4.1, 14.4, 14.8, .5, .12)
    bx(g, "Brick", 20, 0, 3, 13.3, 13.7, 27, 0)
    holes = {"-y": ((20, 12), (20, 21)), "+y": ((20, 12), (20, 21)), "+x": ((0, 14), (0, 22)), "-x": ()}

    def tok(ax, u, z, w, h):
        if ax == "-x" and z < 26.5 and abs(u) < D + 1:
            return False
        return all(abs(u - a) > w / 2 + .75 or z + h < b - .5 or z > b + 3.6 for a, b in holes[ax])
    tower_faces(g, ("MarbleDark", "MarbleDark", "Travertine", "MarbleDark"), x0, x1, y0, y1, 4.6, 26.2, ("-y", "+y", "+x"), 1, tok, 2.1, 3.4)
    tower_faces(g, ("MarbleDark", "Travertine"), x0, x1, y0, y1, 26.9, 30, ("-y", "+y", "+x", "-x"), 2, tok, 1.5)
    for ax, hs in holes.items():
        for a, b in hs:
            slit(g, ax, {"-y": y0, "+y": y1, "+x": x1}.get(ax, 0), a, b)
    bx(g, "Travertine", 20, 0, 26.2, 14.6, 15.0, .7, .14)
    for i in range(6):                                                                                       # 까치발
        for s in (-1, 1):
            fr(g, "Travertine", 14.4 + 2.25 * i, s * 7.1, 25.4, .7, .5, .85, .7, 1.0, 0, s * .2)
            fr(g, "Travertine", 26.95, -5.6 + 2.25 * i, 25.4, .5, .7, .85, 1.0, .7, .2, 0)
    bx(g, "Travertine", 20, 0, 29.9, 14.6, 15.0, .5, .12)
    crenel(g, "MarbleDark", 12.8, 27.2, -7.4, 7.4, 30.4, ("-y", "+y", "+x", "-x"), 5, (4, 13, 17))
    ash(g, 19.5, .4, 30.35, 10, 10, .4, .1)
    hang(g, 20, y0 - .5, 20, 4.2, 9.5)
    # 무너진 탑: 네 도막이 저마다 다른 높이
    fr(g, "BasaltLight", -20, 0, -2, 15.2, 15.6, 5.0, 14.4, 14.6)
    for a0, a1, b0, b1, z, sides in ((-20, -13.3, -.4, 6.9, 18.6, ("+y", "-x", "-y")), (-20, -13.3, -6.9, -.5, 13.6, ("-y", "-x")), (-26.6, -20, -6.9, 0, 8.8, ("-y", "-x", "+y")), (-26.6, -20, 0, 6.9, 5.4, ("+y", "-x"))):
        bx(g, "Brick", (a0 + a1) / 2, (b0 + b1) / 2, 2.4, a1 - a0 - .1, b1 - b0 - .1, z - 2.6, 0)
        jag = lambda ax, u, zz, w, h, z=z: zz + h < z + 1.3 - 1.6 * ((int(u * 3) * 5) % 4) / 3
        tower_faces(g, ("MarbleDark", "Travertine", "MarbleDark"), a0, a1, b0, b1, 3.0, z + 1.2, sides, int(z), jag, 1.9, 2.8)
        cx, cy = (a0 + a1) / 2, (b0 + b1) / 2
        for i, (dx, dy, w, h) in enumerate(((-1.8, 1.4, 2.4, 1.3), (1.5, -1.5, 2.8, .9), (1.6, 1.7, 2.0, 1.7), (-1.6, -1.6, 2.2, .7))):   # 부서진 속
            fr(g, "Brick" if i % 2 else "MarbleDark", cx + dx, cy + dy, z - .4, w, w * .9, h + .4, w * .7, w * .6, .1, 0, i * .5)
        ash(g, cx, cy, z - .22, 5, 5, .3, .2)
    bar(g, "Wood", (-15, 1, 14.4), (-23.4, 5, 5.0), .8)                                                       # 떨어진 마루 들보
    bar(g, "Wood", (-14, -4, 13.4), (-19.6, -7.8, .2), .7)
    rubble(g, (("MarbleDark", -29.5, -4, 4.2, 3.4, 2.6, .35), ("Travertine", -25, -10, 3.4, 2.6, 1.8, .9), ("MarbleDark", -30, 4, 3.0, 2.4, 1.9, -.35), ("Brick", -17, -9.4, 2.4, 1.8, 1.3, .6), ("MarbleDark", -20.6, -10.4, 1.8, 1.4, 1.0, .2),
               ("Travertine", -17.4, 9.6, 2.8, 2.0, 1.6, .5), ("Brick", -23, 9.4, 1.8, 1.4, 1.0, 1.0), ("MarbleDark", -28, -8, 1.5, 1.2, .8, .7), ("Brick", -28.4, 7.6, 1.6, 1.1, .8, .2), ("MarbleDark", -14.6, -8.6, 1.4, 1.1, .7, .1)))


def arch_column(g, x, y, z, h, whole=True):
    """개선문 붙임기둥: 받침대 + 홈 몸 + 잎 머리"""
    s = 1 if y > 0 else -1
    bx(g, "MarbleDark", x, y, -.6, 3.1, 2.6, 1.3, 0)
    bx(g, "Marble", x, y, .68, 2.5, 2.2, 2.0, 0)
    pil(g, "MarbleDark", "+y" if s > 0 else "-y", y + s * 1.1, x, 1.0, 1.7, 1.4, .1, .14)
    bx(g, "MarbleDark", x, y, 2.66, 2.9, 2.5, .4, 0)
    lathe(g, "Marble", x, y, 3.04, [(1.2, 0), (1.26, .16), (1.0, .36), (1.08, .5), (.98, .6)], 10)
    if not whole:
        shaft(g, "Marble", x, y, 3.6, h - 3.6, .95, .9, 8, 2, True)
        return
    shaft(g, "Marble", x, y, 3.6, h - 5.2, .95, .82, 7, 2)
    c = h - 1.6
    lathe(g, "Marble", x, y, c, [(.84, 0), (.92, .1), (.82, .2), (.9, .7), (1.2, 1.3)], 8)
    for k in range(8):
        a = PI / 4 * k
        for t, r in (((.18, .84), (.62, .92))[k % 2],):
            q = a
            fr(g, "Marble", x + r * math.cos(q), y + r * math.sin(q), c + t, .14, .44, .52, .24, .26, .26, 0, q)
    bx(g, "MarbleDark", x, y, c + 1.26, 2.6, 2.6, .36, 0)


def arch_triumph(g):
    """개선문: 세 아치(가운데 폭 10 높이 18, 옆 폭 5 높이 11), 붙임기둥 여덟, 부조판, 부서진 윗단. 폭 38 깊이 10 높이 35"""
    D = 5.0
    M = ("Marble", "MarbleDark", "Marble", "Marble")
    for s in (-1, 1):
        for a, b in ((5, 9.5), (14.5, 19)):
            c = s * (a + b) / 2
            bx(g, "Brick", c, 0, -1, b - a - .1, 2 * D - .1, 24.9, 0)
            bx(g, "MarbleDark", c, 0, -1, b - a + .4, 2 * D + .6, 2.6, .12)
            bx(g, "Marble", c, 0, 1.58, b - a + .3, 2 * D + .4, .4, .1)
            for q, e in ((s * a, -s), (s * b, s)):                                                         # 통로 안벽과 바깥 옆면
                hi = 23.8 if b == 19 and q == s * b else 7.7 if abs(q) > 9 else 12.2
                face(g, M, "+x" if e > 0 else "-x", q - e * .02, -D + .1, D - .1, 2, hi, 2.3, 4.6, .1, int(a), None, .08, 31)
            bx(g, "Marble", c, 0, 12.2 if a == 5 else 7.7, b - a + .24, 2 * D + .5, .8, .1)
        spandrel(g, "Brick", s * 12, 8.5, 2.5 + .7, 23.9, -D + .05, D - .05, 6)
        voussoir(g, ("Marble", "MarbleDark"), s * 12, 8.5, 2.5, 1.2, -D - .25, D + .25, 7, "Bronze")
    spandrel(g, "Brick", 0, 13, 5 + .8, 23.9, -D + .05, D - .05, 8)
    voussoir(g, ("Marble", "MarbleDark"), 0, 13, 5, 1.7, -D - .35, D + .35, 11, "Bronze")

    def ok(a, z, w, h):
        for cx, zs, r, t in ((0, 13, 5, 1.7), (-12, 8.5, 2.5, 1.2), (12, 8.5, 2.5, 1.2)):
            u = max(0, abs(a - cx) - w / 2)
            if (z + h <= zs + .1 and u < r) or (z + h > zs and u < r + t and min(math.hypot(u, z + v - zs) for v in (0, h / 2, h)) < r + t * .8):
                return False
        if 14.4 < z + h / 2 < 21.2 and 9.4 < abs(a) + w / 2 and abs(a) - w / 2 < 14.6:                         # 부조판 자리
            return False
        return True
    for ax in ("-y", "+y"):
        s = -1 if ax == "-y" else 1
        at = s * D
        face(g, M, ax, at, -19, 19, 2, 23.8, 2.18, 3.2, .16, 3, ok, .08, 29)
        for q in (-12, 12):                                                                                   # 부조판: 틀 + 방패·엇갈린 창·투구꽂이
            y = at + s * .1
            bx(g, "MarbleDark", q, y, 14.6, 5.0, .3, 6.6, .02)
            for z in (14.4, 21.0):
                bx(g, "Marble", q, y + s * .2, z, 5.6, .6, .5, .08)
            for e in (-2.55, 2.55):
                bx(g, "Marble", q + e, y + s * .2, 14.8, .5, .56, 6.3, .06)
            for u in (-1, 1):
                bar(g, "Marble", (q - 1.9 * u, y + s * .24, 15.2), (q + 1.9 * u, y + s * .24, 20.6), .2, .22)
                fr(g, "Bronze", q + 1.75 * u, y + s * .24, 20.0, .5, .24, .8, .06, .1, u * .2)
                for z in (15.6, 16.7, 17.8, 18.9):                                                               # 월계 가지
                    fr(g, "Marble", q + u * (1.9 - .06 * (z - 15)), y + s * .2, z, .34, .3, .8, .1, .14, -u * .3, 0)
            o = [(1.1 * math.cos(PI / 4 * k + PI / 8), 17.9 + 1.35 * math.sin(PI / 4 * k + PI / 8)) for k in range(8)]
            loft(g, "Bronze", [[(q + a * k, y + s * d, 17.9 + (b - 17.9) * k) for a, b in o] for k, d in ((1, .1), (1, .42), (.8, .5), (.3, .78))])
        for q, r in ((-5.4, 1), (5.4, 1)):                                                                     # 큰 아치 옆 둥근 표(여덟모)
            o = [(1.25 * math.cos(PI / 4 * k), 1.25 * math.sin(PI / 4 * k)) for k in range(8)]
            loft(g, "MarbleDark", [[(q * 1.02 + a * k, at + s * d, 20.6 + b * k) for a, b in o] for k, d in ((1, 0), (1, .4), (.76, .44), (.7, .24))])
            fr(g, "Bronze", q * 1.02, at + s * .34, 19.9, .5, .3, .7, .9, .3)
            fr(g, "Bronze", q * 1.02, at + s * .34, 20.6, .8, .3, .8, .06, .1)
        for x in (-17.2, -7.6, 7.6, 17.2):
            whole = not (x == 17.2 and s < 0)
            arch_column(g, x, s * 6.1, 0, 24, whole) if whole else arch_column(g, x, s * 6.1, 0, 12.5, False)
    # 들보: 오른쪽 끝(x > 13)은 떨어져 나갔다
    for a, b in ((-19.2, -6.4), (-6.3, 6.3), (6.4, 13.4)):
        c, w = (a + b) / 2, b - a - .06
        bx(g, "Marble", c, 0, 23.9, w, 2 * D + 1.0, .8, .08)
        bx(g, "MarbleDark", c, 0, 24.68, w, 2 * D + .7, 1.1, .04)
        bx(g, "Marble", c, 0, 25.76, w + .02, 2 * D + 2.0, .5, .1)
        for i in range(round(w / 1.3)):
            for s in (-1, 1):
                if (i * 7 + int(a) + s) % 13 > 2:
                    fr(g, "Marble", a + 1.3 * (i + .5), s * (D + .62), 25.2, .6, .7, .58, .6, .7)
    for x in (-17.2, -7.6, 7.6, 17.2):                                                                          # 기둥 위로 꺾여 나온 들보
        for s in (-1, 1):
            if x < 17 or s > 0:
                bx(g, "Marble", x, s * 6.1, 23.92, 2.7, 2.8, .78, 0)
                bx(g, "MarbleDark", x, s * 6.1, 24.66, 2.5, 2.6, 1.1, 0)
                bx(g, "Marble", x, s * 6.2, 25.72, 3.3, 3.3, .56, .1)
                if x != 7.6:
                    fr(g, "MarbleDark", x, s * 6.1, 26.26, 2.2, 2.2, 1.2, 1.8, 1.8)
                    fr(g, "Bronze", x, s * 6.1, 27.44, .9, .9, .9, 1.4, 1.4, 0, 0, .4)
                    fr(g, "Bronze", x, s * 6.1, 28.3, 1.3, 1.3, 1.5, .1, .1, .2, 0, .4)
    for x, z, w in ((14.6, 23.8, 2.6), (16.4, 23.6, 2.2), (18.0, 23.8, 1.8)):
        fr(g, "Brick", x, .4, z, w, 7, 1.5 if x < 16 else .8, w * .7, 5.4)
        ash(g, x, .4, z + (1.44 if x < 16 else .74), w * .7, 5, .3)
    # 윗단: 왼쪽은 온전, 오른쪽으로 층층이 무너짐
    for a, b, h in ((-18, -9.2, 7.6), (-9.2, 3.2, 8.0), (3.2, 7.4, 5.2), (7.4, 11.4, 2.6)):
        c = (a + b) / 2
        bx(g, "Brick", c, 0, 26.2, b - a - .02, 2 * D - .6, h - .2, 0)
        for ax in ("-y", "+y"):
            s = -1 if ax == "-y" else 1
            j = lambda u, z, w, hh, h=h, b=b: b < 4 or z + hh < 26.3 + h - 1.3 * ((int(u * 2) * 3) % 3) / 2
            j2 = (lambda u, z, w, hh, j=j: j(u, z, w, hh) and not (abs(u + 3) < 5.4 and z > 27.2 and z < 32.2))
            face(g, M, ax, s * (D - .3), a, b, 26.3, 26.3 + h, 1.95, 3.0, .16, int(a) % 5, j2, .08, 23)
    face(g, M, "-x", -18, -D + .4, D - .4, 26.3, 33.8, 1.95, 3.0, .16, 2, None, .08)
    for a, b in ((-18.6, -9.3), (-9.2, 1.9)):
        bx(g, "MarbleDark", (a + b) / 2, 0, 33.9 + (.3 if a > -10 else 0), b - a, 2 * D + 1.2, .9, .14)
        ash(g, (a + b) / 2, 0, 34.76 + (.3 if a > -10 else 0), (b - a) * .8, 8, .4)
    for a, b, z in ((3.4, 7.0, 31.3), (7.6, 11.2, 28.7)):
        for i, (dx, dy, w, h) in enumerate(((-.8, 1.8, 2.0, 1.1), (.7, -2, 2.2, .8), (.2, 3.6, 1.8, .6), (-.3, -.2, 1.8, 1.3))):
            fr(g, ("Brick", "Marble", "MarbleDark", "Brick")[i], (a + b) / 2 + dx, dy, z - .2, w, w, h + .2, w * .7, w * .7, 0, 0, i * .4)
    for s in (-1, 1):                                                                                          # 명판: 청동 판에 월계관(글자 없음)
        y = s * (D - .1)
        bx(g, "Bronze", -3, y, 27.6, 9.6, .4, 4.3, .06)
        for z in (27.2, 31.7):
            bx(g, "Marble", -3, y + s * .15, z, 10.6, .7, .5, .08)
        for e in (-5.05, 5.05):
            bx(g, "Marble", -3 + e, y + s * .15, 27.6, .5, .66, 4.2, .06)
        for k in range(12):
            a = PI * (k + .5) / 6
            fr(g, "Marble", -3 + 1.45 * math.cos(a), y + s * .3, 29.75 + 1.45 * math.sin(a) - .3, .5, .24, .62, .16, .12, -.25 * math.sin(a), 0)
        for e in (-3.6, 3.6):
            for z in (28.2, 29.3, 30.4):
                bx(g, "MarbleDark", -3 + e, y + s * .2, z, 1.6 - .3 * ((z * 10) % 2), .3, .3, .02)
    rubble(g, (("Marble", 16.6, -9.8, 3.4, 2.4, 1.9, .3), ("MarbleDark", 20.6, -7.4, 2.4, 2.0, 1.4, .8), ("Marble", 21.6, -2.2, 2.6, 2.2, 1.5, .2), ("Brick", 21.4, 2.6, 1.8, 1.4, 1.0, .5), ("MarbleDark", 19.4, -11.2, 1.6, 1.2, .9, 1.1), ("Marble", -21.4, 4, 1.6, 1.3, .9, .4)))
    drum_piece(g, 22.8, -8.8, 3.6, .9, .92)


def hearth(g):
    """화덕 광장의 큰 화덕: 네모 단 셋 · 아궁이 넷 · 청동 큰 접시 · 네 귀 모루 기둥과 사슬. 폭 34 높이 15"""
    for w, z, h, k in ((17, -1, 2, 0), (13.7, 0, 2, 1), (10.5, 1, 2, 2)):                                       # 단
        bx(g, "Basalt", 0, 0, z, 2 * w - .5, 2 * w - .5, h - .08, 0)
        for ax in ("-y", "+y", "-x", "+x"):
            face(g, ("MarbleDark", "BasaltLight", "MarbleDark"), ax, (w - .25) * (-1 if ax[0] == "-" else 1), -w + .25, w - .25, z + h - 1.1, z + h, 1.1, 3.6, .25, k * 4, None, .12, 37)
        n = 8 - k
        for s in (-1, 1):                                                                                        # 디딤판
            for i in range(n):
                c = -w + 2 * w * (i + .5) / n
                bx(g, "MarbleDark" if (i + k) % 3 else "BasaltLight", c, s * (w - 1.75), z + h - .1, 2 * w / n - .08, 3.3, .14 + .03 * (i % 2), .04)
                if 0 < i < n - 1:
                    bx(g, "MarbleDark" if (i + k) % 3 != 1 else "BasaltLight", s * (w - 1.75), c, z + h - .1, 3.3, 2 * w / n - .08, .14 + .03 * ((i + 1) % 2), .04)
    fr(g, "Basalt", 0, 0, 2.9, 15.6, 15.6, 5.3, 14.4, 14.4)
    for ax in ("-y", "+y", "-x", "+x"):
        s = -1 if ax[0] == "-" else 1

        def fr2(g, m, x, y, z, w, d, h, b):
            fr(g, m, x, y, z, w, d, h * .5, w * .4, d, 0, 0)
            fr(g, m, x, y, z + h * .5, w * .4, d, h * .5, w, d)

        def p(u, o, z, w, t, h, m, b=.06, f=bx):
            f(g, m, *((u, s * o) if ax[1] == "y" else (s * o, u)), z, *((w, t) if ax[1] == "y" else (t, w)), h, b)
        for a0, a1 in ((-7.4, -4.0), (4.0, 7.4)):
            face(g, ("BasaltLight", "Basalt", "BasaltLight"), ax, s * 7.35, a0, a1, 3.1, 8.1, 1.25, 1.8, .4, int(a0) % 7, None, .14)
        p(0, 7.4, 3.2, 6.6, .5, 4.4, "Soot")                                                                         # 아궁이
        for u, z, w, h in ((-2, 3.3, 1.4, 1.2), (-.5, 3.3, 1.6, 1.7), (1.2, 3.3, 1.5, 1.3), (2.3, 3.3, 1, .9)):
            p(u, 7.6, z, w, .5, h, "Lava", .2)
        for u in (-2.6, -1.3, 0, 1.3, 2.6):
            p(u, 7.95, 3.1, .26, .26, 4.0, "Iron", .03)
        p(0, 7.95, 5.0, 6.4, .3, .28, "Iron", .03)
        for u in (-3.6, 3.6):
            p(u, 7.8, 3.0, 1.1, 1.3, 4.4, "MarbleDark", .12)
        p(0, 7.9, 7.3, 9.0, 1.7, 1.0, "Bronze", .14)
        for u in (-3.4, -1.7, 0, 1.7, 3.4):
            p(u, 8.8, 7.5, .5, .3, .5, "Bronze", .08)
        for i in range(5):                                                                                           # 접시 테: 청동 판과 못
            p(-6.3 + 3.15 * i, 7.9, 10.0, 3.05, 1.2, 2.2, "Bronze", .14)
            p(-6.3 + 3.15 * i, 8.5, 10.55, 1.5, .5, 1.1, "Iron", 0, fr2)
        p(0, 7.8, 12.1, 17.0, 1.8, .5, "Bronze", .14)
        p(0, 7.5, 9.4, 15.4, 1.2, .7, "Bronze", .12)
        for u in (-4.6, 0, 4.6):
            for v, c in ((-.5, .4), (.5, .4)):
                p(u + v, 8.9, 12.3, .5, .5, .9 if v > 0 else 1.2, "Bronze", .1)
    bx(g, "MarbleDark", 0, 0, 8.1, 13.4, 13.4, 1.4, .2)
    bx(g, "Soot", 0, 0, 9.3, 14.4, 14.4, 2.3, .1)
    for i, (x, y, w, h, rz) in enumerate(((-4.6, -4.2, 3.4, 1.4, .3), (-.6, -4.8, 3.6, 1.1, .8), (4.2, -4.2, 3.2, 1.6, .2), (-4.8, .2, 3.4, 1.2, 1.1), (.4, 0, 4.4, 2.2, .5), (4.8, .8, 3.2, 1.3, .9), (-4.0, 4.6, 3.6, 1.5, .6), (.6, 4.8, 3.2, 1.1, .1), (4.6, 4.8, 3.0, 1.4, .7), (-2.2, 2.4, 2.4, 2.0, .3), (2.6, -2.2, 2.4, 1.9, 1.2))):
        fr(g, "Lava" if i % 2 else "Soot", x, y, 11.2, w, w * .86, h, w * .6, w * .5, rz=rz)
    for x, y, w, h, dx, rz in ((0, .3, 3.6, 7.6, .8, .2), (3.0, 1.6, 2.6, 4.6, -.6, .8), (-3.0, -1.4, 2.6, 5.0, .7, 1.3), (-1.8, 3.4, 2.1, 3.6, .3, .5), (2.2, -3.2, 2.2, 3.8, -.4, 1.1)):   # 불꽃
        fr(g, "Lava", x, y, 11.8, w, w * .8, h * .42, w * 1.12, w * .9, dx * .4, .1, rz)
        fr(g, "Lava", x, y, 11.8 + h * .41, w * 1.06, w * .86, h * .6, .1, .1, dx, -.2, rz)
    for a, b in (((-5, -3, 12.2), (3.6, 1.2, 14.6)), ((4.8, -4, 12.2), (-2.4, 2.4, 14.4)), ((.6, 5.4, 12), (1.0, -2.6, 14.4))):   # 장작
        chunk(g, "Wood", a, b, .6, .5, 6, a[0])
    for x in (-1, 1):
        for y in (-1, 1):
            h = 13 + (-x + y)                                                                                        # 높이는 옛 귀기둥과 같다(로블록스 x 가 뒤집힘)
            X, Y = x * 12, y * 12
            bx(g, "BasaltLight", X, Y, 1.9, 4.2, 4.2, 1.2, .14)
            fr(g, "Basalt", X, Y, 3.0, 3.5, 3.5, h - 3.2, 3.0, 3.0)
            for z in (4.4, h * .55, h - 1.6):
                bx(g, "Bronze", X, Y, z, 3.7 - .04 * z, 3.7 - .04 * z, .5, .08)
            for s in (-1, 1):
                for o in (-.7, .7):
                    bx(g, "BasaltLight", X + o, Y + s * 1.62, 5.2, .5, .4, h - 7.4, 0)
                    bx(g, "BasaltLight", X + s * 1.62, Y + o, 5.2, .4, .5, h - 7.4, 0)
            fr(g, "Iron", X, Y, h - .25, 2.6, 2.6, .5, 2.2, 2.2)                                                     # 모루 꼴 머리
            bx(g, "Iron", X, Y, h + .2, 4.6, 3.0, 1.1, .2)
            fr(g, "Iron", X - x * 2.7, Y, h + .5, 1.6, 1.8, .7, 2.0, 2.2)
            ash(g, X, Y, h + 1.26, 3.4, 2.2, .24)
            for k in range(6):                                                                                       # 사슬
                t0, t1 = k / 6, (k + 1) / 6
                q = [Vector((X - x * (1.6 + 3.0 * t), Y - y * (1.6 + 3.0 * t), (h - .6) * (1 - t) + 11.9 * t - 1.6 * math.sin(PI * t))) for t in (t0 - .02, t1 + .02)]
                R.seg_box(g["Iron"], q[0], q[1], .5 if k % 2 else .2, .2 if k % 2 else .5)
    ash(g, -9, -15.2, 1.05, 6, 1.6, .2)
    ash(g, 15.2, 5, 1.05, 1.6, 7, .2)
    ash(g, 6, 12, 2.06, 6, 1.4, .18)


def fountain(g):
    """물 나오는 분수: 열두모 못 · 기둥 받친 큰 접시 · 작은 접시 · 청동 물부리 넷과 물줄기. 지름 13 높이 9"""
    N = 12
    ring = lambda r, z: [(r * math.cos(2 * PI * k / N + PI / N), r * math.sin(2 * PI * k / N + PI / N), z) for k in range(N)]
    loft(g, "BasaltLight", [ring(6.9, -.6), ring(6.9, .42), ring(6.7, .55)])
    loft(g, "Basalt", [ring(5.4, .4), ring(5.4, .8)])
    for k in range(N):
        a0, a1 = 2 * PI * k / N - PI / N + .012, 2 * PI * (k + 1) / N - PI / N - .012
        am = 2 * PI * k / N
        gone = k == 4
        P = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
        for m, r0, r1, z0, z1 in (("Marble", 5.35, 6.25, .5, 2.0 if not gone else 1.3), ("MarbleDark", 5.2, 6.55, 1.98, 2.42)):
            if gone and z0 > 1:
                continue
            hexa(g, m, [P(r0, a0, z0), P(r1, a0, z0), P(r1, a1, z0), P(r0, a1, z0)], [P(r0, a0, z1), P(r1, a0, z1), P(r1, a1, z1), P(r0, a1, z1)])
        r = 6.25 * math.cos(PI / N)
        fr(g, "MarbleDark", (r + .02) * math.cos(am), (r + .02) * math.sin(am), .75, .3, 1.9, 1.0, .3, 1.9, rz=am)
        fr(g, "Bronze" if k % 3 == 0 else "Marble", (r + .14) * math.cos(am), (r + .14) * math.sin(am), .95, .3, .7, .6, .2, .4, rz=am)
        b = am + PI / N
        fr(g, "MarbleDark", 6.2 * math.cos(b), 6.2 * math.sin(b), .5, .7, .6, 1.5, .6, .5, rz=b)
        if k % 4 == 1:
            ash(g, 5.9 * math.cos(am), 5.9 * math.sin(am), 2.4, .9, 2.0, .16, am)
    loft(g, "HotWater", [ring(5.3, .75), ring(5.3, 1.55)])
    bx(g, "MarbleDark", 0, 0, .6, 2.8, 2.8, 1.5, .14)
    for k in range(4):                                                                                              # 물부리: 청동 이무기 머리 + 물줄기
        a = PI / 2 * k + PI / 4
        c, s = math.cos(a), math.sin(a)
        at = lambda r, z: (r * c, r * s, z)
        fr(g, "Bronze", 1.5 * c, 1.5 * s, 2.0, .8, .7, .8, .6, .6, .1, 0, a)
        bar(g, "Bronze", at(1.5, 2.6), at(2.3, 2.75), .5, .44)
        bar(g, "Bronze", at(2.2, 2.78), at(2.8, 2.55), .4, .24)
        for i in (-1, 1):
            bar(g, "Bronze", (1.7 * c - .2 * i * s, 1.7 * s + .2 * i * c, 2.8), (1.4 * c - .34 * i * s, 1.4 * s + .34 * i * c, 3.4), .14)
        w = [at(2.7, 2.6), at(3.2, 2.5), at(3.65, 2.1), at(3.9, 1.5)]
        for i in range(3):
            bar(g, "HotWater", w[i], w[i + 1], .26 + .05 * i, .2 + .05 * i)
        fr(g, "Marble", 3.95 * c, 3.95 * s, 1.5, 1.0, 1.0, .16, .5, .5, rz=a)
    loft(g, "Marble", [star(0, 0, z, r, 8, .84) for z, r in ((2.05, 1.05), (2.4, .8), (4.6, .64), (4.9, .86))])
    lathe(g, "MarbleDark", 0, 0, 4.8, [(.8, 0), (1.2, .2), (2.5, .65), (3.05, 1.15), (3.15, 1.2), (3.15, 1.5), (2.75, 1.5), (2.3, 1.1)], N)
    lathe(g, "HotWater", 0, 0, 5.8, [(2.6, 0), (2.68, .4)], N)
    for k in range(12):
        a = 2 * PI * k / 12
        fr(g, "Marble", 2.2 * math.cos(a), 2.2 * math.sin(a), 5.1, .3, .5, .75, .24, .8, .62, 0, a)
        if k % 2:                                                                                                    # 접시에서 넘쳐 떨어지는 물
            c, s = math.cos(a + .26), math.sin(a + .26)
            bar(g, "HotWater", (2.9 * c, 2.9 * s, 6.26), (3.3 * c, 3.3 * s, 6.1), .4, .14)
            w = [(3.24, 6.2), (3.62, 5.2), (3.9, 3.6), (4.05, 1.45)]
            for i in range(3):
                bar(g, "HotWater", (w[i][0] * c, w[i][0] * s, w[i][1]), (w[i + 1][0] * c, w[i + 1][0] * s, w[i + 1][1] - .05), .08, (.3, .22, .14)[i])
    loft(g, "Marble", [star(0, 0, z, r, 6, .84) for z, r in ((6.0, .6), (6.3, .42), (7.4, .36), (7.6, .5))])
    lathe(g, "Bronze", 0, 0, 7.5, [(.44, 0), (1.1, .35), (1.3, .7), (1.3, .86), (1.05, .86), (.9, .6)], 8)
    lathe(g, "HotWater", 0, 0, 8.0, [(1.0, 0), (1.04, .28)], 8)
    fr(g, "HotWater", 0, 0, 8.2, .5, .5, .9, .24, .24, rz=.4)
    for k in range(5):
        a = 2 * PI * k / 5
        bar(g, "HotWater", (.1 * math.cos(a), .1 * math.sin(a), 8.9), (.55 * math.cos(a), .55 * math.sin(a), 8.96), .14)
        bar(g, "HotWater", (.5 * math.cos(a), .5 * math.sin(a), 8.98), (.8 * math.cos(a), .8 * math.sin(a), 8.3), .13)
    rubble(g, (("Marble", -3.7, 6.7, 1.5, .9, .7, .6), ("MarbleDark", -5.2, 6.2, .9, .7, .4, 1.1)))
    g["Vent"].box(0, 0, 8.6, .6, .6, .6)


def flame_column(g):
    """승전 기둥(2026-12-23 옛 Victory_Column 의 청동 상을 없애고 다시): 세 단 받침 · 떡갈 고리 · 불꽃 띠가 감아 오르는 기둥 · 불 그릇. 높이 46"""
    for w, z, h, m in ((12.4, -1, 1.7, "Basalt"), (11, .68, .8, "MarbleDark"), (9.8, 1.46, .7, "Marble")):
        bx(g, m, 0, 0, z, w, w, h, .16)
    bx(g, "Marble", 0, 0, 2.1, 8.2, 8.2, 5.2, .1)
    for ax in range(4):
        c, s = round(math.cos(PI / 2 * ax)), round(math.sin(PI / 2 * ax))
        at = lambda u, o, z: (u * c - o * s, u * s + o * c, z)
        q = lambda w, t: (w, t) if c else (t, w)
        bx(g, "MarbleDark", *at(0, -4.12, 2.75), *q(6.6, .2), 3.7, .04)
        for z in (2.6, 6.35):
            bx(g, "Marble", *at(0, -4.2, z), *q(7.2, .4), .3, .06)
        for e in (-1, 1):
            bx(g, "Marble", *at(e * 3.4, -4.2, 2.9), *q(.34, .4), 3.5, .05)
            bar(g, "Bronze", at(e * 1.0, -4.3, 3.2), at(e * 2.5, -4.3, 5.9), .2, .16)                                    # 엇갈린 창
            bar(g, "Bronze", at(e * 2.4, -4.3, 5.72), at(e * 2.75, -4.3, 6.3), .4, .14)
        for k in range(16):                                                                                               # 월계관
            a = PI / 2 + PI * .12 + PI * 1.76 * k / 15
            t = a + PI / 2 + (.4 if k < 8 else -.4)
            p0 = (1.15 * math.cos(a), 4.6 + 1.15 * math.sin(a))
            bar(g, "Bronze", at(p0[0] - .26 * math.cos(t), -4.32, p0[1] - .26 * math.sin(t)), at(p0[0] + .26 * math.cos(t), -4.38, p0[1] + .26 * math.sin(t)), .24, .1)
    for w, z, h, m in ((9.0, 7.2, .5, "MarbleDark"), (8.4, 7.66, .5, "Marble")):
        bx(g, m, 0, 0, z, w, w, h, .12)
    lathe(g, "Marble", 0, 0, 8.1, [(3.7, 0), (3.95, .3), (3.95, .7), (3.6, .95), (3.2, 1.1), (3.2, 1.3), (3.45, 1.5), (3.45, 1.8), (3.0, 2.1)], 32)
    n, z0, H = 9, 10.2, 26.4                                                                                              # 몸: 북 아홉, 이음매마다 가는 골
    for k in range(n):
        a, b = 2.86 - .5 * k / n, 2.86 - .5 * (k + 1) / n
        lathe(g, "Marble" if k % 3 != 1 else "Travertine", 0, 0, z0 + H * k / n, [(a - .07, 0), (a, .07), (b, H / n - .07), (b - .07, H / n)], 32)
    T, N = 6.2, 210                                                                                                       # 감아 오르는 띠와 불꽃 무늬
    P = lambda t, o=0.0, dz=0.0: ((2.9 - .5 * t + o) * math.cos(2 * PI * T * t), (2.9 - .5 * t + o) * math.sin(2 * PI * T * t), z0 + .5 + (H - 2.6) * t + dz)
    for k in range(N):
        a, b = k / N, (k + 1.06) / N
        for dz in (0, 1.72):
            bar(g, "MarbleDark", P(a, .04, dz), P(b, .04, dz), .26, .22)
        if k % 5 == 1:
            bar(g, "Bronze", P(a, .06, .3), P(a + .7 / N, .06, 1.42), .3, .16)
            bar(g, "Bronze", P(a + 1.2 / N, .06, .3), P(a + .9 / N, .06, 1.0), .24, .14)
            bar(g, "Bronze", P(a + 2.6 / N, .05, .34), P(a + 3.6 / N, .05, .78), .22, .12)
    z = z0 + H
    lathe(g, "Marble", 0, 0, z, [(2.36, 0), (2.6, .2), (2.6, .45), (2.4, .6), (2.7, 1.1), (3.7, 1.9)], 32)
    for k in range(20):
        a = 2 * PI * k / 20
        fr(g, "Marble", 3.0 * math.cos(a), 3.0 * math.sin(a), z + 1.05, .5, .66, .8, .4, .8, .3, 0, a)
    for w, dz, h, m in ((7.4, 1.86, .6, "MarbleDark"), (8.2, 2.42, .7, "Marble")):
        bx(g, m, 0, 0, z + dz, w, w, h, .14)
    lathe(g, "Bronze", 0, 0, z + 3.1, [(1.9, 0), (2.0, .25), (1.2, .6), (.75, 1.2), (.7, 1.7), (1.0, 1.95), (1.9, 2.5), (3.0, 3.5), (3.35, 4.4), (3.4, 4.8), (3.0, 4.8), (2.5, 4.0)], 28)
    for k in range(14):
        a = 2 * PI * k / 14
        bar(g, "Gold", (1.5 * math.cos(a), 1.5 * math.sin(a), z + 5.35), (3.12 * math.cos(a), 3.12 * math.sin(a), z + 6.9), .26, .16)
    lathe(g, "Soot", 0, 0, z + 7.3, [(2.7, 0), (2.2, .4), (.8, .8), (.1, .9)], 20)
    for x, y, h, r in ((0, 0, 5.4, 1.0), (1.1, .4, 3.4, .75), (-1.0, .3, 3.9, .8), (.2, -1.2, 3.0, .7), (-1.3, -1.1, 2.2, .5), (1.4, -1.0, 2.4, .5)):
        lathe(g, "Glow", x, y, z + 7.7, [(r * .7, 0), (r, h * .16), (r * .8, h * .4), (r * .36, h * .72), (.02, h)], 12)
    g["LampPt"].box(0, 0, z + 10, .6, .6, .6)
    ash(g, 3.4, -3.2, 2.12, 2.0, 1.4, .2, .4)
    rubble(g, (("Marble", 6.2, 3.4, 0, 1.2, .9, .4), ("MarbleDark", -6.0, -4.4, 0, 1.0, .7, 1.1)))


def well(g):
    """우물: 여덟모 돌 테 · 쇠 틀과 도르래 · 두레박. 지름 6 높이 9"""
    N = 8
    P = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    ring = lambda r, z: [P(r, 2 * PI * k / N + PI / N, z) for k in range(N)]
    loft(g, "BasaltLight", [ring(3.9, -.6), ring(3.9, .3), ring(3.7, .42)])
    for row, (z0, z1) in enumerate(((.4, 1.3), (1.32, 2.2))):
        for k in range(N):
            for h in (0, 1):
                a0 = 2 * PI * (k + h / 2 + .25 * row) / N + .02
                a1 = a0 + PI / N - .04
                r1 = 2.75 + .08 * ((k * 3 + h + row) % 3)
                hexa(g, "MarbleDark" if (k + h + row) % 3 else "BasaltLight", [P(r, a, z0) for r, a in ((2.0, a0), (r1, a0), (r1, a1), (2.0, a1))], [P(r, a, z1) for r, a in ((2.0, a0), (r1 - .06, a0), (r1 - .06, a1), (2.0, a1))])
    for k in range(N):
        a0, a1 = 2 * PI * k / N + .015, 2 * PI * (k + 1) / N - .015
        hexa(g, "Marble", [P(r, a, 2.18) for r, a in ((1.95, a0), (3.05, a0), (3.05, a1), (1.95, a1))], [P(r, a, 2.62 - .04 * (k % 2)) for r, a in ((2.0, a0), (2.95, a0), (2.95, a1), (2.0, a1))])
    loft(g, "HotWater", [ring(2.05, .45), ring(2.05, 1.1)])
    for s in (-1, 1):
        bar(g, "Wood", (s * 3.2, 0, 0), (s * 2.7, 0, 7.6), .44)
        bar(g, "Wood", (s * 3.3, 1.5, 0), (s * 2.86, .1, 5.0), .3)
        for z in (2.4, 5.4):
            bx(g, "Iron", s * (3.2 - .066 * z), 0, z, .56, .56, .26, .03)
    bar(g, "Wood", (-3.3, 0, 7.5), (3.3, 0, 7.5), .5)
    for s in (-1, 1):                                                                                                  # 작은 기와 지붕
        for i in range(5):
            x = -3.4 + 1.7 * i
            hexa(g, "Tile", [(x - .8, s * 2.3, 7.0), (x + .8, s * 2.3, 7.0), (x + .8, 0, 8.5), (x - .8, 0, 8.5)], [(x - .74, s * 2.3, 7.24), (x + .74, s * 2.3, 7.24), (x + .74, 0, 8.76), (x - .74, 0, 8.76)])
            if i < 4:
                bar(g, "Tile", (x + .85, s * 2.4, 7.18), (x + .85, 0, 8.74), .28, .26)
    bar(g, "Tile", (-4.3, 0, 8.72), (4.3, 0, 8.72), .5, .36)
    R.seg_cyl(g["Iron"], (-.2, 0, 6.7), (.2, 0, 6.7), .55, .55, 8)
    bar(g, "Leather", (0, .5, 6.7), (0, .5, 3.4), .1)
    lathe(g, "Wood", 0, .5, 2.4, [(.42, 0), (.6, .9), (.5, .9), (.36, .2)], 8)
    lathe(g, "Iron", 0, .5, 2.9, [(.58, 0), (.6, .14)], 8)
    fr(g, "Wood", 3.4, -2.6, 0, .9, .9, .9, 1.2, 1.2, rz=.4)
    fr(g, "HotWater", 3.4, -2.6, .7, .9, .9, .12, .9, .9, rz=.4)
    ash(g, -1.7, -1.8, 2.58, 1.4, .7, .14, .8)


def bollard(g):
    """배 묶는 돌: 여덟모 몸·쇠고리·감긴 밧줄. 높이 3"""
    bx(g, "MarbleDark", 0, 0, -.4, 2.8, 2.8, .8, .1)
    lathe(g, "Basalt", 0, 0, .38, [(1.1, 0), (.9, .5), (.86, 1.6), (1.3, 2.0), (1.4, 2.3), (.9, 2.7)], 8)
    for z, k in ((.9, 0), (1.2, 1), (1.5, 2)):
        lathe(g, "Leather", 0, 0, z, [(1.02, 0), (1.12, .13), (1.02, .27)], 8)
    bar(g, "Leather", (1.0, -.3, 1.2), (2.3, -1.4, .1), .24)
    bar(g, "Leather", (2.2, -1.3, .12), (1.4, -2.4, .1), .24)
    for a, b in (((-1.0, 0, 1.0), (-1.5, .3, .7)), ((-1.5, .3, .75), (-1.4, .3, .2)), ((-1.0, 0, 1.0), (-1.4, -.3, .7)), ((-1.4, -.3, .75), (-1.4, .3, .2))):
        bar(g, "Iron", a, b, .14)


def beacon(g):
    """봉화탑: 벽돌 세 층·귀돌·활창·돌림띠, 쇠 바구니 화로. 폭 22 높이 45"""
    layers = ((4, 20, 8.1, 1), (22.6, 37, 6.5, 2))
    fr(g, "BasaltLight", 0, 0, -3, 22.4, 22.4, 4.2, 21, 21)
    fr(g, "MarbleDark", 0, 0, 1.1, 20.2, 20.2, 1.6, 19.2, 19.2)
    bx(g, "Travertine", 0, 0, 2.6, 18.6, 18.6, 1.4, .2)
    for z0, z1, w, k in layers:
        bx(g, "Brick", 0, 0, z0 - .6, 2 * w, 2 * w, z1 - z0 + 1.2, 0)
        for ax in ("-y", "+y", "-x", "+x"):
            s = -1 if ax[0] == "-" else 1
            hole = [(0, 9.4 if k == 1 else 26.6, 3.4)]
            if k == 1 and ax == "-y":
                hole = [(0, 15.4, 3.2), (0, 3, 9.4)]

            def ok(a, z, u, h, hole=hole, w=w):
                v = int(a * 7 + z * 11) % 5
                return abs(a) > w - 2.6 or (v == 0 and all(abs(a - x) > u / 2 + (3.6 if hh > 5 else 1.4) or z + h < b - .6 or z > b + hh + .8 for x, b, hh in hole))
            face(g, ("MarbleDark", "Travertine", "MarbleDark"), ax, s * w, -w, w, z0, z1, 1.35, 2.1, .3, k * 3 + s, ok, .1, 61)
            for x, b, hh in hole:
                if hh < 5:
                    slit(g, ax, s * w, x, b, hh, "Iron")
            for q in range(3):                                                                                              # 벽돌 띠(벽돌 켜 사이 붉은 줄)
                z = z0 + (z1 - z0) * (q + 1) / 4 + .1
                f = (0, s * w) if ax[1] == "y" else (s * w, 0)
                if not any(b - 1 < z < b + hh + 1 for _, b, hh in hole):
                    bx(g, "Travertine", *f, z, *((2 * w - 5.2, .3) if ax[1] == "y" else (.3, 2 * w - 5.2)), .5, .04)
        for t, (o, h, m) in enumerate(((.7, .6, "Travertine"), (1.3, .7, "MarbleDark"), (1.9, .7, "Travertine"))):
            bx(g, m, 0, 0, z1 + .02 + .58 * t, 2 * (w + o), 2 * (w + o), h, .14)
        n = 7
        for s in (-1, 1):
            for i in range(n):
                u = -w + .6 + (2 * w - 1.2) * i / (n - 1)
                fr(g, "Travertine", u, s * (w + .36), z1 - .9, .7, .6, .95, .7, 1.2, 0, s * .2)
                fr(g, "Travertine", s * (w + .36), u, z1 - .9, .6, .7, .95, 1.2, .7, s * .2, 0)
    y = -8.4                                                                                                                 # 문: 널문·쇠띠·돌 아치
    bx(g, "Iron", 0, y, 3.6, 5.4, .8, 8.4, 0)
    for i in range(5):
        bx(g, "Wood", -2.0 + i, y - .4 - .08 * (i % 2), 3.9, .9, .3, 7.4, .06)
    for z in (5, 9.4):
        bx(g, "Iron", 0, y - .6, z, 4.8, .2, .4, .03)
    bar(g, "Iron", (1.5, y - .7, 7.6), (1.5, y - .7, 6.9), .2)
    for s in (-1, 1):
        for i in range(5):
            bx(g, "Travertine" if i % 2 else "MarbleDark", s * 3.1, y - .1, 3.9 + 1.5 * i, 1.2 + .3 * (i % 2), 1.4, 1.46, .1)
    voussoir(g, ("Travertine", "MarbleDark"), 0, 10.6, 2.5, 1.3, y - .7, y + .5, 7, "Bronze")
    spandrel(g, "Iron", 0, 10.6, .1, 13.0, y - .2, y + .3, 1)
    bx(g, "Bronze", 0, y - .3, 11.3, 3.6, .3, 1.4, .1)
    bx(g, "MarbleDark", 0, -10.6, 2.0, 7, 3.0, 1.0, .14)
    hang(g, 0, -7.2, 35.6, 5.2, 12)
    for x in (-1, 1):                                                                                                        # 위층 난간
        for t in (-1, 1):
            fr(g, "BasaltLight", x * 7.5, t * 7.5, 38.8, 1.7, 1.7, 4.4, 1.3, 1.3)
            bx(g, "Bronze", x * 7.5, t * 7.5, 43.0, 1.8, 1.8, .4, .08)
            fr(g, "Bronze", x * 7.5, t * 7.5, 43.38, 1.1, 1.1, 1.0, .1, .1)
            bar(g, "Iron", (x * 4.2, t * 4.2, 39), (x * 5.0, t * 5.0, 43.6), .5)
        for z in (40.6, 42.4):
            bar(g, "Iron", (-7.5, x * 7.5, z), (7.5, x * 7.5, z), .26)
            bar(g, "Iron", (x * 7.5, -7.5, z), (x * 7.5, 7.5, z), .26)
        for i in range(9):
            u = -6.2 + 1.55 * i
            bx(g, "Iron", u, x * 7.5, 38.9, .2, .2, 3.6, 0)
            bx(g, "Iron", x * 7.5, u, 38.9, .2, .2, 3.6, 0)
    fr(g, "Bronze", 0, 0, 38.8, 5.6, 5.6, 1.6, 4.2, 4.2)                                                                       # 화로
    fr(g, "Bronze", 0, 0, 40.3, 4.4, 4.4, 2.6, 8.4, 8.4)
    for s in (-1, 1):
        bx(g, "Bronze", 0, s * 4.4, 42.8, 9.8, 1.0, 1.0, .12)
        bx(g, "Bronze", s * 4.4, 0, 42.8, 1.0, 7.8, 1.0, .12)
        for i in range(5):
            fr(g, "Bronze", -3.8 + 1.9 * i, s * 4.6, 43.7, .5, .4, 1.0, .1, .1, 0, s * .4)
            fr(g, "Bronze", s * 4.6, -3.8 + 1.9 * i, 43.7, .4, .5, 1.0, .1, .1, s * .4, 0)
    bx(g, "Iron", 0, 0, 42.4, 7.9, 7.9, 1.0, .1)
    for i, (x, y, w, h, rz) in enumerate(((-2.4, -2.2, 2.6, 1.0, .3), (.4, -2.4, 2.4, 1.3, .8), (2.5, -.4, 2.4, 1.0, .2), (-2.4, .8, 2.6, 1.3, 1.1), (1.6, 2.3, 2.6, 1.1, .5), (-1.0, 2.6, 2.2, 1.0, .9), (0, 0, 3.0, 1.8, .4))):
        fr(g, "Lava" if i % 2 == 0 else "Iron", x, y, 43.2, w, w * .9, h, w * .6, w * .5, rz=rz)
    for x, y, w, h, dx, rz in ((0, 0, 3.2, 6.6, .7, .2), (1.7, .9, 2.2, 4.4, -.5, .8), (-1.7, -.9, 2.2, 4.0, .6, 1.3), (-.8, 1.8, 1.7, 3.2, .3, .5)):
        fr(g, "Lava", x, y, 43.9, w, w * .8, h * .42, w * 1.12, w * .9, dx * .4, .1, rz)
        fr(g, "Lava", x, y, 43.9 + h * .41, w * 1.06, w * .86, h * .6, .1, .1, dx, -.2, rz)
    rubble(g, (("MarbleDark", -13, 3, 4.6, 3.8, 2.3, .35), ("Travertine", -12.4, 8.4, 3.2, 2.8, 1.7, -.5), ("MarbleDark", 13, -4, 4.0, 4.4, 1.9, .2), ("Brick", -12.4, -3, 1.8, 1.4, .9, .7), ("Brick", 12.6, 1.6, 1.6, 1.3, .9, .2)))
    ash(g, 8.6, 0, 20 + 1.86, 1.2, 9, .3)
    ash(g, -8.6, -2, 20 + 1.86, 1.2, 6, .3)


def gatepost(g):
    """서문 기둥 하나: 밑돌·검은 주상 몸(골과 청동 띠)·방패와 깃발·윗단 화로. 폭 17 높이 71"""
    fr(g, "BasaltLight", 0, 0, -6, 17.6, 17.6, 8.0, 16.8, 16.8)
    for w, z, h, k in ((8.2, 2, 3.2, 1), (7.3, 5.2, 2.4, 2)):
        bx(g, "Basalt", 0, 0, z - .1, 2 * w - .2, 2 * w - .2, h, 0)
        tower_faces(g, ("MarbleDark", "BasaltLight", "MarbleDark"), -w, w, -w, w, z, z + h, ("-y", "+y", "-x", "+x"), k, None, 1.6, 3.2)
    bx(g, "Travertine", 0, 0, 7.5, 13.6, 13.6, .8, .2)
    for z0, z1, w in ((8, 34, 5.5), (36, 58, 5.2)):
        bx(g, "Basalt", 0, 0, z0, 2 * w - .8, 2 * w - .8, z1 - z0, 0)
        for ax in ("-y", "+y", "-x", "+x"):                                                                                    # 네모 돌기둥 다발(결은 지금의 주상절리)
            s = -1 if ax[0] == "-" else 1
            for i, (u, a, o) in enumerate(((-4.1, 2.6, .3), (-1.5, 2.4, -.1), (1.1, 2.6, .24), (3.9, 2.8, 0))):
                n = 3 + (i + s) % 2
                for j in range(n):
                    a0, a1 = z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n
                    r = w - .3 + o + .14 * ((i * 3 + j * 5) % 3)
                    q = (u * w / 5.5, s * r) if ax[1] == "y" else (s * r, u * w / 5.5)
                    d = (a - .08, 1.2) if ax[1] == "y" else (1.2, a - .08)
                    bx(g, "Basalt" if (i + j) % 3 else "BasaltLight", *q, a0 + .04, *d, a1 - a0 - .08, .12)
    for z, w, h in ((14.6, 6.1, .8), (33.8, 6.3, 2.2), (47, 5.7, .8)):
        bx(g, "Bronze", 0, 0, z, 2 * w, 2 * w, h, .14)
        for ax in ("-y", "+y", "-x", "+x"):
            s = -1 if ax[0] == "-" else 1
            for u in (-4.5, -1.5, 1.5, 4.5):
                q = (u, s * w) if ax[1] == "y" else (s * w, u)
                fr(g, "Bronze", *q, z + h * .25, .8, .8, h * .5, .5, .5)
    for w, z, h, m in ((6.2, 57.9, .9, "MarbleDark"), (6.9, 58.76, .9, "Travertine"), (7.6, 59.62, 1.1, "MarbleDark"), (8.3, 60.68, 1.4, "Travertine"), (7.6, 62.04, .9, "MarbleDark")):
        bx(g, m, 0, 0, z, 2 * w, 2 * w, h, .18)
    for s in (-1, 1):
        for i in range(7):
            u = -6.6 + 2.2 * i
            fr(g, "Travertine", u, s * 7.3, 58.8, .9, .8, .95, .9, 1.6, 0, s * .3)
            fr(g, "Travertine", s * 7.3, u, 58.8, .8, .9, .95, 1.6, .9, s * .3, 0)
    for s in (-1, 1):                                                                                                             # 앞뒤(±x)의 방패·불꽃·깃발
        o = [(3.7, 27.4), (3.9, 24), (2.6, 20.6), (0, 18.6), (-2.6, 20.6), (-3.9, 24), (-3.7, 27.4), (0, 28.8)]
        loft(g, "Bronze", [[(s * d, a * k, 24 + (b - 24) * k) for a, b in o] for k, d in ((1, 5.6), (1, 6.9), (.86, 7.1), (.8, 6.9))])
        for q in ([(-1.7, 21.6), (1.7, 21.6), (2.0, 22.6), (-2.0, 22.6)], [(-1.3, 22.9), (1.3, 22.9), (1.0, 25), (-.2, 27.4)], [(-1.9, 23.0), (-1.1, 23.0), (-1.2, 24.6), (-1.7, 25.4)], [(1.2, 23.0), (1.9, 23.0), (1.8, 25.0), (1.3, 24.4)]):
            hexa(g, "FabricGold", [(s * 6.8, a, b) for a, b in q], [(s * 7.3, a, b) for a, b in q])
        for i in range(5):
            a, b = -2.4 + .96 * i, -2.4 + .96 * (i + 1)
            f0, f1 = 6.5 + .16 * (i % 2), 6.5 + .16 * ((i + 1) % 2)
            e0, e1 = 9.4 + .5 * abs(i - 2.5), 9.4 + .5 * abs(i - 1.5)
            hexa(g, "Fabric", [(s * f0, a, e0), (s * f1, b, e1), (s * (f1 + .16), b, e1), (s * (f0 + .16), a, e0)], [(s * f0, a, 18.6), (s * f1, b, 18.6), (s * (f1 + .16), b, 18.6), (s * (f0 + .16), a, 18.6)])
        for z in (11.4, 17.4):
            bx(g, "FabricGold", s * 6.7, 0, z, .3, 4.7, .4, 0)
        bar(g, "Bronze", (s * 6.6, -3, 18.7), (s * 6.6, 3, 18.7), .3)
    fr(g, "Bronze", 0, 0, 62.9, 6, 6, 1.4, 11, 11)                                                                                  # 화로
    for s in (-1, 1):
        bx(g, "Bronze", 0, s * 5.2, 64.2, 11.6, 1.2, 1.1, .14)
        bx(g, "Bronze", s * 5.2, 0, 64.2, 1.2, 9.2, 1.1, .14)
        for i in range(5):
            fr(g, "Bronze", -4.6 + 2.3 * i, s * 5.4, 65.2, .7, .5, 1.3, .1, .1, 0, s * .5)
            fr(g, "Bronze", s * 5.4, -4.6 + 2.3 * i, 65.2, .5, .7, 1.3, .1, .1, s * .5, 0)
    bx(g, "Soot", 0, 0, 64.0, 9.4, 9.4, .9, .1)
    for x, y, w, h, dx, rz in ((0, 0, 4.4, 7.6, .8, .2), (2.2, 1.2, 3.0, 5.2, -.6, .8), (-2.2, -1.2, 3.0, 4.8, .7, 1.3), (-1.4, 2.4, 2.2, 3.6, .3, .5), (1.6, -2.4, 2.2, 3.4, -.3, 1)):
        fr(g, "Lava", x, y, 64.8, w, w * .8, h * .42, w * 1.12, w * .9, dx * .4, .1, rz)
        fr(g, "Lava", x, y, 64.8 + h * .41, w * 1.06, w * .86, h * .6, .1, .1, dx, -.2, rz)
    for x, y, w, d in ((-7.6, 2, .9, 8), (4, -7.6, 6, .9), (2, 7.5, 7, .9)):
        ash(g, x, y, 5.24, w, d, .22)


def pillar_shards(g):
    """불기둥 둘레에 떠오른 깨진 판 여덟(봉인의 섬). 자리·기울기는 geo_lake 의 옛 표 그대로"""
    for i, (x, z, y, w, d, yaw, tilt) in enumerate(((14, 9, 4, 6, 4, 20, 14), (-13, 16, -6, 5, 5, -34, -18), (6, 26, -14, 5, 3.4, 60, 12), (-8, 36, 13, 4.4, 4, 10, -20), (12, 48, 9, 3.6, 3, -20, 24), (-12, 62, 2, 3, 3.4, 48, 10), (5, 78, 11, 2.6, 2.4, 30, -14), (-3, 96, -9, 2.4, 2, -50, 18))):
        def slab(t):
            bx(t, "BasaltLight", 0, 0, -.45, w, d, .9, .14)
            fr(t, "Basalt", .1 * w, 0, -.44, w * .86, d * .8, -1.0 - .2 * (i % 3), w * .3, d * .4, -.1 * w, 0)                          # 뜯겨 나온 밑
            fr(t, "Basalt", -.28 * w, .1 * d, -.44, w * .36, d * .5, -1.5, w * .1, d * .1)
            for u, v, a, b in ((0, -.22, .6, .07), (0, .22, .6, .07), (-.26, 0, .06, .42), (.2, 0, .06, .3)):
                bx(t, "Lava", u * w, v * d, .4, a * w, b * d, .1, 0)
            ash(t, .3 * w, .34 * d, .44, .3 * w, .24 * d, .14)
            fr(t, "Basalt", .62 * w, -.3 * d, -.5, .22 * w, .26 * d, .6, .12 * w, .14 * d, rz=.5)
        M = Matrix.Translation((-x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(-tilt), 4, "X") @ Matrix.Rotation(math.radians(tilt * .6), 4, "Y")
        L.transformed(g, M, slab)


STREET = {
    "Lamp": lamp, "Lamp_Wall": lamp_wall, "Column_Full": column_full, "Column_High": column_high, "Column_Mid": column_mid, "Column_Stub": column_stub,
    "Column_Beam": column_beam, "Beam_Half": beam_half, "Column_Fallen": column_fallen, "Drum": drum,
    "Rail_Post": rail_post, "Rail_Post_Broken": rail_post_broken, "Rail_Span": lambda g: rail_span(g, 12), "Rail_Span_Short": lambda g: rail_span(g, 9), "Rail_Broken": rail_broken, "Bridge_Rail": bridge_rail,
    "Planter": lambda g: planter(g, 12, 8), "Planter_Long": lambda g: planter(g, 14, 7.6), "Bench": bench, "Cart": cart_body, "Cart_Full": cart_full,
    "Crate": crate, "Crate_Stack": crate_stack, "Barrel": barrel, "Amphora": amphora, "Amphora_Lying": amphora_lying, "Amphora_Group": amphora_group,
    "Tent": lambda g: tent(g, "Fabric"), "Tent_Gold": lambda g: tent(g, "FabricGold"), "Woodpile": woodpile, "Scaffold": scaffold,
    "Banner_Pole": banner_pole, "Banner_Red": lambda g: banner(g, "Fabric", "FabricGold", 0), "Banner_Gold": lambda g: banner(g, "FabricGold", "Fabric", 1), "Banner_White": lambda g: banner(g, "Linen", "Fabric", 2),
    "Signpost": signpost, "Sign_Arm": sign_arm, "Marker": marker, "Tree_A": tree_a, "Tree_B": tree_b, "Tree_C": tree_c,
    "Gate": gate, "Arch_Triumph": arch_triumph, "Hearth": hearth, "Fountain": fountain, "Well": well, "Flame_Column": flame_column,
    "Bollard": bollard, "Beacon": beacon, "Gatepost": gatepost, "Pillar_Shards": pillar_shards,
}
PREFIX = {"S%02d" % i: "S_" + n for i, n in enumerate(STREET)}
LIMIT = {"Lamp": 900, "Tree_A": 1500, "Tree_B": 1500, "Tree_C": 1500, "Column_Full": 1200, "Column_High": 1200, "Column_Mid": 1200, "Column_Stub": 1200, "Crate": 500, "Barrel": 500, "Amphora": 500, "Amphora_Lying": 500}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.environ.get("STREET_OUT", HERE)
    L.clear_scene()
    names = args or list(STREET)
    pre = {v: k for k, v in PREFIX.items()}
    objs, bad, pts, total, count = [], [], {}, 0, 0
    for n in names:
        g = R.G(pre["S_" + n])
        STREET[n](g)
        pts["S_" + n] = points(g)
        mine, tris = finish(g)
        bad += check(mine)
        if tris > LIMIT.get(n, 14000) or len(mine) > 10:
            bad.append("%s 한도 넘음 %d 삼각형 %d 메시" % (n, tris, len(mine)))
        print("  %-18s %2d 메시 %6d 삼각형" % (n, len(mine), tris))
        total, count = total + tris, count + len(mine)
        objs.append(mine)
    print("@@ 틀 %d · 메시 %d · 삼각형 %d · 이상:" % (len(names), count, total), bad or "없음")
    if not args:
        json.dump(pts, open(os.path.join(HERE, "KalodorStreet.json"), "w", encoding="utf-8"))
        flat = [o for m in objs for o in m]
        mk = L.Group("RomanOrigin_Marker", L.material("Basalt", R.PALETTE))
        mk.box(0, 0, 0, .8, .8, .8)
        flat.append(mk.finish())
        bpy.ops.object.select_all(action="DESELECT")
        for o in flat:
            o.select_set(True)
        bpy.context.view_layer.objects.active = flat[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "KalodorStreet.fbx"), use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                                 axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
        bpy.data.objects.remove(flat[-1], do_unlink=True)
    # 낱개 사진: 크기가 비슷한 것끼리 한 줄에, 줄마다 사람(키 5) 하나
    for o in (o for m in objs for o in m):
        o.hide_render = True
    size = [max(max(abs(v[0]) for o in m for v in o.bound_box) * 2, max(v[2] for o in m for v in o.bound_box) * .9, 4) for m in objs]
    man = L.Group("man", L.material("Linen", R.PALETTE))
    for x, z, w, d, h in ((-.5, 0, .98, 1, 2), (.5, 0, .98, 1, 2), (0, 2, 2, 1, 2), (-1.5, 2, .98, 1, 2), (1.5, 2, .98, 1, 2), (0, 4, 1.2, 1.2, 1.2)):
        man.box(x, 0, z + h / 2, w, d, h)
    man = man.finish()
    order = sorted(range(len(names)), key=lambda i: size[i])
    row, rows = [], []
    for i in order:
        if row and (len(row) == 6 or size[i] > size[row[0]] * 1.9 or (size[i] > 24 and len(row) == 2)):
            rows.append(row)
            row = []
        row.append(i)
    rows.append(row)
    for r, row in enumerate(rows):
        x = 4.0
        big = max(size[i] for i in row)
        man.location = (0, 0, 0)
        for i in row:
            w = size[i] * 1.12 + 1
            for o in objs[i]:
                o.hide_render = False
                o.location = (x + w / 2, 0, 3 if names[i].startswith(("Banner_R", "Banner_G", "Banner_W", "Sign_A", "Lamp_W")) else 0)
            x += w
        mid = x / 2 - 1.5
        bpy.context.scene.view_settings.exposure = 1.3
        L.render(out, "street_%02d" % r, (mid - x * .1, -(x + 4) * 1.22, big * .5 + x * .2), (mid, 0, big * .42), (1800, int(max(420, min(1300, 1800 * big * 1.35 / x)))))
        for i in row:
            for o in objs[i]:
                o.hide_render = True
        print("  줄", r, [names[i] for i in row])
    print("done")


if __name__ == "__main__":
    main()
