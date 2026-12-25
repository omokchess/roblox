# -*- coding: utf-8 -*-
"""audit.py <직업 파일> <그림 폴더> — 힘주는 순간([강]·[중])을 옆(게임 카메라)·비스듬히·앞에서 크게 뽑고, 몸에서 떠 보이는 팔다리와 머리를 뚫는 무기를 적는다."""
import importlib
import sys

import draw
import numpy as np
import stage as S
from run import hidden

m = importlib.import_module(sys.argv[1])
cols = []
for x in m.M:
    if x.name in ("Idle", "Held", "Skills.Guard"):
        continue
    for i, k in enumerate(x.keys):
        t = min(k[0] + .03, x.dur)
        P = x.at(t)
        g = {a: round(b, 2) for a, b in S.joints(P).items() if b > .42}
        bad = []
        hc = P["Root"][0] + P["Root"][1] @ (S.V(0, 1, 0) + P["Head"][1] @ S.V(0, .55, 0))
        hr = P["Root"][1] @ P["Head"][1]
        for s in "WO":
            if s in P and s not in hidden(x, t):
                pc = draw.weapons()[m.WEAPON].get("Main" if s == "W" else "Off")
                if pc and pc["Hand"] not in ("Float", "Back"):
                    ys = [q["At"][1] for q in pc["Parts"]]
                    for y in np.linspace(min(ys), max(ys), 12):
                        if (abs(hr.T @ (S.wpw(P, y, s) - hc)) < (.6, .6, .6)).all():
                            bad.append(round(float(y), 1))
        if g or bad:
            print("  %-22s %.2f %s %s %s" % (x.name, k[0], k[2], g or "", "머리 뚫음 y%s" % bad if bad else ""))
        if "[강]" in k[2] or "[중]" in k[2]:
            if not cols or cols[-1][1] is not k[1]:
                cols.append((x.name.split(".")[-1], k[1], P, k[0], hidden(x, t)))
seen, pick = set(), []
for c in cols:
    if id(c[1]) not in seen:
        seen.add(id(c[1]))
        pick.append(c)
rows = []
for i in range(0, len(pick), 9):
    for yaw in (90, 45, 0):
        rows.append([(P, "%s %.2f" % (n, t) if yaw == 90 else "", yaw, dict(hide=h)) for n, _, P, t, h in pick[i:i + 9]])
draw.sheet("%s/audit_%s.jpg" % (sys.argv[2], sys.argv[1]), rows, m.WEAPON, size=210, scale=25, at=(0, .2, -.6))
