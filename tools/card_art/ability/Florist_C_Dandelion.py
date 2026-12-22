# -*- coding: utf-8 -*-
"""민들레 — 씨앗 솜털 공, 오른쪽 위가 바람에 헐려 갓털 단 씨앗 몇이 날아간다(꽃가루를 걸 때마다 멀리 있는 아군에게 가 닿는다).
솜털은 메시로 빚으면 윤곽이 뭉쳐 까매지므로, 줄기·잎만 찍고 갓털은 화면에 펜 획으로 뒤에서 앞으로 긋는다(앞 것이 뒤 것을 가림)."""
import numpy as np
from bloom import frame, sheet
from gear import back, px, shot, stroke
from lib import OPT, RH, RW, ball, mat, spline, tube
from props import A, unit

C, R0 = A(-0.45, 0, 3.05), 1.12


def disc(M, c, r):
    """뒤에 그은 획을 원만큼 지운다"""
    y, x = np.mgrid[0:RH, 0:RW]
    M[(x - c[0]) ** 2 + (y - c[1]) ** 2 < r * r] = 0


def tuft(B, tip, d, r, n, w, rng, clear=True, open_=0.42):
    """갓털 하나: tip 에서 d 를 축으로 우산살처럼 벌어진 털 n 가닥"""
    F = frame(d)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 6)
    ends = tip + (np.stack([np.cos(a), np.sin(a), 0 * a + open_], -1) * r * rng.uniform(0.86, 1.08, (n, 1))) @ F.T
    c, e = px(tip)[0], px(ends)
    if clear:
        disc(B, e.mean(0), np.linalg.norm(e - e.mean(0), axis=1).mean() * 0.92)
    for q in e:
        stroke(B, np.array([c, (c + q) / 2, q]), [w, w * 0.8, w * 0.45])
    stroke(B, np.array([c + (-3, 0), c + (3, 0)]), [w * 1.8, w * 1.8])


def build():
    OPT.update(el=8, az=0, lens=80, sep=11, ground=False, sun=2.6, amb=0.6, sky=0.6, gamma=1.1, zj=0.02, fill=0.94,
               frame=[(-1.95, 0, 0.12), (2.05, 0, 0.12), (-1.95, 0, 4.42), (2.05, 0, 4.42)])
    stalk = mat("Stalk", 0.72, 0.7, hd=True, sep=0.9)
    core = mat("Core", 0.22, 0.9, axis=(0, 0, 1), sep=0.8)
    leaf = mat("Leaf", 0.42, 0.5, hd=True, sep=0.9, crease=False)
    mid = mat("Mid", 0.95, 0.8, hatch=False, line=0.5)
    tube("Stem", spline([(-0.05, 0, 0.42), (0.02, 0, 1.1), (-0.10, 0, 1.9), (-0.38, 0, 2.6), C - A(0, 0, 0.18)], 70), np.linspace(0.095, 0.075, 70), stalk, n=20, hd="v")
    ball("Core", C, 0.20, core, 24, sq=(1, 1, 0.8))
    # 밑동의 톱니 잎 다섯(민들레 잎: 뾰족한 갈래가 뒤로 젖는다)
    LW = [0.06, 0.12, 0.22, 0.34, 0.36, 0.24, 0.02]
    for k, (pts, up) in enumerate((([(-0.05, 0.1, 0.45), (-0.65, 0.1, 0.95), (-1.25, 0.1, 1.12), (-1.72, 0.1, 0.80)], (0.2, -0.8, 0.8)),
                                   ([(0.0, 0.1, 0.45), (0.60, 0.1, 1.05), (1.20, 0.1, 1.30), (1.78, 0.1, 1.05)], (-0.2, -0.8, 0.8)),
                                   ([(-0.05, -0.1, 0.45), (-0.45, -0.3, 0.62), (-0.95, -0.4, 0.62), (-1.35, -0.5, 0.42)], (0.1, -0.7, 1)),
                                   ([(0.0, -0.1, 0.45), (0.45, -0.3, 0.66), (0.98, -0.4, 0.70), (1.45, -0.5, 0.48)], (-0.1, -0.7, 1)))):
        sheet("Lf%d" % k, pts, up, LW, leaf, cup=0.18, vein=34, ridge=0.012, saw=0.62, nsaw=6, seed=k, ns=150, nt=45, solid=0.02)
        c = spline(pts, 60)
        T = unit(np.gradient(c, axis=0))
        N = np.cross(unit(np.cross(T, np.broadcast_to(A(*up), T.shape))), T)
        tube("Md%d" % k, c + N * 0.035, np.linspace(0.035, 0.008, 60), mid, n=8)
    f = shot()

    rng = np.random.default_rng(5)
    B = np.zeros((RH, RW))
    # 공: 고르게 흩은 방향(피보나치) 중 오른쪽 위가 헐렸다. 뒤에서 앞으로
    n = 92
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    a = np.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
    gone = (D @ unit(A(0.80, -0.35, 0.62)) > 0.70) | (D[:, 2] < -0.93)
    D = D[~gone]
    for d in D[np.argsort(-D[:, 1])]:                                        # y 큰 것(뒤) 먼저
        tip = C + d * R0 * 0.78
        g = px(np.stack([C + d * 0.18, tip]))
        if d[1] > -0.75:                                                     # 정면으로 선 자루는 점이라 생략
            stroke(B, g, [3.5, 3.5])
        tuft(B, tip, d, 0.36, 15, 5.0, rng)
    # 날아가는 씨앗: 자리·기울기·크기는 손으로
    for (x, zz), tilt, k in (((0.95, 3.62), 38, 1.15), ((1.55, 4.02), 55, 1.0), ((1.72, 3.10), 20, 1.05), ((1.10, 2.62), 64, 0.85)):
        d = A(np.sin(np.radians(tilt)), -0.25, np.cos(np.radians(tilt)))
        d = unit(d)
        tip = A(x, 0, zz)
        s = tip - d * 0.62 * k
        stroke(B, px(np.stack([tip, (tip + s) / 2 + A(0.02, 0, -0.01), s])), [5, 5, 6])
        stroke(B, px(np.stack([s, s - d * 0.09 * k, s - d * 0.20 * k])), [7, 21 * k, 5])   # 씨
        tuft(B, tip, d, 0.34 * k, 15, 6.0, rng, clear=False, open_=0.55)
    f["black"] = B * back(f)
    return f
