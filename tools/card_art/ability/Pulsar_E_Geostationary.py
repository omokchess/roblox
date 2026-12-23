# -*- coding: utf-8 -*-
"""정지 궤도 — 자석 틀의 위아래 극 사이에 떠서 멈춘 오브 하나(게임 오브 1:1, 통째 배율)"""
import numpy as np
from gear import px, stroke, whole
from lib import lathe, mat, rot, spline, tube
from props import A, arcs, basis, board, brass, iron, look, marks, pen, red, wood, shaft


def orb(at, k, R):
    m = lambda n, *a, **q: mat("Orb" + n, *a, **q)
    whole("Orbs_Main", dict(OrbBand=m("Band", 0.24, 0.3, 0.7, axis=(0.3, 0.2, 1), sep=0.8), OrbGilt=m("Gilt", 0.90, 0.3, 0.6, axis=(0.3, 0.2, 1), sep=0.9, line=0.7), OrbStar=m("Star", 1.0, 0.8, hatch=False, glow=1.0, line=0.6),
                            OrbCore=m("Core", 1.0, 0.8, hatch=False, glow=1.5, line=0.9), OrbNebula=m("Neb", 0.5, 0.7, axis=(0.3, 0.2, 1), red=True, sep=0.8, crease=False)), R, at=at, k=k, name="Orb")


def build():
    look(el=8, az=-8, side=0.60, fill=0.95, violet=True)
    dk = iron("Frame", 0.30, hd=True)
    st = mat("Pole", 0.88, 0.3, 0.5, axis=(0, 0, 1), sep=0.9)
    oak = wood("Base", 0.42)
    X = A(0.0, 0, 0)
    board("Base", (3.0, 1.7, 0.24), oak, at=(0.25, 0, 0.12), seed=3)
    # ㄷ자 틀: 오른쪽 기둥에서 위아래 극으로
    tube("Fr", spline([(-0.05, 0, 0.55), (0.55, 0, 0.52), (1.22, 0, 0.62), (1.48, 0, 1.2), (1.50, 0, 2.2), (1.48, 0, 3.2), (1.22, 0, 3.78), (0.55, 0, 3.88), (-0.05, 0, 3.85)], 140), 0.20, dk, n=24)
    C = A(0, 0, 2.20)
    shaft("Lo", [(0.001, 0.22), (0.52, 0.22), (0.56, 0.30), (0.56, 0.60), (0.46, 0.76), (0.001, 0.80)], dk, smooth=0)
    shaft("Lp", [(0.44, 0.74), (0.44, 0.98), (0.38, 1.03), (0.001, 1.03)], st, smooth=0)
    shaft("Up", [(0.001, 4.12), (0.46, 4.10), (0.56, 4.00), (0.56, 3.72), (0.44, 3.60)], dk, smooth=0)
    shaft("Upp", [(0.46, 3.62), (0.46, 3.42), (0.38, 3.36), (0.001, 3.36)], st, smooth=0)
    from props import coil
    for z0, z1, nm in ((0.34, 0.60, "a"), (3.74, 3.98, "b")):
        tube("Cl" + nm, coil(np.eye(3), (0, 0, 0), 0.58, z0, z1, 4, 260), 0.045, red("Cl" + nm), n=8)
    k = 1.42
    orb(C, k, rot((0, 0, 1), 20) @ rot((1, 0, 0), 12))

    def over(O):
        a = np.linspace(0, 2 * np.pi, 100)
        c = px(C)[0]
        r = np.linalg.norm(px(C + A(0.5 * k * np.cos(np.radians(-8)), 0.5 * k * np.sin(np.radians(-8)), 0))[0] - c)
        stroke(O, c + r * np.stack([np.cos(a), np.sin(a)], -1), [7, 9, 8, 7])          # 유리 껍질의 겉선
        t = np.radians(np.linspace(200, 250, 20))
        stroke(O, c + r * 0.80 * np.stack([np.cos(t), np.sin(t)], -1), [1, 7, 1])

    def draw(B):
        for x in (-0.26, 0.0, 0.26):
            for z0, z1 in ((1.10, 1.28), (3.10, 3.28)):
                pen(B, [(x, 0, z0), (x, 0, (z0 + z1) / 2), (x, 0, z1)], (6, 8, 6), 10)
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.02, 160, 200, 9), (1.22, 166, 194, 7)])
    return marks(draw, over)
