# -*- coding: utf-8 -*-
"""데스트레사 — 검술 도해(원·네모·지름)를 새긴 둥근 돌판에 지름대로 누운 버스터 소드(온 길이, 게임 비율)"""
import numpy as np
from buster import buster
from gear import black
from lib import lathe, mat, tube
from props import look, A


def build():
    look(el=57, side=0.71, fill=0.93, shadow=1.7)
    st = mat("Slab", 0.96, 0.9, axis=(0.3, 1, 0.1), sep=1.25)
    ink = black("Line", 0.3)
    r = 2.95
    lathe("Disc", [(0.001, 0.30), (r - 0.05, 0.30), (r, 0.25), (r, 0.05), (r - 0.04, 0), (0.001, 0)], st, n=180, smooth=False)
    z = 0.305
    ring = lambda q: np.stack([q * np.cos(np.linspace(0, 2 * np.pi, 160, endpoint=False)), q * np.sin(np.linspace(0, 2 * np.pi, 160, endpoint=False)), 0 * np.ones(160) + z], -1)
    tube("C0", ring(2.66), 0.030, ink, closed=True, n=6)
    tube("C1", ring(2.50), 0.016, ink, closed=True, n=6)
    P = lambda g, q=2.50: A(q * np.cos(np.radians(g)), q * np.sin(np.radians(g)), z)
    g0 = 38
    sq = [P(g0 + 45 + 90 * i) for i in range(4)]
    for i in range(4):                             # 원에 든 네모
        tube("Sq%d" % i, np.linspace(sq[i], sq[(i + 1) % 4], 8), 0.018, ink, n=6)
    for i, g in enumerate((g0 + 90, g0 + 45, g0 - 45)):                                 # 지름들
        tube("Di%d" % i, np.linspace(P(g), P(g + 180), 8), 0.014, ink, n=6)
    for k in range(48):                            # 둘레 눈금
        tube("Tk%d" % k, np.array([P(7.5 * k), P(7.5 * k, 2.66)]), 0.012 if k % 4 else 0.03, ink, n=6)
    g = np.radians(g0)
    d = A(np.cos(g), np.sin(g), 0)
    buster(d, A(np.sin(g), -np.cos(g), 0), A(0, 0, 0.62) - d * 2.08, tone=0.5, metal=0.35)
