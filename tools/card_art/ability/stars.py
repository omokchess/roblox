# -*- coding: utf-8 -*-
"""ability/stars.py — 조율자·펄서 능력 카드가 같이 쓰는 별·불꽃·유리 윤곽. (2026-12-23)
  game_star  조율자 무기(일곱 별)의 별 하나 — models/weapons/build_weapons.py seven_stars() 의 치수 그대로(R 0.40·r 0.17·t 0.13), k 는 통째 배율
  flat_star  장식으로 오린 납작한 별    pen_star  종이에 펜으로 그린 네 갈래 별    flame  불꽃 한 송이    glass  돌려 깎은 유리의 겉선"""
import numpy as np
from bloom import star, tongue
from gear import px, stroke
from lib import mesh, spline
from props import A, STAND, cutout


def game_star(name, at, R, m, k=1.0):
    a = np.pi / 2 + np.pi * np.arange(10) / 5
    q = np.where(np.arange(10) % 2 == 0, 0.40, 0.17)
    V = np.vstack([np.stack([q * np.cos(a), q * np.sin(a), 0 * a], -1), [(0, 0, -0.13), (0, 0, 0.13)]]) * k
    F = [(i, (i + 1) % 10, 11) for i in range(10)] + [((i + 1) % 10, i, 10) for i in range(10)]
    return mesh(name, V @ np.asarray(R, float).T + np.asarray(at, float), F, m, smooth=False)


def flat_star(name, at, r, m, R=STAND, half=0.04, n=5, inner=0.42, turn=0.0, **kw):
    return cutout(name, star(n, r, r * inner, turn), half, m, R, at, r=min(0.02, half * 0.5), vox=max(r / 45, 0.006), **kw)


def pen_star(B, at, r, w=8, n=4, inner=0.28, turn=0.0):
    """장면 자리 at 에 화면을 보는 별 윤곽(r 은 픽셀)"""
    p = star(n, r, r * inner, turn) * [1, -1] + px(at)[0]
    for i in range(len(p)):
        stroke(B, np.array([p[i], (p[i] + p[(i + 1) % len(p)]) / 2, p[(i + 1) % len(p)]]), [w, w, w])


def flame(name, at, h, w, m, core=None, bend=0.12):
    """at 에서 솟는 불꽃 하나. core 재질을 주면 속불"""
    at = np.asarray(at, float)
    p = lambda k, y: [at + A(0, y, 0), at + A(-bend * k, y, h * k * 0.35), at + A(bend * k * 0.6, y, h * k * 0.7), at + A(bend * k * 0.4, y, h * k)]
    tongue(name, p(1, 0), [w * 0.4, w, w * 0.62, 0.004], m)
    if core:
        tongue(name + "c", p(0.58, -0.12), [w * 0.2, w * 0.46, w * 0.28, 0.004], core)


def glass(O, prof, at=(0, 0, 0), w=10, shine=((-0.84, 0.25, 0.75, 9), (-0.70, 0.45, 0.70, 6), (0.86, 0.35, 0.65, 7))):
    """유리는 펜 선으로만: 단면 prof [(반지름, 높이)] 의 양쪽 겉선 + 번들거림(반지름 배수, 높이 처음·끝 몫, 굵기)"""
    q = spline([(r, 0, z) for r, z in prof], 120)
    at = np.asarray(at, float)
    for s in (-1, 1):
        stroke(O, px(q * A(s, 1, 1) + at), [w * 0.8, w, w * (1.2 if s > 0 else 0.9), w, w * 0.8])
    for m, a, b, v in shine:
        stroke(O, px(q[int(a * 119):int(b * 119)] * A(m, 1, 1) + at), [1, v, v, 1])
