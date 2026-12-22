--[[
	warmonger_cards_test.luau — 전쟁광(Id Berserker) 카드 34장(2026-12-22 새로 짬, 회사/전쟁광_카드_설계.md)이 실제로 켜지는지.
	필수 넷 전부 + 새 질의 키(WarChainCap·KaibyakuRageSpend·RageCap·RageGain·FuryGain)·조건이 있는 카드.
	lune run tools/warmonger_cards_test.luau
]]
local loadShared = require("./lune_env")
local BattleSkillEffects = loadShared("BattleSkillEffects")
local BattleStatus = loadShared("BattleStatus")
local CardEffects = loadShared("CardEffects/init")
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
local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-6
end
local function party(cards: { [string]: number }?, cells: { { number } }?, extra: { any }?): (any, any)
	local list = {}
	for id, level in cards or {} do
		table.insert(list, { CardId = id, Level = level })
	end
	local enemies = {}
	for index in cells or { { 1, 1 } } do
		enemies[index] = "Slime"
	end
	local members = { { ClassId = "Berserker", X = 3, Y = 1, Cards = list, Name = "전쟁광", Health = 5000, Power = 0, Stamina = 999 } }
	for _, member in extra or {} do
		table.insert(members, member)
	end
	local state = GridBattle.NewParty(1, members, { Name = "전쟁광 카드 시험", Enemies = enemies, Cells = cells or { { 1, 1 } }, HealthScale = 1000, PowerScale = 0 })
	return state, GridBattle.Ally(state)
end
local function st(unit: any, id: string): number
	return BattleStatus.Stack(unit.Status, id)
end
local function set(unit: any, id: string, n: number)
	unit.Status.Stacks[id] = n
end
local function cast(state: any, skillId: string)
	local me = GridBattle.Ally(state)
	me.Cooldowns = {}
	local ok, why = GridBattle.SetUnitSkill(state, me.Id, skillId)
	check(ok, skillId .. " 을 고른다: " .. tostring(why))
	GridBattle.BeginTurn(state)
	GridBattle.ResolveUnitSkill(state, me.Id, noCrit)
	GridBattle.EndTurn(state)
end
local function chain(me: any): number
	local total = 0
	for _, m in me.Status.Modifiers do
		if m.Source == "연계" then
			total += m.Value
		end
	end
	return total
end
local function cardMod(me: any, cardId: string, kind: string): number
	local total = 0
	for _, m in me.Status.Modifiers do
		if m.Source == "카드:" .. cardId and m.Kind == kind then
			total += m.Value
		end
	end
	return total
end
local function foe(state: any, index: number?): any
	return GridBattle.AliveEnemies(state)[index or 1]
end
-- 폭동으로(스택만 — 훅 없이)
local function riot(me: any)
	BattleSkillEffects.WarSwap(me.Status)
end

--=== 필수 ===--

-- 데스트레사: 헤베스 뒤 탈류도 연계(규율 +1·연계 +5%), 연계 최대치 0.3 → 0.45(`WarChainCap`), 에스토카다가 지운 연계 10%당 규율 +1, 폭동 −20%
do
	local state, me = party({ Berserker_E_Vampire = 1 })
	cast(state, "Tajo")
	cast(state, "Reves")
	cast(state, "Tajo")
	check(near(chain(me), 0.10), "데스트레사: 헤베스 뒤 탈류가 연계를 +5%, 실제 " .. chain(me))
	check(st(me, R.DISCIPLINE) == 5, "데스트레사: 탈류 연계 규율 +1(1+2+2), 실제 " .. st(me, R.DISCIPLINE))
	for _ = 1, 4 do
		cast(state, "Reves")
		cast(state, "Tajo")
	end
	check(near(chain(me), 0.45), "데스트레사: 연계 최대치 45%(`WarChainCap`), 실제 " .. chain(me))
	set(me, R.DISCIPLINE, 0)
	cast(state, "Estocada")
	check(near(chain(me), 0), "에스토카다가 연계를 지운다")
	check(st(me, R.DISCIPLINE) == 6, "데스트레사: 연계 45% → 규율 +4(+ 에스토카다 2), 실제 " .. st(me, R.DISCIPLINE))
	cast(state, "CarnageSwap")
	check(st(me, R.RIOT) == 1 and near(cardMod(me, "Berserker_E_Vampire", "DamageDealt"), -0.2), "데스트레사: 폭동 중 가하는 −20%")
	-- 카드 없으면 헤베스 뒤 탈류는 연계가 아니고 최대치는 30%
	local plainState, plain = party()
	for _ = 1, 6 do
		cast(plainState, "Tajo")
		cast(plainState, "Reves")
	end
	check(near(chain(plain), 0.3), "카드 없으면 연계 최대 30%, 실제 " .. chain(plain))
end

-- 피의 대가: 폭동 스킬마다 최대 체력 4%, 폭동 중 체력 감소 → 혼돈 +1(턴당 2번), 받는 회복 −50%
do
	local state, me = party({ Berserker_E_BloodPrice = 1 })
	check(near(cardMod(me, "Berserker_E_BloodPrice", "HealTaken"), -0.5), "피의 대가: 받는 회복 −50%")
	riot(me)
	cast(state, "Slam")
	check(me.Health == 5000 - 200 - 3, "피의 대가: 내려찍기 체력 3 + 최대 체력 4%, 실제 " .. me.Health)
	check(st(me, R.CHAOS) == 3, "피의 대가: 체력 두 번 감소 → 혼돈 +2(+ 내려찍기 1), 실제 " .. st(me, R.CHAOS))
	set(me, R.CHAOS, 0)
	cast(state, "Kaibyaku")
	check(st(me, R.CHAOS) == 5, "피의 대가: 턴당 2번까지(천지개벽 3 + 2), 실제 " .. st(me, R.CHAOS))
	-- 질서 스킬은 값을 안 치른다
	local orderState, order = party({ Berserker_E_BloodPrice = 1 })
	cast(orderState, "Tajo")
	check(order.Health == 5000, "피의 대가: 질서 스킬은 체력을 안 쓴다")
end

-- 두 자루의 검: 에스토카다 → 폭동, 천지개벽 → 질서. 상태 기본 가하는 +20%·+40% → +10%·+20%
do
	local state, me = party({ Berserker_E_Brink = 1 })
	check(near(BattleStatus.Total(me.Status, "DamageDealt"), 0.1), "두 자루의 검: 질서 가하는 +10%, 실제 " .. BattleStatus.Total(me.Status, "DamageDealt"))
	cast(state, "Estocada")
	check(st(me, R.RIOT) == 1 and st(me, R.ORDER) == 0, "두 자루의 검: 에스토카다 뒤 폭동")
	check(near(BattleStatus.Total(me.Status, "DamageDealt"), 0.2), "두 자루의 검: 폭동 가하는 +20%, 실제 " .. BattleStatus.Total(me.Status, "DamageDealt"))
	cast(state, "Kaibyaku")
	check(st(me, R.ORDER) == 1 and st(me, R.RIOT) == 0, "두 자루의 검: 천지개벽 뒤 질서")
	-- 다른 스킬은 안 바꾼다
	cast(state, "Tajo")
	check(st(me, R.ORDER) == 1, "두 자루의 검: 탈류는 안 바꾼다")
end

-- 끝없는 전쟁: 분노 최대치 8 → 4(`RageCap`), 진짜 참살 뒤 규율·혼돈 +4
do
	local state, me = party({ Berserker_E_Undying = 1 }, { { 1, 1 }, { 2, 1 } })
	GridBattle.GainResource(state, me, R.RAGE, 99)
	check(st(me, R.RAGE) == 4, "끝없는 전쟁: 분노 최대치 4, 실제 " .. st(me, R.RAGE))
	set(me, R.DISCIPLINE, 10)
	set(me, R.CHAOS, 10)
	cast(state, "Carnage")
	check(st(me, R.RIOT) == 1, "참살 뒤 상태 변경")
	check(st(me, R.DISCIPLINE) == 4 and st(me, R.CHAOS) == 4, "끝없는 전쟁: 참살 뒤 규율·혼돈 4 남김, 실제 " .. st(me, R.DISCIPLINE) .. "/" .. st(me, R.CHAOS))
	-- 2레벨 +5 → 여세(5 이상)가 이어서 +1: 6/6 — 다음 참살까지 길이 짧아진다
	local s2, me2 = party({ Berserker_E_Undying = 2 }, { { 1, 1 }, { 2, 1 } })
	set(me2, R.DISCIPLINE, 10)
	set(me2, R.CHAOS, 10)
	cast(s2, "Carnage")
	check(st(me2, R.DISCIPLINE) == 6 and st(me2, R.CHAOS) == 6, "끝없는 전쟁 Lv2 + 여세: 6/6, 실제 " .. st(me2, R.DISCIPLINE) .. "/" .. st(me2, R.CHAOS))
	-- 끝없는 전쟁 −4 + 피의 맹약 +3 = 7
	local s3, me3 = party({ Berserker_E_Undying = 1, Berserker_C_BloodPact = 1 })
	GridBattle.GainResource(s3, me3, R.RAGE, 99)
	check(st(me3, R.RAGE) == 7, "끝없는 전쟁 + 피의 맹약: 분노 최대치 7, 실제 " .. st(me3, R.RAGE))
end

--=== 희귀 ===--

-- 세 수의 원: 탈류→헤베스→에스토카다면 에스토카다 확정 치명(키트: 치명 → 분노 +2). 순서가 틀리면 없음
do
	local state, me = party({ Berserker_R_Frenzy = 1 })
	cast(state, "Tajo")
	cast(state, "Reves")
	cast(state, "Estocada")
	check(st(me, R.RAGE) == 2, "세 수의 원: 확정 치명 → 분노 +2, 실제 " .. st(me, R.RAGE))
	local s2, me2 = party({ Berserker_R_Frenzy = 1 })
	cast(s2, "Reves")
	cast(s2, "Estocada")
	check(st(me2, R.RAGE) == 0, "세 수의 원: 탈류로 시작 안 하면 없음")
end

-- 여세 몰아: 여세 조건 5 → 4
do
	local state, me = party({ Berserker_R_Wrath = 1 })
	set(me, R.DISCIPLINE, 4)
	cast(state, "CarnageSwap")
	check(st(me, R.DISCIPLINE) == 5 and st(me, R.CHAOS) == 1, "여세 몰아: 규율 4 에서도 여세, 실제 " .. st(me, R.DISCIPLINE) .. "/" .. st(me, R.CHAOS))
	local s2, me2 = party({ Berserker_R_Wrath = 1 })
	set(me2, R.DISCIPLINE, 3)
	cast(s2, "CarnageSwap")
	check(st(me2, R.DISCIPLINE) == 3 and st(me2, R.CHAOS) == 0, "여세 몰아 Lv1: 3 은 아직")
end

-- 피 냄새: 폭동 중 이미 출혈 있는 적 → 혼돈 +1. 이 스킬이 건 출혈은 안 센다
do
	local state, me = party({ Berserker_R_ScentOfBlood = 1 })
	riot(me)
	BattleStatus.AddBleed(foe(state).Status, 3)
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 2, "피 냄새: 출혈 적 내려찍기 혼돈 1+1, 실제 " .. st(me, R.CHAOS))
	local s2, me2 = party({ Berserker_R_ScentOfBlood = 1 })
	riot(me2)
	cast(s2, "Upswing")
	check(st(me2, R.CHAOS) == 2, "피 냄새: 올려치기가 건 출혈은 안 센다, 실제 " .. st(me2, R.CHAOS))
end

-- 광기 어린 눈: 체력 60% 이하(50% 초과)에서 폭동 스킬 → 혼돈 +1
do
	local state, me = party({ Berserker_R_Reckless = 1 })
	riot(me)
	me.Health = 2750
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 2, "광기 어린 눈: 55% 에서 혼돈 +1, 실제 " .. st(me, R.CHAOS))
	local s2, me2 = party({ Berserker_R_Reckless = 1 })
	riot(me2)
	me2.Health = 3250
	cast(s2, "Slam")
	check(st(me2, R.CHAOS) == 1, "광기 어린 눈: 65% 는 아님")
end

-- 물러설 때: 체력 25% 이하로 떨어지면 20% 회복 + 폭동이면 질서로(전투당 1번)
do
	local state, me = party({ Berserker_R_SecondWind = 1 })
	riot(me)
	me.Health = 1252
	cast(state, "Slam")
	check(me.Health == 1249 + 1000, "물러설 때: 최대 체력 20% 회복, 실제 " .. me.Health)
	check(st(me, R.ORDER) == 1 and st(me, R.RIOT) == 0, "물러설 때: 폭동 → 질서")
	riot(me)
	me.Health = 1252
	cast(state, "Slam")
	check(me.Health == 1249 and st(me, R.RIOT) == 1, "물러설 때: 전투당 1번")
end

-- 종막의 메아리: 진짜 참살 처치 1명당 규율·혼돈 +1(최대 2)
do
	local state, me = party({ Berserker_R_Sweep = 1 }, { { 1, 1 }, { 2, 1 }, { 1, 2 } })
	set(me, R.DISCIPLINE, 10)
	set(me, R.CHAOS, 10)
	foe(state, 1).Health = 1
	foe(state, 2).Health = 1
	cast(state, "Carnage")
	check(#GridBattle.AliveEnemies(state) == 1, "참살이 둘을 잡는다")
	check(st(me, R.DISCIPLINE) == 2 and st(me, R.CHAOS) == 2, "종막의 메아리: 처치 2 → 2/2, 실제 " .. st(me, R.DISCIPLINE) .. "/" .. st(me, R.CHAOS))
end

-- 급소: 질서 스킬 치명 → 그 적 빈틈 +1
do
	local state, me = party({ Berserker_R_PainTolerance = 1 })
	BattleStatus.AddModifier(me.Status, "CritChance", 1, 9, "시험")
	cast(state, "Tajo")
	check(st(foe(state), R.OPENING) == 1, "급소: 탈류 치명 → 빈틈 1, 실제 " .. st(foe(state), R.OPENING))
	local s2, _ = party({ Berserker_R_PainTolerance = 1 })
	cast(s2, "Tajo")
	check(st(foe(s2), R.OPENING) == 0, "급소: 치명이 아니면 없음")
end

-- 칼 바꾸는 틈: 약식 참살 — 질서에서 빈틈 +1, 폭동에서 출혈 +2
do
	local state, me = party({ Berserker_R_Momentum = 1 })
	cast(state, "CarnageSwap")
	check(st(foe(state), R.OPENING) == 1, "칼 바꾸는 틈: 질서에서 빈틈 +1")
	cast(state, "CarnageSwap")
	check(foe(state).Status.Bleed >= 1, "칼 바꾸는 틈: 폭동에서 출혈 +2")
	check(st(me, R.CHAOS) == 1 and st(foe(state), R.OPENING) == 0, "법도가 폭동에서 그 빈틈을 거둔다(혼돈 +1)")
end

-- 엇박: 올려치기 뒤 내려찍기도 되풀이(혼돈 +1)
do
	local state, me = party({ Berserker_R_Scars = 1 })
	riot(me)
	cast(state, "Upswing")
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 4, "엇박: 2 + 1 + 1, 실제 " .. st(me, R.CHAOS))
end

-- 넘치는 분노: 규율이나 혼돈 10 이상이면 분노 ×2(`RageGain`)
do
	local state, me = party({ Berserker_R_Roar = 1 })
	GridBattle.GainResource(state, me, R.RAGE, 1)
	check(st(me, R.RAGE) == 1, "넘치는 분노: 10 미만이면 그대로")
	set(me, R.CHAOS, 10)
	GridBattle.GainResource(state, me, R.RAGE, 1)
	check(st(me, R.RAGE) == 3, "넘치는 분노: 혼돈 10 → ×2, 실제 " .. st(me, R.RAGE))
end

--=== 일반 ===--

-- 물어뜯기: 올려치기 출혈 +1
do
	local state, me = party({ Berserker_C_Bite = 1 })
	riot(me)
	cast(state, "Upswing")
	local s2, plain = party()
	riot(plain)
	cast(s2, "Upswing")
	check(foe(state).Status.Bleed == foe(s2).Status.Bleed + 1, "물어뜯기: 출혈 +1")
end

-- 들이받기: 내려찍기가 거둔 빈틈을 확률로 남김(Lv6 55%)
do
	local state, me = party({ Berserker_C_Ram = 6 })
	riot(me)
	local kept = 0
	for _ = 1, 40 do
		BattleSkillEffects.SetOpening(foe(state).Status, 2)
		me.Health = me.MaxHealth
		cast(state, "Slam")
		if st(foe(state), R.OPENING) == 2 then
			kept += 1
		end
	end
	check(kept > 5 and kept < 35, "들이받기: 40번 중 일부만 남김, 실제 " .. kept)
end

-- 앙심: 질서 중 피격 → 규율 +1 / 무감각: 폭동 중 방어 실패 피격 → 혼돈 +1(턴당 1번)
do
	local grudge = GridBattle.New(1, "테스터", 200, 30, "Berserker", 20, 60, { { CardId = "Berserker_C_Grudge", Level = 1 } })
	GridBattle.ResolveDodge(grudge, GridBattle.AliveEnemies(grudge)[1].Id, "Fail")
	check(st(GridBattle.Ally(grudge), R.DISCIPLINE) == 1, "앙심: 질서 중 피격 → 규율 +1")
	local numb = GridBattle.New(1, "테스터", 200, 30, "Berserker", 20, 60, { { CardId = "Berserker_C_Numb", Level = 1 } })
	riot(GridBattle.Ally(numb))
	GridBattle.ResolveDodge(numb, GridBattle.AliveEnemies(numb)[1].Id, "Fail")
	GridBattle.ResolveDodge(numb, GridBattle.AliveEnemies(numb)[1].Id, "Fail")
	check(st(GridBattle.Ally(numb), R.CHAOS) == 1, "무감각: 폭동 중 방어 실패 → 혼돈 +1(턴당 1번), 실제 " .. st(GridBattle.Ally(numb), R.CHAOS))
end

-- 짙은 피: 체력 50% 이하면 다혈질 분노 +1(`FuryGain`)
do
	local state, me = party({ Berserker_C_ThickBlood = 1 })
	riot(me)
	me.Health = 2000
	cast(state, "Slam")
	check(st(me, R.RAGE) == 2, "짙은 피: 다혈질 1 + 1, 실제 " .. st(me, R.RAGE))
end

-- 무아: 체력 40% 이하 질서 스킬 → 규율 +1
do
	local state, me = party({ Berserker_C_Trance = 1 })
	me.Health = 2000
	cast(state, "Tajo")
	check(st(me, R.DISCIPLINE) == 2, "무아: 탈류 1 + 1")
end

-- 휘두르기: 천지개벽 적 3명 이상 → 혼돈 +1
do
	local state, me = party({ Berserker_C_Swing = 1 }, { { 1, 1 }, { 1, 2 }, { 2, 1 }, { 2, 2 } })
	riot(me)
	cast(state, "Kaibyaku")
	check(st(me, R.CHAOS) == 4, "휘두르기: 천지개벽 3 + 1, 실제 " .. st(me, R.CHAOS))
end

-- 끓어오름: 분노가 최대치에 닿으면 규율·혼돈 중 낮은 쪽 +1
do
	local state, me = party({ Berserker_C_Boiling = 1 })
	set(me, R.RAGE, 7)
	set(me, R.DISCIPLINE, 3)
	set(me, R.CHAOS, 5)
	cast(state, "CarnageSwap")
	check(st(me, R.RAGE) == 8 and st(me, R.DISCIPLINE) == 4 and st(me, R.CHAOS) == 5, "끓어오름: 낮은 규율 +1, 실제 " .. st(me, R.DISCIPLINE))
end

-- 포식: 처치 → 지금 상태 증표 +1(턴당 1번)
do
	local state, me = party({ Berserker_C_Devour = 1 }, { { 1, 1 }, { 2, 1 }, { 1, 2 } })
	for _, enemy in GridBattle.AliveEnemies(state) do
		enemy.Health = 1
	end
	foe(state, 3).Health = 99999
	cast(state, "Tajo")
	check(#GridBattle.AliveEnemies(state) < 3, "탈류가 적을 잡는다")
	check(st(me, R.DISCIPLINE) == 2, "포식: 탈류 1 + 1, 실제 " .. st(me, R.DISCIPLINE))
end

-- 손목 베기: 연계 헤베스 → 출혈 +2 → 다음 질서 공격에 법도 규율 +1
do
	local state, me = party({ Berserker_C_Headbutt = 1 })
	cast(state, "Tajo")
	cast(state, "Reves")
	check(foe(state).Status.Bleed >= 1, "손목 베기: 연계 헤베스 출혈")
	cast(state, "Estocada")
	check(st(me, R.DISCIPLINE) == 6, "손목 베기 → 법도: 1 + 2 + 2 + 1, 실제 " .. st(me, R.DISCIPLINE))
end

-- 앙금: 천지개벽이 분노를 안 쓴다(`KaibyakuRageSpend` 0)
do
	local state, me = party({ Berserker_C_RageFuel = 1 })
	riot(me)
	set(me, R.RAGE, 6)
	cast(state, "Kaibyaku")
	local s2, plain = party()
	riot(plain)
	set(plain, R.RAGE, 6)
	cast(s2, "Kaibyaku")
	check(st(me, R.RAGE) == 7, "앙금: 분노 6 그대로 + 다혈질 1, 실제 " .. st(me, R.RAGE))
	check(st(plain, R.RAGE) == 4, "카드 없으면 절반(3) 소모 + 다혈질 1, 실제 " .. st(plain, R.RAGE))
end

-- 칼끝 감각·고집·과잉 살상·굳은살: 훅에 값을 직접 넣어 본다
do
	local _, me = party({ Berserker_C_DeathWish = 1 })
	set(me, R.DISCIPLINE, 10)
	local info = { Skill = { Id = "Tajo", Damage = 20 }, Targets = {}, Crit = 0, CritDamage = 0, Bonus = 0, Mult = 1, Flat = 0 }
	CardEffects.Fire(me.Runtime, "BeforeSkill", info)
	check(near(info.Crit, 0.1), "칼끝 감각: 규율 10 × 1%, 실제 " .. info.Crit)

	local _, stub = party({ Berserker_C_Stubborn = 1 })
	set(stub, R.DISCIPLINE, 10)
	local a = { Skill = { Id = "Reves", Damage = 27 }, Targets = {}, Crit = 0, CritDamage = 0, Bonus = 0, Mult = 1, Flat = 0 }
	CardEffects.Fire(stub.Runtime, "BeforeSkill", a)
	set(stub, R.DISCIPLINE, 9)
	local b = { Skill = { Id = "Reves", Damage = 27 }, Targets = {}, Crit = 0, CritDamage = 0, Bonus = 0, Mult = 1, Flat = 0 }
	CardEffects.Fire(stub.Runtime, "BeforeSkill", b)
	check(near(a.Crit, 0.1) and near(b.Crit, 0), "고집: 규율 10 이상만 +10%")

	local _, over = party({ Berserker_C_Overkill = 1 })
	set(over, R.RAGE, 4)
	local c = { Skill = { Id = "Carnage", Damage = 50 }, Targets = {}, Crit = 0, CritDamage = 0, Bonus = 0, Mult = 1, Flat = 0 }
	CardEffects.Fire(over.Runtime, "BeforeSkill", c)
	check(near(c.Bonus, 0.12), "과잉 살상: 분노 4 × 3%, 실제 " .. c.Bonus)

	local _, callus = party({ Berserker_C_Callus = 1 })
	set(callus, R.RAGE, 5)
	local d = { Mult = 1, Grade = "Fail" }
	CardEffects.Fire(callus.Runtime, "BeforeTaken", d)
	check(near(d.Mult, 1), "굳은살: 질서에서는 없음")
	riot(callus)
	CardEffects.Fire(callus.Runtime, "BeforeTaken", d)
	check(near(d.Mult, 0.95), "굳은살: 폭동 분노 5 × 1%, 실제 " .. d.Mult)
end

-- 고쳐 쥔 칼: 상태 변경 뒤 첫 공격 스킬 → 그 상태 증표 +1(한 번만)
do
	local state, me = party({ Berserker_C_BloodVessel = 1 })
	cast(state, "Tajo")
	set(me, R.DISCIPLINE, 0)
	cast(state, "CarnageSwap")
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 2, "고쳐 쥔 칼: 바꾼 뒤 첫 내려찍기 1 + 1, 실제 " .. st(me, R.CHAOS))
	cast(state, "Slam")
	check(st(me, R.CHAOS) == 4, "고쳐 쥔 칼: 두 번째는 없음(되풀이 2), 실제 " .. st(me, R.CHAOS))
end

-- 잠깐의 준비: 가드 → 규율 +1
do
	local state, me = party({ Berserker_C_NoRetreat = 1 })
	cast(state, "Guard")
	check(st(me, R.DISCIPLINE) == 1, "잠깐의 준비: 가드 → 규율 +1, 실제 " .. st(me, R.DISCIPLINE))
end

-- 자랑: 같은 행에 아군이 있으면 자해 1, 폭동이면 혼돈 +1(턴당 1번)
do
	local mason = { ClassId = "WallMason", X = 4, Y = 1, Cards = {}, Name = "석공", Health = 5000, Power = 0, Stamina = 999 }
	local state, me = party({ Berserker_C_UnstoppingArm = 1 }, nil, { mason })
	riot(me)
	check(GridBattle.SetUnitSkill(state, me.Id, "Slam"), "내려찍기를 고른다")
	GridBattle.BeginTurn(state)
	-- 순서상 먼저 움직이는 유닛이 있으면 그쪽을 먼저 보낸다
	while GridBattle.NextActor(state) do
		local id = GridBattle.NextActor(state) :: string
		GridBattle.ResolveUnitSkill(state, id, noCrit)
		if id == me.Id then
			break
		end
	end
	check(me.Health == 5000 - 3 - 1, "자랑: 자해 1(+ 내려찍기 3), 실제 " .. me.Health)
	check(st(me, R.CHAOS) == 2, "자랑: 폭동 혼돈 +1, 실제 " .. st(me, R.CHAOS))
end

-- 불씨·피의 맹약(사다리·상한)
do
	local state, me = party({ Berserker_C_Ember = 3, Berserker_C_BloodPact = 1 })
	check(st(me, R.RAGE) == 3, "불씨 Lv3: 분노 3")
	check(me.MaxHealth == 4000, "피의 맹약: 최대 체력 −20%")
	GridBattle.GainResource(state, me, R.RAGE, 99)
	check(st(me, R.RAGE) == 11, "피의 맹약: 분노 최대치 11, 실제 " .. st(me, R.RAGE))
end

print("PASS warmonger_cards_test")
