# -*- coding: utf-8 -*-
"""철야 기도 — 붉은 방석을 얹은 기도대. 책상 위의 초가 밤새 켜져 있다"""
import numpy as np
from gear import black
from lib import lathe, mat, rot, tube
from props import A, STAND, beam, board, look, red, wood, cutout
from bloom import star
from stars import flame


def build():
    look(el=17, az=-34, side=0.64, fill=0.95)
    oak = wood("Oak", 0.50, axis=(0.2, 0.3, 1))
    dk = wood("Dark", 0.28, axis=(0.2, 0.3, 1))
    wax = mat("Wax", 0.96, 0.8, sep=0.95)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.0)
    w = 1.05
    board("Base", (2.4, 2.3, 0.16), dk, at=(0, -0.25, 0.08), seed=1)
    board("Step", (2.1, 0.95, 0.36), oak, at=(0, -0.85, 0.34), seed=2)
    board("Cush", (2.0, 0.92, 0.30), red("Cush", hd=False, axis=(1, 0.1, 0)), at=(0, -0.85, 0.66), r=0.14, grain=0)
    # 앞판: 별을 뚫었다
    cutout("Panel", [(-w, 0.1), (w, 0.1), (w, 2.45), (-w, 2.45)], 0.06, oak, STAND, at=(0, 0.42, 0), holes=[star(5, 0.50, 0.21) + (0, 1.62)], vox=0.018)
    board("Bk", (1.2, 1.2, 0.02), black("Ink"), STAND, at=(0, 0.58, 1.6), grain=0)
    for s in (-1, 1):
        beam("Pt%d" % s, A(s * w, 0.42, 0.1), A(s * w, 0.42, 2.55), (0.18, 0.20), dk)
        beam("Pr%d" % s, A(s * w, 0.42, 1.25), A(s * w, -0.60, 0.45), (0.14, 0.14), dk, face=(s, 0, 0))
    M = rot((1, 0, 0), 20)
    board("Desk", (2.5, 1.05, 0.13), dk, M, at=(0, 0.22, 2.62), seed=5)
    board("Lip", (2.5, 0.10, 0.20), oak, M, at=A(0, 0.22, 2.62) + M @ A(0, -0.50, 0.10), seed=6)
    board("Shelf", (2.5, 0.42, 0.13), dk, at=(0, 0.90, 2.80), seed=7)
    at = A(0.72, 0.88, 2.86)
    lathe("Dish", [(0.001, 0), (0.26, 0.0), (0.30, 0.08), (0.24, 0.06), (0.001, 0.06)], oak, n=50, at=at)
    lathe("Wax", [(0.15, 0.05), (0.15, 0.62), (0.11, 0.66), (0.001, 0.64)], wax, n=40, at=at)
    flame("Fl", at + A(0, 0, 0.68), 0.58, 0.13, fl, None, 0.04)
