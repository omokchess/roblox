# -*- coding: utf-8 -*-
"""
mine_build.py — 광산을 부품 표로 짓는다(2026-12-27). 배치표 = mine_plan_draw.py, 설계서 = 회사/광산_설계.md.

  python tools/mine_build.py            → tools/mine_out/*.json + 검사
  GEO_DATA=tools/mine_out GEO_TOP=광산2 GEO_DIM=0.6 python tools/geo_studio.py push [구역 …]

산 = 큰 덩어리(MOUNT)에서 방·문·승강기 길을 파낸 상자들(carve). 섬 땅 = 늪 3판과 같은 층층 판(mire_build.Mire)을 광산 색으로.
승강기 = src/server/StopLiftService.luau(꼬리표 StopLift). 좌표: 산 안 (u, v) → 월드 W(u), Z(v). 북 = -z."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import canyon_build as CB  # noqa: E402
import geo_build as B  # noqa: E402
import mine_plan_draw as M  # noqa: E402
import mine_skin as SKIN  # noqa: E402
import mine_town as TOWN  # noqa: E402
import mine_floors as FLOORS  # noqa: E402
import mine_deeps as DEEPS  # noqa: E402
import mine_land as LAND  # noqa: E402
import mire_build as MB  # noqa: E402

OUT = os.environ["GEO_DATA"] = os.path.join(HERE, "mine_out")
U0, V0 = M.AT[0] + M.MT[0], M.AT[1] + M.MT[1]
B.C.update({
    "mr0": (132, 122, 98), "mr1": (118, 109, 88), "mr2": (148, 137, 110), "mr3": (102, 95, 78), "mrW": (92, 85, 70), "mrK": (80, 74, 62),
    "ochre": (166, 126, 72), "ochreD": (138, 102, 60), "rust": (134, 80, 58), "rustD": (108, 66, 51), "kao": (190, 183, 163), "kaoD": (164, 157, 139), "cop": (112, 128, 112), "copD": (90, 103, 91),
    "du0": (122, 114, 96), "du1": (110, 102, 86), "du2": (134, 125, 105), "du3": (98, 91, 77), "du4": (144, 135, 114), "grv": (92, 88, 78), "lane": (136, 124, 100), "laneD": (120, 108, 88), "laneL": (152, 140, 114),
    "steelM": (150, 150, 146), "brassM": (166, 134, 80), "bossR": (216, 84, 52), "rugR": (122, 66, 52), "rugD": (92, 52, 44), "springW": (120, 176, 184), "pitW": (62, 96, 100), "pine0": (84, 92, 62), "pine1": (98, 105, 70), "pine2": (72, 80, 56), "wd": (100, 83, 62), "wdD": (74, 61, 47), "wdL": (122, 102, 76), "wf0": (92, 77, 58), "wf1": (98, 82, 62), "wf2": (105, 88, 66), "wf3": (86, 72, 55), "ir": (62, 64, 68), "irD": (44, 46, 50), "irR": (106, 70, 54), "amber": (255, 190, 104), "bed": (70, 66, 58), "bedD": (58, 55, 49),
    "winL": (206, 172, 122), "ochI": (152, 126, 86), "ochJ": (126, 101, 69), "linen": (206, 192, 162), "linenD": (182, 166, 136),
    "moss": (128, 118, 96), "mossD": (112, 103, 84), "mossL": (142, 132, 108), "rk0": (122, 113, 91), "rk1": (136, 126, 101), "rk2": (150, 139, 112), "rk3": (106, 98, 80), "rkW": (88, 82, 68),
})
FL = {q[0]: q[1] for q in M.FLOORS}
ROOM = {(f, r[0]): r for f in M.ROOMS for r in M.ROOMS[f]}
# 덩어리마다 (켜의 윗높이 비율, 색, 재질). 1F 황토 · 2F 붉은 흙 · 3F 흰 고령토 · 4F 푸른 구리 돌 · 위는 짙은 바위(설계서 9절). 색으로만 내고 튀어나오지 않는다
LI, SA, SL = "Limestone", "Sandstone", "Slate"
STRATA = {
    "1F": [(.2, "mr3", SA), (.27, "ochreD", SA), (.6, "mr0", SA), (.72, "ochre", LI), (.77, "ochreD", SA), (1, "mr1", SA)],
    "2F": [(.3, "mr0", SA), (.42, "rust", SA), (.5, "rustD", SA), (1, "mr2", LI)],
    "3F 아래": [(.35, "mr1", SA), (.75, "kao", LI), (1, "kaoD", LI)], "3F 위": [(.4, "mr0", SA), (1, "mr1", SA)],
    "4F 아래": [(.3, "mr0", SA), (.7, "cop", LI), (1, "copD", SA)], "4F 위": [(1, "mr2", LI)],
    "5F 아래": [(1, "mr3", SA)], "5F 위": [(.5, "mr1", SA), (1, "mr3", SA)], "6F": [(.55, "mr3", SA), (1, "mr1", SA)], "7F": [(.35, "mrW", SA), (1, "mr3", SA)], "8F": [(.7, "mr1", SA), (1, "mr2", LI)],
    "지하": [(1, "mrW", SA)], "지하 동쪽": [(1, "mrW", SA)],
}


def strata():
    """MOUNT 를 켜로 나눈 덩어리들. 지하는 층마다 한 켜"""
    out = []
    for n, b, lo, hi in M.MOUNT:
        if n.startswith("지하"):
            for a, z, c, m in ((-460, -334, "mrK", SA), (-334, -274, "mr3", SA), (-274, -214, "mrK", SA), (-214, -154, "ochreD", SA), (-154, -94, "mrW", SA), (-94, -40, "mr3", SA), (-40, 8, "mrW", SA)):
                if min(z, hi) > max(a, lo):
                    out.append((n, b, max(a, lo), min(z, hi), c, m))
            continue
        y = lo
        for k, c, m in STRATA[n]:
            out.append((n, b, y, round(lo + (hi - lo) * k), c, m))
            y = out[-1][3]
    return out


def seal(P, first):
    """맞닿은 바위끼리 틈으로 햇빛이 새지 않게: 옆이 통째로 다른 바위면 그 속으로 5 밀어 넣는다(빛을 재는 칸이 4 라, 그보다 얕으면 이음매가 줄무늬로 샌다)"""
    rows = P.rows[first:]
    lo, hi, _ = B.world_boxes(rows)
    a, z = lo.copy(), hi.copy()
    for i, r in enumerate(rows):
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            for side in (0, 1):
                p = z[i][ax] if side else a[i][ax]
                near = (abs((a[:, ax] if side else z[:, ax]) - p) < .01)
                w = np.minimum(z[:, o], z[i][o]) - np.maximum(a[:, o], a[i][o])
                if (np.prod(np.maximum(w, 0), axis=1) * near).sum() > np.prod(z[i][o] - a[i][o]) * .999:
                    n = [j for j in np.nonzero((np.prod(np.maximum(w, 0), axis=1) > 0) & near)[0] if j != i]
                    d = .3 if ax == 1 or any(rows[j][4] != r[4] for j in n) else max(.3, min(5, min(z[j][ax] - a[j][ax] for j in n) - 1))
                    r[5][ax] = round(r[5][ax] + d, 3)
                    r[6][ax] = round(r[6][ax] + (d / 2 if side else -d / 2), 3)


def W(u):
    return U0 + u


def Z(v):
    return V0 + v


def put(P, name, u0, u1, y0, y1, v0, v1, c, mat="Sandstone", **kw):
    """산 안 좌표 상자. 맞닿은 덩어리 사이로 바깥이 안 비치게 크기를 줄이지 않는다"""
    P.box(name, W(u0), W(u1), y0, y1, Z(v0), Z(v1), c, mat, **kw)
    P.rows[-1][5] = [round(v, 3) for v in (u1 - u0, y1 - y0, v1 - v0)]


# ================================================================ 파내기
def opening(f, link):
    """이음 하나 → 뚫을 상자 (u0, u1, v0, v1, 밑, 위)와 벽이 서는 축"""
    a, b, (u, v), w, k = link
    ra, rb = ROOM[(f, a)], ROOM[tuple(b.split(":")) if ":" in b else (f, b)]
    qs = [r[1] for r in (ra, rb)]
    y = max(M.level(r, u, v) for r in (ra, rb)) if k != "물문" else min(M.level(r, u, v) for r in (ra, rb))
    tops = [(M.level(r, u, v) + r[3]) if isinstance(r[2], tuple) else r[3] for r in (ra, rb)]
    side = "u" if any(max(q[0] - u, u - q[1]) > 0 for q in qs) or any(u in q[:2] for q in qs) and not any(v in q[2:] for q in qs) else "v"
    h = min(min(tops) - 1.5, y + (12 if k in ("문", "지름길") and w <= 12 else 16 if w <= 16 else 22))
    if k == "트임":
        h = min(tops) - 1
    i = 0 if side == "u" else 2
    edge = sorted(q for r in qs for q in r[i:i + 2] if abs(q - (u, v)[i // 2]) <= 20)
    c = (u, v)[i // 2]
    lo, hi = min([e for e in edge if e <= c] or [c], key=lambda e: c - e), min([e for e in edge if e >= c] or [c], key=lambda e: e - c)
    if side == "u":
        return (lo - .5, hi + .5, v - w / 2, v + w / 2, y, h), side
    return (u - w / 2, u + w / 2, lo - .5, hi + .5, y, h), side


def voids():
    out = []
    for (f, n), r in ROOM.items():
        for b, lo, hi in M.pieces(r):
            out.append((*b, lo, hi))
    for f, ls in M.LINKS.items():
        out += [opening(f, k)[0] for k in ls]
    y = ROOM[("1F", "승강기 마당")][1]
    out.append((520, y[1], y[2], y[3], 90, 109))                                            # 마당은 2층 밑을 뺀 데만 하늘로 트인다
    g, c, s = M.GRATE, M.CAGE, M.SHAFT2
    out.append((*g, -340.5, 8.5))
    out.append((c[0] - 1, c[1] + 1, c[2] - 1, c[3] + 1, -446, 9))
    out.append((510 - .5, c[0], 304, 334, -444, -424))                                         # B6 승강장: 부르는 단추가 설 자리까지
    out.append((s[0] - 1, s[1] + 1, s[2] - 1, s[3] + 1, -446, 34))
    for f, n, (u, v) in M.STOPS2:
        out.append((u - 11, u + 8, ROOM[(f, n)][1][3] - .5, s[2], FL[f], FL[f] + 14))
    return out + SKIN.holes()


def carve(P, masses, holes):
    """큰 덩어리에서 구멍을 뺀 나머지를 상자로. 높이 켜마다 네모로 묶고, 위아래로 같은 네모는 다시 잇는다"""
    ys = sorted({y for m in masses for y in m[2:4]} | {round(y, 2) for h in holes for y in h[4:]})
    live, done, first = {}, [], len(P.rows)
    for a, b in zip(ys, ys[1:]):
        if b - a < .05:
            continue
        y = (a + b) / 2
        ms, hs = [(i, m) for i, m in enumerate(masses) if m[2] < y < m[3]], [h for h in holes if h[4] < y < h[5]]
        now = {}
        if ms:
            us = sorted({v for _, m in ms for v in m[1][:2]} | {v for h in hs for v in h[:2]})
            vs = sorted({v for _, m in ms for v in m[1][2:]} | {v for h in hs for v in h[2:4]})
            uc, vc = (np.array(us[1:]) + us[:-1]) / 2, (np.array(vs[1:]) + vs[:-1]) / 2
            k = np.zeros((len(vc), len(uc)), int)
            for i, m in ms:
                k[np.ix_((vc > m[1][2]) & (vc < m[1][3]), (uc > m[1][0]) & (uc < m[1][1]))] = i + 1
            for h in hs:
                k[np.ix_((vc > h[2]) & (vc < h[3]), (uc > h[0]) & (uc < h[1]))] = 0
            for q0, q1, r0, r1, _, i in B.rects(k.astype(float), k, k > 0):
                now[(us[q0], us[q1], vs[r0], vs[r1], i - 1)] = a
        for key in list(live):
            if key in now:
                now[key] = live.pop(key)
            else:
                done.append((key, live.pop(key), a))
        live = now
    done += [(key, lo, ys[-1]) for key, lo in live.items()]
    for (u0, u1, v0, v1, i), lo, hi in done:
        n = masses[i][0]
        P.group = "산 " + n.split()[0]
        put(P, "산", u0, u1, lo, hi, v0, v1, *masses[i][4:6])
    seal(P, first)
    return len(done)


def ramps(P):
    """비탈: 높이 1 의 넓은 판을 조금씩 어긋나게 겹친다"""
    P.group = "비탈"
    for (f, n), r in ROOM.items():
        if r[4] != "비탈":
            continue
        (u0, u1, v0, v1), (hi, lo, way) = r[1], r[2]
        k = int(round(hi - lo))
        a, b = (u0, u1) if way[0] == "u" else (v0, v1)
        for i in range(k):
            s, e = a + (b - a) * i / k, b
            y = lo + i
            jog = ((i * 5) % 7 - 3) * .16
            s = max(a, s + jog)
            c, mat = ("laneD", "lane", "du1", "laneD", "du3")[i * 3 % 5], ("Sand", "Sandstone")[i % 3 == 2]
            # 판은 뒤로 네 단만 물린다(그 밑은 산)
            e = min(b, s + (b - a) / k * 5) if i < k - 5 else b
            if way[0] == "u":
                put(P, "비탈 판", s, e, y - (0 if i == 0 else .4), y + 1 - (.5 if i == k - 1 else 0), v0, v1, c, mat)
            else:
                put(P, "비탈 판", u0, u1, y - (0 if i == 0 else .4), y + 1 - (.5 if i == k - 1 else 0), s, e, c, mat)
        for i in range(0, k, 5):                                                           # 판 밑 채움
            s = a + (b - a) * (i + 5) / k
            if s < b and i:
                q = (s - (b - a) * 5 / k, b, v0, v1) if way[0] == "u" else (u0, u1, s - (b - a) * 5 / k, b)
                put(P, "비탈 밑", q[0], q[1], lo + i - 5.2, lo + i - .2, q[2], q[3], "mr3")


# ================================================================ 바깥: 승강장 · 선반 · 난간 돌
def solid(u, v, y):
    return any(b[0] < u < b[1] and b[2] < v < b[3] and lo <= y < hi for _, b, lo, hi in M.MOUNT)


def ledges(P):
    P.group = "선반"
    for f in ("2F", "3F", "4F", "5F", "6F", "7F", "8F"):
        y = FL[f]
        out = [r for r in M.ROOMS[f] if r[4] == "바깥"]
        for r in out:
            u0, u1, v0, v1 = r[1]
            if r[0] == "승강장":
                P.group = "승강장"
                wall = next(b[1] for _, b, lo, hi in M.MOUNT if lo <= y < hi)               # 산에서 튀어나온 데는 널바닥과 버팀대
                n = max(1, round((v1 - v0) / 4))
                put(P, "승강장 보", wall - 6 if f != "2F" else u0, u1, y - 3, y - .6, v0 + 1, v0 + 3.4, "ir", "Metal")
                put(P, "승강장 보", wall - 6 if f != "2F" else u0, u1, y - 3, y - .6, v1 - 3.4, v1 - 1, "ir", "Metal")
                for i in range(n):
                    put(P, "승강장 널", u0 + (0 if f == "2F" else -.2), u1, y - .62, y, v0 + (v1 - v0) * i / n + .06, v0 + (v1 - v0) * (i + 1) / n - .06, ("wd", "wdL", "wdD", "wd")[i * 3 % 4], "WoodPlanks")
                P.group = "선반"
            else:
                put(P, "선반 돌", u0, u1, y - .5, y + .02, v0, v1, "kaoD" if f == "3F" else "mr2" if FL[f] < 300 else "mr3")
            # 난간 돌: 산도 다른 선반도 승강기도 아닌 쪽
            for ax, e, lo, hi, d in (("v", v0, u0, u1, -1), ("v", v1, u0, u1, 1), ("u", u0, v0, v1, -1), ("u", u1, v0, v1, 1)):
                pt = lambda t, k=1: (t, e + d * k) if ax == "v" else (e + d * k, t)  # noqa: B023,E731
                free = lambda t: not solid(*pt(t), y + 1) and not solid(*pt(t, 5), y + 1) and not any(M.ins(q[1], *pt(t)) for q in out if q is not r) and not (ax == "u" and d > 0 and 311 < t < 329 and e > 520)  # noqa: B023,E731
                ts, i = np.arange(lo + 1, hi, 2), 0
                while i < len(ts):
                    if not free(ts[i]):
                        i += 1
                        continue
                    j = i
                    while j + 1 < len(ts) and free(ts[j + 1]):
                        j += 1
                    a, b, k = ts[i] - 1, min(hi, ts[j] + 1), 0
                    s = a
                    while s < b - .5:                                                       # 토막 길이·높이가 다 다르다
                        L = (9.4, 14.2, 6.6, 11.8, 17.0, 7.8)[(k * 5 + int(e)) % 6]
                        t = b if b - s < L + 4 else s + L
                        h, w = (3.6, 4.0, 3.2, 4.2, 3.4)[(k * 3 + int(a)) % 5], (2.6, 3.0, 2.4)[k % 3]
                        q = (s + .1, t - .1, *sorted((e, e - d * w))) if ax == "v" else (*sorted((e, e - d * w)), s + .1, t - .1)
                        put(P, "난간 돌", q[0], q[1], y - .3, y + h, q[2], q[3], ("mr0", "mr3", "mr1", "mr2")[(k + int(e)) % 4])
                        s, k = t, k + 1
                    i = j + 1


# ================================================================ 승강기
def lift(P, name, title, box, door, stops, speed, sealed, H):
    """멈추는 데가 여럿인 승강기. box = 칸 자리, door = 문이 난 쪽 ("u-", "v-"), stops = [(이름, 높이)], H = 칸 높이"""
    u0, u1, v0, v1 = box
    cu, cv, w = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 - .6
    y = FL["1F"]
    P.model(name, ["StopLift"], Stops=json.dumps([[n, h] for n, h in stops], ensure_ascii=False), Sealed=",".join(sealed), Home="1F", Speed=speed, Title=title, Face="Right" if door == "u-" else "Back", Persistent=True, CableTop=562 if door == "u-" else 34)
    side = {"u-": (-1, 0), "v-": (0, -1)}[door]
    for n, h in stops:                                                                      # 부르는 단추와 층마다 막는 쇠살문
        P.group = name
        g = 8 if door == "u-" else 6
        a = (u0 - 2.2, cv - g - 2.6) if door == "u-" else (cu - g - 1.4, v0 - 3)
        put(P, "단추 기둥", a[0] - .8, a[0] + .8, h, h + 4.4, a[1] - .8, a[1] + .8, "ir", "Metal")
        put(P, "Call_" + n, a[0] - .5, a[0] + .5, h + 4.4, h + 5.2, a[1] - .5, a[1] + .5, "amber", "Neon", hit=False)
        P.group = name + "/Gate_" + n
        for i in range(int(g * 2 / 2) + 1):
            t = -g + i * 2
            q = (u0 - 1.3, u0 - .9, cv + t - .2, cv + t + .2) if door == "u-" else (cu + t - .2, cu + t + .2, v0 - 1.3, v0 - .9)
            put(P, "쇠살", q[0], q[1], h, h + 6, q[2], q[3], "ir", "Metal")
        for dy in (.6, 3.2, 5.7):
            q = (u0 - 1.35, u0 - .85, cv - g, cv + g) if door == "u-" else (cu - g, cu + g, v0 - 1.35, v0 - .85)
            put(P, "쇠살", q[0], q[1], h + dy, h + dy + .3, q[2], q[3], "irD", "Metal")
    P.group = name + "/Hatch"
    n = int((u1 - u0) / 4)
    for i in range(n if stops[0][1] < stops[1][1] else 0):                                  # 1F 가 맨 위인 승강기는 덮개가 없다
        put(P, "덮개", u0 + (u1 - u0) * i / n + .04, u0 + (u1 - u0) * (i + 1) / n - .04, y - 1, y - .02, v0, v1, ("wdD", "wd")[i % 2], "WoodPlanks")
    cab = name + "/Cab"                                                                      # 보이는 칸은 틀(V_Cage), 상자들은 안 보이는 부딪힘
    P.model(cab)
    P.kit("V_Cage", W(cu), y, Z(cv), 0 if door == "u-" else -90, 1 if w > 12 else round(24 / 28, 3))
    P.kits[-1] += [False, cab]
    P.veil = True
    put(P, "칸 바닥", cu - w, cu + w, y - .9, y + .05, cv - w, cv + w, "wd", "WoodPlanks")
    for s in (-1, 1):
        for q in ((cu + s * w - .5, cu + s * w + .5, cv - w, cv + w), (cu - w, cu + w, cv + s * w - .5, cv + s * w + .5)):
            put(P, "칸 테", q[0], q[1], y - 1.3, y - .2, q[2], q[3], "ir", "Metal")
            put(P, "칸 테", q[0], q[1], y + H - 1, y + H, q[2], q[3], "ir", "Metal")
        for t in (-1, 1):
            put(P, "칸 기둥", cu + s * w - .6, cu + s * w + .6, y, y + H, cv + t * w - .6, cv + t * w + .6, "ir", "Metal")
    g = 8 if door == "u-" else 6
    for du, dv in ((-1, 0), (1, 0), (0, -1), (0, 1)):                                       # 사방 쇠살(문 쪽은 문폭만 비운다). 밖이 훤히 보여야 한다
        k = 7 if w > 12 else 6
        for i in range(1, k):
            t = -w + 2 * w * i / k
            if (du, dv) == side and abs(t) < g + .4:
                continue
            q = (cu + du * w - .25, cu + du * w + .25, cv + t - .25, cv + t + .25) if du else (cu + t - .25, cu + t + .25, cv + dv * w - .25, cv + dv * w + .25)
            put(P, "칸 살", q[0], q[1], y, y + H - 1, q[2], q[3], "irD", "Metal")
        for dy in (3.4, 8.6, 13.8):
            for a, b in (((-w, -g), (g, w)) if (du, dv) == side else ((-w, w),)):
                q = (cu + du * w - .3, cu + du * w + .3, cv + a, cv + b) if du else (cu + a, cu + b, cv + dv * w - .3, cv + dv * w + .3)
                put(P, "칸 살", q[0], q[1], y + dy, y + dy + .4, q[2], q[3], "irD", "Metal")
        for a, b in (((-w, -g), (g, w)) if (du, dv) == side else ((-w, w),)):               # 떨어지지 않게 안 보이는 막이
            q = (cu + du * w - .4, cu + du * w + .4, cv + a, cv + b) if du else (cu + a, cu + b, cv + dv * w - .4, cv + dv * w + .4)
            put(P, "막이", q[0], q[1], y, y + H - 1, q[2], q[3], "ir", "SmoothPlastic", t=1.0)
    for i in range(3):
        t = -w + 2 * w * (i + .5) / 3
        put(P, "지붕 보", cu - w, cu + w, y + H - .9, y + H - .2, cv + t - .4, cv + t + .4, "ir", "Metal")
        put(P, "지붕 보", cu + t - .4, cu + t + .4, y + H - .9, y + H - .2, cv - w, cv + w, "ir", "Metal")
    put(P, "칸 고리", cu - 1.6, cu + 1.6, y + H, y + H + 2.4, cv - 1.6, cv + 1.6, "irR", "CorrodedMetal")
    P.veil = False
    P.put("칸등", (.4, .4, .4), (W(cu), y + H - 2.2, Z(cv)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 196, 120, 34, 1.2])
    P.group = cab + "/Door"
    for i in range(int(g * 2 / 2) + 1):
        t = -g + i * 2
        q = (u0 + .4, u0 + .8, cv + t - .2, cv + t + .2) if door == "u-" else (cu + t - .2, cu + t + .2, v0 + .4, v0 + .8)
        put(P, "칸 문", q[0], q[1], y + .1, y + 9, q[2], q[3], "irR", "CorrodedMetal")
    q = (u0 + .3, u0 + .9, cv - g, cv + g) if door == "u-" else (cu - g, cu + g, v0 + .3, v0 + .9)
    put(P, "칸 문", q[0], q[1], y + 4, y + 4.5, q[2], q[3], "irR", "CorrodedMetal")
    P.group = cab + "/Buttons"                                                              # 단추판: 문 옆 기둥. 위 층이 위에 온다
    m = len(stops)
    a = (u0 + 1.7, cv - g - 2.6) if door == "u-" else (cu - g - 2.6, v0 + 1.7)
    q = (a[0] - .5, a[0], a[1] - 2.4, a[1] + 2.4) if door == "u-" else (a[0] - 2.4, a[0] + 2.4, a[1] - .5, a[1])
    put(P, "단추판", q[0], q[1], y + 1.6, y + 2.2 + (m + 1) // 2 * 1.5, q[2], q[3], "irD", "Metal")
    for i, (nm, _) in enumerate(sorted(stops, key=lambda s: s[1])):
        t = -1.1 if i % 2 == (door == "u-") else 1.1                                       # 칸 안에서 보아 왼쪽부터
        q = (a[0], a[0] + .3, a[1] + t - .95, a[1] + t + .95) if door == "u-" else (a[0] + t - .95, a[0] + t + .95, a[1], a[1] + .3)
        put(P, nm, q[0], q[1], y + 2 + i // 2 * 1.5, y + 3.2 + i // 2 * 1.5, q[2], q[3], "wdL", "Metal")


def lifts(P):
    P.zone = "승강기"
    stops = [(f, FL[f]) for f, _ in M.STOPS]
    lift(P, "큰 승강기", "큰 승강기", M.CAGE, "u-", stops + [("B6", FL["B6"])], 50, ["B6"], 19)
    lift(P, "지하 승강기", "지하 승강기", M.SHAFT2, "v-", [(f, FL[f]) for f, *_ in M.STOPS2], 45, ["B3", "B5", "B6"], 13)
    # 칸을 이끄는 탑과 꼭대기 바퀴 둘. 줄과 바퀴는 화면(StopLiftView)이 칸에 맞춰 움직인다
    u0, u1, v0, v1 = M.CAGE
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    for i in range(16):
        P.kit("V_Rail", W(cu), 8 + 34 * i, Z(cv))
        P.kits[-1] += [False, "승강기 탑"]
    P.kit("V_Head", W(cu), 552, Z(cv))
    P.kits[-1] += [False, "승강기 탑"]
    for du in (-8, -32):
        P.kit("V_Wheel", W(cu + du), 562, Z(cv))
        P.kits[-1] += [False, "큰 승강기/Wheels"]
    P.group = "마당 울타리"
    y = FL["1F"]
    for q in ((u0 - 1.4, u1 + 1.4, v0 - 1.8, v0 - 1), (u0 - 1.4, u1 + 1.4, v1 + 1, v1 + 1.8), (u1 + 1, u1 + 1.8, v0 - 1.8, v1 + 1.8), (u0 - 1.4, u0 - .8, v0 - 1.8, 312), (u0 - 1.4, u0 - .8, 328, v1 + 1.8)):
        put(P, "울타리", q[0], q[1], y, y + 5.4, q[2], q[3], "ir", "DiamondPlate", t=.35)
        put(P, "울타리 갓", q[0] - .2, q[1] + .2, y + 5.4, y + 6, q[2] - .2, q[3] + .2, "irR", "CorrodedMetal")


# ================================================================ 방 안(1단계: 큰 물건 · 건물 자리 · 임시 등)
DRESSED = {"1F", *FLOORS.FLOORS, *DEEPS.FLOORS}                                                                          # 속까지 꾸민 층(임시 물건과 임시 등을 안 놓는다)


def rooms(P):
    for f in M.ROOMS:
        if f in DRESSED:
            continue
        P.zone = f
        P.group = "큰 물건"
        for n, (u0, u1, v0, v1) in M.FIX[f]:
            r = next(r for r in M.ROOMS[f] if r[1][0] <= u0 and u1 <= r[1][1] and r[1][2] <= v0 and v1 <= r[1][3])
            y, top = r[2], r[3]
            h = {"돌기둥": top - y, "큰 저울": 30, "추 감는 틀": 24, "네모 화덕": 5, "침상": 2.4, "긴 탁자": 3.4, "책상": 3.4, "정산 창구": 5, "창구": 5, "준비 탁자": 3.2, "샘": 3, "금고 문 벽": 40, "저울 판사석": 14, "증거함": 5, "종": 16, "쇠문": 14, "전철기": 5, "펌프": 18, "나눔 상자": 4, "쌓은 판금": 14, "광맥": 26, "큰 동바리": top - y}.get(n, 10)
            put(P, n, u0, u1, y - .1, y + min(h, top - y), v0, v1, "mr3" if n == "돌기둥" else "wd", "Slate" if n == "돌기둥" else "Wood")
        P.group = "임시 등"
        for r in M.ROOMS[f]:
            if r[4] == "바깥":
                continue
            (u0, u1, v0, v1) = r[1]
            nu, nv = max(1, round((u1 - u0) / 70)), max(1, round((v1 - v0) / 70))
            for i in range(nu):
                for j in range(nv):
                    u, v = u0 + (u1 - u0) * (i + .5) / nu, v0 + (v1 - v0) * (j + .5) / nv
                    y = M.level(r, u, v)
                    top = y + r[3] if isinstance(r[2], tuple) else r[3]
                    P.put("임시 등", (1.6, .6, 1.6), (W(u), min(top - 1, y + 34), Z(v)), "amber", "Neon", hit=False, light=[255, 206, 140, 60, 1.5])
    P.zone, P.group = "산", "쇠살 뚜껑"
    g = M.GRATE
    for f in ("1F", "B1", "B2", "B3", "B4", "B5"):
        y = FL[f]
        for i in range(13):
            put(P, "쇠살", g[0] + 4 * i - .4, g[0] + 4 * i + .4, y - 1.4, y - .1, g[2], g[3], "ir", "Metal", hit=False)
            put(P, "쇠살", g[0], g[1], y - 1.9, y - .6, g[2] + 4 * i - .4, g[2] + 4 * i + .4, "irD", "Metal", hit=False)
        put(P, "막이", *g[:2], y - 1.6, y, *g[2:], "ir", "SmoothPlastic", t=1.0)


# ================================================================ 섬 땅(늪 3판의 층층 판을 빌린다)
class Land:
    """mire_build 가 보는 배치표 대신"""
    X0, X1, Z0, Z1 = M.AT[0], M.AT[0] + M.SIZE[0], M.AT[1], M.AT[1] + M.SIZE[1]
    HOLE = (U0, U0 + 560, V0, V0 + 440)
    ROCK = [(M.AT[0] + a, M.AT[0] + b, M.AT[1] + c, M.AT[1] + d, y) for a, b, c, d, y in M.ROCK]
    GROUND = [(M.AT[0] + a, M.AT[0] + b, M.AT[1] + c, M.AT[1] + d, y) for a, b, c, d, y in M.GROUND]
    WATER, WIND, DEN = [], [], []
    PATHS = [(n, w, [(M.AT[0] + p, M.AT[1] + q, max(M.ground(p, q)[0], 8)) for p, q in pts]) for n, w, pts in M.ROADS]
    ins, steps = staticmethod(MB.M.ins), staticmethod(MB.M.steps)

    @staticmethod
    def surface(x, z):
        p, q = x - M.AT[0], z - M.AT[1]
        if M.ins((M.MT[0], M.MT[0] + 560, M.MT[1], M.MT[1] + 440), p, q):
            return -500, "구멍"
        y, k = M.ground(p, q)
        return y, {"채석장": "터"}.get(k, k)


class Dust(MB.Mire):
    def skin(self, kind, y, n):
        if kind == 5:
            return ("lane", "laneD", "laneL", "lane")[n % 4], "Sand"
        if kind == 4:
            return (("mr0", "mr2", "mr1", "mr0")[n % 4] if y < 12 else ("ochre", "ochreD")[n % 2] if y < 26 else ("ochI", "ochJ")[n % 2]), "Slate"
        return ("du1", "du0", "du2", "du3", "du0", "du4", "grv")[(n * 3 + int(y)) % 7], "Sand"


def ground(P):
    MB.M = Land
    for k in ("X0", "X1", "Z0", "Z1"):
        setattr(MB.Same, k, getattr(Land, k))
    MB.Same.AT = (0, 0)
    S = Dust(*MB.grids())
    P.zone, P.group = "땅", "땅"
    S.build(P)
    MB.rocks(P, S)
    MB.shore(P, S)
    a, b, c, d = Land.HOLE                                                                  # 산 자리는 바다가 아니다: 그 둘레에 생긴 물가 바위를 뺀다
    P.rows[:] = [r for r in P.rows if not (r[0] == "땅/물가" and a - 9 < r[6][0] < b + 9 and c - 9 < r[6][2] < d + 9)]
    for r in P.rows:                                                                        # 이끼 자리는 마른 흙으로
        r[3] = {"Grass": "Sand", "Mud": "Sand", "Slate": "Sandstone"}.get(r[3], r[3]) if r[0].split("/")[0] in ("땅", "바위") else r[3]
        r[1] = r[1].replace("이끼", "흙")
    return S, LAND.build(P, S, sys.modules[__name__])


VIEWS = [   # (이름, 선 자리 u v y, 볼 자리 u v y, 사람)
    ("남문에서_정면", -140, 1070, None, 280, 300, 230, 1), ("앞마당", 104, 540, None, 104, 420, 60, 1), ("마을_문에서", 104, 392, 8, 280, 220, 40, 1), ("마을_쇠살", 280, 260, 8, 280, 215, -60, 0), ("승강기_마당", 512, 420, 8, 540, 320, 60, 1), ("승강기_올려봄", 505, 436, 8, 535, 320, 420, 0),
    ("2F_정산홀", 400, 290, 108, 330, 120, 122, 1), ("3F_승강장에서", 507, 398, 176, 260, 398, 200, 1), ("3F_선반", 300, 398, 176, 520, 398, 190, 1), ("3F_디펜스룸", 271, 322, 176, 271, 180, 190, 1), ("5F_법정", 214, 276, 294, 290, 120, 306, 1), ("6F_선반", 340, 324, 346, 520, 324, 352, 1),
    ("8F_선반", 380, 272, 468, 300, 620, 380, 1), ("8F_방", 316, 240, 468, 342, 130, 484, 1), ("내림_갱도", 22, 356, 6, 22, 200, -40, 1), ("B1_갈림홀", 262, 262, -84, 340, 160, -74, 1), ("B2_배수로", 460, 302, -144, 200, 302, -136, 1), ("B3_노다지", 292, 312, -204, 250, 150, -190, 1),
    ("B4_동바리홀", 340, 218, -264, 240, 218, -250, 1), ("B5_저울광장", 440, 382, -324, 370, 330, -312, 1), ("B6_보스룸", 340, 96, -444, 270, 300, -400, 1), ("채석장", 420, 755, None, 720, 760, 20, 1), ("산_북서에서", -330, -110, None, 260, 220, 260, 1), ("마을_동쪽에서", 474, 318, 8, 200, 210, 30, 1), ("마을_북서에서", 100, 100, 8, 400, 300, 34, 1), ("조합_앞", 172, 226, 8, 112, 226, 26, 1), ("대장간_앞", 250, 156, 8, 240, 108, 24, 1), ("여관_앞", 264, 310, 8, 250, 350, 26, 1), ("금고_앞", 392, 224, 8, 440, 224, 26, 1), ("잡화점_앞", 420, 158, 8, 440, 118, 22, 1), ("약방_앞", 338, 150, 8, 330, 108, 22, 1),
    ("산_동쪽_뒷길", 800, 250, None, 400, 260, 260, 1),
    ("2F_창구", 300, 134, 108, 262, 90, 116, 1), ("2F_장부실", 196, 150, 108, 90, 110, 116, 1), ("2F_추곳간", 178, 212, 108, 80, 262, 116, 1), ("2F_대기실", 490, 380, 108, 330, 330, 116, 1), ("2F_홀_서남", 232, 254, 108, 400, 160, 126, 1),
    ("3F_서쪽길목", 120, 214, 176, 160, 150, 184, 1), ("3F_추방", 326, 348, 176, 404, 358, 182, 1), ("3F_서쪽굴", 100, 214, 176, 60, 214, 184, 1), ("4F_쉼터_문", 338, 326, 238, 335, 230, 246, 1), ("4F_밥상", 376, 214, 238, 440, 250, 244, 1), ("4F_잠자리", 164, 286, 238, 96, 226, 244, 1), ("4F_보급창구", 236, 160, 238, 150, 80, 246, 1), ("4F_샘", 344, 172, 238, 396, 100, 246, 1),
    ("5F_증거보관실", 418, 246, 294, 466, 160, 300, 1), ("5F_뒷방", 180, 100, 294, 400, 86, 302, 1), ("6F_회의실", 343, 250, 346, 250, 150, 362, 1), ("6F_종", 340, 214, 346, 436, 184, 358, 1), ("6F_종방", 244, 288, 346, 150, 282, 352, 1), ("7F_방", 242, 230, 402, 440, 150, 424, 1), ("7F_금고방", 380, 262, 402, 296, 266, 408, 1), ("7F_비서실", 236, 274, 402, 272, 256, 408, 1),
    ("B1_수레마당", 70, 118, -84, 150, 50, -74, 1), ("B1_남쪽선로", 160, 331, -84, 320, 331, -78, 1), ("B2_동쪽물방", 400, 214, -144, 370, 90, -134, 1), ("B2_펌프실", 296, 192, -144, 244, 250, -134, 1), ("B2_서쪽물방", 200, 200, -144, 90, 90, -130, 1), ("B2_창고", 430, 340, -144, 220, 380, -134, 1), ("B3_욕심방", 180, 84, -204, 180, 44, -196, 1), ("B3_금맥", 292, 304, -204, 366, 240, -186, 1), ("B3_옛갱", 484, 236, -204, 486, 110, -194, 1),
    ("B4_북쪽갱", 420, 118, -264, 240, 118, -258, 1), ("B4_등잔방", 340, 86, -264, 370, 44, -256, 1), ("B4_광장", 440, 376, -264, 200, 350, -252, 1), ("B5_곳간하나", 170, 214, -324, 170, 80, -314, 1), ("B5_나누는방", 210, 306, -324, 150, 350, -318, 1), ("B6_추방", 240, 58, -444, 200, 40, -436, 1), ("하늘_남서", -380, 1000, 330, 260, 300, 60, 0), ("하늘_남동", 860, 1010, 330, 300, 380, 60, 0), ("채석장_안", 640, 820, None, 760, 700, 10, 1), ("휴식처_앞", -276, -96, None, -300, -30, 16, 1), ("서쪽_숲길", -250, 380, None, -340, 0, 20, 1), ("남문_길", -140, 940, None, 60, 560, 40, 1), ("동쪽_길", 840, 330, None, 700, 60, 60, 1), ("나루_길", 420, 880, None, 440, 560, 60, 1), ("앞마당_일터", 240, 510, None, 180, 466, 14, 1), ("북쪽_길", 520, -124, None, 100, -130, 30, 1), ("씻는_터", -330, 660, None, -300, 620, 14, 1),
    ("B6_빛", 280, 330, -444, 280, 200, -410, 1),
]


def main():
    P = B.Parts()
    P.zone = "산"
    n = carve(P, strata(), voids())
    print("산 상자 %d" % n)
    ramps(P)
    ledges(P)
    lifts(P)
    SKIN.build(P, sys.modules[__name__])
    rooms(P)
    TOWN.build(P, sys.modules[__name__])
    FLOORS.build(P, sys.modules[__name__])
    DEEPS.build(P, sys.modules[__name__])
    S, rough = ground(P)
    B.unflicker(P.rows, rounds=20)
    os.makedirs(OUT, exist_ok=True)
    e = S.m[::MB.N.F, ::MB.N.F].copy()
    H = Land.HOLE
    C = MB.C
    e[(H[0] - Land.X0) // C:(H[1] - Land.X0) // C, (H[2] - Land.Z0) // C:(H[3] - Land.Z0) // C] = True
    f = e.copy()
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        f &= np.roll(e, d, (0, 1))
    cut = [(Land.X0 + a * C, Land.X0 + b * C, Land.Z0 + c * C, Land.Z0 + d * C) for a, b, c, d, *_ in B.rects(f.T.astype(float), f.T.astype(int), f.T)]
    views = []
    for name, u, v, y, tu, tv, ty, who in VIEWS + TOWN.inside():
        g = S.at(W(u), Z(v)) if y is None else y
        views.append([name, W(u), Z(v), g if g is not None else 8, W(tu), Z(tv), ty, bool(who)])
    spots = [dict(zone="승강기", name=n, tag="TeleportSpot", at=[W(u), y + 3, Z(v)], yaw=yaw, attributes=dict(SpotName=n, Region="광산")) for n, u, v, y, yaw in
             (("남문", -140, 1050, 14, 180), ("주거 동굴", 104, 386, 8, 180), ("승강기 마당", 508, 380, 8, 180), ("정산 홀", 400, 280, 108, 180), ("채석장", 420, 755, 8, 90))]
    for name, v in (("carve", cut), ("parts", P.rows), ("kits", P.kits), ("spots", spots), ("views", views), ("models", P.models), ("doors", P.__dict__.get("doors", []))):
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as g:
            json.dump(v, g, ensure_ascii=False, separators=(",", ":"))
    k = {}
    for r in P.rows:
        k[r[0].split("/")[0]] = k.get(r[0].split("/")[0], 0) + 1
    print("부품 %d" % len(P.rows), k)
    bad = ["반짝임 %s ↔ %s %s" % (P.rows[a][1], P.rows[b][1], P.rows[a][6][:3]) for a, b, *_ in B.flicker(P.rows)]
    bad += rough + walk(P) + SKIN.check()
    lo, hi, _ = B.world_boxes(P.rows)
    rock = np.array([r[1] == "산" for r in P.rows])
    for i, r in enumerate(P.rows):                                                          # 부르는 단추가 바위에 묻히면 못 부른다
        if r[1].startswith("Call_") and (rock & (lo < hi[i]).all(1) & (hi > lo[i]).all(1)).any():
            bad.append("바위에 묻힌 단추 %s %s" % (r[0], r[1]))
    lo, hi, _ = B.world_boxes([r for r in P.rows if r[8] and r[0].startswith("바위")])
    for name, _, pts in Land.PATHS:
        bad += ["길 %s %s" % (name, v) for v in CB.walk_check(lo, hi, [(x, z, S.at(x, z)) for x, z, _ in Land.steps(pts, 4) if S.at(x, z) is not None], lambda x, z: S.at(x, z) if S.at(x, z) is not None else -99)]
    lo, hi, _ = B.world_boxes(P.rows)
    for name, (u0, u1, v0, v1), y0 in (("큰 승강기", M.CAGE, -443), ("지하 승강기", M.SHAFT2, -443)):   # 칸이 지나는 길은 비어 있어야 한다
        a, b = np.array([W(u0) - .6, y0, Z(v0) - .6]), np.array([W(u1) + .6, 6.5 if name == "큰 승강기" else 7, Z(v1) + .6])
        bad += ["승강기 길에 걸림 %s %s %s" % (name, r[0], r[1]) for i, r in enumerate(P.rows) if r[8] and "승강기/" not in r[0] and (lo[i] < b).all() and (hi[i] > a).all()]
    for b in bad if "전부" in sys.argv else bad[:40]:
        print("  !", b)
    print("문제 %d" % len(bad))
    return bad


def way(f, r, a, b):
    """방 안에서 이음 a → b: 큰 물건을 비켜 꺾는 점(물건 귀퉁이)을 거친다"""
    import heapq
    block = [(u0 - 4, u1 + 4, v0 - 4, v1 + 4) for t, (u0, u1, v0, v1) in M.FIX[f] if t != "쇠문"] + [(a - 3.4, b + 3.4, c - 3.4, d + 3.4) for a, b, c, d in FLOORS.BLOCK.get(f, ()) if a < r[1][1] and b > r[1][0] and c < r[1][3] and d > r[1][2]] + ([(u - w / 2 - 4, u + w / 2 + 4, v - d / 2 - 4, v + d / 2 + 4) for _, u, v, w, d, _ in M.BUILD] + [(a - 4, b + 4, c - 4, d + 4) for a, b, c, d in TOWN.feet()] if r[0] == "주거 동굴" else [])
    q = r[1]
    inn = lambda p: tuple(min(max(t, lo + k), hi - 4.2) for t, lo, hi, k in ((p[0], q[0], q[1], 4.2), (p[1], q[2], q[3], 9 if r[0] == "앞 선반" else 4.2)))  # noqa: E731
    door, (a, b) = (a, b), (inn(a), inn(b))
    ps = [a, b] + [(x, y) for c in block for x in (c[0] - .5, c[1] + .5) for y in (c[2] - .5, c[3] + .5) if q[0] + 4 < x < q[1] - 4 and q[2] + 4 < y < q[3] - 4]
    see = lambda s, t: not any(c[0] < s[0] + (t[0] - s[0]) * k / 40 < c[1] and c[2] < s[1] + (t[1] - s[1]) * k / 40 < c[3] for c in block for k in range(1, 40))  # noqa: E731
    todo, seen = [(0, 0, [0])], set()
    while todo:
        d, i, p = heapq.heappop(todo)
        if i == 1:
            return [door[0]] + [ps[k] for k in p] + [door[1]]
        if i in seen:
            continue
        seen.add(i)
        for j in range(len(ps)):
            if j not in seen and see(ps[i], ps[j]):
                heapq.heappush(todo, (d + math.dist(ps[i], ps[j]), j, p + [j]))
    return None


def walk(P):
    """방마다 이음과 이음 사이를 걸어 본다: 단차 · 폭 6 안에 걸리는 것 · 발밑이 빈 데"""
    rows = [r for r in P.rows if r[8] and r[0].split("/")[0] != "땅" and "/Gate_" not in r[0] and "/Cab" not in r[0]]
    lo, hi, _ = B.world_boxes(rows)
    out, seen, dist = [], 0, 0
    for (f, n), r in ROOM.items():
        ends = []
        for g, ls in M.LINKS.items():
            for a, b, at, w, k in ls:
                if (g, a) == (f, n) or (tuple(b.split(":")) if ":" in b else (g, b)) == (f, n):
                    if k != "물문":
                        ends.append(at)
        for a, b in zip(ends, ends[1:]):
            p = way(f, r, a, b)
            if p is None:
                out.append("길 없음 %s %s %s → %s" % (f, n, a, b))
                continue
            last = None
            for s, t in zip(p, p[1:]):
                L = math.dist(s, t)
                for i in range(int(L / 2) + 1):
                    u, v = s[0] + (t[0] - s[0]) * min(1, i * 2 / max(L, .1)), s[1] + (t[1] - s[1]) * min(1, i * 2 / max(L, .1))
                    c = (min(max(u, r[1][0]), r[1][1]), min(max(v, r[1][2]), r[1][3]))
                    y = M.level(r, *c)
                    x, z = W(u), Z(v)
                    on = (lo[:, 0] <= x + .8) & (hi[:, 0] >= x - .8) & (lo[:, 2] <= z + .8) & (hi[:, 2] >= z - .8) & (hi[:, 1] < y + 3) & (lo[:, 1] < y + 2)
                    h = hi[on, 1].max() if on.any() else -999
                    seen += 1
                    if h < y - 2.2:
                        out.append("발밑이 비었다 %s %s (%d, %d) %.1f" % (f, n, u, v, h - y))
                    elif last is not None and abs(h - last) > 1.6:
                        out.append("단차 %s %s (%d, %d) %.1f" % (f, n, u, v, h - last))
                    last = h
                    near = (lo[:, 0] < x + 3) & (hi[:, 0] > x - 3) & (lo[:, 2] < z + 3) & (hi[:, 2] > z - 3) & (hi[:, 1] > h + 2.6) & (lo[:, 1] < h + 6)
                    if near.any():
                        out.append("걸림 %s %s (%d, %d) %s %s" % (f, n, u, v, rows[int(np.nonzero(near)[0][0])][1], [round(float(q), 1) for q in (lo[near][0] - (U0, 0, V0)).tolist() + (hi[near][0] - (U0, 0, V0)).tolist()]))
                dist += L
    print("방 안 걷기 %d 걸음 · %d 스터드" % (seen, dist))
    return list(dict.fromkeys(out))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main() else 0)
