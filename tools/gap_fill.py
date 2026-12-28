# -*- coding: utf-8 -*-
"""gap_fill.py — 지역 가장자리와 이음 땅 사이에 남은 구멍을 메운다(2026-12-28 사용자: 사진과 함께 "빈 공간 채워줘").
이음 땅은 20 칸으로 지어 지역의 들쭉날쭉한 옛 해안에 좁은 틈이 남는다. Studio 의 진짜 땅을 5 칸으로 재서, 땅에 둘러싸였는데 바닥이 없는 칸을 둘레의 가장 낮은 땅 높이로 덮는다.
  python tools/gap_fill.py [그림]  → tools/gap_out/*.json  그다음 GEO_DATA=tools/gap_out GEO_TOP=틈메움 GEO_DIM=.6 python tools/geo_studio.py push
땅을 다시 지으면 다시. (잴 때 틈메움 자신은 빼고 잰다)"""
import base64
import json
import os
import sys

import numpy as np

import geo_build as B

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "gap_out")
X0, Z0, NX, NZ, C, K = -4000, -5000, 1600, 2000, 5, 4
CODE = """
local P = RaycastParams.new() P.IgnoreWater = true P.FilterType = Enum.RaycastFilterType.Include
local all = { workspace.Schneereich }
for _, c in workspace.Surface:GetChildren() do if c.Name ~= "심연" and c.Name ~= "밑 채움" and c.Name ~= "틈메움" then table.insert(all, c) end end
P.FilterDescendantsInstances = all
local rows, o = buffer.create(%d * %d * 8), 0
for x = %d, %d, 5 do for z = -5000, 4995, 5 do
	local at, y, part, wet = Vector3.new(x + 2.6, 1200, z + 2.6), -999, nil, 0
	for _ = 1, 30 do
		local h = workspace:Raycast(at, Vector3.new(0, -1700, 0), P) if not h then break end
		local i = h.Instance
		if i.Name == "물" or i.Name == "늪물" or i.Name == "강물" then wet = 1 end
		if wet == 0 and i:IsA("Part") and i.Transparency < .5 then y, part = h.Position.Y, i break end
		if wet == 1 then y = h.Position.Y break end
		at = h.Position - Vector3.new(0, .3, 0)
	end
	buffer.writef32(rows, o, y)
	if part then
		local c, r = part.Color, part
		while r.Parent ~= workspace.Surface and r.Parent ~= workspace do r = r.Parent end
		buffer.writeu8(rows, o + 4, c.R * 255) buffer.writeu8(rows, o + 5, c.G * 255) buffer.writeu8(rows, o + 6, c.B * 255)
		buffer.writeu8(rows, o + 7, r.Name == "이음땅" and 1 or 2)
	end
	o += 8
end end
return buffer.tostring(game:GetService("EncodingService"):Base64Encode(rows))
"""
CROSS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def scan():
    from studio_run import Studio
    st, out = Studio(), []
    try:
        for a in range(X0, X0 + NX * C, K * C):
            s = st.run(CODE % (K, NZ, a, a + K * C - C)).strip().strip('"')
            out.append(np.frombuffer(base64.b64decode(s), np.dtype([("y", "<f4"), ("c", "u1", 3), ("o", "u1")])).reshape(K, NZ))
    finally:
        st.close()
    return np.concatenate(out)


def wide(m, k):
    for ax in (0, 1):
        m = np.logical_or.reduce([np.roll(m, i, ax) for i in range(-k, k + 1)])
    return m


def fill(a):
    """메울 칸, 높이, 빛깔"""
    y, land = a["y"].astype(float), a["y"] > -900
    void = ~land
    # 바다: 지도 가장자리에서 폭 45 넘는 물길로만 이어진 빈칸. 그보다 좁은 데는 땅에 둘러싸인 틈으로 본다
    open_ = ~wide(land, 4)
    sea = wide(open_, 6) & void
    gap = void & ~sea
    both = wide(a["o"] == 2, 9) & wide(a["o"] == 1, 9)                                       # 지역과 이음 땅이 다 가까운 틈만(섬 사이 · 대륙 바깥 해안은 그대로)
    gap &= both
    h = np.where(land, y, np.inf)
    low, col = np.full(y.shape, np.inf), np.zeros((*y.shape, 3), int)
    for r in range(1, 10):                                                                   # 가장 가까운 땅들 가운데 가장 낮은 높이
        ring = [(i, j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]
        todo = gap & ~np.isfinite(low)
        if not todo.any():
            break
        for d in ring:
            v = np.roll(h, d, (0, 1))
            q = todo & (v < low)
            low[q] = v[q]
            col[q] = np.roll(a["c"], d, (0, 1))[q]
    gap &= np.isfinite(low)
    low = np.where(gap, np.maximum(low, 3), np.inf)
    for _ in range(6):                                                                       # 이웃 메움과 높이를 맞춘다(낮은 쪽으로)
        m = np.minimum.reduce([np.where(np.isfinite(np.roll(low, d, (0, 1))), np.roll(low, d, (0, 1)), low) for d in CROSS] + [low])
        low = np.where(gap & (np.where(gap, low, 0) - np.where(gap, m, 0) < 12), m, low)
    return gap, low, col


def build(a):
    gap, low, col = fill(a)
    P = B.Parts()
    P.zone, P.group = "땅", "틈"
    step = np.where(gap, np.round(np.where(gap, low, 0) * 2) / 2, 0)
    n = 0
    for i0, i1, j0, j1, v, _ in [(r[0], r[1], r[2], r[3], r[4], r[5]) for r in B.rects(step.T, gap.T.astype(int), gap.T)]:
        n += 1
        x0, x1, z0, z1 = X0 + i0 * C - 4 - n % 3 * .4, X0 + i1 * C + 4 + n % 4 * .3, Z0 + j0 * C - 4 - n % 4 * .35, Z0 + j1 * C + 4 + n % 3 * .3
        top = v - .25 - n * 7 % 13 * .012
        c = col[i0:i1, j0:j1].reshape(-1, 3).mean(0).astype(int)
        green = c[1] > c[0] and c[1] > c[2] + 8
        white = c.min() > 190
        key = "gap%d" % n
        B.C[key] = tuple(int(q) for q in c)
        P.box("땅", x0, x1, top - 1, top, z0, z1, key, "Grass" if green else "Snow" if white else "Slate" if max(c) - min(c) < 22 else "Ground")
        P.box("땅 밑", x0 + .1, x1 - .1, -28, top - 1, z0 + .1, z1 - .1, ((126, 126, 118), (114, 115, 109), (138, 137, 127))[n % 3], "Slate")
    return P, gap


# 맨풀판에 심는 무리: (틀, x, z, 돌림, 배율). 땅 빛깔마다 네 무리를 돌려 쓴다
SEED = {
    "풀": [[("V_Tuft_C", -14, -9, 20, 1.2), ("V_Tuft_A", 3, 6, 140, 1.1), ("V_Tuft_B", 16, -12, 260, 1), ("V_Flower_W", 9, 17, 60, 1)], [("V_Tuft_A", -10, 12, 80, 1.2), ("Bush_B", 12, -3, 30, .9), ("V_Tuft_C", 2, -17, 200, 1.1)],
          [("V_Tuft_B", -17, 2, 310, 1.2), ("V_Tuft_C", -3, -13, 170, 1), ("V_Pampas_A", 13, 11, 45, 1)], [("V_Tuft_C", 6, 14, 100, 1.3), ("V_Tuft_A", -12, -6, 230, 1), ("V_Tuft_B", 18, -5, 10, 1.1), ("V_Tuft_A", 1, -1, 290, .9)]],
    "마른 풀": [[("V_Pampas_A", -12, -8, 20, 1.1), ("V_Tuft_C", 5, 10, 150, 1.1), ("V_Pampas_B", 16, -11, 250, 1)], [("V_Pampas_B", -8, 13, 70, 1.1), ("V_Tuft_B", 11, -4, 200, 1)],
             [("V_Tuft_C", -15, 1, 300, 1.2), ("V_Pampas_A", 8, 12, 100, .9), ("V_Pampas_A", 2, -15, 220, 1.2)], [("V_Pampas_B", 7, 6, 40, 1.2), ("V_Tuft_A", -13, -11, 180, 1)]],
    "숲": [[("V_Fern_A", -13, -8, 20, 1.2), ("V_Fern_B", 6, 9, 150, 1.1), ("V_Tuft_B", 15, -13, 260, 1)], [("Bush_A", -7, 10, 60, .9), ("V_Fern_A", 12, -5, 210, 1.1)],
          [("V_Fern_B", -15, 4, 310, 1.2), ("V_Tuft_B", 3, -14, 90, 1.1), ("V_Fern_A", 14, 12, 180, 1)], [("V_Fern_A", 5, 5, 130, 1.3), ("V_Fern_B", -12, -12, 240, 1)]],
}


def dress(a, gap, P):
    """이음 땅의 맨풀판(틀이 30 안에 없는 데)에 풀 무리"""
    land = json.load(open(os.path.join(HERE, "land_out", "kits.json"), encoding="utf-8"))
    near = {}
    for q in land:
        near.setdefault((int(q[2] // 30), int(q[4] // 30)), []).append((q[2], q[4]))
    y, c, n = a["y"], a["c"].astype(int), 0
    for i in range(6, NX - 6, 9):
        for j in range(6, NZ - 6, 9):
            n += 1
            x, z = X0 + i * C + n % 5 * 3 - 6, Z0 + j * C + n % 7 * 2 - 6
            if a["o"][i, j] != 1 or any(abs(u - x) < 26 and abs(v - z) < 26 for e in (-1, 0, 1) for f in (-1, 0, 1) for u, v in near.get((int(x // 30) + e, int(z // 30) + f), ())):
                continue
            r, g, b = c[i, j]
            if not (g > b + 14 and g > r - 12) or r > 215:
                continue
            kind = "숲" if g < 96 and r < 80 else "풀" if g > r + 8 else "마른 풀"
            for name, p, q, yaw, s in SEED[kind][(i * 3 + j * 5) // 9 % 4]:
                k, m = int((x + p - X0) // C), int((z + q - Z0) // C)
                w = y[k - 1:k + 2, m - 1:m + 2]
                col = c[k - 1:k + 2, m - 1:m + 2]
                if w.max() - w.min() < .5 and w.min() > 3 and (a["o"][k - 1:k + 2, m - 1:m + 2] == 1).all() and (col[..., 1] > col[..., 2] + 14).all() and (col[..., 1] > col[..., 0] - 12).all():
                    P.kit(name, x + p, round(float(w.max()) - .05, 3), z + q, yaw, s)
                    P.kits[-1] += [False, "틈 풀"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    f = os.path.join(HERE, "scan_gap.npy")
    if "그림" not in sys.argv or not os.path.exists(f):
        np.save(f, scan())
    a = np.load(f)
    P, gap = build(a)
    dress(a, gap, P)
    os.makedirs(OUT, exist_ok=True)
    for k in ("carve", "parts", "kits", "spots", "views", "models", "doors"):
        json.dump(P.rows if k == "parts" else P.kits if k == "kits" else [], open(os.path.join(OUT, k + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    if "그림" in sys.argv:
        from PIL import Image
        im = a["c"].copy()
        im[a["y"] < -900] = (40, 70, 110)
        im[gap] = (255, 30, 30)
        Image.fromarray(im.transpose(1, 0, 2)).save(sys.argv[-1])
    print("메운 칸 %d · 부품 %d · 풀 %d" % (gap.sum(), len(P.rows), len(P.kits)))
