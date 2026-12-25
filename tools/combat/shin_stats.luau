--[[
	shin_stats.luau — 두 다리(보이는 블록 = 정강이)가 같은 쪽으로 기우는지 모션마다 잰다. (2026-12-25)
	사용자: 두 다리를 서로 반대로 돌리면 부자연스럽다 — 같은 방향의 각도를 공유해야 한다.
	돌리는 법: lune run tools/combat/shin_stats.luau [직업 …]   (Authored/Quasar 처럼 폴더까지. 없으면 사용자 모션 다섯 + 내 것 둘)
	한 줄 = 모션 · 두 정강이가 이루는 각 중앙/최대 · 서로 반대로 벌어진(둘 다 6° 넘게, 반대쪽) 시간 %
	  첫 키의 기울기 = 오른다리/왼다리 (앞뒤, 옆) 도: + 는 발이 무릎보다 뒤·오른쪽
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
-- script.Parent.X 를 파일 길로 흉내 낸다(export_motions.luau 와 같은 방식, 짧게)
local function node(p)
	return setmetatable({ path = p }, { __index = function(_, k)
		return node(if k == "Parent" then p:match("^(.*)/[^/]+$") else p .. "/" .. k)
	end })
end
local function load(path)
	local env = setmetatable({ script = node(path:gsub("%.luau$", "")), require = function(n)
		return load(n.path .. ".luau")
	end }, { __index = getfenv() })
	return luau.load(luau.compile(fs.readFile(path)), { debugName = path, environment = env })()
end
local function rot(q, v)
	local x, y, z, w = q[1], q[2], q[3], q[4]
	local a, b, c = 2 * (y * v[3] - z * v[2]), 2 * (z * v[1] - x * v[3]), 2 * (x * v[2] - y * v[1])
	return { v[1] + w * a + y * c - z * b, v[2] + w * b + z * a - x * c, v[3] + w * c + x * b - y * a }
end
local MM = load("src/shared/Combat/MotionMath.luau")
local args = process.args
if #args == 0 then
	args = { "Authored/Duelist", "Authored/Musician", "Authored/Quasar", "Authored/Pulsar", "Authored/WallPilgrim", "AzureBlade", "Berserker" }
end
local function down(p, l) -- 다리 블록이 뻗은 방향(월드)
	local q = p[l .. "Q"] or MM.ToQ(l, p[l] or { 0, 0, 0 })
	local r = if #q == 7 then { q[4], q[5], q[6], q[7] } else q
	local root = p.RootQ or MM.ToQ("Root", p.Root)
	return rot({ root[4], root[5], root[6], root[7] }, rot(r, { 0, -1, 0 }))
end
local function deg(x)
	return math.deg(math.asin(math.clamp(x, -1, 1)))
end
for _, n in args do
	local src, list, all, bad = load("src/shared/Combat/Motions/" .. n .. ".luau"), {}, 0, 0
	local function add(t, pre)
		for k, v in t do
			if type(v) == "table" then
				if v.Keys then
					table.insert(list, { pre .. k, v })
				elseif k == "Skills" or k == "Order" or k == "Riot" then
					add(v, pre .. k .. ".")
				end
			end
		end
	end
	add(src, "")
	table.sort(list, function(a, b)
		return a[1] < b[1]
	end)
	for _, e in list do
		local ok, c = pcall(MM.Compile, e[2])
		if ok then
			local ang, opp, first = {}, 0, ""
			for i = 0, 150 do
				local p = MM.Resolve(MM.Sample(c, c.Duration * i / 150))
				local a, b = down(p, "RLeg"), down(p, "LLeg")
				table.insert(ang, math.deg(math.acos(math.clamp(a[1] * b[1] + a[2] * b[2] + a[3] * b[3], -1, 1))))
				local la, lb = math.sqrt(a[1] ^ 2 + a[3] ^ 2), math.sqrt(b[1] ^ 2 + b[3] ^ 2)
				if la > 0.105 and lb > 0.105 and (a[1] * b[1] + a[3] * b[3]) / la / lb < -0.3 then
					opp += 1
				end
				if i == 0 then
					first = string.format("오 (%d, %d) 왼 (%d, %d)", deg(a[3]), deg(a[1]), deg(b[3]), deg(b[1]))
				end
			end
			table.sort(ang)
			all += 151
			bad += opp
			print(string.format("%-22s %-24s 사이각 %3d/%3d  반대 %3d%%  %s", n, e[1], ang[76], ang[151], opp / 1.51, first))
		end
	end
	print(string.format("== %s 반대로 벌어진 시간 %d%%", n, 100 * bad / math.max(1, all)))
end
