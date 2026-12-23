# -*- coding: utf-8 -*-
"""광적인 파괴 — 심지가 짧게 남은 화약 다발. 기다릴 새도 없이 터진다"""
from workshop import *


def build():
    look(el=12, az=-14, side=0.70, fill=0.94)
    pp = mat("Tube", 0.80, 0.8, axis=(0, 0, 1), sep=0.95, crease=False)
    cp = mat("Cap", 0.95, 0.85, axis=(1, 0, 0), sep=1.2)
    dk = mat("Tape", 0.14, 0.6, axis=(0, 0, 1), sep=0.8, crease=False)
    fs, fl = mat("Fuse", 0.18, 0.8, hd=True, sep=0.7), mat("Fire", 1.0, 0.6, hatch=False, glow=2.0, line=0.9)
    r, H = 0.31, 2.0
    at = [(0, 0)] + [(2.02 * r * np.cos(g), 2.02 * r * np.sin(g)) for g in np.radians(np.arange(0, 360, 60) + 20)]
    rng = np.random.default_rng(3)
    for i, (x, y) in enumerate(at):
        h = H + rng.uniform(-0.05, 0.06) + (0.05 if i == 0 else 0)
        lathe("T%d" % i, [(0.001, 0), (r - 0.03, 0), (r, 0.03), (r, h - 0.05), (r - 0.03, h)], pp, n=60, at=(x, y, 0))
        lathe("C%d" % i, [(r - 0.02, h), (r - 0.06, h + 0.012), (r - 0.075, h - 0.03), (0.001, h - 0.03)], cp, n=50, at=(x, y, 0))
        ball("Pc%d" % i, (x, y, h - 0.03), 0.055, dk, 10, sq=(1, 1, 0.4))
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    # 다발을 두른 띠: 원 일곱의 바깥 껍질을 따라간다
    c = np.array(at)
    e = np.stack([np.cos(a), np.sin(a)], -1)
    sup = np.max(c @ e.T, 0) + r + 0.02
    hull = e * sup[:, None] + np.stack([-np.sin(a), np.cos(a)], -1) * np.gradient(sup, a)[:, None]
    for z0, z1, m in ((0.42, 0.62, dk), (0.88, 1.14, red("Bd")), (1.40, 1.60, dk)):
        z = np.linspace(z0, z1, 6)[:, None]
        grid("Bn%g" % z0, np.stack([hull[None, :, 0] * 1.01 + 0 * z, hull[None, :, 1] * 1.01 + 0 * z, z + 0 * hull[None, :, 0]], -1), m, cu=True, hd="u")
    # 짧은 심지와 불꽃
    p = spline([(0, 0, H + 0.02), (0.02, -0.02, H + 0.22), (0.18, -0.05, H + 0.36), (0.36, -0.06, H + 0.42)], 30)
    tube("Fs", p, 0.050, fs, n=10)
    o = p[-1]
    ball("Sp", o, 0.10, fl, 14)
    q = 7
    room(o + A(0.75, 0, 0), o + A(0, 0, 0.72), o + A(-0.6, 0, 0.3), (-1.35, 0, 1), (1.45, 0, 1))

    def draw(B):
        for i in range(13):
            g = np.radians(-60 + 300 * i / 12 - 30)
            u = A(np.cos(g), 0, np.sin(g))
            r1 = 0.62 if i % 2 == 0 else 0.42
            pen(B, [o + u * 0.17, o + u * r1], (12, 1), 8)
        for x, z in ((0.55, 0.62), (0.78, 0.22), (-0.32, 0.62), (0.70, -0.32)):
            stroke(B, px(np.array([o + A(x, 0, z), o + A(x + 0.03, 0, z + 0.03)])), (11, 11))
    return marks(draw)
