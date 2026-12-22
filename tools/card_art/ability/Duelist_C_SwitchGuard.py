# -*- coding: utf-8 -*-
"""전환 보호 — 얼굴 가리개를 막 내리는 투구. 가리개가 도는 자취가 앞에 남는다"""
import numpy as np
from bloom import sheet
from carve import box, ell, sdf, smin
from gear import back, px, shot, stroke
from lib import RH, RW, ball, lathe, mat, rot, tube
from props import A, basis, look, unit


def build():
    look(el=11, az=-52, side=0.70, fill=0.93, sky=0.95, amb=0.45)
    steel = mat("Steel", 0.66, 0.32, 0.75, axis=unit(A(0.1, -0.1, 1)))
    vis = mat("Visor", 0.80, 0.30, 0.7, axis=unit(A(0.1, 1, 0.3)), sep=0.95)
    dark = mat("In", 0.0, 1.0, crease=False)
    riv = mat("Rivet", 0.85, 0.3, 0.6, sep=0.7)
    plume = mat("Plume", 0.34, 0.8, hd=True, red=True, sep=0.8, crease=False)
    P0 = A(0, -0.05, 1.95)                                                # 가리개 굴대(양 관자놀이)

    def skull(P):
        x, y, z = P.T
        d = ell(P, (0, 0.06, 1.98), (0.96, 1.16, 1.16))
        neck = np.maximum(np.hypot(x / 0.86, (y - 0.02) / 0.98) - 1, 0) * 0.86
        neck = np.maximum(np.hypot(x / 0.86, (y - 0.02) / 0.98) * 0.86 - 0.86, np.abs(z - 1.15) - 0.75)
        d = smin(d, neck, 0.16)
        chin = ell(P, (0, -0.42, 1.02), (0.70, 0.74, 0.52))
        d = smin(d, chin, 0.12)
        comb = box(P - A(0, 0.10, 3.10), (0.045, 0.80, 0.12), 0.04)          # 정수리 볏
        comb = np.maximum(np.abs(x) - 0.05, np.hypot((y - 0.10) / 1.05, (z - 1.98) / 1.05) * 1.05 - 1.34)
        return smin(d, np.maximum(comb, 1.6 - z), 0.06)

    def helm(P):
        x, y, z = P.T
        d = skull(P)
        d = np.maximum(d, -(d + 0.07))
        face = np.maximum(np.maximum(y + 0.30, 1.42 - z), z - 2.42)           # 얼굴 자리
        d = np.maximum(d, -np.maximum(face, np.abs(x) - 0.88))
        return np.maximum(d, 0.44 - z)
    sdf("Helm", helm, A(-1.15, -1.4, 0.35), A(1.15, 1.5, 3.5), 0.018, steel)
    sdf("Dark", lambda P: np.maximum(skull(P) + 0.10, 0.5 - P[:, 2]), A(-1, -1.3, 0.4), A(1, 1.3, 3.2), 0.05, dark)
    # 목 두름: 층진 목 가리개
    for k, (r, z) in enumerate(((0.98, 0.42), (1.08, 0.24), (1.20, 0.05))):
        lathe("Gorget%d" % k, [(r - 0.10, z + 0.20), (r - 0.03, z + 0.18), (r + 0.04, z), (r + 0.06, z - 0.03), (r, z - 0.05)], steel, n=160, R=np.diag([0.92, 1.04, 1.0]))
    # 가리개: 부리처럼 앞이 솟은 판, 눈 틈 하나와 숨구멍 — 38도 들려 있다
    def visor(P):
        x, y, z = P.T
        q = P - A(0, 0, 0)
        beak = ell(q, (0, -0.02, -0.02), (1.03, 1.24, 0.98))
        ridge = np.abs(x) * 0.62 + np.abs(z + 0.10) * 0.42 - (1.52 + y) * -1
        wedge = (np.abs(x) * 0.70 + np.abs(z + 0.12) * 0.55 - y - 1.62) * 0.75
        d = smin(np.maximum(beak, -9), np.maximum(wedge, np.maximum(y + 0.35, np.abs(z + 0.05) - 0.60)), 0.10)
        d = np.maximum(d, -(d + 0.065))
        top = 0.50 - 0.12 * np.clip(-y, 0, 1.2)
        d = np.maximum(d, np.maximum(z - top, -0.60 - z))
        d = np.maximum(d, y - 0.02 + 0.5 * np.maximum(np.abs(z) - 0.22, 0))
        slit = np.maximum(np.maximum(np.abs(z - 0.20) - 0.045, np.abs(np.abs(x) - 0.42) - 0.30), y + 0.2)
        d = np.maximum(d, -slit)
        for i in range(4):
            for j in range(2):
                c = np.hypot(np.abs(x) - 0.20 - 0.13 * i, z + 0.16 + 0.16 * j + 0.03 * i) - 0.038
                d = np.maximum(d, -np.maximum(c, y + 0.3))
        return d
    ang = 40
    Rv = rot((1, 0, 0), -ang)
    sdf("Visor", visor, A(-1.2, -1.9, -0.75), A(1.2, 0.35, 0.7), 0.015, vis, R=Rv, at=P0)
    for s in (-1, 1):
        lathe("Piv%d" % s, [(0.20, 0), (0.20, 0.05), (0.13, 0.08), (0.10, 0.13), (0.001, 0.15)], riv, n=40, at=P0 + A(s * 0.99, 0, 0), R=basis(A(s, 0, 0), A(0, 0, 1)))
    for i in range(5):
        g = np.radians(-150 + 30 * i)
        ball("R%d" % i, (0.95 * np.cos(g), 1.06 * np.sin(g), 0.32), 0.045, riv, n=10)
    # 뒤로 눕는 붉은 깃
    ln = [(0, 0.95, 2.95), (0, 1.30, 3.35), (0.02, 1.85, 3.42), (0.05, 2.35, 3.05), (0.08, 2.62, 2.45)]
    sheet("Plume", ln, (1, -0.1, 0.2), [0.05, 0.20, 0.28, 0.27, 0.02], plume, vein=36, ridge=0.012, saw=0.16, nsaw=16, wave=0.05, seed=4, solid=0.02)
    tube("Socket", np.array([(0, 0.80, 2.80), (0, 0.90, 2.90), (0, 0.98, 2.99)]), 0.07, riv, n=12)
    f = shot()
    B = np.zeros((RH, RW))
    for r, a0, a1, w in ((1.85, 172, 214, 8), (2.02, 178, 206, 6)):            # 앞으로 내려오는 자취(굴대를 도는 활)
        g = np.radians(np.linspace(a0, a1, 40))
        stroke(B, px(P0 + np.stack([0 * g, r * np.cos(g), r * np.sin(g)], -1)), [w * 0.3, w * 0.7, w])
    f["black"] = B * back(f)
    return f
