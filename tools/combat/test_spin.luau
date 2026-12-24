--[[
	test_spin.luau — 팔다리·칼이 **제멋대로 돌았다 돌아오는** 튐을 잰다. (2026-12-24 사용자: "다리가 자꾸 지 혼자 움직였다가 원래대로 돌아와 … 검이 한바퀴 돌면서")
	튐 = 두 자세 사이를 실제로 지나간 각도가 곧은 길(두 자세의 각 차이 + 섞이는 두 모션이 그동안 스스로 움직인 만큼)보다 긴 것.
	  1) 키 사이(MotionMath.Sample)  2) 대기 한 바퀴의 이음매  3) 대기 → 동작 → 대기, 동작 도중 갈아타기(CombatAnimator 를 1/60초로)
	돌리는 법: lune run tools/combat/test_spin.luau [직업]   (튐이 있으면 1 로 끝난다)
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
	if cache[path] == nil then
		local env = setmetatable({ game = GAME, script = node(path:gsub("%.luau$", "")), task = { spawn = function(f) f() end }, require = function(n)
			return load(n.path .. ".luau")
		end }, { __index = getfenv() })
		cache[path] = luau.load(luau.compile(fs.readFile(path)), { debugName = path, environment = env })()
	end
	return cache[path]
end
local MM = load("src/shared/Combat/MotionMath.luau")
local Animator = load("src/client/Combat/CombatAnimator.luau")

local PARTS = { "RArm", "LArm", "RLeg", "LLeg", "Torso", "Head", "Root", "W", "O" }
local function quats(pose)
	local p, out = MM.Resolve(pose), {}
	for _, n in PARTS do
		local q = p[n .. "Q"] or (p[n] and MM.ToQ(n, p[n]))
		if q then
			out[n] = { q[#q - 3], q[#q - 2], q[#q - 1], q[#q] }
		end
	end
	return out
end
local function angle(a, b)
	if not a or not b then
		return 0
	end
	local d, la, lb = 0, 0, 0
	for i = 1, 4 do
		d += a[i] * b[i]
		la += a[i] * a[i]
		lb += b[i] * b[i]
	end
	return math.deg(2 * math.acos(math.min(1, math.abs(d) / math.sqrt(la * lb))))
end

local LIMIT = 25
local CUT = 90 -- 갈아타기는 0.02~0.08초라 두세 프레임이다: 반 바퀴 가까이 도는 것만 짚는다
-- 사람 몸이 아닌 것(각도 채널을 제 방식으로 읽는다)은 안 본다
local SKIP = { Callisto = true, Debug = true, Slime = true, FacelessFrog = true, VineWolf = true, Freshroom = true, Oldroom = true, Test = true, Common = true }
local found, keyed = {}, {}
local function note(kind, name, part, t, extra)
	local key = kind .. " " .. name .. " " .. part
	if kind == "키사이" and extra > LIMIT then
		keyed[key] = math.max(keyed[key] or 0, extra) -- 손으로 적은 한 바퀴(회전 베기·칼 돌리기)일 수 있어 알리기만 한다
		return
	end
	if extra > (if kind == "갈아탐" then CUT else LIMIT) and extra > (found[key] and found[key][1] or 0) then
		found[key] = { extra, string.format("%-46s t=%.3f  헛돈 각 %.0f°", key, t, extra) }
	end
end
local function at(p, slot)
	local v = p[slot .. "At"]
	return if v then math.round(v[1]) else 0
end

-- 자세를 내는 함수 f 를 t0~t1 로 밟으며 지나간 각도
local function path(f, t0, t1, n)
	local sum, last = {}, quats(f(t0))
	for i = 1, n do
		local q = quats(f(t0 + (t1 - t0) * i / n))
		for _, p in PARTS do
			sum[p] = (sum[p] or 0) + angle(last[p], q[p])
		end
		last = q
	end
	return sum
end

local function keysOf(name, m)
	local c = MM.Compile(m)
	for i = 2, #c.Keys do
		local a, b = c.Keys[i - 1], c.Keys[i]
		if b.t - a.t > 0.002 then
			local got = path(function(t) return MM.Sample(c, t) end, a.t + 1e-5, b.t - 1e-5, 8)
			local qa, qb = quats(a.pose), quats(b.pose)
			for _, p in PARTS do
				if at(a.pose, p) == at(b.pose, p) then
					note("키사이", name, p, a.t, (got[p] or 0) - angle(qa[p], qb[p]))
				end
			end
		end
	end
	if name:sub(-5) == ".Idle" then -- 들림(버둥대는 발길질)은 이음매 앞뒤로 정말 크게 움직인다
		local got = path(function(t) return MM.Sample(c, t) end, c.Duration - 0.1, c.Duration + 0.1, 24)
		local qa, qb = quats(MM.Sample(c, c.Duration - 0.1)), quats(MM.Sample(c, c.Duration + 0.1))
		for _, p in PARTS do
			note("이음매", name, p, c.Duration, (got[p] or 0) - angle(qa[p], qb[p]))
		end
	end
end

local DT = 1 / 60
local function blends(name, idle, m, nextIdle, cutTo)
	local seen
	local a = Animator.new({ Sheath = name:find("AzureBlade") ~= nil, Apply = function(_, p) seen = p end })
	a:SetBase(idle)
	a:Update(0.3)
	a:Update(0.9)
	local c, own = MM.Compile(m), {}
	-- 섞는 동안: 지난 길 − (처음·끝 각 차이 + 가려는 모션이 스스로 움직인 길)
	local function window(kind, w, target)
		local first, last, sum = quats(seen), quats(seen), {}
		local firstAt = { W = at(seen, "W"), O = at(seen, "O") }
		local n = math.max(1, math.ceil(w / DT))
		for _ = 1, n do
			a:Update(DT)
			local q = quats(seen)
			for _, p in PARTS do
				sum[p] = (sum[p] or 0) + angle(last[p], q[p])
			end
			last = q
		end
		for _, p in PARTS do
			if firstAt[p] == nil or firstAt[p] == at(seen, p) then
				note(kind, name, p, w, sum[p] - angle(first[p], last[p]) - (target[p] or 0))
			end
		end
	end
	a:Play(m)
	local function sample(t) return MM.Sample(c, math.min(t, c.Duration)) end
	window("들어감", c.BlendIn, path(sample, 0, c.BlendIn, 12))
	if cutTo then
		local n = MM.Compile(cutTo[2])
		name ..= ">" .. cutTo[1]
		a:Update(cutTo[3])
		a:Play(cutTo[2])
		window("갈아탐", math.max(n.BlendIn, 0.05), path(function(t) return MM.Sample(n, t) end, 0, math.max(n.BlendIn, 0.05), 12))
		return
	end
	if nextIdle then
		a:SetBase(nextIdle)
	end
	a:Update(math.max(0, c.Duration - c.BlendIn - DT))
	if c.Hold then
		a:Release()
	end
	local after = MM.Compile(nextIdle or idle)
	window("돌아옴", c.BlendOut + 0.3, path(function(t) return MM.Sample(after, t) end, 0, c.BlendOut + 0.3, 12))
end

local only = process.args[1]
for _, file in fs.readDir("src/shared/Combat/Motions") do
	local class = file:match("^(%w+)%.luau$")
	if not class or SKIP[class] or (only and class ~= only) then
		continue
	end
	local root = load("src/shared/Combat/Motions/" .. file)
	local sets = {}
	if type(root) ~= "table" then
		continue
	end
	if root.Idle then
		sets[""] = root
	end
	for k, v in root do
		if type(v) == "table" and v.Idle and v.Idle.Keys then
			sets["." .. k] = v
		end
	end
	for k, set in sets do
		if not (set.Idle and set.Idle.Keys) then
			continue
		end
		local list = {}
		for n, m in set do
			if type(m) == "table" and m.Keys then
				list[n] = m
			end
		end
		for n, m in set.Skills or {} do
			if type(m) == "table" and m.Keys then
				list["Skills." .. n] = m
			end
		end
		for n, m in list do
			local name = class .. k .. "." .. n
			keysOf(name, m)
			if n ~= "Idle" and not m.Loop then
				-- 스왑·난무는 끝나면 다른 상태의 대기로 간다(칼 매단 곳이 바뀐다)
				local swaps = n:find("Carnage") ~= nil
				if not swaps then
					blends(name, set.Idle, m)
				end
				for k2, other in sets do
					if swaps and other ~= set then
						blends(name .. "→" .. k2, set.Idle, m, other.Idle)
					end
				end
				for _, to in { "Hit", "Dodge" } do
					if set[to] and set[to].Keys and n ~= to then
						for _, f in { 0.3, 0.6, 0.85 } do
							blends(name, set.Idle, m, nil, { to, set[to], f * (MM.Compile(m).Duration) })
						end
					end
				end
			end
		end
	end
end
local rows = {}
for _, r in found do
	table.insert(rows, r)
end
table.sort(rows, function(x, y) return x[1] > y[1] end)
for i = 1, math.min(#rows, 40) do
	print(rows[i][2])
end
for k, v in keyed do
	print(string.format("  (알림) %s 헛돈 각 %.0f°", k, v))
end
print("튐 " .. #rows)
process.exit(if #rows > 0 then 1 else 0)
