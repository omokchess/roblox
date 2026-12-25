# -*- coding: utf-8 -*-
"""draw.py — stage 자세를 블렌더 없이 바로 그린다(상자 z 버퍼). sheet(그림 이름, [[(자세, 글, 보는 각)] 줄마다])"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import stage as S

SIZE = {"Torso": (2, 2, 1), "Head": (1.2, 1.2, 1.2), "RArm": (1, 2, 1), "LArm": (1, 2, 1), "RLeg": (1, 2, 1), "LLeg": (1, 2, 1)}
COL = {"Torso": (214, 208, 200), "Head": (236, 220, 190), "RArm": (206, 120, 96), "LArm": (108, 146, 206), "RLeg": (168, 104, 88), "LLeg": (92, 118, 168)}
W, LIGHT = 300, S.unit((.35, .8, .5))
_w = {}


def weapons():
    if not _w:
        _w.update(json.load(open(os.path.join(S.ROOT, "tools", "combat", "out", "weapons.json"), encoding="utf-8")))
    return _w


def parts(P, weapon=None, hide=()):
    p, R = P["Root"]
    out = [(p, R, SIZE["Torso"], COL["Torso"]), (p + R @ S.V(0, .3, -.52), R, (1.2, .4, .06), (222, 196, 110))]
    h = R @ P["Head"][1]
    c = p + R @ S.V(0, 1, 0) + h @ S.V(0, .55, 0)
    out += [(c, h, SIZE["Head"], COL["Head"]), (c + h @ S.V(0, .1, -.62), h, (.7, .25, .08), (40, 30, 30))]
    for k in ("RArm", "LArm", "RLeg", "LLeg"):
        e, r = P[k]
        if "Arm" in k:
            e, r = p + R @ e, R @ r
        out.append((e - r[:, 1], r, SIZE[k], COL[k]))
    for slot, piece in (("W", "Main"), ("O", "Off")):
        w = weapon and weapons()[weapon].get(piece)
        if not w or w["Hand"] == "Float" or slot not in P or slot in hide:
            continue
        o = S.wpw(P, 0, slot)
        r = R @ P[slot][1] @ S.rot(0, w.get("Turn", 0), 0)
        for q in w["Parts"]:
            a = q["At"]
            size = q["Size"] if q["Shape"] != "Ball" else [v * .8 for v in q["Size"]]
            out.append((o + r @ S.V(*a[:3]), r @ S.rot(*a[3:]), size, q["Color"]))
    for q in (weapon and weapons()[weapon].get("Bag") or {"Parts": []})["Parts"]:
        a = q["At"]
        out.append((p + R @ S.V(*a[:3]), R @ S.rot(*a[3:]), q["Size"], q["Color"]))
    return out


F = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
CO = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])


def draw(P, yaw=90, weapon=None, up=14, scale=34, hide=(), at=(0, 0, 0), more=(), size=W):
    """yaw 90 = 게임 전투 카메라처럼 오른쪽 옆(적은 화면 오른쪽), 0 = 정면, 180 = 뒤"""
    a, b = math.radians(yaw), math.radians(up)
    # 카메라 축: 보는 이가 캐릭터의 yaw 쪽에 서서 본다
    fwd = -np.array([math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b)])
    right = S.unit(np.cross(fwd, (0, 1, 0)))
    u = np.cross(right, fwd)
    M = np.stack([right, u, -fwd])
    img, zb = np.full((size, size, 3), (188, 194, 202), float), np.full((size, size), -1e9)
    at = np.array(at, float)
    boxes = [(S.V(0, -3.06, 0), np.eye(3), (40, .1, 40), (150, 148, 140))] + parts(P, weapon, hide) + list(more)
    for c, R, s, col in boxes:
        pts = (np.array(c) + (CO * np.array(s)) @ R.T - at) @ M.T
        sx, sy, sz = size / 2 + pts[:, 0] * scale, size * .46 - pts[:, 1] * scale, pts[:, 2]
        for f in F:
            q = np.stack([sx[f], sy[f], sz[f]], 1)
            n = np.cross(pts[f[1]] - pts[f[0]], pts[f[2]] - pts[f[0]])
            ln = np.linalg.norm(n)
            if ln < 1e-9 or abs(n[2]) / ln < 1e-3:
                continue
            nw = M.T @ (n / ln)
            nw = nw if n[2] > 0 else -nw
            sh = .55 + .45 * max(0, nw @ LIGHT)
            for t in ((0, 1, 2), (0, 2, 3)):
                A, B, C = q[t[0]], q[t[1]], q[t[2]]
                x0, x1 = max(int(min(A[0], B[0], C[0])), 0), min(int(max(A[0], B[0], C[0])) + 2, size)
                y0, y1 = max(int(min(A[1], B[1], C[1])), 0), min(int(max(A[1], B[1], C[1])) + 2, size)
                if x0 >= x1 or y0 >= y1:
                    continue
                den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
                if abs(den) < 1e-9:
                    continue
                X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
                l0 = ((B[1] - C[1]) * (X - C[0]) + (C[0] - B[0]) * (Y - C[1])) / den
                l1 = ((C[1] - A[1]) * (X - C[0]) + (A[0] - C[0]) * (Y - C[1])) / den
                l2 = 1 - l0 - l1
                z = l0 * A[2] + l1 * B[2] + l2 * C[2]
                m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (z > zb[y0:y1, x0:x1])
                zb[y0:y1, x0:x1][m] = z[m]
                img[y0:y1, x0:x1][m] = np.array(col[:3]) * sh
    return Image.fromarray(img.clip(0, 255).astype("uint8"))


FONT = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 14)


def sheet(path, rows, weapon=None, **kw):
    """rows = [[(자세, 글, 보는 각[, 선택 dict])…]…]"""
    n = max(map(len, rows))
    size = kw.get("size", W)
    A = Image.new("RGB", (n * size, len(rows) * size), (188, 194, 202))
    for j, row in enumerate(rows):
        for i, it in enumerate(row):
            o = dict(kw, **(it[3] if len(it) > 3 else {}))
            m = draw(it[0], it[2], o.pop("weapon", weapon), **o)
            ImageDraw.Draw(m).text((6, 4), it[1], fill=(20, 20, 30), font=FONT)
            A.paste(m, (i * size, j * size))
    A.save(path, quality=88)
    print("그림", path)
