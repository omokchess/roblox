# -*- coding: utf-8 -*-
"""칼자루 감기 — 붉은 가죽끈을 감다 만 레이피어(온 길이, 게임 비율), 풀려 나간 끈과 남은 끈 뭉치"""
import numpy as np
from lib import grid, mat, tube
from props import A, coil, look, strip, toward, true_rapier, unit


def build():
    look(el=52, lens=75, side=0.74, fill=0.90)
    g = np.radians(50)
    d = unit(A(np.cos(g), np.sin(g), 0.02))
    n = A(-d[1], d[0], 0)
    at = A(0, 0, 0.30)
    R = toward(d, n + A(0, 0, 0.10))
    true_rapier(R, at, grip_red=False)
    lea = mat("Lea", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False, line=0.9)
    # 자루 위쪽 절반까지 감긴 끈
    q = coil(R, at, 0.105, 0.34, -0.02, 4.0, 240)
    tube("Wind", q, 0.050, lea, n=10, flat=0.55)
    # 풀려 나간 끈: 자루에서 오른쪽 아래로 굽이쳐 뭉치로
    roll = A(2.05, -0.30, 0.0)
    end = q[-1]
    strip("Loose", [end, end + A(0.15, -0.20, 0.10), A(0.62, -0.62, 0.10), A(1.10, -0.38, 0.12), A(1.50, -0.66, 0.10), roll + A(0.0, -0.37, 0.11)], (0, 0, 1), 0.075, lea, n=220)
    # 뭉치: 감아 놓은 소용돌이 띠
    t = np.linspace(0, 1, 420)
    a = 2 * np.pi * 2.9 * t - np.pi / 2
    r = 0.36 - 0.25 * t
    c = roll + np.stack([r * np.cos(a), r * np.sin(a), 0 * a], -1)
    h = np.linspace(0, 0.22, 9)[:, None, None]
    grid("Roll", (c[None] + h * A(0, 0, 1)), lea, hd="u", solid=0.035)
