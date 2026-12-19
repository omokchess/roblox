# -*- coding: utf-8 -*-
"""분쇄 — 정수리가 우그러져 깨진 투구(T 자 바르부타)"""
import bpy
import numpy as np
from bloom import sheet
from lib import OPT, ball, fbm3, grid, mat, noise3, rot, seg_dist, spline, sstep, tube, unit

TILT = rot((0, 1, 0), 9) @ rot((1, 0, 0), -6)


def shell(th, z):
    """투구 겉면: th = 0 이 얼굴(-Y), z 0 목 ~ 3 정수리"""
    s = np.interp(z, *np.array([(-0.5, 1.10), (0.0, 1.04), (0.25, 0.95), (0.55, 0.93), (1.0, 0.99), (1.5, 1.04), (1.8, 1.04)]).T)
    dome = np.sqrt(np.clip(1 - ((z - 1.75) / 1.30) ** 2, 0, 1))
    s = np.where(z > 1.75, 1.04 * dome ** 0.92, s)
    r = 1 / np.sqrt((np.sin(th) / 0.98) ** 2 + (np.cos(th) / 1.22) ** 2)
    d = np.abs((th + np.pi) % (2 * np.pi) - np.pi)
    keel = 0.13 * np.exp(-(d / 0.16) ** 2) * sstep(0.2, 1.4, z) + 0.10 * np.exp(-((np.pi - d) / 0.16) ** 2)
    r = r * s + keel * np.minimum(1, dome + (z < 1.75))
    return np.stack([r * np.sin(th), -r * np.cos(th), z + 0.10 * np.exp(-(r / 0.35) ** 2) * (z > 2)], -1)


def opening(th, z):
    """얼굴 구멍까지 부호 거리(안쪽이 음수): 아몬드 눈 둘 + 세로 틈, 코 가리개"""
    x = th * 1.12
    ax = np.abs(x)
    eye = np.hypot((ax - 0.40) / 1.9, z - 1.42 - 0.16 * (ax - 0.4)) - 0.165 * (1 - 0.25 * sstep(0.45, 0.8, ax))
    slit = np.maximum(ax - (0.135 + 0.16 * sstep(0.75, -0.2, z)), z - 1.42)
    d = np.minimum(eye, slit)
    nose = np.maximum(ax - 0.085 * (0.75 + 0.5 * sstep(1.5, 0.85, z)), 0.86 - z)
    return np.maximum(d, -nose)


def build():
    OPT.update(el=21, az=-30, lens=70, sep=12.0, fill=0.97, sky=0.9, amb=0.4)
    steel = mat("Steel", 0.62, 0.34, 0.75, axis=unit([0.12, -0.1, 1]))
    inner = mat("Inner", 0.0, 1.0)
    rivet = mat("Rivet", 0.8, 0.3, 0.6, sep=0.7)
    plume = mat("Plume", 0.34, 0.8, hd=True, red=True, sep=0.75, crease=False)
    quill = mat("Quill", 0.9, 0.7, hatch=False)

    nu, nv = 1100, 800
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False)[None]
    t = np.linspace(0, 1, nv)[:, None]
    low = -0.20 * np.exp(-(th / 0.75) ** 2) - 0.16 * np.exp(-((np.abs(th) - np.pi) / 0.7) ** 2)
    a = np.clip(t / 0.62, 0, 1)
    z = np.where(t < 0.62, low + (1.75 - low) * a, 1.75 + 1.30 * np.sin((np.clip(t - 0.62, 0, 1) / 0.38) * np.pi / 2))
    th = np.broadcast_to(th, z.shape)
    P0 = shell(th, z)
    op = np.where(np.abs(th) < 1.4, opening(th, z), 9)
    # 구멍·아랫단 둘레 덧댄 띠
    out = unit(P0 - np.array([0, 0, 1.3]))
    band = np.maximum(1 - sstep(0.085, 0.105, op), 1 - sstep(0.12, 0.14, z - low))
    P = P0 + out * (0.045 * band)[..., None]

    # 우그러짐: 얇은 쇠는 맞은 자리가 평면에 비친 듯 뒤집혀 꺼지고 가장자리가 날 선다
    n = unit([-0.30, -0.62, 0.80])
    c = shell(np.array(-0.42), np.array(2.62))
    q = P - c
    e1 = unit(np.cross([0, 1.0, 0.6], n))            # 화면 오른쪽
    e2 = np.cross(n, e1)                             # 화면 위쪽
    u, v = q @ e1, q @ e2
    phi = np.arctan2(v, u)
    rr = np.hypot(u, v)
    crump = 0.05 * noise3(np.stack([np.cos(phi) * 1.6, np.sin(phi) * 1.6, phi * 0], -1), 1.2, 3) + 0.05 * np.abs(np.sin(phi * 2.5 + 0.6))
    h = q @ n + 0.20 + crump
    near = (z > 1.0) & (rr < 1.3)
    fold = 0.10 * np.abs(np.sin(phi * 4.0 + 1.1)) * sstep(0.0, 0.2, h) * sstep(0.05, 0.4, rr)     # 별 모양으로 접힌 골
    ripple = 0.055 * np.exp(-((h + 0.07) / 0.07) ** 2) * near                                         # 둘레가 밀려 솟은 주름
    P = P - n * np.where((h > 0) & near, h * 2.0 + fold, 0)[..., None] + out * ripple[..., None]
    P = P + out * (0.018 * fbm3(P0, 1.6, 5))[..., None]

    # 구멍과 금(맞은 자리 둘레 좌표에 손으로 놓은 꺾은선, 깨진 데서 갈라져 나간다)
    U = np.stack([u, v], -1)
    keep = op > 0
    ang = np.array([-3.2, -2.6, -2.0, -1.3, -0.7, 0.0, 0.6, 1.2, 1.9, 2.5, 3.1])
    rim = np.array([0.24, 0.34, 0.18, 0.30, 0.16, 0.34, 0.20, 0.30, 0.17, 0.29, 0.24])
    keep &= ~((rr < np.interp(phi, ang, rim)) & near)
    cracks = [([(0.25, 0.0), (0.46, -0.10), (0.56, 0.04), (0.80, -0.10), (0.92, 0.02), (1.22, -0.12)], 0.060),
              ([(-0.10, 0.25), (-0.18, 0.44), (-0.08, 0.60), (-0.24, 0.82), (-0.18, 1.0)], 0.050),
              ([(-0.25, 0.02), (-0.46, 0.10), (-0.58, -0.04), (-0.84, 0.06), (-0.96, -0.08), (-1.20, -0.02)], 0.060),
              ([(0.06, -0.24), (0.14, -0.42), (0.04, -0.56), (0.16, -0.74), (0.10, -0.90)], 0.055),
              ([(-0.24, -0.22), (-0.40, -0.36), (-0.38, -0.54), (-0.58, -0.70)], 0.048),
              ([(0.56, 0.04), (0.66, 0.22), (0.84, 0.26)], 0.030), ([(-0.58, -0.04), (-0.66, -0.22), (-0.82, -0.26)], 0.030),
              ([(0.20, 0.20), (0.36, 0.36), (0.36, 0.56), (0.54, 0.72)], 0.045)]
    for pts, w in cracks:
        dd, at = seg_dist(U, pts)
        keep &= ~((dd < w * (1 - at * 0.9)) & (q @ n > -1.0) & (op > 0.12))
    W = P @ TILT.T
    lift = -W[..., 2].min()
    W[..., 2] += lift
    ob = grid("Helm", W, steel, cu=True, keep=keep)
    ob.data.materials.append(inner)
    s = ob.modifiers.new("S", "SOLIDIFY")
    s.thickness, s.offset, s.material_offset, s.material_offset_rim = 0.045, -1, 1, 0

    def put(thv, zv, up=0.0):
        """겉면 좌표 → 장면 자리(찌그러진 뒤)"""
        i = int(np.abs(z[:, int((thv + np.pi) / (2 * np.pi) * nu)] - zv).argmin())
        j = int((thv + np.pi) / (2 * np.pi) * nu)
        return W[i, j] + TILT @ out[i, j] * up

    for k, thv in enumerate((-1.75, -1.35, -0.98, 0.98, 1.35, 1.75, 2.15, 2.55)):
        ball("Rv%d" % k, put(thv, 1.86, 0.0), 0.062, rivet, 12)
    for k, (thv, zv) in enumerate(((0.36, 0.28), (0.36, 0.62), (0.40, 0.94), (-0.36, 0.28), (-0.36, 0.62), (-0.40, 0.94))):
        ball("Rw%d" % k, put(thv, zv, 0.0), 0.045, rivet, 12)

    # 투구에서 떨어진 붉은 깃 장식
    ln = [(-0.55, -2.05, 0.10), (0.10, -2.10, 0.22), (0.85, -2.00, 0.26), (1.60, -1.72, 0.10)]
    sheet("Plume", ln, (0, -0.55, 0.85), [0.05, 0.20, 0.27, 0.29, 0.24, 0.02], plume, vein=38, ridge=0.012, saw=0.16, nsaw=15, wave=0.06, seed=4, solid=0.02)
    tube("Quill", spline([(-1.05, -1.95, 0.05)] + ln, 60) + [0, -0.03, 0.035], np.linspace(0.034, 0.006, 60), quill, n=8)
    # 떨어진 쇳조각 둘(손 좌표)
    for k, (x, y, sc, a_) in enumerate(((1.75, -0.55, 0.36, 25), (1.25, -1.35, 0.24, 100), (-1.30, -0.95, 0.24, 200), (2.35, -0.95, 0.15, 60))):
        tri = np.array([(-0.9, -0.5), (0.2, -0.75), (1.0, 0.1), (0.1, 0.35), (-0.5, 0.8)]) * sc
        R = rot((0, 0, 1), a_) @ rot((1, 0, 0), 14)
        gu = np.linspace(0, 1, 12)[:, None]
        ring = np.vstack([tri, tri[:1]])
        ed = np.stack([np.interp(np.linspace(0, 5, 41)[:-1], range(6), ring[:, i]) for i in (0, 1)], -1)
        pl = gu[..., None] * ed[None]
        hh = 0.16 * sc - 0.5 * (pl ** 2).sum(-1) / sc
        pc = np.dstack([pl, hh]) @ R.T
        pc[..., 2] -= pc[..., 2].min() - 0.05
        o = grid("Shard%d" % k, pc + np.array([x, y, 0]), steel, cu=True, solid=0.05)
        o.name = "Shard%d" % k
