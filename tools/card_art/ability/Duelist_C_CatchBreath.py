# -*- coding: utf-8 -*-
"""숨 고르기 — 마개를 뽑아 놓은 둥근 나무 수통과 어깨끈"""
import numpy as np
from lib import grid, lathe, mat, rot, spline, tube
from props import A, basis, brass, look, shaft, strip, unit, wood


def build():
    look(el=15, az=0, side=0.70, fill=0.92)
    oak = wood("Oak", 0.60, axis=(0.05, 0.4, 1), sep=1.0)
    side = wood("Side", 0.40, axis=(0, 1, 0.0), sep=0.9)
    iron = mat("Hoop", 0.30, 0.35, 0.8, hd=True, sep=0.75)
    lea = mat("Strap", 0.42, 0.7, hd=True, sep=0.85, crease=False)
    cork = wood("Cork", 0.72, axis=(0, 0, 1), sep=0.8)
    red = mat("Cord", 0.36, 0.7, hd=True, red=True, sep=0.75)
    ink = mat("In", 0.02, 1.0, crease=False)
    C, r, w = A(0, 0, 1.30), 1.28, 0.42
    F = basis(A(0.42, -0.90, 0.05), A(1, 0.4, 0))                       # 납작한 앞면이 보는 쪽
    n = F[:, 2]
    # 통: 앞뒤 판은 조금 들어간 널, 옆은 배가 부르다
    lathe("Side", [(r - 0.10, -w), (r, -w), (r + 0.03, -w * 0.5), (r + 0.04, 0), (r + 0.03, w * 0.5), (r, w), (r - 0.10, w), (r - 0.10, w - 0.07)], side, n=180, at=C, R=F)
    x, t = np.meshgrid(np.linspace(-1, 1, 260), np.linspace(-1, 1, 260))
    X, Y = x * np.sqrt(1 - t ** 2 / 2) * (r - 0.09), t * np.sqrt(1 - x ** 2 / 2) * (r - 0.09)
    q = X / 0.42
    groove = np.exp(-((q - np.round(q)) / 0.05) ** 2)
    grid("Front", np.stack([X, Y, w - 0.07 - 0.035 * groove], -1) @ F.T + C, oak)
    for z in (-w * 0.72, w * 0.72):
        lathe("H%g" % z, [(r + 0.015, z - 0.085), (r + 0.055, z - 0.08), (r + 0.055, z + 0.08), (r + 0.015, z + 0.085)], iron, n=180, at=C, R=F)
    # 주둥이와 빈 입
    top = C + A(0, 0, r)
    shaft("Neck", [(0.30, -0.06), (0.30, 0.06), (0.22, 0.12), (0.20, 0.30), (0.25, 0.36), (0.25, 0.44), (0.16, 0.45), (0.13, 0.40)], brass("Neck", 0.7, sep=0.75), at=top, smooth=0)
    lathe("Mouth", [(0.14, 0.42), (0.001, 0.415)], ink, n=30, at=top)
    # 뽑아 놓은 마개: 붉은 끈으로 목에 묶여 앞 바닥에 누웠다
    p = A(1.42, -0.95, 0.17)
    d = unit(A(0.80, 0.35, 0.10))
    lathe("Cork", [(0.001, -0.24), (0.12, -0.24), (0.15, 0.04), (0.17, 0.05), (0.20, 0.07), (0.20, 0.20), (0.16, 0.24), (0.001, 0.25)], cork, n=48, at=p, R=basis(d, A(0, 0, 1)))
    a = np.linspace(0, 2 * np.pi, 40)
    tube("Loop", top + np.stack([0.225 * np.cos(a), 0.225 * np.sin(a), 0 * a + 0.22], -1), 0.036, red, n=8)
    tube("Cord", spline([top + A(0.21, -0.10, 0.22), top + A(0.52, -0.42, 0.10), top + A(0.95, -0.62, -0.45), A(1.42, -0.80, 1.10), A(1.72, -0.85, 0.42), A(1.80, -0.90, 0.10), p + d * 0.25], 120), 0.034, red, n=8)
    # 어깨끈: 왼쪽 옆에서 나와 바닥에 한 번 굽이친다
    b = C + F @ A(-r - 0.02, 0.25, 0)
    strip("Strap", [C + F @ A(-0.55, r * 0.93, 0), C + F @ A(-1.0, r * 0.98, 0) , b + A(-0.32, -0.05, 0.25), b + A(-0.46, -0.20, -0.50), b + A(-0.40, -0.45, -1.10), A(-1.55, -0.95, 0.10), A(-1.00, -1.25, 0.09), A(-0.35, -1.05, 0.09), A(-0.10, -1.35, 0.10)],
          [n, n, n, n, (n + A(0, 0, 0.6)), A(0.2, -0.6, 0.5), A(0.2, -1, 0.15), A(0.3, -1, 0.1)], 0.12, lea, n=240)
