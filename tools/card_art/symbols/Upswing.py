# -*- coding: utf-8 -*-
"""올려치기 — 팔을 막 쳐올려 돌을 날린 투석기(무게추는 바닥까지 떨어졌다)"""
import numpy as np
from gear import A, back, px, shot, stroke
from lib import OPT, RH, RW, grid, lathe, mat, rock, spline, tube, unit
from props import STAND, basis, beam, board, cutout, rope, wood


def build():
    OPT.update(el=11, az=-15, lens=75, sep=11.5, fill=0.95, gamma=1.1, sky=0.85, amb=0.5, zj=0.02, crease=0.13)
    oak = wood("Oak", 0.56, axis=(0.1, 1, 0.3))
    oak2 = wood("Oak2", 0.36, axis=(0.2, 1, 0.3))
    iron = mat("Iron", 0.30, 0.4, 0.7, hd=True, sep=0.8)
    hemp = mat("Hemp", 0.86, 0.8, hd=True, sep=0.75, line=0.75)
    stone = mat("Stone", 0.62, 0.95, axis=(0.3, 0.4, 1), sep=0.9)
    red = mat("Cloth", 0.36, 0.7, hd=True, red=True, sep=0.8, crease=False)
    D, AX = 0.62, A(0, 0, 2.55)
    # 바닥틀과 양쪽 세모 기둥
    for s in (-1, 1):
        y = s * D
        board("Sill%d" % s, (4.6, 0.24, 0.24), oak, at=(-0.1, y, 0.14), seed=2 + s, r=0.03)
        for k, x in enumerate((-1.30, 1.30)):
            beam("Up%d%d" % (s, k), (x, y, 0.22), (0.10 * np.sign(x), y, 2.66), (0.21, 0.20), oak, seed=7 + k + s, r=0.03)
        beam("Mid%d" % s, (-0.72, y - 0.02, 1.32), (0.72, y - 0.02, 1.32), (0.17, 0.16), oak2, seed=12 + s, r=0.03)
        lathe("Hub%d" % s, [(0.001, -0.14), (0.20, -0.14), (0.22, -0.08), (0.22, 0.08), (0.16, 0.14), (0.001, 0.15)], iron, n=40, at=AX + A(0, s * (D + 0.02), 0), R=basis(A(0, s, 0), A(1, 0, 0)))
    for k, x in enumerate((-1.95, -0.6, 0.75, 1.80)):
        board("Tie%d" % k, (0.22, 2 * D + 0.5, 0.20), oak2, at=(x, 0, 0.13), seed=20 + k, r=0.03)
    tube("Axle", np.array([AX + A(0, -D - 0.1, 0), AX, AX + A(0, D + 0.1, 0)]), 0.10, iron, n=20)
    # 팔: 긴 쪽이 오른쪽 위로 솟았고, 짧은 쪽 끝에 무게추
    d = unit(A(0.80, 0, 0.60))
    tip, tail = AX + d * 3.70, AX - d * 1.62
    beam("Arm", tail - d * 0.18, tip, (0.24, 0.22), oak, seed=31, r=0.04)
    beam("ArmB", tail - d * 0.1, AX + d * 1.0, (0.36, 0.30), oak2, seed=33, r=0.04)                    # 굵게 덧댄 밑동
    for q in (-1.1, 0.35, 0.80, 1.8, 2.9):
        t = np.linspace(0, 1, 80)
        g = 2 * np.pi * 3 * t
        n = A(-d[2], 0, d[0])
        k = 1.0 if q < 1.2 else 0.74
        tube("Bd%g" % q, AX + np.outer(q - 0.07 + 0.14 * t, d) + k * (0.225 * np.outer(np.sign(np.cos(g)) * np.abs(np.cos(g)) ** 0.5, n) + 0.20 * np.outer(np.sign(np.sin(g)) * np.abs(np.sin(g)) ** 0.5, A(0, 1, 0))), 0.034, hemp, n=8)
    # 무게추 궤짝: 짧은 끝에 매달려 바닥 가까이, 돌이 가득
    c = tail + A(-0.05, 0, -0.66)
    cutout("Box", [(-0.52, 0.34), (0.52, 0.34), (0.40, -0.36), (-0.40, -0.36)], 0.40, oak2, STAND, at=c, r=0.03)
    for s in (-1, 1):
        tube("Hang%d" % s, np.array([c + A(s * 0.42, -0.42, -0.05), c + A(s * 0.22, -0.34, 0.36), tail + A(0, -0.20, 0.02)]), 0.040, iron, n=10)
        tube("Str%d" % s, np.array([c + A(s * 0.30, -0.42, -0.36), c + A(s * 0.34, -0.42, 0), c + A(s * 0.38, -0.42, 0.34)]), 0.036, iron, n=8)
    for i, (x, y, r) in enumerate(((-0.28, -0.15, 0.20), (0.02, -0.20, 0.22), (0.30, -0.12, 0.19), (-0.12, 0.14, 0.21), (0.20, 0.16, 0.2))):
        rock("W%d" % i, c + A(x, y, 0.38), r, stone, 40 + i)
    # 던지고 난 줄 바구니: 끝에서 앞으로 휘날린다
    pouch = tip + A(0.70, -0.05, 0.62)
    for i, o in enumerate((0.10, -0.06)):
        tube("Sl%d" % i, spline([tip - d * 0.05, tip + A(0.34, -0.03, 0.02 + o), tip + A(0.66, -0.05, 0.22 + o), pouch + A(0, 0, o * 0.8)], 60), 0.030, hemp, n=8)
    u, v = np.meshgrid(np.linspace(-1, 1, 50), np.linspace(-1, 1, 30))
    grid("Pouch", pouch + np.stack([0.24 + 0.26 * u, 0.16 * v, -0.02 + 0.13 * u ** 2 - 0.10 * u - 0.04 * v ** 2], -1), hemp, hd="u", solid=0.03)
    # 날아가는 돌
    ball_ = tip + A(-0.75, -0.05, 1.75)
    rock("Shot", ball_, 0.40, stone, 5, sq=(1, 1, 0.95), cuts=22)
    # 팔 가운데 맨 붉은 천
    k = AX + d * 2.35 + A(0, -0.14, 0)
    from props import strip
    for i, q in enumerate(([(0, 0, 0), (0.06, -0.06, -0.30), (-0.08, -0.02, -0.60), (0.08, -0.05, -0.95)], [(0, 0, -0.04), (0.26, -0.06, -0.22), (0.24, -0.02, -0.50), (0.42, -0.05, -0.72)])):
        strip("Rag%d" % i, [k + A(*p) for p in q], (1, 0, 0.1), 0.11, red, fork=0.10)
    f = shot()
    B = np.zeros((RH, RW))
    # 팔이 쓸고 올라온 자취(오른쪽 아래에서 위로)
    for r, a0, a1, w in ((3.75, -26, 25, 9), (3.35, -18, 26, 7), (2.95, -10, 27, 5)):
        g = np.radians(np.linspace(a0, a1, 60))
        stroke(B, px(AX + np.stack([r * np.cos(g), 0 * g, r * np.sin(g)], -1)), [1, w * 0.5, w * 0.8, w])
    e = unit(ball_ - pouch)
    n = A(-e[2], 0, e[0])
    for o, a, b, w in ((0, 0.52, 1.10, 9), (0.22, 0.48, 0.92, 7), (-0.22, 0.48, 0.92, 7)):
        stroke(B, px(np.array([ball_ + n * o - e * a, ball_ + n * o - e * (a + b) / 2, ball_ + n * o - e * b])), [w, w * 0.8, 1])
    f["black"] = B * back(f)
    return f
