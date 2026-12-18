# -*- coding: utf-8 -*-
"""
hq_PilgrimNails — 월 필그림 순례자의 못 고급판(2026-12-17, 아트). 옛 build_weapons.nail()/pilgrim() 치수 그대로(모션이 그 값으로 계산됨).
  거꾸로(얼음송곳) 쥐는 대장간 못 한 쌍. 원점 = 주먹 가운데, 머리 = -Y(주먹 위), 끝 = +Y.
  Main(오른손, k 1.0): 장미 머리 y -0.30 ~ -0.565(네모 반폭 0.223 · 망치 자국 다섯 면 + 맞아 반들한 꼭대기)
    · 붉은 천 붕대 -0.30 ~ 0.30(반지름 0.165 + 겹친 띠 0.016) + 위·아래 세 바퀴 동여맨 끈(매듭 + 늘어진 끝)
    · 네모 몸(모서리 깎음) 반폭 0.13 → 끝 2.87: 0.46~1.06 반 바퀴 비튼 마디(위아래 놋 고리 0.43·1.09), 그 아래 면마다 망치 자국, 끝 0.34 은 갈아 밝다
    · 아래 매듭에서 붉은 제비꼬리 리본 두 가닥(+Y 로 늘어짐) + 순례자 가리비 배지.
  Off(왼손, k 0.935, 끝 2.57): 같은 짜임 + 묵주 알 여섯 + 놋 기도 패(녹슨 쇠 십자) + 찢어진 붕대 꼬리.
묶음(못만의 이름): NailIron(녹슨 쇠 몸·패 십자) · NailHead(검게 그을린 머리) · NailWorn(갈린 끝·맞은 꼭대기) · NailCloth(붉은 천)
      · NailCord(삼베 끈) · NailTag(놋 — 마디 고리·가리비·묵주·기도 패)
"""
import math

import numpy as np
from mathutils import Vector

from hq_Scythe import skin
from hq_MasonHammer import grain
from hq_Flask import texmat
from hq_Greatsword import strip as wrap_strip

TAU = 2 * math.pi
V = Vector

NAILS = {
    #        k      끝     붕대 y0·y1      머리 면(각도°, 기울기 배수)                                          씨앗
    "Main": (1.0, 2.87, -0.30, 0.30, [(8, 1.0), (82, 0.93), (151, 1.06), (219, 0.96), (291, 1.03)], 11),
    "Off": (0.935, 2.57, -0.29, 0.29, [(-14, 1.04), (63, 0.95), (137, 1.0), (205, 1.07), (277, 0.94)], 23),
}


def sm(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ═════════════════════════════ 재질 ═════════════════════════════

def rust_mat(H, name, base, rust_col, amount, seed, nstr=1.6, f0=12):
    """녹슨 쇠(렌더용 — 게임은 Skins 색 + CorrodedMetal): 두드린 자국 + 얼룩진 녹(녹 자리는 금속성 0·거침)."""
    O = H.O
    if name in O.MATERIALS:
        return
    n = 512
    dents = O.fbm(n, f0, seed, 3)
    blot = O.fbm(n, 8, seed + 1, 4)
    pits = O.band_noise(n, 150, 50, seed + 2)
    rust = np.clip((blot - amount) * 1.3 + 0.1 * pits, 0, 0.85)
    alb = O.mix(O.C(*base), O.C(*rust_col), rust) * (0.9 + 0.08 * dents + 0.03 * pits)[:, :, None]
    key = name + "Tex"
    O.tex_set(key, alb, dents * 0.3 - rust * 0.15 + 0.05 * pits * rust, nstr, np.clip(0.42 + 0.4 * rust + 0.05 * dents, 0, 1), 1)
    O.save(key + "_MET", np.clip(1 - rust, 0, 1), True)
    print("    skin %-12s 평균 RGB %s" % (name, tuple(int(c) for c in alb.reshape(-1, 3).mean(0) * 255)))
    texmat(H, name, key, 0.7, metal=1.0)


def materials(H):
    rust_mat(H, "NailIron", (84, 80, 76), (112, 62, 38), 0.55, 611)
    rust_mat(H, "NailHead", (62, 58, 56), (96, 56, 36), 0.75, 621, 0.7, 20)
    skin(H, "NailWorn", "Steel", (178, 172, 164), 1.0, 0.28, 0.4)
    grain(H, "NailCloth", "Twill", (140, 36, 36), 0.0, 0.85, 0.8, 0.6)
    grain(H, "NailCord", "Rope", (96, 72, 48), 0.0, 0.9, 1.0, 0.8)
    skin(H, "NailTag", "Brass", (156, 118, 66), 1.0, 0.42, 0.6)


# ═════════════════════════════ 몸 ═════════════════════════════

def section(w, off, c, b):
    """모서리 깎은 네모 단면 점 16개(x, z): 면 +X,+Z,-X,-Z 의 반폭 = w + off[면], 깎은 면 깊이 c, 꼭짓점 굴림 b."""
    N = [V((1, 0)), V((0, 1)), V((-1, 0)), V((0, -1))]
    lines = []
    for f in range(4):
        lines.append((N[f], w + off[f]))
        lines.append(((N[f] + N[(f + 1) % 4]).normalized(), (w + 0.5 * (off[f] + off[(f + 1) % 4])) * math.sqrt(2) - c))
    pts = []
    for i in range(8):
        (n1, d1), (n2, d2) = lines[i - 1], lines[i]
        det = n1.x * n2.y - n1.y * n2.x
        pts.append(V(((d1 * n2.y - d2 * n1.y) / det, (n1.x * d2 - n2.x * d1) / det)))
    out = []
    for i, p in enumerate(pts):
        for q in (pts[i - 1], pts[(i + 1) % 8]):
            d = q - p
            out.append(tuple(p + d * (min(b, d.length * 0.45) / d.length)))
    return out


def shank(H, k, tip, seed):
    """네모 몸: 붕대 속은 가늘게(0.10) → 붕대 끝에서 0.13 → 비튼 마디 → 망치 자국 면 → 갈린 끝(NailWorn)."""
    def hw(y):
        if y < 0.31:
            return k * (0.10 + 0.03 * sm(0.22, 0.31, y))
        return k * float(np.interp(y, [0.31, 0.9, 1.5, tip - 0.87, tip - 0.45, tip - 0.18, tip], [0.13, 0.12, 0.105, 0.088, 0.07, 0.04, 0.0008]))

    def twist(y):
        return math.pi * sm(0.46, 1.06, y)

    rng = np.random.default_rng(seed)
    blows = []
    for f in range(4):
        ys = [1.1 + rng.uniform(-0.04, 0.04)]
        while ys[-1] < tip - 0.4:
            ys.append(ys[-1] + rng.uniform(0.11, 0.2))
        blows.append((ys, rng.uniform(0.004, 0.009, len(ys))))

    def dent(f, y):
        ys, dp = blows[f]
        for i in range(len(ys) - 1):
            if ys[i] <= y < ys[i + 1]:
                t = (y - ys[i]) / (ys[i + 1] - ys[i])
                return -dp[i] * k * 4 * t * (1 - t) * sm(tip - 0.42, tip - 0.6, y)
        return 0.0

    def st(y, extra=0.0, shrink=1.0):
        w = hw(y) * shrink
        tw = twist(y)
        sec = section(w, [dent(f, y) + extra for f in range(4)], 0.2 * w, min(0.008, 0.12 * w))
        return (H.R(0, y, 0), (math.cos(tw), 0, math.sin(tw)), (-math.sin(tw), 0, math.cos(tw)), sec)

    yw = tip - 0.34                                 # 갈린 끝 시작
    ys = [-0.3 * k, -0.1, 0.1] + list(np.arange(0.2, 1.1, 0.02)) + list(np.arange(1.1, yw + 0.04, 0.025))
    H.sweep("Shank", "NailIron", [st(y) for y in ys], sub=0)
    ys = [yw - 0.004] + list(np.arange(yw, tip - 0.01, 0.02)) + [tip]
    H.sweep("Point", "NailWorn", [st(ys[0], 0.0, 0.9)] + [st(y, 0.0025 * k * min(1.0, (tip - y) / 0.1)) for y in ys[1:]], sub=0)


def collar(H, k, y, s):
    """비튼 마디 위아래 놋 고리(네모 막대를 감싼 둥근 네모 띠) — 긴 검은 몸을 끊어 멀리서도 마디가 읽힌다."""
    def ring(yy, ss, n=4.0):
        out = []
        for j in range(32):
            a = TAU * j / 32
            c, sn = math.cos(a), math.sin(a)
            r = ss / (abs(c) ** n + abs(sn) ** n) ** (1 / n)
            out.append(H.R(r * c, yy, r * sn))
        return out
    h = 0.024 * k
    H.mesh("Collar", "NailTag", [ring(y - h, s * 0.82), ring(y - h * 0.8, s * 0.98), ring(y - h * 0.35, s * 1.02), ring(y + h * 0.35, s * 1.02),
                                 ring(y + h * 0.8, s * 0.98), ring(y + h, s * 0.82)], True, None, None, sub=0)


def rose_head(H, k, fac):
    """장미 머리: 네모(초타원) 테가 버섯처럼 살짝 퍼지고, 위는 망치 다섯 번에 생긴 면이 꼭대기로 모인다 — 꼭대기는 맞아서 납작(NailWorn)."""
    nrm = [(math.cos(math.radians(a)) * w, math.sin(math.radians(a)) * w) for a, w in fac]
    Y_APEX, Y_FLAT, SL = -0.60, -0.565, 1.02

    def F(x, z):
        return max(x * nx + z * nz for nx, nz in nrm)

    def yfac(x, z):
        return max(Y_APEX + SL * F(x, z), Y_FLAT)

    # 둘레 각: 고른 44 + 면이 만나는 등성이 방향(격자가 등성이를 따라가야 면이 깨끗하다)
    ridges = []
    for i in range(len(nrm)):
        (ax, az), (bx, bz) = nrm[i], nrm[(i + 1) % len(nrm)]
        dx, dz = ax - bx, az - bz
        e = (-dz, dx)
        if e[0] * ax + e[1] * az < 0:
            e = (dz, -dx)
        ridges.append(math.atan2(e[1], e[0]) % TAU)
    def adist(a, b):
        return abs((a - b + math.pi) % TAU - math.pi)
    phis = sorted(ridges + [u for u in (TAU * i / 44 for i in range(44)) if min(adist(u, r) for r in ridges) > 0.05])

    def rim(phi, s, n, wob):
        c, sn = math.cos(phi), math.sin(phi)
        r = s / (abs(c) ** n + abs(sn) ** n) ** (1 / n)
        r *= 1 + wob * (0.025 * math.sin(3 * phi + 1.3) + 0.015 * math.sin(5 * phi + 0.4) + 0.008 * math.sin(11 * phi))
        return r * c, r * sn

    rows = []
    for y, s, n, wob in ((-0.300, 0.150, 2.6, 0.0), (-0.302, 0.196, 3.0, 0.5), (-0.309, 0.214, 3.2, 0.8), (-0.322, 0.222, 3.4, 1.0),
                         (-0.338, 0.221, 3.4, 1.0), (-0.352, 0.215, 3.4, 0.9)):
        rows.append([H.R(*(V((x, y, z)) * k)) for x, z in (rim(p, s, n, wob) for p in phis)])
    top = [rim(p, 0.208, 3.4, 0.9) for p in phis]
    rows.append([H.R(*(V((x * 0.995, yfac(x, z) + 0.007, z * 0.995)) * k)) for x, z in top])
    for g in (0.965, 0.9, 0.8, 0.69, 0.58, 0.48, 0.39, 0.31, 0.24, 0.17, 0.1):
        rows.append([H.R(*(V((x * g, yfac(x * g, z * g), z * g)) * k)) for x, z in top])
    H.mesh("Head", "NailHead", rows, True, H.R(0, -0.296 * k, 0), H.R(0, Y_FLAT * k, 0), sub=0)

    # 맞아서 반들한 꼭대기(납작한 다각형 — 면 선이 만나는 자리)
    rf = (Y_FLAT - Y_APEX) / SL
    poly = []
    for i in range(len(nrm)):
        (ax, az), (bx, bz) = nrm[i], nrm[(i + 1) % len(nrm)]
        det = ax * bz - az * bx
        poly.append(((rf * bz - rf * az) / det, (ax * rf - bx * rf) / det))
    H.mesh("Struck", "NailWorn", [[H.R(x * 0.97 * k, (Y_FLAT + 0.006) * k, z * 0.97 * k) for x, z in poly],
                                  [H.R(x * k, (Y_FLAT - 0.002) * k, z * k) for x, z in poly],
                                  [H.R(x * 0.9 * k, (Y_FLAT - 0.0035) * k, z * 0.9 * k) for x, z in poly]], True,
           H.R(0, (Y_FLAT + 0.006) * k, 0), H.R(0, (Y_FLAT - 0.0035) * k, 0), sub=0)


# ═════════════════════════════ 손잡이 ═════════════════════════════

def bandage(H, k, y0, y1, r, seed):
    """붉은 천 붕대: 울퉁불퉁한 밑감(두 끝은 안으로 말려 막힘) 위에 비스듬히 감은 넓은 띠 여섯 — 기울기가 번갈아,
    위(+Y) 띠가 아래 띠를 덮고 띠 가장자리는 해져서 고르지 않다."""
    seg = 36

    def tuck(y):
        return [H.R((r - 0.03 * k) * math.cos(TAU * j / seg), y, (r - 0.03 * k) * math.sin(TAU * j / seg)) for j in range(seg)]
    rows = [tuck(y0)]
    for y in H.lin(y0, y1, 16):
        row = []
        for j in range(seg):
            a = TAU * j / seg
            rr = r + 0.004 * k * math.sin(2 * a + 9 * y) + 0.003 * k * math.sin(5 * a - 14 * y + 1.0)
            row.append(H.R(rr * math.cos(a), y, rr * math.sin(a)))
        rows.append(row)
    rows.append(tuck(y1))
    H.mesh("Bandage", "NailCloth", rows, True, H.R(0, y0, 0), H.R(0, y1, 0), sub=0)
    rng = np.random.default_rng(seed)
    n = 6
    span = y1 - y0
    t = 0.009 * k
    for i in range(n):
        yc = y0 + span * (i + 0.5) / n
        tilt = (0.3 if i % 2 == 0 else -0.22) + rng.uniform(-0.06, 0.06)
        a0 = rng.uniform(0, TAU)
        hw = span / n * 0.66
        ri = r + 0.003 * k + 0.0025 * k * i
        ph = rng.uniform(0, TAU, 2)
        brows = []
        for v, dr in ((-1.0, -0.006 * k), (-0.86, t * 0.75), (-0.5, t), (0.0, t * 1.1), (0.5, t), (0.86, t * 0.75), (1.0, -0.006 * k)):
            row = []
            for j in range(seg):
                a = TAU * j / seg
                fray = 0.005 * k * (math.sin(11 * a + ph[0]) + 0.6 * math.sin(23 * a + ph[1])) * abs(v)
                y = yc + r * math.tan(tilt) * math.cos(a - a0) + v * hw + fray
                y = min(max(y, y0 + 0.004), y1 - 0.004)
                rr = ri + dr + 0.004 * k * math.sin(2 * a + 9 * y) + 0.003 * k * math.sin(5 * a - 14 * y + 1.0)
                row.append(H.R(rr * math.cos(a), y, rr * math.sin(a)))
            brows.append(row)
        H.mesh("Strip", "NailCloth", brows, True, None, None, sub=0)


def cyl(th, rho, y):
    return V((rho * math.cos(th), y, rho * math.sin(th)))


def binding(H, k, ya, yb, rc, th_knot, ends):
    """세 바퀴 동여맨 끈 + 매듭(작은 혹 둘) + 늘어진 끝(+Y)."""
    pts = []
    n = 60
    for i in range(n + 1):
        t = i / n
        a = th_knot + TAU * 3 * t
        pts.append(H.R(*cyl(a, rc, ya + (yb - ya) * t)))
    H.tube("Binding", "NailCord", pts, 0.012 * k, 6, 1)
    ym = (ya + yb) / 2
    for dth, dy in ((-0.1, -0.008), (0.1, 0.008)):
        H.lathe("Knot", "NailCord", [(0.0, -0.016 * k), (0.016 * k, -0.01 * k), (0.019 * k, 0.004 * k), (0.012 * k, 0.016 * k), (0.0, 0.02 * k)], 8, 1,
                tuple(cyl(th_knot + dth, rc + 0.008 * k, ym + dy)), (math.cos(th_knot + dth), 0, math.sin(th_knot + dth)))
    for dth, L, curl in ends:
        th = th_knot + dth
        path = [H.R(*cyl(th + curl * (t * t), rc + 0.01 * k + 0.012 * t, yb + L * t)) for t in H.lin(0.0, 1.0, 7)]
        H.tube("CordEnd", "NailCord", path, lambda t: 0.01 * k * (1 - 0.3 * t), 6, 1)


def cloth_strip(H, name, mat, y0, L, th0, rho0, hw, seed, notch=0.0, ragged=False, sway=0.1, tw=0.4, n=26):
    """+Y 로 늘어진 천 띠(제비꼬리 notch 또는 찢긴 끝 ragged) — 폭은 몸 둘레 방향, 살짝 흔들리고 비틀림."""
    us = [-1.0, -0.5, 0.0, 0.5, 1.0]

    def end(u):
        if ragged:
            return L - 0.035 * abs(math.sin(7.3 * u + seed)) - 0.02 * abs(math.sin(13.0 * u + 2 * seed))
        return L - notch * (1 - abs(u))
    rows = []
    for j in range(n + 1):
        row = []
        for u in us:
            s = end(u) * j / n
            th = th0 + sway * math.sin(2.2 * s + seed)
            rho = rho0 + 0.035 * s
            radial, tang = V((math.cos(th), 0, math.sin(th))), V((-math.sin(th), 0, math.cos(th)))
            tau = tw * math.sin(3.1 * s + 0.7 * seed)
            w = tang * math.cos(tau) + radial * math.sin(tau)
            row.append(H.R(*(cyl(th, rho, y0 + s) + w * u * hw * (1 - 0.15 * s / L))))
        rows.append(row)
    H.mesh(name, mat, rows, closed=False, sub=1, solid=0.012)


def scallop(H, c, out, down, Rs):
    """순례자 가리비(놋): 경첩이 위(-Y), 부채가 +Y 로 펴지고 골이 부채살처럼 — out = 보는 쪽."""
    out, down = out.normalized(), down.normalized()
    side = down.cross(out).normalized()
    rows = []
    for t in H.lin(0.14, 1.0, 9):
        row = []
        for a in H.lin(-1.15, 1.15, 23):
            rib = 0.5 + 0.5 * math.cos(13 * a)
            rr = Rs * t * (1 + 0.05 * rib * t)
            h = Rs * 0.3 * (1 - t * t) ** 0.6 * math.cos(a * 0.6) + Rs * 0.05 * rib * t
            row.append(H.R(*(c + down * (rr * math.cos(a)) + side * (rr * math.sin(a)) + out * h)))
        rows.append(row)
    H.mesh("Scallop", "NailTag", rows, closed=False, sub=1, solid=0.012)
    # 경첩 귀(작은 사다리꼴 판)
    ears = [[H.R(*(c + down * (-0.012) + side * (s * Rs * 0.42) + out * 0.004)), H.R(*(c + down * (Rs * 0.2) + side * (s * Rs * 0.2) + out * 0.012))]
            for s in (-1, 1)]
    H.mesh("Ears", "NailTag", [[ears[0][0], ears[1][0]], [ears[0][1], ears[1][1]]], closed=False, sub=0, solid=0.012)


def prayer_beads(H, k, start, th0, rho0):
    """묵주 알 여섯(놋) + 꿴 끈 + 끝에 기도 패(놋) 위 녹슨 쇠 십자 — 게임에서 머리가 위라 십자 가로대는 -Y 쪽."""
    path = []
    for t in H.lin(0.0, 1.0, 14):
        path.append(cyl(th0 + 0.18 * t, rho0 + 0.01 * t + 0.012 * math.sin(math.pi * t), start + 0.34 * k * t))
    H.tube("BeadCord", "NailCord", [H.R(*p) for p in path], 0.006 * k, 6, 1)
    for i in range(1, 7):
        p = path[2 * i]
        H.lathe("Bead", "NailTag", [(0.0, -0.024 * k), (0.02 * k, -0.018 * k), (0.026 * k, 0.0), (0.02 * k, 0.018 * k), (0.0, 0.024 * k)], 10, 1,
                tuple(p), (0, 1, 0))
    # 패: 둥근 네모 판, 위에 고리
    end = path[-1]
    th = th0 + 0.18
    radial, tang = V((math.cos(th), 0, math.sin(th))), V((-math.sin(th), 0, math.cos(th)))
    ctr = end + V((0, 0.09 * k, 0)) + radial * 0.004
    H.lathe("TagRing", "NailCord", [(0.0, -0.004), (0.014 * k, -0.004), (0.016 * k, 0.004), (0.0, 0.004)], 10, 0,
            tuple(end + V((0, 0.018 * k, 0))), tuple(radial))
    ol = []
    for kk in range(24):
        a = TAU * kk / 24
        ca, sa = math.cos(a), math.sin(a)
        x = 0.045 * k * math.copysign(abs(ca) ** 0.5, ca)
        y = 0.062 * k * math.copysign(abs(sa) ** 0.5, sa)
        ol.append((x, y))
    def ring(dr, sc):
        return [H.R(*(ctr + tang * x * sc + V((0, y * sc, 0)) + radial * dr)) for x, y in ol]
    H.mesh("Tag", "NailTag", [ring(-0.007, 1.0), ring(0.005, 1.0), ring(0.008, 0.9)], True, H.R(*(ctr - radial * 0.007)), H.R(*(ctr + radial * 0.008)), sub=0)
    rot = (0, 90 - math.degrees(th), 0)
    H.box("TagCross", "NailIron", tuple(ctr + radial * 0.009 + V((0, 0.004, 0))), (0.014 * k, 0.088 * k, 0.006), rot)
    H.box("TagCross", "NailIron", tuple(ctr + radial * 0.009 + V((0, -0.016 * k, 0))), (0.058 * k, 0.014 * k, 0.006), rot)


# ═════════════════════════════ 한 자루 ═════════════════════════════

def nail(H, part):
    k, tip, y0, y1, fac, seed = NAILS[part]
    H.piece("PilgrimNails", part)
    shank(H, k, tip, seed)
    collar(H, k, 0.43, 0.15 * k)
    collar(H, k, 1.09, 0.142 * k)
    rose_head(H, k, fac)
    r = 0.165 * k
    bandage(H, k, y0, y1, r, seed)
    rc = r + 0.026 * k
    TH = math.radians(215)                     # 아래 매듭 자리(-X·-Z 쪽 — 옆·3/4 카메라에 보인다)
    binding(H, k, y0 + 0.02 * k, y0 + 0.075 * k, rc, math.radians(30), [(0.0, 0.05 * k, 0.2)])
    binding(H, k, y1 - 0.075 * k, y1 - 0.02 * k, rc, TH, [(-0.12, 0.13 * k, -0.25), (0.1, 0.1 * k, 0.3)])
    if part == "Main":
        # 붉은 제비꼬리 리본 두 가닥 + 가리비
        H.lathe("RibbonKnot", "NailCloth", [(0.0, -0.02), (0.035, -0.015), (0.042, 0.0), (0.03, 0.018), (0.0, 0.024)], 10, 1,
                tuple(cyl(TH, rc + 0.012, y1 - 0.03)), (math.cos(TH), 0, math.sin(TH)))
        cloth_strip(H, "Ribbon", "NailCloth", y1 - 0.03, 0.62, TH - 0.22, rc + 0.012, 0.05, 1.0, notch=0.08)
        cloth_strip(H, "Ribbon", "NailCloth", y1 - 0.03, 0.5, TH + 0.2, rc + 0.016, 0.045, 2.3, notch=0.07, sway=-0.12)
        th = TH + 0.02
        c = cyl(th, rc + 0.05, y1 + 0.11)
        H.tube("ShellCord", "NailCord", [H.R(*cyl(TH, rc + 0.02, y1 - 0.03)), H.R(*cyl(th, rc + 0.045, y1 + 0.035)), H.R(*(c + V((0, -0.01, 0))))],
               0.006, 6, 1)
        scallop(H, c, V((math.cos(th), 0, math.sin(th))), V((0, 1, 0)), 0.11)
    else:
        prayer_beads(H, k, y1 - 0.01, TH + 0.05, rc + 0.02)
        cloth_strip(H, "Tail", "NailCloth", y1 - 0.05, 0.42, math.radians(163), rc - 0.004, 0.042, 3.7, ragged=True, tw=0.3)


def build(H):
    materials(H)
    nail(H, "Main")
    nail(H, "Off")
