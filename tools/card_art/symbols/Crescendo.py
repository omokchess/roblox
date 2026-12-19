# -*- coding: utf-8 -*-
"""크레셴도 — 작은 종에서 큰 종으로 커지며 줄지어 흔들리는 종 넷(한 들보에 매달림, 바닥 줄은 나란하고 어깨가 점점 높아진다)"""
import numpy as np
from gear import A, back, black, px, shot, stroke
from lib import OPT, RH, RW, ball, grid, lathe, mat, noise3, rot, spline, tube

OUT = [(1.00, 0.0), (1.005, 0.03), (0.965, 0.10), (0.90, 0.20), (0.885, 0.215), (0.885, 0.245), (0.855, 0.26), (0.845, 0.29), (0.845, 0.315), (0.80, 0.34),
       (0.70, 0.55), (0.635, 0.78), (0.60, 0.98), (0.612, 1.00), (0.612, 1.03), (0.585, 1.045), (0.585, 1.075), (0.597, 1.09), (0.592, 1.12), (0.565, 1.16),
       (0.50, 1.26), (0.40, 1.315), (0.24, 1.34), (0.001, 1.345)]
INN = [(1.00, 0.0), (0.95, -0.005), (0.86, 0.10), (0.76, 0.30), (0.66, 0.55), (0.56, 0.95), (0.40, 1.18), (0.001, 1.22)]


def bell(k, pivot, s, a, m, red=False):
    """종 하나: 몸통·속·용두(고리 셋)·추. pivot 은 매단 자리, a 는 흔들린 각"""
    bronze, dark, iron, ruby = m
    R = rot((0, 1, 0), a)
    o = A(*pivot)
    w = lambda p: (np.asarray(p, np.float64) * s - A(0, 0, 1.62 * s)) @ R.T + o
    off = A(0, 0, -1.62 * s) @ R.T + o
    for nm, prof, mt in (("B", OUT, bronze), ("I", INN, dark)):
        p = np.array(prof)
        if nm == "B":                                          # 손 자국이 남은 주물
            t = np.linspace(0, 1, 260)
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
            p = np.stack([np.interp(t * d[-1], d, p[:, 0]), np.interp(t * d[-1], d, p[:, 1])], -1)
        lathe("%s%d" % (nm, k), p * s, mt, n=160, at=off, R=R)
    for j, dx in enumerate((-0.17, 0.0, 0.17)):
        e = np.linspace(0, np.pi, 24)
        ln = (0.15, 0.15, 0.15)[j]
        lp = np.stack([dx * np.ones(24) * 0.6 + ln * np.cos(e), (-0.05, 0.0, 0.05)[j] + 0 * e, 1.31 + 0.27 * np.sin(e)], -1)
        tube("C%d_%d" % (k, j), w(lp), 0.052 * s, bronze, n=12)
    # 추: 종보다 늦게 따라온다
    Rc = rot((0, 1, 0), -a * 0.9)
    c = lambda p: w((np.asarray(p, np.float64) - A(0, 0, 1.18)) @ Rc.T + A(0, 0, 1.18))
    tube("R%d" % k, c([(0, 0, 1.18), (0, 0, 0.6), (0, 0, 0.12)]), [0.045 * s, 0.055 * s, 0.07 * s], iron, n=14)
    ball("K%d" % k, c((0, 0, 0.0)), 0.19 * s, ruby if red else iron, 26, sq=(1, 1, 1.12))
    tube("T%d" % k, c([(0, 0, -0.12), (0, 0, -0.22), (0, 0, -0.33)]), [0.085 * s, 0.07 * s, 0.085 * s], ruby if red else iron, n=14)
    return w


def build():
    OPT.update(el=-11, az=0, lens=75, sep=11.5, ground=False, fill=0.92, gamma=1.1, sky=1.0, amb=0.42, zj=0.02, line=0.95, crease=0.14)
    bronze = mat("Bronze", 0.66, 0.3, 0.75, hd=True, sep=0.95)
    dark = black("Inside", 0.8)
    iron = mat("Iron", 0.55, 0.4, 0.6, axis=(0, 0, 1), sep=0.8)
    ruby = mat("Ruby", 0.16, 0.35, axis=(0, 0, 1), red=True, sep=0.8)
    wood = mat("Wood", 0.62, 0.85, axis=(0.1, 1, 0.3), sep=0.95)
    strap = mat("Strap", 0.35, 0.4, 0.7, axis=(1, 0, 0), sep=0.8)
    spec = [(-1.36, -0.50, 0.335, 15), (-0.86, -0.25, 0.475, -15), (-0.14, 0.05, 0.685, 13), (0.92, 0.45, 0.985, -11)]
    zb = lambda x: 0.30 * x                                                              # 오른쪽으로 오르는 들보
    W = [bell(k, (x, y, zb(x) - 0.10), s, a, (bronze, dark, iron, ruby), k == 3) for k, (x, y, s, a) in enumerate(spec)]
    # 들보: 거칠게 켠 나무(가운데가 조금 처지고 마구리가 보인다)
    t = np.linspace(-1.95, 1.85, 140)
    e = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    sq = 1 / np.maximum(np.abs(np.cos(e)), np.abs(np.sin(e))) ** 0.86
    rows = []
    for x in t:
        hw = np.interp(x, [-1.95, 1.85], [0.085, 0.15])
        yy = np.interp(x, [-1.95, 1.85], [-0.60, 0.62])
        n = noise3(np.stack([np.full(80, x * 1.2), np.cos(e) * 3, np.sin(e) * 3], -1), 1, 3) * 0.10
        rows.append(np.stack([x + 0 * e, yy + hw * 1.1 * sq * np.cos(e) * (1 + n), zb(x) + hw * sq * np.sin(e) * (1 + n)], -1))
    P = np.array(rows)
    P = np.concatenate([P[:1].mean(1, keepdims=True) + 0.01 * (P[:1] - P[:1].mean(1, keepdims=True)), P, P[-1:].mean(1, keepdims=True) + 0.01 * (P[-1:] - P[-1:].mean(1, keepdims=True))])
    grid("Beam", P, wood, cu=True)
    for k, (x, y, s, a) in enumerate(spec):                                              # 들보를 감아 종을 무는 쇠띠
        hw = np.interp(x, [-1.95, 1.85], [0.085, 0.15])
        yy = np.interp(x, [-1.95, 1.85], [-0.60, 0.62])
        q = np.stack([x + 0 * e, yy + (hw * 1.1 + 0.02) * sq * np.cos(e), zb(x) + (hw + 0.02) * sq * np.sin(e) - 0.03 * (np.sin(e) < 0)], -1)
        wd = 0.10 * s + 0.03
        grid("Band%d" % k, np.stack([q * A(1, 1, 1) + A(-wd, 0, -0.3 * wd), q + A(wd, 0, 0.3 * wd)]), strap, cu=True, solid=0.02)
        tube("Hook%d" % k, [(x, y, zb(x) - hw + 0.01), (x, y, zb(x) - hw - 0.06), (x, y, zb(x) - 0.10 - 0.12 * s)], 0.05 * s + 0.01, strap, n=12)
    f = shot()
    # 흔들린 자국: 입술 양옆의 짧은 활 모양 획(뒤로 갈수록 굵고 많다)
    B = np.zeros((RH, RW))
    for k, (x, y, s, a) in enumerate(spec):
        o = A(x, y, zb(x) - 0.10)
        for sd in (-1, 1):
            for j in range((1, 1, 2, 3)[k]):
                g = np.radians(90 + a * 1.0 - sd * (np.degrees(np.arctan2(1.0, 1.55)) + 5.5 + 5.0 * j) + 0)
                r = (1.84 - 0.03 * j) * s
                sp = np.radians(np.linspace(-4.5 + j * 1.2, 4.5 - j * 1.2, 10))
                # 종 축에서 잰 각으로 활을 긋는다
                an = np.radians(a) * -1
                th = sd * (np.arctan2(1.0, 1.55) + np.radians(6 + 6.0 * j)) + sp * 0
                rr = np.linspace(r * 0.86, r * 1.02, 10)
                v = np.stack([np.sin(th + sp * 0.25) * rr, 0 * rr, -np.cos(th + sp * 0.25) * rr], -1) @ rot((0, 1, 0), a).T + o
                stroke(B, px(v), [1, 4 + 1.6 * k, 4 + 1.6 * k, 1])
    f["black"] = B * back(f)
    return f
