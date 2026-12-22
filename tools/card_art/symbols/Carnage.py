# -*- coding: utf-8 -*-
"""종막 - 참살(진짜) — 막이 내린 무대 한가운데 꽂힌 버스터 소드(온 길이, 게임 비율), 양옆으로 막을 묶는 붉은 끈과 술"""
import numpy as np
from buster import buster
from gear import A
from lib import OPT, grid, mat, noise3, rot, spline, sstep, tube, unit
from props import board, rope, shaft, wood


def build():
    OPT.update(el=7, az=0, lens=100, sep=11.5, fill=0.97, gamma=1.3, sky=0.8, amb=0.5, zj=0.03, crease=0.2, ground=False)
    cur = mat("Curtain", 0.96, 0.9, axis=(1, 0, 0.0), hd=True, sep=1.2, crease=False)
    val = mat("Valance", 0.50, 0.9, hd=True, sep=0.95, crease=False)
    fr = mat("Fringe", 0.88, 0.8, hd=True, sep=0.7, line=0.8)
    red = mat("Cord", 0.36, 0.7, hd=True, red=True, sep=0.75)
    oak = wood("Stage", 0.52, axis=(0.1, 1, 0.3), sep=1.0)
    lip = wood("Lip", 0.34, axis=(0.1, 0.2, 1), sep=0.9)
    W, H = 4.75, 6.35
    # 막 두 폭: 가운데서 만나 닫혔다. 주름은 폭마다 손으로 준 간격
    folds = np.array([0.0, 0.42, 0.95, 1.38, 1.98, 2.42, 2.95, 3.52, 3.98, 4.42, W])
    for s in (-1, 1):
        x, t = np.meshgrid(np.linspace(0, W, 700), np.linspace(0, 1, 120))
        k = np.interp(x, folds, np.arange(len(folds)))
        dep = 0.30 * np.abs(np.sin(np.pi * k)) ** 0.7 * (0.75 + 0.25 * t)
        y = 0.75 - dep + 0.05 * noise3(np.stack([x * 1.2, t * 2, 0 * x + s], -1), 1, 3)
        z = H - t * (H - 0.10) + 0.03 * np.cos(2 * np.pi * k) * t
        P = np.stack([s * (x + 0.02), y, z], -1)
        grid("Cur%d" % s, P, cur, hd="v", solid=0.02)
        grid("Hem%d" % s, P[-8:] + A(0, -0.03, 0), fr, hd="v", solid=0.03)
        # 막 옆을 거는 붉은 끈과 술
        c = A(s * 3.55, 0.28, 3.0)
        q = spline([c + A(s * 1.10, 0.10, 0.75), c + A(s * 0.55, -0.12, 0.22), c + A(0, -0.16, 0.0), c + A(-s * 0.55, -0.10, 0.18), c + A(-s * 0.98, 0.18, 0.62)], 160)
        rope("Rp%d" % s, q, 0.085, red)
        for j, (dx, L) in enumerate(((-0.10, 0.55), (0.16, 0.85))):
            e = c + A(dx, -0.24, -0.02)
            tube("Tc%d%d" % (s, j), spline([e, e + A(0.03, -0.04, -L * 0.5), e + A(0, 0, -L)], 30), 0.040, red, n=8)
            shaft("Ts%d%d" % (s, j), [(0.05, 0.05), (0.12, 0.0), (0.09, -0.08), (0.12, -0.15), (0.17, -0.62), (0.001, -0.64)], red, at=e + A(0, 0, -L), n=40, smooth=0)
    # 위 드림천: 늘어진 활 셋과 술 장식
    for i, (x0, x1) in enumerate(((-W, -1.62), (-1.62, 1.62), (1.62, W))):
        u, t = np.meshgrid(np.linspace(0, 1, 260), np.linspace(0, 1, 110))
        sag = np.sin(np.pi * u)
        z = H + 0.12 - t * (0.42 + 0.62 * sag)
        y = 0.20 - 0.10 * np.abs(np.sin(np.pi * (t * 4.2 * (0.35 + 0.65 * sag)))) * sag - 0.03
        P = np.stack([x0 + (x1 - x0) * u, y, z], -1)
        grid("Val%d" % i, P, val, hd="u", solid=0.02)
        q = P[-1] + A(0, -0.03, 0)
        tube("Trim%d" % i, q, 0.050, fr, n=10)
        n = int((x1 - x0) / 0.125)
        for j in range(1, n):
            p = np.array([np.interp(j / n, np.linspace(0, 1, 260), q[:, k]) for k in range(3)])
            tube("Fg%d_%d" % (i, j), np.array([p, p + A(0, -0.01, -0.12), p + A(0.01, -0.01, -0.25)]), [0.040, 0.045, 0.030], fr, n=6)
    # 무대: 앞으로 오는 널 여덟, 앞턱
    for i in range(9):
        board("Fl%d" % i, (3.0, 1.03, 0.16), oak, R=np.array([(0, -1.0, 0), (1.0, 0, 0), (0, 0, 1.0)]), at=(-4.24 + 1.06 * i, -0.70, -0.08), seed=60 + i, r=0.02)
    board("Lip", (9.6, 0.36, 0.20), lip, R=np.array([(1.0, 0, 0), (0, 0, -1.0), (0, 1.0, 0)]), at=(0, -2.18, -0.20), seed=80, r=0.03)
    # 칼: 한가운데 조금 기울어 꽂혔다. 날이 조금 앞으로 보인다
    d = unit(A(-0.13, 0.04, -1))
    edge = A(-0.98, -0.12, 0.12)
    tip = A(-0.42, -0.85, -0.42)
    buster(d, edge, tip - d * 5.30, tone=0.30, metal=0.3)
