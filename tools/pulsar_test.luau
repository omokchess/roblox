--[[
	pulsar_test.luau — 펄서 리메이크(2026-12-20 사용자 원안)가 글대로 도는지.  lune run tools/pulsar_test.luau
]]
local loadShared = require("./lune_env")
local BattleSkillEffects = loadShared("BattleSkillEffects")
local BattleStatus = loadShared("BattleStatus")
local ClassResources = loadShared("ClassResources")
local GridBattle = loadShared("GridBattle")
loadShared("AbilityCards/init").Register()
local R = ClassResources

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end
local function near(a: number, b: number): boolean
	return math.abs(a - b) <= math.max(2, b * 0.02)
end
local function noCrit(): number
	return 0.99
end

local function member(classId: string, x: number, y: number, cards: { any }?): any
	return { ClassId = classId, X = x, Y = y, Cards = cards or {}, Name = classId, Health = 5000, Power = 0, Stamina = 999 }
end
local function party(members: { any }, cells: { { number } }?): any
	local enemies = {}
	for index in cells or { { 1, 1 } } do
		enemies[index] = "Slime"
	end
	return GridBattle.NewParty(1, members, { Name = "펄서 시험", Enemies = enemies, Cells = cells or { { 1, 1 } }, HealthScale = 1000, PowerScale = 1 })
end
local function stacks(unit: any, id: string): number
	return BattleStatus.Stack(unit.Status, id)
end
local function fieldTurns(unit: any): number
	for _, modifier in unit.Status.Modifiers do
		if modifier.Source == "자기장" then
			return modifier.Turns
		end
	end
	return 0
end
local function cast(state: any, skillId: string)
	local me = GridBattle.Ally(state)
	me.Cooldowns = {}
	check(GridBattle.SetUnitSkill(state, me.Id, skillId), skillId .. " 을 고른다")
	GridBattle.BeginTurn(state)
	GridBattle.ResolveUnitSkill(state, me.Id, noCrit)
end

-- 수렴: 공명 수만큼, 발마다 10·15·25 · 1·3·5칸. 셋을 쓰면 첫 발이 감극 2
do
	-- 적: 첫 칸, 셋째 칸, 다섯째 칸
	local function converge(resonance: number): { number }
		local state = party({ member("Pulsar", 3, 1) }, { { 1, 1 }, { 3, 1 }, { 5, 1 } })
		local me = GridBattle.Ally(state)
		me.Status.Stacks[R.RESONATE] = resonance
		me.Status.Modifiers = {} -- 별들의 등대 버프를 빼고 센다
		local foes = GridBattle.AliveEnemies(state)
		table.sort(foes, function(a, b)
			return a.Id < b.Id
		end)
		local before = {}
		for index, foe in foes do
			before[index] = foe.Health
		end
		cast(state, "Converge")
		check(stacks(me, R.RESONATE) == 0, "공명을 모두 쓴다")
		check(stacks(foes[1], R.DEPOLAR) == (if resonance >= 3 then 2 else 0), "공명 3 을 쓴 첫 발만 감극 2, 공명 " .. resonance)
		local event = state.Events[#state.Events]
		check(event.SkillId == "Converge" and #event.Hits == 1 and #event.Hits[1][1].Parts == math.max(1, resonance), "연출: 한 묶음에 발마다 피해")
		for index, foe in foes do
			before[index] -= foe.Health
		end
		return before
	end
	local base = converge(0)
	check(base[1] > 0 and base[2] == 0 and base[3] == 0, "공명이 없으면 첫 칸에 한 발")
	local unit = base[1] / 10
	local one, two, three = converge(1), converge(2), converge(3)
	check(near(one[1], unit * 10 * 1.15) and one[2] == 0, "공명 1: 10 × 1.15")
	check(near(two[1], unit * 25 * 1.3) and near(two[2], unit * 15 * 1.3) and two[3] == 0, "공명 2: 둘째 발은 3칸까지")
	-- 첫 발이 건 감극 2(+30%)를 둘째·셋째 발이 받는다
	check(near(three[1], unit * (10 + 40 * 1.3) * 1.45), "공명 3: 첫 칸 " .. three[1])
	check(near(three[2], unit * 40 * 1.45) and near(three[3], unit * 25 * 1.45), "공명 3: 셋째 발은 5칸까지")
end

-- 자기권 · 섬광 · 자전 · 별들의 등대
do
	local state = party({ member("Pulsar", 3, 1) }, { { 1, 1 }, { 4, 3 } })
	local me = GridBattle.Ally(state)
	check(math.abs(BattleStatus.Total(me.Status, "DamageDealt") - 0.2) < 1e-6, "별들의 등대 +20%")
	local taunt = me.Taunt
	cast(state, "Magnetosphere")
	check(me.Taunt == taunt + 5, "자기권: 도발 5")
	check(stacks(me, R.RESONATE) == 0 and fieldTurns(me) == 3, "공명 없이 쓴 자기권은 자기장만")
	check(math.abs(BattleStatus.Total(me.Status, "DamageTaken") + 0.25) < 1e-6, "자기장: 받는 피해 −25%")

	state = party({ member("Pulsar", 3, 1) }, { { 1, 1 }, { 4, 3 } })
	me = GridBattle.Ally(state)
	cast(state, "Flare")
	check(stacks(me, R.RESONATE) == 1 and me.Status.Burn == 1, "섬광: 공명 1 · 자신 화상 1")
	for _, foe in GridBattle.AliveEnemies(state) do
		check(foe.Status.Burn == 3 and BattleStatus.Total(foe.Status, "Accuracy") == -0.3, "섬광: 적 전체 화상 3 · 명중률 −30%")
	end
	check(fieldTurns(me) == 3 and math.abs(BattleStatus.Total(me.Status, "DamageDealt") - 0.35) < 1e-6, "자전: 자기장 없이 공명을 얻으면 자기장 · +15%")
	local terms = BattleStatus.DealtTerms(me.Status)
	check(BattleStatus.Box(terms) > 1.2 * 1.15 * 1.19, "공명 1당 가하는 피해 +20%")
	me.Stamina = 0
	GridBattle.EndTurn(state)
	check(me.Stamina == 10, "자전: 스테미나 회복 8 → 10, 실제 " .. me.Stamina)
	cast(state, "Magnetosphere")
	check(stacks(me, R.RESONATE) == 2, "공명을 들고 쓴 자기권은 공명 +1")
	for _ = 1, 4 do
		GridBattle.EndTurn(state)
	end
	check(stacks(me, R.RESONATE) == 2 and fieldTurns(me) == 0 and stacks(me, R.FIELD) == 0, "공명은 안 줄고 자기장은 3턴 뒤 끝난다")

	-- 2턴 안에 동료가 잡아도 공명 1
	state = party({ member("Pulsar", 3, 2), member("Berserker", 3, 1) }, { { 1, 1 }, { 4, 3 } })
	me = GridBattle.Ally(state)
	for _, foe in GridBattle.AliveEnemies(state) do
		foe.Health = 1
	end
	GridBattle.BeginTurn(state)
	for id, unit in table.clone(state.Units) do
		if unit.ClassId == "Berserker" then
			check(GridBattle.ResolveUnitSkill(state, id, noCrit), "광전사가 먼저 행동")
		end
	end
	check(stacks(me, R.RESONATE) == 1, "별들의 등대: 동료가 잡으면 공명 1")
end

-- 자기장 반격: 감극 1 → (이미 있으면) 감극 2 · 공명 1, 공명은 안 쓴다. 정지 궤도면 펄서가 대신 쏜다
do
	local state = party({ member("Pulsar", 3, 1) }, { { 1, 1 } })
	local me, foe = GridBattle.Ally(state), GridBattle.AliveEnemies(state)[1]
	GridBattle.ResolveDodge(state, foe.Id, "Fail")
	check(foe.Health == foe.MaxHealth and stacks(foe, R.DEPOLAR) == 0, "자기장이 없으면 반격도 없다")
	BattleSkillEffects.ApplyField(me.Status, 3)
	me.Status.Stacks[R.RESONATE] = 1
	GridBattle.ResolveDodge(state, foe.Id, "Success")
	check(foe.Health == foe.MaxHealth, "피하면 반격하지 않는다")
	GridBattle.ResolveDodge(state, foe.Id, "Fail")
	local first = foe.MaxHealth - foe.Health
	check(first > 0 and stacks(foe, R.DEPOLAR) == 1 and stacks(me, R.RESONATE) == 1, "첫 반격: 감극 1, 공명 그대로")
	check(state.Events[#state.Events].Kind == "Skill" and state.Events[#state.Events - 1].Kind == "EnemyAttack", "연출: 적 공격 다음에 수렴")
	check(next(me.Cooldowns) == nil and not state.Acted, "반격은 재사용 대기·행동을 쓰지 않는다")
	GridBattle.ResolveDodge(state, foe.Id, "Fail")
	check(stacks(foe, R.DEPOLAR) == 3 and stacks(me, R.RESONATE) == 2, "감극이 있는 적이 또 치면 감극 2 · 공명 1")
	check(foe.MaxHealth - foe.Health - first > first, "감극·공명만큼 세진다")

	state = party({ member("Pulsar", 3, 1), member("Quasar", 2, 1) }, { { 1, 1 } })
	foe = GridBattle.AliveEnemies(state)[1]
	for id, unit in state.Units do
		if unit.ClassId == "Quasar" then
			BattleSkillEffects.ApplyField(unit.Status, 3)
			GridBattle.ResolveDodgeFor(state, foe.Id, id, "Fail")
			local event = state.Events[#state.Events]
			check(event.SkillId == "Converge" and state.Units[event.Actor].ClassId == "Pulsar", "다른 아군의 자기장은 펄서가 대신 반격")
		end
	end
end

-- 수렴 강화: 공명 3 이 아니어도 가끔 감극 2
do
	local seed = 7
	local hits = 0
	for _ = 1, 30 do
		local state = party({ member("Pulsar", 3, 1, { { CardId = "Pulsar_C_FixedAim", Level = 6 } }) })
		check(GridBattle.SetUnitSkill(state, "player", "Converge"), "수렴을 고른다")
		GridBattle.BeginTurn(state)
		GridBattle.ResolveUnitSkill(state, "player", function()
			seed = (seed * 48271) % 2147483647
			return seed / 2147483647
		end)
		hits += if stacks(GridBattle.AliveEnemies(state)[1], R.DEPOLAR) == 2 then 1 else 0
	end
	check(hits >= 5 and hits <= 25, "수렴 강화 40%, 30번 중 " .. hits)
end

print("PASS pulsar_test")
