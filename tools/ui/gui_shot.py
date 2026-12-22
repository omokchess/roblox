# -*- coding: utf-8 -*-
"""gui_shot.luau 가 뜬 화면 나무(tools/ui/shots/*.json)를 PNG 로 그린다. 자리·크기·색·겹침 확인용(글꼴은 맑은 고딕으로 대신).
쓰는 법: python tools/ui/gui_shot.py [이름 일부]"""
import glob
import json
import math
import os
import re
import sys
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "tools", "ui", "shots")
VIEW = (1600, 900)
CROP = (0, 560, 1600, 900)  # 전투(숫자로 시작하는 장면)는 아래 띠만


@lru_cache(None)
def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", max(4, int(size)))


@lru_cache(None)
def picture(path):
    return Image.open(os.path.join(ROOT, path[5:])).convert("RGBA")


TINT = [(1, 1, 1)]  # CanvasGroup.GroupColor3 (자식 색에 곱한다)


def rgb(c, default=(255, 255, 255)):
    base = [v * 255 for v in c] if c else default
    return tuple(int(round(v * t)) for v, t in zip(base, TINT[-1]))


def child(node, cls):
    return next((k for k in node["Kids"] if k["Class"] == cls), None)


def colored(text, base):
    """RichText → (글, 글자마다 색). font color 와 <s>(취소선 — 색 뒤 네 번째 값 1) 만 본다"""
    out, colors, stack, strike = [], [], [base], 0
    for part in re.split(r"(<[^>]+>)", text):
        if part in ("<s>", "</s>"):
            strike += 1 if part == "<s>" else -1
        elif part.startswith("<font"):
            m = re.search(r'color="(?:#([0-9a-fA-F]{6})|rgb\((\d+),\s*(\d+),\s*(\d+)\))"', part)
            stack.append(stack[-1] if not m else tuple(bytes.fromhex(m[1])) if m[1] else tuple(int(v) for v in m.groups()[1:]))
        elif part == "</font>":
            stack.pop()
        elif not part.startswith("<"):
            part = part.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
            out.append(part)
            colors += [tuple(stack[-1][:3]) + ((1,) if strike else ())] * len(part)
    return "".join(out), colors


def wrap(text, f, width, wrapped):
    lines = []
    for raw in text.split("\n"):
        cur = ""
        for ch in raw:
            if wrapped and cur and f.getlength(cur + ch) > width:
                head, gap, tail = cur.rpartition(" ")   # 낱말 사이에서 끊는다(로블록스와 같게)
                lines.append(head if gap and ch != " " else cur)
                cur = (tail if gap and ch != " " else "") + ch
            else:
                cur += ch
        lines.append(cur)
    return lines


def draw(canvas, node, px, py, pw, ph, scale, rot, center):
    """px,py = 부모 왼쪽 위(돌리기 전), pw,ph = 부모 크기(픽셀), rot/center = 부모까지 쌓인 회전"""
    if node.get("Visible") is False:
        return
    cls = node["Class"]
    if cls == "CanvasGroup" and tuple(node.get("GroupColor3") or (1, 1, 1)) != (1, 1, 1) and TINT[-1] == (1, 1, 1):
        TINT.append(tuple(node["GroupColor3"]))
        draw(canvas, node, px, py, pw, ph, scale, rot, center)
        TINT.pop()
        return
    if cls in ("UIStroke", "UIScale", "UICorner", "UIPadding", "UIGradient", "UIListLayout", "UITextSizeConstraint", "UIAspectRatioConstraint", "Camera"):
        return
    if cls == "ScreenGui":
        box = (0, 0, VIEW[0], VIEW[1])
        mine = 1.0
    else:
        sc = child(node, "UIScale")
        own = (sc.get("Scale") or 1.0) if sc else 1.0
        mine = scale * own
        sx, ox, sy, oy = node.get("Size") or (0, 0, 0, 0)
        w, h = (sx * pw + ox * scale) * own, (sy * ph + oy * scale) * own
        square = child(node, "UIAspectRatioConstraint")
        if square:
            w = h * (square.get("AspectRatio") or 1)
        ax, ay = node.get("AnchorPoint") or (0, 0)
        qx, qo, ry, ro = node.get("Position") or (0, 0, 0, 0)
        x, y = px + qx * pw + qo * scale - ax * w, py + ry * ph + ro * scale - ay * h
        box = (x, y, w, h)
        r = node.get("Rotation") or 0
        if r and not rot:  # ponytail: 한 겹만 돌린다(기운 카드 안의 기운 문양은 카드 각도로)
            rot, center = r, (x + w / 2, y + h / 2)
        paint(canvas, node, box, mine, rot, center)
    kids = sorted(node["Kids"], key=lambda k: k.get("ZIndex") or 1)
    page = Image.new("RGBA", canvas.size, (0, 0, 0, 0)) if cls == "ScrollingFrame" else canvas   # 넘치는 줄은 잘린다
    for kid in kids:
        draw(page, kid, box[0], box[1], box[2], box[3], mine, rot, center)
    if page is not canvas:
        at = (max(0, int(box[0])), max(0, int(box[1])))
        canvas.alpha_composite(page.crop(at + (int(box[0] + box[2]), int(box[1] + box[3]))), at)


def paint(canvas, node, box, scale, rot, center):
    x, y, w, h = box
    if w < 1 or h < 1:
        return
    pad = 8
    tile = Image.new("RGBA", (int(math.ceil(w)) + pad * 2, int(math.ceil(h)) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    rect = (pad, pad, pad + w - 1, pad + h - 1)
    corner = child(node, "UICorner")
    radius = 0
    if corner:
        c = corner.get("CornerRadius") or [0, 8]
        radius = min(w, h) * min(c[0], 0.5) + c[1] * scale
    bt = node.get("BackgroundTransparency")
    bt = 0 if bt is None else bt
    image = node.get("Image") or ""
    if bt < 1 and not image:
        fill = rgb(node.get("BackgroundColor3"), (163, 162, 165)) + (int(255 * (1 - bt)),)
        d.rounded_rectangle(rect, radius, fill=fill) if radius else d.rectangle(rect, fill=fill)
    if image.startswith("file:"):
        im = picture(image)
        tw, th = max(1, int(round(w))), max(1, int(round(h)))
        part = node.get("ImageRectSize")
        if part and part[0] > 0:
            ox, oy = node.get("ImageRectOffset") or (0, 0)
            im = im.crop((int(ox), int(oy), int(ox + part[0]), int(oy + part[1])))
        if node.get("ScaleType") == "Fit":
            k = min(tw / im.width, th / im.height)
            im2 = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        elif node.get("ScaleType") == "Crop":
            k = max(tw / im.width, th / im.height)
            im2 = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
            cx, cy = (im2.width - tw) // 2, (im2.height - th) // 2
            im2 = im2.crop((cx, cy, cx + tw, cy + th))
        elif node.get("ScaleType") == "Tile" and node.get("TileSize"):
            q = node["TileSize"]
            one = im.resize((max(1, int(q[0] * w + q[1] * scale)), max(1, int(q[2] * h + q[3] * scale))), Image.LANCZOS)
            im2 = Image.new("RGBA", (tw, th))
            for ty in range(0, th, one.height):
                for tx in range(0, tw, one.width):
                    im2.paste(one, (tx, ty))
        elif node.get("ScaleType") == "Slice" and node.get("SliceCenter"):
            c, k = node["SliceCenter"], (node.get("SliceScale") or 1) * scale
            im2 = Image.new("RGBA", (tw, th))
            xs, ys = [0, c[0], c[2], im.width], [0, c[1], c[3], im.height]
            dx = [0, min(tw // 2, round(c[0] * k)), max(tw // 2, tw - round((im.width - c[2]) * k)), tw]
            dy = [0, min(th // 2, round(c[1] * k)), max(th // 2, th - round((im.height - c[3]) * k)), th]
            for i in range(3):
                for j in range(3):
                    if dx[i + 1] > dx[i] and dy[j + 1] > dy[j]:
                        im2.paste(im.crop((int(xs[i]), int(ys[j]), int(xs[i + 1]), int(ys[j + 1]))).resize((dx[i + 1] - dx[i], dy[j + 1] - dy[j]), Image.LANCZOS), (dx[i], dy[j]))
        else:
            im2 = im.resize((max(1, tw), max(1, th)), Image.LANCZOS)
        tint = node.get("ImageColor3")
        a = 1 - (node.get("ImageTransparency") or 0)
        if tint or a < 1:
            bands = im2.split()
            t = tint or (1, 1, 1)
            im2 = Image.merge("RGBA", [bands[i].point(lambda v, m=t[i]: int(v * m)) for i in range(3)] + [bands[3].point(lambda v: int(v * a))])
        tile.alpha_composite(im2, (pad + (tw - im2.width) // 2, pad + (th - im2.height) // 2))
    elif image:
        d.rectangle(rect, fill=(58, 44, 34, 235))  # 올라가 있는 나무 판 그림 대신
    for s in node["Kids"]:
        if s["Class"] == "UIStroke" and node["Class"] != "TextLabel":
            a = int(255 * (1 - (s.get("Transparency") or 0)))
            t = max(1, int(round((s.get("Thickness") or 1) * scale)))
            r2 = (rect[0] - t / 2, rect[1] - t / 2, rect[2] + t / 2, rect[3] + t / 2)
            d.rounded_rectangle(r2, radius, outline=rgb(s.get("Color"), (0, 0, 0)) + (a,), width=t)
    text = (node.get("Text") or "").replace("\u2212", "-")   # 맑은 고딕에 없는 빼기 기호
    if text:
        ink, inks, at = rgb(node.get("TextColor3"), (27, 42, 53)), None, 0
        if node.get("RichText"):
            text, inks = colored(text, ink)
        size = (node.get("TextSize") or 14) * scale
        if node.get("TextScaled"):
            limit = child(node, "UITextSizeConstraint") or {}
            size = (limit.get("MaxTextSize") or 40) * scale
            while size > (limit.get("MinTextSize") or 4) * scale and len(wrap(text, font(size * 0.86), w, True)) * size * 1.05 > h:
                size -= 0.5
        f = font(size * 0.86)
        a = int(255 * (1 - (node.get("TextTransparency") or 0)))
        lines = wrap(text, f, w, node.get("TextWrapped"))
        lh = size * 1.05
        keep = max(1, int(h // lh)) if node.get("TextWrapped") else len(lines)   # 줄바꿈 글자는 TextWrapped 가 아니어도 줄을 바꾼다
        lines = lines[:max(keep, 1)]
        ya = node.get("TextYAlignment")
        ty = pad + (h - lh * len(lines)) * (0 if ya == "Top" else 1 if ya == "Bottom" else 0.5)
        for ln in lines:
            while f.getlength(ln) > w + 1 and len(ln) > 1 and not node.get("TextWrapped"):
                ln = ln[:-2] + "…" if len(ln) > 2 else ln[:1]
            lw = f.getlength(ln)
            xa = node.get("TextXAlignment")
            tx = pad + (0 if xa == "Left" else w - lw if xa == "Right" else (w - lw) / 2)
            start = 0
            while start < len(ln):  # 같은 색끼리 이어서 그린다
                color, stop = ink, len(ln)
                if inks:
                    for i in range(start, len(ln)):
                        k = text.find(ln[i], at)
                        k = at if k < 0 else k
                        tone = inks[min(k, len(inks) - 1)]
                        if i == start:
                            color = tone
                        elif tone != color:
                            stop = i
                            break
                        at = k + 1
                d.text((tx + f.getlength(ln[:start]), ty - size * 0.16), ln[start:stop], font=f, fill=tuple(color[:3]) + (a,))
                if len(color) > 3:  # 취소선
                    x0, ym = tx + f.getlength(ln[:start]), ty + size * 0.42
                    d.line([(x0, ym), (x0 + f.getlength(ln[start:stop]), ym)], fill=tuple(color[:3]) + (a,), width=max(1, int(size * 0.08)))
                start = stop
            ty += lh
    ox, oy = x - pad, y - pad
    if rot:
        # 부모 회전 중심을 축으로 조각 가운데를 옮기고 조각도 돌린다
        cx, cy = ox + tile.width / 2, oy + tile.height / 2
        t = math.radians(rot)
        dx, dy = cx - center[0], cy - center[1]
        cx, cy = center[0] + dx * math.cos(t) - dy * math.sin(t), center[1] + dx * math.sin(t) + dy * math.cos(t)
        tile = tile.rotate(-rot, expand=True, resample=Image.BICUBIC)
        ox, oy = cx - tile.width / 2, cy - tile.height / 2
    ox, oy = int(round(ox)), int(round(oy))
    if ox < 0 or oy < 0:
        tile = tile.crop((max(0, -ox), max(0, -oy), tile.width, tile.height))
        ox, oy = max(0, ox), max(0, oy)
    if ox < canvas.width and oy < canvas.height:
        canvas.alpha_composite(tile, (ox, oy))


if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    for path in sorted(glob.glob(os.path.join(OUT, "*.json"))):
        if want not in os.path.basename(path):
            continue
        canvas = Image.new("RGBA", VIEW, (104, 112, 124, 255))
        draw(canvas, json.load(open(path, encoding="utf-8")), 0, 0, VIEW[0], VIEW[1], 1.0, 0, (0, 0))
        canvas.crop(CROP if os.path.basename(path)[0].isdigit() else (0, 0) + VIEW).convert("RGB").save(path[:-5] + ".png")
        print(os.path.basename(path)[:-5])
