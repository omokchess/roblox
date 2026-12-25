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


def splay(P):
    """두 정강이가 골반에서 ∧ 로 벌어진 정도(도): 앞뒤 · 좌우 — 같은 쪽으로 누우면 0(2026-12-24 사용자 규칙)"""
    a, b = (np.degrees(np.arcsin(np.clip(-P[k][1][:, 1], -1, 1))) for k in ("RLeg", "LLeg"))
    return tuple(float(min(abs(a[i]), abs(b[i]))) if a[i] * b[i] < 0 else 0. for i in (2, 0))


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
    print("── ∧ 로 벌어진 다리(앞뒤 3도 · 좌우 5도 넘는 것, 땅을 딛고 있을 때)")
    for c in data:
        if c.startswith(pre):
            for m, rows in sorted(data[c].items()):
                R = [(i, *splay(P), min(v[1] for v in soles(P))) for i, P in enumerate(pose(r) for r in rows)]
                bad = [r for r in R if r[3] < -2.6 and (r[1] > 3 or r[2] > 5)]
                if bad:
                    w = max(bad, key=lambda r: max(r[1], r[2] - 2))
                    print("  %-26s %-24s %3d/%-3d 프레임  가장 심한 곳 %d: 앞뒤 %.0f 좌우 %.0f" % (c, m, len(bad), len(R), *w[:3]))
