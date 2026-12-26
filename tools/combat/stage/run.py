# -*- coding: utf-8 -*-
"""run.py <직업 파일> [look <그림 폴더> [모션 이름들…]]  — look 없으면 Luau 를 쓰고 검사한다."""
import importlib
import os
import sys

import stage as S

import draw
import rules

m = importlib.import_module(sys.argv[1])


def hidden(x, t):
    """그때 안 보이는 조각(Stowed 는 처음부터, 그다음 Hide 사건대로)"""
    w = draw.weapons()[m.WEAPON]
    h = {s: bool((w.get(p) or {}).get("Stowed")) for s, p in (("W", "Main"), ("O", "Off"))}
    for e in x.events:
        if e[1] == "Hide" and e[0] <= t:
            h[e[2].get("slot", "W")] = e[2].get("on", True)
    return [s for s in h if h[s]]


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "look":
        names = sys.argv[4:]
        for part, sel in (("a", [x for x in m.M if not x.name.startswith("Skills.")]), ("b", [x for x in m.M if x.name.startswith("Skills.")])):
            sel = [x for x in sel if not names or x.name.split(".")[-1] in names]
            rows = []
            for x in sel:
                ks = [k for i, k in enumerate(x.keys) if i == 0 or k[1] is not x.keys[i - 1][1]]
                rows.append([(x.at(min(k[0] + .03, x.dur)), "%s %.2f %s" % (x.name.split(".")[-1], k[0], k[2].split("]")[-1].strip()), 90, dict(hide=hidden(x, k[0] + .03), **getattr(m, "OPT", {}).get(x.name, {}))) for k in ks][-12:])
                if names:
                    rows.append([(a, "", 25, o) for a, _, _, o in rows[-1]])
            if rows:
                draw.sheet(os.path.join(sys.argv[3], "%s_%s.jpg" % (sys.argv[1], part)), rows, m.WEAPON, size=230, scale=21, at=(0, .3, -.9))
    else:
        S.write(m.CLASS, m.HEAD, m.M)
    S.check(m.M)
    rules.table([(m.CLASS, x.name, [x.at(i / 30) for i in range(int(x.dur * 30) + 1)], bool(x.dash)) for x in m.M], True)  # 회사/모션_규칙.md
