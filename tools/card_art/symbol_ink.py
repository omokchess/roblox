# -*- coding: utf-8 -*-
"""
symbol_ink.py — 스킬 카드 그림(상징 정물)을 옛 책 동판화처럼 펜 잉크로 바꾼다. (2026-12-18)

  symbols/<스킬 Id>.py  블렌더 정물(무엇을 그릴지는 회사/카드그림_상징표.md)
  → 렌더(명암·법선·빗금 방향) → 물체 결을 따라 휘는 빗금 + 굵기가 변하는 윤곽 → out/art/<Id>.png (512x360 투명)

돌리는 법(시스템 파이썬, PIL+numpy):
  python tools/card_art/symbol_ink.py <Id> [<Id> ...]    # 렌더 + 잉크(블렌더는 한 번에 셋까지)
  python tools/card_art/symbol_ink.py --ink <Id> ...     # 렌더는 두고 잉크만 다시
  python tools/card_art/symbol_ink.py --sheet <파일 이름> <Id> ...   # 종이에 얹은 미리보기 한 장
  python tools/card_art/symbol_ink.py --ability <카드 Id> ...    # 탑 능력 카드: ability/<Id>.py → out/ability/<Id>.png (340x256 투명)
렌더 중간 결과는 임시 폴더(%TEMP%/depro_symbols)에 두고 저장소에는 넣지 않는다.
"""
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from card_skill import ART_BOX, GRADES, INK, OUT, RED, fbm  # noqa: E402

BLENDER = "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
TMP = os.path.join(tempfile.gettempdir(), "depro_symbols")
TW, TH, SS = 512, 360, 3
RW, RH = TW * SS, TH * SS
VIOLET = (84, 44, 132)   # 펄서만


# ── 작은 도구 ─────────────────────────────────────


def blur(a, r):
    """상자 흐림 세 번(가우스 비슷). a[H, W] 또는 a[H, W, k]"""
    r = int(r)
    if r < 1:
        return a
    a = a.astype(np.float32)
    for _ in range(3):
        for ax in (0, 1):
            n = a.shape[ax]
            p = [(0, 0)] * a.ndim
            p[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, p, mode="edge"), axis=ax, dtype=np.float64)
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
            lo = np.take(c, np.arange(0, n), axis=ax)
            a = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return a


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def shift(a, dx, dy):
    """가장자리는 복사하며 밀기"""
    H, W = a.shape[:2]
    return a[np.clip(np.arange(H) - dy, 0, H - 1)][:, np.clip(np.arange(W) - dx, 0, W - 1)]


# ── 빗금 ──────────────────────────────────────────


DISK = {}


def disk(r):
    if r not in DISK:
        y, x = np.mgrid[-r:r + 1, -r:r + 1]
        DISK[r] = (x * x + y * y <= r * r + r * 0.5)
    return DISK[r]


def streamlines(T, free, sep, seed, step=3.0):
    """고르게 벌어진 흐름선(Jobard-Lefer). T[H, W, 2] 방향, free 그어도 되는 자리, sep[H, W] 간격(px)"""
    H, W = free.shape
    occ = np.zeros((H, W), bool)    # 씨앗 금지(간격 안)
    near = np.zeros((H, W), bool)   # 이 안으로 들어오면 획을 멈춤
    rng = random.Random(seed)
    T = np.where(np.isfinite(T), T, 0)

    def stamp(m, x, y, r):
        xi, yi = int(x), int(y)
        x0, x1, y0, y1 = max(0, xi - r), min(W, xi + r + 1), max(0, yi - r), min(H, yi + r + 1)
        m[y0:y1, x0:x1] |= disk(r)[y0 - yi + r:y1 - yi + r, x0 - xi + r:x1 - xi + r]

    def half(x, y, sx, sy, skip):
        pts = []
        n = 0
        lag = []
        while n < 900:
            xi, yi = int(x), int(y)
            if not (0 <= xi < W and 0 <= yi < H) or not free[yi, xi]:
                break
            if n > skip and near[yi, xi]:
                break
            tx, ty = T[yi, xi]
            dot = tx * sx + ty * sy
            if dot < 0:
                tx, ty, dot = -tx, -ty, -dot
            if n and dot < 0.55:   # 너무 꺾이면 펜을 뗀다
                break
            sx, sy = tx, ty
            pts.append((x, y))
            s = sep[yi, xi]
            lag.append((x, y, max(1, int(s * 0.55))))
            if len(lag) > s * 0.55 / step + 3:
                stamp(near, *lag.pop(0))
            x += tx * step
            y += ty * step
            n += 1
        for q in lag:
            stamp(near, *q)
        return pts

    def grow(x, y):
        t = T[int(y), int(x)]
        if abs(t[0]) + abs(t[1]) < 0.1:
            return None
        s = sep[int(y), int(x)]
        a = half(x, y, t[0], t[1], 0)
        b = half(x, y, -t[0], -t[1], int(s * 0.6 / step) + 3)
        p = b[::-1] + a[1:]
        if len(p) < 4:
            return None
        for (px, py) in p:
            stamp(occ, px, py, max(1, int(sep[int(py), int(px)] * 0.9)))
        return p

    ys, xs = np.nonzero(free[2::7, 2::7])
    cand = list(zip(xs * 7 + 2, ys * 7 + 2))
    rng.shuffle(cand)
    lines, queue = [], []
    while True:
        while queue:
            p = queue.pop(0)
            for i in range(0, len(p), 3):
                x, y = p[i]
                tx, ty = T[int(y), int(x)]
                s = sep[int(y), int(x)]
                for g in (1, -1):
                    qx, qy = x - ty * s * g, y + tx * s * g
                    if 0 <= qx < W and 0 <= qy < H and free[int(qy), int(qx)] and not occ[int(qy), int(qx)]:
                        q = grow(qx, qy)
                        if q:
                            lines.append(q)
                            queue.append(q)
        while cand:
            x, y = cand.pop()
            if not occ[y, x]:
                q = grow(float(x), float(y))
                if q:
                    lines.append(q)
                    queue.append(q)
                    break
        else:
            return lines


def engrave(d, lines, cov, sep, rng, wmin=1.5):
    """획 굵기 = 간격 x 어둡기(동판화식 부푼 선). 밝은 자리에서는 펜을 뗀다"""
    for p in lines:
        n = len(p)
        ph, jit = rng.random() * 9, rng.uniform(0.9, 1.1)
        ws = []
        for i, (x, y) in enumerate(p):
            xi, yi = int(x), int(y)
            c = cov[yi, xi]
            s = sep[yi, xi]
            w = 0.0 if c <= 0.02 else max(wmin, s * c * jit * (1 + 0.1 * math.sin(i * 0.21 + ph)))
            ws.append(w)
        # 펜이 닿고 떨어지는 끝은 가늘게
        run = 0
        out = list(ws)
        for i in range(n):
            run = run + 1 if ws[i] > 0 else 0
            out[i] = min(out[i], 0.9 + run * 0.45) if ws[i] else 0
        run = 0
        for i in range(n - 1, -1, -1):
            run = run + 1 if ws[i] > 0 else 0
            out[i] = min(out[i], 0.9 + run * 0.45) if ws[i] else 0
        for i in range(n - 1):
            if out[i] > 0 and out[i + 1] > 0:
                (x0, y0), (x1, y1) = p[i], p[i + 1]
                for t in (0, 0.5):
                    x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (out[i] + (out[i + 1] - out[i]) * t) / 2
                    d.ellipse((x - r, y - r, x + r, y + r), fill=255)


# ── 윤곽 ──────────────────────────────────────────


def contours(z, N, ob, ma, obj, lineW, crease_ok, D, opt):
    """물체 경계·깊이 턱 = 굵은 윤곽(그늘 쪽이 더 굵게), 꺾임 = 꺾인 만큼 가는 선"""
    rad = np.zeros(ob.shape, np.float32)
    soft = blur(obj.astype(np.float32), 6)
    gy, gx = np.gradient(soft)
    g = np.hypot(gx, gy) + 1e-6
    shade = np.clip((-gx * 0.62 - gy * 0.78) / g, -1, 1) * np.clip(g * 30, 0, 1)   # +1 = 오른쪽 아래(그늘)
    zz = np.where(obj, z, 1e4)
    inner = np.zeros(ob.shape, bool)
    for dx, dy in ((1, 0), (0, 1)):
        zb, nb, obb, mb = shift(zz, dx, dy), shift(N, dx, dy), shift(ob, dx, dy), shift(obj, dx, dy)
        sil = obj != mb
        # 깊이 턱: 면이 기운 만큼은 봐준다(앞뒤 세 점의 휨)
        zc = shift(zz, -dx, -dy)
        jump = (np.abs(zb + zc - 2 * zz) > opt.get("zj", 0.012) * zz * 0.2) & obj & mb
        part = (obb != ob) & obj & mb
        inner |= jump | part
        rad = np.maximum(rad, np.where(sil, 4.6 + 2.6 * shade, 0))
        rad = np.maximum(rad, np.where(jump | part, 2.4 + 1.6 * sstep(0.3, 0.8, D), 0))
    # 꺾임: 4px 떨어진 법선 차이의 봉우리
    s = blur(N, 1)
    cr = np.zeros(ob.shape, np.float32)
    for dx, dy in ((2, 0), (0, 2), (2, 2), (2, -2)):
        a, b = shift(s, dx, dy), shift(s, -dx, -dy)
        v = 1 - (a * b).sum(-1) / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1) + 1e-6)
        v1 = np.maximum(shift(v, dx // 2, dy // 2), shift(v, -dx // 2, -dy // 2))
        cr = np.maximum(cr, np.where(v >= v1 - 1e-6, v, 0))
    same = obj & ~(blur((inner | (soft < 0.97)).astype(np.float32), 2) > 0.02)
    cr = np.where(same & crease_ok, cr, 0)
    t = opt.get("crease", 0.10)
    rad = np.maximum(rad, np.where(cr > t, 0.9 + 2.2 * sstep(t, t * 5, cr), 0))
    rad *= lineW * opt.get("line", 1.0)
    ink = np.zeros(ob.shape, bool)
    R = int(math.ceil(rad.max()))
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            q = math.hypot(dx, dy)
            if q <= R:
                m = rad >= max(q, 0.01)
                if m.any():
                    ink |= shift(m, dx, dy)
    return ink, inner


def ink(sid, seed=11, ability=False):
    f = dict(np.load(os.path.join(TMP, sid + ".npz")))
    meta = json.loads(str(f.pop("meta")))
    mats, opt = meta["mats"], meta["opt"]
    ob, ma, z = f["ob"], f["ma"], f["z"].astype(np.float32)
    RH, RW = ob.shape            # 찍은 크기 그대로(스킬 1536x1080, 능력 카드 1434x1080)
    TH, TW = RH // SS, RW // SS
    N = f["N"].astype(np.float32)
    lum = np.maximum(f["lum"].astype(np.float32), 0)
    rng = random.Random(seed)

    def table(key, dflt):
        t = np.full(len(mats) + 2, dflt, np.float32)
        for i, m in enumerate(mats):
            t[i + 1] = float(m.get(key, dflt))
        return t[np.clip(ma, 0, len(mats) + 1)]

    ground = table("ground", 0) > 0
    obj = (ob > 0) & ~ground
    red = (table("red", 0) > 0) & obj

    # 어둡기 0~1 (땅은 그림자만)
    L = lum ** (1 / 2.2)
    v = L[obj]
    lo, hi = np.percentile(v, opt.get("lo", 3)), np.percentile(v, opt.get("hi", 93))
    D = np.clip(1 - (L - lo) / (hi - lo + 1e-6), 0, 1) ** opt.get("gamma", 1.0)
    D = np.clip(D + opt.get("local", 0.35) * (D - blur(np.where(obj, D, D[obj].mean()), 26)), 0, 1)
    if ground.any():
        ref = np.percentile(L[ground], 90)
        G = np.clip((1 - L / ref) * opt.get("shadow", 1.5), 0, 0.8)
        # 정물에서 멀어지면 흐려진다
        G *= sstep(0.02, 0.35, blur(obj.astype(np.float32), 70))
        # 칸 가장자리에서 잘려 보이지 않게
        ex = np.minimum(np.arange(RW), np.arange(RW)[::-1])[None]
        ey = np.minimum(np.arange(RH), np.arange(RH)[::-1])[:, None]
        G *= sstep(6, 130, np.minimum(ex, ey) + 40 * (fbm(RW, RH, seed + 80) - 0.5))
        D = np.where(ground, G, D)
    D = np.where(obj | ground, D, 0)
    D = np.where(table("hatch", 1) > 0, D, 0)
    if "dark" in f:
        D = f["dark"].astype(np.float32)

    inkc, inner = contours(z, N, ob, ma, obj, table("line", 1), table("crease", 1) > 0, D, opt)
    sep = opt.get("sep", 13.0) * table("sep", 1)
    sep = np.where(ground, opt.get("sep", 13.0) * 1.15, sep)
    wall = blur(inner.astype(np.float32), 1) > 0.05
    wall |= obj != shift(obj, 1, 0)
    wall |= obj != shift(obj, 0, 1)

    def field(d):
        """흔들림을 다독인 방향장(두 배 각으로 흐려서 앞뒤 구분 없이)"""
        t = np.nan_to_num(d.astype(np.float32))
        a = 2 * np.arctan2(t[..., 1], t[..., 0])
        m = np.clip(np.hypot(t[..., 0], t[..., 1]) * 6, 0, 1) * (ob > 0)
        c = blur(np.stack([np.cos(a) * m, np.sin(a) * m], -1), opt.get("smooth", 5))
        a = np.arctan2(c[..., 1], c[..., 0]) / 2
        return np.stack([np.cos(a), np.sin(a)], -1)

    im = Image.new("L", (RW, RH), 0)
    d = ImageDraw.Draw(im)
    Ds = np.where(obj | ground, D, 0)
    layers = ((("d1"), 0.10, 0.62, 0.50, 1.0), (("d2"), 0.44, 0.92, 0.46, 1.05), (("d3"), 0.74, 1.05, 0.40, 1.1))
    for i, (key, a, b, top, k) in enumerate(layers):
        cov = np.where(Ds > a, 0.07 + (top - 0.07) * np.clip((Ds - a) / (b - a), 0, 1), 0)
        free = (cov > 0) & ~wall
        if i == 2:
            free &= ~ground
        lines = streamlines(field(f[key]), free, sep * k, seed + i)
        engrave(d, lines, cov, sep * k, rng)
    m = np.asarray(im, np.float32) / 255
    m = np.maximum(m, (Ds > 0.965) & obj)          # 가장 깊은 그늘은 먹
    m = np.maximum(m, inkc)
    if "black" in f:
        m = np.maximum(m, f["black"])
    if "white" in f:
        m = m * (1 - f["white"])

    # 손 떨림: 화면 전체를 살짝 휜다
    wx, wy = (fbm(RW, RH, seed + s, (150, 60, 24), (0.6, 0.3, 0.1)) - 0.5 for s in (40, 50))
    yy, xx = np.mgrid[0:RH, 0:RW]
    X = np.clip(xx + wx * 14, 0, RW - 1).astype(np.int32)
    Y = np.clip(yy + wy * 14, 0, RH - 1).astype(np.int32)
    m, red = m[Y, X], (red[Y, X] | (f["accent"][Y, X] > 0) if "accent" in f else red[Y, X])
    # 잉크가 종이에 살짝 번져 둥글어진 획 + 한 획 안의 진하기 차이
    m = sstep(0.34, 0.66, blur(m, 1))
    red = blur(red.astype(np.float32), 1) > 0.5
    m *= 0.90 + 0.12 * fbm(RW, RH, seed + 60, (90, 30, 10), (0.4, 0.35, 0.25))
    col = np.where(red[..., None], np.array(VIOLET if opt.get("violet") else RED, np.float32), np.array(INK, np.float32))
    pre = np.dstack([col * m[..., None], m * 255]).astype(np.float32)
    pre = pre.reshape(TH, SS, TW, SS, 4).mean((1, 3))
    a = np.clip(pre[..., 3:] / 255, 1e-4, 1)
    rgb = pre[..., :3] / a
    img = Image.fromarray(np.dstack([rgb, pre[..., 3]]).clip(0, 255).astype(np.uint8), "RGBA")
    # 자가 점검: 칸 밖으로 잘렸는지, 너무 비거나 새까만지, 강조색이 넘치는지
    al = pre[..., 3] / 255
    edge = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max())
    acc = (m * red).sum() / (m.sum() + 1e-6)
    side = max(al[:, :TW // 8].max(), al[:, -(TW // 8):].max()) if ability else 0   # 정사각 썸네일·탑 카드 Crop 에 잘리는 양옆 1/8
    for bad, why in ((edge > 0.3, "그림이 칸 가장자리에서 잘림"), (not 0.08 < al.mean() < 0.5, "잉크 양 %.2f" % al.mean()), (acc > 0.12, "강조색 %.0f%%" % (acc * 100)),
                     (side > 0.3, "양옆 1/8 에 그림(Crop 에 잘림)")):
        if bad:
            print("  주의 %s: %s" % (sid, why), flush=True)
    sub = "ability" if ability else "art"
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    if ability:
        img = img.resize((340, 256), Image.LANCZOS)
    img.save(os.path.join(OUT, sub, sid + ".png"))
    return sid


def shoot(sid, ability=False):
    t = time.time()
    os.makedirs(TMP, exist_ok=True)
    out = os.path.join(TMP, sid + ".npz").replace("\\", "/")
    if os.path.exists(out):
        os.remove(out)
    entry = os.path.join(HERE, "ability", "run.py") if ability else os.path.join(HERE, "symbols", "lib.py")
    p = subprocess.run([BLENDER, "-b", "-P", entry, "--", sid, out],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not os.path.exists(out):
        print("렌더 실패 %s\n%s\n%s" % (sid, p.stdout[-800:], p.stderr[-2000:]), flush=True)
        return None
    print("렌더 %s %.0f초" % (sid, time.time() - t), flush=True)
    return sid


def card(grade, art):
    """종이 파일 + 그림(글자 없음) — 게임 그림 칸과 같은 자리"""
    p = Image.open(os.path.join(OUT, "CardPaper_%s.png" % grade)).convert("RGBA")
    x0, y0, x1, y1 = ART_BOX
    a = art.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    k = GRADES[grade]["ink"] if grade in GRADES else 1
    a.putalpha(a.getchannel("A").point(lambda v: int(v * k)))
    p.alpha_composite(a, (x0, y0))
    return p


def sheet(name, ids, grades=("Bronze", "Bronze", "Silver", "Silver", "Gold", "Gold")):
    cards = [card(grades[i % len(grades)], Image.open(os.path.join(OUT, "art", s + ".png"))) for i, s in enumerate(ids)]
    W, H = cards[0].size
    g, n = 20, len(cards)
    sh, sw = round(130 * H / W), 130
    im = Image.new("RGBA", (g + n * (W + g), H + sh + g * 3), (34, 28, 24, 255))
    for i, c in enumerate(cards):
        im.alpha_composite(c, (g + i * (W + g), g))
        im.alpha_composite(c.resize((sw, sh), Image.LANCZOS), (g + i * (sw + g), H + g * 2))
    im.convert("RGB").save(os.path.join(OUT, name))


def main():
    a = sys.argv[1:]
    if a and a[0] == "--sheet":
        return sheet(a[1], a[2:])
    only = "--ink" in a
    ab = "--ability" in a
    ids = [s for s in a if not s.startswith("--")]
    asked = len(ids)
    if not only:
        with ThreadPoolExecutor(3) as ex:
            ids = [s for s in ex.map(shoot, ids, [ab] * len(ids)) if s]
    if not ids:
        sys.exit("그린 것이 없습니다")
    t = time.time()
    with ProcessPoolExecutor(min(6, len(ids))) as ex:
        for s in ex.map(ink, ids, [11] * len(ids), [ab] * len(ids)):
            print("잉크 %s %.0f초" % (s, time.time() - t), flush=True)
    if len(ids) < asked:
        sys.exit(1)


if __name__ == "__main__":
    main()
