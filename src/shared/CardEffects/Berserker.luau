--!strict
--[[
	전쟁광(옛 광전사, Id Berserker) — 직업 키트·패시브·카드 34장의 전투 효과. (CardEffects 2판, 2026-09-28 · 카드 2026-12-22 새로 짬)

	축 네 갈래(CardAxes) — 설계 표는 회사/전쟁광_카드_설계.md
	  질서(Precision) 연계·치명으로 [규율]
	  폭동(Frenzy)    제 살·되풀이·[출혈]로 [혼돈]
	  전환(Chain)     칼을 바꿔 쥐는 순간, [빈틈]·[출혈] 다리
	  참살(Rage)      넘친 증표·[분노]를 참살 한 방에

	[분노] 상한 8(`RageCap` 질의 — 피의 맹약 +3, 끝없는 전쟁 −4). 카드가 묻는 질의: RageCap·RageGain·FuryGain·SelfHarmScale,
	그리고 BattleSkillEffects 에 더한 WarChainCap(헤베스 연계 최대치)·KaibyakuRageSpend(천지개벽 분노 소모 비율).
]]

local BattleStatus = require(script.Parent.Parent.BattleStatus)
local ClassResources = require(script.Parent.Parent.ClassResources)
local BattleSkillEffects = require(script.Parent.Parent.BattleSkillEffects)

local R = ClassResources

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H
local Q = CardEffects.Query

local function rage(c: Card): number
	return H.Stack(c, R.RAGE)
end

local function rageCap(c: Card): number
	return Q(c.Rt, R.RAGE .. "Cap", ClassResources.Cap(R.RAGE) or 8)
end

local function lostRatio(c: Card): number
	return 1 - H.HealthRatio(c)
end

local function isSkill(info: any, id: string): boolean
	return info.Skill ~= nil and info.Skill.Id == id
end

local function isAttack(info: any): boolean
	return info.Skill ~= nil and (info.Skill.Damage or 0) > 0
end

--[[
	체력에 따라 켜지는 효과(광기 같은 것)는 체력이 바뀔 때마다 다시 건다.
	`fn(c)` 가 자기 보정을 지우고 새로 건다.
]]
local function onHealth(fn: (Card) -> ()): { [string]: any }
	return {
		BattleStart = fn,
		TurnStart = fn,
		Damaged = fn,
		Healed = fn,
	}
end

local M: { [string]: any } = {}

--=== 직업 키트: 질서·폭동·규율·혼돈·분노 (2026-12-21 사용자 원안 수치) ===--

local function inRiot(c: Card): boolean
	return H.Stack(c, R.RIOT) > 0
end

local function mark(c: Card, id: string, amount: number)
	BattleSkillEffects.GainMark(function(rid: string, n: number): number
		return H.Gain(c, rid, n)
	end, id, amount)
end

--[[
	  분노  1당 가하는 +5%
	  질서  가하는 +20%·받는 −10%, [규율] 1당 가하는 +2%(질서일 때만)
	  폭동  가하는 +40%·받는 +30%, [혼돈] 1당 가하는 +3%·받는 +2%(폭동일 때만)
	스택이 바뀔 때마다 다시 건다(퀘이사 질량과 같은 방식).
]]
local function refreshWar(c: Card)
	H.Clear(c)
	local dealt, taken = 0.05 * rage(c), 0
	if H.Stack(c, R.ORDER) > 0 then
		dealt += 0.2 + 0.02 * H.Stack(c, R.DISCIPLINE)
		taken -= 0.1
	elseif inRiot(c) then
		local chaos = H.Stack(c, R.CHAOS)
		dealt += 0.4 + 0.03 * chaos
		taken += 0.3 + 0.02 * chaos
	end
	if dealt ~= 0 then
		H.Mod(c, "DamageDealt", dealt, -1)
	end
	if taken ~= 0 then
		H.Mod(c, "DamageTaken", taken, -1)
	end
end

M.Berserker_Kit = {
	BattleStart = refreshWar,
	TurnStart = refreshWar,
	Gain = refreshWar,
	Spend = refreshWar,
	-- 에스토카다: [규율] 1당 치명 +3%
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Estocada") then
			info.Crit += 0.03 * H.Stack(c, R.DISCIPLINE)
		end
	end,
	-- 에스토카다 치명타 → [분노] +2
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Estocada") and (info.Crits or 0) > 0 then
			H.Gain(c, R.RAGE, 2)
			return true
		end
		return false
	end,
}

--=== 패시브 ===--

-- 다혈질: 어떤 수단이든 체력이 깎이면 [분노] 1 (화풀이 +1)
M.Berserker_Fury = {
	Damaged = function(c: Card)
		H.Gain(c, R.RAGE, math.floor(Q(c.Rt, "FuryGain", 1)))
	end,
}

-- 광기: 잃은 체력 10%당 피해 +5%(최대 45%). 체력 1% 이하면 대신 +50%. 2판: 체력 50% 이하에서 폭동 스킬을 쓰면 [혼돈] +1
M.Berserker_Thickening = onHealth(function(c: Card)
	H.Clear(c)
	local ratio = H.HealthRatio(c)
	local bonus = if ratio <= 0.01 then 0.5 else math.min(0.45, math.floor(lostRatio(c) * 10 + 1e-6) * 0.05)
	if bonus > 0 then
		H.Mod(c, "DamageDealt", bonus, -1)
	end
end)
M.Berserker_Thickening.AfterSkill = function(c: Card, info: any)
	if info.Skill and BattleSkillEffects.WAR_RIOT[info.Skill.Id] and H.HealthRatio(c) <= 0.5 then
		mark(c, R.CHAOS, 1)
		return true
	end
	return false
end

-- 격분: [분노] 8 이상이면 치명 확률 +15%. 2판: 질서 스킬이 치명타면 [규율] +1(턴당 1번)
M.Berserker_Bloodlust = {
	BeforeSkill = function(c: Card, info: any)
		if rage(c) >= 8 then
			info.Crit += 0.15
			return true
		end
		return false
	end,
	AfterSkill = function(c: Card, info: any)
		if info.Skill and BattleSkillEffects.WAR_ORDER[info.Skill.Id] and (info.Crits or 0) > 0 and CardEffects.PerTurn(c, "crit", 1) then
			mark(c, R.DISCIPLINE, 1)
			return true
		end
		return false
	end,
}

--[[
	전장의 법도(2판, 2026-12-22 사용자 문구): "`출혈` 상태이상을 보유중인 적을 `질서` 상태에서 공격시 [규율] +1."
	폭동 쪽은 거울: [폭동] 상태에서 [빈틈] 있는 적을 공격하면 그 [빈틈] 1을 지우고 [혼돈] +1. 공격(스킬 한 번)마다 1번.
	상태는 스킬 직전 것으로 본다(약식 참살은 치고 나서 상태를 바꾼다).
]]
M.Berserker_Law = {
	BeforeSkill = function(c: Card)
		c.Mem.stance = if H.Stack(c, R.ORDER) > 0 then "Order" elseif inRiot(c) then "Riot" else nil
	end,
	AfterSkill = function(c: Card, info: any)
		local stance = c.Mem.stance
		c.Mem.stance = nil
		if not info.Skill or (info.Skill.Damage or 0) <= 0 then
			return false
		end
		if stance == "Order" then
			for _, target in info.Targets or {} do
				if target.Status.Bleed > 0 then
					mark(c, R.DISCIPLINE, 1)
					return true
				end
			end
		elseif stance == "Riot" then
			for _, target in info.Targets or {} do
				local opening = BattleStatus.Stack(target.Status, R.OPENING)
				if opening > 0 then
					BattleSkillEffects.SetOpening(target.Status, opening - 1)
					mark(c, R.CHAOS, 1)
					return true
				end
			end
		end
		return false
	end,
}

--[[
	여세(2판, 2026-12-22 사용자 문구): "`폭동 / 질서` 상태가 변할 때, 변하기 전 상태의 `혼돈 / 질서`가 5 이상이면 모든 상태의 `혼돈 / 질서` +1."
	→ 바뀌기 전 상태의 증표(질서면 [규율], 폭동이면 [혼돈])가 5 이상이면 [규율]·[혼돈] 둘 다 +1. (진짜 참살은 다 비운 뒤라 안 걸린다)
]]
M.Berserker_Momentum = {
	Gain = function(c: Card, id: string)
		local left = if id == R.RIOT then R.DISCIPLINE elseif id == R.ORDER then R.CHAOS else nil
		if not left or H.Stack(c, left) < 5 then
			return false
		end
		mark(c, R.DISCIPLINE, 1)
		mark(c, R.CHAOS, 1)
		return true
	end,
}

--=== 카드 (2026-12-22 새로 짬 — 회사/전쟁광_카드_설계.md) ===--

local function inOrder(c: Card): boolean
	return H.Stack(c, R.ORDER) > 0
end

-- 스킬 직전 상태. 약식 참살·자동 전환이 스킬 **뒤에** 상태를 바꾸므로 스킬 앞에서 적어 둔다
local function stanceNow(c: Card): string?
	return if inOrder(c) then "Order" elseif inRiot(c) then "Riot" else nil
end

local function skillId(info: any): string
	return if info.Skill then info.Skill.Id else ""
end

local function prevSkill(c: Card): string?
	return H.Ally(c).PrevSkillId
end

-- 탈류→헤베스 연계로 쌓인 [가하는 피해량](보정값 출처 "연계" — BattleSkillEffects 와 같은 이름)
local function chainBonus(c: Card): number
	local total = 0
	for _, modifier in H.Status(c).Modifiers do
		if modifier.Source == "연계" then
			total += modifier.Value
		end
	end
	return total
end

local function addOpening(target: any, amount: number)
	BattleSkillEffects.SetOpening(target.Status, BattleStatus.Stack(target.Status, R.OPENING) + amount)
end

--=== 필수 ===--

--[[
	데스트레사(질서 극): 탈류도 바로 앞이 헤베스면 연계(헤베스 연계와 같다: [규율] +1, 연계 +5%) — 탈류↔헤베스를 번갈아 매 턴 연계가 자란다.
	연계 최대치 +{1}%(`WarChainCap`, 헤베스가 묻는다). 에스토카다가 지운 연계 10%당 [규율] +1. 대신 [폭동] 중 가하는 −{2}%.
]]
local function destrezaRefresh(c: Card)
	H.Clear(c)
	if inRiot(c) then
		H.Mod(c, "DamageDealt", -c.P(2), -1)
	end
end

M.Berserker_E_Vampire = {
	Rules = {
		WarChainCap = function(c: Card, value: number): number
			return value + c.P(1)
		end,
	},
	BattleStart = destrezaRefresh,
	TurnStart = destrezaRefresh,
	Gain = destrezaRefresh,
	Spend = destrezaRefresh,
	-- 에스토카다의 Before 가 연계를 지우기 전에 잰다
	BeforeSkill = function(c: Card, info: any)
		c.Mem.chain = if isSkill(info, "Estocada") then chainBonus(c) else 0
	end,
	AfterSkill = function(c: Card, info: any)
		local spent = c.Mem.chain or 0
		c.Mem.chain = 0
		if isSkill(info, "Tajo") and prevSkill(c) == "Reves" then
			local status = H.Status(c)
			local chain = math.min(Q(c.Rt, "WarChainCap", 0.3), chainBonus(c) + 0.05)
			BattleStatus.RemoveBySource(status, "연계")
			BattleStatus.AddModifier(status, "DamageDealt", chain, -1, "연계")
			mark(c, R.DISCIPLINE, 1)
			H.Log(c, string.format("탈류 연계 — 가하는 피해량 +%d%%", math.floor(chain * 100 + 0.5)))
			return true
		end
		local gain = math.floor(spent * 10 + 1e-6)
		if isSkill(info, "Estocada") and gain > 0 then
			mark(c, R.DISCIPLINE, gain)
			H.Log(c, string.format("연계 %d%% → 규율 +%d", math.floor(spent * 100 + 0.5), gain))
			return true
		end
		return false
	end,
}

--[[
	피의 대가(폭동 극): 폭동 스킬마다 최대 체력 {1}% 를 더 치르고(안 죽음), 폭동 중 체력이 깎일 때마다 [혼돈] +{2}(턴당 {3}번).
	다혈질 [분노]·광기(50% 이하)와 맞물린다. 대신 받는 회복 −{4}%.
]]
M.Berserker_E_BloodPrice = {
	BattleStart = function(c: Card)
		H.Mod(c, "HealTaken", -c.P(4), -1)
	end,
	BeforeSkill = function(c: Card, info: any)
		if info.Free or not (info.Skill and BattleSkillEffects.WAR_RIOT[info.Skill.Id]) then
			return false
		end
		H.LoseHealth(c, H.Ally(c).MaxHealth * c.P(1) * Q(c.Rt, "SelfHarmScale", 1))
		return true
	end,
	Damaged = function(c: Card)
		if inRiot(c) and H.Ally(c).Alive and H.PerTurn(c, "chaos", c.V(3)) then
			mark(c, R.CHAOS, c.V(2))
			return true
		end
		return false
	end,
}

--[[
	두 자루의 검(자동 전환): 에스토카다를 쓰면 폭동으로, 천지개벽을 쓰면 질서로 — 약식 참살에 턴을 안 쓴다.
	대신 상태의 기본 가하는 피해(+20%·+40%)가 +{1}%·+{2}% 로 준다(키트 보정은 그대로 두고 빼는 보정을 따로 건다).
]]
local function twinRefresh(c: Card)
	H.Clear(c)
	if inOrder(c) then
		H.Mod(c, "DamageDealt", c.P(1) - 0.2, -1)
	elseif inRiot(c) then
		H.Mod(c, "DamageDealt", c.P(2) - 0.4, -1)
	end
end

M.Berserker_E_Brink = {
	BattleStart = twinRefresh,
	TurnStart = twinRefresh,
	Gain = twinRefresh,
	Spend = twinRefresh,
	AfterSkill = function(c: Card, info: any)
		local toRiot = isSkill(info, "Estocada") and inOrder(c)
		if not toRiot and not (isSkill(info, "Kaibyaku") and inRiot(c)) then
			return false
		end
		BattleSkillEffects.WarSwap(H.Status(c))
		H.Log(c, if toRiot then "폭동 — 버스터 소드" else "질서 — 츠바이핸더")
		return true
	end,
}

-- 끝없는 전쟁(연속 참살): 진짜 참살이 다 비운 뒤 [규율]·[혼돈] +{1}. [분노] 상한 −{2}
M.Berserker_E_Undying = {
	Rules = {
		RageCap = function(c: Card, value: number): number
			return if value > 0 then math.max(1, value - c.V(2)) else value
		end,
	},
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Carnage") then
			return false
		end
		H.Gain(c, R.DISCIPLINE, c.V(1))
		H.Gain(c, R.CHAOS, c.V(1))
		H.Log(c, string.format("규율·혼돈 %d 남김", c.V(1)))
		return true
	end,
}

--=== 희귀 ===--

-- 세 수의 원: 탈류 → 헤베스 → 에스토카다를 잇달아 쓰면 그 에스토카다는 치명타(+치명 피해 {1}%). 다른 스킬이 끼면 처음부터
M.Berserker_R_Frenzy = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Estocada") and c.Mem.seq == 2 then
			info.Crit += 1
			info.CritDamage += c.P(1)
			H.Log(c, "세 수째 — 치명타")
			return true
		end
		return false
	end,
	AfterSkill = function(c: Card, info: any)
		local id = skillId(info)
		c.Mem.seq = if id == "Tajo" then 1 elseif id == "Reves" and c.Mem.seq == 1 then 2 else 0
	end,
}

-- 여세 몰아: 여세 조건 5 → {1}. 5 이상은 패시브 여세가 이미 받았으므로 {1}~4 만 여기서
M.Berserker_R_Wrath = {
	Gain = function(c: Card, id: string)
		local left = if id == R.RIOT then R.DISCIPLINE elseif id == R.ORDER then R.CHAOS else nil
		if not left then
			return false
		end
		local n = H.Stack(c, left)
		if n < c.V(1) or n >= 5 then
			return false
		end
		mark(c, R.DISCIPLINE, 1)
		mark(c, R.CHAOS, 1)
		H.Log(c, "여세")
		return true
	end,
}

-- 피 냄새: 폭동 중 **이미** [출혈]이 있던 적을 치면 [혼돈] +{1}(스킬마다 1번 — 법도의 거울)
M.Berserker_R_ScentOfBlood = {
	BeforeSkill = function(c: Card, info: any)
		c.Mem.bled = false
		if inRiot(c) and isAttack(info) then
			for _, target in info.Targets or {} do
				if target.Status.Bleed > 0 then
					c.Mem.bled = true
					break
				end
			end
		end
	end,
	AfterSkill = function(c: Card, info: any)
		local bled = c.Mem.bled
		c.Mem.bled = false
		if not bled or #(info.Targets or {}) == 0 then
			return false
		end
		mark(c, R.CHAOS, c.V(1))
		return true
	end,
}

-- 광기 어린 눈: 광기의 폭동 스킬 [혼돈] +1 을 체력 {1}% 이하부터(50% 이하는 패시브가 준다)
M.Berserker_R_Reckless = {
	AfterSkill = function(c: Card, info: any)
		local ratio = H.HealthRatio(c)
		if info.Skill and BattleSkillEffects.WAR_RIOT[info.Skill.Id] and ratio > 0.5 and ratio <= c.P(1) then
			mark(c, R.CHAOS, 1)
			return true
		end
		return false
	end,
}

-- 물러설 때: 전투당 한 번, 체력 {1}% 이하면 최대 체력 {2}% 회복하고 폭동이면 질서로. 쓰러질 공격도 받는다
local function stepBack(c: Card)
	if inRiot(c) then
		BattleSkillEffects.WarSwap(H.Status(c))
	end
	H.Log(c, "물러선다")
end

M.Berserker_R_SecondWind = {
	Damaged = function(c: Card)
		if c.Rt.Quiet or not H.Ally(c).Alive or H.HealthRatio(c) > c.P(1) then
			return false
		end
		if not H.PerBattle(c, "save", 1) then
			return false
		end
		H.Heal(c, c.P(2))
		stepBack(c)
		return true
	end,
	Lethal = function(c: Card, save: any)
		if save.Cancel or c.Rt.Quiet or not H.PerBattle(c, "save", 1) then
			return false
		end
		save.Cancel = true
		save.Health = math.max(save.Health, math.floor(H.Ally(c).MaxHealth * c.P(2)))
		stepBack(c)
		return true
	end,
}

-- 종막의 메아리: 진짜 참살이 잡은 적 1명당 [규율]·[혼돈] +1(최대 {1}). 참살이 비운 **뒤에** 준다
M.Berserker_R_Sweep = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Carnage") or (info.Kills or 0) <= 0 then
			return false
		end
		local n = math.min(info.Kills, c.V(1))
		mark(c, R.DISCIPLINE, n)
		mark(c, R.CHAOS, n)
		H.Log(c, string.format("처치 %d — 규율·혼돈 +%d", info.Kills, n))
		return true
	end,
}

-- 급소: 질서 스킬(탈류·헤베스·에스토카다)이 치명타로 맞힌 적에게 [빈틈] +{1}
M.Berserker_R_PainTolerance = {
	Hit = function(c: Card, info: any)
		if not info.Crit or not info.Target.Alive or not (info.Skill and BattleSkillEffects.WAR_ORDER[info.Skill.Id]) then
			return false
		end
		addOpening(info.Target, c.V(1))
		return true
	end,
}

-- 칼 바꾸는 틈: 약식 참살이 맞힌 적에게 — 질서에서 쓰면 [빈틈] +{1}, 폭동에서 쓰면 [출혈] +{2}(다음 상태가 법도로 거둘 재료)
M.Berserker_R_Momentum = {
	BeforeSkill = function(c: Card)
		c.Mem.stance = stanceNow(c)
	end,
	AfterSkill = function(c: Card, info: any)
		local stance = c.Mem.stance
		c.Mem.stance = nil
		if not isSkill(info, "CarnageSwap") then
			return false
		end
		local any = false
		for _, target in info.Targets or {} do
			if target.Alive then
				if stance == "Riot" then
					BattleStatus.AddBleed(target.Status, c.V(2))
				else
					addOpening(target, c.V(1))
				end
				any = true
			end
		end
		return any
	end,
}

-- 엇박: 바로 앞이 올려치기인 내려찍기도 되풀이 [혼돈] +{1}(엔진은 바로 앞이 내려찍기일 때만 +1)
M.Berserker_R_Scars = {
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Slam") and prevSkill(c) == "Upswing" then
			mark(c, R.CHAOS, c.V(1))
			return true
		end
		return false
	end,
}

-- 넘치는 분노: [규율]이나 [혼돈]이 {1} 이상이면 얻는 [분노] ×{2}(gainResource 가 `RageGain` 을 묻는다 — 정수 배만 먹는다)
M.Berserker_R_Roar = {
	Rules = {
		RageGain = function(c: Card, value: number): number
			if H.Stack(c, R.DISCIPLINE) >= c.V(1) or H.Stack(c, R.CHAOS) >= c.V(1) then
				return value * c.V(2)
			end
			return value
		end,
	},
}

--=== 일반 ===--

-- 불씨: 전투 시작 시 [분노] {1}
M.Berserker_C_Ember = {
	BattleStart = function(c: Card)
		H.Gain(c, R.RAGE, c.V(1))
	end,
}

-- 물어뜯기: 올려치기가 맞힌 적마다 [출혈] +{1}(스킬의 2 에 더함 — 출혈이 한 턴 더 남아 법도·피 냄새가 거둔다)
M.Berserker_C_Bite = {
	Hit = function(c: Card, info: any)
		if isSkill(info, "Upswing") and info.Target.Alive then
			BattleStatus.AddBleed(info.Target.Status, c.V(1))
			return true
		end
		return false
	end,
}

-- 들이받기: 내려찍기에 법도가 [빈틈]을 거두면 {1}% 확률로 되돌린다(혼돈은 그대로 얻음)
M.Berserker_C_Ram = {
	BeforeSkill = function(c: Card, info: any)
		c.Mem.openings = nil
		if isSkill(info, "Slam") then
			local seen: { [any]: number } = {}
			for _, target in info.Targets or {} do
				seen[target] = BattleStatus.Stack(target.Status, R.OPENING)
			end
			c.Mem.openings = seen
		end
	end,
	AfterSkill = function(c: Card)
		local seen = c.Mem.openings
		c.Mem.openings = nil
		if not seen then
			return false
		end
		for target, before in seen do
			if target.Alive and BattleStatus.Stack(target.Status, R.OPENING) < before and H.Rng(c) < c.P(1) then
				BattleSkillEffects.SetOpening(target.Status, before)
				H.Log(c, "빈틈이 남았다")
				return true
			end
		end
		return false
	end,
}

-- 앙심: 질서 중 맞으면 [규율] +1(턴당 {1}번)
M.Berserker_C_Grudge = {
	Taken = function(c: Card)
		if inOrder(c) and H.PerTurn(c, "grudge", c.V(1)) then
			mark(c, R.DISCIPLINE, 1)
			return true
		end
		return false
	end,
}

-- 짙은 피: 체력 {1}% 이하면 다혈질이 주는 [분노] +1(다혈질이 `FuryGain` 을 묻는다)
M.Berserker_C_ThickBlood = {
	Rules = {
		FuryGain = function(c: Card, value: number): number
			return if H.HealthRatio(c) <= c.P(1) then value + 1 else value
		end,
	},
}

-- 무아: 체력 {1}% 이하에서 질서 스킬을 쓰면 [규율] +1(광기의 거울)
M.Berserker_C_Trance = {
	AfterSkill = function(c: Card, info: any)
		if info.Skill and BattleSkillEffects.WAR_ORDER[info.Skill.Id] and H.HealthRatio(c) <= c.P(1) then
			mark(c, R.DISCIPLINE, 1)
			return true
		end
		return false
	end,
}

-- 휘두르기: 천지개벽이 적 3명 이상 맞히면 [혼돈] +{1}
M.Berserker_C_Swing = {
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Kaibyaku") and #(info.Targets or {}) >= 3 then
			mark(c, R.CHAOS, c.V(1))
			return true
		end
		return false
	end,
}

-- 끓어오름: [분노]가 상한에 닿으면 [규율]·[혼돈] 중 낮은 쪽 +{1}(턴당 1회) — 넘침의 반대 방향
M.Berserker_C_Boiling = {
	Gain = function(c: Card, id: string)
		if id ~= R.RAGE or rage(c) < rageCap(c) or not H.PerTurn(c, "boil", 1) then
			return false
		end
		mark(c, if H.Stack(c, R.DISCIPLINE) <= H.Stack(c, R.CHAOS) then R.DISCIPLINE else R.CHAOS, c.V(1))
		return true
	end,
}

-- 포식: 처치하면 지금 상태의 증표 +{1}(턴당 1회)
M.Berserker_C_Devour = {
	Kill = function(c: Card)
		if not H.PerTurn(c, "devour", 1) then
			return false
		end
		mark(c, if inRiot(c) then R.CHAOS else R.DISCIPLINE, c.V(1))
		return true
	end,
}

-- 무감각: 폭동 중 가드 없이(Fail) 맞으면 [혼돈] +{1}(턴당 1회)
M.Berserker_C_Numb = {
	Defend = function(c: Card, info: any)
		c.Mem.fail = info.Grade == "Fail"
	end,
	Taken = function(c: Card)
		local fail = c.Mem.fail
		c.Mem.fail = false
		if fail and inRiot(c) and H.PerTurn(c, "numb", 1) then
			mark(c, R.CHAOS, c.V(1))
			return true
		end
		return false
	end,
}

-- 손목 베기: 연계 헤베스(바로 앞이 탈류)가 맞힌 적에게 [출혈] +{1} — 다음 질서 공격이 법도로 [규율]을 거둔다
M.Berserker_C_Headbutt = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Reves") or prevSkill(c) ~= "Tajo" then
			return false
		end
		local any = false
		for _, target in info.Targets or {} do
			if target.Alive then
				BattleStatus.AddBleed(target.Status, c.V(1))
				any = true
			end
		end
		return any
	end,
}

-- 앙금: 천지개벽이 [분노]를 쓰지 않는다(소모 비율 0 → 피해 증가도 없음). 참살까지 아낀다
M.Berserker_C_RageFuel = {
	Rules = {
		KaibyakuRageSpend = function(_c: Card, _value: number): number
			return 0
		end,
	},
}

-- 칼끝 감각: 탈류·헤베스도 [규율] 1당 치명 +{1}%(에스토카다만 +3% 이던 것을 넓힘 — 격분·급소로 이어진다)
M.Berserker_C_DeathWish = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Tajo") or isSkill(info, "Reves") then
			info.Crit += c.P(1) * H.Stack(c, R.DISCIPLINE)
			return true
		end
		return false
	end,
}

--[[
	자랑: 스킬을 쓴 뒤 **같은 행이나 같은 열에 다른 아군이 있으면** 자해 {1}. 죽지 않고, 물러설 때도 켜지지 않는다.
	다혈질이 [분노]로 바꾸고, 폭동 중이면 [혼돈] +{2}(턴당 1회).
	2026-11-08 사용자 Q13: "같은 행과 열에 다른 아군이 있으면 자해" — 해석: 자기 행 또는 자기 열 중 하나라도(Y 같음 또는 X 같음).
	Party 카드(솔로는 같은 행·열 아군이 없어 켜지지 않는다). 자리는 스킬을 쓴 시점에 본다.
]]
local function boast(c: Card)
	local me = H.Ally(c)
	local mine = H.Cell(c)
	if not mine then
		return false
	end
	local watched = false
	for _, ally in H.Allies(c) do
		local cell = if ally.Id ~= me.Id then H.Cell(c, ally) else nil
		if cell and (cell.Y == mine.Y or cell.X == mine.X) then
			watched = true
			break
		end
	end
	if not watched then
		return false
	end
	c.Rt.Quiet = true
	H.LoseHealth(c, c.V(1) * Q(c.Rt, "SelfHarmScale", 1))
	c.Rt.Quiet = false
	return true
end
M.Berserker_C_UnstoppingArm = {
	Party = true,
	AfterSkill = function(c: Card, _info: any)
		if not boast(c) then
			return false
		end
		if inRiot(c) and H.PerTurn(c, "boast", 1) then
			mark(c, R.CHAOS, c.V(2))
		end
		return true
	end,
}

-- 피의 맹약: 최대 체력 −{1}%, [분노] 상한 +{2}
M.Berserker_C_BloodPact = {
	Rules = {
		RageCap = function(c: Card, value: number): number
			return if value > 0 then value + c.V(2) else value
		end,
	},
	BattleStart = function(c: Card)
		local ally = H.Ally(c)
		ally.MaxHealth = math.max(1, math.floor(ally.MaxHealth * (1 - c.P(1))))
		ally.Health = math.min(ally.Health, ally.MaxHealth)
	end,
}

-- 고집: [규율] 10 이상이면 질서 스킬 치명 +{1}% — 꽉 찬 규율이 치명(격분 넘침·에스토카다 [분노])으로
M.Berserker_C_Stubborn = {
	BeforeSkill = function(c: Card, info: any)
		if info.Skill and BattleSkillEffects.WAR_ORDER[info.Skill.Id] and H.Stack(c, R.DISCIPLINE) >= 10 then
			info.Crit += c.P(1)
			return true
		end
		return false
	end,
}

-- 과잉 살상: 진짜 참살이 [분노] 1당 가하는 +{1}% 더(참살 Before 가 분노를 쓰기 전에 잰다)
M.Berserker_C_Overkill = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Carnage") and rage(c) > 0 then
			info.Bonus += c.P(1) * rage(c)
			return true
		end
		return false
	end,
}

-- 굳은살: 폭동 중 [분노] 1당 받는 피해 −{1}%
M.Berserker_C_Callus = {
	BeforeTaken = function(c: Card, info: any)
		if inRiot(c) and rage(c) > 0 then
			info.Mult *= math.max(0, 1 - c.P(1) * rage(c))
			return true
		end
		return false
	end,
}

-- 고쳐 쥔 칼: 상태가 바뀐 뒤 처음 쓰는 질서·폭동 스킬이 제 증표 +{1}
M.Berserker_C_BloodVessel = {
	Gain = function(c: Card, id: string)
		if id == R.ORDER or id == R.RIOT then
			c.Mem.fresh = true
		end
	end,
	AfterSkill = function(c: Card, info: any)
		local id = skillId(info)
		local own = if BattleSkillEffects.WAR_ORDER[id] then R.DISCIPLINE elseif BattleSkillEffects.WAR_RIOT[id] then R.CHAOS else nil
		if not c.Mem.fresh or not own then
			return false
		end
		c.Mem.fresh = false
		mark(c, own, c.V(1))
		return true
	end,
}

-- 잠깐의 준비: 가드를 쓰면 [규율] +{1}(폭동 중에도 — 버티는 턴이 규율이 된다)
M.Berserker_C_NoRetreat = {
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Guard") then
			mark(c, R.DISCIPLINE, c.V(1))
			return true
		end
		return false
	end,
}

return M
end
