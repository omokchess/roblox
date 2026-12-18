# -*- coding: utf-8 -*-
"""
hq_Bouquet.py — 꽃집 주인(플로리스트) 무기 '꽃다발'(2026-12-16) — 테마 "피로 물든 화원": 서향(Daphne)·붓꽃(Iris)·털부처꽃(Lythrum) + 검붉은 장미.
약병 자리 그대로(던지기 모션 공유): Main 오른손 — 쥐는 줄기 y -0.45~0.35, 꽃 덩어리 y 0.4~1.45, 폭 약 1.0(멀리서 읽히게 꽃을 크게).
  Off 왼손 — 붓꽃 한 송이(긴 줄기 + 칼잎 + 리본 매듭), y -0.3~1.1.
꽃잎은 얇게 휜 판(petal: 길 따라 휘는 가운데 줄 + 오목·물결 + 두께), 공 아님.
묶음: Leaf(줄기·잎·꽃받침) · Wrap(상아 포장지·진주 핀) · Crimson(장미·리본·핏방울) · Pink(서향) · Violet(붓꽃·털부처꽃) · Pollen(붓꽃 수염)
"""
import math

from mathutils import Vector

TAU = 2 * math.pi
FALL = [(0.0, 0.16), (0.3, 0.3), (0.55, 0.85), (0.8, 1.0), (0.94, 0.75), (1.0, 0.35)]
STANDARD = [(0.0, 0.2), (0.35, 0.62), (0.7, 1.0), (0.92, 0.78), (1.0, 0.32)]
ROSE = [(0.0, 0.35), (0.3, 0.8), (0.65, 1.0), (0.88, 0.88), (1.0, 0.5)]
LEAF = [(0.0, 0.12), (0.3, 0.9), (0.55, 1.0), (0.85, 0.5), (1.0, 0.04)]
SEPAL = [(0.0, 0.5), (0.4, 0.55), (1.0, 0.04)]
SWORD = [(0.0, 0.55), (0.2, 1.0), (0.75, 0.85), (1.0, 0.03)]


def V(x, y, z):
    return Vector((x, y, z))


def frame(a):
    a = Vector(a).normalized()
    ref = V(0, 0, 1) if abs(a.z) < 0.9 else V(1, 0, 0)
    u = a.cross(ref).normalized()
    return a, u, a.cross(u)


class Kit:
    """무기 공간 Vector 로 짓는 꽃 도구(H 를 쥔다)."""

    def __init__(self, H):
        self.H = H

    def P(self, p):
        return self.H.R(p.x, p.y, p.z)

    def petal(self, name, mat, base, a, radial, L, hw, wtab, th0, th1, bend=0.0, cup=0.0, vfold=0.0, ruffle=0.0,
              nt=6, ns=5, solid=0.01, sub=1, lift=0.0):
        """꽃잎·잎 한 장: 가운데 줄은 base 에서 축 a 와 바깥 radial 이 이루는 면 안에서 각 th0→th1(+bend t²)로 휜다.
        hw = 반나비(표 wtab 로 길이 따라), cup > 0 = 안(위)쪽으로 오목, vfold = 잎맥 접힘, ruffle = 가장자리 물결.
        돌려주는 것: 가운데 줄 [(점, 안쪽 법선)]."""
        side = a.cross(radial).normalized()
        rows, spine, P, dt = [], [], base.copy(), 1.0 / (nt - 1)
        for i in range(nt):
            t = i * dt
            th = th0 + (th1 - th0) * t + bend * t * t
            n = a * math.sin(th) - radial * math.cos(th)
            w = hw * self.H.O.interp(wtab, t)
            row = []
            for j in range(ns):
                s = -1 + 2 * j / (ns - 1)
                wave = ruffle * w * s * s * math.sin(t * 9.0 + (1.7 if s > 0 else 0.0))
                row.append(self.P(P + side * (s * w) + n * (cup * w * s * s + vfold * w * abs(s) + wave + lift * t * t)))
            rows.append(row)
            spine.append((P.copy(), n))
            if i < nt - 1:
                tm = t + dt / 2
                thm = th0 + (th1 - th0) * tm + bend * tm * tm
                P = P + (a * math.cos(thm) + radial * math.sin(thm)) * (L * dt)
        self.H.mesh(name, mat, rows, False, None, None, sub, solid)
        return spine

    def tube(self, name, mat, pts, r, seg=6, sub=1, round_start=True):
        self.H.tube(name, mat, [self.P(p) for p in pts], r, seg, sub, round_start)

    def blob(self, name, mat, c, axis, r, h, seg=10, sub=1):
        """작은 알(봉오리·매듭·구슬) — 축 axis 로 반지름 r, 길이 2h."""
        self.H.lathe(name, mat, [(0.0, -h), (r * 0.7, -h * 0.75), (r, -h * 0.1), (r * 0.8, h * 0.5), (r * 0.35, h * 0.9), (0.0, h)],
                     seg, sub, base=tuple(c), axis=tuple(Vector(axis).normalized()))

    # ── 꽃 ──
    def rose(self, tag, c, axis, S, spin=0.0, stem_to=None):
        a, u, v = frame(axis)
        c = Vector(c)
        # 가운데: 돌돌 말린 꽃잎 한 장(2.3 바퀴 나선) — 위에서 보면 장미 소용돌이
        turns, npt = 2.3, 24
        rows = []
        for h in (0.0, 0.4, 0.75, 1.0):
            row = []
            for k in range(npt):
                f = k / (npt - 1)
                ph = spin + f * turns * TAU
                rr = (0.03 + 0.3 * f) * S * (0.7 + 0.3 * h) * (1 + 0.12 * h * h * f)
                y = -0.38 * S + h * (0.42 + 0.06 * f) * S
                row.append(self.P(c + (u * math.cos(ph) + v * math.sin(ph)) * rr + a * y))
            rows.append(row)
        self.H.mesh("RoseHeart%s" % tag, "Crimson", rows, False, None, None, 1, 0.01)
        layers = [(5, 0.2, 0.9, 0.46, 0.25, 0.5, 0.25, 0.7, 5),
                  (5, 0.27, 1.0, 0.56, 0.75, 1.05, 0.55, 0.38, 6)]
        for li, (n, r0, L, hw, th0, th1, bend, cup, nt) in enumerate(layers):
            for i in range(n):
                ang = spin + TAU * i / n + li * 0.7
                radial = u * math.cos(ang) + v * math.sin(ang)
                self.petal("Rose%s" % tag, "Crimson", c + radial * (r0 * S) - a * (0.38 * S), a, radial, L * S, hw * S, ROSE,
                           th0, th1, bend, cup, nt=nt, ns=4, solid=0.01)
        for i in range(5):
            ang = spin + TAU * (i + 0.5) / 5
            radial = u * math.cos(ang) + v * math.sin(ang)
            self.petal("Sepal%s" % tag, "Leaf", c + radial * (0.2 * S) - a * (0.42 * S), a, radial, 0.55 * S, 0.1 * S, SEPAL,
                       1.7, 2.3, 0.0, 0.3, nt=4, ns=3, solid=0.008)
        self.blob("Hip%s" % tag, "Leaf", c - a * (0.5 * S), a, 0.17 * S, 0.14 * S)
        if stem_to is not None:
            self.tube("Stem%s" % tag, "Leaf", [c - a * (0.55 * S), c - a * (0.55 * S + 0.12), Vector(stem_to)], 0.022)

    def iris(self, tag, c, axis, S, spin=0.0, stem_to=None):
        a, u, v = frame(axis)
        c = Vector(c)
        for i in range(3):
            ang = spin + TAU * i / 3
            radial = u * math.cos(ang) + v * math.sin(ang)
            spine = self.petal("Fall%s" % tag, "Violet", c + radial * (0.05 * S), a, radial, 1.05 * S, 0.33 * S, FALL,
                               0.3, 2.25, 0.0, -0.22, ruffle=0.22, nt=8, ns=5, solid=0.011)
            beard = [p + n * (0.018 * S) for p, n in spine[1:5]]
            self.tube("Beard%s" % tag, "Pollen", beard, lambda t: 0.032 * S * (1 - 0.6 * t), 6, 1)
            self.petal("Style%s" % tag, "Violet", c + a * (0.06 * S) + radial * (0.03 * S), a, radial, 0.5 * S, 0.11 * S, STANDARD,
                       0.55, 1.35, 0.0, 0.5, nt=4, ns=3, solid=0.009)
            rs = u * math.cos(ang + TAU / 6) + v * math.sin(ang + TAU / 6)
            self.petal("Standard%s" % tag, "Violet", c + rs * (0.04 * S), a, rs, 0.95 * S, 0.29 * S, STANDARD,
                       0.28, -0.28, -0.1, 0.5, ruffle=0.3, nt=7, ns=5, solid=0.011)
        for k in (0, 1):
            rb = u * math.cos(spin + 0.6 + math.pi * k) + v * math.sin(spin + 0.6 + math.pi * k)
            self.petal("Spathe%s" % tag, "Leaf", c - a * (0.42 * S) + rb * (0.04 * S), a, rb, 0.48 * S, 0.12 * S, SEPAL,
                       0.18, 0.32, 0.0, 0.7, nt=4, ns=3, solid=0.008)
        self.blob("Ovary%s" % tag, "Leaf", c - a * (0.16 * S), a, 0.08 * S, 0.2 * S)
        if stem_to is not None:
            self.tube("Stem%s" % tag, "Leaf", [c - a * (0.3 * S), c - a * (0.3 * S + 0.15), Vector(stem_to)], 0.022)

    def daphne(self, tag, c, axis, Rc, spin=0.0, stem_to=None):
        """서향: 네 갈래 별 모양 작은 꽃(대롱 + 꽃잎 넷)이 둥근 머리로 모임 + 아래 반들한 잎 넷."""
        a, u, v = frame(axis)
        c = Vector(c)
        dirs = [a] + [(a * math.cos(el) + (u * math.cos(az) + v * math.sin(az)) * math.sin(el)).normalized()
                      for el, n, ph in ((0.6, 5, 0.3), (1.1, 7, 0.0)) for az in [spin + ph + TAU * k / n for k in range(n)]]
        for k, d in enumerate(dirs):
            p = c + d * Rc
            _, du, dv = frame(d)
            rot = 0.4 * k
            rings = []
            for rad, lift in ((0.0, -0.004), (0.45, 0.004), (1.0, 0.0)):
                ring = []
                for m in range(16):
                    ang = rot + TAU * m / 16
                    petal_r = 0.014 + 0.038 * abs(math.cos(2 * (ang - rot))) ** 0.8
                    rr = 0.011 if rad == 0.0 else 0.011 + (petal_r - 0.011) * rad
                    ring.append(self.P(p + (du * math.cos(ang) + dv * math.sin(ang)) * rr + d * lift))
                rings.append(ring)
            self.H.mesh("Floret%s" % tag, "Pink", rings, True, self.P(p - d * 0.006), None, 0, 0.007)
            self.H.lathe("Tube%s" % tag, "Pink", [(0.016, 0.0), (0.013, 0.05), (0.008, 0.09)], 6, 0, base=tuple(p), axis=tuple(-d))
        for i in range(4):
            ang = spin + TAU * (i + 0.5) / 4
            radial = u * math.cos(ang) + v * math.sin(ang)
            self.petal("DLeaf%s" % tag, "Leaf", c - a * (Rc * 0.5) + radial * (Rc * 0.4), a, radial, Rc * 2.6, Rc * 0.42, LEAF,
                       1.2, 1.75, 0.0, 0.0, vfold=0.28, nt=5, ns=3, solid=0.008)
        if stem_to is not None:
            self.tube("DStem%s" % tag, "Leaf", [c - a * (Rc * 0.5), c - a * (Rc * 0.5 + 0.12), Vector(stem_to)], 0.02)

    def lythrum(self, tag, base, tip, nwh=8):
        """털부처꽃: 곧은 이삭 — 마디마다 넷씩 여섯 갈래 자주 꽃, 위는 봉오리."""
        base, tip = Vector(base), Vector(tip)
        a, u, v = frame(tip - base)
        self.tube("LStem%s" % tag, "Leaf", [base - a * 0.3, base, tip], 0.013)
        for k in range(nwh):
            t = 0.04 + 0.78 * k / (nwh - 1)
            p = base.lerp(tip, t)
            size = 0.04 * (1 - 0.45 * t)
            for m in range(4):
                ang = m * TAU / 4 + k * 0.75
                radial = u * math.cos(ang) + v * math.sin(ang)
                fd = (radial * 0.8 + a * 0.6).normalized()
                q = p + radial * 0.022
                _, fu, fv = frame(fd)
                outline = [self.P(q + fd * 0.004 + (fu * math.cos(ang + TAU * j / 12) + fv * math.sin(ang + TAU * j / 12)) * (size if j % 2 == 0 else size * 0.42)) for j in range(12)]
                inner = [self.P(q + (fu * math.cos(ang + TAU * j / 12) + fv * math.sin(ang + TAU * j / 12)) * 0.007) for j in range(12)]
                self.H.mesh("LFloret%s" % tag, "Violet", [inner, outline], True, self.P(q - fd * 0.003), None, 0, 0.006)
        for k in range(5):
            t = 0.86 + 0.032 * k
            p = base.lerp(tip, t)
            ang = k * 2.1
            radial = u * math.cos(ang) + v * math.sin(ang)
            self.blob("LBud%s" % tag, "Violet", p + radial * (0.016 * (1 - k / 6)), a, 0.016 * (1 - k / 7), 0.024, 8, 0)
        self.blob("LTip%s" % tag, "Violet", tip, a, 0.012, 0.03, 8, 0)

    def bow(self, tag, K, scale, front=V(0, 0, -1), tails=True):
        """리본 나비매듭: 고리 둘 + 꼬리 둘 + 가운데 매듭. 리본 나비는 front(앞) 방향으로 선다."""
        H = self.H
        K = Vector(K)
        zf = front.normalized()
        sec = [(0.034 * scale, 0.0), (0.03 * scale, 0.006), (-0.03 * scale, 0.006), (-0.034 * scale, 0.0), (-0.03 * scale, -0.006), (0.03 * scale, -0.006)]
        for sx in (1, -1):
            ex = V(sx, 0.38, 0).normalized()
            ey = V(-0.38 * sx, 1, 0).normalized()
            st = []
            for i in range(15):
                b = TAU * i / 14
                c = K + (ex * (1 - math.cos(b)) * 0.085 + ey * math.sin(b) * 0.045 * sx) * scale
                tan = (ex * math.sin(b) * 0.085 + ey * math.cos(b) * 0.045 * sx).normalized()
                st.append((self.P(c), tuple(zf), tuple(tan.cross(zf).normalized()), sec))
            H.sweep("Loop%s" % tag, "Crimson", st, 1)
            if tails:
                tp = [K, K + V(sx * 0.04, -0.07, 0.0) * scale, K + V(sx * 0.1, -0.15, 0.015) * scale, K + V(sx * 0.17, -0.2, 0.03) * scale]
                st = []
                for i, c in enumerate(tp):
                    tan = (tp[min(i + 1, 3)] - tp[max(i - 1, 0)]).normalized()
                    wd = tan.cross(zf).normalized()
                    st.append((self.P(c), tuple(wd), tuple(zf), [(x, y) for x, y in sec]))
                H.sweep("Tail%s" % tag, "Crimson", st, 1)
        self.blob("Knot%s" % tag, "Crimson", K + zf * (0.01 * scale), zf, 0.04 * scale, 0.03 * scale)


# ═════════════════════════════ 꽃다발(오른손) ═════════════════════════════

def wrap_r(y, phi, h, phi0):
    base = Kit.O.interp([(0.16, 0.125), (0.26, 0.15), (0.38, 0.22), (0.5, 0.31), (0.62, 0.4), (0.78, 0.49)], y)
    return base * (1 + 0.07 * math.sin(9 * phi) * h ** 1.5) * (1 + 0.035 * (phi - phi0) / (TAU + 0.7))


def wrap_top(phi):
    return 0.66 + 0.1 * max(0.0, math.sin(phi)) + 0.07 * (0.5 + 0.5 * math.cos(5 * phi))


def wrap_point(phi, h, phi0, out=0.0):
    y = 0.16 + (wrap_top(phi) - 0.16) * h
    r = wrap_r(y, phi, h, phi0) + out
    return V(r * math.cos(phi), y, r * math.sin(phi))


def bouquet(H, K):
    # ── 손잡이: 묶은 줄기 + 비스듬히 감은 검붉은 리본(지붕 기와처럼 겹침) + 진주 핀 ──
    H.lathe("Core", "Crimson", [(0.0, -0.37), (0.085, -0.37), (0.095, -0.34), (0.095, 0.2), (0.0, 0.2)], 12, 0)
    st, n = [], 140
    for i in range(n + 1):
        t = i / n
        al = t * 8.5 * TAU
        y = -0.35 + 0.55 * t
        rad = V(math.cos(al), 0, math.sin(al))
        tan = V(-math.sin(al) * 0.1 * 8.5 * TAU, 0.55, math.cos(al) * 0.1 * 8.5 * TAU).normalized()
        wd = rad.cross(tan).normalized()
        e = 0.005
        st.append((K.P(V(0, y, 0) + rad * 0.1), tuple(wd), tuple(rad), [(0.036, 0.003 + e), (-0.036, 0.003 - e), (-0.036, -0.003 - e), (0.036, -0.003 + e)]))
    H.sweep("RibbonWrap", "Crimson", st, 0)
    for i, y in enumerate((-0.28, -0.14, 0.0, 0.14)):
        for ang in (math.pi / 2, math.pi / 2 + 1.0, math.pi / 2 - 1.0):
            d = V(math.cos(ang), 0, math.sin(ang))
            K.blob("Pearl", "Wrap", V(0, y, 0) + d * 0.112, d, 0.019, 0.017, 10, 1)
    # 아래로 삐죽 나온 줄기 끝(장미 줄기엔 가시)
    for k in range(7):
        ang = TAU * k / 7 + 0.3
        d = V(math.cos(ang), 0, math.sin(ang))
        top, bot = V(0, -0.3, 0) + d * 0.05, V(0, -0.56 + 0.025 * (k % 3), 0) + d * 0.085
        K.tube("StemEnd", "Leaf", [top, top.lerp(bot, 0.5), bot], 0.021, 7, 1, False)
        if k % 2 == 0:
            p = top.lerp(bot, 0.72)
            H.lathe("Thorn", "Leaf", [(0.013, 0.0), (0.006, 0.02), (0.0, 0.038)], 6, 0, base=tuple(p), axis=tuple((d * 1.0 + V(0, -0.5, 0)).normalized()))

    # ── 포장지(상아색, 주름 + 뾰족한 위끝, 한 바퀴 넘게 겹쳐 감음) + 리본 띠·나비매듭 ──
    phi0 = -0.25
    angs = [phi0 + (TAU + 0.7) * i / 44 for i in range(45)]
    rows = [[K.P(wrap_point(phi, h, phi0)) for phi in angs] for h in (0.0, 0.08, 0.2, 0.34, 0.5, 0.66, 0.8, 0.92, 1.0)]
    H.mesh("Paper", "Wrap", rows, False, None, None, 1, 0.012)
    # 위끝에서 흘러내린 핏방울
    for phi, ln in ((0.9, 0.2), (2.2, 0.13), (3.4, 0.24), (4.5, 0.16), (5.6, 0.1), (-0.9, 0.19)):
        top_y = wrap_top(phi)
        pts = []
        for k in range(7):
            h = 1.0 - (ln / (top_y - 0.16)) * k / 6 - 0.02
            pts.append(wrap_point(phi + 0.01 * math.sin(k), h, phi0, out=0.012))
        K.tube("Drip", "Crimson", pts, lambda t: 0.011 - 0.004 * t + 0.009 * max(0.0, (t - 0.82) / 0.18), 5, 1)
    H.lathe("Band", "Crimson", [(0.13, 0.17), (0.142, 0.18), (0.145, 0.24), (0.135, 0.25)], 20, 1)
    K.bow("Main", V(0, 0.215, -0.15), 1.25)

    # ── 안을 채우는 잎 덤불 + 꽃 ──
    H.lathe("Filler", "Leaf", [(0.0, 0.42), (0.3, 0.48), (0.36, 0.58), (0.3, 0.66), (0.16, 0.71), (0.0, 0.72)], 14, 1)
    hub = V(0, 0.45, 0)
    K.rose("A", V(0.0, 0.86, -0.2), V(0, 0.75, -0.66), 0.2, 0.2, hub)
    K.rose("B", V(-0.3, 0.8, -0.05), V(-0.62, 0.75, -0.2), 0.16, 1.1, hub)
    K.rose("C", V(0.26, 1.0, 0.12), V(0.45, 0.85, 0.25), 0.15, 2.0, hub)
    K.iris("A", V(-0.16, 1.16, 0.1), V(-0.25, 1, 0.1), 0.25, 0.4, hub)
    K.iris("B", V(0.38, 0.84, -0.14), V(0.75, 0.62, -0.25), 0.21, 1.3, hub)
    K.daphne("A", V(0.14, 1.1, -0.1), V(0.15, 1, -0.4), 0.1, 0.0, hub)
    K.daphne("B", V(-0.36, 0.95, -0.25), V(-0.6, 0.6, -0.55), 0.095, 0.5, hub)
    K.daphne("C", V(0.04, 1.02, 0.3), V(0.0, 0.7, 0.7), 0.09, 1.0, hub)
    K.lythrum("A", V(-0.02, 1.0, 0.26), V(-0.08, 1.46, 0.34))
    K.lythrum("B", V(0.2, 1.02, 0.26), V(0.34, 1.4, 0.36))
    K.lythrum("C", V(-0.3, 0.98, 0.22), V(-0.46, 1.34, 0.3))
    # 가장자리로 뻗은 잎
    for k, (ang, tilt, ln) in enumerate(((0.3, 1.2, 0.36), (1.4, 1.1, 0.32), (2.5, 1.25, 0.38), (3.3, 1.15, 0.3), (4.3, 1.2, 0.36), (5.3, 1.1, 0.34), (6.0, 1.3, 0.3),
                                           (0.9, 0.55, 0.3), (2.0, 0.6, 0.28), (3.8, 0.5, 0.3), (4.9, 0.6, 0.28), (5.75, 0.45, 0.26))):
        radial = V(math.cos(ang), 0, math.sin(ang))
        K.petal("Leaf", "Leaf", V(0, 0.62, 0) + radial * 0.3, V(0, 1, 0), radial, ln, 0.075, LEAF, tilt - 0.35, tilt + 0.2, 0.0, 0.0,
                vfold=0.28, nt=6, ns=3, solid=0.009)


# ═════════════════════════════ 붓꽃 한 송이(왼손) ═════════════════════════════

def single_iris(H, K):
    K.tube("Stem", "Leaf", [V(0, -0.33, 0), V(0.0, 0.0, 0.0), V(0.01, 0.4, -0.01), V(0.0, 0.74, -0.03)], 0.026, 8, 1)
    K.iris("Off", V(0, 0.86, -0.05), V(0, 1, -0.18), 0.32, 0.5)
    K.tube("BudStem", "Leaf", [V(0.0, 0.5, -0.02), V(0.06, 0.62, 0.0), V(0.1, 0.76, 0.03)], 0.016, 6, 1)
    K.blob("Bud", "Violet", V(0.115, 0.86, 0.045), V(0.15, 1, 0.12), 0.034, 0.1, 10, 1)
    K.petal("BudSheath", "Leaf", V(0.1, 0.74, 0.03), V(0.15, 1, 0.12).normalized(), V(1, 0, 0), 0.14, 0.035, SEPAL, 0.1, 0.0, 0.0, 0.8, nt=4, ns=3, solid=0.008)
    K.petal("Sword", "Leaf", V(0.02, -0.08, 0.01), V(0, 1, 0), V(1, 0, 0.2).normalized(), 0.72, 0.05, SWORD, 0.1, 0.32, 0.0, 0.0,
            vfold=0.18, nt=7, ns=3, solid=0.009)
    K.petal("Sword", "Leaf", V(-0.02, 0.05, 0.0), V(0, 1, 0), V(-1, 0, -0.3).normalized(), 0.5, 0.04, SWORD, 0.12, 0.42, 0.0, 0.0,
            vfold=0.18, nt=6, ns=3, solid=0.009)
    H.lathe("Tie", "Crimson", [(0.024, 0.27), (0.036, 0.28), (0.038, 0.33), (0.026, 0.34)], 14, 1)
    K.bow("Off", V(0, 0.305, -0.045), 0.7)


def build(H):
    Kit.O = H.O
    H.flat("Leaf", (52, 86, 50), 0.55)
    H.flat("Wrap", (236, 226, 210), 0.8)
    H.flat("Crimson", (122, 14, 26), 0.45)
    H.flat("Pink", (240, 150, 190), 0.6)
    H.flat("Violet", (110, 52, 150), 0.55)
    H.flat("Pollen", (240, 196, 60), 0.7)
    K = Kit(H)
    H.piece("Bouquet", "Main")
    bouquet(H, K)
    H.piece("Bouquet", "Off")
    single_iris(H, K)
