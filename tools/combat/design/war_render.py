"""전쟁광 모션을 블렌더 없이 빠르게 찍는다(numpy z 버퍼, 한 칸 0.1초). 캐릭터 공간: x 오른쪽 y 위 −z 적. (2026-12-24)

  python tools/combat/design/war_gen.py                          모션을 새로 만들고 out/war_full.pkl(키 전체)을 남긴다
  lune run tools/combat/smoke_director.luau nanmu                난무의 진짜 카메라·몸의 길 → out/war4_nanmu_cam.json (studio_sync 뒤)
  python tools/combat/design/war_render.py [스킬 이름 …|cam|path]  → out/war4_<스킬>.png · war4_nanmu_cam.png · war4_tip_path.png
"""
import json
import math
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import war_poses as W
SS = 2
SIZE = {"Torso": (1, 1, .5), "Head": (.625, .6, .6), "RArm": (.5, 1, .5), "LArm": (.5, 1, .5), "RLeg": (.5, 1, .5), "LLeg": (.5, 1, .5)}
COL = {"Torso": (92, 98, 116), "Head": (226, 196, 170), "RArm": (120, 126, 146), "LArm": (74, 80, 96), "RLeg": (60, 62, 74), "LLeg": (44, 46, 56)}
FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
SUN = np.array([.45, .8, -.4]); SUN /= np.linalg.norm(SUN)
def box(cf, h, col, off=(0, 0, 0)):
    R, p = np.array(cf.R), np.array(cf.p)
    v = np.array([[x, y, z] for x in (-h[0], h[0]) for y in (-h[1], h[1]) for z in (-h[2], h[2])]) + np.array(off)
    v = v @ R.T + p
    return [(v[list(f)], col) for f in FACES]
def sword(cf, name):
    s = W.SWORDS[name]; R, p = np.array(cf.R), np.array(cf.p); x = s["x"]; out = []
    y0, y1 = s["e"][0][0], s["e"][-1][0]; ys = np.linspace(y0, y1, 13)
    big = name == W.BUST
    body, edge = ((86, 40, 44), (214, 170, 165)) if big else ((150, 158, 170), (236, 240, 246))
    T = lambda q: np.array(q) @ R.T + p
    for a, b in zip(ys, ys[1:]):
        ea, eb, sa, sb = (W._width(a, s["e"]), W._width(b, s["e"]), W._width(a, s["s"]), W._width(b, s["s"]))
        ma, mb = ea + min(.2, (sa - ea) * .3), eb + min(.2, (sb - eb) * .3)
        for sx in (-x, x):
            out.append((T([(sx, a, ma), (sx, b, mb), (sx, b, sb), (sx, a, sa)]), body))
            out.append((T([(0, a, ea), (0, b, eb), (sx, b, mb), (sx, a, ma)]), edge))
        out.append((T([(-x, a, sa), (-x, b, sb), (x, b, sb), (x, a, sa)]), edge if not big else body))
    g = s["guard"]
    from posecalc import CF
    out += box(cf, (.13, .09, (g[2] - g[1]) / 2), (60, 52, 50), (0, g[0], (g[1] + g[2]) / 2))
    out += box(cf, (.1, (g[0] - s["low"]) / 2, .1), (96, 60, 40), (0, (g[0] + s["low"]) / 2, 0))
    return out
def figure(P, swords=True):
    w = W.solve(P); q = []
    for k, h in SIZE.items():
        q += box(w[k], h, COL[k])
    q += box(w["Head"], (.45, .1, .02), (40, 30, 34), (0, .1, -.6))
    if swords:
        for s in "WO": q += sword(W.wcf(P, s), P["_"]["sword"][s])
    return q
def move(quads, yaw=0, at=(0, 0, 0)):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return [(v @ R.T + np.array(at), col) for v, col in quads]
class Cam:
    def __init__(s, eye, at, fov=None, scale=15, roll=0):
        s.eye = np.array(eye, float); f = np.array(at, float) - s.eye; f /= np.linalg.norm(f)
        r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
        s.M = np.array([r, u, f]); s.fov, s.scale = fov, scale
    def __call__(s, v, w, h):
        q = (v - s.eye) @ s.M.T
        if s.fov:
            k = h / 2 / math.tan(math.radians(s.fov) / 2) / np.maximum(q[..., 2], .05)
        else: k = np.full(q.shape[:-1], w / s.scale)
        return np.stack([w / 2 + q[..., 0] * k, h / 2 - q[..., 1] * k, q[..., 2]], -1)
def game(cz=0, cy=-.6, scale=15, cx=0):
    el, az = math.radians(35), math.radians(14); at = np.array([cx, cy, cz])
    return Cam(at + 60 * np.array([math.cos(az) * math.cos(el), math.sin(el), -math.sin(az) * math.cos(el)]), at, scale=scale)
def side(cz=0, cy=-.6, scale=15): return Cam((60, cy + 4, cz), (0, cy, cz), scale=scale)
def raster(img, zb, tri, col, write=True, alpha=None, eps=0):
    h, w = zb.shape; (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
    if min(z0, z1, z2) < .06: return
    a, b, c, d = max(0, int(min(x0, x1, x2))), min(w, int(max(x0, x1, x2)) + 2), max(0, int(min(y0, y1, y2))), min(h, int(max(y0, y1, y2)) + 2)
    D = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if a >= b or c >= d or abs(D) < 1e-9: return
    X, Y = np.arange(a, b)[None] + .5, np.arange(c, d)[:, None] + .5
    l0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / D; l1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / D; l2 = 1 - l0 - l1
    z = l0 * z0 + l1 * z1 + l2 * z2; sub = zb[c:d, a:b]; m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (z < sub + eps)
    if alpha is None: img[c:d, a:b][m] = col
    else: img[c:d, a:b][m] = img[c:d, a:b][m] * (1 - alpha) + np.array(col) * alpha
    if write: sub[m] = z[m]
def draw(quads, cam, w=300, h=260, fx=(), ground=-3.0, tiles=True, tilez=None, sky=(176, 184, 196), lines=()):
    """fx = [(점들, 색, 투명)] 반투명 다각형 · lines = [(점들, 색, 굵기)]"""
    W_, H_ = w * SS, h * SS; img = np.empty((H_, W_, 3)); img[:] = sky; zb = np.full((H_, W_), 1e9)
    if ground is not None:
        G = np.array([[x, ground, z] for x, z in ((-60, -80), (60, -80), (60, 80), (-60, 80))], float)
        n = 12
        for i in range(n):
            for j in range(n):
                q = np.array([G[0] + (G[2] - G[0]) * np.array([(i + a) / n, 0, (j + b) / n]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
                s = cam(q, W_, H_)
                for t in ((0, 1, 2), (0, 2, 3)): raster(img, zb, s[list(t)], (150, 150, 140))
        for (tx, tz, tc) in (tilez if tilez is not None else [(x, z, None) for x in (-6, 0, 6) for z in (0, -6, -12)] if tiles else []):
            q = np.array([[tx + a * 2.85, ground + .01, tz + b * 2.85] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); s = cam(q, W_, H_)
            for t in ((0, 1, 2), (0, 2, 3)): raster(img, zb, s[list(t)], tc or (166, 164, 152), eps=.02)
        sh = np.zeros((H_, W_, 3)); zs = zb.copy()
        for v, _ in quads:
            p = v - SUN * ((v[:, 1:2] - ground) / SUN[1]); p[:, 1] = ground + .02; s = cam(p, W_, H_)
            for t in ((0, 1, 2), (0, 2, 3)): raster(sh, zs, s[list(t)], 1, write=False, eps=.06)
        img = np.where(sh > 0, img * .62, img)
    for v, col in quads:
        n = np.cross(v[1] - v[0], v[2] - v[0]); n = n / (np.linalg.norm(n) + 1e-9)
        if n @ (cam.eye - v[0]) < 0: n = -n
        k = .55 + .5 * max(0, n @ SUN); s = cam(v, W_, H_)
        for t in ((0, 1, 2), (0, 2, 3)): raster(img, zb, s[list(t)], tuple(min(255, c * k) for c in col))
    for v, col, al in fx:
        v = np.array(v, float); s = cam(v, W_, H_)
        for i in range(1, len(v) - 1): raster(img, zb, s[[0, i, i + 1]], col, write=False, alpha=al)
    im = Image.fromarray(img.clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im)
    for v, col, wd in lines:
        s = cam(np.array(v, float), W_, H_)
        if (s[:, 2] > .1).all(): d.line([tuple(q[:2]) for q in s], fill=col, width=wd * SS)
    return im.resize((w, h), Image.LANCZOS)
F = lambda n: ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", n)
def sheet(out, ims, cols, title=None):
    """ims = [(글, 그림)]"""
    w, h = ims[0][1].size; top = 26 if title else 0
    S = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h + top), (29, 31, 37)); d = ImageDraw.Draw(S)
    if title: d.text((6, 3), title, font=F(15), fill=(230, 230, 235))
    for i, (t, im) in enumerate(ims):
        x, y = i % cols * w, i // cols * h + top; S.paste(im, (x, y)); d.multiline_text((x + 5, y + 3), t, font=F(13), fill=(20, 24, 90)); d.line([(x + w - 1, y), (x + w - 1, y + h)], fill=(90, 92, 100))
    S.save(out)


# ── 전쟁광 4판 그림 ─────────────────────────────────────────
class Clip:
    def __init__(s, name):
        import war_gen as M
        M.FULL.update(pickle.load(open(os.path.join(OUT, "war_full.pkl"), "rb")))
        s.name, s.at, s.length = name, lambda t: M.sample(name, t), M.FULL[name][-1][0]


def crescent(P, u):
    """Fx.KaiHit 의 초승달을 그대로(u = 친 뒤 초): 줄을 따라 30스터드, 15도"""
    R, a0, bow, n, out = 86, math.radians(15 - 90 - 10), math.radians(20), 30, []
    y0, z0 = -3 + 1.5 - R * math.sin(a0), -1.5 + R * math.cos(a0)
    at = lambda a, r: (0, y0 + math.sin(a) * r, z0 - math.cos(a) * r)  # noqa: E731
    for i in range(n):
        q = (i + .5) / n
        age = (u - .1 * q) / .24
        if 0 <= age < 1:
            th = (1.7 * math.sin(q * math.pi) ** .7 + .05) * (1 - age * .6) / 2
            a, b = a0 + bow * i / n, a0 + bow * (i + 1) / n
            out.append(([at(a, R - th), at(b, R - th), at(b, R + th), at(a, R + th)], (150, 22, 30), .95 * (1 - age)))
            out.append(([at(a, R - th * .5), at(b, R - th * .5), at(b, R + th * .3), at(a, R + th * .3)], (255, 120, 96), 1 - age))
    return out


def strip(name, out, hit=None, cols=12, w=165, h=150, scale=11.5):
    """0.05초 간격 띠(치기 0.3초 전까지의 예비와 친 뒤 0.7초부터는 0.1초)"""
    c, ims, i = Clip(name), [], 0
    while i * .05 <= c.length + 1e-6:
        t = round(i * .05, 3)
        i += 1
        if hit and i % 2 == 0 and not hit - .3 < t < hit + .7:
            continue
        P = c.at(t)
        fx = crescent(P, t - hit) if "Kaibyaku" in name and 0 <= t - hit < .35 else ()
        far = bool(fx)
        ims.append(("%.2f" % t, draw(figure(P), game(P["Root"][2] * .7 + .5, P["Root"][1] * .8 - .6, scale=scale) if not far else game(-7, 0, scale=26), w, h, fx=fx)))
    sheet(os.path.join(OUT, out), ims, cols, "%s  %.2f초" % (name, c.length))


def tips(items, out, w=520, h=440):
    """칼끝 자취: 0.01초마다 점, 0.05초마다 큰 점, 0.1초마다 시각"""
    ims = []
    for name, sword_, t0, t1, scale in items:
        c = Clip(name)
        cam = game(c.at((t0 + t1) / 2)["Root"][2] - .5, scale=scale)
        im = draw(figure(c.at(t1)), cam, w, h)
        d, pts = ImageDraw.Draw(im), []
        for i in range(int((t1 - t0) / .01) + 1):
            Q = c.at(t0 + i * .01)
            slot = "W" if Q["_"]["sword"]["W"] == sword_ else "O"
            pts.append(tuple(cam(np.array(W.wcf(Q, slot).pt((0, W.SWORDS[sword_]["e"][-1][0], 0))), w, h)[:2]))
        d.line(pts, fill=(150, 90, 90), width=1)
        for i, (x, y) in enumerate(pts):
            q = 3 if i % 5 == 0 else 1
            d.ellipse((x - q, y - q, x + q, y + q), fill=(170, 20, 30))
            if i % 10 == 0:
                d.text((x + 4, y - 6), "%.1f" % (t0 + i * .01), font=F(11), fill=(20, 20, 30))
        ims.append(("%s %.2f~%.2f" % (name, t0, t1), im))
    sheet(os.path.join(OUT, out), ims, 3)


def cam_strip(out, start="WarOrder", gap=.05, cols=10, w=260, h=146):
    """난무 컷신: 감독(CombatDirector)이 실제로 놓은 카메라와 몸 자리 그대로. 적 진영 칸과 허수아비 상자(사람 키)도 같이"""
    rows = [r for r in json.load(open(os.path.join(OUT, "war4_nanmu_cam.json"), encoding="utf-8")) if r["from"] == start and r["t"] >= 0]
    c = Clip(("Order" if start == "WarOrder" else "Riot") + ".Carnage")
    ims, want = [], 0.0
    ground = rows[0]["body"][1] - 3.0
    foes = [(10, 0), (16, -6), (22, 6), (28, 0), (34, -6), (40, 6)]
    for r in rows:
        if r["t"] < want - 1e-3 or r["t"] > c.length:
            continue
        want = r["t"] + gap
        b, k = np.array(r["body"][:3]), np.array(r["body"][3:]).reshape(3, 3)
        e, m = np.array(r["cam"][:3]), np.array(r["cam"][3:]).reshape(3, 3)
        quads = [(v @ k.T + b, col) for v, col in figure(c.at(r["t"]))]
        from posecalc import CF
        for x, z in foes:
            quads += box(CF(((1, 0, 0), (0, 1, 0), (0, 0, 1)), (x, ground + 1.4, z)), (1.2, 1.4, 1.2), (108, 128, 104))
        cam = Cam(e, e - m[:, 2], fov=70)
        cam.M = np.array([-m[0], m[1], m[2]])  # lune 의 CFrame.lookAt 은 숙임이 있으면 줄 = (−오른쪽, 위, 앞) 으로 나온다(로블록스와 다름)
        lines, u = [], r["t"] - 4.13
        if 0 <= u < .8:  # 바닥의 X(금)
            lines = [([(7, ground + .1, s * -9), (43, ground + .1, s * 9)], (150, 30, 34) if u < .3 else (60, 50, 44), 2) for s in (-1, 1)]
        im = draw(quads, cam, w, h, ground=ground, tilez=[(10 + 6 * i, 6 * j, None) for i in range(6) for j in (-1, 0, 1)] + [(-6 * i, 6 * j, (150, 160, 168)) for i in range(2) for j in (-1, 0, 1)], lines=lines)
        ims.append(("%.2f" % r["t"], im))
    sheet(os.path.join(OUT, out), ims, cols, "난무 컷신 카메라 그대로 (%s 에서 시작)" % start)


SHOTS = {"Tajo": ("Order.Tajo", None), "Reves": ("Order.Reves", None), "Estocada": ("Order.Estocada", None), "Slam": ("Riot.Slam", .74), "Upswing": ("Riot.Upswing", .96), "Kaibyaku": ("Riot.Kaibyaku", 1.54),
         "SwapOrder": ("Order.CarnageSwap", None), "SwapRiot": ("Riot.CarnageSwap", None), "Carnage": ("Order.Carnage", None), "CarnageRiot": ("Riot.Carnage", None)}
SHOTS.update({k + g: (g + "." + k, None) for g in ("Order", "Riot") for k in ("Hit", "Drop", "Guard", "Dodge", "Fidget")})

if __name__ == "__main__":
    for key in sys.argv[1:] or [*SHOTS, "cam", "path"]:
        if key == "cam":
            cam_strip("war4_nanmu_cam.png")
        elif key == "path":
            tips([("Order.Tajo", W.CLAY, 0, 1.1, 17), ("Order.Reves", W.CLAY, 0, 1.2, 17), ("Order.Estocada", W.CLAY, 0, 1.3, 26), ("Riot.Slam", W.BUST, 0, 1.3, 23), ("Riot.Upswing", W.BUST, 0, 1.5, 19), ("Riot.Kaibyaku", W.BUST, 0, 2.5, 22)], "war4_tip_path.png")
        else:
            strip(SHOTS[key][0], "war4_%s.png" % key, SHOTS[key][1])
        print("그림", key)
