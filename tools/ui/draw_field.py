# -*- coding: utf-8 -*-
"""draw_field.py — 필드 화면(FieldHud)이 쓰는 그림: 먹 지도 네 장(2×2, 한 장 = 4000×5000 칸)과 작은 그림 한 장(FieldIcons, 128 칸 4×3).
  python tools/ui/draw_field.py → tools/ui/out/FieldMap_<줄><칸>.png · FieldIcons.png → C:/claude/up/field 에 복사해 upload_images.py
지도 높이 = tools/trap_scan.py 재기 결과를 10 칸에 하나씩 뽑은 것(x -4000.., z -5000..). 땅을 많이 고치면 다시 그린다."""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "C:/claude/UI_도형/만든코드")
import wire as W  # noqa: E402  사용자가 고른 시안의 도형 그대로

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def worldmap(w=1600, h=2000):
    a = np.asarray(Image.fromarray(W.MAP.T).resize((w, h), Image.BILINEAR))
    land = a > -1
    gy, gx = np.gradient(a)
    # 빛은 왼쪽 위에서, 높을수록 밝게. 반대로 하면 솟은 땅이 파인 것처럼 보인다(2027-01-02 사용자)
    tone = np.clip(.50 + np.clip(a, 0, 700) / 700 * .24 + np.clip((gx + gy) * .05, -.34, .2), .12, .9)
    edge = land & ~(np.roll(land, 2, 0) & np.roll(land, -2, 0) & np.roll(land, 2, 1) & np.roll(land, -2, 1))
    g = np.where(land, tone, .93)
    g[edge] = .2
    return Image.fromarray(np.clip(np.stack([g * 252, g * 248, g * 238], 2), 0, 255).astype("uint8"))


def potion(s, x, y, k=1.0, c=(190, 110, 96)):
    s.box(x - 4 * k, y - 22 * k, 8 * k, 9 * k, W.SOFT)
    s.ell(x, y, 13 * k, fill=c)


def arrow(s, x, y, k=1.0):
    s.poly([(x, y - 22), (x + 17, y + 20), (x, y + 9), (x - 17, y + 20)], W.RED, W.WHITE, 3)


ICONS = [("지도", W.o_map), ("할 일", W.o_note), ("자루", W.o_sack), ("인형", W.o_doll), ("책상", W.o_cards),
         ("포션1", lambda s, x, y, k: potion(s, x, y + 4, 1.7 * k)), ("포션2", lambda s, x, y, k: potion(s, x, y + 4, 1.7 * k, (150, 160, 120))),
         ("화살표", arrow), ("세모", lambda s, x, y, k: s.poly([(x - 26, y + 24), (x, y - 24), (x + 26, y + 24)], W.INK, None)),
         ("동전", lambda s, x, y, k: s.ell(x, y, 24, fill=(226, 190, 96), lw=4))]


def sheet():
    """흰 바탕·검은 바탕에 한 번씩 그려 투명도를 되찾는다"""
    im = Image.new("RGBA", (512, 384))
    for i, (_, f) in enumerate(ICONS):
        a, b = (np.asarray(d.im.crop((0, 0, 128, 128))).astype(float) for d in (W.S((255, 255, 255)), W.S((0, 0, 0))) if f(d, 32, 32, .6 if i < 5 else 1) is None)
        al = 1 - (a - b).mean(2) / 255
        rgb = b / np.maximum(al, .004)[..., None]
        im.paste(Image.fromarray(np.clip(np.dstack([rgb, al * 255]), 0, 255).astype("uint8"), "RGBA"), (i % 4 * 128, i // 4 * 128))
    return im


if __name__ == "__main__":
    m = worldmap()
    for r in range(2):
        for c in range(2):
            m.crop((c * 800, r * 1000, c * 800 + 800, r * 1000 + 1000)).save(f"{OUT}/FieldMap_{r}{c}.png")
    sheet().save(f"{OUT}/FieldIcons.png")
    p = Image.new("RGB", (1600, 2000 + 400), (200, 190, 170))
    p.paste(m, (0, 0))
    p.paste(sheet(), (40, 2008), sheet())
    p.resize((800, 1200)).save(sys.argv[1] if len(sys.argv) > 1 else f"{OUT}/field_preview.png")
