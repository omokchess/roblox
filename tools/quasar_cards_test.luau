--[[
	quasar_cards_test.luau — 퀘이사 카드 34장(2026-12-22 새로 짬, 회사/퀘이사_카드_설계.md)이 글대로 도는지.
	lune run tools/quasar_cards_test.luau
	필수 4장 + 새 질의 키(CollapseMassScale·CollapseStaminaCost·SingularityTier/Grow·InfallCooldown·MassCap)나 새 조건을 쓰는 카드를 실제로 돌려 본다.
]]
local loadShared = require("./lune_env")
local BattleSkillEffects = loadShared("BattleSkillEffects")
local BattleStatus = loadShared("BattleStatus")
local CardEffects = loadShared("CardEffects/init")
local ClassResources = loadShared("ClassResources")
local GridBattle = loadShared("GridBattle")
loadShared("AbilityCards/init").Register()
local R = ClassResources

local passed = 0
local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
	passed += 1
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
	return GridBattle.NewParty(1, members, { Name = "퀘이사 카드 시험", Enemies = enemies, Cells = cells or { { 1, 1 } }, HealthScale = 1000, PowerScale = 1 })
end
local function card(id: string, level: number?): { any }
	return { { CardId = "Quasar_" .. id, Level = level or 1 } }
end
local function find(state: any, classId: string): any
	for _, unit in state.Units do
		if unit.Side == "Ally" and unit.ClassId == classId then
			return unit
		end
	end
	error("유닛 없음: " .. classId)
end
-- 퀘이사 혼자(고독한 빛 켜짐) / 다른 행에 펄서(고독한 빛 꺼짐 — 질량 효율 ×1)
local function solo(cards: { any }?, cells: { { number } }?): (any, any)
	local state = party({ member("Quasar", 3, 1, cards) }, cells)
	return state, find(state, "Quasar")
end
local function duo(cards: { any }?, cells: { { number } }?, row: number?): (any, any, any)
	local state = party({ member("Quasar", 3, row or 1, cards), member("Pulsar", 3, if (row or 1) == 3 then 1 else 3) }, cells)
	return state, find(state, "Quasar"), find(state, "Pulsar")
end
local function stacks(unit: any, id: string): number
	return BattleStatus.Stack(unit.Status, id)
end
local function setMass(me: any, mass: number, gravity: number?)
	me.Status.Stacks[R.MASS] = mass
	me.Status.Stacks[R.GRAVITY] = gravity or 0
end
local function lastHit(state: any, skillId: string): (number, number)
	for index = #state.Events, 1, -1 do
		local event = state.Events[index]
		if event.Kind == "Skill" and event.SkillId == skillId then
			local sum, parts = 0, 0
			for _, list in event.Hits do
				for _, hit in list do
					sum += hit.Damage
					parts = math.max(parts, #(hit.Parts or { 1 }))
				end
			end
			return sum, parts
		end
	end
	return 0, 0
end
-- 스킬 하나를 쓴다. 쓴 스테미나를 돌려준다(keep = 재사용 대기를 지우지 않음)
local function cast(state: any, me: any, skillId: string, keep: boolean?): number
	if not keep then
		me.Cooldowns = {}
	end
	check(GridBattle.SetUnitSkill(state, me.Id, skillId), skillId .. " 을 고른다")
	GridBattle.BeginTurn(state)
	local stamina = me.Stamina
	GridBattle.ResolveUnitSkill(state, me.Id, noCrit)
	return stamina - me.Stamina
end
local function hitBy(state: any, foe: any, target: any): number
	local hp = target.Health
	GridBattle.ResolveDodgeFor(state, foe.Id, target.Id, "Fail")
	return hp - target.Health
end
local function foeAt(state: any, x: number, y: number): any
	for _, foe in GridBattle.AliveEnemies(state) do
		local cell = GridBattle.CellOf(state, foe.Id)
		if cell and cell.X == x and cell.Y == y then
			return foe
		end
	end
	error(string.format("(%d,%d)에 적 없음", x, y))
end
local function query(me: any, key: string, base: number): number
	return CardEffects.Query(me.Runtime, key, base)
end

--=== 필수 ===--

-- 사건의 지평선: 차징 중 받는 피해 −30/40% · 받은 피해 × 50/80% 가 발동 붕괴 기본 피해량으로 · 붕괴가 질량을 주지 않음
do
	local function run(cards: { any }?): (number, number, number)
		local state, me = duo(cards)
		local foe = GridBattle.AliveEnemies(state)[1]
		cast(state, me, "Collapse")
		local taken = 0
		for _ = 1, 3 do
			taken += hitBy(state, foe, me)
		end
		GridBattle.EndTurn(state)
		me.Status.Stacks[R.MASS] = 0 -- 반격 낙하·키트와 상관없이 붕괴 질량만 보게
		cast(state, me, "Collapse")
		return taken, (lastHit(state, "Collapse")), stacks(me, R.MASS)
	end
	local takenPlain, dealtPlain, massPlain = run()
	local takenEH, dealtEH, massEH = run(card("E_EventHorizon", 2))
	check(takenPlain > 0 and takenEH <= takenPlain * 0.65, string.format("사건의 지평선 Lv2: 차징 중 받는 피해 −40%% (%d → %d)", takenPlain, takenEH))
	check(dealtEH > dealtPlain, string.format("사건의 지평선: 받은 피해가 붕괴 피해로 (%d → %d)", dealtPlain, dealtEH))
	check(massPlain >= 100 and massEH == 0, string.format("사건의 지평선: 붕괴 질량 0 (%d → %d)", massPlain, massEH))
	-- 상한(2026-12-22 사용자 125/175%): 많이 맞아도 얹는 피해는 그 단계 붕괴 기본 피해의 175% 에서 멈춘다
	local function many(n: number): number
		local state, me = duo(card("E_EventHorizon", 2))
		local foe = GridBattle.AliveEnemies(state)[1]
		cast(state, me, "Collapse")
		for _ = 1, n do
			hitBy(state, foe, me)
			me.Health = me.MaxHealth
		end
		GridBattle.EndTurn(state)
		cast(state, me, "Collapse")
		return lastHit(state, "Collapse")
	end
	local d20, d40 = many(20), many(40)
	check(d20 > dealtEH and d40 <= d20 * 1.05, string.format("사건의 지평선: 얹는 피해 상한 (3타 %d · 20타 %d · 40타 %d)", dealtEH, d20, d40))
end

-- 블랙홀: 턴 시작마다 [끌림] 없는 적에게 1턴 [끌림] · [끌림] 적에게 받는 피해 +20/10%
do
	local state, me = duo(card("E_BlackHole", 1))
	local foe = GridBattle.AliveEnemies(state)[1]
	check(BattleSkillEffects.HasPull(foe.Status), "블랙홀: 전투 첫 턴부터 적에게 [끌림]")
	local hurt = hitBy(state, foe, me)
	GridBattle.EndTurn(state)
	check(BattleSkillEffects.HasPull(foe.Status), "블랙홀: 1턴 [끌림]이 끝나도 다음 턴 시작에 다시")
	local plain, plainMe = duo()
	local plainHurt = hitBy(plain, GridBattle.AliveEnemies(plain)[1], plainMe)
	check(plainHurt > 0 and hurt / plainHurt >= 1.12 and hurt / plainHurt <= 1.3, string.format("블랙홀 Lv1: [끌림] 적에게 받는 피해 +20%% (%d → %d)", plainHurt, hurt))
end

-- 광속 붕괴: 차징 없이 1턴 단계로 바로 발동(스테미나 10) · 질량 100 × 50% · 적중 시 낙하 재사용 대기 −1
do
	local state, me = duo(card("E_LightspeedCollapse", 1))
	me.Cooldowns = { Infall = 3 }
	local used = cast(state, me, "Collapse", true)
	check(lastHit(state, "Collapse") > 0, "광속 붕괴: 첫 사용에 바로 피해")
	check(stacks(me, R.CHARGE) == 0, "광속 붕괴: 차징이 남지 않음")
	check(used == 10, "광속 붕괴: 1턴 단계 스테미나 10, 실제 " .. used)
	check(stacks(me, R.MASS) == 50, "광속 붕괴 Lv1: 사용 후 질량 +50, 실제 " .. stacks(me, R.MASS))
	check(me.Cooldowns.Infall == 2, "광속 붕괴 Lv1: 낙하 재사용 대기 3 → 2, 실제 " .. tostring(me.Cooldowns.Infall))
	-- 조수 간만과 같이 들면 발동 뒤 곧바로 차징 상태
	local both, bothMe = duo({ { CardId = "Quasar_C_TidalSwing", Level = 1 }, { CardId = "Quasar_E_LightspeedCollapse", Level = 2 } })
	cast(both, bothMe, "Collapse")
	check(lastHit(both, "Collapse") > 0 and stacks(bothMe, R.CHARGE) == 1, "광속 붕괴 + 조수 간만: 바로 발동하고 다시 차징 1")
	check(stacks(bothMe, R.MASS) == 70, "광속 붕괴 Lv2: 질량 +70, 실제 " .. stacks(bothMe, R.MASS))
end

-- 거센 빛: 내 행에 다른 아군이 없으면 고독한 빛(70/100%) · 턴 시작 [도발] 0
do
	-- 거센 빛이 건 보정값만 센다(펄서 패시브도 같은 행에 가하는 피해량을 건다)
	local function fierceDealt(unit: any): number
		local total = 0
		for _, modifier in unit.Status.Modifiers do
			if modifier.Source == "카드:Quasar_E_FierceLight" and modifier.Kind == "DamageDealt" then
				total += modifier.Value
			end
		end
		return total
	end
	local state, me = duo(card("E_FierceLight", 2))
	check(GridBattle.Ally(state) == me, "시험 전제: 퀘이사가 묶여 있다")
	check(math.abs(fierceDealt(me) - 0.25) < 1e-6, "거센 빛 Lv2: 내 행에 혼자 → 가하는 피해량 +25%")
	check(math.abs(query(me, "MassGain", 1) - 2) < 1e-6, "거센 빛 Lv2: 질량 효율 ×2, 실제 " .. query(me, "MassGain", 1))
	setMass(me, 1000)
	GridBattle.EndTurn(state)
	check(stacks(me, R.GRAVITY) == 10 and me.Taunt == 0, "거센 빛: 중력 10 이어도 [도발] 0, 실제 " .. tostring(me.Taunt))
	local shared = party({ member("Quasar", 3, 1, card("E_FierceLight", 2)), member("Pulsar", 2, 1) })
	local sharedMe = find(shared, "Quasar")
	check(fierceDealt(sharedMe) == 0, "거센 빛: 같은 행에 아군이 있으면 꺼짐")
	local _, halfMe = duo(card("E_FierceLight", 1))
	check(math.abs(query(halfMe, "MassGain", 1) - 1.7) < 1e-6, "거센 빛 Lv1: 효과 70%")
	check(math.abs(fierceDealt(halfMe) - 0.175) < 1e-6, "거센 빛 Lv1: 가하는 피해량 +17.5%")
end

--=== 희귀 ===--

-- 포획: 차징 중 피격 → 공격자 [끌림] (턴당 1회 반격 낙하가 이미 나간 뒤의 두 번째 적으로 본다)
do
	local function run(cards: { any }?): boolean
		local state, me = duo(cards, { { 1, 1 }, { 4, 3 } })
		cast(state, me, "Collapse")
		hitBy(state, foeAt(state, 1, 1), me) -- 반격 낙하는 이 적에게
		local second = foeAt(state, 4, 3)
		hitBy(state, second, me)
		return BattleSkillEffects.HasPull(second.Status)
	end
	check(not run(), "포획 없으면 두 번째 공격자는 [끌림] 없음")
	check(run(card("R_ChargeGuard")), "포획: 차징 중 공격자에게 [끌림]")
end

-- 대신 짊어지기: 다른 아군이 피해를 받으면 [도발] +1 · 질량 +30 (턴당 3회)
do
	local state, me, pulsar = duo(card("R_ShoulderIt"))
	local foe = GridBattle.AliveEnemies(state)[1]
	for _ = 1, 4 do
		hitBy(state, foe, pulsar)
	end
	check(stacks(me, R.MASS) == 90, "대신 짊어지기 Lv1: 3회 × 질량 30, 실제 " .. stacks(me, R.MASS))
	check(me.Taunt == 3, "대신 짊어지기: [도발] +1 × 3, 실제 " .. tostring(me.Taunt))
end

-- 강착: 턴 시작 시 내 행의 적 하나당 질량 +40
do
	local state, me = duo(card("R_Accretion"), { { 1, 1 }, { 2, 1 }, { 4, 3 } })
	check(stacks(me, R.MASS) == 80, "강착 Lv1: 첫 턴 시작 — 내 행 적 2 → 질량 +80, 실제 " .. stacks(me, R.MASS))
	GridBattle.EndTurn(state)
	check(stacks(me, R.MASS) == 160, "강착: 다음 턴 시작에 또 +80, 실제 " .. stacks(me, R.MASS))
end

-- 제트: 낙하 뒤 내 행에서 맞지 않은 적에게도 피해
do
	local function run(cards: { any }?): number
		local state, me = duo(cards, { { 1, 1 }, { 4, 1 } })
		local far = foeAt(state, 4, 1)
		local hp = far.Health
		cast(state, me, "Infall")
		return hp - far.Health
	end
	check(run() == 0, "시험 전제: 낙하는 (4,1)을 맞히지 않는다")
	check(run(card("R_Jet")) > 0, "제트: 내 행 뒤쪽 적도 맞는다")
end

-- 고밀도: [중력] 5~9 에서도 아득한 빛 추가 물리 피해
do
	local function run(cards: { any }?): number
		local state, me = duo(cards)
		setMass(me, 0, 6)
		local foe = GridBattle.AliveEnemies(state)[1]
		local hp = foe.Health
		cast(state, me, "Singularity")
		return hp - foe.Health
	end
	local plain, dense = run(), run(card("R_HighDensity", 6))
	check(dense > plain, string.format("고밀도 Lv6: 중력 6 추가 피해 (%d → %d)", plain, dense))
end

-- 반발: 반격 낙하가 질량 100 을 태워 낙하 기록에 더함
do
	local state, me = duo(card("R_Recoil"))
	setMass(me, 500)
	cast(state, me, "Collapse")
	hitBy(state, GridBattle.AliveEnemies(state)[1], me)
	local kit = CardEffects.Has(me.Runtime, "Quasar_Kit")
	check(stacks(me, R.MASS) == 400, "반발 Lv1: 반격 낙하가 질량 100 소모, 실제 " .. stacks(me, R.MASS))
	check(kit and kit.Mem.fallMass == 100, "반발: 키트 낙하 기록 +100")
end

-- 과충전: 3턴 차징 붕괴 뒤 다음 특이점 단계 +1 (질량 850 = 2단계 → 3단계 3타)
do
	local function run(cards: { any }?): (number, number?)
		local state, me = duo(cards)
		setMass(me, 350)
		cast(state, me, "Collapse")
		for _ = 1, 3 do
			GridBattle.EndTurn(state)
		end
		cast(state, me, "Collapse")
		GridBattle.EndTurn(state)
		local grow
		for _, entry in GridBattle.Snapshot(state).AllySkills do
			if entry.Id == "Singularity" then
				grow = entry.Grow
			end
		end
		cast(state, me, "Singularity")
		local _, parts = lastHit(state, "Singularity")
		return parts, grow
	end
	local plainParts, plainGrow = run()
	local boostParts, boostGrow = run({ { CardId = "Quasar_R_Overcharge", Level = 1 } })
	check(plainParts == 2 and plainGrow == 1, string.format("시험 전제: 질량 850 특이점 2타 (%d타, Grow %s)", plainParts, tostring(plainGrow)))
	check(boostParts == 3 and boostGrow == 2, string.format("과충전: 3턴 붕괴 뒤 특이점 3단계 + 미리보기 (%d타, Grow %s)", boostParts, tostring(boostGrow)))
end

--=== 일반 ===--

-- 중력 압착: 턴 종료 시 내 행 맨 앞 [끌림] 적에게 (질량 ÷ 20) 고정 피해
do
	local function run(cards: { any }?): number
		local state, me = duo(cards)
		setMass(me, 400)
		local foe = GridBattle.AliveEnemies(state)[1]
		BattleSkillEffects.ApplyPull(foe.Status, 3)
		local hp = foe.Health
		GridBattle.EndTurn(state)
		return hp - foe.Health
	end
	local diff = run(card("C_GravityCrush")) - run()
	check(diff == 20, "중력 압착 Lv1: 질량 400 → 20 고정 피해, 실제 " .. diff)
end

-- 흡수: [끌림] 적에게 피격 시 질량 +40 (턴당 2회), [끌림] 없는 적은 없음
do
	local state, me = duo(card("C_Absorb"))
	local foe = GridBattle.AliveEnemies(state)[1]
	hitBy(state, foe, me)
	check(stacks(me, R.MASS) == 0, "흡수: [끌림] 없는 적에게는 없음")
	BattleSkillEffects.ApplyPull(foe.Status, 3)
	for _ = 1, 3 do
		hitBy(state, foe, me)
	end
	check(stacks(me, R.MASS) == 80, "흡수 Lv1: 2회 × 40, 실제 " .. stacks(me, R.MASS))
end

-- 덩치: 차징 중 턴 시작 [도발] +3 / 고정: 차징 중 턴 시작 질량 +60
do
	local state, me = duo({ { CardId = "Quasar_C_Bulk", Level = 1 }, { CardId = "Quasar_C_Planted", Level = 1 } })
	GridBattle.EndTurn(state)
	check(me.Taunt == 0 and stacks(me, R.MASS) == 0, "덩치·고정: 차징 중이 아니면 없음")
	cast(state, me, "Collapse")
	GridBattle.EndTurn(state)
	check(me.Taunt == 3, "덩치 Lv1: 차징 중 [도발] 3, 실제 " .. tostring(me.Taunt))
	check(stacks(me, R.MASS) == 60, "고정 Lv1: 차징 중 질량 +60, 실제 " .. stacks(me, R.MASS))
end

-- 남겨진 별: 다른 아군이 쓰러지면 질량 +200 (혼자 남아 고독한 빛 ×2)
do
	local state, me, pulsar = duo(card("C_FeedMass"))
	pulsar.Health = 1
	hitBy(state, GridBattle.AliveEnemies(state)[1], pulsar)
	check(not pulsar.Alive, "시험 전제: 펄서가 쓰러진다")
	check(stacks(me, R.MASS) >= 200, "남겨진 별 Lv1: 질량 +200, 실제 " .. stacks(me, R.MASS))
end

-- 광륜: 붕괴로 차징을 시작할 때 보호막 (질량 ÷ 25)
do
	local state, me = duo(card("C_Halo"))
	setMass(me, 500)
	cast(state, me, "Collapse")
	check(me.Status.Shield == 20, "광륜 Lv1: 질량 500 → 보호막 20, 실제 " .. me.Status.Shield)
end

-- 부푼 별: 고독한 빛 중 질량 상한 +200 (혼자 · 거센 빛 행 혼자), 아니면 그대로
do
	local _, lone = solo(card("C_Cooling"))
	check(query(lone, "MassCap", 1000) == 1200, "부푼 별 Lv1: 혼자면 질량 상한 1200")
	local _, paired = duo(card("C_Cooling"))
	check(query(paired, "MassCap", 1000) == 1000, "부푼 별: 아군이 있으면 상한 그대로")
	local _, fierce = duo({ { CardId = "Quasar_C_Cooling", Level = 1 }, { CardId = "Quasar_E_FierceLight", Level = 1 } })
	check(query(fierce, "MassCap", 1000) == 1200, "부푼 별 + 거센 빛: 내 행에 혼자면 상한 1200")
end

-- 충격파: 특이점 2단계 이상일 때 맞은 적 둘레의 맞지 않은 적에게 피해 10
do
	local function run(cards: { any }?): number
		local state, me = duo(cards, { { 2, 2 }, { 3, 2 }, { 4, 2 } }, 2)
		setMass(me, 600)
		local far = foeAt(state, 4, 2)
		local hp = far.Health
		cast(state, me, "Singularity")
		return hp - far.Health
	end
	check(run() == 0, "시험 전제: 특이점 2단계는 (4,2)를 맞히지 않는다")
	check(run(card("C_Shockwave")) == 10, "충격파 Lv1: 둘레 적 피해 10")
end

-- 조수 간만: 3턴 전에 터뜨리면 곧바로 다시 차징, 3턴이면 그대로 끝
do
	local state, me = duo({ { CardId = "Quasar_C_TidalSwing", Level = 1 } })
	cast(state, me, "Collapse")
	GridBattle.EndTurn(state)
	cast(state, me, "Collapse")
	check(lastHit(state, "Collapse") > 0 and stacks(me, R.CHARGE) == 1, "조수 간만: 1턴 발동 뒤 차징 1")
	for _ = 1, 3 do
		GridBattle.EndTurn(state)
	end
	cast(state, me, "Collapse")
	check(stacks(me, R.CHARGE) == 0, "조수 간만: 3턴 발동 뒤에는 다시 차징 안 함")
end

-- 낙하 연습: 낙하 재사용 대기 4 → 3 / 외피: 낙하 때 중력 1당 보호막 2 / 무거운 낙하: 질량 100당 +3% / 정지 질량: 태운 질량 15% 되돌림
do
	local state, me = duo({
		{ CardId = "Quasar_C_FallPractice", Level = 1 },
		{ CardId = "Quasar_C_Hull", Level = 1 },
		{ CardId = "Quasar_C_RestMass", Level = 1 },
	})
	setMass(me, 500, 5)
	cast(state, me, "Infall")
	check(me.Cooldowns.Infall == 3, "낙하 연습 Lv1: 재사용 대기 3, 실제 " .. tostring(me.Cooldowns.Infall))
	check(me.Status.Shield == 10, "외피 Lv1: 중력 5 → 보호막 10, 실제 " .. me.Status.Shield)
	check(stacks(me, R.MASS) == 75 and stacks(me, R.GRAVITY) == 0, "정지 질량 Lv1: 질량 500 태우고 75 되돌림, 실제 " .. stacks(me, R.MASS))
	local function infall(cards: { any }?): number
		local s, m = duo(cards)
		setMass(m, 500)
		cast(s, m, "Infall")
		return (lastHit(s, "Infall"))
	end
	local plain, heavy = infall(), infall(card("C_Stagger"))
	check(plain > 0 and heavy / plain >= 1.1 and heavy / plain <= 1.2, string.format("무거운 낙하 Lv1: 질량 500 → +15%% (%d → %d)", plain, heavy))
end

-- 견인: 붕괴로 차징을 시작할 때 적을 끌어온다(다른 행 → 내 행 쪽으로)
do
	local state, me = duo(card("C_Tow", 2), { { 4, 3 } })
	local foe = GridBattle.AliveEnemies(state)[1]
	cast(state, me, "Collapse")
	local cell = GridBattle.CellOf(state, foe.Id)
	check(cell and cell.Y == 1, "견인 Lv2: (4,3) 적이 두 칸 끌려 내 행(1)으로, 실제 Y " .. tostring(cell and cell.Y))
end

print(string.format("PASS quasar_cards_test (%d checks)", passed))
