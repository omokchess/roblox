# -*- coding: utf-8 -*-
"""trap_scan.py — 대륙 전체에서 빠지면 못 나오는 틈(뒤주)을 찾는다(2027-01-02 사용자: "맵 곳곳에 뒤주당할 만한 틈이 있는 곳들은 매꾸고").
geo_traps.py 는 지역 배치표만 본다. 여기서는 Studio 에 올라간 진짜 땅(바위 메시·지역 사이 이음매까지)을 1 칸으로 잰다.
zstd 가 든 블렌더 파이썬으로 돌린다:  "C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" tools/trap_scan.py 재기|찾기
  진짜 물(Terrain)은 헤엄치므로 물 낯 2 밑을 바닥으로 친다. 파트로 된 물은 그냥 지나가니 바닥까지 잰다
  재기  %TEMP%/trap_h.npy (6분쯤, `재기 다시` = 메운 둘레만)   찾기  %TEMP%/trap.json   확인  몸 크기로 걸어 보아 정말 갇히는 것만 남김
  메우기  Surface.뒤주 메움 에 옆 땅과 같은 돌·빛깔로(둘레의 가장 낮은 자리 높이까지)   순서: 재기 → 찾기 → 확인 → 메우기 → 재기 다시 → 찾기 → 확인 … 0 까지
땅을 다시 지으면 다시 돌린다."""
import base64
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TMP = os.environ["TEMP"]
X0, Z0, NX, NZ, T = -4000, -5000, 8000, 10000, 400
UP, S, NONE = 6.2, 16, -30000                                                               # 점프(JumpPower 50 · 중력 196 → 6.4) · 높이 1/16 · 바닥 없음
SCAN = """local rp, ES, out = RaycastParams.new(), game:GetService("EncodingService"), {}
rp.RespectCanCollide, rp.IgnoreWater, rp.FilterType = true, false, Enum.RaycastFilterType.Exclude
rp.FilterDescendantsInstances = { workspace.Surface:FindFirstChild("심연") }
local down = Vector3.new(0, -1800, 0)
for _, t in { %s } do
	local b, n = buffer.create(%d), 0
	for x = t[1], t[1] + %d do for z = t[2], t[2] + %d do
		local h = workspace:Raycast(Vector3.new(x + .53, 1500, z + .53), down, rp)
		buffer.writei16(b, n, h and math.round((h.Position.Y - (h.Material == Enum.Material.Water and 2 or 0)) * 16) or -30000) n += 2
	end end
	table.insert(out, buffer.tostring(ES:Base64Encode(ES:CompressBuffer(b, Enum.CompressionAlgorithm.Zstd, 9))))
end
return table.concat(out, "\\n")"""


def scan(st, tiles, t=T):
    """타일마다 (x, z, 높이). 한 번에 돌아오는 글이 100KB 를 넘으면 잘리므로 그때는 나눠 다시 받는다"""
    import zstandard
    s = st.run(SCAN % (", ".join("{ %d, %d }" % v for v in tiles), t * t * 2, t - 1, t - 1)).split("\n")
    if sum(map(len, s)) < 95000 and len(s) == len(tiles):
        for (x, z), v in zip(tiles, s):
            yield x, z, np.frombuffer(zstandard.ZstdDecompressor().decompress(base64.b64decode(v), t * t * 2), "<i2").reshape(t, t)
    elif len(tiles) > 1:
        k = len(tiles) // 2
        yield from scan(st, tiles[:k], t)
        yield from scan(st, tiles[k:], t)
    else:
        (x, z), k = tiles[0], t // 2
        yield from scan(st, [(x, z), (x + k, z), (x, z + k), (x + k, z + k)], k)


def body(h):
    """몸(2 × 1)이 가로로든 세로로든 들어가는 높이"""
    return np.minimum(np.maximum(h, np.roll(h, -1, 0)), np.maximum(h, np.roll(h, -1, 1)))


def flood(h, seed, back):
    """seed 에서 갈 수 있는 칸(back: seed 로 갈 수 있는 칸)"""
    seen, hh, nz = seed.copy(), h.ravel(), h.shape[1]
    ss, up = seen.ravel(), int(UP * S)
    pad = np.pad(seen, 1, constant_values=True)
    f = np.flatnonzero(seen & ~(pad[2:, 1:-1] & pad[:-2, 1:-1] & pad[1:-1, 2:] & pad[1:-1, :-2]))
    while len(f):
        nxt = []
        for d in (1, -1, nz, -nz):
            g = f + d
            ok = (g >= 0) & (g < hh.size)
            g, s = g[ok], f[ok]
            a, b = hh[s].astype(np.int32), hh[g].astype(np.int32)
            g = g[((a - b if back else b - a) <= up) & (b > NONE) & ~ss[g]]
            ss[g] = True
            nxt.append(g)
        f = np.unique(np.concatenate(nxt))
    return seen


def find(h0, wide=24):
    """(틈 묶음들, 몸 높이, 나갈 수 있는 칸). 집 = 폭 wide 네모 안이 고른 땅이 있는 자리. 거기로 못 돌아가는 칸이 틈"""
    from geo_traps import label
    h = body(h0)
    lo, hi = h, h
    n = 1
    while n < wide:                                                                          # 네모 최소·최대를 두 배씩 넓혀 잰다
        k = min(n, wide - n)
        for ax in (0, 1):
            lo, hi = np.minimum(lo, np.roll(lo, -k, ax)), np.maximum(hi, np.roll(hi, -k, ax))
        n += k
    flat = (lo > NONE) & (hi.astype(np.int32) - lo <= UP * S)
    home = flood(h, flat, True)
    return label((h > NONE) & ~home), h, home


# 몸(1.6 네모 · 키 3.6)으로 바닥에서부터 걷고 뛰어 본다. 지붕 밑·아치로 나가는 길도 나간 것으로 친다
WALK = """local HS, out = game:GetService("HttpService"), {}
local function params(water) local p = RaycastParams.new() p.RespectCanCollide, p.IgnoreWater, p.FilterType = true, not water, Enum.RaycastFilterType.Exclude p.FilterDescendantsInstances = { workspace.Surface:FindFirstChild("심연") } return p end
local dry, wet, over = params(false), params(true), OverlapParams.new()
over.RespectCanCollide = true
local BODY, DIRS = Vector3.new(1.6, 3.6, 1.6), { Vector3.xAxis * 1.5, Vector3.xAxis * -1.5, Vector3.zAxis * 1.5, Vector3.zAxis * -1.5 }
local function floor(c)
	local h = workspace:Blockcast(CFrame.new(c), BODY, Vector3.new(0, -400, 0), wet)
	return h and c.Y - h.Distance - 1.8 - (h.Material == Enum.Material.Water and 2 or 0), h
end
local function name(h) local t = h.Instance while t.Parent ~= workspace.Surface and t.Parent ~= workspace do t = t.Parent end return t.Name .. "/" .. h.Instance.Parent.Name .. "/" .. h.Instance.Name end
for _, q in HS:JSONDecode([==[%s]==]) do
	local list, seen, state, where = {}, {}, "안 들어감", ""
	local function add(x, y, z)
		local k = (x / 1.5 // 1) * 1e9 + (z / 1.5 // 1) * 1e4 + y // 2
		if not seen[k] then seen[k] = true table.insert(list, Vector3.new(x, y, z)) end
	end
	for _, s in q.s do
		for dx = -.8, .8, .4 do for dz = -.8, .8, .4 do
			local c = Vector3.new(s[1] + .53 + dx, s[3] + 2.4, s[2] + .53 + dz)
			if #workspace:GetPartBoundsInBox(CFrame.new(c), BODY, over) == 0 then
				local y, h = floor(c)
				if y then add(c.X, y, c.Z) where = name(h) state = "갇힘" break end
			end
		end if state == "갇힘" then break end end
	end
	local i = 1
	while list[i] and i < 20000 do
		local p = list[i]
		i += 1
		if p.X < q.b[1] - 10 or p.X > q.b[2] + 10 or p.Z < q.b[3] - 10 or p.Z > q.b[4] + 10 then state = "나감" break end
		local c = p + Vector3.new(0, 2.05, 0)
		local up = workspace:Blockcast(CFrame.new(c), BODY, Vector3.new(0, 6, 0), dry)
		for _, d in DIRS do
			for _, lift in { 0, 2.3, 6 } do
				if lift > (up and up.Distance or 6) then break end
				local a = c + Vector3.new(0, lift, 0)
				if not workspace:Blockcast(CFrame.new(a), BODY, d, dry) then
					local y = floor(a + d)
					if y then add(p.X + d.X, y, p.Z + d.Z) else state = "나감" end
					break
				end
			end
		end
		if state == "나감" then break end
	end
	table.insert(out, state .. "|" .. i .. "|" .. where)
end
return table.concat(out, "\\n")"""


def check(st, h0, out):
    """틈마다 가장 낮은 자리 몇 곳에서 걸어 본다 → [상태, 걸음 수, 바닥 이름]"""
    ask, res = [], []
    for r in out:
        i, k = np.unravel_index(np.array(r[5]), h0.shape)
        y = np.array([h0[a, b] for a, b in zip(i, k)]) / S
        o = np.argsort(y + (abs(i - np.median(i)) + abs(k - np.median(k))) * .02)[[0, len(y) // 3, len(y) * 2 // 3]]
        ask.append(dict(b=[int(i.min()) + X0, int(i.max()) + X0 + 1, int(k.min()) + Z0, int(k.max()) + Z0 + 1], s=[[int(i[a]) + X0, int(k[a]) + Z0, float(y[a])] for a in o]))
    n = 0
    while n < len(ask):
        m, a = n, 0
        while m < len(ask) and m - n < 120 and a < 30000:                                     # 넓이 합으로 나눠 보낸다
            a += out[m][4] + 60
            m += 1
        res += [v.split("|") for v in st.run(WALK % json.dumps(ask[n:m])).split("\n")]
        n = m
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    f = os.path.join(TMP, "trap_h.npy")
    if "재기" in sys.argv:
        from studio_run import Studio
        st, t, H = Studio(), T, np.full((NX, NZ), NONE, np.int16)
        try:
            tiles = [(x, z) for x in range(X0, X0 + NX, T) for z in range(Z0, Z0 + NZ, T)]
            if "다시" in sys.argv:                                                           # 메운 곳이 든 100 칸만
                H, t = np.load(f), 100
                done = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trap_out", "parts.json"), encoding="utf-8"))
                tiles = sorted({(int((p[6][0] + a * p[5][0] / 2 - X0) // t) * t + X0, int((p[6][2] + b * p[5][2] / 2 - Z0) // t) * t + Z0) for p in done for a in (-1, 1) for b in (-1, 1)})
            for i in range(0, len(tiles), 4 if t == T else 20):
                for x, z, v in scan(st, tiles[i:i + (4 if t == T else 20)], t):
                    H[x - X0:x - X0 + len(v), z - Z0:z - Z0 + len(v)] = v
                if i % 200 == 0:
                    print(i, len(tiles), flush=True)
        finally:
            st.close()
        np.save(f, H)
        print("땅 %.1f%%" % ((H > NONE).mean() * 100))
    if "찾기" in sys.argv:
        out, h, home = find(np.load(f))
        rows = []
        for g in out:
            i, k = np.unravel_index(g, h.shape)
            a, b = np.concatenate([i + 1, i - 1, i, i]) % NX, np.concatenate([k, k, k + 1, k - 1]) % NZ
            rim = (h[a, b][home[a, b]] / S).tolist()
            y = h[i, k] / S
            rows.append([int(X0 + np.median(i)), int(Z0 + np.median(k)), round(float(y.min()), 1), round(min(rim), 1) if rim else None, len(g), g.tolist()])
        json.dump(rows, open(os.path.join(TMP, "trap.json"), "w"))
        print("못 나오는 자리 %d 묶음 · 칸 %d" % (len(rows), sum(r[4] for r in rows)))
        print("넓이별", np.histogram([r[4] for r in rows], [1, 2, 4, 8, 16, 32, 64, 128, 256, 1024, 1e9])[0].tolist(), "(1 2 4 8 16 32 64 128 256 1024)")
    if "확인" in sys.argv:
        from studio_run import Studio
        rows, h0, st = json.load(open(os.path.join(TMP, "trap.json"))), np.load(f, mmap_mode="r"), Studio()
        try:
            res = check(st, h0, rows)
        finally:
            st.close()
        rows = [r[:6] + v for r, v in zip(rows, res, strict=True)]
        json.dump(rows, open(os.path.join(TMP, "trap_ok.json"), "w", encoding="utf-8"), ensure_ascii=False)
        for s in ("갇힘", "나감", "안 들어감"):
            q = [r for r in rows if r[6] == s]
            print(s, len(q), "칸", sum(r[4] for r in q))
