# -*- coding: utf-8 -*-
"""평타 — 초승달 앞에 세운 대낫(게임 주인공 무기 그대로)"""
import numpy as np
from bloom import A
from gear import aim, whole
from lib import OPT, fbm3, grid, mat, rot, sstep, unit


def build():
    OPT.update(el=0, az=0, lens=110, sep=11.0, ground=False, fill=0.95, gamma=1.0, sky=0.9, amb=0.45, zj=0.02, crease=0.10)
    # 자루를 왼쪽 아래 → 오른쪽 위로 눕혀 칸을 채운다(게임 비율 그대로). 날은 오른쪽 아래로 휘어 내린다
    a = np.radians(56)
    d, e = A(np.sin(a), 0.03, np.cos(a)), A(np.cos(a), -0.22, -np.sin(a))
    R = aim(d, e)
    ax = R[:, 2]
    plate = mat("Plate", 0.13, 0.35, 0.7, axis=unit(R @ A(0, 0.35, 1)), sep=0.85)
    edge = mat("Edge", 1.0, 0.4, 0.2, axis=unit(R @ A(0, 0.35, 1)), sep=0.9)
    shaft = mat("Shaft", 0.22, 0.3, 0.7, axis=ax, sep=0.75)
    trim = mat("Trim", 0.75, 0.3, 0.7, axis=ax, sep=0.7, line=0.85)
    wrap = mat("Wrap", 0.55, 0.7, axis=ax, sep=0.7)
    wrapr = mat("WrapR", 0.28, 0.7, axis=ax, sep=0.7, red=True)
    dim = mat("Dim", 0.55, 1.0, axis=(0, 0, 1), sep=1.25, line=0.7, crease=False)
    moon = mat("Moon", 0.92, 0.9, hd=True, sep=1.15, line=1.1)

    P = dict(R=R)
    whole("Scythe_Main", dict(ReaperBlade=plate, ReaperEdge=edge, ReaperShaft=shaft, ReaperTrim=trim), **P)
    whole("Scythe_Main", dict(ReaperWrap=wrapr), keep=lambda V, k: V[:, 2] > 0.75, **P)
    whole("Scythe_Main", dict(ReaperWrap=wrap), keep=lambda V, k: V[:, 2] <= 0.75, name="b", **P)

    # 달: 초승달(오른쪽)과 지구빛에 잠긴 나머지 둥근 낯. 온 동그라미가 뒤에 있어야 낫이 그 앞에 선다
    rad, c = 1.86, A(1.35, 1.8, 0.93)
    nv = 420
    v = np.linspace(-np.pi / 2, np.pi / 2, nv)[:, None]
    Rm = rot((0, 1, 0), 205)
    K = 0.42

    def cap(u0, u1, nu, deep, bulge=0.45):
        u = np.linspace(u0, u1, nu)[None]
        z = rad * np.sin(v) + 0 * u
        x = rad * np.cos(v) * u
        y = -np.sqrt(np.maximum(rad ** 2 - x ** 2 - z ** 2, 0)) * bulge
        for cx, cz, r in ((1.62, 0.95, 0.34), (2.00, -0.10, 0.27), (1.55, -1.00, 0.32), (1.18, 1.72, 0.22), (1.45, 0.16, 0.16), (0.98, -1.80, 0.18), (2.12, 0.62, 0.12), (1.95, -0.85, 0.12), (0.80, 2.10, 0.12), (1.28, -0.42, 0.11)):
            cx, cz, r = cx * rad / 2.5, cz * rad / 2.5, r * rad / 2.5
            q = np.hypot(x - cx, z - cz) / r
            y = y + deep * r * (0.34 * (1 - sstep(0.55, 1.0, q)) - 0.16 * np.exp(-((q - 1.05) / 0.17) ** 2))
        M = np.stack([x, y, z], -1)
        M[..., 1] += 0.05 * fbm3(M * A(1, 0, 1), 1.6, 3)
        return M @ Rm.T + c
    grid("Moon", cap(K, 1.0, 220, 1), moon, hd="v")
    grid("Dim", cap(-1.0, K, 260, 0, 0.12), dim, hd=None)
