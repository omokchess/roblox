# -*- coding: utf-8 -*-
"""
ability/greenery.py — 플로리스트 카드의 꽃이 같이 쓰는 재질·잎·화분. (2026-12-23)
꽃잎은 symbols/bloom.py 의 flower·sheet 를 그대로 쓴다. 붉은 것은 꽃이 아니라 리본·띠에만.

  greens()                 꽃·잎 재질 묶음: w 흰 꽃잎, g 회색 꽃잎, d 어두운 꽃잎, lf 짙은 잎, lt 밝은 잎, st 줄기, mid 흰 가운데맥, eye 검은 속, dot 수술 끝
  cup_flower(...)          오므린 꽃(튤립·연꽃 속잎)
  leaf(...)                잎 한 장 + 흰 가운데맥      strap(...)  칼 모양 긴 잎
  stem(...)                휘는 줄기(가운뎃줄을 돌려준다)
  pot(...)                 질화분 + 붉은 띠 + 흙        stamens(...)  꽃 속에서 뻗는 수술 다발
  florets(...)             방향들로 둘러 단 작은 꽃 무리
"""
import numpy as np
from types import SimpleNamespace as NS
from bloom import flower, frame, sheet
from lib import ball, lathe, mat, spline, tube, unit
from props import A, look, red


def field(**kw):
    """꽃 그림 기본 카메라·빛(흰 꽃잎이 비도록)"""
    look(**dict(dict(el=8, side=0.68, fill=0.95, ground=False, crease=0.2, gamma=1.25, hi=88, sun=2.5, amb=0.66, sky=0.6, sep=11), **kw))


def greens():
    p = lambda n, t, **k: mat(n, t, 0.8, **dict(dict(hd=True, sep=0.95, crease=False), **k))
    return NS(w=p("PetW", 0.98, sep=1.05), g=p("PetG", 0.66), d=p("PetD", 0.34, sep=0.9), lf=p("LeafD", 0.32, sep=0.9), lt=p("LeafL", 0.62, sep=0.9), st=p("Stem", 0.55, sep=0.8),
              mid=mat("Mid", 0.97, 0.8, hatch=False, line=0.5), eye=mat("Eye", 0.06, 0.9, axis=(0, 1, 0.2), sep=0.7, crease=False, line=0.7), dot=mat("Dot", 1.0, 0.9, hatch=False, line=0.55))


def leaf(name, pts, up, wd, m, mid=None, k=1.0, **kw):
    pts = np.asarray(pts, np.float64)
    sheet(name, pts, up, np.asarray(wd) * k, m, **dict(dict(cup=0.22, vein=36, ridge=0.012, solid=0.02), **kw))
    if mid is not None:
        c = spline(pts, 50)
        T = unit(np.gradient(c, axis=0))
        N = np.cross(unit(np.cross(T, np.broadcast_to(np.asarray(up, np.float64), T.shape))), T)
        tube(name + "M", c + N * 0.028, np.linspace(0.028, 0.006, 50) * k ** 0.5, mid, n=8)


def strap(name, pts, w, m, up=(0.1, -1, 0.2), tip=0.01, **kw):
    sheet(name, pts, up, [w * 0.8, w, w, w * 0.9, w * 0.6, tip], m, **dict(dict(cup=0.35, vein=6, ridge=0.012, solid=0.02), **kw))


def stem(name, pts, r, m, n=90, **kw):
    c = spline(pts, n)
    tube(name, c, np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)), m, **dict(dict(n=16, hd="v"), **kw))
    return c


def pot(at, r, h, band=True, tone=0.52, soil=True, name="Pot"):
    m = mat(name, tone, 0.8, axis=(0, 0, 1), sep=0.95)
    lathe(name, np.array([(0.001, 0), (0.68, 0), (0.72, 0.03), (0.88, 0.74), (1.0, 0.75), (1.02, 0.79), (1.02, 0.97), (0.98, 1.0), (0.88, 1.0), (0.86, 0.90), (0.001, 0.90)]) * A(r, h), m, n=120, at=at)
    if band:
        rr = lambda z: np.interp(z, [0.03, 0.74], [0.72, 0.88]) * r
        lathe(name + "B", [(rr(0.30), 0.30 * h), (rr(0.31) + 0.035 * r, 0.31 * h), (rr(0.49) + 0.035 * r, 0.49 * h), (rr(0.50), 0.50 * h)], red(name + "B"), n=110, at=at)
    if soil:
        s = mat(name + "S", 0.10, 1.0, axis=(0.3, 0.2, 1), sep=0.9, crease=False)
        rng = np.random.default_rng(1)
        for i in range(34):
            a, q = i * 2.39996, 0.80 * r * np.sqrt((i + 0.5) / 34)
            ball("%sS%d" % (name, i), np.asarray(at) + A(q * np.cos(a), q * np.sin(a), 0.93 * h), 0.13 * r * rng.uniform(0.8, 1.2), s, 10, sq=(1, 1, 0.6))


def cup_flower(name, at, ax, n, line, wd, m, phase=0.0, k=1.0, **kw):
    """오므린 꽃(튤립·연꽃 속잎): 곧게 선 꽃잎이라 앞면을 축 쪽으로 준다(bloom.flower 는 선 꽃잎에서 폭 방향이 뒤집힌다)"""
    R = frame(ax)
    for i in range(n):
        a = np.radians(phase + 360.0 * i / n)
        d = A(np.cos(a), np.sin(a), 0)
        L = np.array([d * r + A(0, 0, z) for r, z in line]) * k
        sheet("%s%d" % (name, i), L @ R.T + np.asarray(at), R @ (A(0, 0, 0.6) - d), np.asarray(wd) * k, m, seed=i, **kw)


def stamens(name, at, ax, n, r, h, m, mt, th=0.013, tip=0.036, curve=0.10, seed=0):
    R = frame(ax)
    at = np.asarray(at, np.float64)
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = 2 * np.pi * (i + rng.uniform(-0.2, 0.2)) / n
        q, z = r * rng.uniform(0.75, 1.08), h * rng.uniform(0.85, 1.1)
        d = A(np.cos(a), np.sin(a), 0)
        e = at + R @ (d * q + A(0, 0, z))
        tube("%s%d" % (name, i), spline([at, at + R @ (d * q * 0.45 + A(0, 0, z * 0.62 + curve)), e], 14), th, m, n=6)
        ball("%sT%d" % (name, i), e, tip, mt, 8)


def florets(name, C, R0, dirs, n, line, wd, mats, k=1.0, eye=None, re=0.06, seed=0, sq=(1, 1, 1), **kw):
    """C 를 둘러싼 방향들로 작은 꽃을 단다(수국·꽃다발)"""
    for i, d in enumerate(dirs):
        d = unit(d)
        p = np.asarray(C) + d * R0 * A(*sq)
        flower("%s%d_" % (name, i), p, d, n, line, wd, mats[i % len(mats)], phase=i * 37, jit=0.4, seed=seed + i, k=k, **dict(dict(cup=-0.15, ridge=0.012, ns=22, nt=13), **kw))
        if eye is not None:
            ball("%sE%d" % (name, i), p + d * 0.04 * k, re * k, eye, 10)


def fib(n, zmin=-1.0, front=0.35):
    """공 겉에 고르게 흩은 방향(앞쪽만)"""
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    a = np.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
    return D[(D[:, 1] < front) & (D[:, 2] > zmin)]
