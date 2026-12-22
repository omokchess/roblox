# -*- coding: utf-8 -*-
"""집중 호흡 — 바람을 내뿜는 풀무(널 둘, 주름진 가죽, 놋쇠 주둥이)"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, ball, grid, lathe, mat, rot, spline
from props import A, basis, brass, cutout, hoop, look, unit, wood

# 배 모양 널(국소 x = 주둥이(0) → 손잡이)
PEAR = spline([(0.0, 0.16, 0), (0.45, 0.30, 0), (1.0, 0.66, 0), (1.6, 0.88, 0), (2.15, 0.82, 0), (2.55, 0.50, 0), (2.72, 0.17, 0), (3.10, 0.13, 0), (3.62, 0.15, 0), (3.78, 0.0, 0),
               (3.62, -0.15, 0), (3.10, -0.13, 0), (2.72, -0.17, 0), (2.55, -0.50, 0), (2.15, -0.82, 0), (1.6, -0.88, 0), (1.0, -0.66, 0), (0.45, -0.30, 0), (0.0, -0.16, 0)], 150, closed=True)[:, :2]


def build():
    look(el=20, az=0, side=0.62, fill=0.86, ground=False)
    top = wood("Top", 0.60, axis=(0.1, 1, 0.3))
    low = wood("Low", 0.34, axis=(0.1, 1, 0.3))
    lea = mat("Leather", 0.40, 0.7, hd=True, sep=0.85)
    br = brass("Nozzle", 0.70, axis=(1, 0, 0.3), sep=0.8)
    nail = brass("Nail", 0.85, sep=0.7)
    red = mat("Red", 0.34, 0.7, hd=True, red=True, sep=0.8)
    tilt = rot((0, 0, 1), 138) @ rot((1, 0, 0), -50)               # 주둥이가 오른쪽 아래, 손잡이가 왼쪽 위로
    base = rot((0, 1, 0), 16)
    Ru, Rl = base @ tilt @ rot((0, 1, 0), -13), base @ tilt @ rot((0, 1, 0), 13)
    cutout("Upper", PEAR, 0.055, top, Ru, at=Ru @ A(0, 0, 0.10), r=0.03)
    cutout("Lower", PEAR, 0.055, low, Rl, at=Rl @ A(0, 0, -0.10), r=0.03)
    # 가죽: 두 널 사이, 안으로 접힌 주름 셋
    p = PEAR[(PEAR[:, 0] < 2.62)]
    k0 = np.argmin(p[:, 0] + (p[:, 1] < 0) * 9)
    p = spline(np.column_stack([np.roll(p, -k0, 0), np.zeros(len(p))]), 200)[:, :2]
    cx = A(1.45, 0)
    rows = []
    for t in np.linspace(0, 1, 60):
        s = 0.955 - 0.13 * np.abs(np.sin(np.pi * 3 * t)) * 1.0
        q = cx + (p - cx) * s
        a = np.column_stack([q, np.full(len(q), 0.05)]) @ Ru.T
        b = np.column_stack([q, np.full(len(q), -0.05)]) @ Rl.T
        rows.append(a * (1 - t) + b * t)
    grid("Skin", np.array(rows), lea, hd="u", solid=0.01)
    for i in range(0, 200, 13):
        ball("Nail%d" % i, Ru @ A(*(cx + (p[i] - cx) * 0.90), 0.165), 0.042, nail, n=10)
    # 널 가운데 돋을새김 고리, 손잡이 붉은 감개
    R0 = base @ tilt
    hoop("Ring", Ru @ A(1.55, 0, 0.165), Ru, 0.36, 0.045, top)
    lathe("Stud", [(0.13, 0), (0.12, 0.05), (0.001, 0.09)], nail, n=30, at=Ru @ A(1.55, 0, 0.15), R=Ru)
    from lib import tube
    for nm, R, z in (("U", Ru, 0.10), ("L", Rl, -0.10)):
        t = np.linspace(0, 1, 160)
        a = 2 * np.pi * 5 * t
        tube("Wrap" + nm, np.stack([2.98 + 0.42 * t, 0.165 * np.cos(a), z + 0.085 * np.sin(a)], -1) @ R.T, 0.042, red, n=8)
    # 주둥이
    d = R0 @ A(-1, 0, 0)
    lathe("Nozzle", [(0.22, -0.18), (0.24, -0.02), (0.20, 0.04), (0.15, 0.10), (0.12, 0.40), (0.085, 0.78), (0.115, 0.82), (0.115, 0.88), (0.06, 0.88), (0.05, 0.80)], br, n=48, R=basis(d, A(0, 0, 1)))
    f = shot()
    B = np.zeros((RH, RW))
    o, e = px(d * 0.95)[0], px(d * 1.9)[0]
    u = unit(e - o)
    n = A(-u[1], u[0])
    for y0, y1, a, b, w in ((0, 0, 14, 210, 9), (-10, -46, 20, 168, 7), (10, 46, 20, 168, 7), (-16, -88, 40, 120, 5), (16, 88, 40, 120, 5)):
        s = np.linspace(0, 1, 30)
        stroke(B, o + np.outer(a + (b - a) * s, u) + np.outer(y0 + (y1 - y0) * s + 6 * np.sin(s * 9), n), [2, w, w * 0.7, 1])
    f["black"] = B * back(f)
    return f
