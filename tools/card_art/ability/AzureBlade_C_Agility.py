# -*- coding: utf-8 -*-
"""민첩성 — 산을 타는 이들이 신는 외굽 나막신 한 켤레(굽이 하나라 멈추면 넘어진다). 한 짝은 막 뛰어오른다"""
import numpy as np
from lib import mat, rot, spline, tube
from props import A, board, cutout, look, marks, oval, pen, red, wood


def geta(nm, R, at, oak, dark, rd):
    P = lambda *q: np.asarray(at) + R @ A(*q)
    k = [(-1.15, -0.30), (-0.6, -0.40), (0.5, -0.46), (1.12, -0.40), (1.22, -0.2), (1.22, 0.2), (1.12, 0.40), (0.5, 0.46), (-0.6, 0.40), (-1.15, 0.30), (-1.22, 0.15), (-1.22, -0.15)]
    cutout(nm + "Top", k, 0.10, oak, R, P(0, 0, 0.95), r=0.05, vox=0.014)
    X = R @ np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1)               # 굽: 옆에서 본 사다리꼴을 폭으로 민다
    cutout(nm + "Tooth", [(-0.30, 0), (0.30, 0), (0.17, 0.90), (-0.17, 0.90)], 0.40, dark, X, P(0, 0, 0), r=0.03, vox=0.016)
    t = P(0.72, 0, 1.02)
    for s in (-1, 1):                             # 붉은 끈: 발가락 자리에서 양옆 뒤로
        tube("%sSt%d" % (nm, s), spline([t, P(0.55, s * 0.08, 1.26), P(0.15, s * 0.30, 1.36), P(-0.30, s * 0.36, 1.03)], 40), np.interp(np.linspace(0, 1, 40), [0, 0.5, 1], [0.05, 0.085, 0.055]), rd, n=12)


def build():
    look(el=20, az=-6, side=0.72, fill=0.90)
    oak = wood("Top", 0.72, axis=(0.2, 1, 0.2))
    dark = wood("Tooth", 0.36, axis=(0.3, 0.2, 1))
    rd = red()
    geta("A", rot((0, 0, 1), 14), A(-0.75, -0.55, 0), oak, dark, rd)
    geta("B", rot((0, 0, 1), 10) @ rot((0, 1, 0), -27) @ rot((1, 0, 0), 8), A(1.10, 0.9, 1.45), oak, dark, rd)

    def draw(B):
        for q, w in (([(0.55, 0.45), (0.72, 0.95), (0.95, 1.30)], 9), ([(0.95, 0.40), (1.08, 0.80), (1.26, 1.10)], 8), ([(1.35, 0.42), (1.42, 0.75), (1.54, 1.0)], 7)):
            pen(B, [(x, 0.5, z) for x, z in q], (1, w, 1))
    return marks(draw)
