# -*- coding: utf-8 -*-
"""실 잣는 밤 — 다리 셋 물레(살 여덟의 큰 바퀴), 장대에 뭉친 양털에서 북으로 이어지는 붉은 실 한 가닥
'시작할 때 하나 더' 류의 카드: 그 자원(실)이 만들어지는 도구를 그린다."""
import numpy as np
from carve import box, sdf, smax
from lib import OPT, ball, fbm3, mat, spline, tube
from props import A, brass, hoop, rot, shaft, toward, unit, wood

C, RW_ = A(0.62, 0, 2.02), 1.18            # 바퀴 가운데·반지름
SP = A(-1.02, 0, 1.92)                      # 북(실패) 가운데


def bar(name, a, b, prof, m, x=(1, 0, 0)):
    """두 점 사이를 잇는 돌려 깎은 막대. prof = (반지름, 길이 몫 0~1)"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = np.linalg.norm(b - a)
    d = (b - a) / n
    shaft(name, [(0.001, 0)] + [(r, t * n) for r, t in prof] + [(0.001, n)], m, at=a, R=toward(d, x if abs(d[0]) < 0.9 else (0, 1, 0)), n=32, smooth=90)


def build():
    OPT.update(el=10, az=-24, lens=75, sep=11.5, fill=0.95, gamma=1.15, sky=0.9, amb=0.5, zj=0.02, crease=0.14)
    rim = wood("Rim", 0.62, axis=(0, 1, 0), sep=0.9)
    oak = wood("Oak", 0.66, axis=(0.1, 0.2, 1), sep=0.95)
    plank = wood("Plank", 0.42, axis=(0.2, 1, 0.1), sep=0.9)
    dark = wood("Dark", 0.22, axis=(0, 1, 0.2), sep=0.85)
    wool = mat("Wool", 0.92, 0.95, axis=(0.2, 0.3, 1), sep=1.0, crease=False)
    band = mat("Band", 0.3, 0.8, axis=(0, 0, 1), hatch=False, line=0.45)
    red = mat("Red", 0.42, 0.7, axis=(0, 1, 0), red=True, sep=0.8, line=0.9)

    # 바퀴: 두툼한 테(납작한 고리), 돌려 깎은 살 여덟, 굵은 바퀴통
    Rw = toward(A(0, 1, 0), A(1, 0, 0))
    hoop("Rim", C, Rw, RW_, 0.115, rim, n=140, flat=1.15)
    for k in range(8):
        a = np.radians(22.5 + 45 * k)
        d = A(np.cos(a), 0, np.sin(a))
        bar("Spoke%d" % k, C + d * 0.12, C + d * (RW_ - 0.08), [(0.045, 0.02), (0.045, 0.2), (0.082, 0.42), (0.05, 0.55), (0.066, 0.64), (0.04, 0.78), (0.04, 0.98)], oak, x=(0, 1, 0))
    shaft("Hub", [(0.001, -0.22), (0.10, -0.22), (0.19, -0.13), (0.20, 0.13), (0.10, 0.22), (0.001, 0.22)], dark, at=C, R=Rw, smooth=50)
    tube("Axle", [C - A(0, 0.42, 0), C + A(0, 0.42, 0)], 0.05, dark, n=14)

    # 비스듬한 긴 판과 다리 셋
    sl = rot((0, 1, 0), 9)
    bc = A(-0.15, 0, 0.80)
    sdf("Bench", lambda P: box(P, A(1.42, 0.25, 0.075), 0.03) + 0.006 * fbm3(P * A(0.6, 4, 4), 4, 2, 2), A(-1.5, -0.32, -0.12), A(1.5, 0.32, 0.12), 0.014, plank, R=sl, at=bc)
    leg = [(0.05, 0.0), (0.05, 0.12), (0.09, 0.30), (0.055, 0.42), (0.085, 0.58), (0.055, 0.72), (0.06, 1.0)]
    for k, (foot, top) in enumerate((((-1.62, -0.05, 0), (-1.18, 0, 0.93)), ((0.95, -0.62, 0), (0.80, -0.12, 0.62)), ((1.25, 0.60, 0), (0.95, 0.12, 0.60)))):
        bar("Leg%d" % k, foot, top, leg, oak)
    # 바퀴 기둥 둘(굴대를 받는다)
    for k, y in enumerate((-0.34, 0.34)):
        bar("Post%d" % k, (0.62, y * 0.6, 0.72), (0.62, y, 2.20), [(0.06, 0), (0.06, 0.1), (0.09, 0.3), (0.05, 0.4), (0.06, 0.8), (0.085, 0.90), (0.05, 0.98)], oak)
    # 북 받침 기둥 둘과 실패(붉은 실이 감김)
    for k, y in enumerate((-0.30, 0.30)):
        bar("Maid%d" % k, SP + A(0, y, -0.92), SP + A(0, y, 0.22), [(0.055, 0), (0.05, 0.2), (0.08, 0.45), (0.045, 0.6), (0.06, 0.82), (0.075, 0.92), (0.03, 0.99)], oak)
    tube("Spin", [SP - A(0, 0.42, 0), SP + A(0, 0.36, 0)], 0.03, dark, n=12)
    for y in (-0.19, 0.17):
        shaft("Fl%d" % (y > 0), [(0.001, -0.02), (0.23, -0.02), (0.23, 0.02), (0.001, 0.02)], dark, at=SP + A(0, y, 0), R=Rw, smooth=0)
    t = np.linspace(0, 1, 400)
    a = t * 2 * np.pi * 9
    tube("Wound", SP + np.stack([0.17 * np.cos(a), -0.15 + 0.28 * t, 0.17 * np.sin(a)], -1), 0.022, red, n=8)
    # 바퀴를 두르고 북으로 가는 구동 줄(위·아래 한 가닥)
    for s, r0 in ((1, 0.22), (-1, 0.22)):
        d = unit(SP - C)
        n = A(-d[2], 0, d[0]) * -s
        tube("Band%d" % (s > 0), [C + n * (RW_ + 0.10), SP + n * r0], 0.012, band, n=6)

    # 실 장대: 꼭대기에 뭉친 양털(끈으로 묶음), 거기서 붉은 실이 북으로
    P0 = A(-1.42, 0.05, 0.98)
    top = P0 + A(-0.05, 0, 2.10)
    bar("Staff", P0, top, [(0.055, 0), (0.05, 0.2), (0.075, 0.3), (0.04, 0.4), (0.035, 0.95), (0.05, 0.97), (0.05, 0.99)], oak)
    wc = P0 + A(-0.05, 0, 1.92)

    def fleece(P):
        q = P - wc
        r = np.interp(q[:, 2], [-0.62, -0.50, -0.2, 0.1, 0.36, 0.50], [0.08, 0.20, 0.35, 0.35, 0.27, 0.14])
        w = 0.13 * fbm3(q * A(1, 1, 0.8), 4.0, 3, 3) + 0.05 * np.abs(fbm3(q * A(1.6, 1.6, 0.5), 8.0, 5, 2))
        pin = np.exp(-((q[:, 2] + 0.02) / 0.11) ** 2)                      # 끈에 조인 허리(끈이 털에 묻히면 상처처럼 보인다)
        r, w = r - 0.10 * pin, w * (1 - pin)
        return smax((np.linalg.norm(q[:, :2], axis=-1) - r - w) * 0.7, np.abs(q[:, 2]) - 0.54, 0.12)
    sdf("Fleece", fleece, wc - A(0.55, 0.55, 0.7), wc + A(0.55, 0.55, 0.65), 0.012, wool)
    for k, z in enumerate((-0.02,)):                                      # 양털을 묶은 붉은 끈
        hoop("Tie%d" % k, wc + A(0, 0, z), rot((1, 0.4, 0), 8), 0.275, 0.040, red, flat=1.2)
    tube("Yarn", [wc + A(0.16, -0.24, -0.38), SP + A(0.06, -0.10, 0.17)], 0.019, red, n=8)
    # 발판
    sdf("Tread", lambda P: box(P, A(0.42, 0.16, 0.035), 0.02), A(-0.5, -0.2, -0.05), A(0.5, 0.2, 0.05), 0.012, plank, R=rot((0, 1, 0), -8), at=A(-0.25, -0.10, 0.16))
    tube("Rod", [(0.12, -0.10, 0.2), (0.42, -0.30, 1.2), C + A(0.0, -0.40, -0.10)], 0.022, dark, n=8)
