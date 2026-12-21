--!strict
--[[
	결투사 — 직업 키트·패시브·카드 34장의 전투 효과. (CardEffects 2판, 2026-09-28 · 2026-11-07 결투사 리메이크)

	키트(Duelist_Kit) — `결투사_리메이크_사양.md`
	  [집중] 최대 8, 스택 1당 받는 피해 −1%, 피해 +2%, 최대면 패링 확률 +10%(무명검이 스택당 효과를 줄인다)
	  패링은 확률형이다(2026-11-08 파티 전투 — QTE 가 없다): 공격을 받을 때 공격 태세 20% · 방어 태세 40%(+ 집중×5%)로 터진다.
	    근거 — 옛 QTE 패링 성공률을 보통 플레이어 약 60% 로 보고, 방어 태세는 패링을 노리는 자세라 그 2/3(40%), 공격 태세는 절반 아래(20%).
	    2026-11-08 사용자 Q13: 한 번의 판정에서 합친 자동 패링 확률은 최대 50%(GridBattle.AUTO_PARRY_CAP — 태세·집중·간파·연계·카드·스탯 전부 합쳐서).
	    「네 번의 준비, 한 번의 반격」 확정 패링과 집중 4 자동 패링(확률이 아님)은 상한과 무관하다.
	  공격 태세  받는 피해 +15%, 피해 +(20+집중×2)%, 치명 확률 +15%, 치명 피해 +(치명 확률÷2, 최대 40%), 모든 타격 출혈 1.
	             집중 4 이상에서 막지도 패링하지도 못하고 맞으면 집중 4를 써서 자동 패링(턴당 1회, 궁극기·패링 불가에도)
	  방어 태세  받는 피해 −(15+집중×1.25)%, 피해 −(55−집중×2.5)%, (집중×5)% 확률 자동 패링(궁극기·패링 불가에도). 집중 자동 패링은 꺼진다
	  공용 패시브 「네 번의 준비, 한 번의 반격」은 키트가 한다(집중 자동 패링보다 먼저 판정해야 해서).
	  태세 효과 배율(StanceBoost)은 양날·자세 낮추기가, 페널티 감소는 공세·수세가 준다.
	  철벽(방어 고정)·광검(공격 고정)은 태세를 바꿀 수 없게 막고(StanceLocked) 해당 태세로 되돌린다.
]]

local BattleSkillEffects = require(script.Parent.Parent.BattleSkillEffects)
local BattleStatus = require(script.Parent.Parent.BattleStatus)
local ClassResources = require(script.Parent.Parent.ClassResources)

local R = ClassResources

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H
local Q = CardEffects.Query

local function isAttack(c: Card): boolean
	return H.Stack(c, R.STANCE_ATTACK) > 0
end

local function focus(c: Card): number
	return H.Stack(c, R.FOCUS)
end

local function gainFocus(c: Card, amount: number): number
	return H.Gain(c, R.FOCUS, amount)
end

local function isReady(c: Card): boolean
	return H.Stack(c, R.READY) >= 1
end

local function bleed(_c: Card, unit: any, amount: number)
	if unit and unit.Alive and amount > 0 then
		BattleStatus.AddBleed(unit.Status, math.floor(amount))
	end
end

-- 방어 태세 추가 패시브: 최대 체력 +100(공격 태세가 되면 사라진다). 체력은 따로 채우지 않는다(태세를 오가며 회복하는 것을 막는다)
local BODY_BONUS = 100

local function syncBody(c: Card)
	local ally = H.Ally(c)
	local want = not isAttack(c)
	if want and not c.Mem.body then
		c.Mem.body = true
		ally.MaxHealth += BODY_BONUS
	elseif not want and c.Mem.body then
		c.Mem.body = false
		ally.MaxHealth -= BODY_BONUS
		ally.Health = math.min(ally.Health, ally.MaxHealth)
	end
end

-- QTE 없는 전투(파티 NewParty)인가. QTE 가 있는 솔로 New 는 옛 QTE 패링이 있으니 기본 패링 확률·패링 실수 봐주기 대신 쓰지 않는다
local function noQte(c: Card): boolean
	return H.State(c).NoQte == true
end

-- 기본 패링 확률(태세별). 위 머리 주석의 근거
-- 2026-12-21 사용자 승인(B5): 20·40 → 10·20
local PARRY_BASE_ATTACK = 0.1
local PARRY_BASE_DEFENSE = 0.2

local function refreshStance(c: Card)
	local status = H.Status(c)
	BattleStatus.RemoveBySource(status, "태세")
	BattleStatus.RemoveBySource(status, "집중")
	BattleStatus.RemoveBySource(status, "패링")
	-- 필수 카드가 태세를 정해 두었으면 그쪽으로 되돌린다
	local forced = Q(c.Rt, "ForcedStance", 0) -- 1 공격, −1 방어
	if forced > 0 and not isAttack(c) then
		BattleSkillEffects.SetStance(status, true)
	elseif forced < 0 and isAttack(c) then
		BattleSkillEffects.SetStance(status, false)
	end
	local stacks = focus(c)
	local per = Q(c.Rt, "FocusScale", 1)
	if stacks > 0 then
		BattleStatus.AddModifier(status, "DamageTaken", -0.01 * stacks * per, -1, "집중")
		BattleStatus.AddModifier(status, "DamageDealt", 0.02 * stacks * per, -1, "집중")
		-- 최대 스택이면 패링 확률 +10%(간파와 합산). QTE 가 있는 전투(솔로 New)에선 옛 '패링 실수 1개 봐주기'
		if stacks >= Q(c.Rt, "FocusCap", R.Cap(R.FOCUS) or 8) then
			if noQte(c) then
				BattleStatus.AddModifier(status, "AutoParry", 0.1, -1, "집중")
			else
				BattleStatus.AddModifier(status, "ParryForgive", 1, -1, "집중")
			end
		end
	end
	local boost = 1 + Q(c.Rt, "StanceBoost", 0)
	local baseParry = noQte(c)
	if isAttack(c) then
		BattleStatus.AddModifier(status, "DamageTaken", math.max(0, 0.15 - Q(c.Rt, "AttackTakenCut", 0)), -1, "태세")
		BattleStatus.AddModifier(status, "DamageDealt", (0.2 + 0.02 * stacks * per) * boost, -1, "태세")
		BattleStatus.AddModifier(status, "CritChance", 0.15 * boost, -1, "태세")
		if baseParry then
			BattleStatus.AddModifier(status, "AutoParry", math.min(PARRY_BASE_ATTACK * boost, 1), -1, "패링")
		end
	else
		BattleStatus.AddModifier(status, "DamageTaken", -(0.15 + 0.0125 * stacks * per) * boost, -1, "태세")
		BattleStatus.AddModifier(status, "DamageDealt", math.min(0, -math.max(0, 0.55 - 0.025 * stacks * per) + Q(c.Rt, "DefenseDealtCut", 0)), -1, "태세")
		BattleStatus.AddModifier(status, "AutoParry", math.min(0.05 * stacks * per * boost, 1), -1, "태세")
		if baseParry then
			BattleStatus.AddModifier(status, "AutoParry", math.min(PARRY_BASE_DEFENSE * boost, 1), -1, "패링")
		end
	end
end

local M: { [string]: any } = {}

--=== 키트 ===--

M.Duelist_Kit = {
	Rules = {
		FocusCap = function(_c: Card, value: number): number
			return value
		end,
		-- 연계(BattleSkillEffects)가 묻는다: QTE 없는 전투면 1
		PartyParry = function(c: Card, value: number): number
			return if noQte(c) then 1 else value
		end,
	},
	BattleStart = function(c: Card)
		refreshStance(c)
	end,
	TurnStart = function(c: Card)
		refreshStance(c)
		local status = H.Status(c)
		-- 강제 결투 응수: 다음 턴(= 지금) 받는 피해 −20%
		if BattleStatus.SpendAll(status, R.DUEL_NEXT) > 0 then
			H.Mod(c, "DamageTaken", -0.2, 1, "응수")
		end
		-- 연계(방어): 쓰러질 뻔한 뒤 3턴에 걸친 회복
		if (c.Mem.regenTurns or 0) > 0 then
			c.Mem.regenTurns -= 1
			H.HealFlat(c, c.Mem.regenAmount or 0)
		end
	end,
	Stance = function(c: Card, attack: boolean)
		refreshStance(c)
		if attack then
			local status = H.Status(c)
			-- 결투 신청으로 얻은 보호막은 공격 태세가 되면 사라진다. 마지막 버팀도 방어 태세 한정
			for _, ally in H.Allies(c) do
				local granted = BattleStatus.SpendAll(ally.Status, R.DUEL_SHIELD)
				if granted > 0 then
					BattleStatus.AddShield(ally.Status, -math.min(ally.Status.Shield, granted))
				end
			end
			BattleStatus.SpendAll(status, R.LAST_STAND)
		end
	end,
	Gain = function(c: Card, id: string)
		if id == R.FOCUS then
			refreshStance(c)
		end
	end,
	Spend = function(c: Card, id: string)
		if id == R.FOCUS then
			refreshStance(c)
		end
	end,
	-- 찔러찔러또찔러: 스킬 시작 때 이미 [출혈]이 있던 적을 적어 둔다. 공격 태세: 치명 피해 +(치명 확률÷2, 최대 40%)
	BeforeSkill = function(c: Card, info: any)
		if info.Skill.Id == "TripleThrust" then
			c.Mem.bleeding = {}
			for _, target in info.Targets do
				if target.Status.Bleed > 0 then
					c.Mem.bleeding[target.Id] = true
				end
			end
		end
		if isAttack(c) and info.Skill.Damage > 0 then
			local luck = H.State(c).AllyStats.Luck or 0
			local chance = 0.05 + luck * 0.007 + BattleStatus.Total(H.Status(c), "CritChance") + info.Crit
			if info.Skill.Id == "PointBlank" then
				chance += 0.2 -- 연계 자신의 +20%(효과가 이 훅 뒤에 건다)
			end
			info.CritDamage += math.min(0.4, chance / 2)
		end
	end,
	BeforeHit = function(c: Card, info: any)
		if info.Skill and info.Skill.Id == "TripleThrust" and c.Mem.bleeding and c.Mem.bleeding[info.Target.Id] then
			info.Bonus += 0.2
		end
	end,
	-- 공격 태세: 모든 타격이 [출혈] 1 을 확정으로 부여
	Hit = function(c: Card, info: any)
		if isAttack(c) and info.Damage > 0 then
			bleed(c, info.Target, 1)
		end
	end,
	--[[
		맞기 직전. 순서가 중요하다.
		  1) 네 번의 준비, 한 번의 반격 — 스킬 하나를 한 번으로 세어(다단히트·여러 모션도 1회) 4번째 스킬을 확정 패링.
		     궁극기·패링 불가 스킬은 센 뒤 패링하지 않는다. 패링에 성공하면 [집중] 1.
		  2) 공격 태세 · 집중 4 이상: 막지도 패링하지도 못했으면 집중 4를 써서 자동 패링(턴당 1회, 궁극기·패링 불가에도)
	]]
	BeforeTaken = function(c: Card, info: any)
		local state = H.State(c)
		local skillId = if info.Skill then info.Skill.Id else "?"
		local key = string.format("%s:%d:%s:%s", info.Attacker.Id, state.Turn, skillId, tostring(info.Forced == true))
		if c.Mem.lastKey ~= key then
			c.Mem.lastKey = key
			c.Mem.count = (c.Mem.count or 0) + 1
			if c.Mem.count >= 4 then
				c.Mem.count = 0
				c.Mem.prepKey = key
			end
		end
		local fired = false
		if c.Mem.prepKey == key and info.Grade ~= "Success" and not info.Unparryable then
			info.Grade = "Success"
			info.Auto = true
			fired = true
			if c.Mem.prepPaid ~= key then
				c.Mem.prepPaid = key
				gainFocus(c, 1)
				H.Log(c, "네 번의 준비, 한 번의 반격 — 확정 패링 · 집중 +1")
			end
		end
		if info.Grade == "Fail" and isAttack(c) and focus(c) >= 4 and CardEffects.PerTurn(c, "focusParry", 1) then
			local cost = math.floor(Q(c.Rt, "FocusParryCost", 4))
			if cost > 0 then
				H.Spend(c, R.FOCUS, cost)
			end
			info.Grade = "Success"
			info.Auto = true
			info.ForceParry = true
			fired = true
			H.Log(c, if cost > 0 then string.format("집중 %d — 자동 패링", cost) else "집중 — 자동 패링(소모 없음)")
		end
		return fired
	end,
	-- 연계(방어 태세): 체력이 0에 달하는 피해를 받으면 체력 10으로 버티고 3턴에 걸쳐 최대 체력의 50%를 회복한다
	Lethal = function(c: Card, save: any)
		if save.Cancel or isAttack(c) or H.Stack(c, R.LAST_STAND) <= 0 then
			return false
		end
		BattleStatus.SpendAll(H.Status(c), R.LAST_STAND)
		save.Cancel = true
		save.Health = 10
		c.Mem.regenTurns = 3
		c.Mem.regenAmount = math.max(1, math.floor(H.Ally(c).MaxHealth * 0.5 / 3))
		H.Log(c, "마지막까지 — 체력 10으로 버틴다")
		return true
	end,
}

--=== 패시브 ===--

-- 「네 번의 준비, 한 번의 반격」은 Duelist_Kit.BeforeTaken 이 한다(위).

-- 간파: 가드(막기)의 받는 피해 감소가 절반, 대신 패링 확률 +10%(옛 패링 실수 1개 봐주기 — QTE 가 없어 확률로)
M.Duelist_Read = {
	BattleStart = function(c: Card)
		if noQte(c) then
			H.Mod(c, "AutoParry", 0.1, -1)
		else
			H.Mod(c, "ParryForgive", 1, -1) -- QTE 가 있는 전투(솔로 New)의 옛 값
		end
	end,
	BeforeTaken = function(_c: Card, info: any)
		if info.Grade == "Partial" then
			info.Mult *= 1.5
		end
	end,
}

-- 전황 파악: 적 1기마다 받는 피해 −5%(최대 5기), 5기에서 한 기 줄 때마다 가하는 피해 +5%. 적 수가 바뀔 때마다 다시 계산
local function enemyCount(c: Card): number
	local count, parts = 0, false
	for _, enemy in H.Enemies(c) do
		if enemy.Part then
			parts = true
		else
			count += 1
		end
	end
	return count + (if parts then 1 else 0)
end

local function refreshSituation(c: Card)
	H.Clear(c)
	local n = enemyCount(c)
	if n > 0 then
		H.Mod(c, "DamageTaken", -0.05 * math.min(n, 5), -1)
		if n < 5 then
			H.Mod(c, "DamageDealt", 0.05 * (5 - n), -1)
		end
	end
end

M.Duelist_Situation = {
	BattleStart = refreshSituation,
	TurnStart = refreshSituation,
	Kill = refreshSituation,
}

-- 아픈 곳 또 때리기(공격 태세): 치명타를 낼 때마다 집중 1
M.Duelist_Pain = {
	Hit = function(c: Card, info: any)
		if isAttack(c) and info.Crit and info.Damage > 0 then
			gainFocus(c, 1)
			return true
		end
		return false
	end,
}

-- 방어 태세 추가 패시브: 최대 체력 +100, 맨 앞에서 긁기(전열이면 매 턴 도발 +2). 공격 태세가 되면 사라진다
M.Duelist_Guard = {
	BattleStart = syncBody,
	Stance = syncBody,
	TurnStart = function(c: Card)
		syncBody(c)
		if not isAttack(c) and H.IsFront(c) then
			local ally = H.Ally(c)
			ally.Taunt = math.min(20, ally.Taunt + 2)
			return true
		end
		return false
	end,
}

--=== 필수 ===--

-- 철벽: 공격 태세·공격 스킬 없음. 매 턴 도발 {1}. 패링 못 하고 맞으면 집중 {1}을 얻고 반드시 방어.
-- (2026-11-08: 방어 태세 고정이라 맞음 등급이 늘 Partial 이라 옛 Fail 조건이 죽어 있었다 → 패링이 터지지 않았을 때(Defend)로.)
-- 피격 시 그 스킬 기본 피해의 {25}%를 반사. 패링 불가 스킬을 전투당 {1}회 패링(지금 적에게는 없다).
M.Duelist_E_IronWall = {
	Rules = {
		ForcedStance = function(_c: Card, _value: number): number
			return -1
		end,
		StanceLocked = function(_c: Card, _value: number): number
			return 1
		end,
		NoAttackSkills = function(_c: Card, _value: number): number
			return 1
		end,
	},
	TurnStart = function(c: Card)
		local ally = H.Ally(c)
		ally.Taunt = math.max(ally.Taunt, math.floor(c.V(1)))
	end,
	BeforeTaken = function(_c: Card, info: any)
		if info.Grade == "Fail" then
			info.Grade = "Partial"
			return true
		end
		return false
	end,
	Defend = function(c: Card, info: any)
		if info.Grade ~= "Success" then
			gainFocus(c, math.floor(c.V(2)))
		end
		local attacker = info.Attacker
		if attacker and attacker.Alive and info.Skill then
			local amount = (attacker.Power + info.Skill.Damage) * c.P(3)
			H.Hurt(c, attacker, amount, "Physical")
			return true
		end
		return false
	end,
}

-- 광검: 방어 태세 없음. 받는 피해 +{25}%, 주는 피해 +{40}%, 치명 피해 +{15}%.
-- 공격 스킬로 적을 처치하면 피해 {75}% 감소한 채 무작위 대상에게 한 번 더(턴당 1회)
M.Duelist_E_LightBlade = {
	Rules = {
		ForcedStance = function(_c: Card, _value: number): number
			return 1
		end,
		StanceLocked = function(_c: Card, _value: number): number
			return 1
		end,
	},
	BattleStart = function(c: Card)
		H.Mod(c, "DamageTaken", c.P(1), -1)
		H.Mod(c, "DamageDealt", c.P(2), -1)
		H.Mod(c, "CritDamage", c.P(3), -1)
	end,
	AfterSkill = function(c: Card, info: any)
		if info.Kills <= 0 or info.Skill.Damage <= 0 or not CardEffects.PerTurn(c, "echo", 1) then
			return false
		end
		local hits = 0
		for _, group in info.Hits do
			hits += #group
		end
		local enemies = H.Enemies(c)
		if hits == 0 or #enemies == 0 then
			return false
		end
		local target = enemies[math.floor(H.Rng(c) * #enemies) + 1]
		local amount = info.Total / hits * math.max(0, 1 - c.P(4))
		H.Hurt(c, target, amount, "Physical")
		H.Log(c, string.format("%s에게 한 번 더 — %d", target.Name, math.floor(amount)))
		return true
	end,
}

-- 양날의 검: 매 턴 태세가 강제로 바뀐다. 바뀔 때마다 집중 {1} 소모, 태세 효과 +{30}%, 태세별 효과
--   공격: 스테미나 +{5}, 공격 스킬 기본 피해 +{3}
--   방어: 보호막 {5}, 자동 패링 +{10}%, 공격 대상이 되면 공격자에게 출혈 {5}
M.Duelist_E_DoubleEdge = {
	Rules = {
		StanceLocked = function(_c: Card, _value: number): number
			return 1
		end,
		StanceBoost = function(c: Card, value: number): number
			return value + c.P(2)
		end,
	},
	TurnStart = function(c: Card, turn: number)
		if turn <= 1 then
			return false
		end
		local status = H.Status(c)
		BattleSkillEffects.SetStance(status, not isAttack(c))
		H.Spend(c, R.FOCUS, math.floor(c.V(1)))
		H.Clear(c, "def")
		if isAttack(c) then
			local ally = H.Ally(c)
			ally.Stamina = math.min(ally.MaxStamina, ally.Stamina + math.floor(c.V(3)))
		else
			H.Shield(c, c.V(5))
			H.Mod(c, "AutoParry", c.P(6), 1, "def")
		end
		refreshStance(c)
		return true
	end,
	BeforeSkill = function(c: Card, info: any)
		if isAttack(c) and info.Skill.Damage > 0 then
			info.Flat += c.V(4)
		end
	end,
	BeforeTaken = function(c: Card, info: any)
		if not isAttack(c) then
			bleed(c, info.Attacker, c.V(7))
		end
	end,
}

-- 무명검: 집중 상한 {10} → {20}, 스택당 효과 {40}% 감소
M.Duelist_E_NamelessBlade = {
	Rules = {
		FocusCap = function(c: Card, value: number): number
			return math.max(value, c.V(2))
		end,
		FocusScale = function(c: Card, value: number): number
			return value * math.max(0, 1 - c.P(3))
		end,
	},
}

--=== 희귀 ===--

-- 방혈: 출혈 6 이상인 적을 맞히면 출혈 절반을 터뜨려 ×3 고정 피해(적마다 턴당 1회)(2026-10-28 리메 — 옛 출혈마다 치명 피해 +2.5%)
M.Duelist_R_Bloodletting = {
	Hit = function(c: Card, info: any)
		local target = info.Target
		local stacks = target.Status.Bleed or 0
		if not target.Alive or stacks < 6 or not H.PerTurn(c, "burst" .. tostring(target.Id), 1) then
			return false
		end
		local burst = math.floor(stacks / 2)
		target.Status.Bleed = stacks - burst
		H.Hurt(c, target, burst * c.V(1))
		H.Log(c, "방혈 — 출혈이 터졌다")
		return true
	end,
}

-- 불소모: 집중이 최대일 때 자동 패링이 {3}턴에 한 번 집중을 쓰지 않는다
M.Duelist_R_NoSpend = {
	Rules = {
		FocusParryCost = function(c: Card, value: number): number
			local cap = Q(c.Rt, "FocusCap", R.Cap(R.FOCUS) or 10)
			local turn = H.State(c).Turn
			if focus(c) >= cap and turn >= (c.Mem.readyTurn or 0) then
				c.Mem.readyTurn = turn + math.max(1, math.floor(c.V(1)))
				return 0
			end
			return value
		end,
	},
}

-- 기회 노리기: 패링 성공 시 공격자에게 `앞뒤관통`(9 × 2)
M.Duelist_R_Counter = {
	Defend = function(c: Card, info: any)
		if info.Grade ~= "Success" or not info.Attacker or not info.Attacker.Alive then
			return false
		end
		local ally = H.Ally(c)
		local amount = (ally.Power + 9) * (1 + BattleStatus.Total(ally.Status, "DamageDealt"))
		H.Hurt(c, info.Attacker, amount, "Physical")
		H.Hurt(c, info.Attacker, amount, "Physical")
		H.Log(c, string.format("반격 앞뒤관통 %d × 2", math.floor(amount)))
		return true
	end,
}

-- 발끝 전환: 태세를 바꾼 턴에 패링하면 집중 2 + 다음 공격 치명 +20%(2026-10-28 리메 — 옛 태세 바꾼 턴 회피 시간 +5%)
M.Duelist_R_Pivot = {
	Stance = function(c: Card)
		c.Mem.switched = H.State(c).Turn
	end,
	Defend = function(c: Card, info: any)
		if info.Grade == "Success" and c.Mem.switched == H.State(c).Turn and H.PerTurn(c, "pivot", 1) then
			gainFocus(c, 2)
			c.Mem.crit = true
			return true
		end
		return false
	end,
	BeforeSkill = function(c: Card, info: any)
		if c.Mem.crit and info.Skill.Damage > 0 then
			info.Crit += c.P(1)
			c.Mem.crit = nil
			return true
		end
		return false
	end,
}

-- 집중 호흡: {3}턴마다 집중 {1}
M.Duelist_R_FocusBreath = {
	TurnStart = function(c: Card, turn: number)
		local every = math.max(1, math.floor(c.V(1)))
		if turn > 1 and (turn - 1) % every == 0 then
			gainFocus(c, math.floor(c.V(2)))
			return true
		end
		return false
	end,
}

-- 페인트: 태세를 바꾼 직후 첫 공격 피해 +{20}%(회피 불가 — 이 게임의 적은 회피하지 않는다)
M.Duelist_R_Feint = {
	Stance = function(c: Card)
		c.Mem.armed = true
	end,
	BeforeSkill = function(c: Card, info: any)
		if c.Mem.armed and info.Skill.Damage > 0 then
			c.Mem.armed = false
			info.Bonus += c.P(1)
		end
	end,
}

-- 실혈: 출혈 상태의 적에게 주는 피해 +{15}%
M.Duelist_R_BloodLoss = {
	BeforeHit = function(c: Card, info: any)
		if info.Target.Status.Bleed > 0 then
			info.Bonus += c.P(1)
		end
	end,
}

-- 흘리기: 패링 실패 시 받는 피해 −{20}%
M.Duelist_R_Slip = {
	BeforeTaken = function(c: Card, info: any)
		if info.Grade ~= "Success" then
			info.Mult *= math.max(0, 1 - c.P(1))
		end
	end,
}

-- 날 세우기: 집중 {5} 이상이면 적의 받는 피해 감소를 {25}%만큼 무시
M.Duelist_R_HonedEdge = {
	BeforeHit = function(c: Card, info: any)
		if focus(c) < c.V(1) then
			return
		end
		local reduction = -BattleStatus.Total(info.Target.Status, "DamageTaken")
		if reduction > 0 then
			info.Bonus += math.min(reduction, c.P(2))
		end
	end,
}

-- 경계: 준비 자세 동안 패링에 성공하면 집중 {1}(턴당 {1}회)
M.Duelist_R_Vigil = {
	Defend = function(c: Card, info: any)
		if info.Grade == "Success" and isReady(c) and CardEffects.PerTurn(c, "vigil", math.floor(c.V(2))) then
			gainFocus(c, math.floor(c.V(1)))
			return true
		end
		return false
	end,
}

--=== 일반 ===--

-- 숨 고르기: 패링할 때마다 스테미나 +{2}
M.Duelist_C_CatchBreath = {
	Defend = function(c: Card, info: any)
		if info.Grade == "Success" then
			local ally = H.Ally(c)
			ally.Stamina = math.min(ally.MaxStamina, ally.Stamina + math.floor(c.V(1)))
			return true
		end
		return false
	end,
}

-- 전환 보호: 태세를 바꾸면 보호막 10(턴당 1회)(2026-10-28 리메 — 옛 태세 바꾼 턴 받는 피해 −8%)
M.Duelist_C_SwitchGuard = {
	Stance = function(c: Card)
		if H.PerTurn(c, "switch", 1) then
			H.Shield(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 예열: 전투 시작 시 집중 {1}
M.Duelist_C_WarmUp = {
	BattleStart = function(c: Card)
		gainFocus(c, math.floor(c.V(1)))
		return true
	end,
}

-- 얕은 상처: `앞뒤관통`이 출혈 {1}
M.Duelist_C_ShallowCut = {
	AfterSkill = function(c: Card, info: any)
		if info.Skill.Id ~= "FrontBackPierce" then
			return false
		end
		for _, group in info.Hits do
			for _, hit in group do
				local unit = H.State(c).Units[hit.Id]
				bleed(c, unit, c.V(1))
			end
		end
		return true
	end,
}

-- 평정: 집중 5 이상이면 맞을 때 20% 확률로 집중 1을 내주고 피해 0(2026-10-28 리메 — 옛 집중 1당 받는 피해 −0.2%)
M.Duelist_C_Composure = {
	BeforeTaken = function(c: Card, info: any)
		if info.Mult > 0 and focus(c) >= 5 and H.Rng(c) < c.P(1) then
			info.Mult = 0
			H.Spend(c, R.FOCUS, 1)
			H.Log(c, "평정 — 흘려 넘겼다")
			return true
		end
		return false
	end,
}

-- 반동: 패링 직후의 공격은 스테미나를 {80}%만 쓴다
M.Duelist_C_FlowThrough = {
	Rules = {
		StaminaCost = function(c: Card, value: number): number
			return if c.Mem.discount then value * c.P(1) else value
		end,
	},
	Defend = function(c: Card, info: any)
		if info.Grade == "Success" then
			c.Mem.discount = true
		end
	end,
	AfterSkill = function(c: Card, info: any)
		if info.Skill.Damage > 0 then
			c.Mem.discount = false
		end
	end,
}

-- 급소 찾기: 출혈 상태의 적을 쓰러뜨리면 남은 출혈 50% 가 다른 적에게(2026-10-28 리메 — 옛 출혈 적 처치 → 다음 치명 +5%)
M.Duelist_C_FindTheSpot = {
	Kill = function(c: Card, info: any)
		local stacks = info.Target.Status.Bleed or 0
		local next = H.Enemies(c)[1]
		if stacks <= 0 or not next then
			return false
		end
		bleed(c, next, stacks * c.P(1))
		H.Log(c, "급소 찾기 — 출혈이 옮겨 붙었다")
		return true
	end,
}

-- 공세: 공격 태세 치명타 → 대상 출혈의 50% 만큼 고정 피해(턴당 1회)(2026-10-28 리메 — 옛 공격 태세 받는 피해 증가 −5%p)
M.Duelist_C_Offense = {
	Hit = function(c: Card, info: any)
		local target = info.Target
		local stacks = target.Status.Bleed or 0
		if isAttack(c) and info.Crit and target.Alive and stacks > 0 and H.PerTurn(c, "offense", 1) then
			H.Hurt(c, target, stacks * c.P(1))
			return true
		end
		return false
	end,
}

-- 수세: 방어 태세에서 패링하면 보호막 6(2026-10-28 리메 — 옛 방어 태세 피해 감소 −5%p)
M.Duelist_C_Defense = {
	Defend = function(c: Card, info: any)
		if info.Grade == "Success" and not isAttack(c) then
			H.Shield(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 결착: 적을 처치하면 집중 {2} 더
M.Duelist_C_Conclusion = {
	Kill = function(c: Card)
		gainFocus(c, math.floor(c.V(1)))
		return true
	end,
}

-- 파수: 전열(1~2열)이면 자동 패링 +10%(2026-10-28 리메 — 옛 전열 회피 시간 +8%·인접 아군 +4%)
M.Duelist_C_Sentry = {
	BeforeTaken = function(c: Card, info: any)
		if H.IsFront(c) then
			info.AutoParry += c.P(1)
			return true
		end
		return false
	end,
}

-- 자세 낮추기: 같은 태세를 두 턴 이상 유지하면 태세 효과가 턴당 {10}%, 최대 {30}%까지 증가
M.Duelist_C_LowStance = {
	Rules = {
		StanceBoost = function(c: Card, value: number): number
			return value + math.min((c.Mem.held or 0) * c.P(1), c.P(2))
		end,
	},
	TurnStart = function(c: Card)
		local now = isAttack(c)
		if c.Mem.last == now then
			c.Mem.held = (c.Mem.held or 0) + 1
		else
			c.Mem.held = 0
		end
		c.Mem.last = now
	end,
	Stance = function(c: Card)
		c.Mem.held = 0
		c.Mem.last = isAttack(c)
	end,
}

-- 절제: 공격하지 않고 턴을 마치면 모든 스킬 재사용 대기 −{1}턴
M.Duelist_C_Restraint = {
	TurnEnd = function(c: Card, info: any)
		if info.Attacked then
			return false
		end
		local ally = H.Ally(c)
		for id, left in ally.Cooldowns do
			ally.Cooldowns[id] = math.max(0, left - math.floor(c.V(1)))
		end
		return true
	end,
}

-- 복수: 자신을 공격한 적에게 다음 턴에 주는 피해 +{12}%
M.Duelist_C_Retribution = {
	Taken = function(c: Card, info: any)
		c.Mem.marks = c.Mem.marks or {}
		c.Mem.marks[info.Attacker.Id] = H.State(c).Turn + 1
	end,
	BeforeHit = function(c: Card, info: any)
		local marks = c.Mem.marks
		if marks and marks[info.Target.Id] == H.State(c).Turn then
			info.Bonus += c.P(1)
		end
	end,
}

-- 결속(파티): 패링하면 아군 전체 다음 턴 피해 +12%(턴당 1회 — 솔로면 자신)(2026-10-28 리메 — 옛 회피 시간 증가의 10% 를 인접 아군과 나눔)
M.Duelist_C_Bond = {
	Party = true,
	Defend = function(c: Card, info: any)
		if info.Grade ~= "Success" or not H.PerTurn(c, "bond", 1) then
			return false
		end
		for _, unit in H.Allies(c) do
			H.ModOn(c, unit, "DamageDealt", c.P(1), 2)
		end
		return true
	end,
}

-- 깊은 상처: 출혈을 걸 때 {1} 더(턴당 {1}회)
M.Duelist_C_BleedInduce = {
	Status = function(c: Card, info: any)
		if info.Kind == "Bleed" and CardEffects.PerTurn(c, "extra", math.floor(c.V(2))) then
			bleed(c, info.Target, c.V(1))
			return true
		end
		return false
	end,
}

-- 안정: 준비 자세 동안 받는 피해 −{8}% 더
M.Duelist_C_Steady = {
	BeforeTaken = function(c: Card, info: any)
		if isReady(c) then
			info.Mult *= math.max(0, 1 - c.P(1))
		end
	end,
}

-- 칼끝: 치명타로 맞히면 30% 확률로 집중 1(턴당 1회)(2026-10-28 리메 — 옛 집중 1당 치명 +0.5%)
M.Duelist_C_BladeTip = {
	Hit = function(c: Card, info: any)
		if info.Crit and H.Rng(c) < c.P(1) and H.PerTurn(c, "tip", 1) then
			gainFocus(c, 1)
			return true
		end
		return false
	end,
}

-- 흐름: 패링마다 다음 공격 피해 +10%(최대 3번, 공격하면 초기화)(2026-10-28 리메 — 옛 패링마다 회피 시간 +2.5%)
M.Duelist_C_StepBack = {
	Defend = function(c: Card, info: any)
		if info.Grade ~= "Success" then
			return false
		end
		c.Mem.flow = math.min(3, (c.Mem.flow or 0) + 1)
		return true
	end,
	BeforeSkill = function(c: Card, info: any)
		if (c.Mem.flow or 0) > 0 and info.Skill.Damage > 0 then
			info.Bonus += c.Mem.flow * c.P(1)
			c.Mem.flow = 0
			return true
		end
		return false
	end,
}

-- 칼자루 감기: 자동 패링이 나면 공격자에게 출혈 {1}
M.Duelist_C_GripWrap = {
	Defend = function(c: Card, info: any)
		if info.Auto and info.Attacker then
			bleed(c, info.Attacker, c.V(1))
			return true
		end
		return false
	end,
}

return M
end
