# -*- coding: utf-8 -*-
"""칼끝 — 던진 고리를 칼끝으로 받아 낸 레이피어(온 길이, 게임 비율). 옛 '고리 꿰기' 놀이, 고리에 붉은 리본"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, mat
from props import A, basis, brass, hoop, look, strip, toward, true_rapier, unit


def build():
    look(el=6, lens=100, ground=False, side=0.70, fill=0.90)
    d = unit(A(0.78, 0, 0.62))
    true_rapier(toward(d, A(-0.62, -0.35, 0.78)), grip_red=False)
    ring = brass("Ring", 0.72, axis=(0.2, 0.1, 1), sep=0.75)
    red = mat("Ribbon", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False, line=0.85)
    # 고리: 칼끝에서 조금 안쪽에 걸려 기울어 매달렸다(안쪽 윗자락이 날에 닿는다)
    r = 0.46
    n = unit(A(0.62, -0.62, 0.30))
    c = d * 4.02 + A(0, 0, -r + 0.05)
    Rr = basis(n, A(0, 0, 1))
    hoop("Ring", c + (d * 4.02 - (c + Rr @ A(r - 0.05, 0, 0))) , Rr, r, 0.075, ring)
    low = c + Rr @ A(-r, 0, 0)
    strip("RA", [low, low + A(-0.10, -0.12, -0.30), low + A(0.06, -0.10, -0.66), low + A(-0.12, -0.10, -1.05), low + A(0.0, -0.10, -1.35)], (1, 0, 0.1), 0.095, red, fork=0.12)
    strip("RB", [low, low + A(0.16, -0.16, -0.22), low + A(0.36, -0.12, -0.50), low + A(0.30, -0.12, -0.86), low + A(0.48, -0.12, -1.10)], (1, 0, 0.3), 0.095, red, fork=0.12)
    f = shot()
    B = np.zeros((RH, RW))
    q = px(c)[0]
    R0 = np.linalg.norm(px(c + A(0, 0, r))[0] - q)
    for a0, a1, k in ((-28, 24, 1.45), (-20, 16, 1.75)):                     # 방금 걸려 흔들리는 표
        a = np.radians(np.linspace(a0, a1, 24))
        stroke(B, q + R0 * k * np.stack([np.cos(a), -np.sin(a)], -1), [1, 7, 1])
    f["black"] = B * back(f)
    return f
