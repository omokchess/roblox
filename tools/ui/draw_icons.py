# -*- coding: utf-8 -*-
"""draw_icons.py — 보스 기술·패시브·기믹 아이콘(목판화, 2026-12-05 총괄). 한 칸 128×128, 8×8 = 64칸 한 장.

python tools/ui/draw_icons.py → tools/ui/out/BossIcons.png + src/client/BossIcons.luau(이름 → 칸 번호)
그림을 바꾸려면: 한 칸만 바꿀 땐 UiSkin.Images 에 ["Icon_<이름>"] = "rbxassetid://번호" 를 적는다(이 장보다 먼저 쓴다).
좌표: 한 칸 = 0~100.
"""
import math
import os
import re

import draw_ui as D
from draw_ui import BONE, INK, RED, line, star

R = D.R
COLS = 8
pi = math.pi


def P(pts, fill=BONE, stroke=None, w=2.4):
    s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polygon points="{s}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round"/>' if stroke else "/>")


def ring(x, y, r, w=3, c=BONE, fill="none", sq=1.0, rot=0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * sq}" fill="{fill}" stroke="{c}" stroke-width="{w}" transform="rotate({rot} {x} {y})"/>'


def disc(x, y, r, c=BONE):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'


def S(x1, y1, x2, y2, w=3.4, c=BONE):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'


def path(d, w=3, c=BONE, fill="none"):
    return f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def hatch(pts, ang=0.6, step=5, w=2.4, c=BONE):
    """다각형 안을 나란한 파낸 선으로"""
    vx, vy = -math.sin(ang), math.cos(ang)
    ts = [x * vx + y * vy for x, y in pts]
    out, t = [], min(ts) + step * 0.6
    while t < max(ts):
        hit = []
        for i in range(len(pts)):
            (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
            a, b = x1 * vx + y1 * vy - t, x2 * vx + y2 * vy - t
            if a * b < 0:
                f = a / (a - b)
                hit.append((x1 + (x2 - x1) * f, y1 + (y2 - y1) * f))
        hit.sort()
        for k in range(0, len(hit) - 1, 2):
            out.append(line(*hit[k], *hit[k + 1], w, c))
        t += step
    return "".join(out)


def reg(n, x, y, r, a=-pi / 2):
    return [(x + r * math.cos(a + 2 * pi * k / n), y + r * math.sin(a + 2 * pi * k / n)) for k in range(n)]


def shape(pts, **k):
    return P(pts, INK, BONE, 3) + hatch(pts, **k)


def red_star(x, y, r):
    return star(x, y, r).replace(BONE, RED)


DIP = [(15, 64), (29, 53), (42, 51), (55, 48), (60, 63), (83, 61), (84, 41)]       # 알카이드 미자르 알리오스 메그레즈 페크다 메라크 두베


def dipper(hot=None, c=BONE):
    s = "".join(S(*DIP[a], *DIP[b], 2.2, c) for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)))
    for k, (x, y) in enumerate(DIP):
        s += disc(x, y, 5, INK) + star(x, y, 8)
    if hot is not None:
        x, y = DIP[hot]
        s += disc(x, y, 16, INK) + red_star(x, y, 21)
    return s


FLAME = [(50, 14), (60, 32), (70, 40), (76, 58), (70, 78), (50, 87), (30, 78), (24, 58), (33, 44), (38, 52), (44, 34)]
DROP = [(50, 16), (62, 38), (70, 56), (64, 72), (50, 79), (36, 72), (30, 56), (38, 38)]
SHIELD = [(50, 14), (80, 25), (78, 52), (66, 73), (50, 87), (34, 73), (22, 52), (20, 25)]
PATCH = [(50, 17), (83, 50), (50, 83), (17, 50)]
SKULL = path("M24,48 C24,12 76,12 76,48 C76,60 70,62 68,66 L68,80 L32,80 L32,66 C30,62 24,60 24,48Z", 3.4, BONE, INK) + disc(39, 50, 8) + disc(61, 50, 8) + S(44, 70, 44, 80, 2.6) + S(50, 70, 50, 80, 2.6) + S(56, 70, 56, 80, 2.6)
EYE = path("M12,50 C30,22 70,22 88,50 C70,78 30,78 12,50Z", 3.4)
CROWN = [(18, 74), (14, 32), (33, 50), (50, 20), (67, 50), (86, 32), (82, 74)]


def stitches():
    s = ""
    for (x1, y1), (x2, y2) in zip(PATCH, PATCH[1:] + PATCH[:1]):
        for t in (0.2, 0.4, 0.6, 0.8):
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            nx, ny = (x - 50) * 0.16, (y - 50) * 0.16
            s += S(round(x - nx, 1), round(y - ny, 1), round(x + nx, 1), round(y + ny, 1), 2.4)
    return s


def grid(off=(), hot=()):
    s = ""
    for j in range(3):
        for i in range(3):
            x, y = 20 + i * 21, 20 + j * 21
            q = [(x, y), (x + 17, y), (x + 17, y + 17), (x, y + 17)]
            s += P(q, INK, BONE, 2) if (i, j) in off else P(q, RED if (i, j) in hot else BONE)
    return s


def rays(x, y, r0, r1, n, w=2.6, a0=0.0, c=BONE):
    return "".join(line(x + r0 * math.cos(a0 + 2 * pi * k / n), y + r0 * math.sin(a0 + 2 * pi * k / n), x + r1 * math.cos(a0 + 2 * pi * k / n), y + r1 * math.sin(a0 + 2 * pi * k / n), w, c) for k in range(n))


def tail(x, y, r, dx, dy, c=None):
    """별똥별: 꼬리 셋 + 별"""
    s = "".join(line(x + o * -dy * 0.12, y + o * dx * 0.12, x + dx + o * -dy * 0.05, y + dy + o * dx * 0.05, 2.6) for o in (-1, 0, 1))
    return s + disc(x, y, r * 0.8, INK) + (red_star(x, y, r) if c else star(x, y, r))


gear = P([(50 + (34 if (k // 2) % 2 == 0 else 26) * math.cos(2 * pi * (k + 0.5) / 32), 50 + (34 if (k // 2) % 2 == 0 else 26) * math.sin(2 * pi * (k + 0.5) / 32)) for k in range(32)]) + disc(50, 50, 11, INK)
crack = path("M54,12 L44,36 L58,46 L42,64 L52,88", 4.4, RED)

ICONS = {
    # ── 디버그 기술
    "BreakpointBeam": rays(30, 50, 0, 0, 1) + "".join(line(46, 50 + o, 93, 50 + o * 1.15, 5 - abs(o) * 0.14) for o in (-21, -14, -7, 0, 7, 14, 21)) + disc(28, 50, 17, RED) + ring(28, 50, 17, 3),
    "StackTrace": "".join(P([(16 + 5 * k, 72 - 14 * k), (84 - 3 * k, 72 - 14 * k), (84 - 3 * k, 81 - 14 * k), (16 + 5 * k, 81 - 14 * k)], RED if k == 4 else BONE) for k in range(5)),
    "Watchpoint": EYE + disc(50, 50, 17) + disc(50, 50, 8, RED),
    "BreakStorm": "".join(line(x + 9, y - 24, x, y, 3.4) + disc(x, y, 6.5, RED) for x, y in ((24, 38), (50, 32), (74, 42), (32, 62), (58, 58), (82, 70), (20, 84), (46, 84), (68, 82))),
    "DeleteCells": grid(off=((1, 0), (2, 1), (0, 2), (1, 1)), hot=((2, 2),)),
    "ForceQuit": P([(14, 20), (86, 20), (86, 82), (14, 82)], INK, BONE, 3) + P([(14, 20), (86, 20), (86, 33), (14, 33)]) + S(36, 44, 64, 72, 7, RED) + S(64, 44, 36, 72, 7, RED),
    "Sudo": shape(CROWN, ang=1.57, step=6, w=3) + disc(14, 30, 5) + disc(50, 18, 5) + disc(86, 30, 5),
    "Format": disc(50, 50, 36, INK) + ring(50, 50, 36, 3.2) + rays(50, 50, 14, 34, 34, 3) + P([(50, 50), (88, 30), (90, 62)], INK) + ring(50, 50, 11, 3) + S(50, 50, 84, 33, 3, RED) + S(50, 50, 85, 62, 3, RED),
    "패치 적용": shape(PATCH, ang=0.1, step=6) + stitches(),
    "ForcedPatch": shape(PATCH, ang=0.1, step=6) + stitches() + P([(41, 22), (59, 22), (59, 52), (74, 52), (50, 80), (26, 52), (41, 52)], RED, INK, 4),
    "Hotfix": shape(FLAME, ang=1.45, step=5.4, w=3) + P([(50, 48), (60, 64), (56, 78), (44, 78), (40, 64)], RED),
    "BugPlant": "".join(S(50, y, x, y2, 3.2) for x, y, y2 in ((14, 44, 34), (86, 44, 34), (12, 58, 58), (88, 58, 58), (18, 70, 82), (82, 70, 82))) + ring(50, 58, 21, 3.2, BONE, INK, 1.25) + hatch(reg(14, 50, 58, 22), 0.2, 6, 2.8) + disc(50, 27, 9) + S(50, 36, 50, 84, 3, INK) + disc(42, 56, 4.5, RED) + disc(59, 66, 4.5, RED),
    "DependencyHell": ring(36, 38, 19, 5) + ring(64, 38, 19, 5) + ring(50, 63, 19, 5, RED),
    "MemoryLeak": P([(14, 16), (86, 16), (86, 27), (14, 27)]) + shape([(x, y + 12) for x, y in DROP], ang=0.2, step=5.4) + disc(22, 46, 4.4) + disc(79, 58, 5.4) + disc(80, 80, 3.4),
    "NullPointer": S(12, 70, 48, 44, 6, RED) + P([(54, 40), (48, 58), (36, 42)], RED) + "".join(path(f"M{69 + 19 * math.cos(a):.1f},{33 + 19 * math.sin(a):.1f} A19,19 0 0 1 {69 + 19 * math.cos(a + 0.5):.1f},{33 + 19 * math.sin(a + 0.5):.1f}", 3.6) for a in [k * pi / 4 for k in range(8)]),
    "CoreDump": shape(reg(5, 50, 36, 25), ang=0.5, step=5.4) + "".join(line(x, 60 + abs(x - 50) * -0.3, x, 92 - abs(x - 50) * 0.5, 4.2, RED if x == 50 else BONE) for x in (26, 34, 42, 50, 58, 66, 74)),
    "BlueScreen": P([(12, 20), (88, 20), (88, 72), (12, 72)], INK, BONE, 3.4) + S(38, 84, 62, 84, 5) + S(50, 72, 50, 84, 5) + disc(33, 38, 4.4) + disc(33, 54, 4.4) + path("M66,32 C50,40 50,54 66,61", 5, RED),
    "Overclock": path("M16,66 A36,36 0 1 1 84,66", 4) + rays(50, 58, 26, 33, 12, 3, pi) + S(50, 60, 76, 34, 5.4, RED) + disc(50, 60, 7) + P([(34, 74), (66, 74), (62, 84), (38, 84)]),
    "KernelPanic": shape(reg(5, 50, 52, 36), ang=0.3, step=6) + crack,
    "InfiniteRecursion": "".join(P([(50 + r * math.cos(a0 + k * pi / 2), 50 + r * math.sin(a0 + k * pi / 2)) for k in range(4)], "none", RED if r < 12 else BONE, 3) for r, a0 in ((48, pi / 4), (38, pi / 4 + 0.24), (30, pi / 4 + 0.48), (22, pi / 4 + 0.72), (15, pi / 4 + 0.96), (8, pi / 4 + 1.2))),
    # ── 칼리스토 기술
    "CallistoPhoto": disc(50, 50, 36, INK) + ring(50, 50, 36, 3.6) + "".join(S(round(50 + 34 * math.cos(a), 1), round(50 + 34 * math.sin(a), 1), round(50 + 14 * math.cos(a + 1.35), 1), round(50 + 14 * math.sin(a + 1.35), 1), 3) for a in [k * pi / 3 for k in range(6)]) + disc(50, 50, 9, RED),
    "CallistoSlash": P([(16, 84), (72, 18), (86, 14), (82, 28), (24, 88)]) + S(24, 80, 78, 22, 2, INK) + path("M14,40 C28,20 46,14 60,14", 3) + path("M46,88 C64,84 80,70 86,50", 3) + S(13, 66, 35, 88, 6, RED),
    "CallistoSymberasma": ring(43, 43, 26, 5) + S(63, 63, 86, 86, 9) + red_star(43, 43, 19),
    "CallistoTrohia": ring(50, 50, 40, 3, sq=0.42, rot=-28) + ring(50, 50, 40, 2.2, sq=0.42, rot=34) + disc(50, 50, 12) + disc(81, 32, 9, INK) + red_star(81, 32, 13),
    "CallistoArktos": "".join(line(x + 20, 12, x - 12, 88, 12, RED) for x in (28, 49, 70)) + disc(0, 0, 0),
    "CallistoSynthesis": S(50, 22, 20, 74, 3, RED) + S(50, 22, 80, 74, 3, RED) + S(20, 74, 80, 74, 3, RED) + "".join(disc(x, y, 9, INK) + star(x, y, 18) for x, y in ((50, 22), (20, 74), (80, 74))),
    "CallistoAstro": tail(36, 64, 30, 46, -46),
    "CallistoDipper": dipper(c=RED),
    "CallistoAlcor": rays(40, 52, 30, 40, 20, 2.4) + star(40, 52, 28) + disc(72, 30, 11, INK) + red_star(72, 30, 15),
    "CallistoAlioth": dipper(2),
    "CallistoPhecda": dipper(4),
    "CallistoMerak": dipper(5),
    "CallistoMegrez": dipper(3),
    "CallistoBuried": "".join(star(x, y, r) for x, y, r in ((20, 80, 14), (38, 82, 15), (60, 82, 15), (80, 80, 14), (30, 64, 14), (50, 62, 15), (70, 65, 14), (42, 46, 13), (60, 46, 12))) + red_star(50, 24, 15),
    "CallistoSubmerge": red_star(50, 38, 26) + P([(8, 52), (92, 52), (92, 92), (8, 92)], INK) + "".join(path("M10,%d C20,%d 30,%d 40,%d C50,%d 60,%d 70,%d C78,%d 86,%d 91,%d" % (y, y - 9, y + 9, y, y - 9, y + 9, y, y - 8, y + 6, y), 3.2) for y in (56, 68, 80)),
    "CallistoArtificial": S(50, 18, 28, 82, 4.4) + S(50, 18, 72, 82, 4.4) + disc(50, 18, 7) + S(38, 54, 62, 54, 3.4) + path("M16,74 C34,92 66,92 84,74", 2.6) + red_star(84, 72, 13) + star(16, 74, 11),
    "CallistoShower": tail(24, 66, 13, 22, -42) + tail(52, 82, 14, 22, -44, 1) + tail(74, 58, 13, 16, -36) + star(20, 24, 8),
    "CallistoKenos": rays(50, 50, 22, 42, 40, 3.2) + disc(50, 50, 22, INK) + ring(50, 50, 22, 3, RED),
    "CallistoResonance": star(50, 50, 20) + "".join(ring(50, 50, r, w) for r, w in ((26, 3), (34, 2.4), (41, 1.8))),
    # ── 패시브 · 기믹
    "방패": shape(SHIELD, ang=1.57, step=6.4, w=3.2),
    "불막이": P(SHIELD, INK, BONE, 3.4) + P([(50 + (x - 50) * 0.62, 50 + (y - 50) * 0.62) for x, y in FLAME], RED),
    "계단": P([(14, 84), (14, 66), (32, 66), (32, 50), (50, 50), (50, 34), (68, 34), (68, 18), (86, 18), (86, 84)], INK, BONE, 3) + hatch([(14, 84), (14, 66), (32, 66), (32, 50), (50, 50), (50, 34), (68, 34), (68, 18), (86, 18), (86, 84)], 1.57, 6, 3),
    "톱니": gear,
    "실": "".join(path(f"M{x},12 C{x + 22},34 {x - 22},64 {x},88", 4, RED if x == 50 else BONE) for x in (20, 35, 50, 65, 80)),
    "금 간 가면": path("M20,22 C40,14 60,14 80,22 C84,56 68,80 50,88 C32,80 16,56 20,22Z", 3.4, BONE, INK) + S(30, 42, 43, 46, 5) + S(70, 42, 57, 46, 5) + path("M38,70 C46,64 54,64 62,70", 3.4) + crack,
    "감은 눈": EYE + disc(50, 50, 15) + S(18, 82, 82, 18, 7, RED),
    "되돌림": path("M74,28 A34,34 0 1 0 84,56", 5.4) + P([(60, 34), (84, 36), (80, 12)]) + P([(38, 42), (62, 42), (62, 64), (38, 64)], RED),
    "끊긴 고리": ring(36, 60, 20, 6) + ring(66, 38, 20, 6) + P([(38, 30), (64, 68), (56, 74), (30, 36)], INK) + S(40, 24, 46, 34, 3.4, RED) + S(56, 66, 62, 76, 3.4, RED),
    "힘통": P([(14, 34), (78, 34), (78, 68), (14, 68)], INK, BONE, 3.6) + P([(80, 43), (88, 43), (88, 59), (80, 59)]) + "".join(P([(x, 40), (x + 11, 40), (x + 11, 62), (x, 62)], c) for x, c in ((20, RED), (35, BONE), (50, BONE))),
    "해골": SKULL,
    "깨진 방패": shape(SHIELD, ang=1.57, step=6.4, w=3.2) + crack,
    "회복 막힘": P([(40, 16), (60, 16), (60, 40), (84, 40), (84, 60), (60, 60), (60, 84), (40, 84), (40, 60), (16, 60), (16, 40), (40, 40)]) + S(18, 82, 82, 18, 8, INK) + S(18, 82, 82, 18, 5, RED),
    "주사위": P([(50, 12), (84, 30), (84, 68), (50, 88), (16, 68), (16, 30)], INK, BONE, 3.2) + S(16, 30, 50, 48, 3.2) + S(84, 30, 50, 48, 3.2) + S(50, 48, 50, 88, 3.2) + disc(50, 30, 5, RED) + "".join(disc(x, y, 4) for x, y in ((28, 50), (38, 72), (62, 60), (72, 52), (62, 78), (73, 70))),
    "터짐": rays(50, 50, 10, 44, 18, 8) + disc(50, 50, 14, RED),
    "별 품은 눈": EYE + red_star(50, 50, 20),
    "작은 곰": "".join(S(a, b, c, d, 2.2) for a, b, c, d in ((18, 24, 32, 34), (32, 34, 45, 46), (45, 46, 54, 60), (54, 60, 76, 56), (76, 56, 82, 74), (82, 74, 60, 80), (60, 80, 54, 60))) + "".join(disc(x, y, 5, INK) + star(x, y, 8) for x, y in ((32, 34), (45, 46), (54, 60), (76, 56), (82, 74), (60, 80))) + disc(18, 24, 9, INK) + red_star(18, 24, 14),
    "타는 별": P(FLAME, INK, BONE, 3) + red_star(50, 60, 20),
    "일곱 별": ring(50, 50, 30, 2) + "".join(disc(x, y, 9, INK) + star(x, y, 13) for x, y in reg(7, 50, 50, 31)) + red_star(50, 50, 13),
    "곰 발": path("M32,66 C32,48 68,48 68,66 C72,86 28,86 32,66Z", 3, BONE, BONE) + "".join(ring(x, y, 7.5, 1, BONE, BONE, 1.3) for x, y in ((22, 48), (40, 32), (60, 32), (78, 48))) + "".join(line(x, y - 11, x + (x - 50) * 0.12, y - 22, 5, RED) for x, y in ((22, 48), (40, 32), (60, 32), (78, 48))),
    "스러지는 별": star(34, 50, 26) + "".join(star(x, 50, r) for x, r in ((66, 12), (83, 7))),
    "모래시계": P([(24, 14), (76, 14), (54, 50), (76, 86), (24, 86), (46, 50)], INK, BONE, 3.6) + P([(34, 80), (66, 80), (50, 62)], RED) + P([(38, 30), (62, 30), (50, 48)]),
    "발걸음": "".join(ring(x, y, 9, 1, BONE, BONE, 1.7, rot) + disc(x + (3 if rot > 0 else -3), y + 21, 6) for x, y, rot in ((34, 58, -8), (66, 26, 8))),
}

# 둘째 장: 보스에게 걸리는 상태이상(체력바에서 32픽셀로 보이므로 테두리 없이 굵고 단순하게)
_state = R.getstate()


def zig(pts, w, c=BONE):
    return f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="miter"/>'


BOLT = [(58, 10), (24, 54), (46, 54), (38, 90), (76, 42), (53, 42), (66, 10)]
NAIL = [(30, 14), (70, 14), (70, 24), (56, 24), (50, 88), (44, 24), (30, 24)]
STATUS = {
    "출혈": P([(x, y * 1.12 - 6) for x, y in DROP], RED, BONE, 4) + S(18, 30, 40, 12, 5) + S(62, 88, 84, 70, 5),
    "독": P([(40, 12), (60, 12), (60, 36), (84, 82), (16, 82), (40, 36)], INK, BONE, 5) + P([(34, 56), (66, 56), (77, 77), (23, 77)], RED) + disc(44, 44, 4) + disc(56, 30, 4),
    "화상": P([(50 + (x - 50) * 1.2, 50 + (y - 50) * 1.08) for x, y in FLAME], RED, BONE, 4.5) + P([(50, 48), (60, 64), (56, 80), (44, 80), (40, 64)]),
    "기름": P([(x, y - 8) for x, y in DROP], BONE) + ring(50, 80, 34, 5, sq=0.26) + path("M42,42 C36,52 38,60 44,62", 4, INK),
    "중력": ring(50, 70, 18, 4, BONE, RED) + "".join(S(x, 10, x, 34, 6) + P([(x - 9, 30), (x + 9, 30), (x, 44)]) for x in (22, 50, 78)),
    "감극": path("M24,84 L24,46 C24,10 76,10 76,46 L76,84", 15) + P([(14, 70), (34, 70), (34, 86), (14, 86)], RED) + P([(66, 70), (86, 70), (86, 86), (66, 86)], RED) + zig([(50, 4), (42, 18), (58, 26), (48, 44)], 5, INK),
    "광신": rays(50, 58, 34, 50, 9, 6, -pi) + path("M14,62 C32,36 68,36 86,62 C68,86 32,86 14,62Z", 4.6, BONE, INK) + disc(50, 62, 12, RED),
    "낙인": ring(50, 50, 35, 7, RED) + P([(50, 22), (58, 44), (80, 50), (58, 56), (50, 78), (42, 56), (20, 50), (42, 44)], BONE),
    "파상풍": P(NAIL, BONE) + "".join(disc(x, y, r, RED) for x, y, r in ((50, 34, 6), (46, 48, 4), (53, 58, 4))) + S(16, 60, 32, 66, 5, RED) + S(84, 60, 68, 66, 5, RED),
    "쇼크": P(BOLT, RED, BONE, 4),
    "경련": zig([(8, 50), (24, 50), (34, 20), (48, 80), (62, 24), (72, 56), (80, 50), (92, 50)], 7),
    "그로기": path("M50,56 C56,50 48,42 42,50 C34,62 56,72 66,58 C76,38 46,24 32,40 C16,64 50,90 76,74", 6) + "".join(star(x, y, 13) for x, y in ((20, 20), (78, 22))),
    "융해": P([(38, 8), (62, 8), (62, 42), (70, 62), (64, 70), (58, 60), (54, 78), (46, 78), (42, 58), (34, 72), (28, 62), (38, 42)]) + disc(50, 89, 6, RED) + disc(30, 84, 4.5, RED) + disc(68, 82, 4.5, RED),
    "묶임": P([(36, 10), (64, 10), (64, 90), (36, 90)], INK, BONE, 4) + "".join(S(24, y + 12, 76, y - 4, 8, RED) for y in (28, 50, 72)),
    "꽃가루": "".join(ring(x, y, 13, 3, INK, BONE) for x, y in reg(5, 50, 48, 20)) + disc(50, 48, 11, RED) + "".join(disc(x, y, 4) for x, y in ((14, 80), (30, 90), (70, 90), (88, 78), (50, 94))),
    "과부하": path("M42,58 L42,20 C42,8 58,8 58,20 L58,58", 5, BONE, INK) + disc(50, 72, 19) + disc(50, 72, 13, RED) + S(50, 72, 50, 26, 7, RED) + "".join(S(68, y, 80, y, 4.6) for y in (20, 34, 48)),
    "도발": P([(40, 10), (60, 10), (56, 60), (44, 60)], RED) + disc(50, 76, 9, RED) + path("M22,24 C10,42 10,58 22,76", 5) + path("M78,24 C90,42 90,58 78,76", 5),
    "과다 회복": P([(40, 22), (60, 22), (60, 42), (80, 42), (80, 62), (60, 62), (60, 82), (40, 82), (40, 62), (20, 62), (20, 42), (40, 42)]) + path("M24,90 L24,76 M50,96 L50,88 M76,90 L76,76", 6, RED) + path("M26,12 L34,22 M74,12 L66,22", 5, RED),
    "보호막": P(SHIELD, INK, BONE, 6) + path("M50,26 L50,74 M30,44 L70,44", 6),
    "점멸": star(62, 40, 30) + path("M34,56 L10,80 M46,66 L26,88 M26,42 L10,56", 5, RED),
}
R.setstate(_state)


# 패시브·기믹 이름 → 위 그림(기술 그림을 같이 쓰기도 한다)
ALIAS = {
    "코어 보호": "방패", "화염 저항": "불막이", "4페이즈": "계단", "최적화": "톱니", "멀티스레드": "실", "커널 모드": "Sudo", "적응형 패치": "패치 적용",
    "원한": "금 간 가면", "눈먼 분노": "감은 눈", "백업 복원": "되돌림", "무결성 붕괴": "끊긴 고리", "보스 스테미나": "힘통", "포맷": "Format", "커널 패닉": "KernelPanic",
    "검수 칸": "DeleteCells", "후유증": "해골", "취약": "깨진 방패", "회복 불가": "회복 막힘", "판 변주": "주사위", "버그 자국": "BreakpointBeam", "확정 검수": "ForceQuit", "감염": "BugPlant",
    "마지막 발악": "터짐", "부위 파괴": "터짐",
    "감시식": "Watchpoint", "루트 권한": "Sudo", "오버클럭": "Overclock", "의존성 지옥": "DependencyHell", "과열 체질": "과부하", "코어 폭주": "과부하",
    "오염 추적": "패치 적용", "강제 회수": "DeleteCells", "버그 연쇄": "BugPlant",
    "작은 곰 자리": "작은 곰", "성위 - 칠성": "일곱 별", "성위 - 점멸": "점멸", "북두칠성": "CallistoDipper", "알리오스": "CallistoAlioth", "뭇별 아래에 잠기리": "CallistoSubmerge",
    "뭇별의 시선": "별 품은 눈", "아들을 위한 자리": "작은 곰", "성위 품은 자": "일곱 별", "타들어가는 성위": "타는 별", "칠성군": "CallistoDipper", "메갈리 아르크토스": "곰 발",
    "잊혀져가는 성위": "스러지는 별", "시험 종료": "모래시계", "그날의 기억": "Hotfix", "성위 → 뭇별": "CallistoBuried", "칸 이동": "발걸음", "페이즈": "계단", "알코르": "CallistoAlcor",
}


def sheet(name, icons, rows):
    svg = []
    for i, art in enumerate(icons):
        x, y = (i % COLS) * 64, (i // COLS) * 64
        e = [(4 + R.uniform(0, 1.6), 4 + R.uniform(0, 1.6)), (50, 4 + R.uniform(0, 1.2)), (96 - R.uniform(0, 1.6), 4 + R.uniform(0, 1.6)), (96 - R.uniform(0, 1.2), 50),
             (96 - R.uniform(0, 1.6), 96 - R.uniform(0, 1.6)), (50, 96 - R.uniform(0, 1.2)), (4 + R.uniform(0, 1.6), 96 - R.uniform(0, 1.6)), (4 + R.uniform(0, 1.2), 50)]
        inner = f'<g transform="translate(50,50) scale(.86) translate(-50,-50)">{art}</g>{P(e, "none", BONE, 2.6)}' if name == "BossIcons" else art
        svg.append(f'<g transform="translate({x},{y}) scale(.64)">{inner}</g>')
    print(name, len(icons), D.shoot(name, svg, COLS * 64, rows * 64, 2, 0.7))


def main():
    assert len(ICONS) <= COLS * COLS and len(STATUS) <= COLS * 3
    sheet("BossIcons", list(ICONS.values()), COLS)
    sheet("StatusIcons", list(STATUS.values()), 3)
    index = {k: i for i, k in enumerate(ICONS)}
    index.update({k: COLS * COLS + i for i, k in enumerate(STATUS)})      # 64번부터 둘째 장
    for k, v in ALIAS.items():
        index[k] = index[v]
    root = os.path.dirname(os.path.dirname(D.HERE))
    out = os.path.join(root, "src", "client", "BossIcons.luau")
    old = open(out, encoding="utf-8").read()
    ids = []
    for key in ("Sheet", "Status"):
        m = re.search(key + r' = "([^"]*)"', old)
        ids.append(m.group(1) if m else "")
    rows = "".join('\t\t["%s"] = %d,\n' % (k, v) for k, v in index.items())
    open(out, "w", encoding="utf-8", newline="\n").write(
        "--!strict\n-- tools/ui/draw_icons.py 가 만든 표(Index 는 손대지 말 것). 올린 그림 번호: Sheet = 기술·패시브·기믹(0~63), Status = 상태이상(64~). 한 칸 128×128 · 한 줄 8칸\nreturn {\n"
        f'\tSheet = "{ids[0]}",\n\tStatus = "{ids[1]}",\n\tCell = 128,\n\tCols = {COLS},\n\tIndex = {{\n{rows}\t}} :: {{ [string]: number }},\n}}\n')


if __name__ == "__main__":
    main()
