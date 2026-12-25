# -*- coding: utf-8 -*-
"""slide.py <dump.json> [앞글자] — 발이 땅에서 얼마나 미끄러지나(dump.luau 로 뽑은 것). 2026-12-26
버팀발 = 그 순간 덜 움직이는 발. 모션마다 버팀발·다른 발이 땅에 닿은 채 미끄러진 길이, 몸이 앞뒤로 간 폭을 적는다(전투 칸 이동 Dash 는 뺀 캐릭터 공간)."""
import json, sys, numpy as np
from study import pose
from stage import V


def soles(P):
    out = []
    for k in ("RLeg", "LLeg"):
        e, R = P[k]
        c = [e + R @ V(x, -2, z) for x in (-.5, .5) for z in (-.5, .5)]
        out.append((e - 2 * R[:, 1], min(v[1] for v in c)))
    return out


def slide(rows):
    F = [soles(p) for p in rows]
    d = np.array([[np.hypot(*(b[i][0] - a[i][0])[[0, 2]]) * (min(a[i][1], b[i][1]) < -2.85) for i in (0, 1)] for a, b in zip(F, F[1:])])
    z = [p["Root"][0][2] for p in rows]
    return d.min(1).sum(), d.max(1).sum(), max(z) - min(z), d


if __name__ == "__main__":
    data, pre, al = json.load(open(sys.argv[1])), (sys.argv[2:] or [""])[0], []
    for c in data:
        if c.startswith(pre):
            for m, rows in sorted(data[c].items()):
                if m.startswith("Skills."):
                    a, b, z, _ = slide([pose(r) for r in rows])
                    al.append((a, b, z))
                    print("%-26s %-28s 버팀발 %.2f  다른 발 %.2f  몸 앞뒤 %.2f" % (c, m[7:], a, b, z))
    print("중앙값: 버팀발 %.2f · 다른 발 %.2f · 몸 앞뒤 %.2f" % tuple(np.median(al, 0)))
