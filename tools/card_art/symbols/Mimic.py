# -*- coding: utf-8 -*-
"""모조 — 얼굴 없는 구체관절 목각 인형(실이 끊겨 주저앉아 늘어진 모습)"""
import numpy as np
from bloom import A, frame
from carve import box, cap, ell, sdf, smin
from gear import basis
from lib import OPT, ball, lathe, mat, spline, tube, unit


def build():
    OPT.update(el=15, az=0, lens=85, sep=11, fill=0.95, gamma=1.0, sky=0.85, amb=0.46, zj=0.02, crease=0.13, shadow=1.4)
    joint = mat("Joint", 0.22, 0.4, 0.2, axis=unit([0.2, 0.1, 1]), sep=0.75)
    pin = mat("Pin", 0.0, 1.0, hatch=False, line=0.4)
    thread = mat("Thread", 0.95, 0.8, hd=True, hatch=False, line=0.8, crease=False)
    shoe = mat("Shoe", 0.42, 0.5, red=True, axis=unit([0.2, 0.4, 1]), sep=0.8, crease=False)
    n = [0]

    def wood(ax):
        n[0] += 1
        return mat("Wood%d" % n[0], 0.74, 0.5, axis=unit(ax), sep=0.95, crease=False)

    def limb(nm, a, b, prof, flat=1.0, side=(0, -1, 0.2)):
        """깎아 만든 팔다리 토막: 양 끝이 둥글게 파여 공 관절을 문다"""
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        L = np.linalg.norm(b - a)
        R = basis((b - a) / L, side)
        s = np.linspace(0, 1, 60)
        r = np.interp(s, np.linspace(0, 1, len(prof)), prof)
        r = np.convolve(np.pad(r, 3, mode="edge"), np.ones(7) / 7, "valid")
        z = 0.09 + (L - 0.18) * s
        P = [(0.02, z[0] + 0.05), (r[0] * 0.8, z[0] + 0.015)] + list(zip(r, z)) + [(r[-1] * 0.8, z[-1] - 0.0 + 0.012), (0.02, z[-1] - 0.04)]
        lathe(nm, P, wood(b - a), n=64, at=a, R=R @ np.diag([1, flat, 1]))

    def ballj(nm, p, r):
        ball(nm, p, r, joint, 26)

    # 몸통: 골반 → 허리 공 → 가슴통. 앞으로 굽고 왼쪽으로 기울었다
    pel, wai, che, nec = A(0.05, 0.45, 0.42), A(0.03, 0.38, 0.92), A(-0.12, 0.18, 1.55), A(-0.30, -0.12, 2.22)
    Rp = basis(unit(wai - pel), (1, 0, 0.0))
    sdf("Pelvis", lambda P: smin(ell(P, (0, 0, 0.06), (0.50, 0.33, 0.27)), np.minimum(ell(P, (0.26, -0.05, -0.16), (0.25, 0.25, 0.26)), ell(P, (-0.26, -0.05, -0.16), (0.25, 0.25, 0.26))), 0.12), A(-0.6, -0.5, -0.55), A(0.6, 0.5, 0.45), 0.016, wood(wai - pel), R=Rp, at=pel)
    ballj("Waist", wai, 0.235)
    Rc = basis(unit(nec - wai), (1, 0, 0.16))
    def chest(P):
        z = P[:, 2]
        w = np.interp(z, [-0.50, -0.30, 0.05, 0.35, 0.55, 0.66], [0.26, 0.36, 0.50, 0.60, 0.46, 0.20])
        d = np.interp(z, [-0.50, -0.30, 0.05, 0.35, 0.55, 0.66], [0.20, 0.27, 0.35, 0.34, 0.25, 0.13])
        q = np.hypot(P[:, 0] / w, P[:, 1] / d)
        return np.maximum((q - 1) * d, np.maximum(z - 0.64, -0.48 - z)) * 0.8
    sdf("Chest", chest, A(-0.7, -0.5, -0.6), A(0.7, 0.5, 0.75), 0.016, wood(nec - wai), R=Rc, at=che,
        disp=lambda V: 0.018 * np.exp(-(V[:, 0] / 0.012) ** 2) * (V[:, 1] < 0))
    ballj("Neck", nec, 0.155)
    # 머리: 앞으로 떨군 매끈한 알. 얼굴이 있을 자리는 비고 나뭇결만 돈다
    hd = unit(A(-0.20, -0.80, 0.56))
    Rh = basis(hd, (1, 0, 0.30))
    hc = nec + hd * 0.52
    sdf("Head", lambda P: smin(ell(P, (0, 0, 0.12), (0.425, 0.46, 0.50)), ell(P, (0, -0.05, -0.20), (0.27, 0.29, 0.30)), 0.18), A(-0.6, -0.65, -0.6), A(0.6, 0.65, 0.75), 0.014, wood(Rh @ A(0.10, 0.45, 1)), R=Rh, at=hc)

    # 어깨·팔: 힘없이 늘어져 손등이 바닥에 닿는다
    ARM, FORE = [0.125, 0.165, 0.160, 0.135, 0.115], [0.115, 0.150, 0.135, 0.105, 0.085]
    THIGH, SHIN = [0.185, 0.235, 0.225, 0.185, 0.150], [0.140, 0.185, 0.175, 0.130, 0.100]
    S = lambda x, y, z: che + Rc @ A(x, y, z)
    shr, shl = S(0.70, 0.0, 0.36), S(-0.70, 0.0, 0.36)
    for nm, sh, el, wr, hand, sg in (("R", shr, A(1.08, 0.18, 1.12), A(1.48, -0.18, 0.42), A(1.78, -0.45, 0.14), 1), ("L", shl, A(-1.28, 0.10, 1.12), A(-1.58, -0.32, 0.42), A(-1.86, -0.58, 0.14), -1)):
        ballj("Sh" + nm, sh, 0.185)
        ballj("El" + nm, el, 0.135)
        ballj("Wr" + nm, wr, 0.100)
        limb("Ua" + nm, sh, el, ARM)
        limb("Fa" + nm, el, wr, FORE)
        # 손: 나무 벙어리손(엄지 하나 + 붙은 네 손가락, 사이는 톱으로 판 골)
        Rw = basis(unit(hand - wr + A(0.12 * sg, -0.10, -0.02)), A(0.3 * sg, 0.2, 1))
        def fh(P, sg=sg):
            y = P[:, 1] * 1.0
            palm = box(P, (0.065, 0.155, 0.16), 0.06, (0.0, 0, 0.20))
            fing = np.minimum.reduce([cap(P, (0.0, yy, 0.32), (0.10, yy * 1.12, 0.32 + ln), 0.048, 0.034) for yy, ln in ((-0.115, 0.20), (-0.04, 0.27), (0.04, 0.26), (0.115, 0.19))])
            th = cap(P, (0.0, -0.13 * sg, 0.14), (0.05, -0.28 * sg, 0.32), 0.052, 0.036)
            return smin(smin(palm, fing, 0.03), th, 0.04)
        sdf("Hd" + nm, fh, A(-0.15, -0.40, 0.0), A(0.28, 0.40, 0.70), 0.0095, wood(Rw[:, 2]), R=Rw, at=wr)
    # 다리: 왼쪽은 뻗고 오른쪽은 무릎을 세웠다
    hr, hl = pel + A(0.30, -0.20, -0.14), pel + A(-0.28, -0.20, -0.14)
    for nm, hp, kn, an, toe in (("R", hr, A(0.88, -0.95, 1.02), A(0.98, -1.55, 0.22), A(1.18, -2.25, 0.10)), ("L", hl, A(-0.95, -0.85, 0.52), A(-1.85, -1.50, 0.24), A(-2.20, -1.78, 0.72))):
        ballj("Hp" + nm, hp, 0.215)
        ballj("Kn" + nm, kn, 0.170)
        ballj("An" + nm, an, 0.120)
        limb("Th" + nm, hp, kn, THIGH)
        limb("Sn" + nm, kn, an, SHIN)
        u = unit(toe - an)
        Rf = basis(u, (0, 0.2, 1.0) if nm == "R" else (-0.6, -0.5, 0.0))
        ff = lambda P: np.maximum(smin(ell(P, (-0.02, 0, 0.0), (0.13, 0.14, 0.20)), ell(P, (-0.05, 0, 0.32), (0.10, 0.19, 0.34)), 0.12), -0.115 - P[:, 0]) if nm == "R" else smin(ell(P, (-0.02, 0, 0.0), (0.13, 0.14, 0.20)), ell(P, (0.03, 0, 0.32), (0.10, 0.19, 0.34)), 0.12)
        sdf("Ft" + nm, ff, A(-0.25, -0.3, -0.3), A(0.25, 0.3, 0.8), 0.0125, shoe, R=Rf, at=an + A(0, 0, -0.03))
    # 관절 못
    for k, p in enumerate((shr + A(0.05, -0.175, 0.03), shl + A(-0.02, -0.18, 0.03))):
        ball("Pn%d" % k, p, 0.035, pin, 10, sq=(1, 0.6, 1))
    # 끊긴 실: 손목에 동여맨 매듭과 바닥에 늘어진 끝
    wr, fa = A(1.48, -0.18, 0.42), unit(A(1.48, -0.18, 0.42) - A(1.08, 0.18, 1.12))
    R = frame(-fa)
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    for k in range(3):
        c = wr - fa * (0.17 + 0.05 * k)
        tube("Tie%d" % k, c + 0.115 * (np.cos(a)[:, None] * R[:, 0] + np.sin(a)[:, None] * R[:, 1]), 0.030, thread, closed=True, n=8)
    k0 = wr - fa * 0.22 + A(0.06, -0.12, 0.02)
    tube("St", spline([k0, k0 + A(0.16, -0.06, 0.10), k0 + A(0.42, -0.10, -0.12), (2.10, -0.42, 0.04), (2.30, -0.80, 0.03), (1.95, -1.05, 0.03), (2.05, -1.35, 0.03), (2.45, -1.30, 0.03)], 160), 0.028, thread, n=8)
