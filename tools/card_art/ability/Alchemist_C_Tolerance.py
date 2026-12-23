# -*- coding: utf-8 -*-
"""내성 — 화분의 선인장. 물이 적어도 버티고, 적은 물을 크게 품는다"""
import numpy as np
from bloom import flower
from gear import black
from lib import ball, grid, lathe, mat, noise3, spline, tube, unit
from props import A, basis, look, red


def pad(name, c, r, m, th, nr=13):
    """골이 진 기둥: 줄 c 를 따라, 골마다 가시"""
    n, k = len(c), nr * 14
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    T = unit(np.gradient(c, axis=0))
    N = unit(np.cross(T, np.cross(A(0.05, -1, 0.03), T)))
    B = np.cross(T, N)
    rib = 1 + 0.13 * np.abs(np.cos(a * nr / 2)) ** 1.3 - 0.06
    P = c[:, None] + r[:, None, None] * rib[None, :, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])
    grid(name, P, m, cu=True, hd="v")
    j = 0
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    for i in range(nr):
        w = 2 * np.pi * i / nr
        for q in np.arange(0.14 + 0.09 * (i % 2), s[-1] - 0.03, 0.24):
            e = min(n - 1, int(np.interp(q, s, np.arange(n))))
            o = np.cos(w) * N[e] + np.sin(w) * B[e]
            if o[1] > 0.15 or r[e] < 0.08:
                continue
            p = c[e] + o * r[e] * 1.06
            for d in (o + 0.7 * T[e], o - 0.5 * T[e] + 0.5 * np.cross(T[e], o), o - 0.5 * T[e] - 0.5 * np.cross(T[e], o)):
                tube("%sS%d" % (name, j), np.linspace(p, p + unit(d) * 0.13, 4), [0.016, 0.012, 0.007, 0.002], th, n=5)
                j += 1


def build():
    look(el=10, side=0.60, fill=0.95)
    gr = mat("Green", 0.60, 0.6, hd=True, sep=0.9, crease=False)
    th = black("Thorn", 0.35)
    pot = mat("Pot", 0.50, 0.8, axis=(0, 0, 1), sep=0.95)
    lathe("Pot", [(0.001, 0.0), (0.66, 0.0), (0.70, 0.04), (0.92, 0.98), (1.04, 1.0), (1.06, 1.05), (1.06, 1.28), (1.02, 1.32), (0.92, 1.32), (0.88, 1.18), (0.001, 1.18)], pot, n=120)
    lathe("Belt", [(0.775, 0.36), (0.815, 0.37), (0.86, 0.58), (0.825, 0.59)], red("Belt"), n=110)
    st = mat("Stone", 0.8, 0.9, axis=(0.2, 0.3, 1), sep=1.0)
    rng = np.random.default_rng(2)
    for i in range(24):
        a, q = i * 2.4, 0.84 * np.sqrt((i + 0.5) / 24)
        ball("St%d" % i, A(q * np.cos(a), q * np.sin(a), 1.20), rng.uniform(0.08, 0.13), st, 12, noise=0.2, seed=i, sq=(1, 1, 0.7))
    dome = lambda n, r: r * np.interp(np.linspace(0, 1, n), [0, 0.15, 0.75, 0.88, 0.96, 1], [0.86, 1.0, 0.98, 0.80, 0.48, 0.03])
    pad("M", np.stack([0 * np.linspace(0, 1, 90), 0 * np.linspace(0, 1, 90), np.linspace(1.16, 3.62, 90)], -1), dome(90, 0.50), gr, th)
    pad("L", spline([(-0.38, 0, 2.02), (-0.86, -0.05, 2.04), (-1.10, -0.05, 2.40), (-1.10, -0.05, 3.05)], 80), dome(80, 0.27), gr, th, 9)
    pad("R", spline([(0.38, 0, 1.78), (0.82, -0.05, 1.80), (1.04, -0.05, 2.12), (1.04, -0.05, 2.66)], 80), dome(80, 0.25), gr, th, 9)
    fl = red("Fl", 0.5)
    for i, (n, l, wd, ph) in enumerate(((8, [(0.03, 0.0), (0.20, 0.16), (0.42, 0.24)], [0.04, 0.10, 0.11, 0.01], 0), (6, [(0.02, 0.02), (0.12, 0.22), (0.24, 0.40)], [0.04, 0.09, 0.09, 0.01], 20))):
        flower("Fl%d" % i, A(0, -0.10, 3.56), A(0, -0.42, 1), n, l, wd, fl, phase=ph, jit=0.4, seed=i, cup=0.3, ns=30, nt=13)
