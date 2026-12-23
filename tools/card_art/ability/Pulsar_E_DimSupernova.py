# -*- coding: utf-8 -*-
"""열화된 초신성 — 기둥 끝에서 도는 회전 폭죽. 불꽃 꼬리가 짧아지며 잦아든다"""
import numpy as np
from gear import px, stroke
from lib import lathe, mat, tube, unit
from props import A, STAND, basis, beam, brass, hoop, look, marks, red, room, wood


def build():
    look(el=4, side=0.72, fill=0.95, ground=False, violet=True)
    oak = wood("Post", 0.40, axis=(0.3, 0.3, 1))
    tb = mat("Tube", 0.82, 0.8, hd=True, sep=0.9)
    br = brass("Hub", 0.66)
    beam("Post", A(0, 0.25, 0.92), A(0, 0.25, 2.65), (0.20, 0.18), oak, seed=2)
    C = A(0, -0.05, 2.62)
    hoop("Rim", C, STAND, 0.82, 0.055, oak)
    for k in range(6):
        a = np.radians(30 + 60 * k)
        tube("Sp%d" % k, np.array([C, C + A(np.cos(a), 0, np.sin(a)) * 0.80]), 0.042, oak, n=8)
    ends = []
    for k in range(6):                             # 테에 묶인 화약통 여섯(돌아가는 쪽으로 누웠다)
        a = np.radians(60 * k)
        p = C + A(np.cos(a), 0, np.sin(a)) * 0.90
        u = A(np.sin(a), 0, -np.cos(a))            # 불을 뿜는 쪽(시계)
        q = np.array([p - u * 0.34 + A(0, -0.10, 0), p + A(0, -0.10, 0), p + u * 0.34 + A(0, -0.10, 0)])
        tube("Tb%d" % k, q, 0.125, tb, n=20)
        for t in (-0.18, 0.16):
            tube("Bd%d%g" % (k, t), np.array([p + u * (t - 0.035) + A(0, -0.10, 0), p + u * (t + 0.035) + A(0, -0.10, 0)]), 0.138, red("Bd%d%g" % (k, t)), n=20)
        ends.append((p + u * 0.38, a))
    lathe("Hub", [(0.001, 0.26), (0.10, 0.25), (0.20, 0.14), (0.20, 0.0)], br, n=40, at=C, R=STAND)
    room(C + A(-1.62, 0, 0), C + A(1.98, 0, 0), C + A(0, 0, 1.52), C - A(0, 0, 1.92))

    def draw(B):
        L = (1.0, 0.90, 0.78, 0.62, 0.45, 0.28)     # 통마다 힘이 다르다: 차례로 꺼져 간다
        rng = np.random.default_rng(3)
        at = lambda r, t: C + np.stack([r * np.cos(t), 0 * t, r * np.sin(t)], -1)
        for (e, a), k in zip(ends, L):             # 바람개비처럼 휘어 나가는 불꽃 꼬리
            r0 = np.linalg.norm(e - C)
            a0 = np.arctan2(e[2] - C[2], e[0] - C[0])
            for dr, sw, w in ((0.10, 0.62, 15), (0.42, 0.80, 19), (0.74, 0.86, 19), (1.02, 0.80, 15)):
                t = np.linspace(0.03, sw * (0.35 + 0.65 * k), 24)
                r = r0 + dr * k * (t / t[-1]) ** 0.9
                stroke(B, px(at(r, a0 - t)), (4, w * (0.6 + 0.4 * k), 2))
                q = px(at(r[-1:] + 0.10, a0 - t[-1:] - 0.05))[0]      # 끝에서 떨어지는 불티
                stroke(B, np.array([q, q + (1, 1)]), [12 * (0.5 + 0.5 * k)] * 2)
    return marks(draw)
