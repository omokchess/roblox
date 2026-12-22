# -*- coding: utf-8 -*-
"""geo_sheet.py — 폴더의 사진을 한 장으로. python tools/geo_sheet.py <폴더> <나올 그림> [가로 장수]"""
import glob
import os
import sys

from PIL import Image

fs = sorted(glob.glob(os.path.join(sys.argv[1], "[0-9]*.png")))
n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
w, h = 2560 // n, 2560 // n * 9 // 16
im = Image.new("RGB", (w * n, h * -(-len(fs) // n)))
for i, f in enumerate(fs):
    a = Image.open(f).convert("RGB")
    k = max(w / a.width, h / a.height)
    a = a.resize((round(a.width * k), round(a.height * k)))
    x, y = (a.width - w) // 2, (a.height - h) // 2
    im.paste(a.crop((x, y, x + w, y + h)), (i % n * w, i // n * h))
im.save(sys.argv[2], quality=88)
print(len(fs), im.size)
