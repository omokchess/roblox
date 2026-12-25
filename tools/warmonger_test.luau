--[[
	warmonger_test.luau — 전쟁광(Id Berserker) 질서·폭동·규율·혼돈·난무와 2판 예열 길(회사/전쟁광_사양.md).
	lune run tools/warmonger_test.luau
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
local function noCrit(): number
	return 0.99
end
local function party(cells: { { number } }?): (any, any)
	local enemies = {}
	for index in cells or { { 1, 1 } } do
		enemies[index] = "Slime"
	end
	local state = GridBattle.NewParty(1, { { ClassId = "Berserker", X = 3, Y = 1, Cards = {}, Name = "전쟁광", Health = 5000, Power = 0, Stamina = 999 } },
		{ Name = "전쟁광 시험", Enemies = enemies, Cells = cells or { { 1, 1 } }, HealthScale = 1000, PowerScale = 0 })
	return state, GridBattle.Ally(state)
end
local function st(unit: any, id: string): number
	return BattleStatus.Stack(unit.Status, id)
end
local function ids(state: any): string
	local out = {}
	for _, skill in GridBattle.SkillList(state) do
		table.insert(out, skill.Id)
	end
	return table.concat(out, ",")
end
local function cast(state: any, skillId: string, keepCooldowns: boolean?)
	local me = GridBattle.Ally(state)
	if not keepCooldowns then
		me.Cooldowns = {}
	end
	local ok, why = GridBattle.SetUnitSkill(state, me.Id, skillId)
	check(ok, skillId .. " 을 고른다: " .. tostring(why) .. " (" .. ids(state) .. ")")
	GridBattle.BeginTurn(state)
	GridBattle.ResolveUnitSkill(state, me.Id, noCrit)
	GridBattle.EndTurn(state)
end

-- 시작 = 질서, 질서 셋 + 스왑, 질서 보정
do
	local state, me = party()
	check(st(me, R.ORDER) == 1 and st(me, R.RIOT) == 0, "전투 시작은 질서")
	check(string.find(ids(state), "^Tajo,Reves,Estocada,CarnageSwap,") ~= nil, "질서 스킬 + 스왑: " .. ids(state))
	check(math.abs(BattleStatus.Total(me.Status, "DamageDealt") - 0.2) < 1e-6, "질서 가하는 +20%")
	check(math.abs(BattleStatus.Total(me.Status, "DamageTaken") + 0.1) < 1e-6, "질서 받는 −10%")
end

-- 질서 연계: 탈류 +1 → 헤베스 +2(연계 +5%) → 에스토카다 +2(연계 지움·+40%·빈틈 2)
do
	local state, me = party()
	local foe = GridBattle.AliveEnemies(state)[1]
	cast(state, "Tajo")
	check(st(me, R.DISCIPLINE) == 1, "탈류 규율 +1")
	cast(state, "Reves")
	check(st(me, R.DISCIPLINE) == 3, "탈류 뒤 헤베스 규율 +2, 실제 " .. st(me, R.DISCIPLINE))
	local chain = 0
	for _, m in me.Status.Modifiers do
		if m.Source == "연계" then
			chain += m.Value
		end
	end
	check(math.abs(chain - 0.05) < 1e-6, "연계 +5%")
	cast(state, "Reves")
	check(st(me, R.DISCIPLINE) == 4, "헤베스 뒤 헤베스는 연계가 아니다(+1)")
	cast(state, "Estocada")
	check(st(me, R.DISCIPLINE) == 6, "에스토카다 규율 +2")
	check(st(foe, R.OPENING) == 2, "연계를 지운 에스토카다는 빈틈 2, 실제 " .. st(foe, R.OPENING))
	for _, m in me.Status.Modifiers do
		check(m.Source ~= "연계", "에스토카다가 연계를 지운다")
	end
end

-- 스왑 → 폭동(여세: 규율 5당 혼돈 +1), 분노 +1, 폭동 셋·보정, 난무 쿨 공유
do
	local state, me = party()
	me.Status.Stacks[R.DISCIPLINE] = 5
	cast(state, "CarnageSwap")
	check(st(me, R.RIOT) == 1 and st(me, R.ORDER) == 0, "스왑이 폭동으로")
	check(st(me, R.RAGE) == 1, "스왑 분노 +1, 실제 " .. st(me, R.RAGE))
	check(st(me, R.CHAOS) == 1 and st(me, R.DISCIPLINE) == 6, "여세: 규율 5 이상 → 규율·혼돈 +1, 실제 " .. st(me, R.DISCIPLINE) .. "/" .. st(me, R.CHAOS))
	check(string.find(ids(state), "^Slam,Upswing,Kaibyaku,CarnageSwap,") ~= nil, "폭동 스킬: " .. ids(state))
	check((me.Cooldowns.Carnage or 0) > 0 and me.Cooldowns.Carnage == me.Cooldowns.CarnageSwap, "난무 진짜·약식 쿨 공유")
	local dealt = BattleStatus.Total(me.Status, "DamageDealt")
	check(math.abs(dealt - (0.4 + 0.03 * 1 + 0.05 * 1)) < 1e-6, "폭동 +40%·혼돈 1 +3%·분노 1 +5%, 실제 " .. dealt)
	check(math.abs(BattleStatus.Total(me.Status, "DamageTaken") - 0.32) < 1e-6, "폭동 받는 +30%·혼돈 +2%")
end

-- 폭동: 빈틈 거두기(전장의 법도), 내려찍기 되풀이, 체력 3 → 분노, 올려치기 출혈, 넘친 혼돈 → 분노
do
	local state, me = party()
	local foe = GridBattle.AliveEnemies(state)[1]
	BattleSkillEffects.WarSwap(me.Status)
	BattleSkillEffects.SetOpening(foe.Status, 2)
	local hp = me.Health
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 2 and st(foe, R.OPENING) == 1, "내려찍기 +1, 빈틈 거둬 +1")
	check(me.Health == hp - 3 and st(me, R.RAGE) == 1, "내려찍기 체력 3, 다혈질 분노 +1")
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 5 and st(foe, R.OPENING) == 0, "내려찍기 되풀이 +2, 빈틈 +1, 실제 " .. st(me, R.CHAOS))
	cast(state, "Upswing")
	check(foe.Status.Bleed >= 1 and st(me, R.CHAOS) == 7, "올려치기 출혈 2·혼돈 +2, 출혈 " .. foe.Status.Bleed .. " 혼돈 " .. st(me, R.CHAOS))
	me.Status.Stacks[R.CHAOS] = 9
	local rage = st(me, R.RAGE)
	cast(state, "Upswing")
	check(st(me, R.CHAOS) == 10 and st(me, R.RAGE) == rage + 1, "혼돈 10 넘친 1 → 분노")
	-- 다시 질서로: 출혈 있는 적에게 질서 스킬 → 규율 +1(법도), 여세 혼돈 10 → 규율 +2
	-- 스왑도 공격: 폭동 상태에서 친 적에 빈틈이 없으니 법도는 안 걸린다
	cast(state, "CarnageSwap")
	check(st(me, R.ORDER) == 1 and st(me, R.DISCIPLINE) == 1, "여세 혼돈 10 → 규율 +1, 실제 " .. st(me, R.DISCIPLINE))
	cast(state, "Tajo")
	check(st(me, R.DISCIPLINE) == 3, "출혈 적을 질서에서 공격 +1·탈류 +1, 실제 " .. st(me, R.DISCIPLINE))
	me.Status.Stacks[R.DISCIPLINE] = 4
	foe.Status.Bleed = 3
	cast(state, "CarnageSwap")
	check(st(me, R.RIOT) == 1 and st(me, R.DISCIPLINE) == 6 and st(me, R.CHAOS) == 10, "출혈 적을 질서에서 친 스왑: 법도 +1 → 규율 5 → 여세 규율·혼돈 +1, 실제 " .. st(me, R.DISCIPLINE) .. "/" .. st(me, R.CHAOS))
end

-- 광기: 체력 50% 이하에서 폭동 스킬 혼돈 +1 · 천지개벽 분노 절반·체력 10%(안 죽음)
do
	local state, me = party()
	BattleSkillEffects.WarSwap(me.Status)
	me.Health = math.floor(me.MaxHealth * 0.4)
	me.Status.Stacks[R.RAGE] = 5
	cast(state, "Kaibyaku")
	check(st(me, R.RAGE) <= 5 - 3 + 1, "천지개벽 분노 3(올림) 소모")
	check(st(me, R.CHAOS) == 4, "천지개벽 +3·광기 +1, 실제 " .. st(me, R.CHAOS))
	me.Health = 5
	cast(state, "Kaibyaku")
	check(me.Alive and me.Health >= 1, "천지개벽 체력 소모로는 죽지 않는다")
end

-- 난무: 규율·혼돈 10 → 전체 50, 분노 전부 +10%/1, 비우고 상태 변경
do
	local state, me = party({ { 1, 1 }, { 2, 3 } })
	me.Status.Stacks[R.DISCIPLINE] = 10
	me.Status.Stacks[R.CHAOS] = 10
	me.Status.Stacks[R.RAGE] = 4
	check(string.find(ids(state), "Carnage,") ~= nil and string.find(ids(state), "CarnageSwap") == nil, "둘 다 10 이면 난무")
	local foes = GridBattle.AliveEnemies(state)
	local before = { foes[1].Health, foes[2].Health }
	cast(state, "Carnage")
	check(before[1] > foes[1].Health and before[2] > foes[2].Health, "적 진영 전체")
	check(st(me, R.DISCIPLINE) == 0 and st(me, R.CHAOS) == 0 and st(me, R.RAGE) <= 1, "규율·혼돈·분노를 비운다")
	check(st(me, R.RIOT) == 1, "난무 뒤 상태 변경")
end

-- 격분: 질서 스킬 치명타 → 규율 +1(턴당 1번)
do
	local state, me = party()
	me.Cooldowns = {}
	check(GridBattle.SetUnitSkill(state, me.Id, "Tajo"), "탈류")
	GridBattle.BeginTurn(state)
	GridBattle.ResolveUnitSkill(state, me.Id, function()
		return 0
	end)
	check(st(me, R.DISCIPLINE) == 2, "치명타 탈류 +1·격분 +1, 실제 " .. st(me, R.DISCIPLINE))
end

-- 카드로 이어 넣은 다음 스킬을 미리 안다(이어 쓰는 연출의 박자 — BattleService._linkSeconds)
do
	local state = GridBattle.NewParty(1, { { ClassId = "Berserker", X = 3, Y = 1, Cards = {}, Name = "전쟁광", Health = 5000, Power = 0, Stamina = 999 } },
		{ Name = "이어 쓰기", Enemies = { "Slime" }, Cells = { { 1, 1 } }, HealthScale = 1000, PowerScale = 0 }, { Draw = true })
	local id = GridBattle.Ally(state).Id
	state.Actions = {}
	for slot = 1, 3 do
		table.insert(state.Actions, { Kind = "Use", Unit = id, Slot = slot, Grade = "Bronze", Key = slot })
	end
	check(GridBattle.BeginTurn(state), "카드 턴 시작")
	local seen = {}
	while true do
		local who, skill = GridBattle.NextSkill(state)
		if not who then
			break
		end
		table.insert(seen, skill)
		GridBattle.ResolveUnitSkill(state, who, noCrit)
		check(state.Events[#state.Events].SkillId == skill, "예고한 스킬이 그대로 나간다: " .. tostring(skill))
	end
	check(table.concat(seen, ",") == "Tajo,Reves,Estocada", "차례: " .. table.concat(seen, ","))
end

print("PASS warmonger_test")
