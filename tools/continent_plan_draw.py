# -*- coding: utf-8 -*-
"""
continent_plan_draw.py — 대륙 합치기 구상(2026-12-25). 설계서: 회사/대륙_합치기_구상.md

사용자가 준 판타지 지도는 모양만 참고한다(북쪽 설산 띠, 가운데 초원, 서쪽 사막, 동남쪽 붉은 땅, 남쪽 습지, 뜯긴 해안과 섬 줄).
지역 상자 크기 = 2026-12-25 스튜디오에서 잰 값. 지역은 돌리지 않고 옮기기만 한다(문 방향이 그대로).
좌표: 스터드, x 동쪽 +, z 남쪽 +. 해안은 200 짜리 네모 줄(곡선 없음). 아래는 전부 손 표다.
돌리기: python tools/continent_plan_draw.py
"""
import math

OUT, C = "C:/claude/대륙_구상도.png", 200
# ================================================================ 해안: 줄(z 200씩)마다 땅인 칸 [a, b)
LAND = [
    [(5, 8), (14, 17), (30, 34)], [(4, 10), (13, 18), (28, 36)], [(2, 19), (21, 25), (27, 37)], [(2, 19), (20, 37)], [(1, 28), (29, 37)],
    [(1, 29), (31, 37)], [(2, 29), (32, 37)], [(2, 30), (33, 37)], [(1, 30), (34, 36)], [(1, 30)],
    [(1, 29)], [(2, 28), (33, 34)], [(2, 31)], [(2, 37)], [(2, 37)],
    [(2, 37)], [(1, 37)], [(2, 38)], [(2, 38)], [(3, 38)],
    [(2, 37)], [(2, 37)], [(1, 37)], [(1, 37)], [(0, 38)],
    [(1, 38)], [(1, 37)], [(1, 37)], [(1, 32)], [(1, 31)],
    [(1, 12), (13, 32)], [(1, 12), (13, 32)], [(1, 9), (12, 32)], [(1, 7), (9, 32)], [(1, 7), (9, 33)],
    [(0, 7), (9, 33)], [(1, 7), (9, 32)], [(1, 6), (9, 31)], [(2, 6), (9, 31)], [(3, 5), (10, 31)],
    [(10, 31)], [(11, 23), (25, 28)], [(12, 15), (17, 22), (26, 27)], [(18, 21)],
]
ISLES = [(0, 400, 2300, 2700), (100, 300, 2900, 3100), (7600, 7900, 900, 1300), (7700, 8000, 1600, 2100), (7500, 7700, 2300, 2500), (7000, 7300, 5900, 6200), (7500, 7800, 6100, 6600), (6900, 7100, 6500, 6700),
         (7200, 7500, 7000, 7400), (6400, 6700, 8300, 8800), (6900, 7100, 8600, 8900), (700, 1100, 8200, 8500), (4500, 4800, 8700, 9100)]
# ================================================================ 지역 (이름, x, z, 폭, 깊이, 색, 글, 지금 자리)
R = {
    "설원": (420, 420, 3300, 2500, (226, 234, 242), "슈네라이히 · 슈네", "-5450, -4432"),
    "광산": (4000, 700, 1550, 1400, (150, 140, 134), "돌산과 갱", "약 500, -3850"),
    "평원": (640, 3300, 1400, 860, (150, 170, 84), "절화 · 프리미야", "-180, 110"),
    "탑의 성역": (2950, 3400, 1370, 1380, (176, 178, 196), "대륙 한가운데\n심연을 막은 탑", "-287, -2144"),
    "숲": (4560, 2700, 2830, 2870, (74, 112, 58), "하이우드 · 엘더", "-1787, -255"),
    "사막": (230, 4440, 1980, 1920, (214, 168, 96), "협곡 · 제니스", "새로 지음"),
    "지열지대": (4060, 5980, 2140, 2200, (166, 74, 48), "칼로도르 · 이그너스", "-2162, -3804"),
    "늪지대": (2000, 6650, 1900, 1220, (104, 116, 78), "미스트마이어 · 메리아", "1394, 468"),
}
# ================================================================ 이어 주는 땅에 붙일 성격(빈 땅으로 두지 않는다)
WILD = [
    ("가", 1050, 3180, "눈 녹은 들: 눈과 풀이 섞인 비탈, 개울"), ("나", 6400, 1000, "얼음 반도: 난파선과 얼음 굴(뒤에)"), ("다", 2300, 3600, "순례길: 여섯 지역 길이 탑으로 모인다"),
    ("라", 3100, 5450, "마른 들: 풀이 듬성해지는 초원, 버려진 역참"), ("마", 800, 7000, "해적 반도: 숨은 포구(뒤에)"), ("바", 4900, 5800, "재의 들: 숲이 타다 멎은 자리"),
    ("사", 3000, 8060, "검은 갯벌: 썰물에만 드러나는 통나무 길"), ("아", 3350, 3020, "돌 고개: 설산 줄기를 넘는 두 고갯길"),
]
BUILT = {"설원": (670, 605, 2800, 2130), "지열지대": (4245, 6155, 1770, 1850)}  # 이미 지은 땅. 둘레 고리(폭 약 175~250)를 새로 붙여 키운다
PORTS = [("절화 나루", 600, 3900), ("사막 서쪽 포구", 210, 4900), ("칼로도르 나루", 6340, 7250), ("숲 동쪽 포구", 7560, 4600), ("설원 얼음 항구", 3780, 560)]
# ================================================================ 길 (이름, 점). 끝점은 지역 문 자리
ROADS = [
    ("절화 → 탑의 성역", [(2040, 3800), (2300, 3900), (2600, 3950), (2950, 4000)]), ("설원 남문 → 절화", [(1700, 2920), (1600, 3050), (1350, 3150), (1350, 3300)]),
    ("설원 동문 → 광산", [(3720, 1500), (4000, 1500)]), ("설원 → 탑의 성역(돌 고개)", [(2900, 2920), (3050, 3060), (3400, 3180), (3550, 3400)]),
    ("광산 → 탑의 성역(돌 고개)", [(4400, 2100), (4250, 2500), (3950, 2900), (3800, 3400)]), ("탑의 성역 → 숲", [(4320, 4050), (4560, 4050)]),
    ("절화 → 사막 휴식처", [(1000, 4160), (820, 4300), (640, 4370), (600, 4440)]), ("탑의 성역 → 늪", [(3500, 4780), (3400, 5200), (3000, 5700), (2900, 6250), (2950, 6650)]),
    ("숲 → 지열지대", [(5300, 5570), (5200, 5780), (5300, 5980)]), ("늪 → 지열지대 서문", [(3900, 7050), (4060, 7030)]),
    ("사막 → 마른 들", [(2210, 5350), (2300, 5380), (2700, 5450), (3080, 5600)]),
]
RIVERS = [
    [(3000, 2940), (2700, 3020), (2350, 3080), (2350, 3250), (1900, 3200), (600, 3150), (380, 3150)], [(4300, 2300), (4450, 2650), (4450, 3900), (4440, 5000), (4300, 5500), (4700, 5720), (6100, 5700), (6300, 5700)],
    [(2700, 5000), (2500, 5600), (2350, 6100), (2500, 6450), (2600, 6650)], [(2300, 7870), (2150, 8020), (1900, 8000), (1800, 7980)],
]
PEAKS = [  # 이어 주는 땅의 돌산(x, z, 크기). 앞줄이 뒤에 온다
    (3650, 700, 230), (3750, 1150, 200), (5800, 700, 210), (6100, 500, 170), (6700, 700, 200), (5750, 1700, 190), (900, 3090, 130), (2150, 3110, 150), (2560, 3140, 170), (3850, 3000, 170), (4700, 2400, 230), (5300, 2420, 200), (5850, 2520, 160),
    (2350, 4350, 190), (2600, 4650, 220), (2350, 4900, 170), (2430, 5800, 170), (3650, 5250, 170), (3950, 5450, 200), (6330, 6500, 150), (6300, 6900, 140), (900, 6700, 170), (1050, 7250, 190),
]


def lands():
    return [(a * C, b * C, i * C, i * C + C) for i, row in enumerate(LAND) for a, b in row]


def on_land(x, z):
    i = int(z // C)
    return 0 <= i < len(LAND) and any(a * C <= x < b * C for a, b in LAND[i])


def length(p):
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def check():
    bad = []
    box = {n: (v[0], v[0] + v[2], v[1], v[1] + v[3]) for n, v in R.items()}
    for n, b in box.items():
        pts = [(x, z) for x in range(b[0], b[1], 50) for z in range(b[2], b[3], 50)]
        wet = sum(not on_land(*p) for p in pts) / len(pts)
        if wet > 0:
            bad.append("%s 의 %.0f%% 가 바다" % (n, wet * 100))
        for m, c in box.items():
            if n < m and b[0] < c[1] and c[0] < b[1] and b[2] < c[3] and c[2] < b[3]:
                bad.append("지역 겹침 %s ↔ %s" % (n, m))
    for n, p in ROADS:
        for a, b in zip(p, p[1:]):
            for i in range(21):
                q = (a[0] + (b[0] - a[0]) * i / 20, a[1] + (b[1] - a[1]) * i / 20)
                if not on_land(*q):
                    bad.append("길 %s 가 바다 위 (%d, %d)" % (n, *q))
                    break
    area = sum((b[1] - b[0]) * (b[3] - b[2]) for b in lands())
    reg = sum(v[2] * v[3] for v in R.values())
    xs = [b[0] for b in lands()] + [b[1] for b in lands()]
    print("대륙 %d×%d, 땅 %.1f백만, 지역이 %.0f%%, 이어 주는 땅 %.0f%%" % (max(xs) - min(xs), len(LAND) * C, area / 1e6, 100 * reg / area, 100 - 100 * reg / area))
    tc = R["탑의 성역"]
    print("탑의 성역 가운데 (%d, %d), 대륙 가운데 (%d, %d)" % (tc[0] + tc[2] / 2, tc[1] + tc[3] / 2, (max(xs) + min(xs)) / 2, len(LAND) * C / 2))
    for n, p in ROADS:
        print("  %-18s %5d  걷기 %3d초  말(60) %2d초" % (n, length(p), length(p) / 16, length(p) / 60))
    for b in bad:
        print("  !", b)
    print("문제", len(bad))
    return bad


def draw():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    S, M, PANEL = 0.2, 130, 760
    mw, mh = int(8200 * S), int(9400 * S)
    W, H = mw + M * 2 + PANEL, mh + M + 90
    F = lambda n, b=False: ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf" if b else "C:/Windows/Fonts/malgun.ttf", n)  # noqa: E731
    P = lambda x, z: (M + (x + 100) * S, M + (z + 100) * S)  # noqa: E731
    rects = [(P(b[0], 0)[0], P(0, b[2])[1], P(b[1], 0)[0], P(0, b[3])[1]) for b in lands() + ISLES]
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for q in rects:
        md.rectangle(q, fill=255)
    # 바다: 해안에서 멀수록 어둡다. 그 위에 물결 테 세 줄
    glow = np.asarray(mask.filter(ImageFilter.GaussianBlur(60)), float)[..., None] / 255
    sea = np.array([46, 72, 80]) + (np.array([98, 146, 150]) - np.array([46, 72, 80])) * np.clip(glow * 1.9, 0, 1)
    # 땅 색 = 가까운 지역 색을 거리로 섞는다
    yy, xx = np.mgrid[0:H, 0:W]
    wx, wz = (xx - M) / S - 100, (yy - M) / S - 100
    acc, tot = np.zeros((H, W, 3)), np.zeros((H, W, 1))
    for v in R.values():
        dx = np.maximum(np.maximum(v[0] - wx, wx - v[0] - v[2]), 0)
        dz = np.maximum(np.maximum(v[1] - wz, wz - v[1] - v[3]), 0)
        w = (1 / (np.hypot(dx, dz) + 130) ** 2.6)[..., None]
        acc += w * np.array(v[4])
        tot += w
    snow = np.clip((2500 - wz) / 500, 0, 1)[..., None] * 0.75
    land = acc / tot * (1 - snow) + np.array([222, 230, 236]) * snow
    rng = np.random.default_rng(3)
    grain = np.asarray(Image.fromarray(rng.integers(0, 255, (H // 5 + 1, W // 5 + 1), dtype=np.uint8)).resize((W, H), Image.BICUBIC), float)[..., None]
    land = land * (0.93 + 0.14 * grain / 255)
    m = np.asarray(mask)[..., None] / 255
    im = Image.fromarray(np.clip(sea * (1 - m) + land * m, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for k, a in ((25, 60), (17, 100), (9, 150)):
        ring = mask.filter(ImageFilter.MaxFilter(k))
        edge = Image.fromarray(np.asarray(ring) - np.asarray(ring.filter(ImageFilter.MinFilter(3))))
        im.paste((214, 232, 230), (0, 0), edge.point(lambda v, a=a: v * a // 255))
    edge = Image.fromarray(np.asarray(mask) - np.asarray(mask.filter(ImageFilter.MinFilter(5))))
    im.paste((52, 40, 30), (0, 0), edge)
    d = ImageDraw.Draw(im, "RGBA")

    def text(x, y, s, f, fill=(255, 255, 255), anchor="mm", halo=3, hc=(38, 28, 20)):
        d.multiline_text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=halo, stroke_fill=hc, align="center", spacing=4)
    for r in RIVERS:
        p = [P(*q) for q in r]
        d.line(p, fill=(40, 60, 70), width=9, joint="curve")
        d.line(p, fill=(150, 192, 200), width=5, joint="curve")

    def rock(x, z, s, col):  # 네모 돌산: 큰 상자에 작은 상자가 붙은 무리
        for ox, oz, k in ((-0.75, 0.1, 0.55), (0.7, 0.05, 0.62), (0, 0, 1.0)):
            cx, cy = P(x + ox * s, z + oz * s)
            w, h = s * k * S * 0.52, s * k * S * 1.15
            d.rectangle([cx - w, cy - h, cx + w, cy + s * S * 0.3], fill=col, outline=(40, 30, 24), width=2)
            d.rectangle([cx + w * 0.25, cy - h + 2, cx + w - 1, cy + s * S * 0.3 - 1], fill=(30, 20, 16, 80))
    for x, z, s in sorted(PEAKS, key=lambda q: q[1]):
        rock(x, z, s, (206, 212, 218) if z < 2500 else (176, 170, 160) if z < 3200 else (172, 126, 88) if x < 3000 or z > 5000 else (130, 122, 104))
    for n, p in ROADS:
        q = [P(*a) for a in p]
        d.line(q, fill=(70, 44, 26), width=9, joint="curve")
        d.line(q, fill=(248, 226, 170), width=5, joint="curve")
    for n, (x, z, w, h, col, sub, old) in R.items():
        a, b = P(x, z), P(x + w, z + h)
        d.rectangle([a, b], fill=col + (120,), outline=(36, 26, 20), width=4)
        if n in BUILT:
            q = BUILT[n]
            d.rectangle([P(q[0], q[1]), P(q[0] + q[2], q[1] + q[3])], outline=(60, 44, 34, 150), width=2)
        text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 24, n, F(44, True), (255, 250, 236), halo=5)
        text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 30 + 13 * sub.count("\n"), sub, F(22), (255, 246, 226), halo=3)
    t = P(R["탑의 성역"][0] + 685, R["탑의 성역"][1] + 330)
    d.rectangle([t[0] - 10, t[1] - 62, t[0] + 10, t[1] + 26], fill=(240, 240, 250), outline=(30, 30, 50), width=3)
    for k, x, z, s in WILD:
        p = P(x, z)
        d.ellipse([p[0] - 18, p[1] - 18, p[0] + 18, p[1] + 18], fill=(255, 236, 190), outline=(50, 34, 20), width=3)
        text(p[0], p[1] - 1, k, F(21, True), (60, 36, 18), halo=0)
    for n, x, z in PORTS:
        p = P(x, z)
        d.polygon([(p[0], p[1] - 13), (p[0] + 13, p[1]), (p[0], p[1] + 13), (p[0] - 13, p[1])], fill=(120, 214, 224), outline=(20, 40, 50), width=3)
    text(M, 50, "아스테리온 대륙 — 다 만든 뒤 합칠 때의 모양", F(44, True), (244, 236, 214), "lm", 0)
    text(M, 98, "주신 지도의 땅 모양을 참고해 우리 지역 여덟을 놓음. 상자 = 지역 크기, 안쪽 얇은 상자 = 이미 지은 땅. 북쪽이 위. 2026-12-25", F(22), (206, 220, 218), "lm", 0)

    d.rectangle([mw + M * 2 - 30, 0, W, H], fill=(24, 30, 32))
    x, y = mw + M * 2, M - 10

    def head(s):
        nonlocal y
        y += 14
        text(x, y, s, F(28, True), (255, 214, 150), "lm", 0)
        y += 40

    def line(s, dx=0, dy=33, f=F(22)):
        nonlocal y
        text(x + dx, y, s, f, (232, 230, 220), "lm", 0)
        y += dy
    d.line([x, y, x + 1000 * S, y], fill=(255, 255, 255), width=5)
    text(x + 1000 * S + 16, y, "1,000 스터드 (걷기 62초, 말 17초)", F(21), anchor="lm", halo=0)
    y += 28
    head("왜 이 자리인가")
    for s in ("탑의 성역: 세계관에서 대륙 한가운데", "설원·광산: 북쪽 설산 띠", "평원: 서쪽 바다, 처음 시작하는 땅", "사막: 평원 바로 아래. 순례자의 휴식처가", "   사막의 첫 문이 된다", "지열지대: 동남쪽 붉은 땅, 나루는 바다로", "늪지대: 강 셋이 모이는 남쪽 낮은 땅"):
        line(s)
    head("이어 주는 땅")
    for k, _, _, s in WILD:
        d.ellipse([x, y - 14, x + 28, y + 14], fill=(255, 236, 190))
        text(x + 14, y - 1, k, F(18, True), (60, 36, 18), halo=0)
        line(s, 40, 36, F(20))
    head("길 (지역 문에서 문까지)")
    for n, p in ROADS:
        line("%s" % n, dy=0, f=F(20))
        text(x + 600, y, "%d · 말 %d초" % (length(p), length(p) / 60), F(20), (255, 226, 170), "rm", 0)
        y += 31
    head("표시")
    d.line([x, y, x + 40, y], fill=(248, 226, 170), width=6)
    line("큰길", 54)
    d.line([x, y, x + 40, y], fill=(150, 192, 200), width=6)
    line("강", 54)
    d.polygon([(x + 20, y - 13), (x + 33, y), (x + 20, y + 13), (x + 7, y)], fill=(120, 214, 224))
    line("항구 다섯 (배로 바로 오감)", 54)
    line("설원·지열지대는 지은 땅 둘레에 고리를 더 붙인다", 0)
    line("해안은 곡선 없이 200 네모로 뜯긴 모양", 0)
    im.save(OUT)
    print(OUT, im.size)


if __name__ == "__main__":
    b = check()
    draw()
    raise SystemExit(1 if b else 0)
