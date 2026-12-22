# -*- coding: utf-8 -*-
"""수세 — 체스 성(룩), 그 뒤에 몸을 숨긴 졸 하나"""
import numpy as np
from carve import sdf
from lib import grid, lathe, mat, noise3
from props import A, look, wood
from chess import base, pawn


def build():
    look(el=15, az=0, side=0.70, fill=0.93)
    ebony = wood("Ebony", 0.34, axis=(0.1, 0.2, 1), sep=0.9)
    pale = wood("Boxwood", 0.78, axis=(0.05, 0.1, 1), sep=0.95)
    red = mat("Felt", 0.36, 0.8, axis=(0, 0, 1), red=True, sep=0.75)
    ink = mat("In", 0.0, 1.0, crease=False)
    at = A(-0.25, 0, 0)
    base("R", at, 1.12, pale, red)
    # 성벽 몸통: 벽돌 결을 얕게 새김
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False)[None]
    z = np.linspace(1.14, 2.72, 420)[:, None]
    r = np.interp(z, [1.14, 1.3, 1.9, 2.5, 2.72], [0.86, 0.79, 0.70, 0.71, 0.80])
    row = (z - 1.14) / 0.262
    j = np.floor(row)
    q = a / (2 * np.pi) * 12 + 0.5 * (j % 2)
    gap = np.maximum(np.exp(-((row - np.round(row)) / 0.07) ** 2), np.exp(-((q - np.round(q)) / 0.045) ** 2))
    gap = gap * (noise3(np.stack([np.cos(a) * 3 + 0 * z, np.sin(a) * 3 + 0 * z, z * 2 + 0 * a], -1), 1, 4) > -0.25)      # 군데군데만
    rr = r - 0.030 * gap
    grid("Wall", np.stack([rr * np.cos(a), rr * np.sin(a), z + 0 * a], -1) + at, pale, cu=True)
    lathe("Lip", [(0.78, 2.70), (0.90, 2.74), (1.00, 2.84), (1.02, 2.92), (0.98, 2.97), (0.60, 2.98)], pale, n=140, at=at)

    def crown(P):
        x, y, z = P.T
        q = np.hypot(x, y)
        d = np.maximum(np.maximum(q - 1.0, 0.70 - q), np.abs(z - 3.24) - 0.32)
        g = np.arctan2(y, x) + np.radians(90)
        k = (g / (2 * np.pi) * 6 + 0.5) % 1 - 0.5
        slot = np.maximum(np.abs(k) * 2 * np.pi / 6 * q - 0.17, 3.20 - z)
        return np.maximum(d, -slot) - 0.012
    sdf("Crown", crown, A(-1.1, -1.1, 2.85), A(1.1, 1.1, 3.65), 0.014, pale, at=at)
    lathe("Dark", [(0.001, 3.0), (0.72, 3.0)], ink, n=60, at=at)
    # 활 쏘는 틈
    e = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    for g in (-90, -28):
        h = np.radians(g)
        n, t = A(np.cos(h), np.sin(h), 0), A(-np.sin(h), np.cos(h), 0)
        rows = [at + n * 0.735 + np.outer(0.065 * k * np.cos(e), t) + np.outer(0.26 * k * np.sign(np.sin(e)) * np.abs(np.sin(e)) ** 0.6, A(0, 0, 1)) + A(0, 0, 2.02) for k in (1, 0.02)]
        grid("Slit%d" % g, np.array(rows), ink, cu=True)
    pawn("P", A(1.12, 0.95, 0), 0.80, ebony, None)
