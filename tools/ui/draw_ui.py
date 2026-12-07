# -*- coding: utf-8 -*-
"""draw_ui.py — 전투 UI 그림(검은 목판을 파낸 흰 선 + 붉은 잉크 하나). 2026-12-04 총괄.

기준(사용자 "AI 슬롭 티 나지 않도록 … 사람이 그린 것처럼"): 상자 속 상자·옆 색 막대·모서리 꺾쇠·알약 꼬리표·장식용 빛 금지.
한 생각(De profundis = 깊은 곳에서 → 목판화), 잉크 셋(검정 #15110F · 흰 #EBE2CD · 붉은 #D8392C), 붉은색은 위험·지금에만.

돌리기: python tools/ui/draw_ui.py [이름…] → tools/ui/out/<이름>.png
올리기: 스튜디오 애셋 관리자에서 PNG 를 올리고 번호를 src/client/UiSkin.luau 에 적는다(CreateAssetAsync 는 아직 막혀 있다 — 2026-12-04 확인)
그림을 바꿔 끼울 때는 UiSkin.luau 의 번호만 바꾸면 된다.
"""
import math
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INK, BONE, RED = "#15110f", "#ebe2cd", "#d8392c"
R = random.Random(7)


def line(x1, y1, x2, y2, w=1.0, c=BONE):
    """손으로 판 선: 양끝이 가늘고 가운데가 굵다"""
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    t = 0.35 + R.random() * 0.3
    mx, my = x1 + dx * t, y1 + dy * t
    return f'<path d="M{x1:.1f},{y1:.1f} L{mx + nx:.1f},{my + ny:.1f} L{x2:.1f},{y2:.1f} L{mx - nx:.1f},{my - ny:.1f}Z" fill="{c}"/>'


def circle(cx, cy, r, w, sq=1.0, rot=0.0):
    n, pts = max(24, int(r)), []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        rr = r + R.uniform(-0.35, 0.35)
        x, y = rr * math.cos(a), rr * math.sin(a) * sq
        pts.append(f"{cx + x * math.cos(rot) - y * math.sin(rot):.1f},{cy + x * math.sin(rot) + y * math.cos(rot):.1f}")
    return f'<polyline points="{" ".join(pts)}" fill="none" stroke="{BONE}" stroke-width="{w}"/>'


def star(cx, cy, r):
    p = []
    for k in range(16):
        a = math.pi * k / 8 - math.pi / 2
        rr = r if k % 2 == 0 else r * 0.26
        rr = r * 0.6 if k % 4 == 2 else rr
        p.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(p)}" fill="{BONE}"/>'


def plate_callisto():
    """별지도 원판 — 눈금 고리 · 북두칠성(붉은 실) · 둘레로 갈수록 촘촘한 밤하늘"""
    s, C = [f'<circle cx="210" cy="210" r="205" fill="{INK}"/>'], 210
    for rr, w in ((204, 3.2), (196, 1), (180, 1), (176, 2.2), (118, 0.8), (62, 0.8)):
        s.append(circle(C, C, rr, w))
    for k in range(144):
        a = math.radians(k * 2.5)
        r0 = 180 if k % 12 == 0 else 188
        s.append(line(C + r0 * math.cos(a), C + r0 * math.sin(a), C + 196 * math.cos(a), C + 196 * math.sin(a), 2.4 if k % 12 == 0 else 1.1))
    for k in range(12):
        a = math.radians(k * 30 + 15)
        s.append(line(C + 14 * math.cos(a), C + 14 * math.sin(a), C + 175 * math.cos(a), C + 175 * math.sin(a), 0.9))
    dip = [(92, 262), (136, 232), (178, 226), (222, 218), (238, 262), (306, 258), (308, 200)]
    y = 36
    while y < 386:
        half = math.sqrt(max(0, 174 ** 2 - (y - C) ** 2))
        x = C - half
        while x < C + half:
            x2 = min(x + R.uniform(10, 34), C + half)
            mx = (x + x2) / 2
            edge = math.hypot(mx - C, y - C) / 174
            if min(math.hypot(mx - px, (y - py) * 1.2) for px, py in dip) > 36 and R.random() < 0.25 + 0.75 * edge:
                s.append(line(x, y, x2, y + R.uniform(-0.6, 0.6), 1.1 + 2.0 * edge))
            x = x2 + R.uniform(2, 5)
        y += 5.2
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)):
        s.append(f'<line x1="{dip[a][0]}" y1="{dip[a][1]}" x2="{dip[b][0]}" y2="{dip[b][1]}" stroke="{RED}" stroke-width="3.4"/>')
    for k, (x, y) in enumerate(dip):
        s.append(f'<circle cx="{x}" cy="{y}" r="{9 if k != 3 else 7}" fill="{INK}"/>' + star(x, y, 17 if k != 3 else 12))
    return s, 420, 420


def dodeca(cx, cy, size, ax, ay, az, s, step, red_face=None):
    """정십이면체 판화: 보이는 면마다 나란한 선, 빛 받는 면일수록 굵게"""
    p = (1 + 5 ** 0.5) / 2
    V = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for a in (-1 / p, 1 / p):
        for b in (-p, p):
            V += [(0, a, b), (a, b, 0), (b, 0, a)]

    def rot(v):
        x, y, z = v
        y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
        x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
        return x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az), z

    W = [rot(v) for v in V]
    faces = []
    for a in (-1, 1):                                  # 면 법선 = 정이십면체 꼭짓점 (0, ±1, ±p) 돌림
        for b in (-p, p):
            for n in ((a, 0, b), (0, b, a), (b, a, 0)):
                n = rot(n)
                d = sorted(range(20), key=lambda i: -sum(W[i][k] * n[k] for k in range(3)))[:5]
                faces.append((n, d))
    light = (-0.55, -0.65, 0.53)
    vis = []
    for n, ids in faces:
        L = math.sqrt(sum(c * c for c in n))
        if n[2] / L > 0.02:
            mx, my = sum(W[i][0] for i in ids) / 5, sum(W[i][1] for i in ids) / 5
            ids = sorted(ids, key=lambda i: math.atan2(W[i][1] - my, W[i][0] - mx))
            vis.append((sum(n[k] * light[k] for k in range(3)) / L, [(cx + W[i][0] * size, cy + W[i][1] * size) for i in ids], n))
    if red_face is not None:
        red_face = max(range(len(vis)), key=lambda i: vis[i][2][2])          # 이쪽을 가장 바로 보는 면
    for k, (lum, poly, n) in enumerate(vis):
        s.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in poly)}" fill="{INK}"/>')
        ang = math.atan2(n[1], n[0]) + 0.5
        ux, uy, vx, vy = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
        ts = [x * vx + y * vy for x, y in poly]
        t = min(ts) + step * 0.6
        bright = max(0.0, lum)
        while t < max(ts):
            hit = []
            for i in range(5):
                (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 5]
                a, b = x1 * vx + y1 * vy - t, x2 * vx + y2 * vy - t
                if a * b < 0:
                    f = a / (a - b)
                    hit.append((x1 + (x2 - x1) * f, y1 + (y2 - y1) * f))
            if len(hit) == 2 and (bright > 0.12 or R.random() < 0.45):
                (x1, y1), (x2, y2) = hit
                s.append(line(x1 + (x2 - x1) * 0.03, y1 + (y2 - y1) * 0.03, x2 - (x2 - x1) * 0.03, y2 - (y2 - y1) * 0.03,
                              0.8 + bright * step * 0.95, RED if red_face == k else BONE))
            t += step
        for i in range(5):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 5]
            s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{BONE}" stroke-width="{2.6 if size > 40 else 1.8}" stroke-linecap="round"/>')


def plate_debug():
    """정십이면체 코어 + 위성 셋. 판이 가로로 어긋나게 찍혔다(버그)"""
    s = []
    for r, sq, rot, w in ((196, 0.34, -0.32, 2.0), (190, 0.32, -0.32, 0.8)):
        s.append(circle(210, 210, r, w, sq, rot))
    back, front = [], []
    for k, (a, z) in enumerate(((0.95, 36), (2.75, 30), (5.75, 26))):
        x, y = 193 * math.cos(a), 193 * 0.33 * math.sin(a)
        cx, cy = 210 + x * math.cos(-0.32) - y * math.sin(-0.32), 210 + x * math.sin(-0.32) + y * math.cos(-0.32)
        dodeca(cx, cy, z * 0.62, 0.4 + k, 0.7 * k, 0.2, back if math.sin(a) < 0 else front, 4.4)
    core = []
    dodeca(210, 210, 60, 0.42, 0.5, 0.12, core, 6.6, red_face=0)
    body = "".join(s + back + core + front)
    # 어긋난 띠: 같은 그림을 가로로 잘라 옆으로 민다
    out = []
    cuts = ((0, 158, 0), (158, 11, 15), (169, 74, 0), (243, 7, -13), (250, 13, 9), (263, 157, 0))          # (위, 높이, 밀림) 손으로 정함
    for i, (y, h, dx) in enumerate(cuts):
        out.append(f'<clipPath id="c{i}"><rect x="-40" y="{y}" width="500" height="{h}"/></clipPath><g clip-path="url(#c{i})"><g transform="translate({dx},0)">{body}</g></g>')
    return out, 420, 420


def facet(s, poly, lum, ang, step=6.0, c=BONE, ow=2.6):
    """판화 면 하나: 검게 메우고 ang 방향 나란한 선(밝을수록 굵게), 크림 테두리. 오목한 면도 된다(교점 짝짓기)"""
    s.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in poly)}" fill="{INK}"/>')
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    ts = [x * vx + y * vy for x, y in poly]
    t, n = min(ts) + step * 0.6, len(poly)
    while t < max(ts):
        hit = []
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            a, b = x1 * vx + y1 * vy - t, x2 * vx + y2 * vy - t
            if a * b < 0:
                f = a / (a - b)
                hit.append((x1 + (x2 - x1) * f, y1 + (y2 - y1) * f))
        hit.sort(key=lambda p: p[0] * ux + p[1] * uy)
        for j in range(0, len(hit) - 1, 2):
            (x1, y1), (x2, y2) = hit[j], hit[j + 1]
            if lum > 0.12 or R.random() < 0.45:
                s.append(line(x1 + (x2 - x1) * 0.05, y1 + (y2 - y1) * 0.05, x2 - (x2 - x1) * 0.05, y2 - (y2 - y1) * 0.05, 0.8 + lum * step * 0.95, c))
        t += step
    s.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in poly)}" fill="none" stroke="{BONE}" stroke-width="{ow}" stroke-linejoin="round"/>')


def portrait_duelist_attack():
    """결투사(공격) — 디버그 판과 같은 판화: 면마다 빗금, 빛은 칼끝(오른쪽)에서. 붉은 면 = 망토 안감 하나, 눈은 붉은 별.
    몸 전체를 6° 앞으로 기울여 찌르는 자세. 띠가 가로로 어긋나게 찍혔다(디버그 판과 같은 버그)"""
    W_, H_ = 512, 320
    bg, s = [], []
    for x0, y0, L, w in ((0, 64, 96, 1.4), (6, 92, 70, 2.2), (0, 150, 30, 1.2), (0, 296, 120, 2.4), (14, 278, 60, 1.1), (300, 300, 140, 1.6), (296, 34, 120, 1.3), (380, 58, 70, 2.0), (420, 214, 92, 1.4)):
        bg.append(line(x0, y0, x0 + L, y0 + R.uniform(-1, 1), w))                                 # 뒤로 흘러가는 바람 자국
    # 망토: 겉 두 면(접힌 자리) + 붉은 안감
    facet(s, [(172, 168), (140, 170), (92, 184), (110, 226), (154, 206)], 0.45, -0.3, 6.4)
    facet(s, [(92, 184), (44, 210), (8, 248), (60, 236), (110, 226)], 0.18, -0.62, 6.4)
    facet(s, [(8, 248), (30, 266), (72, 252), (108, 272), (146, 306), (162, 244), (154, 206), (110, 226), (60, 236)], 0.75, -0.55, 6.4, RED)
    # 뒤로 넘긴 긴 머리(어깨까지)
    facet(s, [(170, 98), (182, 132), (184, 168), (164, 176), (150, 146), (154, 108)], 0.22, 1.35, 4.6)
    # 몸통: 앞(빛) · 옆(그늘) · 허리 아래
    facet(s, [(214, 166), (238, 172), (254, 208), (242, 262), (210, 266), (214, 212)], 0.85, 1.32, 6.2)
    facet(s, [(166, 170), (214, 166), (214, 212), (210, 266), (172, 272), (152, 212)], 0.22, 0.95, 6.2)
    facet(s, [(172, 272), (242, 262), (252, 340), (156, 340)], 0.35, 1.2, 6.2)
    for y in (184, 200, 216, 232, 248):                                                          # 앞섶 단추
        s.append(line(216, y, 226, y - 1, 2.6))
    s.append(line(168, 280, 248, 258, 3.0))                                                      # 칼띠
    # 칼 든 팔: 위팔 · 아래팔, 위는 빛 아래는 그늘(결은 팔 따라 — 찌르는 빠르기)
    facet(s, [(226, 170), (290, 156), (291, 166), (232, 186)], 0.95, -0.22, 5.2)
    facet(s, [(232, 186), (291, 166), (293, 178), (238, 200)], 0.35, -0.22, 5.2)
    facet(s, [(290, 156), (332, 145), (335, 154), (291, 166)], 1.0, -0.25, 4.6)
    facet(s, [(291, 166), (335, 154), (337, 162), (293, 178)], 0.4, -0.25, 4.6)
    for x in (250, 262, 274):                                                                    # 트인 소매
        s.append(line(x, 166 - (x - 250) * 0.2, x + 4, 190 - (x - 250) * 0.25, 2.2))
    # 칼: 날을 감는 충격 고리 둘(칼끝 쪽이 크다) → 날 → 날밑 컵 · 너클 보우 · 퀼론
    bx, by, tx, ty = 352, 146, 466, 96
    a = math.atan2(ty - by, tx - bx)
    for t, r in ((0.5, 15), (0.8, 26)):
        cx, cy = bx + (tx - bx) * t, by + (ty - by) * t
        s.append(circle(cx, cy, r, 2.0, 0.3, a + math.pi / 2))
        s.append(circle(cx, cy, r - 4, 0.8, 0.3, a + math.pi / 2))
    nx, ny = -math.sin(a), math.cos(a)
    s.append(f'<polygon points="{bx + nx * 6:.1f},{by + ny * 6:.1f} {tx:.1f},{ty:.1f} {bx - nx * 6:.1f},{by - ny * 6:.1f}" fill="{INK}"/>')
    s.append(f'<polygon points="{bx + nx * 3.4:.1f},{by + ny * 3.4:.1f} {tx:.1f},{ty:.1f} {bx - nx * 3.4:.1f},{by - ny * 3.4:.1f}" fill="{BONE}"/>')
    s.append(line(bx + 4, by - 1.5, tx - 26, ty + 9, 1.1, INK))                                   # 날 가운데 골
    s.append(line(342, 128, 346, 176, 4.2))
    s.append(f'<circle cx="343" cy="151" r="14" fill="{INK}"/>')
    for rr, w in ((14, 2.8), (9, 1.4), (4.5, 1.2)):
        s.append(circle(343, 151, rr, w, 1.0))
    s.append(f'<path d="M334,162 Q344,178 360,152" fill="none" stroke="{BONE}" stroke-width="2.6" stroke-linecap="round"/>')
    # 칼끝 빛: 검은 구멍 + 별 + 터지는 금
    for k in range(9):
        b = 2 * math.pi * k / 9 + 0.2
        L = (26, 44, 30, 52, 24, 40, 34, 48, 28)[k]
        s.append(line(tx + 12 * math.cos(b), ty + 12 * math.sin(b), tx + L * math.cos(b), ty + L * math.sin(b), 2.2 if k % 2 else 1.4))
    s.append(f'<circle cx="{tx}" cy="{ty}" r="9" fill="{INK}"/>' + star(tx, ty, 30))
    # 주름 깃(러프): 옆에서 본 접시 — 뒤 반쪽 먼저, 앞 반쪽 나중, 쐐기 밝음 번갈아
    q = []
    for k in range(17):
        t = 2 * math.pi * k / 16
        ro = 1.0 if k % 2 == 0 else 0.82
        q.append(((200 + 20 * math.cos(t), 165 + 6 * math.sin(t)), (200 + 47 * ro * math.cos(t), 165 + 17 * ro * math.sin(t))))
    order = sorted(range(16), key=lambda k: math.sin(2 * math.pi * (k + 0.5) / 16))
    for k in order:
        (i0, o0), (i1, o1) = q[k], q[k + 1]
        facet(s, [i0, o0, o1, i1], 1.0 if k % 2 else 0.05, math.atan2(o0[1] - i0[1], o0[0] - i0[0]), 3.4, ow=2.0)
    # 깃털: 모자 앞에서 뒤로 휘어 눕는다(먼저 그려 모자가 밑동을 덮는다)
    sp = [((1 - t) ** 2 * 214 + 2 * (1 - t) * t * 150 + t * t * 48, (1 - t) ** 2 * 56 + 2 * (1 - t) * t * 0 + t * t * 58) for t in (k / 20 for k in range(21))]
    up_, dn_ = [], []
    for k, (x, y) in enumerate(sp):
        x2, y2 = sp[min(k + 1, 20)]
        x1, y1 = sp[max(k - 1, 0)]
        d = math.hypot(x2 - x1, y2 - y1) or 1
        ex, ey = -(y2 - y1) / d, (x2 - x1) / d
        wd = 12 * math.sin(math.pi * min(1, k / 20 * 1.1)) ** 0.7
        up_.append((x + ex * wd, y + ey * wd))
        dn_.append((x - ex * wd * 0.7, y - ey * wd * 0.7))
    facet(s, up_ + dn_[::-1], 0.5, -0.9, 4.8, ow=2.0)
    for k in range(2, 20, 2):
        (x, y), (px, py) = sp[k], up_[min(k + 2, 20)]
        s.append(line(x, y, px, py, 1.6))
    s.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in sp)}" fill="none" stroke="{BONE}" stroke-width="2.2"/>')
    # 머리: 옆얼굴(오른쪽을 본다) — 뺨 그늘 · 앞면 빛(이마·눈두덩·매부리코·입·턱) · 뾰족 수염 · 콧수염
    facet(s, [(176, 94), (200, 90), (206, 120), (204, 146), (214, 151), (200, 158), (180, 150), (170, 122)], 0.26, 1.05, 5.4)
    facet(s, [(200, 90), (212, 95), (217, 104), (212, 109), (218, 112), (234, 127), (221, 130), (223, 136), (218, 139), (221, 143), (214, 151), (204, 146), (206, 120)],
          0.9, 1.25, 4.8)
    facet(s, [(208, 147), (221, 144), (228, 166)], 0.9, 1.4, 3.6, ow=1.8)
    s.append(line(219, 133, 242, 124, 3.2))                                                      # 콧수염
    s.append(line(180, 104, 176, 142, 1.4))                                                      # 귀 뒤 머리선
    # 모자: 챙(뒤로 들림) · 몸 뒤 · 몸 앞 · 띠
    facet(s, [(118, 102), (150, 88), (200, 80), (248, 74), (266, 79), (250, 88), (200, 93), (150, 101), (122, 110)], 0.6, -0.16, 4.8)
    facet(s, [(160, 89), (166, 56), (186, 42), (196, 43), (198, 85)], 0.28, 1.0, 5.2)
    facet(s, [(196, 43), (214, 45), (226, 60), (224, 82), (198, 85)], 0.9, 1.35, 5.2)
    s.append(line(162, 80, 224, 74, 4.0))
    # 눈: 눈두덩 아래 붉은 별
    s.append('<circle cx="212" cy="112" r="5" fill="' + INK + '"/>' + star(212, 112, 12).replace(BONE, RED))
    body = "".join(bg) + f'<g transform="rotate(6 205 300)">{"".join(s)}</g>'
    out = [f'<rect width="{W_}" height="{H_}" fill="{INK}"/>']
    cuts = ((0, 98, 0), (98, 8, 14), (106, 62, 0), (168, 6, -11), (174, 11, 8), (185, 135, 0))          # (위, 높이, 밀림) 손으로 정함
    for i, (y, h, dx) in enumerate(cuts):
        out.append(f'<clipPath id="d{i}"><rect x="-40" y="{y}" width="600" height="{h}"/></clipPath><g clip-path="url(#d{i})"><g transform="translate({dx},0)">{body}</g></g>')
    return out, W_, H_


def brush():
    up, dn, w, h = [], [], 160, 18
    for k in range(41):
        t = k / 40
        th = h * (0.25 + 0.75 * math.sin(math.pi * min(1, t * 1.25 + 0.06)) ** 0.6) / 2.9 if t < 0.82 else h * (1 - t) * 1.2
        yy = h / 2 + math.sin(t * 5) * 1.0
        up.append(f"{2 + t * (w - 4):.1f},{yy - th + R.uniform(-.6, .6):.1f}")
        dn.append(f"{2 + t * (w - 4):.1f},{yy + th + R.uniform(-.6, .6):.1f}")
    return [f'<polygon points="{" ".join(up + dn[::-1])}" fill="#fff"/>'], w, h          # 흰색으로 뽑아 게임에서 물들인다


def planks(x, y, w, h, rows, nails, shape=None):
    """나무 간판: 같은 두께 널을 가지런히 잇고 양 끝에 못을 줄 맞춰 박는다. nails = 못 자리 x 들. shape = 바깥 모양(없으면 네모)"""
    out, ph = [], h / rows
    for r in range(rows):
        y0 = y + r * ph
        tone = ("#2b2018", "#33271d", "#261c15", "#2f231a")[(r * 3 + 1) % 4]
        out.append(f'<rect x="{x}" y="{y0:.1f}" width="{w}" height="{ph + 0.5:.1f}" fill="{tone}"/>')
        for k in range(max(5, int(ph / 5))):                               # 나뭇결: 길고 얇은 파낸 선
            yy = y0 + 4 + (ph - 8) * (k + R.uniform(0.1, 0.9)) / max(5, int(ph / 5))
            xx = x + R.uniform(-0.1, 0.5) * w
            out.append(line(xx, yy, xx + R.uniform(0.35, 0.8) * w, yy + R.uniform(-1.2, 1.2), R.uniform(1.3, 3.8), R.choice(("#150f0b", "#150f0b", "#150f0b", "#46362a"))))
        if rows > 2 and r % 3 == 1:                                         # 옹이
            kx, ky = x + R.uniform(0.2, 0.8) * w, y0 + ph * R.uniform(0.4, 0.6)
            for q in range(3):
                out.append(f'<ellipse cx="{kx:.1f}" cy="{ky:.1f}" rx="{5 + q * 5.5}" ry="{2.4 + q * 2.5}" fill="none" stroke="#150f0b" stroke-width="{2.6 - q * 0.5}"/>')
        if r:                                                              # 널 사이 틈
            out.append(f'<rect x="{x}" y="{y0 - 1.5:.1f}" width="{w}" height="3" fill="#0b0806"/><rect x="{x}" y="{y0 + 1.5:.1f}" width="{w}" height="1.1" fill="#463628"/>')
        for nx in nails:
            for ny in ((y0 + ph * 0.28, y0 + ph * 0.72) if ph > 44 else (y0 + ph / 2,)):
                out.append(f'<circle cx="{nx}" cy="{ny:.1f}" r="3.6" fill="#0b0806"/><path d="M{nx - 2.4},{ny - 0.6:.1f} A2.6,2.6 0 0 1 {nx + 1.8},{ny - 1.7:.1f}" fill="none" stroke="#b9ad97" stroke-width="1.3"/>')
    clip = shape or f"M{x},{y} h{w} v{h} h{-w}z"
    return [f'<clipPath id="pk"><path d="{clip}"/></clipPath><g clip-path="url(#pk)">{"".join(out)}</g><path d="{clip}" fill="none" stroke="#0b0806" stroke-width="5"/><path d="{clip}" fill="none" stroke="#4a392b" stroke-width="1.4"/>']


def sign_page():
    return planks(3, 3, 774, 894, 12, (21, 759)), 780, 900


def sign_wood():
    """크기가 변하는 판의 바탕: 사방으로 이어 붙는 무늬(512×208, 널 4장). 늘리지 않으니 어떤 크기에서도 안 깨진다"""
    w, ph, out = 512, 52, []
    for r in range(4):
        y0 = r * ph
        out.append(f'<rect x="-512" y="{y0}" width="1536" height="{ph}" fill="{("#2c2119", "#31261c", "#291e17", "#2f241b")[r]}"/>')
        grain = []
        for k in range(11):                                                 # 나뭇결: 가늘고 긴 선(글자가 위에 놓이므로 옅게)
            yy, xx = y0 + 6 + (ph - 12) * (k + R.uniform(0.1, 0.9)) / 11, R.uniform(0, w)
            grain.append(line(xx, yy, xx + R.uniform(0.3, 0.8) * w, yy + R.uniform(-0.8, 0.8), R.uniform(0.9, 2.0), R.choice(("#1d1510", "#1d1510", "#1d1510", "#3e3024"))))
        g = "".join(grain)
        out += [g, f'<g transform="translate(-{w},0)">{g}</g>']
        out.append(f'<rect x="-512" y="{y0}" width="1536" height="1.5" fill="#463628"/><rect x="-512" y="{y0 + ph - 2}" width="1536" height="2" fill="#0f0a07"/>')
    return out, w, 208


def sign_rim():
    """판 테두리 + 네 모서리 못(가운데는 비어 있다, 9칸 늘리기)"""
    out = ['<rect x="1.5" y="1.5" width="93" height="93" fill="none" stroke="#0b0806" stroke-width="3"/><rect x="4" y="4" width="88" height="88" fill="none" stroke="#54412f" stroke-width="1.4"/>']
    for nx in (13, 83):
        for ny in (13, 83):
            out.append(f'<circle cx="{nx}" cy="{ny}" r="3.6" fill="#0b0806"/><path d="M{nx - 2.4},{ny - 0.6} A2.6,2.6 0 0 1 {nx + 1.8},{ny - 1.7}" fill="none" stroke="#b9ad97" stroke-width="1.3"/>')
    return out, 96, 96


def sign_arrow():
    d = "M3,3 H134 L157,24 L134,45 H3Z"
    return planks(3, 3, 154, 42, 1, (13, 133), d), 160, 48


def word(text, size):
    w = int(size * len(text) * 1.0 + 24)
    return [f'<text x="8" y="{size * 0.98:.0f}" font-family="Noto Serif KR" font-weight="900" font-size="{size}" letter-spacing="{-size * 0.055:.1f}" fill="{BONE}">{text}</text>'], w, int(size * 1.3)


def seal(text, w, h, size):
    """붉은 도장: 거칠게 찍힌 붉은 판에서 글자와 안쪽 테두리를 파냈다. 잉크가 덜 묻은 자리가 드문드문 있다"""
    def rough(m, j, step=13):
        p = [(x, m + R.uniform(0, j)) for x in range(m + 3, w - m - 3, step)] + [(w - m - R.uniform(0, j), y) for y in range(m + 3, h - m - 3, step)]
        return p + [(x, h - m - R.uniform(0, j)) for x in range(w - m - 3, m + 3, -step)] + [(m + R.uniform(0, j), y) for y in range(h - m - 3, m + 3, -step)]

    def pts(p):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)

    s = [f'<polygon points="{pts(rough(2, 2.4))}" fill="{RED}"/>', f'<polygon points="{pts(rough(8, 1.2, 17))}" fill="none" stroke="{INK}" stroke-width="1.8"/>']
    for x0, side in ((16, 1), (w - 16, -1)):                                  # 양옆에 파낸 빗금
        for k in range(6):
            s.append(line(x0 + side * k * 5.2, 15 + k * 1.2, x0 + side * k * 5.2, h - 15 - k * 1.2, 2.6 - k * 0.3, INK))
    s.append(f'<text x="{w / 2}" y="{h / 2 + size * 0.355:.0f}" text-anchor="middle" font-family="Noto Serif KR" font-weight="900" font-size="{size}" letter-spacing="1" fill="{BONE}">{text}</text>')
    for _ in range(46):                                                       # 덜 찍힌 자리
        x, y = R.uniform(6, w - 6), R.choice((R.uniform(3, 12), R.uniform(h - 12, h - 3), R.uniform(6, h - 6)))
        s.append(line(x, y, x + R.uniform(3, 11), y + R.uniform(-0.6, 0.6), R.uniform(0.7, 1.7), INK))
    return s, w, h


ITEMS = {  # 이름: (그림, 배율, 거칠기)
    "SignPage": (sign_page(), 1.13, 0),
    "SignWood": (sign_wood(), 2, 0),
    "SignArrow": (sign_arrow(), 3, 0),
    "SignRim": (sign_rim(), 3, 0),
    "BossPlate_Callisto": (plate_callisto(), 2, 2),
    "BossPlate_Debug": (plate_debug(), 2, 1.6),
    "BossTitle_Callisto": (word("칼리스토", 72), 2, 2),
    "BossTitle_Debug": (word("디버그", 72), 2, 2),
    "Brush": (brush(), 2, 0),
    "TurnStart": (seal("턴 시작", 240, 72, 38), 3, 1.1),
    "Portrait_Duelist_Attack": (portrait_duelist_attack(), 2, 1.6),          # 디버그 판 그림체 시험(2026-12-07)
}


def shoot(name, svg, w, h, k, rough):
    html = f"""<!doctype html><meta charset="utf-8"><style>*{{margin:0}}body{{width:{w}px;height:{h}px;overflow:hidden;background:transparent}}</style>
<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs><filter id="rough" color-interpolation-filters="sRGB" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence baseFrequency=".045" numOctaves="3" seed="3"/><feDisplacementMap in="SourceGraphic" scale="{rough}"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".012 .5" numOctaves="3" seed="5"/><feColorMatrix values="0 0 0 0 .8 0 0 0 0 .74 0 0 0 0 .6 0 0 0 .9 -.3"/></filter></defs>
<g {'filter="url(#rough)"' if rough else ''}>{''.join(svg)}</g></svg>"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = os.path.join(tmp, "a.html")
        open(src, "w", encoding="utf-8").write(html)
        png = os.path.join(OUT, name + ".png")
        # 창이 너무 작으면 크롬이 키우므로 넉넉히 찍고 자른다
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={k}", "--default-background-color=00000000",
                        "--window-size=820,940", "--user-data-dir=" + os.path.join(tmp, "p"), "--screenshot=" + png, "file:///" + src.replace("\\", "/")],
                       capture_output=True, timeout=90, check=True)
    im = Image.open(png).convert("RGBA").crop((0, 0, int(w * k), int(h * k)))
    if name.startswith("BossTitle"):
        im = im.crop(im.getbbox())
    assert max(im.size) <= 1024, (name, im.size)
    im.save(png)
    return list(im.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, ((svg, w, h), k, rough) in ITEMS.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        print(name, shoot(name, svg, w, h, k, rough))


if __name__ == "__main__":
    main()
