# -*- coding: utf-8 -*-
"""under_air.py — 밑이 빈 땅·바위를 대륙 전체에서 찾는다(2026-12-28 사용자: "공중에 뜬 것들 검사도 돌려서 의도한 게 아니면 다 바닥에 내려줘").
canyon_float.py 는 옆에 닿기만 해도 통과시킨다. 여기서는 Studio 에 올라간 진짜 땅에 광선을 쏜다: 낮은 자리에 서서 옆의 높은 것 밑으로 들여다봐 8 안쪽이 비었으면 떠 있는 것.
  python tools/under_air.py [맵 이름 …] [칸=6]   ·   python tools/under_air.py 채움   (잰 뒤: 빈 밑에 바위를 끼운다 → Surface.밑 채움. 남은 것만 더 끼우니 0 에 가까워질 때까지 재고 채우고. 땅을 다시 지으면 이 폴더를 비우고 다시)
       → 무리마다 한 줄(이름 · 자리 · 틈). 결과 전체 = %TEMP%/under_air.json"""
import collections
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_run import Studio  # noqa: E402

BOX = """local o = {}
for _, f in workspace.Surface:GetChildren() do
	local a, b = Vector3.one * 1e9, Vector3.one * -1e9
	for _, p in f:GetDescendants() do
		if p:IsA("BasePart") and p.Position.Y > -200 and p.Size.X < 1500 then a, b = a:Min(p.Position), b:Max(p.Position) end
	end
	if b.X > a.X then table.insert(o, table.concat({ f.Name, a.X // 1, a.Z // 1, b.X // 1, b.Z // 1 }, "|")) end
end
return table.concat(o, "\\n")"""
EYE = """local CS, n = game:GetService("CollectionService"), 0
for _, f in { workspace.Surface, workspace:FindFirstChild("Schneereich") } do
	for _, p in f:GetDescendants() do
		if p:IsA("BasePart") and not p.CanQuery and p.Transparency < .95 then p.CanQuery = true p:AddTag("UnderAirQ") n += 1 end
	end
end
return n"""
UNEYE = """local n = 0
for _, p in game:GetService("CollectionService"):GetTagged("UnderAirQ") do p.CanQuery = false p:RemoveTag("UnderAirQ") n += 1 end
return n"""
SCAN = """local X0, Z0, W, C = %g, %g, %d, %g
local rp = RaycastParams.new()
rp.FilterType = Enum.RaycastFilterType.Exclude
rp.FilterDescendantsInstances = { workspace.Surface:FindFirstChild("심연") }
local n = W // C
local function cast(a, d, wide)
	for _ = 1, 12 do
		local h = wide and workspace:Blockcast(CFrame.new(a), wide, d, rp) or not wide and workspace:Raycast(a, d, rp)
		if not h or h.Instance.Transparency < .95 then return h end
		rp:AddToFilter(h.Instance)
	end
end
local Y, P = {}, {}
for i = -1, n do
	for j = -1, n do
		local h = cast(Vector3.new(X0 + i * C, 1400, Z0 + j * C), Vector3.new(0, -1600, 0))
		if h then Y[i * 4096 + j], P[i * 4096 + j] = h.Position.Y, h.Instance end
	end
end
local out, at = {}, {}
for i = 0, n - 1 do
	for j = 0, n - 1 do
		local k = i * 4096 + j
		local y1 = Y[k]
		if y1 then
			for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
				local q = (i + d[1]) * 4096 + j + d[2]
				local y2, p = Y[q], P[q]
				if y2 and y2 > y1 + 1.2 and not p:IsA("MeshPart") then
					local best = 0
					for _, h in { .4, 1.6, (y2 - y1) / 2, y2 - y1 - 2 } do
						if h > .3 and h < y2 - y1 - .3 then
							local r = cast(Vector3.new(X0 + i * C, y1 + h, Z0 + j * C), Vector3.new(d[1], 0, d[2]) * (C + 5), Vector3.new(d[1] == 0 and 2.6 or .2, .2, d[2] == 0 and 2.6 or .2))          -- 폭 있는 빔: 갓이 조금 내민 것은 넘긴다
							if not r then best = math.max(best, h) end
						end
					end
					if best > 0 then
						if not at[p] then at[p] = { 0, 0, X0 + i * C, y1, Z0 + j * C, y2, d[1], d[2], "" } end
						at[p][1] += 1
						at[p][2] = math.max(at[p][2], best)
						if at[p][1] < 400 then at[p][9] ..= string.format("%%.1f,%%.1f,%%.1f,%%d,%%d;", X0 + i * C, y1, Z0 + j * C, d[1], d[2]) end
					end
				end
			end
		end
	end
end
for p, a in at do
	local top = p
	while top.Parent and top.Parent ~= workspace.Surface and top.Parent ~= workspace do top = top.Parent end
	local m = p:FindFirstAncestorWhichIsA("Model")
	table.insert(out, table.concat({ top.Name, p.Parent.Name, m and m.Name or "", p.Name, a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], p.Position.X, p.Position.Y, p.Position.Z, p.Size.X, p.Size.Y, p.Size.Z, a[9], (math.abs(p.CFrame.UpVector.Y) > .9999 and math.max(math.abs(p.CFrame.RightVector.X), math.abs(p.CFrame.RightVector.Z)) > .9999) and (math.abs(p.CFrame.RightVector.X) > .5 and 1 or 2) or 0 }, "|"))
end
return table.concat(out, "\\n")"""


GROUND = {"땅", "물가", "풀숲", "바위", "바위 턱", "들 무더기", "바깥 띠", "길가 바위", "모래", "벽"}                 # 채우는 것: 땅과 바위만(다리·처마·사슬·물은 일부러 떠 있다)
BUILD = """local HS = game:GetService("HttpService")
local top = workspace.Surface:FindFirstChild("밑 채움") or Instance.new("Folder")
top.Name = "밑 채움" top.Parent = workspace.Surface
local op, n, skip = OverlapParams.new(), 0, {}
for _, r in HS:JSONDecode(%s) do
	local at, size = Vector3.new((r[1] + r[2]) / 2, (r[3] + r[4]) / 2, (r[5] + r[6]) / 2), Vector3.new(r[2] - r[1], r[4] - r[3], r[6] - r[5])
	local bad
	for _, q in workspace:GetPartBoundsInBox(CFrame.new(at), size - Vector3.one * .4, op) do
		local w = q:GetFullName()
		if w:match("R_설원3_[지터]") or w:match("굴") or w:match("통로") or w:match("계단") or w:match("%%.길") or w:match("몸통") or w:match("오름") or w:match("돌길") or w:match("문%%.") then bad = w break end
	end
	if bad then
		table.insert(skip, bad)
	else
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanTouch, p.TopSurface, p.BottomSurface = "밑 채움", true, false, 0, 0
		p.Size, p.CFrame, p.Color, p.Material = size, CFrame.new(at), Color3.fromRGB(r[7], r[8], r[9]), Enum.Material[r[10]]
		p.Parent = top
		n += 1
	end
end
return n .. " 놓음, 굴·길에 걸려 건너뜀 " .. #skip .. " " .. table.concat(skip, " ", 1, math.min(4, #skip))"""


def fill():
    """앞서 잰 결과로 빈 밑에 바위를 끼운다(판 가장자리 안쪽 8). 빛깔은 가장 가까운 층 돌"""
    import numpy as np
    from continent import OFF
    from geo_studio import js
    rows = [r for r in json.load(open(os.path.join(os.environ["TEMP"], "under_air.json"), encoding="utf-8")) if r[1] in GROUND and r[19] != "0" and r[0] != "지열지대"]
    rock = []
    for d, isle in dict(snow="설원", land=None, plain="평원", wood="숲", mine="광산", mire="늪지대", sanc="탑의성역", canyon="사막").items():
        dx, dz = OFF.get(isle, (0, 0))
        rock += [(r[6][0] + dx, r[6][2] + dz, r[4], r[3]) for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), d + "_out", "parts.json"), encoding="utf-8")) if r[1] in ("층 돌", "물가 바위", "바위", "축대")]
    at = np.array([q[:2] for q in rock])
    out = []
    for r in rows:
        px, py, pz, sx, sy, sz = map(float, r[12:18])
        sx, sz = (sx, sz) if r[19] == "1" else (sz, sx)
        lo, hi, b = (px - sx / 2, pz - sz / 2), (px + sx / 2, pz + sz / 2), collections.defaultdict(list)
        for q in r[18].split(";")[:-1]:
            x, y, z, dx, dz = map(float, q.split(","))
            b[(dx, dz)].append((x, y, z))
        for (dx, dz), g in b.items():
            k = 2 if dx else 0
            g.sort(key=lambda v: v[k])
            run = [[g[0]]]
            for v in g[1:]:
                run[-1].append(v) if v[k] - run[-1][-1][k] < 13 else run.append([v])
            for v in run:
                s, e = v[0][k] - 4.2, v[-1][k] + 4.2
                i, j = (0, 1) if dx else (1, 0)
                s, e = max(s, lo[j] + .12), min(e, hi[j] - .12)
                d = dx or dz
                f = (lo[i] if d > 0 else hi[i]) + d * .14
                f2 = min(hi[i] - .1, f + 8) if d > 0 else max(lo[i] + .1, f - 8)
                y0, y1 = min(w[1] for w in v) - 1.5, py - sy / 2 + .05
                if e - s < .5 or abs(f2 - f) < .3 or y1 - y0 < .6:
                    continue
                a = (*sorted((f, f2)), y0, y1, s, e) if dx else (s, e, y0, y1, *sorted((f, f2)))
                n = np.argsort(((at - ((a[0] + a[1]) / 2, (a[4] + a[5]) / 2)) ** 2).sum(1))[len(out) % 3]
                out.append([*(round(c, 2) for c in a), *rock[n][2], rock[n][3]])
    st = Studio()
    try:
        for i in range(0, len(out), 900):
            print(st.run(BUILD % js(out[i:i + 900])))
    finally:
        st.close()


def main():
    names, C = [a for a in sys.argv[1:] if "=" not in a], next((float(a[2:]) for a in sys.argv if a.startswith("칸=")), 6)
    st, rows, W, T = Studio(), [], 900, time.time()
    try:
        print("보이게", st.run(EYE))
        for f, *b in [r.split("|") for r in st.run(BOX).split("\n")]:
            if f == "심연" or names and f not in names:
                continue
            x0, z0, x1, z1 = map(int, map(float, b))
            print("재는 중", f, x1 - x0, z1 - z0, round(time.time() - T), "초")
            for x in range(x0, x1, W):                                                          # 판 이음매(정수 자리)에 광선이 빠지지 않게 어긋나게
                for z in range(z0, z1, W):
                    rows += [r.split("|") for r in st.run(SCAN % (x + .37, z + .43, W, C)).split("\n") if r.count("|") == 19]
    finally:
        print("되돌림", st.run(UNEYE))
        st.close()
    rows = list({tuple(r[:4] + r[12:15]): r for r in rows}.values())
    json.dump(rows, open(os.path.join(os.environ["TEMP"], "under_air.json"), "w", encoding="utf-8"), ensure_ascii=False)
    k = collections.defaultdict(list)
    for r in rows:
        k[(r[0], r[2] if r[2][:1].isascii() and r[2] else r[1], r[3])].append(r)
    print("밑이 빈 것 %d" % len(rows))
    for n, g in sorted(k.items(), key=lambda q: -len(q[1])):
        g.sort(key=lambda r: -int(r[4]) * float(r[5]))
        print("%-9s %-22s %-14s x%-5d" % (*n, len(g)), "  ".join("(%s,%s,%s 틈%s)" % (int(float(r[6])), int(float(r[7])), int(float(r[8])), round(float(r[5]), 1)) for r in g[:3]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    fill() if sys.argv[1:] == ["채움"] else main()
