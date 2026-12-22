# -*- coding: utf-8 -*-
"""방전 — 은박 두른 라이덴 병의 꼭지 구슬에서 곁의 방전 받침 구슬로 튀는 불꽃, 불꽃은 갈라져 옆으로 퍼진다"""
import numpy as np
from gear import back, px, rays, shot, stroke
from lib import OPT, RH, RW, ball, fbm3, grid, mat, spline, tube
from props import A, brass, shaft, wood

KNOB, BALL = A(-0.35, 0, 2.78), A(0.55, 0, 3.05)


def build():
    OPT.update(el=8, az=-10, lens=75, sep=11.5, fill=0.95, gamma=1.1, sky=0.9, amb=0.45, zj=0.02, violet=True, crease=0.12,
               frame=[(-0.95, -0.6, 0), (1.45, -0.4, 0), (-0.95, 0.6, 0), (1.45, 0.4, 0), (-0.95, 0, 3.55), (1.45, 0, 3.55)])
    glass = mat("Glass", 0.92, 0.12, 0.0, axis=(0, 0, 1), sep=1.05)
    foil = mat("Foil", 0.62, 0.35, 0.9, axis=(0.15, 0.1, 1), sep=0.9)
    cork = wood("Cork", 0.45, axis=(0, 0.3, 1))
    rod = brass("Rod", 0.62)
    stand = wood("Stand", 0.40, axis=(0, 0.3, 1))
    jx = A(-0.35, 0, 0)
    # 병: 둥근 어깨, 짧은 목, 아래 2/3 은박(윗단이 들쭉날쭉 주름진다)
    shaft("Jar", [(0.001, 0.0), (0.50, 0.0), (0.56, 0.04), (0.58, 0.3), (0.58, 1.30), (0.55, 1.52), (0.46, 1.66), (0.40, 1.72), (0.41, 1.78), (0.37, 1.80)], glass,
          at=jx, n=96, smooth=160)
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    e = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    hz = 1.02 + 0.05 * fbm3(e * 3, 1, 4, 3) + 0.02 * np.sin(a * 23)
    t = np.linspace(0, 1, 40)[:, None]
    P = np.stack([0.592 * np.cos(a) * (1 + 0.006 * np.sin(a * 41) * t), 0.592 * np.sin(a) * (1 + 0.006 * np.sin(a * 41) * t), 0.03 + (hz - 0.03) * t], -1)
    grid("Foil", P + jx, foil, cu=True, hd="v")
    grid("FoilB", np.stack([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + 0.005], -1) for r in np.linspace(0.595, 0.40, 4)]) + jx, foil, cu=True)
    shaft("Cork", [(0.001, 1.92), (0.36, 1.92), (0.40, 1.88), (0.40, 1.74), (0.37, 1.70), (0.001, 1.70)], cork, at=jx, smooth=0)
    tube("Rod", [jx + A(0, 0, 1.9), jx + A(0, 0, 2.3), KNOB - A(0, 0, 0.1)], 0.032, rod, n=12)
    ball("Knob", KNOB, 0.15, rod, 28)
    # 방전 받침: 돌린 나무 받침과 기둥, 놋쇠 팔이 굽어 병 쪽으로 구슬을 내민다
    sx = A(1.05, 0.05, 0)
    shaft("Base", [(0.001, 0.0), (0.36, 0.0), (0.38, 0.05), (0.33, 0.10), (0.20, 0.14), (0.12, 0.20), (0.001, 0.20)], stand, at=sx, smooth=60)
    shaft("Post", [(0.001, 0.18), (0.10, 0.18), (0.075, 0.35), (0.065, 1.2), (0.08, 1.55), (0.06, 1.62), (0.001, 1.62)], stand, at=sx, smooth=80)
    shaft("Cap", [(0.001, 1.58), (0.09, 1.58), (0.10, 1.66), (0.07, 1.72), (0.001, 1.74)], rod, at=sx, smooth=30)
    arm = spline([sx + A(0, 0, 1.70), sx + A(0, 0, 2.25), sx + A(-0.12, 0, 2.70), BALL + A(0.28, 0, 0.12), BALL + A(0.08, 0, 0.01)], 60)
    tube("Arm", arm, 0.034, rod, n=12)
    ball("Ball", BALL, 0.11, rod, 24)
    f = shot()

    # 불꽃: 꼭지에서 구슬로 꺾이며 건너가는 한 줄기, 도중에 갈라져 위아래로 퍼지는 가지들
    Vi, B = np.zeros((RH, RW)), np.zeros((RH, RW))
    rng = np.random.default_rng(7)
    a0, a1 = px(KNOB + A(0.13, 0, 0.06))[0], px(BALL + A(-0.10, 0, -0.03))[0]
    d = a1 - a0
    nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    pts = [a0 + d * u + nrm * (0 if u in (0, 1) else rng.uniform(-1, 1) * 40) for u in np.linspace(0, 1, 8)]
    stroke(Vi, np.array(pts), [16, 24, 21, 24, 21, 24, 21, 14])
    for i, (side, n) in enumerate(((1, 4), (-1, 4), (1, 3))):
        p = pts[2 + i * 2]
        q = [p]
        ang = np.arctan2(d[1], d[0]) + side * rng.uniform(0.7, 1.0)
        for k in range(n):
            ang += rng.uniform(-0.6, 0.6)
            q.append(q[-1] + np.array([np.cos(ang), np.sin(ang)]) * rng.uniform(40, 62))
        stroke(Vi, np.array(q), np.linspace(15, 3, len(q)))
    rays(B, a0, [(ang, 0, 40) for ang in (60, 110, 160, 210, 260, 300)], 52, 7)
    rays(B, a1, [(ang, 0, 36) for ang in (-60, -10, 40, 90, 300)], 44, 7)
    keep = back(f)
    f["black"] = np.maximum(Vi, B) * keep
    f["accent"] = Vi * keep
    return f
