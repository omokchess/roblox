# -*- coding: utf-8 -*-
"""trap_fill.py — trap_scan.py 가 찾은 틈을 메운다(2027-01-02). 둘레의 가장 낮은 자리까지 옆 벽과 같은 돌로 채우고, 위는 둘레 땅과 같은 땅으로 덮는다.
  python tools/trap_fill.py   → tools/trap_out/*.json   그다음 GEO_DATA=tools/trap_out GEO_TOP="뒤주 메움" GEO_DIM=.6 python tools/geo_studio.py push
메운 것은 쌓아 간다: 다시 재서 남은 틈을 더 메울 때 앞서 메운 것(trap_out/done.json)에 더한다."""
import json
import os
import sys

import numpy as np

import geo_build as B
from gap_fill import SEED
from trap_scan import NZ, S, TMP, X0, Z0

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "trap_out")
# 메우지 않는 것: 건물 안뜰·채광창(아래에 문이 있거나 지붕으로만 닿음), 승강기 칸, 용암 길
KEEP = ("WoodLight", "BasaltLight", "Marble", "/Basalt", "Coll", "용암바닥", "칸 바닥", "칸 널", "/막이")
LOOK = """local rp = RaycastParams.new()
rp.RespectCanCollide, rp.IgnoreWater, rp.FilterType = true, true, Enum.RaycastFilterType.Exclude
rp.FilterDescendantsInstances = { workspace.Surface:FindFirstChild("심연") }
local out = {}
local ROCK = { Slate = 1, Basalt = 1, Grass = 1, LeafyGrass = 1, Sand = 1, Snow = 1, Sandstone = 1, Limestone = 1, Ground = 1, Rock = 1, Mud = 1, Ice = 1, Glacier = 1, CrackedLava = 1, Salt = 1, Pebble = 1, Cobblestone = 1, Concrete = 1, Granite = 1 }
local function look(h) return h and not h.Instance:IsA("Terrain") and h.Instance.Transparency < .5 and ROCK[h.Instance.Material.Name] and string.format("%%d,%%d,%%d,%%s", h.Instance.Color.R * 255, h.Instance.Color.G * 255, h.Instance.Color.B * 255, h.Instance.Material.Name) or "" end
for _, q in game:GetService("HttpService"):JSONDecode([==[%s]==]) do
	local best = ""
	for _, r in q.r do
		best = look(workspace:Raycast(Vector3.new(r[1] + .53, r[3] + 8, r[2] + .53), Vector3.new(0, -12, 0), rp))
		if best ~= "" then break end
	end
	local wall = ""
	for _, d in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		wall = look(workspace:Raycast(Vector3.new(q.c[1] + .53, (q.c[3] + q.r[1][3]) / 2, q.c[2] + .53), d * 80, rp))
		if wall ~= "" then break end
	end
	table.insert(out, best .. "|" .. wall)
end
return table.concat(out, "\\n")"""
# 둘레가 너무 높아 다 메우면 산이 되는 넓은 자리: 벽을 따라 오르는 넓은 바위를 손으로 놓는다 (x0, x1, z0, z1, 윗면)
ROCK = [(-168, -158.5, -2274, -2264, 226.6), (-169, -158.5, -2284, -2274, 231), (-167, -158, -2294, -2284, 235.4), (-168, -158, -2304, -2294, 239.8), (-170, -161, -2313, -2304, 244.2),
        (-161, -153, -2296, -2289, 254.4), (-162, -153, -2289, -2282, 258.8), (-162, -152, -2282, -2273, 263.2), (-152, -142, -2281, -2268, 267.6), (-153, -142, -2268, -2258, 272),
        (-142, -133, -2270, -2259, 276.2), (-136, -127, -2273.5, -2269.5, 283.4), (-136, -127, -2278, -2273.5, 287)]
DEEP = [(-1696, -1661, -1280, -1181, 163.8), (-1674, -1666, -1292, -1280, 163.8)]             # 나가는 길이 몸보다 좁은 골: 네모 안을 이 높이까지
# 지붕 밑 주머니(trap_wide.py 밑확인): x0, x1, z0, z1, y0, y1, 빛깔, 재질
POCKET = [(-1540, -1504, 1680, 1716, -8, 5.4, (61, 62, 55), "Slate"), (-2769.4, -2755, -1763.4, -1754.6, 134, 140.5, (102, 144, 172), "Glacier"), (-2524, -2494.6, -2696.4, -2686.6, 338, 349, (236, 240, 246), "Snow"),
          (-1028, -1000, -3007, -2997.4, 362, 371.1, (236, 240, 246), "Snow"), (-92, -85, -2679.6, -2672.6, 103, 110, (107, 149, 177), "Glacier")]
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def pick():
    rows = json.load(open(os.path.join(TMP, "trap_ok.json"), encoding="utf-8"))
    hole = [r for r in rows if r[6] == "나감" and -8 < r[2] < 3 and r[3] > 12]                   # 땅 밑 빈 바다로 빠지는 구멍
    return [r for r in rows if r[6] == "갇힘"] + hole


def plan(rows, H):
    """틈마다 메울 칸·높이·둘레 칸"""
    out = []
    for r in rows:
        i, k = np.unravel_index(np.array(r[5]), H.shape)
        i0, i1, k0, k1 = i.min() - 3, i.max() + 5, k.min() - 3, k.max() + 5
        h = H[i0:i1, k0:k1] / S
        m = np.zeros(h.shape, bool)
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):                                        # 몸 폭으로 본 칸 → 진짜 칸
            m[i - i0 + a, k - k0 + b] = True
        for d in SIDES:                                                                      # 벽에 바짝
            m |= np.roll(m, d, (0, 1))
        low = m & (h < r[3] - 1)
        rim = np.argwhere(~low & (abs(h - r[3]) < 1.5))
        if not low.any():
            continue
        if not len(rim):
            rim = np.argwhere(~low & (h >= r[3]))
        c = (np.median(i) - i0, np.median(k) - k0)
        rim = sorted(rim.tolist(), key=lambda v: abs(v[0] - c[0]) + abs(v[1] - c[1]))[::max(1, len(rim) // 6)][:6]
        q = np.argwhere(low)
        mid = q[np.argmin(abs(q - np.array(c)).sum(1))]
        out.append(dict(low=low, h=h, L=r[3], at=(int(i0) + X0, int(k0) + Z0), n=len(r[5]),
                        ask=dict(r=[[int(a + i0) + X0, int(b + k0) + Z0, float(h[a, b])] for a, b in rim] or [[r[0], r[1], r[3]]], c=[int(mid[0] + i0) + X0, int(mid[1] + k0) + Z0, float(h[tuple(mid)])])))
    return out


def rects(m, top):
    """칸 덩이를 크기 top 안쪽의 네모로"""
    left = m.copy()
    while left.any():
        a, b = np.argwhere(left)[0]
        w = d = 1
        while w < top and b + w < left.shape[1] and left[a, b + w]:
            w += 1
        while d < top and a + d < left.shape[0] and left[a + d, b:b + w].all():
            d += 1
        left[a:a + d, b:b + w] = False
        yield a, a + d, b, b + w


def main():
    from studio_run import Studio
    H = np.load(os.path.join(TMP, "trap_h.npy"), mmap_mode="r")
    rows = pick()
    kept = [r for r in rows if any(w in r[8] for w in KEEP)]
    todo = plan([r for r in rows if r not in kept], H)
    f = os.path.join(OUT, "done.json")
    done = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else dict(parts=[], kits=[])
    if "step" not in done:
        for x0, x1, z0, z1, top in DEEP:
            h = H[x0 - X0:x1 - X0, z0 - Z0:z1 - Z0] / S
            todo.append(dict(low=h < top - .8, h=h, L=top, at=(x0, z0), n=99, ask=dict(r=[(-1670, -1195, 164.2)], c=[-1672, -1210, 129])))
    st, look = Studio(), []
    try:
        for n in range(0, len(todo), 150):
            look += st.run(LOOK % json.dumps([t["ask"] for t in todo[n:n + 150]])).split("\n")
    finally:
        st.close()
    os.makedirs(OUT, exist_ok=True)
    P, n = B.Parts(), len(done["parts"])
    P.zone, P.group = "땅", "틈"
    for t, s in zip(todo, look, strict=True):
        cap, wall = ([v.split(",") for v in s.split("|")] + [[""]])[:2]
        wall = wall if len(wall) == 4 else cap if len(cap) == 4 else ["112", "112", "106", "Slate"]
        cap = cap if len(cap) == 4 else wall
        B.C["tc%d" % n], B.C["tw%d" % n] = tuple(map(int, cap[:3])), tuple(map(int, wall[:3]))
        kc, kw = "tc%d" % n, "tw%d" % n
        big = t["n"] > 300
        for a, b, c, d in rects(t["low"], 34 if big else 18):
            n += 1
            y0 = float(t["h"][a:b, c:d].min())
            y0 = max(-28, t["L"] - 40) if y0 < -4 else y0 - 1.5                             # 바다까지 뚫린 구멍은 위쪽만(땅속 방을 지나지 않게)
            deep = t["L"] - y0
            y1 = t["L"] - .2 - n * 7 % 11 * .03 - (n * 5 % 7 * .36 if big else 0)             # 넓은 데는 판마다 높이를 조금씩 달리(평평한 뚜껑이 안 되게)
            e = .25 + n % 4 * .06
            x0, x1, z0, z1 = t["at"][0] + a - e, t["at"][0] + b + e, t["at"][1] + c - e, t["at"][1] + d + e
            if deep > 4:
                P.box("땅", x0, x1, y1 - 1, y1, z0, z1, kc, cap[3])
                P.box("땅 밑", x0 + .1, x1 - .1, y0, y1 - 1, z0 + .1, z1 - .1, kw, wall[3])
            else:
                P.box("땅", x0, x1, y0, y1, z0, z1, kc, cap[3])
        r, g, v = map(int, cap[:3])
        if t["n"] > 500 and g > v + 14 and g > r - 12:                                       # 넓은 풀밭엔 둘레처럼 풀 무리
            kind = "숲" if g < 96 and r < 80 else "풀" if g > r + 8 else "마른 풀"
            for a in range(8, t["low"].shape[0] - 8, 27):
                for c in range(8, t["low"].shape[1] - 8, 27):
                    for name, p, q, yaw, s in SEED[kind][(a + c * 3) // 27 % 4]:
                        i, k = int(a + p), int(c + q)
                        if 2 < i < t["low"].shape[0] - 2 and 2 < k < t["low"].shape[1] - 2 and t["low"][i - 2:i + 3, k - 2:k + 3].all():
                            x, z = t["at"][0] + i, t["at"][1] + k
                            y = max((w[6][1] + w[5][1] / 2 for w in P.rows if w[1] == "땅" and abs(w[6][0] - x) < w[5][0] / 2 and abs(w[6][2] - z) < w[5][2] / 2), default=None)
                            if y is not None:
                                P.kit(name, x, round(y - .05, 3), z, yaw, s)
                                P.kits[-1] += [False, "틈 풀"]
    if "step" not in done:
        P.group = "주머니"
        for x0, x1, z0, z1, y0, y1, c, m in POCKET:
            P.box("바위", x0, x1, y0, y1, z0, z1, c, m)
        P.group = "오르는 바위"
        for i, (x0, x1, z0, z1, top) in enumerate(ROCK):
            y0 = float(H[int(x0) - X0:int(x1) - X0, int(z0) - Z0:int(z1) - Z0].min()) / S - 2
            P.box("바위", x0, x1, y0, top - 1.1, z0, z1, ((105, 105, 101), (109, 108, 104), (101, 101, 98))[i % 3], "Slate")
            P.box("바위 윗판", x0 - .3, x1 + .3, top - 1.1, top, z0 - .3, z1 + .3, ((120, 127, 99), (109, 108, 104))[i % 3 == 1], "Grass" if i % 3 != 1 else "Slate")
    rows_, kits = done["parts"] + P.rows, done["kits"] + P.kits
    b = np.array([[w[6][0] - w[5][0] / 2, w[6][0] + w[5][0] / 2, w[6][2] - w[5][2] / 2, w[6][2] + w[5][2] / 2, w[6][1] + w[5][1] / 2] for w in rows_])
    for n, w in enumerate(rows_):                                                             # 윗면이 같은 높이로 겹치면 반짝인다: 조금 낮춘다
        near = (b[:, 0] < b[n, 1] - .2) & (b[:, 1] > b[n, 0] + .2) & (b[:, 2] < b[n, 3] - .2) & (b[:, 3] > b[n, 2] + .2)
        near[n] = False
        while (abs(b[near, 4] - b[n, 4]) < .025).any():
            b[n, 4] -= .03
            w[5][1], w[6][1] = round(w[5][1] - .03, 3), round(w[6][1] - .015, 3)
    print("메운 틈 %d · 부품 %d · 풀 %d · 남겨 둔 것 %d" % (len(todo), len(P.rows), len(P.kits), len(kept)))
    for r in kept:
        print("  남김", r[:5], r[8])
    for name in ("carve", "parts", "kits", "spots", "views", "models", "doors"):
        json.dump(rows_ if name == "parts" else kits if name == "kits" else [], open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(dict(parts=rows_, kits=kits, step=1), open(f, "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
