--[[
	limb_stats.luau — 팔·다리가 어깨·엉덩이에서 떨어진 거리(스터드)와 몸통 기울기(도)를 모션마다 잰다. (2026-12-23)
	사용자가 Eclipse 로 짠 모션(Motions/Authored)의 분포가 코드 모션의 기준이다.
	돌리는 법: lune run tools/combat/limb_stats.luau [직업 이름 …]   (없으면 Authored 전부 + AzureBlade)
	한 줄 = 모션 · 부위마다 채널 이동량 중앙/최대 · 골반(Root) 기울기 중앙/최대 · 눈에 보이는 틈 중앙/최대 · 몸통 실제 기울기 중앙/최대.
	마지막 줄들 = 묶음(대기류·반응·스킬)의 25·50·75·95% 자리
	  채널 = 관절 채널의 이동량(붙은 팔다리도 돌리면 0.5쯤 나온다)
	  틈 = 팔다리 윗면 가운데 ↔ 몸통의 어깨(±1.5, 1)·골반(±0.5, −1) 자리(게임과 같은 FK, CombatRig R6)
	  빈틈 = 팔다리 상자와 몸통 상자 사이의 빈 공간(0 = 닿아 있다)
	  몸기울기 = Root·Torso 를 합친 몸통이 세로에서 기운 각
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
local MM = load("src/shared/Combat/MotionMath.luau")
local LIMBS = { "RArm", "LArm", "RLeg", "LLeg" }
-- 몸통 공간에서 본 팔다리(CombatRig 와 같다: 파트 = 관절점 C0 + 자리 → 돌림 → C1 만큼 되돌림, 다리는 몸통 굽힘을 되돌려 받는다)
local C0 = { RArm = { 1, 0.5, 0 }, LArm = { -1, 0.5, 0 }, RLeg = { 1, -1, 0 }, LLeg = { -1, -1, 0 } }
local C1 = { RArm = { -0.5, 0.5, 0 }, LArm = { 0.5, 0.5, 0 }, RLeg = { 0.5, 1, 0 }, LLeg = { -0.5, 1, 0 } }
local JOINT = { RArm = { 1.5, 1, 0 }, LArm = { -1.5, 1, 0 }, RLeg = { 0.5, -1, 0 }, LLeg = { -0.5, -1, 0 } }
local function rot(q, v)
	local x, y, z, w = q[1], q[2], q[3], q[4]
	local a, b, c = 2 * (y * v[3] - z * v[2]), 2 * (z * v[1] - x * v[3]), 2 * (x * v[2] - y * v[1])
	return { v[1] + w * a + y * c - z * b, v[2] + w * b + z * a - x * c, v[3] + w * c + x * b - y * a }
end
local function inv(q)
	return { -q[1], -q[2], -q[3], q[4] }
end
local function gap(p, l) -- → 틈, 빈틈
	local q = p[l .. "Q"] or MM.ToQ(l, p[l] or { 0, 0, 0 })
	local at, r = { 0, 0, 0 }, q
	if #q == 7 then
		at, r = { q[1], q[2], q[3] }, { q[4], q[5], q[6], q[7] }
	end
	local back = inv(p.TorsoQ or MM.ToQ("Torso", p.Torso or { 0, 0, 0 }))
	local leg = l:sub(2) == "Leg"
	local c0, c1 = C0[l], C1[l]
	local function out(v) -- 팔다리 공간 → 몸통 공간
		local u = rot(r, { v[1] - c1[1], v[2] - c1[2], v[3] - c1[3] })
		u = { u[1] + at[1], u[2] + at[2], u[3] + at[3] }
		u = if leg then rot(back, u) else u
		return { u[1] + c0[1], u[2] + c0[2], u[3] + c0[3] }
	end
	local function into(v)
		local u = { v[1] - c0[1], v[2] - c0[2], v[3] - c0[3] }
		u = if leg then rot(inv(back), u) else u
		u = rot(inv(r), { u[1] - at[1], u[2] - at[2], u[3] - at[3] })
		return { u[1] + c1[1], u[2] + c1[2], u[3] + c1[3] }
	end
	local top, j = out({ 0, 1, 0 }), JOINT[l]
	-- 두 상자 사이 거리: 번갈아 가장 가까운 점을 짚는다
	local a, b = { 0, 0, 0 }, nil
	for _ = 1, 40 do
		b = into(a)
		b = out({ math.clamp(b[1], -0.5, 0.5), math.clamp(b[2], -1, 1), math.clamp(b[3], -0.5, 0.5) })
		a = { math.clamp(b[1], -1, 1), math.clamp(b[2], -1, 1), math.clamp(b[3], -0.5, 0.5) }
	end
	return math.sqrt((top[1] - j[1]) ^ 2 + (top[2] - j[2]) ^ 2 + (top[3] - j[3]) ^ 2), math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
end
local function tilt(p)
	local r = p.RootQ or MM.ToQ("Root", p.Root)
	local up = rot({ r[4], r[5], r[6], r[7] }, rot(p.TorsoQ or MM.ToQ("Torso", p.Torso or { 0, 0, 0 }), { 0, 1, 0 }))
	return math.deg(math.acos(math.clamp(up[2], -1, 1)))
end
local GROUPS = { "대기", "반응", "스킬" }
local WHAT = { "팔 채널", "다리 채널", "골반 기울기", "팔 틈", "다리 틈", "팔 빈틈", "다리 빈틈", "몸기울기" }
local function pct(t, p)
	table.sort(t)
	return t[math.clamp(math.ceil(#t * p), 1, #t)] or 0
end
local function run(name, path, groups)
	local src = load(path)
	local list = {}
	for k, v in src do
		if type(v) == "table" and v.Keys then
			list[k] = v
		end
	end
	for k, v in src.Skills or {} do
		list["Skills." .. k] = v
	end
	local names = {}
	for k in list do
		table.insert(names, k)
	end
	table.sort(names)
	for _, k in names do
		local ok, c = pcall(MM.Compile, list[k])
		if ok then
			local g = if k:find("Skills") then "스킬" elseif k:find("Idle") or k == "Held" then "대기" else "반응"
			local d, lean, see, body = { {}, {}, {}, {} }, {}, { {}, {}, {}, {} }, {}
			for i = 0, 200 do
				local p = MM.Resolve(MM.Sample(c, c.Duration * i / 200))
				for j, l in LIMBS do
					local q = p[l .. "Q"] or p[l]
					local v = if p[l .. "Q"] then math.sqrt(q[1] ^ 2 + q[2] ^ 2 + q[3] ^ 2) else 0
					table.insert(d[j], v)
					if v < 6 then -- 공간의 이해·특이점처럼 화면 밖으로 치워 둔 팔다리는 뺀다
						local part = if j < 3 then "팔" else "다리"
						local far, air = gap(p, l)
						table.insert(see[j], far)
						table.insert(groups[g][part .. " 채널"], v)
						table.insert(groups[g][part .. " 틈"], far)
						table.insert(groups[g][part .. " 빈틈"], air)
					end
				end
				local r = p.RootQ or MM.ToQ("Root", p.Root)
				local up = 1 - 2 * (r[4] ^ 2 + r[6] ^ 2)
				table.insert(lean, math.deg(math.acos(math.clamp(up, -1, 1))))
				table.insert(groups[g]["골반 기울기"], lean[#lean])
				table.insert(body, tilt(p))
				table.insert(groups[g]["몸기울기"], body[#body])
			end
			local o = {}
			for j = 1, 4 do
				table.insert(o, string.format("%.2f/%.2f", pct(d[j], 0.5), pct(d[j], 1)))
			end
			for j = 1, 4 do
				table.insert(o, string.format("%.2f/%.2f", pct(see[j], 0.5), pct(see[j], 1)))
			end
			print(string.format("%-12s %-26s 오팔 %s 왼팔 %s 오다리 %s 왼다리 %s 기울기 %d/%d | 틈 %s %s %s %s 몸기울기 %d/%d", name, k, o[1], o[2], o[3], o[4], pct(lean, 0.5), pct(lean, 1), o[5], o[6], o[7], o[8], pct(body, 0.5), pct(body, 1)))
		else
			print(name, k, "못 읽음", c)
		end
	end
end
local function new()
	local g = {}
	for _, k in GROUPS do
		g[k] = {}
		for _, l in WHAT do
			g[k][l] = {}
		end
	end
	return g
end
local function sum(title, g)
	for _, k in GROUPS do
		for _, l in WHAT do
			local t = g[k][l]
			if #t > 0 then
				print(string.format("== %s %s %s: 25%% %.2f · 50%% %.2f · 75%% %.2f · 95%% %.2f · 최대 %.2f", title, k, l, pct(t, 0.25), pct(t, 0.5), pct(t, 0.75), pct(t, 0.95), pct(t, 1)))
			end
		end
	end
end
local user, code = new(), new()
if #process.args == 0 then
	for _, n in { "Duelist", "Musician", "Quasar", "Pulsar", "WallPilgrim" } do
		run(n, "src/shared/Combat/Motions/Authored/" .. n .. ".luau", user)
	end
	run("AzureBlade", "src/shared/Combat/Motions/AzureBlade.luau", code)
	sum("사용자", user)
	sum("청의 검사", code)
else
	for _, n in process.args do
		run(n, "src/shared/Combat/Motions/" .. n .. ".luau", code)
	end
	sum("코드", code)
end
