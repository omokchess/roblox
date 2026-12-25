# -*- coding: utf-8 -*-
"""
hq_Satchel — 연금술사 약 가방(2026-12-26). 사용자: "가방같은 곳에 물약들을 넣어두고, 그걸 꺼내쓰는 모션".
몸통 공간(원점 = 몸통 가운데, 몸통 = ±1 · ±1 · ±0.5)에 바로 짓는다 — 팔(x 1~2, y -1~1)에 가리지 않게 가방은 y -1 아래 오른 허리, 다리(x 0~1) 바깥.
  가방 몸(배가 부른 가죽 통, 입구가 벌어짐) · 뒤로 젖힌 덮개 · 앞 주머니 · 놋쇠 물림쇠 둘 · 어깨끈(가슴 앞 → 왼 어깨 → 등) + 조임쇠 · 입구에 꽂힌 작은 병 다섯 · 가슴끈의 병 셋.
묶음: Leather · GloveLeather(끈·덮개) · Brass · BagGlass · BagCork · BagGreen · BagOrange · BagPurple
"""
import math

CX, TOP = 1.27, -1.06


def rrect(H, y, sx, sz, cx=CX, cz=0.0, r=0.12, n=5):
    """모서리가 둥근 네모 단면(가로 x sx, 앞뒤 z sz)"""
    out = []
    for qx, qz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n):
            a = math.radians(a0 + 90 * i / (n - 1))
            out.append(H.R(cx + qx * (sx / 2 - r) + r * math.cos(a), y, cz + qz * (sz / 2 - r) + r * math.sin(a)))
    return out


def vial(H, at, potion, h=0.36, r=0.07, tilt=(0, 1, 0), fill=0.6):
    H.lathe("VialGlass", "BagGlass", [(0.0, 0.0), (r * 0.9, 0.0), (r, 0.015), (r, h * 0.62), (r * 0.55, h * 0.78), (r * 0.5, h * 0.92), (r * 0.66, h * 0.95), (r * 0.62, h), (0.0, h)], 16, 1, base=at, axis=tilt)
    H.lathe("VialPotion", potion, [(0.0, 0.012), (r * 0.84, 0.014), (r * 0.86, h * fill), (0.0, h * fill)], 16, 0, base=at, axis=tilt)
    H.lathe("VialCork", "BagCork", [(0.0, h * 0.94), (r * 0.46, h * 0.94), (r * 0.56, h * 1.12), (r * 0.5, h * 1.16), (0.0, h * 1.17)], 12, 0, base=at, axis=tilt)


def buckle(H, c, wx, wy, nz):
    """네모 놋쇠 조임쇠(가운데 c, 폭 방향 wx, 위 방향 wy) + 혀"""
    from mathutils import Vector
    c, wx, wy, nz = (Vector(v) for v in (c, wx, wy, nz))
    pts = [c + wx * a + wy * b + nz * .012 for a, b in ((-1, -.7), (1, -.7), (1, .7), (-1, .7), (-1, -.7), (1, -.7))]
    H.tube("Buckle", "Brass", [H.R(*p) for p in pts], 0.016, 8, 0)
    H.tube("Tongue", "Brass", [H.R(*(c + wx * -1 + nz * .02)), H.R(*(c + nz * .04)), H.R(*(c + wx * 1.05 + nz * .02))], 0.011, 6, 0)


def build(H):
    for n, rgb in (("BagGreen", (120, 230, 110)), ("BagOrange", (255, 120, 60)), ("BagPurple", (180, 110, 255))):
        H.flat(n, rgb, 0.25, 0.0, 3.0)
    H.flat("BagGlass", (200, 236, 230), 0.05, 0.0, 0.0, 0.35)
    H.flat("BagCork", (150, 110, 68), 0.9)
    H.piece("Satchel", "Main")
    # 몸: 바닥 → 부른 배 → 조금 오므린 입구 → 안쪽(속이 보인다)
    rows = [rrect(H, y, sx, sz) for y, sx, sz in ((-1.98, .30, .80), (-2.0, .36, .88), (-1.95, .44, .98), (-1.7, .50, 1.05), (-1.4, .47, 1.03), (-1.14, .43, .98), (TOP, .45, 1.0), (TOP + .01, .40, .95), (-1.2, .37, .92), (-1.45, .38, .93))]
    H.mesh("Body", "Leather", rows, True, H.R(CX, -2.0, 0), H.R(CX, -1.46, 0), 1)
    # 입구 테(덧댄 가죽) + 바닥 모서리 이음선
    H.mesh("Lip", "GloveLeather", [rrect(H, y, sx, sz) for y, sx, sz in ((TOP - .09, .465, 1.015), (TOP - .085, .485, 1.035), (TOP + .012, .49, 1.04), (TOP + .022, .465, 1.015))], True, None, None, 1)
    H.tube("Seam", "GloveLeather", rrect(H, -1.9, .47, 1.0) + rrect(H, -1.9, .47, 1.0)[:1], 0.014, 6, 0)
    # 뒤로 젖혀 바깥으로 늘어진 덮개
    path = [(.02, TOP + .02), (.16, TOP + .1), (.27, TOP + .06), (.31, TOP - .08), (.325, TOP - .28), (.315, TOP - .46), (.30, TOP - .54)]
    rows = []
    for i, (dx, y) in enumerate(path):
        w = .47 - (.05 if i in (0,) else 0) - (.07 if i == len(path) - 1 else 0)
        rows.append([H.R(CX + dx + .012 * math.cos(math.pi * j / 8), y, -w + 2 * w * j / 8) for j in range(9)])
    H.mesh("Flap", "GloveLeather", rows, False, None, None, 1, 0.03, fix_normals=False)
    for z in (-.25, .25):
        H.box("Tab", "Leather", (CX + .345, TOP - .4, z), (.03, .42, .1), (0, 0, 0), 1)
        buckle(H, (CX + .365, TOP - .42, z), (0, 0, .07), (0, .07, 0), (1, 0, 0))
    # 앞 주머니와 단추
    H.box("Pocket", "Leather", (CX, -1.6, -.56), (.34, .42, .1), (0, 0, 0), 2)
    H.box("PocketFlap", "GloveLeather", (CX, -1.45, -.615), (.36, .16, .03), (0, 0, 0), 1)
    H.lathe("Stud", "Brass", [(0, 0), (.03, 0), (.024, .015), (0, .022)], 12, 0, base=(CX, -1.49, -.63), axis=(0, 0, -1))
    # 어깨끈: 가방 앞 고리 → 가슴 앞 → 왼 어깨 위 → 등 → 가방 뒤 고리. 납작한 띠
    pts = [(1.2, -1.12, -.50), (1.03, -.98, -.545), (.5, -.35, -.55), (-.1, .36, -.55), (-.62, .97, -.545), (-.72, 1.04, -.44), (-.74, 1.055, 0), (-.72, 1.04, .44), (-.62, .97, .545), (-.1, .36, .55), (.5, -.35, .55), (1.03, -.98, .545), (1.2, -1.12, .50)]
    st = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = [b[k] - a[k] for k in range(3)]
        nrm = (0, 0, -1) if i <= 4 else (0, 0, 1) if i >= 8 else (0, 1, 0)
        if i in (5, 7):
            nrm = (0, .7, -.7 if i == 5 else .7)
        w = (t[1] * nrm[2] - t[2] * nrm[1], t[2] * nrm[0] - t[0] * nrm[2], t[0] * nrm[1] - t[1] * nrm[0])
        st.append((H.R(*p), w, nrm, [(.1, -.012), (.1, .018), (-.1, .018), (-.1, -.012)]))
    H.sweep("Strap", "GloveLeather", st, 1)
    d = 1 / math.hypot(.6, .71)
    buckle(H, (-.36, .665, -.572), (.71 * d * .12, .6 * d * .12, 0), (-.6 * d * .1, .71 * d * .1, 0), (0, 0, -1))
    for z in (-.52, .52):
        H.tube("DRing", "Brass", [H.R(1.2 + .07 * math.cos(a), -1.13 + .07 * math.sin(a), z) for a in [i * math.pi / 6 for i in range(13)]], 0.015, 6, 0)
    # 가슴끈에 꽂은 병 셋(끈과 나란히 기운 고리)
    for k, (s, pot) in enumerate(((.30, "BagPurple"), (.50, "BagGreen"), (.70, "BagOrange"))):
        x, y = .95 - 1.5 * s, -.88 + 1.78 * s
        vial(H, (x - .08, y - .13, -.63), pot, .3, .052, (.35, .94, 0))
        H.box("Loop", "Leather", (x - .035, y - .02, -.615), (.15, .06, .13), (0, 0, -20))
    # 입구에 꽂힌 병들: 높이·기울기가 제각각
    for x, z, y, h, r, tilt, pot in ((1.17, -.33, -1.32, .42, .075, (-.05, 1, -.1), "BagGreen"), (1.36, -.2, -1.36, .4, .065, (.12, 1, .05), "BagPurple"), (1.2, .02, -1.34, .46, .08, (-.08, 1, .04), "BagOrange"),
                                     (1.37, .17, -1.35, .38, .07, (.1, 1, .1), "BagGreen"), (1.22, .33, -1.33, .4, .068, (0, 1, .14), "BagPurple")):
        vial(H, (x, y, z), pot, h, r, tilt)
