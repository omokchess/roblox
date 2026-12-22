# -*- coding: utf-8 -*-
"""자세 낮추기 — 바닥에 박힌 닻과 밧줄(버틸수록 깊이 박힌다). 고리에 붉은 띠"""
import numpy as np
from carve import shard
from lib import mat, rot, spline, tube
from props import A, STAND, board, cutout, hoop, look, rope, strip, unit, wood


def build():
    look(el=14, side=0.70, fill=0.93)
    iron = mat("Iron", 0.40, 0.45, 0.6, axis=(0.2, 0.1, 1), sep=0.95)
    oak = wood("Stock", 0.60, axis=(0.1, 1, 0.3), sep=0.95)
    hemp = mat("Hemp", 0.82, 0.8, hd=True, sep=0.75, line=0.8)
    red = mat("Rag", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False)
    dirt = mat("Dirt", 0.55, 0.95, axis=(0.3, 0.4, 1), sep=0.85)
    T = rot((0, 0, 1), -14) @ rot((0, 1, 0), 17)                 # 오른쪽으로 기울어 한 귀가 바닥에 박혔다
    O = A(-0.10, 0, 0.42)
    put = lambda *p: T @ A(*p) + O
    up = STAND @ rot((0, 0, 1), 90)
    # 자루(위가 조금 가늘다), 초승달 팔, 삽날 둘
    cutout("Shank", [(-0.15, 0.1), (0.15, 0.1), (0.115, 3.35), (0.06, 3.46), (-0.06, 3.46), (-0.115, 3.35)], 0.12, iron, T @ STAND, at=O, r=0.05)
    g = np.radians(np.linspace(202, 338, 60))
    outer = np.stack([1.55 * np.cos(g), 1.30 + 1.50 * np.sin(g)], -1)
    inner = np.stack([1.50 * np.cos(g), 1.42 + 1.26 * np.sin(g)], -1)[::-1]
    crown = np.vstack([outer[:30], [(0, -0.34)], outer[30:], inner])
    cutout("Arms", crown, 0.13, iron, T @ STAND, at=O, r=0.05, vox=0.014)
    for s in (-1, 1):
        tip = A(s * 1.43, 0, 0.93)
        t = unit(A(s * 0.35, 0, 0.94))                            # 팔 끝이 뻗는 쪽
        n = unit(A(-s * 0.94, 0, 0.35))                           # 안쪽을 보는 면
        R = T @ np.stack([np.cross(t, n), t, n], 1)
        cutout("Fluke%d" % s, [(0, 0.62), (0.20, 0.26), (0.40, -0.08), (0.36, -0.22), (0.14, -0.30), (-0.14, -0.30), (-0.36, -0.22), (-0.40, -0.08), (-0.20, 0.26)], 0.055, iron, R, at=put(*(tip + n * 0.10)), r=0.03)
    # 나무 가로대(앞뒤로 비스듬히), 쇠테
    R = T @ rot((0, 0, 1), 28)
    board("Stock", (2.5, 0.25, 0.25), oak, R=R, at=put(0, 0, 2.86), seed=5, r=0.06)
    for x in (-0.42, 0.42):
        h = 0.155
        sq = np.array([(x, a, b) for a, b in ((-h, -h), (0, -h), (h, -h), (h, 0), (h, h), (0, h), (-h, h), (-h, 0))]) @ R.T + put(0, 0, 2.86)
        tube("Ring%g" % x, sq, 0.045, iron, closed=True, n=8)
    hoop("Eye", put(0, 0, 3.66), T @ rot((1, 0, 0), 90) @ np.eye(3), 0.27, 0.060, iron)
    # 밧줄: 고리에서 내려와 뒤로 돌아 앞바닥에 한 사리
    a = put(0, 0, 3.90)
    path = spline([a + A(-0.05, 0.12, -0.10), a + A(0.12, -0.14, 0.08), a + A(0.45, -0.12, -0.35), a + A(0.62, 0.0, -1.2), a + A(0.75, 0.10, -2.3), A(1.55, 0.0, 0.40), A(1.70, -0.50, 0.12), A(1.10, -1.05, 0.12), A(0.30, -1.10, 0.12),
                   A(0.10, -0.75, 0.14), A(0.75, -0.62, 0.20), A(1.35, -0.95, 0.24), A(1.05, -1.40, 0.12), A(0.20, -1.55, 0.12), A(-0.60, -1.35, 0.12)], 400)
    rope("Rope", path, 0.095, hemp)
    c = put(0.0, -0.17, 2.52)
    t = np.linspace(0, 4 * np.pi, 90)
    tube("RagW", np.stack([0.17 * np.cos(t), 0.17 * np.sin(t), 0.09 * (t / t[-1] - 0.5)], -1) @ T.T + put(0, 0, 2.52), 0.05, red, n=8)
    for i, q in enumerate(([(0, 0, 0), (-0.16, -0.08, -0.22), (-0.08, -0.06, -0.52), (-0.24, -0.06, -0.80)], [(0, 0, 0), (0.14, -0.08, -0.20), (0.22, -0.06, -0.46), (0.14, -0.06, -0.66)])):
        strip("Rag%d" % i, [c + A(*v) for v in q], (1, 0, 0.2), 0.09, red, fork=0.10)
    # 박힌 자리에서 밀려난 흙덩이(손 자리)
    for i, (x, y, r) in enumerate(((-0.45, -0.40, 0.17), (-0.15, -0.52, 0.12), (0.20, -0.46, 0.15), (-0.80, -0.22, 0.13), (0.48, -0.30, 0.12), (-0.62, -0.72, 0.09), (-1.10, -0.40, 0.08))):
        shard("D%d" % i, (x, y, r * 0.45), r, dirt, 40 + i)
