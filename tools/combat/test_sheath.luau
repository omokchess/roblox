--[[
	test_sheath.luau — 꽂혀 있어야 할 칼이 검집 밖으로 튀는지 잰다. (2026-12-23 사용자: "검이 검집 밖으로 빤짝하고 튀어나가는 경우가 있어")
	게임 재생기(CombatAnimator)를 그대로 돌려 대기 → 동작 → 대기, 버릇, 동작 도중 다른 동작으로 갈아탐을 1/60초마다 본다.
	튐 = 섞는 두 자세(또는 앞뒤 키)가 모두 칼을 꽂고 있는데 그 사이 칼이 검집 축에서 벗어난 것.
	돌리는 법: lune run tools/combat/test_sheath.luau   (튐이 있으면 1 로 끝난다)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local cache = {}
local function node(p)
	return setmetatable({ path = p }, { __index = function(_, k)
		return node(if k == "Parent" then p:match("^(.*)/[^/]+$") else p .. "/" .. k)
	end })
end
local load
local GAME = { GetService = function(_, n)
	return if n == "ReplicatedStorage" then { Shared = node("src/shared") } else {}
end }
function load(path)
	if cache[path] then
		return cache[path]
	end
	local env = setmetatable({ game = GAME, script = node(path:gsub("%.luau$", "")), task = { spawn = function(f) f() end }, require = function(n)
		return load(n.path .. ".luau")
	end }, { __index = getfenv() })
	cache[path] = luau.load(luau.compile(fs.readFile(path)), { debugName = path, environment = env })()
	return cache[path]
end
local MM = load("src/shared/Combat/MotionMath.luau")
local Animator = load("src/client/Combat/CombatAnimator.luau")
local M = load("src/shared/Combat/Motions/AzureBlade.luau")

local off = MM.SheathOff
local bad, worst = {}, {}
local function note(name, t, o)
	if o > (worst[name] or 0) then
		worst[name] = o
		bad[name] = string.format("%-34s t=%.3f  어긋남 %.2f", name, t, o)
	end
end
local LIMIT = 0.12

local list = {}
for k, v in M do
	if type(v) == "table" and v.Keys and k ~= "Idle" then
		list[k] = v
	end
end
for k, v in M.Skills do
	list["Skills." .. k] = v
end
for i, v in M.Fidgets or {} do
	list["Fidget" .. i] = v
end
local names = {}
for k in list do
	table.insert(names, k)
end
table.sort(names)

-- 1) 키 사이: 앞뒤 키가 모두 꽂혔는데 사이가 벗어남
for name, m in table.clone(list) do
	local c = MM.Compile(m)
	for i = 2, #c.Keys do
		local a, b = c.Keys[i - 1], c.Keys[i]
		if off(a.pose) < LIMIT and off(b.pose) < LIMIT then
			for s = 1, 9 do
				local t = a.t + (b.t - a.t) * s / 10
				note("키사이 " .. name, t, off(MM.Sample(c, t)))
			end
		end
	end
end
-- 대기 한 바퀴
for i = 0, 400 do
	note("대기", i / 400 * M.Idle.Duration, off(MM.Sample(MM.Compile(M.Idle), i / 400 * M.Idle.Duration)))
end

-- 2) 섞기
local seen
local function new(start)
	local a = Animator.new({ Sheath = true, Apply = function(_, p) seen = p end })
	a:SetBase(M.Idle)
	a:Update(0.3)
	a:Update(start)
	return a
end
local DT = 1 / 60
for _, name in names do
	local m = MM.Compile(list[name])
	for s = 0, 3 do
		local a = new(s * 1.07)
		if name:sub(1, 6) == "Fidget" then
			a:Fidget(list[name])
		else
			a:Play(list[name])
		end
		local t = 0
		while t < m.Duration + m.BlendOut + 0.1 do
			a:Update(DT)
			t += DT
			local inn, out = t < m.BlendIn, t > m.Duration
			local ref = if inn then m.Keys[1].pose elseif out then m.Keys[#m.Keys].pose else nil
			if ref and off(ref) < LIMIT then
				note((if inn then "들어감 " else "나옴 ") .. name, t, off(seen))
			end
			if m.Hold and t > m.Duration + 0.2 then
				a:Release()
			end
		end
	end
	-- 3) 도중에 갈아탐(맞음·방어·회피)
	for _, to in { "Hit", "Guard", "Dodge", "Held" } do
		if list[to] == nil or name:sub(1, 6) == "Fidget" then
			continue
		end
		local n = MM.Compile(list[to])
		local cut = 0
		while cut < m.Duration do
			cut += 0.13
			local a = new(0)
			a:Play(list[name])
			local t = 0
			while t < cut do
				a:Update(DT)
				t += DT
			end
			if off(seen) >= LIMIT or off(n.Keys[1].pose) >= LIMIT then
				continue
			end
			a:Play(list[to])
			t = 0
			while t < n.BlendIn do
				a:Update(DT)
				t += DT
				note("갈아탐 " .. name .. "→" .. to, cut + t, off(seen))
			end
		end
	end
end
local n = 0
local keys = {}
for k in bad do
	table.insert(keys, k)
end
table.sort(keys, function(x, y) return worst[x] > worst[y] end)
for _, k in keys do
	if worst[k] >= LIMIT then
		n += 1
		if n <= 40 then
			print(bad[k])
		end
	end
end
print(`튐 {n} / 본 것 {#keys}`)
if n > 0 then
	process.exit(1)
end
