# -*- coding: utf-8 -*-
"""
paper_platinum.py — 넷째 종이(특수 스킬 카드): 차가운 흰 송아지 가죽 + 백금박 가장자리 + 짙은 남빛 밀랍 봉인. (2026-12-18)

자리(가운데 선 높이·봉인 자리·크기)는 card_skill.py 의 금 종이와 같다. 노란 기운은 넣지 않는다.
작게 봐도 다른 등급과 갈리게: 넓은 백금박 띠 + 모서리마다 박이 먹어 든 자국 + 남빛 봉인·리본.

돌리는 법: python tools/card_art/paper_platinum.py  → tools/card_art/out/CardPaper_Platinum.png (512x830)
"""
import os

import numpy as np
from PIL import Image, ImageDraw

from card_skill import DIV, H, OUT, W, fbm, noise, rule, wax_seal

VELLUM = np.array((241, 243, 246), np.float32)
SEAL, RIBBON = (34, 36, 78), (26, 27, 58, 255)


def sstep(x, a=0.45, b=0.7):
    t = np.clip((x - a) / (b - a), 0, 1)
    return (t * t * (3 - 2 * t))[..., None]


def leaf(seed):
    """백금박: 푸른 회색 바탕에 사선으로 흐르는 날카로운 반사 띠 + 잔금"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (xx * 0.8 + yy) / 62 + 1.6 * noise(W, H, 90, seed)
    band = 0.5 + 0.5 * np.sin(t)
    v = 0.52 + 0.30 * band + 0.30 * band ** 9 - 0.10 * noise(W, H, 5, seed + 1)
    wr = np.abs(noise(W, H, 16, seed + 2) - 0.5)
    v -= 0.07 * np.exp(-(wr / 0.02) ** 2)                      # 박이 접힌 잔금
    return np.stack([v * 236, v * 241, v * 249], -1)


def paper(seed=3):
    col = VELLUM * (0.93 + 0.09 * fbm(W, H, seed)[..., None])
    # 송아지 가죽의 잔 실핏줄: 한쪽으로 흐르는 아주 옅은 선(고리로 닫히지 않게 길게 늘인 잡음)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    w = xx * 0.9 + yy * 0.42 + 90 * fbm(W, H, seed + 30, (170, 70, 26), (0.6, 0.28, 0.12))
    vein = np.abs((w / 57) % 1 - 0.5) / (0.35 + noise(W, H, 60, seed + 31))
    col = col * (1 - 0.055 * np.exp(-(vein / 0.022) ** 2)[..., None] * sstep(noise(W, H, 46, seed + 32)) * np.array([1.0, 0.85, 0.6]))
    col *= 1 - 0.035 * (np.asarray(Image.effect_noise((W, H), 40), np.float32)[..., None] / 255 - 0.5)
    d = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy])
    # 가장자리 그늘은 누렇게 타지 않고 차갑게 가라앉는다
    sh = np.clip(1 - d / 46, 0, 1) ** 2.0
    col *= 1 - sh[..., None] * np.array([0.20, 0.17, 0.12])
    # 박: 가장자리 띠가 손으로 붙인 듯 들쭉날쭉하고 모서리에서 넓게 먹어 든다
    corner = np.minimum.reduce([np.hypot(xx - a, yy - b) for a in (0, W - 1) for b in (0, H - 1)])
    reach = 9 + 7 * noise(W, H, 26, seed + 8) + 3 * noise(W, H, 5, seed + 9) + 26 * np.clip(1 - corner / 78, 0, 1)
    m = np.clip((reach - d) / 1.6, 0, 1)
    rim = np.exp(-((d - reach - 1.5) / 1.6) ** 2) * 0.28       # 박 두께가 종이에 지는 그늘
    col *= 1 - rim[..., None] * np.array([1.0, 0.9, 0.7])
    lf = leaf(seed)
    col = col * (1 - m[..., None]) + lf * m[..., None]
    mask = np.clip(d, 0, 1.5) / 1.5
    p = Image.fromarray(np.dstack([col.clip(0, 255), mask * 255]).astype(np.uint8), "RGBA")

    # 가운데 선(짙은 남빛 먹선 + 위에 백금 선)과 리본 — 3배로 그려 줄인다
    y, k = int(H * DIV), 3
    big = Image.new("RGBA", (W * k, H * k), (40, 44, 80, 0))
    dr = ImageDraw.Draw(big)
    rule(dr, y * k, 34 * k, (W - 34) * k, (40, 44, 80, 255), seed + 11, 2.7 * k)
    rule(dr, (y - 0.6) * k, 60 * k, (W - 60) * k, (196, 208, 228, 255), seed + 11, 0.8 * k)
    cx = W - 62
    for sx in (-1, 1):
        x0 = cx + sx * 7
        pts = [(x0, y), (x0 + sx * 18, y + 70), (x0 + sx * 10, y + 61), (x0 + sx * 1, y + 73), (x0 - sx * 8, y + 3)]
        dr.polygon([(a * k, b * k) for a, b in pts], fill=RIBBON)
        dr.line([((x0 + sx * 3) * k, (y + 24) * k), ((x0 + sx * 13) * k, (y + 62) * k)], fill=(150, 164, 200, 255), width=4)
    p.alpha_composite(big.resize((W, H), Image.LANCZOS))
    r = 28
    p.alpha_composite(wax_seal(r, SEAL, "star", seed), (cx - int(r * 1.5), y - int(r * 1.5)))
    return p


if __name__ == "__main__":
    im = paper()
    a = np.asarray(im, np.float32)
    mid = a[60:360, 60:-60, :3].mean((0, 1))
    assert im.size == (512, 830) and mid[2] >= mid[0], "노란 기운이 돈다 %s" % mid
    im.save(os.path.join(OUT, "CardPaper_Platinum.png"))
    print("만듦 CardPaper_Platinum.png", mid.round())
