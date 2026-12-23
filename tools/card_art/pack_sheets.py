# -*- coding: utf-8 -*-
"""
pack_sheets.py — 탑 능력 카드 그림(out/ability/<카드 Id>.png, 340x256)을 1024 시트로 묶고, 탑 카드 모양 미리보기를 만든다. (2026-12-22)

  python tools/card_art/pack_sheets.py                   # out/ability 의 모든 그림 → out/sheets/<직업>_<n>.png + src/shared/CardArtSheets.luau
  python tools/card_art/pack_sheets.py Alchemist Florist # 이 직업만 다시 묶는다(다른 직업의 시트·표는 그대로)
  python tools/card_art/pack_sheets.py --one Pilot       # 직업을 나누지 않고 한 묶음(Pilot_1 …)으로 — 시범용
  python tools/card_art/pack_sheets.py --preview <파일 이름> <카드 Id> ...   # 탑 카드 실제 모양(폭 230 과 2배) → out/<파일 이름>
시트는 3열×4행(칸 340x256, 오른쪽 4px 남음), 칸은 Id 이름순. X·Y 는 칸 왼쪽 위의 시트 픽셀(ImageRectOffset, 칸 크기는 340x256 고정).
"""
import glob
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ROOT = os.path.join(HERE, "..", "..")
CW, CH, COLS, ROWS, SIZE = 340, 256, 3, 4, 1024
PAPER = dict(Common="Bronze", Rare="Silver", Essential="Gold")
GRADE = dict(Common="일반", Rare="희귀", Essential="필수")


def art(cid):
    im = Image.open(os.path.join(OUT, "ability", cid + ".png")).convert("RGBA")
    assert im.size == (CW, CH), "%s 크기 %s" % (cid, im.size)
    return im


def pack(one=None, only=()):
    groups = {}
    for p in sorted(glob.glob(os.path.join(OUT, "ability", "*.png"))):
        cid = os.path.basename(p)[:-4]
        if only and cid.split("_")[0] not in only:
            continue
        groups.setdefault(one or cid.split("_")[0], []).append(cid)
    os.makedirs(os.path.join(OUT, "sheets"), exist_ok=True)
    rows = {}
    for g, ids in groups.items():
        for n in range(0, len(ids), COLS * ROWS):
            name = "%s_%d" % (g, n // (COLS * ROWS) + 1)
            sh = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
            for i, cid in enumerate(ids[n:n + COLS * ROWS]):
                xy = i % COLS * CW, i // COLS * CH
                sh.paste(art(cid), xy)
                rows[cid] = (name,) + xy
            sh.save(os.path.join(OUT, "sheets", name + ".png"))
            print("시트", name, len(ids[n:n + COLS * ROWS]))
    # 자가 점검: 표의 자리에서 잘라 낸 것이 원본과 같은가
    for cid, (name, x, y) in rows.items():
        cut = Image.open(os.path.join(OUT, "sheets", name + ".png")).crop((x, y, x + CW, y + CH))
        assert cut.tobytes() == art(cid).tobytes(), cid
    if only:                                        # 나머지 직업은 지금 표 그대로(그리는 중인 그림이 섞이지 않게)
        old = open(os.path.join(ROOT, "src", "shared", "CardArtSheets.luau"), encoding="utf-8").read()
        for c, n, x, y in re.findall(r'\["(\w+)"\] = \{ Sheet = "(\w+)", X = (\d+), Y = (\d+)', old):
            if c.split("_")[0] not in only:
                rows[c] = (n, int(x), int(y))
    lines = ['\t["%s"] = { Sheet = "%s", X = %d, Y = %d },' % ((c,) + r) for c, r in sorted(rows.items())]
    with open(os.path.join(ROOT, "src", "shared", "CardArtSheets.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write("--!strict\n-- tools/card_art/pack_sheets.py 가 만든다(손으로 고치지 않는다). 탑 능력 카드 그림의 시트와 칸 자리(px), 칸 크기는 %dx%d.\n" % (CW, CH)
                + "local CardArtSheets: { [string]: { Sheet: string, X: number, Y: number } } = {\n" + "\n".join(lines) + "\n}\n\nreturn CardArtSheets\n")


def info(cid):
    src = open(os.path.join(ROOT, "src", "shared", "AbilityCards", cid.split("_")[0] + "Cards.luau"), encoding="utf-8").read()
    body = src[src.index('Id = "%s"' % cid):]
    get = lambda k: re.search(r'\b%s = "((?:[^"\\]|\\.)*)"' % k, body).group(1)
    text = re.sub(r"~~(.*?)~~", r"\1", get("Description").replace('\\"', '"').replace("\\n", "\n"))
    return get("Name"), get("Grade"), re.sub(r"[`{}\[\]]", "", text).replace("−", "-")   # 맑은 고딕에 없는 빼기표


def wrap(text, font, width):
    out = []
    for line in text.split("\n"):
        cur = ""
        for word in line.split(" "):
            if cur and font.getlength(cur + " " + word) > width:
                out.append(cur)
                cur = "   " + word
            else:
                cur = cur + " " + word if cur else word
        out.append(cur)
    return out


def tower_card(cid, w):
    """InkUi.Card 와 같은 자리: 그림 칸 가로 0.16~0.84·위 0.04·높이 0.36(글이 길면 0.30), 그림은 Crop"""
    k, h = w / 250, w * 830 // 512
    name, grade, text = info(cid)
    font = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/malgun%s.ttf" % ("bd" if b else ""), max(8, round(s * 0.86)))
    size = max(13, int(18 * k))
    for ah in (0.36, 0.30):
        lines = wrap(text, font(size), 0.82 * w)
        y0 = (0.49 if ah < 0.36 else ah + 0.17) * h
        if y0 + len(lines) * size * 1.23 < 0.975 * h:
            break
    while y0 + len(lines) * size * 1.23 > 0.975 * h and size > 9:
        size -= 0.5
        lines = wrap(text, font(size), 0.82 * w)
    p = Image.open(os.path.join(OUT, "CardPaper_%s.png" % PAPER[grade])).convert("RGBA").resize((w, h), Image.LANCZOS)
    bw, bh = round(0.68 * w), round(ah * h)
    s = max(bw / CW, bh / CH)
    a = art(cid).resize((round(CW * s), round(CH * s)), Image.LANCZOS)
    x, y = (a.width - bw) // 2, (a.height - bh) // 2
    p.alpha_composite(a.crop((x, y, x + bw, y + bh)), (round(0.16 * w), round(0.04 * h)))
    d = ImageDraw.Draw(p)
    d.text((w / 2, (ah + 0.0825) * h), name, (40, 26, 18), font(19 * k, True), anchor="mm")
    d.text((w / 2, (ah + 0.1475) * h), GRADE[grade], (98, 74, 54), font(max(11, 13 * k), True), anchor="mm")
    for i, t in enumerate(lines):
        d.text((0.08 * w, y0 + i * size * 1.23), t, (40, 26, 18), font(size))
    return p


def preview(name, ids):
    """위: 실제 크기(폭 230), 아래: 2배. 많으면 줄을 바꾼다"""
    g, w = 16, 230
    h, H = w * 830 // 512, 2 * w * 830 // 512
    cols = min(9, (len(ids) + 1) // 2)
    n = max(min(len(ids), 9), (cols * (2 * w + g)) // (w + g))
    rows = -(-len(ids) // n)
    im = Image.new("RGB", (max(n * (w + g), cols * (2 * w + g)) + g, rows * (h + g) + -(-len(ids) // cols) * (H + g) + g), (34, 28, 24))
    for i, cid in enumerate(ids):
        a, b = tower_card(cid, w), tower_card(cid, 2 * w)
        im.paste(a, (g + i % n * (w + g), g + i // n * (h + g)), a)
        im.paste(b, (g + i % cols * (2 * w + g), g + rows * (h + g) + i // cols * (H + g)), b)
    im.save(os.path.join(OUT, name))
    print("미리보기", name, im.size)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--preview":
        preview(a[1], a[2:])
    else:
        pack(a[1]) if a and a[0] == "--one" else pack(None, a)
