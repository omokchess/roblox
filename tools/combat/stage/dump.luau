--[[ dump.luau <나올 json> <모션 길 …> — 모션을 1/30초마다 풀어 stage 가 읽는 채널로(사용자 모션과 나란히 보고 재려고). 예: Authored/Duelist Florist ]]
local fs, luau, serde, args = require("@lune/fs"), require("@lune/luau"), require("@lune/serde"), require("@lune/process").args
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
local out = {}
for i = 2, #args do
	local src, o = load("src/shared/Combat/Motions/" .. args[i] .. ".luau"), {}
	local function add(t, pre)
		for k, v in t do
			if type(v) == "table" and v.Keys then
				local c, rows = MM.Compile(v), {}
				for f = 0, math.floor(c.Duration * 30) do
					local p, r = MM.Resolve(MM.Sample(c, f / 30)), {}
					for _, n in { "Root", "Torso", "Head", "RArm", "LArm", "RLeg", "LLeg", "W", "O" } do
						r[n] = p[n .. "Q"] or (p[n] and MM.ToQ(n, p[n]))
					end
					rows[f + 1] = r
				end
				o[pre .. k] = rows
			elseif k == "Skills" then
				add(v, "Skills.")
			end
		end
	end
	add(src, "")
	out[args[i]] = o
	if src.Riot then -- 전쟁광 혼돈(버스터) 묶음도 따로 잰다(2026-12-26, 그동안 빠져 있었다)
		o = {}
		add(src.Riot, "")
		out[args[i] .. "Riot"] = o
	end
end
fs.writeFile(args[1], serde.encode("json", out, false))
