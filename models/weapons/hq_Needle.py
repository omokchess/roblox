# -*- coding: utf-8 -*-
"""
hq_Needle.py — 인형사 무기 '실'(2026-12-16): 거대한 은 바늘 + 마리오네트 조종 십자 날밑 + 실패(실 감은 손잡이) + 골무 폼멜.
레이피어 자리 그대로(찌르기 모션 공유): 손잡이 y -0.33~0.35 · 날밑 y 0.44 · 바늘 끝 y 4.55 · 폼멜 y -0.44 언저리.
묶음: Silver(바늘·골무) · DarkWood(조종 십자·실패) · Brass(테·고리·받침) · Thread(라벤더빛 흰 실) · Gem(라벤더 보석)
"""
import math

import bmesh

GY = 0.44            # 날밑(조종 십자) 높이
EYE = (0.74, 1.04)   # 바늘귀 구멍 아래·위


def lerp(a, b, t):
    return a + (b - a) * t


def needle(H):
    """둥근 은 바늘: 밑동 → 납작하게 부푼 귀 머리(X 로 뚫린 길쭉한 구멍) → 가늘어지는 몸 → 끝. 구멍은 양쪽 면을 비우고 다리로 잇는다."""
    O, N = H.O, 20
    # (y, Z 반나비, X 반두께)
    prof = [(0.46, 0.05, 0.05), (0.56, 0.054, 0.05), (0.64, 0.08, 0.048), (0.70, 0.104, 0.046), (EYE[0], 0.112, 0.045),
            (0.81, 0.116, 0.045), (0.89, 0.118, 0.045), (0.97, 0.116, 0.045), (EYE[1], 0.11, 0.045), (1.09, 0.096, 0.047),
            (1.15, 0.074, 0.052), (1.22, 0.062, 0.058), (1.4, 0.061, 0.061), (2.0, 0.057, 0.057), (2.8, 0.05, 0.05),
            (3.5, 0.042, 0.042), (3.95, 0.033, 0.033), (4.25, 0.022, 0.022), (4.42, 0.011, 0.011), (4.51, 0.004, 0.004)]
    rows = [[H.R(b * math.cos(2 * math.pi * k / N), y, a * math.sin(2 * math.pi * k / N)) for k in range(N)] for y, a, b in prof]
    i0 = next(i for i, p in enumerate(prof) if p[0] == EYE[0])
    i1 = next(i for i, p in enumerate(prof) if p[0] == EYE[1])
    side = {N - 2, N - 1, 0, 1, N // 2 - 2, N // 2 - 1, N // 2, N // 2 + 1}
    ob = O.mesh_obj("Needle", rows, True, H.R(0, 0.46, 0), H.R(0, 4.56, 0), holes=lambda i, j: i0 <= i < i1 and j in side)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bridge_loops(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    O.finish(ob, H.HOST, "Silver", 1)


def turned_bar(H, name, axis, half, r, knob):
    """돌려 깎은 조종 막대(가운데 굵고 → 구슬 → 목 → 끝 둥근 손잡이), 축 axis 로 -half ~ +half."""
    s = half
    side = [(r * 1.08, 0.0), (r * 1.02, s * 0.25), (r * 0.9, s * 0.55), (r * 1.18, s * 0.66), (r * 0.86, s * 0.74),
            (r * 0.78, s * 0.8), (r * 0.72, s - knob * 1.9), (knob * 0.8, s - knob * 1.55), (knob, s - knob * 1.05),
            (knob * 0.92, s - knob * 0.5), (knob * 0.55, s - knob * 0.1), (0.0, s)]
    prof = [(rr, -z) for rr, z in reversed(side)] + [(rr, z) for rr, z in side[1:]]
    H.lathe(name, "DarkWood", prof, 16, 1, base=(0, GY, 0), axis=axis)


def screw_eye(H, name, p, plane, r=0.028, down=True):
    """막대에 박힌 놋쇠 고리(나사눈) — p = 막대 표면 점, plane = 고리 면의 옆 방향(무기 공간), down = 아래로 매달림."""
    sy = -1 if down else 1
    c = (p[0], p[1] + sy * (0.025 + r), p[2])
    pts = [H.R(p[0], p[1] + sy * 0.005, p[2])]
    for k in range(15):
        a = -math.pi / 2 * sy + 2 * math.pi * (k / 14) * 0.93
        pts.append(H.R(c[0] + plane[0] * r * math.cos(a), c[1] + r * math.sin(a), c[2] + plane[2] * r * math.cos(a)))
    H.tube(name, "Brass", pts, 0.009, 6, 1)
    return c[0], c[1] + sy * r, c[2]   # 고리 바깥 끝(실이 매이는 점)


def build(H):
    H.flat("Thread", (216, 198, 240), 0.7)
    H.flat("Silver", (222, 226, 234), 0.2, 1.0)
    H.flat("Gem", (200, 180, 220), 0.12, 0.0, 1.0)
    H.piece("Needle", "Main")

    # ── 바늘(은) ──
    needle(H)
    H.ring("NeedleCollar", "Brass", 0.585, 0.062, 0.035)
    H.ring("NeedleCollar2", "Brass", 0.535, 0.058, 0.02)

    # ── 날밑: 마리오네트 조종 십자(짙은 나무) + 놋쇠 받침·테 ──
    turned_bar(H, "BarX", (1, 0, 0), 0.62, 0.046, 0.066)
    turned_bar(H, "BarZ", (0, 0, 1), 0.36, 0.04, 0.054)
    H.lathe("Hub", "Brass", [(0.0, 0.33), (0.05, 0.332), (0.072, 0.35), (0.082, 0.39), (0.086, 0.44), (0.082, 0.49),
                             (0.07, 0.52), (0.058, 0.545), (0.0, 0.55)], 20, 1)
    H.ring("HubBand", "Brass", GY, 0.092, 0.03, 20)
    for sx in (1, -1):
        H.ring("BarFerX%d" % sx, "Brass", sx * 0.47, 0.05, 0.03, 16, base=(0, GY, 0), axis=(1, 0, 0))
        H.ring("BarFerX2%d" % sx, "Brass", sx * 0.13, 0.054, 0.022, 16, base=(0, GY, 0), axis=(1, 0, 0))
        H.gem("EndGem%d" % sx, H.R(sx * 0.625, GY, 0), 0.03, normal=(sx, 0, 0), mat="Gem", setmat="Brass")
    for sz in (1, -1):
        H.ring("BarFerZ%d" % sz, "Brass", sz * 0.26, 0.044, 0.026, 16, base=(0, GY, 0), axis=(0, 0, 1))

    # 나사눈: X 끝 위(바늘귀 실이 매임) · X 끝 아래(인형 실) · Z 앞(손등 실) · Z 뒤(인형 실)
    topL = screw_eye(H, "EyeTopL", (-0.4, GY + 0.04, 0), (0, 0, 1), 0.024, down=False)
    topR = screw_eye(H, "EyeTopR", (0.4, GY + 0.04, 0), (0, 0, 1), 0.024, down=False)
    hooks = [screw_eye(H, "HookX%d" % sx, (sx * 0.5, GY - 0.04, 0), (0, 0, 1)) for sx in (1, -1)]
    front = screw_eye(H, "HookFront", (0, GY - 0.036, -0.29), (1, 0, 0))
    back = screw_eye(H, "HookBack", (0, GY - 0.036, 0.29), (1, 0, 0))

    # ── 손잡이: 실패(나무 테 둘) + 감긴 실 + 놋쇠 테 ──
    H.lathe("Spool", "DarkWood", [(0.0, -0.35), (0.07, -0.35), (0.104, -0.34), (0.114, -0.318), (0.104, -0.296), (0.074, -0.286),
                                  (0.064, -0.27), (0.064, 0.27), (0.074, 0.286), (0.104, 0.296), (0.114, 0.318), (0.104, 0.34),
                                  (0.07, 0.35), (0.0, 0.35)], 20, 1)
    H.wrap("Wind", "Thread", -0.272, 0.272, 0.084, bump=0.008, pitch=0.021, seg=20)
    H.ring("SpoolRimLo", "Brass", -0.318, 0.117, 0.014, 20)
    H.ring("SpoolRimHi", "Brass", 0.318, 0.117, 0.014, 20)
    # 감긴 실 위를 비스듬히 가로지르는 한 가닥(감다 만 끝) — 실패임이 읽히게
    H.tube("WindEnd", "Thread", [H.R(0.088 * math.cos(a), lerp(-0.2, 0.24, a / 4.4), 0.088 * math.sin(a)) for a in [i * 0.4 for i in range(12)]], 0.009, 6, 1)

    # ── 폼멜: 놋쇠 목 + 은 골무(오돌토돌 테) + 라벤더 보석 ──
    H.ring("PommelNeck", "Brass", -0.365, 0.078, 0.03, 18)
    prof = [(0.07, -0.37), (0.092, -0.382), (0.104, -0.398), (0.1, -0.416)]
    for i in range(8):
        y = -0.425 - i * 0.016
        prof.append((0.097 - 0.0012 * i + (0.004 if i % 2 == 0 else -0.002), y))
    prof += [(0.084, -0.56), (0.07, -0.585), (0.048, -0.602), (0.022, -0.61), (0.0, -0.612)]
    H.lathe("Thimble", "Silver", prof, 20, 1)
    H.gem("PommelGem", H.R(0, -0.612, 0), 0.042, normal=(0, -1, 0), mat="Gem", setmat="Brass")

    # ── 실 ──
    # 바늘귀를 지나 양쪽 X 끝 윗고리로 팽팽히(뒤집힌 V)
    v = []
    for k in range(13):
        t = k / 12 * 2 - 1                      # -1 ~ 1
        x = t * 0.4
        y = 0.762 - (0.762 - topR[1]) * (math.sqrt(t * t + 0.02) - math.sqrt(0.02)) / (math.sqrt(1.02) - math.sqrt(0.02))
        v.append(H.R(x, y, 0.0))
    H.tube("EyeThread", "Thread", v, 0.011, 6, 1)
    # 귀 위 바늘을 세 바퀴 감아 묶은 실 + 매듭 + 짧은 꼬리
    hel = []
    for k in range(43):
        a = k / 42 * 3 * 2 * math.pi
        y = lerp(1.24, 1.62, k / 42)
        hel.append(H.R(0.071 * math.cos(a), y, 0.071 * math.sin(a)))
    tail = [H.R(0.071 + 0.04 * s, 1.62 - 0.05 * s - 0.2 * s * s, -0.03 * s) for s in (0.25, 0.5, 0.75, 1.0)]
    H.tube("Binding", "Thread", hel + tail, 0.011, 6, 1)
    H.lathe("Knot", "Thread", [(0.0, -0.028), (0.022, -0.02), (0.028, 0.0), (0.022, 0.02), (0.0, 0.028)], 10, 1,
            base=(0.075, 1.625, 0.0))
    # 손등 실(너클 보우 자리): Z 앞 고리 → 골무 테
    kb = [H.R(0, lerp(front[1], -0.39, t), lerp(-0.29, -0.104, t * t) - 0.035 * math.sin(math.pi * t)) for t in [i / 10 for i in range(11)]]
    H.tube("KnuckleThread", "Thread", kb, 0.012, 6, 1)
    # 인형 실: 십자 아래 고리들을 잇는 짧은 늘어진 고리 넷(앞·뒤 고리 ↔ X 끝 고리) — 꽃줄처럼
    for i, (a, b) in enumerate(((hooks[0], front), (hooks[1], front), (hooks[0], back), (hooks[1], back))):
        pts = [H.R(lerp(a[0], b[0], t), lerp(a[1], b[1], t) - 0.16 * math.sin(math.pi * t) ** 1.3, lerp(a[2], b[2], t)) for t in [j / 12 for j in range(13)]]
        H.tube("Festoon%d" % i, "Thread", pts, 0.009, 6, 1)
    for i, (x, y, z) in enumerate(hooks):
        H.lathe("Bead%d" % i, "Gem", [(0.0, -0.026), (0.018, -0.02), (0.024, 0.0), (0.018, 0.02), (0.0, 0.026)], 12, 1, base=(x, y - 0.02, z))
