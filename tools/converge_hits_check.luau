--[[
	converge_hits_check.luau — 2026-10-04. 펄서 수렴이 [공명] 수만큼 연타하는지(없으면 한 번).  lune run tools/converge_hits_check.luau
]]
local loadShared = require("./lune_env")
local GridBattle = loadShared("GridBattle")
local ClassResources = loadShared("ClassResources")
loadShared("AbilityCards/init").Register()

local function hits(stacks: number): (number, number)
	local s = GridBattle.New(1, "시험", 5000, 5000, "Pulsar", 20, 999, {}, { Name = "연타 시험", Enemies = { "Slime" }, HealthScale = 1000000, PowerScale = 0.01 })
	s.Debug = { NoCooldown = true }
	GridBattle.Ally(s).Status.Stacks[ClassResources.RESONATE] = stacks
	local index
	for i, e in GridBattle.SkillList(s) do
		if e.Id == "Converge" then
			index = i
		end
	end
	local hp0 = 0
	for _, u in s.Units do
		if u.Side == "Enemy" then hp0 += u.Health end
	end
	assert(GridBattle.ResolveSkill(s, index, "Fail", function() return 0.999 end), "수렴을 못 썼다")
	local hp1 = 0
	for _, u in s.Units do
		if u.Side == "Enemy" then hp1 += u.Health end
	end
	local log = table.concat(s.Log, " ")
	return hp0 - hp1, tonumber(log:match("수렴 (%d)연타")) or 0
end

local d0, n0 = hits(0)
local last = d0
for stacks, want in { 1.3, 3.2, 5.7 } do
	-- 공명 n 개 = n 번 × (1 + 0.3n). 모을수록 반드시 세다(2026-12-20: 공명 1 이 0 과 같고 3 이 2 보다 약하던 버그)
	local d, n = hits(stacks)
	assert(n == stacks, string.format("공명 %d → %d연타", stacks, n))
	assert(d > last and math.abs(d / d0 - want) < 0.1, string.format("공명 %d: 한 방의 %.2f배(기대 %.1f)", stacks, d / d0, want))
	last = d
end
assert(n0 == 1, "공명이 없으면 한 번")
print(string.format("수렴 연타 점검 통과: 공명 0 → %d, 공명 3 → %d", d0, last))
