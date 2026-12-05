# -*- coding: utf-8 -*-
"""draw_ui.py — 전투 UI 그림(검은 목판을 파낸 흰 선 + 붉은 잉크 하나). 2026-12-04 총괄.

기준(사용자 "AI 슬롭 티 나지 않도록 … 사람이 그린 것처럼"): 상자 속 상자·옆 색 막대·모서리 꺾쇠·알약 꼬리표·장식용 빛 금지.
한 생각(De profundis = 깊은 곳에서 → 목판화), 잉크 셋(검정 #15110F · 흰 #EBE2CD · 붉은 #D8392C), 붉은색은 위험·지금에만.

돌리기: python tools/ui/draw_ui.py [이름…] → tools/ui/out/<이름>.png
올리기: 스튜디오 애셋 관리자에서 PNG 를 올리고 번호를 src/client/UiSkin.luau 에 적는다(CreateAssetAsync 는 아직 막혀 있다 — 2026-12-04 확인)
그림을 바꿔 끼울 때는 UiSkin.luau 의 번호만 바꾸면 된다.
"""
import math
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INK, BONE, RED = "#15110f", "#ebe2cd", "#d8392c"
R = random.Random(7)


def line(x1, y1, x2, y2, w=1.0, c=BONE):
    """손으로 판 선: 양끝이 가늘고 가운데가 굵다"""
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    t = 0.35 + R.random() * 0.3
    mx, my = x1 + dx * t, y1 + dy * t
    return f'<path d="M{x1:.1f},{y1:.1f} L{mx + nx:.1f},{my + ny:.1f} L{x2:.1f},{y2:.1f} L{mx - nx:.1f},{my - ny:.1f}Z" fill="{c}"/>'


def circle(cx, cy, r, w, sq=1.0, rot=0.0):
    n, pts = max(24, int(r)), []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        rr = r + R.uniform(-0.35, 0.35)
        x, y = rr * math.cos(a), rr * math.sin(a) * sq
        pts.append(f"{cx + x * math.cos(rot) - y * math.sin(rot):.1f},{cy + x * math.sin(rot) + y * math.cos(rot):.1f}")
    return f'<polyline points="{" ".join(pts)}" fill="none" stroke="{BONE}" stroke-width="{w}"/>'


def star(cx, cy, r):
    p = []
    for k in range(16):
        a = math.pi * k / 8 - math.pi / 2
        rr = r if k % 2 == 0 else r * 0.26
        rr = r * 0.6 if k % 4 == 2 else rr
        p.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(p)}" fill="{BONE}"/>'


def plate_callisto():
    """별지도 원판 — 눈금 고리 · 북두칠성(붉은 실) · 둘레로 갈수록 촘촘한 밤하늘"""
    s, C = [f'<circle cx="210" cy="210" r="205" fill="{INK}"/>'], 210
    for rr, w in ((204, 3.2), (196, 1), (180, 1), (176, 2.2), (118, 0.8), (62, 0.8)):
        s.append(circle(C, C, rr, w))
    for k in range(144):
        a = math.radians(k * 2.5)
        r0 = 180 if k % 12 == 0 else 188
        s.append(line(C + r0 * math.cos(a), C + r0 * math.sin(a), C + 196 * math.cos(a), C + 196 * math.sin(a), 2.4 if k % 12 == 0 else 1.1))
    for k in range(12):
        a = math.radians(k * 30 + 15)
        s.append(line(C + 14 * math.cos(a), C + 14 * math.sin(a), C + 175 * math.cos(a), C + 175 * math.sin(a), 0.9))
    dip = [(92, 262), (136, 232), (178, 226), (222, 218), (238, 262), (306, 258), (308, 200)]
    y = 36
    while y < 386:
        half = math.sqrt(max(0, 174 ** 2 - (y - C) ** 2))
        x = C - half
        while x < C + half:
            x2 = min(x + R.uniform(10, 34), C + half)
            mx = (x + x2) / 2
            edge = math.hypot(mx - C, y - C) / 174
            if min(math.hypot(mx - px, (y - py) * 1.2) for px, py in dip) > 36 and R.random() < 0.25 + 0.75 * edge:
                s.append(line(x, y, x2, y + R.uniform(-0.6, 0.6), 1.1 + 2.0 * edge))
            x = x2 + R.uniform(2, 5)
        y += 5.2
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)):
        s.append(f'<line x1="{dip[a][0]}" y1="{dip[a][1]}" x2="{dip[b][0]}" y2="{dip[b][1]}" stroke="{RED}" stroke-width="3.4"/>')
    for k, (x, y) in enumerate(dip):
        s.append(f'<circle cx="{x}" cy="{y}" r="{9 if k != 3 else 7}" fill="{INK}"/>' + star(x, y, 17 if k != 3 else 12))
    return s, 420, 420


def dodeca(cx, cy, size, ax, ay, az, s, step, red_face=None):
    """정십이면체 판화: 보이는 면마다 나란한 선, 빛 받는 면일수록 굵게"""
    p = (1 + 5 ** 0.5) / 2
    V = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for a in (-1 / p, 1 / p):
        for b in (-p, p):
            V += [(0, a, b), (a, b, 0), (b, 0, a)]

    def rot(v):
        x, y, z = v
        y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
        x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
        return x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az), z

    W = [rot(v) for v in V]
    faces = []
    for a in (-1, 1):                                  # 면 법선 = 정이십면체 꼭짓점 (0, ±1, ±p) 돌림
        for b in (-p, p):
            for n in ((a, 0, b), (0, b, a), (b, a, 0)):
                n = rot(n)
                d = sorted(range(20), key=lambda i: -sum(W[i][k] * n[k] for k in range(3)))[:5]
                faces.append((n, d))
    light = (-0.55, -0.65, 0.53)
    vis = []
    for n, ids in faces:
        L = math.sqrt(sum(c * c for c in n))
        if n[2] / L > 0.02:
            mx, my = sum(W[i][0] for i in ids) / 5, sum(W[i][1] for i in ids) / 5
            ids = sorted(ids, key=lambda i: math.atan2(W[i][1] - my, W[i][0] - mx))
            vis.append((sum(n[k] * light[k] for k in range(3)) / L, [(cx + W[i][0] * size, cy + W[i][1] * size) for i in ids], n))
    if red_face is not None:
        red_face = max(range(len(vis)), key=lambda i: vis[i][2][2])          # 이쪽을 가장 바로 보는 면
    for k, (lum, poly, n) in enumerate(vis):
        s.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in poly)}" fill="{INK}"/>')
        ang = math.atan2(n[1], n[0]) + 0.5
        ux, uy, vx, vy = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
        ts = [x * vx + y * vy for x, y in poly]
        t = min(ts) + step * 0.6
        bright = max(0.0, lum)
        while t < max(ts):
            hit = []
            for i in range(5):
                (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 5]
                a, b = x1 * vx + y1 * vy - t, x2 * vx + y2 * vy - t
                if a * b < 0:
                    f = a / (a - b)
                    hit.append((x1 + (x2 - x1) * f, y1 + (y2 - y1) * f))
            if len(hit) == 2 and (bright > 0.12 or R.random() < 0.45):
                (x1, y1), (x2, y2) = hit
                s.append(line(x1 + (x2 - x1) * 0.03, y1 + (y2 - y1) * 0.03, x2 - (x2 - x1) * 0.03, y2 - (y2 - y1) * 0.03,
                              0.8 + bright * step * 0.95, RED if red_face == k else BONE))
            t += step
        for i in range(5):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 5]
            s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{BONE}" stroke-width="{2.6 if size > 40 else 1.8}" stroke-linecap="round"/>')


def plate_debug():
    """정십이면체 코어 + 위성 셋. 판이 가로로 어긋나게 찍혔다(버그)"""
    s = []
    for r, sq, rot, w in ((196, 0.34, -0.32, 2.0), (190, 0.32, -0.32, 0.8)):
        s.append(circle(210, 210, r, w, sq, rot))
    back, front = [], []
    for k, (a, z) in enumerate(((0.95, 36), (2.75, 30), (5.75, 26))):
        x, y = 193 * math.cos(a), 193 * 0.33 * math.sin(a)
        cx, cy = 210 + x * math.cos(-0.32) - y * math.sin(-0.32), 210 + x * math.sin(-0.32) + y * math.cos(-0.32)
        dodeca(cx, cy, z * 0.62, 0.4 + k, 0.7 * k, 0.2, back if math.sin(a) < 0 else front, 4.4)
    core = []
    dodeca(210, 210, 60, 0.42, 0.5, 0.12, core, 6.6, red_face=0)
    body = "".join(s + back + core + front)
    # 어긋난 띠: 같은 그림을 가로로 잘라 옆으로 민다
    out = []
    cuts = ((0, 158, 0), (158, 11, 15), (169, 74, 0), (243, 7, -13), (250, 13, 9), (263, 157, 0))          # (위, 높이, 밀림) 손으로 정함
    for i, (y, h, dx) in enumerate(cuts):
        out.append(f'<clipPath id="c{i}"><rect x="-40" y="{y}" width="500" height="{h}"/></clipPath><g clip-path="url(#c{i})"><g transform="translate({dx},0)">{body}</g></g>')
    return out, 420, 420


def brush():
    up, dn, w, h = [], [], 160, 18
    for k in range(41):
        t = k / 40
        th = h * (0.25 + 0.75 * math.sin(math.pi * min(1, t * 1.25 + 0.06)) ** 0.6) / 2.9 if t < 0.82 else h * (1 - t) * 1.2
        yy = h / 2 + math.sin(t * 5) * 1.0
        up.append(f"{2 + t * (w - 4):.1f},{yy - th + R.uniform(-.6, .6):.1f}")
        dn.append(f"{2 + t * (w - 4):.1f},{yy + th + R.uniform(-.6, .6):.1f}")
    return [f'<polygon points="{" ".join(up + dn[::-1])}" fill="#fff"/>'], w, h          # 흰색으로 뽑아 게임에서 물들인다


def planks(x, y, w, h, rows, nails, shape=None):
    """나무 간판: 같은 두께 널을 가지런히 잇고 양 끝에 못을 줄 맞춰 박는다. nails = 못 자리 x 들. shape = 바깥 모양(없으면 네모)"""
    out, ph = [], h / rows
    for r in range(rows):
        y0 = y + r * ph
        tone = ("#2b2018", "#33271d", "#261c15", "#2f231a")[(r * 3 + 1) % 4]
        out.append(f'<rect x="{x}" y="{y0:.1f}" width="{w}" height="{ph + 0.5:.1f}" fill="{tone}"/>')
        for k in range(max(5, int(ph / 5))):                               # 나뭇결: 길고 얇은 파낸 선
            yy = y0 + 4 + (ph - 8) * (k + R.uniform(0.1, 0.9)) / max(5, int(ph / 5))
            xx = x + R.uniform(-0.1, 0.5) * w
            out.append(line(xx, yy, xx + R.uniform(0.35, 0.8) * w, yy + R.uniform(-1.2, 1.2), R.uniform(1.3, 3.8), R.choice(("#150f0b", "#150f0b", "#150f0b", "#46362a"))))
        if rows > 2 and r % 3 == 1:                                         # 옹이
            kx, ky = x + R.uniform(0.2, 0.8) * w, y0 + ph * R.uniform(0.4, 0.6)
            for q in range(3):
                out.append(f'<ellipse cx="{kx:.1f}" cy="{ky:.1f}" rx="{5 + q * 5.5}" ry="{2.4 + q * 2.5}" fill="none" stroke="#150f0b" stroke-width="{2.6 - q * 0.5}"/>')
        if r:                                                              # 널 사이 틈
            out.append(f'<rect x="{x}" y="{y0 - 1.5:.1f}" width="{w}" height="3" fill="#0b0806"/><rect x="{x}" y="{y0 + 1.5:.1f}" width="{w}" height="1.1" fill="#463628"/>')
        for nx in nails:
            for ny in ((y0 + ph * 0.28, y0 + ph * 0.72) if ph > 44 else (y0 + ph / 2,)):
                out.append(f'<circle cx="{nx}" cy="{ny:.1f}" r="3.6" fill="#0b0806"/><path d="M{nx - 2.4},{ny - 0.6:.1f} A2.6,2.6 0 0 1 {nx + 1.8},{ny - 1.7:.1f}" fill="none" stroke="#b9ad97" stroke-width="1.3"/>')
    clip = shape or f"M{x},{y} h{w} v{h} h{-w}z"
    return [f'<clipPath id="pk"><path d="{clip}"/></clipPath><g clip-path="url(#pk)">{"".join(out)}</g><path d="{clip}" fill="none" stroke="#0b0806" stroke-width="5"/><path d="{clip}" fill="none" stroke="#4a392b" stroke-width="1.4"/>']


def sign_page():
    return planks(3, 3, 774, 894, 12, (21, 759)), 780, 900


def sign_wood():
    """크기가 변하는 판의 바탕: 사방으로 이어 붙는 무늬(512×208, 널 4장). 늘리지 않으니 어떤 크기에서도 안 깨진다"""
    w, ph, out = 512, 52, []
    for r in range(4):
        y0 = r * ph
        out.append(f'<rect x="-512" y="{y0}" width="1536" height="{ph}" fill="{("#2c2119", "#31261c", "#291e17", "#2f241b")[r]}"/>')
        grain = []
        for k in range(11):                                                 # 나뭇결: 가늘고 긴 선(글자가 위에 놓이므로 옅게)
            yy, xx = y0 + 6 + (ph - 12) * (k + R.uniform(0.1, 0.9)) / 11, R.uniform(0, w)
            grain.append(line(xx, yy, xx + R.uniform(0.3, 0.8) * w, yy + R.uniform(-0.8, 0.8), R.uniform(0.9, 2.0), R.choice(("#1d1510", "#1d1510", "#1d1510", "#3e3024"))))
        g = "".join(grain)
        out += [g, f'<g transform="translate(-{w},0)">{g}</g>']
        out.append(f'<rect x="-512" y="{y0}" width="1536" height="1.5" fill="#463628"/><rect x="-512" y="{y0 + ph - 2}" width="1536" height="2" fill="#0f0a07"/>')
    return out, w, 208


def sign_rim():
    """판 테두리 + 네 모서리 못(가운데는 비어 있다, 9칸 늘리기)"""
    out = ['<rect x="1.5" y="1.5" width="93" height="93" fill="none" stroke="#0b0806" stroke-width="3"/><rect x="4" y="4" width="88" height="88" fill="none" stroke="#54412f" stroke-width="1.4"/>']
    for nx in (13, 83):
        for ny in (13, 83):
            out.append(f'<circle cx="{nx}" cy="{ny}" r="3.6" fill="#0b0806"/><path d="M{nx - 2.4},{ny - 0.6} A2.6,2.6 0 0 1 {nx + 1.8},{ny - 1.7}" fill="none" stroke="#b9ad97" stroke-width="1.3"/>')
    return out, 96, 96


def sign_arrow():
    d = "M3,3 H134 L157,24 L134,45 H3Z"
    return planks(3, 3, 154, 42, 1, (13, 133), d), 160, 48


def word(text, size):
    w = int(size * len(text) * 1.0 + 24)
    return [f'<text x="8" y="{size * 0.98:.0f}" font-family="Noto Serif KR" font-weight="900" font-size="{size}" letter-spacing="{-size * 0.055:.1f}" fill="{BONE}">{text}</text>'], w, int(size * 1.3)


def seal(text, w, h, size):
    """붉은 도장: 거칠게 찍힌 붉은 판에서 글자와 안쪽 테두리를 파냈다. 잉크가 덜 묻은 자리가 드문드문 있다"""
    def rough(m, j, step=13):
        p = [(x, m + R.uniform(0, j)) for x in range(m + 3, w - m - 3, step)] + [(w - m - R.uniform(0, j), y) for y in range(m + 3, h - m - 3, step)]
        return p + [(x, h - m - R.uniform(0, j)) for x in range(w - m - 3, m + 3, -step)] + [(m + R.uniform(0, j), y) for y in range(h - m - 3, m + 3, -step)]

    def pts(p):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)

    s = [f'<polygon points="{pts(rough(2, 2.4))}" fill="{RED}"/>', f'<polygon points="{pts(rough(8, 1.2, 17))}" fill="none" stroke="{INK}" stroke-width="1.8"/>']
    for x0, side in ((16, 1), (w - 16, -1)):                                  # 양옆에 파낸 빗금
        for k in range(6):
            s.append(line(x0 + side * k * 5.2, 15 + k * 1.2, x0 + side * k * 5.2, h - 15 - k * 1.2, 2.6 - k * 0.3, INK))
    s.append(f'<text x="{w / 2}" y="{h / 2 + size * 0.355:.0f}" text-anchor="middle" font-family="Noto Serif KR" font-weight="900" font-size="{size}" letter-spacing="1" fill="{BONE}">{text}</text>')
    for _ in range(46):                                                       # 덜 찍힌 자리
        x, y = R.uniform(6, w - 6), R.choice((R.uniform(3, 12), R.uniform(h - 12, h - 3), R.uniform(6, h - 6)))
        s.append(line(x, y, x + R.uniform(3, 11), y + R.uniform(-0.6, 0.6), R.uniform(0.7, 1.7), INK))
    return s, w, h


ITEMS = {  # 이름: (그림, 배율, 거칠기)
    "SignPage": (sign_page(), 1.13, 0),
    "SignWood": (sign_wood(), 2, 0),
    "SignArrow": (sign_arrow(), 3, 0),
    "SignRim": (sign_rim(), 3, 0),
    "BossPlate_Callisto": (plate_callisto(), 2, 2),
    "BossPlate_Debug": (plate_debug(), 2, 1.6),
    "BossTitle_Callisto": (word("칼리스토", 72), 2, 2),
    "BossTitle_Debug": (word("디버그", 72), 2, 2),
    "Brush": (brush(), 2, 0),
    "TurnStart": (seal("턴 시작", 240, 72, 38), 3, 1.1),
}


def shoot(name, svg, w, h, k, rough):
    html = f"""<!doctype html><meta charset="utf-8"><style>*{{margin:0}}body{{width:{w}px;height:{h}px;overflow:hidden;background:transparent}}</style>
<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs><filter id="rough" color-interpolation-filters="sRGB" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence baseFrequency=".045" numOctaves="3" seed="3"/><feDisplacementMap in="SourceGraphic" scale="{rough}"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".012 .5" numOctaves="3" seed="5"/><feColorMatrix values="0 0 0 0 .8 0 0 0 0 .74 0 0 0 0 .6 0 0 0 .9 -.3"/></filter></defs>
<g {'filter="url(#rough)"' if rough else ''}>{''.join(svg)}</g></svg>"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = os.path.join(tmp, "a.html")
        open(src, "w", encoding="utf-8").write(html)
        png = os.path.join(OUT, name + ".png")
        # 창이 너무 작으면 크롬이 키우므로 넉넉히 찍고 자른다
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={k}", "--default-background-color=00000000",
                        "--window-size=820,940", "--user-data-dir=" + os.path.join(tmp, "p"), "--screenshot=" + png, "file:///" + src.replace("\\", "/")],
                       capture_output=True, timeout=90, check=True)
    im = Image.open(png).convert("RGBA").crop((0, 0, int(w * k), int(h * k)))
    if name.startswith("BossTitle"):
        im = im.crop(im.getbbox())
    assert max(im.size) <= 1024, (name, im.size)
    im.save(png)
    return list(im.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, ((svg, w, h), k, rough) in ITEMS.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        print(name, shoot(name, svg, w, h, k, rough))


if __name__ == "__main__":
    main()
