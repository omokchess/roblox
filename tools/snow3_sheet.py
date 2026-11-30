# -*- coding: utf-8 -*-
"""snow3_sheet.py — snow3_shot.py 이름표(shotlog.txt)와 스튜디오 스크린샷을 시각으로 짝지어 모으고 사진판(3x2)을 만든다. 2026-11-30 총괄.

python tools/snow3_sheet.py <출력 폴더> [이름표 접두사…]
  각 스크린샷 = 그보다 앞선 가장 늦은 이름표. 같은 이름표에 여러 장이면 마지막 것.
  출력: <폴더>/NN_<이름표>.png, <폴더>/판_NN.jpg
"""
import datetime
import glob
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

RECV = os.environ.get("RECV_DIR", r"C:\Users\hhksh\AppData\Local\Temp\claude\b0147d3e513e77ed\4742eaf9-dfe8-480f-bb11-850642c4485c\scratchpad\recv")
SHOTS = r"C:\Users\hhksh\OneDrive\사진\Roblox"

out = sys.argv[1]
only = [a for a in sys.argv[2:] if not a.startswith("-")]
skip = [a[1:] for a in sys.argv[2:] if a.startswith("-")]  # -이름표 = 빼기
os.makedirs(out, exist_ok=True)
log = []
for line in open(os.path.join(RECV, "shotlog.txt"), encoding="utf-8"):
    t, label = line.rstrip("\n").split(" ", 1)
    log.append((float(t), label))
log.sort()
pick = {}
for f in glob.glob(os.path.join(SHOTS, "RobloxScreenShot*.png")):
    # 파일 쓰기가 늦어 수정 시각은 다음 이름표보다 뒤일 수 있다 → 이름의 찍은 시각(YYYYMMDD_HHMMSSmmm)을 쓴다
    stem = os.path.basename(f)[16:-4]
    m = datetime.datetime.strptime(stem[:15], "%Y%m%d_%H%M%S").timestamp() + int(stem[15:18]) / 1000
    prev = [lb for t, lb in log if t <= m]
    if prev and m - log[0][0] < 6 * 3600:
        lb = prev[-1]
        if lb not in pick or m > pick[lb][0]:
            pick[lb] = (m, f)
order = [lb for _, lb in log if lb in pick and lb not in skip and (not only or any(lb.startswith(p) for p in only))]
order = list(dict.fromkeys(order))
font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 26)
files = []
for i, lb in enumerate(order, 1):
    dst = os.path.join(out, "%02d_%s.png" % (i, lb))
    shutil.copy2(pick[lb][1], dst)
    files.append((lb, dst))
TW, TH = 800, 450
for s in range(0, len(files), 6):
    sheet = Image.new("RGB", (TW * 3, TH * 2), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for k, (lb, f) in enumerate(files[s:s + 6]):
        im = Image.open(f).convert("RGB")
        im.thumbnail((TW, TH))
        x, y = (k % 3) * TW, (k // 3) * TH
        sheet.paste(im, (x, y))
        tag = "%02d %s" % (s + k + 1, lb)
        d.rectangle([x, y, x + 14 * len(tag) + 20, y + 36], fill=(0, 0, 0))
        d.text((x + 8, y + 3), tag, font=font, fill=(255, 230, 120))
    sheet.save(os.path.join(out, "판_%02d.jpg" % (s // 6 + 1)), quality=85)
print(len(files), "장 →", out)
for lb, f in files:
    print(os.path.basename(f))
