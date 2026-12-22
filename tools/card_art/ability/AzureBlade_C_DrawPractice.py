# -*- coding: utf-8 -*-
"""발검 연습 — 받침대에 세운 베기 연습용 짚말이. 비스듬한 한 칼에 윗동이 미끄러져 내린다"""
import numpy as np
from lib import grid, lathe, mat, noise3, rot, tube
from props import A, beam, look, marks, pen, red, wood


def build():
    look(el=12, side=0.60, fill=0.94)
    mat_ = mat("Straw", 0.76, 0.9, hd=True, sep=0.9)
    cutm = mat("Cut", 0.92, 0.9, hd=True, sep=0.8, crease=True)
    oak = wood("Oak", 0.38, axis=(0.2, 0.4, 1))
    rd = red()
    r, S = 0.50, np.tan(np.radians(38))
    def roll(nm, z0, z1, R, at, caps):
        """z0·z1 = (가운데 높이, 기울기): 비스듬한 끝"""
        a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
        t = np.linspace(0, 1, 60)[:, None]
        rr = r * (1 + 0.022 * noise3(np.stack([np.cos(a) * 9, np.sin(a) * 9, 0 * a], -1), 1, 2)) + 0.012 * np.sign(np.sin(a * 26))
        lo, hi = (z[0] + z[1] * rr * np.cos(a) for z in (z0, z1))
        P = np.stack([rr * np.cos(a) + 0 * t, rr * np.sin(a) + 0 * t, lo + (hi - lo) * t], -1)
        grid(nm, P @ R.T + at, mat_, cu=True, hd="v")
        for (z, s), on in ((z0, caps[0]), (z1, caps[1])):
            if on:                                # 잘린 면: 말아 감은 돗자리 결이 소용돌이로 보인다
                k = np.linspace(0, 1, 90)[:, None]
                q = k * r * 0.99
                h = z + s * q * np.cos(a) + 0.014 * np.sin(2 * np.pi * (k * 7 - a / (2 * np.pi)))
                grid(nm + "C%g" % z, np.stack([q * np.cos(a), q * np.sin(a), h], -1) @ R.T + at, cutm, cu=True, hd="u")
    I = np.eye(3)
    roll("Low", (0.55, 0), (2.05, S), I, A(0, 0, 0), (0, 1))
    Ru = rot((0, 1, 0), -13)
    roll("Up", (2.05, S), (3.35, 0), Ru, A(-0.02, 0, 0.12), (1, 1))
    for z in (0.95, 1.38):
        a = np.linspace(0, 2 * np.pi, 80)
        tube("Tie%g" % z, np.stack([0.53 * np.cos(a), 0.53 * np.sin(a), 0 * a + z], -1), 0.045, rd, n=8)
    a = np.linspace(0, 2 * np.pi, 80)
    tube("TieU", np.stack([0.53 * np.cos(a), 0.53 * np.sin(a), 0 * a + 2.95], -1) @ Ru.T + A(-0.02, 0, 0.12), 0.045, rd, n=8)
    beam("FootA", A(-1.15, -0.35, 0.14), A(1.15, 0.35, 0.14), (0.30, 0.26), oak, face=(0, 0, 1))
    beam("FootB", A(-0.45, 0.95, 0.14), A(0.45, -0.95, 0.14), (0.30, 0.26), oak, face=(0, 0, 1))
    lathe("Peg", [(0.62, 0.26), (0.62, 0.40), (0.42, 0.56), (0.001, 0.56)], oak, n=60)

    def draw(B):
        pen(B, [(-1.55, -0.3, 0.95), (-0.9, -0.3, 1.38), (0.0, -0.3, 2.1), (0.95, -0.3, 2.85), (1.6, -0.3, 3.38)], (1, 6, 13, 13, 1))
        pen(B, [(0.75, -0.3, 2.45), (1.25, -0.3, 2.86), (1.6, -0.3, 3.10)], (1, 7, 1))
        pen(B, [(-1.4, -0.3, 1.35), (-1.0, -0.3, 1.60), (-0.72, -0.3, 1.82)], (1, 7, 1))
    return marks(draw)
