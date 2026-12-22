--!strict
--[[
	퀘이사 — 직업 키트·패시브·카드 34장의 전투 효과. (CardEffects 2판 2026-09-28, 퀘이사 리워크 2026-12-21)

	키트(Quasar_Kit) — `Keywords` 질량·중력·끌림, 스킬 붕괴·특이점·낙하(BattleSkillEffects) — 회사/퀘이사_리워크_사양.md
	  [질량] 최대 1000, 1당 가하는 피해 +0.1%·받는 피해 −0.025%. 턴이 지나도 줄지 않는다.
	  [중력] 퀘이사 자신의 것. 최대 10, 매 턴 [질량] 100당 +1, 상한도 [질량] 100당 +1(상한 돌파는 GravityCap 보정값).
	         도발은 매 턴 (중력 ÷ 2) 아래면 그 값으로. 같은 행이 아닌 적의 공격은 (중력)% 약해진다(GridBattle gravityCut).
	  [끌림] 적에게(BattleSkillEffects.ApplyPull). 턴이 끝나면 [중력]을 든 퀘이사 쪽으로 한 칸(PullSteps 카드가 늘린다).
	  차징(붕괴): 스택 1 = 방금 시작, 턴마다 1씩(최대 4 = 3턴 차징 — ChargeCap). 이동하면 끊긴다(스킬은 GridBattle.ResolveSkill 이 끊는다).
	  낙하: [질량]·[중력]을 모두 태워 전투 동안 질량 효율·가하는 피해량·기본 피해량을 더한다(Mem.fallMass·fallGravity, 합쳐짐).

	축(CardAxes): 질량(Anchor, 특이점 단계) · 차징(Charge, 붕괴로 버티기) · 낙하(Burn, 태워 영구 강화) · 끌림(Chain, 한 줄에 모으기)
	카드 34장은 2026-12-22 새로 짬 — 회사/퀘이사_카드_설계.md. 키트·패시브 셋은 그대로.
]]

local BattleSkillEffects = require(script.Parent.Parent.BattleSkillEffects)
local BattleStatus = require(script.Parent.Parent.BattleStatus)
local ClassResources = require(script.Parent.Parent.ClassResources)
local PartyDefinitions = require(script.Parent.Parent.PartyDefinitions)

local R = ClassResources

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H
local Q = CardEffects.Query

local function mass(c: Card): number
	return H.Stack(c, R.MASS)
end

local function gravity(c: Card): number
	return H.Stack(c, R.GRAVITY)
end

local function charge(c: Card): number
	return H.Stack(c, R.CHARGE)
end

local function isSkill(info: any, id: string): boolean
	return info.Skill ~= nil and info.Skill.Id == id
end

local function hasPull(unit: any): boolean
	return unit ~= nil and BattleSkillEffects.HasPull(unit.Status)
end

local function gainMass(c: Card, amount: number): number
	if amount <= 0 then
		return 0
	end
	return H.Gain(c, R.MASS, amount)
end

-- 고독한 빛: 자신 말고 살아 있는 아군 유닛(주인공 제외)이 없다
local function isLone(c: Card): boolean
	local me = H.Ally(c)
	for _, ally in H.Allies(c) do
		if ally ~= me and ally.ClassId ~= PartyDefinitions.PROTAGONIST_ID then
			return false
		end
	end
	return true
end

-- [질량] 구간 → 특이점 단계(300·600·900 = 1·2·3, 아래는 0) — BattleSkillEffects.Singularity 와 같은 문턱
local function massTier(m: number): number
	return if m >= 900 then 3 elseif m >= 600 then 2 elseif m >= 300 then 1 else 0
end

local M: { [string]: any } = {}

--=== 키트 ===--

local function refreshMass(c: Card)
	H.Clear(c)
	local m = mass(c)
	if m > 0 then
		H.Mod(c, "DamageDealt", 0.001 * m, -1)
		H.Mod(c, "DamageTaken", -0.00025 * m, -1)
	end
end

-- 낙하가 전투 동안 남기는 [가하는 피해량] +(소모한 질량 ÷ 50)%(합쳐서 최대 30%)
local function refreshFall(c: Card)
	H.Clear(c, "낙하")
	local bonus = math.min(0.3, (c.Mem.fallMass or 0) / 50 / 100)
	if bonus > 0 then
		H.Mod(c, "DamageDealt", bonus, -1, "낙하")
	end
end

M.Quasar_Kit = {
	Rules = {
		-- [중력] 상한: 최대 10, [질량] 100당 1. 돌파 중이면 둘 다 +5(엔진 상한 15)
		GravityCap = function(c: Card, value: number): number
			local up = BattleStatus.Total(H.Status(c), "GravityCap")
			return math.min(value + up, math.floor(mass(c) / 100) + up)
		end,
		-- 낙하로 태운 [질량](%)만큼 질량을 더 얻는다
		MassGain = function(c: Card, value: number): number
			return value * (1 + (c.Mem.fallMass or 0) / 100)
		end,
	},
	BattleStart = refreshMass,
	Gain = function(c: Card, id: string)
		if id == R.MASS then
			refreshMass(c)
		end
	end,
	Spend = function(c: Card, id: string)
		if id == R.MASS then
			refreshMass(c)
		end
	end,
	TurnStart = function(c: Card)
		refreshMass(c)
		-- 차징이 차오른다(최대 3턴 = 스택 4)
		local now = charge(c)
		local cap = math.floor(Q(c.Rt, "ChargeCap", 4))
		if now > 0 and now < cap then
			BattleStatus.AddStack(H.Status(c), R.CHARGE, 1, cap)
		end
		-- [중력]: 돌파가 끝나 상한이 내려갔으면 깎고, 매 턴 [질량] 100당 +1
		local limit = math.floor(Q(c.Rt, "GravityCap", ClassResources.Cap(R.GRAVITY) or 10))
		local have = gravity(c)
		if have > limit then
			H.Spend(c, R.GRAVITY, have - limit)
		end
		local per = math.floor(mass(c) / 100)
		if per > 0 then
			H.Gain(c, R.GRAVITY, per)
		end
		-- [도발]: ([중력] ÷ 2) 보다 적으면 그 값으로(파티에서 적이 나를 노린다)
		local ally = H.Ally(c)
		ally.Taunt = math.max(ally.Taunt, math.floor(gravity(c) / 2))
	end,
	-- 턴이 끝나면 [끌림]이 있는 적이 [중력]을 든 내 쪽으로 한 칸(조석력이 더한다)
	TurnEnd = function(c: Card)
		if gravity(c) <= 0 then
			return false
		end
		local steps = 1 + math.floor(Q(c.Rt, "PullSteps", 0))
		local me = H.Ally(c)
		local moved = 0
		for _, enemy in H.Enemies(c) do
			if hasPull(enemy) then
				for _ = 1, steps do
					if not c.Rt.Env.PullToward(enemy, me) then
						break
					end
					moved += 1
				end
			end
		end
		return moved > 0
	end,
	-- 움직이면 차징이 끊긴다
	Move = function(c: Card)
		local now = charge(c)
		if now > 0 then
			H.Spend(c, R.CHARGE, now)
			H.Log(c, "움직여서 차징이 끊겼다")
			return true
		end
		return false
	end,
	-- 낙하로 모은 기본 피해량(소모한 [중력] ÷ 2, 최대 5)이 모든 스킬에 얹힌다
	BeforeSkill = function(c: Card, info: any)
		local flat = math.min(5, (c.Mem.fallGravity or 0) / 2)
		if flat > 0 then
			info.Flat += flat
		end
	end,
	-- 낙하: [질량]과 [중력]을 모두 태운다(차징 중 피격 반격 낙하는 태우지 않는다)
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Infall") or info.Counter then
			return false
		end
		local burnedMass, burnedGravity = mass(c), gravity(c)
		H.Spend(c, R.MASS, burnedMass)
		H.Spend(c, R.GRAVITY, burnedGravity)
		c.Mem.fallMass = (c.Mem.fallMass or 0) + burnedMass
		c.Mem.fallGravity = (c.Mem.fallGravity or 0) + burnedGravity
		refreshMass(c)
		refreshFall(c)
		H.Log(c, string.format("질량 %d · 중력 %d 소모 — 질량 효율 +%d%% · 가하는 피해량 +%d%% · 기본 피해량 +%d", burnedMass, burnedGravity, c.Mem.fallMass, math.floor(math.min(30, c.Mem.fallMass / 50) + 0.5), math.floor(math.min(5, c.Mem.fallGravity / 2))))
		return true
	end,
}

--=== 패시브 ===--

--[[
	아득한 빛: [중력] 10 이상이면 모든 공격이 ([중력])% 만큼 추가 물리 피해.
	[중력]을 얻을 때마다 적 전체에게 ([질량] ÷ 5) 고정 피해(죽지 않음 · 치명타 없음 · 최종 피해량).
]]
M.Quasar_FarLight = {
	Hit = function(c: Card, info: any)
		local g = gravity(c)
		if g >= 10 and info.IsSkill and info.Damage > 0 and info.Target.Alive then
			c.Rt.Env.Damage(info.Target, math.floor(info.Damage * g / 100), "Physical", true, nil, info.Attr)
		end
	end,
	Gain = function(c: Card, id: string, amount: number)
		if id ~= R.GRAVITY or amount <= 0 then
			return false
		end
		local damage = math.floor(mass(c) / 5)
		if damage <= 0 then
			return false
		end
		for _, enemy in H.Enemies(c) do
			c.Rt.Env.Damage(enemy, damage, "True", false)
		end
		H.Log(c, string.format("중력 — 적 전체에게 %d 고정 피해", damage))
		return true
	end,
}

--[[
	초대질량: 맞을 때 공격자에게 [끌림]이 있으면 ([질량] ÷ 100)% 확률로 받는 피해량 −([질량] ÷ 50)%(곱). 발동하면 [중력] +1.
	블랙홀이면 [끌림]·확률과 상관없이 늘 발동하고 감소폭·무효화가 바뀐다. 발동했는지는 Mem.cut 으로 남긴다(반사면).
]]
M.Quasar_Supermassive = {
	BeforeTaken = function(c: Card, info: any)
		c.Mem.cut = 0
		local always = Q(c.Rt, "SupermassiveAlways", 0) >= 1
		local m = mass(c)
		if not always then
			if not hasPull(info.Attacker) or H.Rng(c) >= m / 10000 then
				return false
			end
		end
		local nullify = Q(c.Rt, "SupermassiveNullify", 0)
		if nullify > 0 and H.Rng(c) < nullify then
			info.Mult = 0
			H.Log(c, "초대질량 — 피해 무효")
			H.Gain(c, R.GRAVITY, 1)
			return true
		end
		local cut = math.clamp(Q(c.Rt, "SupermassiveCut", m / 5000), 0, 1)
		info.Mult *= 1 - cut
		c.Mem.cut = cut
		H.Gain(c, R.GRAVITY, 1)
		return true
	end,
}

--[[
	고독한 빛: 자신 말고 살아 있는 아군 유닛(주인공 제외)이 없으면 [가하는 피해량] +25%, [받는 피해량] −25%, [질량] 획득 효율 ×2,
	모든 스킬의 타격이 최종 피해량의 ([중력] × 2)% 만큼 추가 물리 피해. 아군이 다시 살아나면 꺼진다(턴 시작에 다시 본다).
]]
local function refreshLone(c: Card)
	H.Clear(c)
	if isLone(c) then
		H.Mod(c, "DamageDealt", 0.25, -1)
		H.Mod(c, "DamageTaken", -0.25, -1)
	end
end
M.Quasar_LoneLight = {
	Rules = {
		MassGain = function(c: Card, value: number): number
			return if isLone(c) then value * 2 else value
		end,
	},
	BattleStart = refreshLone,
	TurnStart = refreshLone,
	AllyFell = refreshLone,
	Hit = function(c: Card, info: any)
		local g = gravity(c)
		if g > 0 and info.IsSkill and info.Damage > 0 and info.Target.Alive and isLone(c) then
			c.Rt.Env.Damage(info.Target, math.floor(info.Damage * g * 2 / 100), "Physical", true, nil, info.Attr)
		end
	end,
}

--=== 카드 공용 ===--

-- 이 `붕괴`가 차징을 시작한다(광속 붕괴가 있으면 붕괴는 늘 바로 발동 — 차징 시작이 없다. 카드 순서와 상관없이 같게)
local function startsCharge(c: Card, info: any): boolean
	return isSkill(info, "Collapse") and charge(c) <= 0 and not CardEffects.Has(c.Rt, "Quasar_E_LightspeedCollapse")
end

-- 내 행(같은 Y)의 적
local function laneFoes(c: Card): { any }
	local mine = H.Cell(c)
	local list = {}
	if not mine then
		return list
	end
	for _, enemy in H.Enemies(c) do
		local cell = H.Cell(c, enemy)
		if cell and cell.Y == mine.Y then
			table.insert(list, enemy)
		end
	end
	return list
end

-- 내 행에 다른 아군(주인공 제외)이 없다
local function rowAlone(c: Card): boolean
	local mine = H.Cell(c)
	if not mine then
		return false
	end
	local me = H.Ally(c)
	for _, ally in H.Allies(c) do
		local cell = H.Cell(c, ally)
		if ally ~= me and ally.ClassId ~= PartyDefinitions.PROTAGONIST_ID and cell and cell.Y == mine.Y then
			return false
		end
	end
	return true
end

-- 거센 빛이 켠 `고독한 빛`의 세기(0 = 꺼짐). 진짜로 혼자면 패시브가 100% 를 주므로 카드는 겹쳐 주지 않는다
local function fierceScale(c: Card): number
	local card = CardEffects.Has(c.Rt, "Quasar_E_FierceLight")
	if not card or isLone(c) or not rowAlone(c) then
		return 0
	end
	return card.P(1)
end

-- `고독한 빛`이 켜져 있다(패시브 그대로든 거센 빛이든)
local function lightOn(c: Card): boolean
	return isLone(c) or fierceScale(c) > 0
end

local TAUNT_MAX = 20 -- GridBattle.TAUNT_MAX (CardEffects 는 GridBattle 을 부르지 못한다)

local function addTaunt(c: Card, amount: number)
	local me = H.Ally(c)
	me.Taunt = math.min(TAUNT_MAX, (me.Taunt or 0) + amount)
end

local function pullTurns(c: Card, turns: number): number
	return turns + math.floor(Q(c.Rt, "PullTurns", BattleSkillEffects.PULL_TURNS)) - BattleSkillEffects.PULL_TURNS
end

--=== 필수 ===--

-- 거센 빛(파티): 내 행에 다른 아군이 없으면 `고독한 빛`이 {1}% 세기로 켜진다. 대신 턴 시작마다 [도발] 0.
local function refreshFierce(c: Card)
	H.Clear(c)
	local s = fierceScale(c)
	if s > 0 then
		H.Mod(c, "DamageDealt", 0.25 * s, -1)
		H.Mod(c, "DamageTaken", -0.25 * s, -1)
	end
end
M.Quasar_E_FierceLight = {
	Party = true,
	Rules = {
		MassGain = function(c: Card, value: number): number
			return value * (1 + fierceScale(c))
		end,
	},
	BattleStart = refreshFierce,
	ActStart = refreshFierce,
	Move = refreshFierce,
	AllyFell = refreshFierce,
	BeforeSkill = refreshFierce,
	BeforeTaken = refreshFierce,
	-- 키트가 먼저 [도발]을 ([중력] ÷ 2)로 올린다 → 여기서 0 (덩치와는 함께 들 수 없다)
	TurnStart = function(c: Card)
		refreshFierce(c)
		H.Ally(c).Taunt = 0
	end,
	Hit = function(c: Card, info: any)
		local s, g = fierceScale(c), gravity(c)
		if s > 0 and g > 0 and info.IsSkill and info.Damage > 0 and info.Target.Alive then
			c.Rt.Env.Damage(info.Target, math.floor(info.Damage * g * 2 * s / 100), "Physical", true, nil, info.Attr)
		end
	end,
}

-- 블랙홀: 턴 시작마다 [끌림]이 없는 적에게 1턴 [끌림](이미 걸린 3턴은 깎지 않는다). 대가로 [끌림] 적에게 받는 피해 +{1}%
M.Quasar_E_BlackHole = {
	TurnStart = function(c: Card)
		local count = 0
		for _, enemy in H.Enemies(c) do
			if not hasPull(enemy) then
				BattleSkillEffects.ApplyPull(enemy.Status, 1)
				count += 1
			end
		end
		return count > 0
	end,
	BeforeTaken = function(c: Card, info: any)
		if hasPull(info.Attacker) then
			info.Mult *= 1 + c.P(1)
		end
	end,
}

--[[
	사건의 지평선: 차징 중 받는 피해 −{1}%, 차징 중 받은 피해를 모아 발동하는 `붕괴`의 기본 피해량에 {2}% 얹는다.
	대가로 `붕괴`가 [질량]을 주지 않는다(CollapseMassScale 0). 모은 피해는 차징을 시작할 때·발동할 때 비운다.
	얹는 피해 상한 = 그 단계 `붕괴` 기본 피해의 {3}%(2026-12-22 사용자: 125% / 175%). 단계 = 차징 스택 −1(1~3, BattleSkills 붕괴 주석).
]]
M.Quasar_E_EventHorizon = {
	Rules = {
		CollapseMassScale = function(_c: Card, _value: number): number
			return 0
		end,
	},
	BeforeTaken = function(c: Card, info: any)
		if charge(c) > 0 then
			info.Mult *= 1 - c.P(1)
			return true
		end
		return false
	end,
	Taken = function(c: Card, info: any)
		if charge(c) > 0 then
			c.Mem.absorbed = (c.Mem.absorbed or 0) + info.Damage
		end
	end,
	BeforeSkill = function(c: Card, info: any)
		if startsCharge(c, info) then
			c.Mem.absorbed = 0
		elseif isSkill(info, "Collapse") and charge(c) > 0 then
			local stages = info.Skill.StageDamage or { { info.Skill.Damage } }
			local base = stages[math.clamp(charge(c) - 1, 1, #stages)][1]
			local flat = math.floor(math.min((c.Mem.absorbed or 0) * c.P(2), base * c.P(3)))
			c.Mem.absorbed = 0
			if flat > 0 then
				info.Flat += flat
				H.Log(c, string.format("받아 둔 피해 — 붕괴 기본 피해량 +%d", flat))
				return true
			end
		end
		return false
	end,
}

--[[
	광속 붕괴: 차징이 없을 때 `붕괴`를 쓰면 차징 스택 2(= 1턴 차징)로 바로 발동한다. 스테미나는 1턴 단계 값(10).
	범위·피해 단계는 스택 0·2 가 같은 크기(GrowOffset 2)라 미리보기와 판정이 어긋나지 않는다.
	사용 후 [질량] ×{1}%, 적중하면 `낙하` 재사용 대기 −{2}턴.
]]
M.Quasar_E_LightspeedCollapse = {
	Rules = {
		CollapseMassScale = function(c: Card, value: number): number
			return value * c.P(1)
		end,
		CollapseStaminaCost = function(c: Card, value: number): number
			return if charge(c) <= 0 then value + 10 else value -- BattleSkills Collapse StageStamina[1]
		end,
	},
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Collapse") and charge(c) <= 0 then
			BattleStatus.AddStack(H.Status(c), R.CHARGE, 2, math.floor(Q(c.Rt, "ChargeCap", 4)))
			return true
		end
		return false
	end,
	AfterSkill = function(c: Card, info: any)
		local cooldowns = H.Ally(c).Cooldowns
		if isSkill(info, "Collapse") and (info.Total or 0) > 0 and (cooldowns.Infall or 0) > 0 then
			cooldowns.Infall = math.max(0, cooldowns.Infall - c.V(2))
			return true
		end
		return false
	end,
}

--=== 희귀 ===--

-- 포획: 차징 중 피격 시 공격자에게 [끌림] {1}턴(붙잡기가 더한다). 이미 걸린 [끌림]은 그대로 둔다(줄이지 않게).
-- Taken 은 반격(quasarStruck)보다 먼저라 3턴 차징 [방어관통] 조건도 이 [끌림]으로 채워진다.
M.Quasar_R_ChargeGuard = {
	Taken = function(c: Card, info: any)
		local attacker = info.Attacker
		if charge(c) <= 0 or not attacker or not attacker.Alive or hasPull(attacker) then
			return false
		end
		BattleSkillEffects.ApplyPull(attacker.Status, pullTurns(c, c.V(1)))
		return true
	end,
}

-- 대신 짊어지기(파티): 다른 아군이 피해를 받을 시 [도발] +1, [질량] +{1}(턴당 3회). 엔진에 '대신 맞기' 훅이 없어 AllyHurt 로.
M.Quasar_R_ShoulderIt = {
	Party = true,
	AllyHurt = function(c: Card, info: any)
		local me = H.Ally(c)
		if info.Unit == me or not me.Alive or not H.PerTurn(c, "shoulder", 3) then
			return false
		end
		addTaunt(c, 1)
		gainMass(c, c.V(1))
		return true
	end,
}

-- 조석력: 턴 종료 시 [끌림]이 있는 적이 {1}칸 더 끌려온다
M.Quasar_R_TidalForce = {
	Rules = {
		PullSteps = function(c: Card, value: number): number
			return value + c.V(1)
		end,
	},
}

-- 강착: 턴 시작 시 내 행의 적 하나당 [질량] +{1}
M.Quasar_R_Accretion = {
	TurnStart = function(c: Card)
		local count = H.LaneEnemies(c)
		if count > 0 then
			gainMass(c, count * c.V(1))
			return true
		end
		return false
	end,
}

-- 압축: 특이점으로 적을 쓰러뜨리면 재사용 대기 끝 + 질량 {1}
M.Quasar_R_Compression = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Singularity") or (info.Kills or 0) <= 0 then
			return false
		end
		H.Ally(c).Cooldowns.Singularity = 0
		gainMass(c, c.V(1))
		H.Log(c, "압축 — 특이점이 다시 선다")
		return true
	end,
}

-- 제트: (반격이 아닌) `낙하` 뒤 내 행에서 맞지 않은 적에게 가장 큰 타격의 {1}% 물리 피해
M.Quasar_R_Jet = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Infall") or info.Counter then
			return false
		end
		local hitIds, top = {}, 0
		for _, list in info.Hits do
			for _, hit in list do
				hitIds[hit.Id] = true
				top = math.max(top, hit.Damage or 0)
			end
		end
		local amount = math.floor(top * c.P(1))
		if amount <= 0 then
			return false
		end
		local count = 0
		for _, enemy in laneFoes(c) do
			if not hitIds[enemy.Id] then
				H.Hurt(c, enemy, amount, "Physical")
				count += 1
			end
		end
		return count > 0
	end,
}

-- 적색편이: [끌림]이 있는 적에게 받는 피해량 −{1}%
M.Quasar_R_Redshift = {
	BeforeTaken = function(c: Card, info: any)
		if hasPull(info.Attacker) then
			info.Mult *= 1 - c.P(1)
		end
	end,
}

-- 고밀도: `아득한 빛` 추가 물리 피해를 [중력] {1}~9 에서도 낸다(10 이상은 패시브가 낸다)
M.Quasar_R_HighDensity = {
	Hit = function(c: Card, info: any)
		local g = gravity(c)
		if g >= c.V(1) and g < 10 and info.IsSkill and info.Damage > 0 and info.Target.Alive then
			c.Rt.Env.Damage(info.Target, math.floor(info.Damage * g / 100), "Physical", true, nil, info.Attr)
			return true
		end
		return false
	end,
}

-- 반발: 반격 `낙하`도 [질량] {1}을 태워 키트의 낙하 기록(질량 효율·가하는 피해량)에 더한다. [중력]은 태우지 않는다.
M.Quasar_R_Recoil = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Infall") or not info.Counter then
			return false
		end
		local kit = CardEffects.Has(c.Rt, "Quasar_Kit")
		local burned = math.min(mass(c), c.V(1))
		if not kit or burned <= 0 then
			return false
		end
		H.Spend(c, R.MASS, burned)
		kit.Mem.fallMass = (kit.Mem.fallMass or 0) + burned
		refreshMass(kit)
		refreshFall(kit)
		H.Log(c, string.format("반격 낙하 — 질량 %d 소모", burned))
		return true
	end,
}

-- 과충전: `붕괴`를 3턴 차징하고 쓰면 다음 `특이점` 단계 +1(범위·타수·스테미나·보너스 — 미리보기도 SingularityGrow 로 같이)
local function boostedTier(c: Card): number
	return math.min(3, massTier(mass(c)) + 1)
end
M.Quasar_R_Overcharge = {
	Rules = {
		SingularityTier = function(c: Card, value: number): number
			return if c.Mem.boost then math.max(value, boostedTier(c)) else value
		end,
		SingularityGrow = function(c: Card, value: number): number
			return if c.Mem.boost then math.max(value, boostedTier(c) - 1) else value
		end,
	},
	BeforeSkill = function(c: Card, info: any)
		c.Mem.full = isSkill(info, "Collapse") and charge(c) - 1 >= 3
	end,
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Singularity") then
			c.Mem.boost = false
		elseif isSkill(info, "Collapse") and c.Mem.full then
			c.Mem.full = false
			c.Mem.boost = true
			H.Log(c, "다음 특이점 단계 +1")
			return true
		end
		return false
	end,
}

--=== 일반 ===--

-- 가속 차징: 붕괴 차징 중 공격받으면 {1}% 확률로 차징 +1(턴당 1회)
M.Quasar_C_FastCharge = {
	Taken = function(c: Card)
		local now = charge(c)
		local cap = math.floor(Q(c.Rt, "ChargeCap", 4))
		if now <= 0 or now >= cap or H.Rng(c) >= c.P(1) or not H.PerTurn(c, "charge", 1) then
			return false
		end
		BattleStatus.AddStack(H.Status(c), R.CHARGE, 1, cap)
		H.Log(c, "가속 차징")
		return true
	end,
}

-- 중력 압착: 턴 종료 시(키트가 끌어온 뒤) 내 행 맨 앞의 [끌림] 적에게 ([질량] ÷ {1}) 고정 피해
M.Quasar_C_GravityCrush = {
	TurnEnd = function(c: Card)
		local front, frontX = nil, math.huge
		for _, enemy in laneFoes(c) do
			local cell = H.Cell(c, enemy)
			if cell and hasPull(enemy) and cell.X < frontX then
				front, frontX = enemy, cell.X
			end
		end
		local amount = math.floor(mass(c) / c.V(1))
		if not front or amount <= 0 then
			return false
		end
		H.Hurt(c, front, amount)
		return true
	end,
}

-- 씨앗 질량: 전투 시작 시 질량 {1}
M.Quasar_C_SeedMass = {
	BattleStart = function(c: Card)
		gainMass(c, c.V(1))
	end,
}

-- 흡수: [끌림]이 있는 적에게 피격 시 [질량] +{1}(턴당 2회)
M.Quasar_C_Absorb = {
	Taken = function(c: Card, info: any)
		if hasPull(info.Attacker) and H.PerTurn(c, "absorb", 2) then
			gainMass(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 방출: 공격 적중 시 [질량] +{1}(스킬당 1회)
M.Quasar_C_Emit = {
	AfterSkill = function(c: Card, info: any)
		if (info.Total or 0) > 0 then
			gainMass(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 덩치(파티): 붕괴 차징 중 턴 시작 시 [도발] +{1}
M.Quasar_C_Bulk = {
	Party = true,
	TurnStart = function(c: Card)
		if charge(c) <= 0 then
			return false
		end
		addTaunt(c, c.V(1))
		return true
	end,
}

-- 남겨진 별(파티): 다른 아군이 쓰러지면 [질량] +{1} — 혼자 남으면 `고독한 빛`(질량 효율 ×2)이 같이 켜진다
M.Quasar_C_FeedMass = {
	Party = true,
	AllyFell = function(c: Card, info: any)
		if info.Unit == H.Ally(c) then
			return false
		end
		gainMass(c, c.V(1))
		return true
	end,
}

-- 고정: 붕괴 차징 중 턴 시작 시 [질량] +{1}
M.Quasar_C_Planted = {
	TurnStart = function(c: Card)
		if charge(c) > 0 then
			gainMass(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 광륜: `붕괴`로 차징을 시작할 때 [보호막] +([질량] ÷ {1})
M.Quasar_C_Halo = {
	BeforeSkill = function(c: Card, info: any)
		local amount = math.floor(mass(c) / c.V(1))
		if not startsCharge(c, info) or amount < 1 then
			return false
		end
		H.Shield(c, amount)
		return true
	end,
}

-- 부푼 별: `고독한 빛` 중 [질량] 상한 +{1}
M.Quasar_C_Cooling = {
	Rules = {
		MassCap = function(c: Card, value: number): number
			return if lightOn(c) then value + c.V(1) else value
		end,
	},
}

-- 충격파: 특이점 {1}단계 이상이면 맞은 적 둘레 {2}칸의 다른 적에게 {3} 추가 피해
M.Quasar_C_Shockwave = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Singularity") then
			c.Mem.tier = math.min(3, math.max(massTier(mass(c)), math.floor(Q(c.Rt, "SingularityTier", 0))))
		end
	end,
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Singularity") or (c.Mem.tier or 0) < c.V(1) then
			return false
		end
		local hitIds, centers = {}, {}
		for _, list in info.Hits do
			for _, hit in list do
				hitIds[hit.Id] = true
			end
		end
		for _, enemy in H.Enemies(c) do
			if hitIds[enemy.Id] then
				table.insert(centers, H.Cell(c, enemy))
			end
		end
		local count = 0
		for _, enemy in H.Enemies(c) do
			local cell = H.Cell(c, enemy)
			if not hitIds[enemy.Id] and cell then
				for _, center in centers do
					if math.abs(cell.X - center.X) <= c.V(2) and math.abs(cell.Y - center.Y) <= c.V(2) then
						H.Hurt(c, enemy, c.V(3), "Physical")
						count += 1
						break
					end
				end
			end
		end
		return count > 0
	end,
}

-- 조수 간만: `붕괴`를 3턴 차징 전에 발동하면(광속 붕괴의 바로 발동 포함) 곧바로 다시 차징 스택 1
M.Quasar_C_TidalSwing = {
	BeforeSkill = function(c: Card, info: any)
		local now = charge(c)
		local instant = now <= 0 and CardEffects.Has(c.Rt, "Quasar_E_LightspeedCollapse") ~= nil
		c.Mem.early = isSkill(info, "Collapse") and (instant or (now >= 1 and now - 1 < 3))
	end,
	AfterSkill = function(c: Card, info: any)
		if not c.Mem.early or not isSkill(info, "Collapse") or charge(c) > 0 then
			return false
		end
		c.Mem.early = false
		BattleStatus.AddStack(H.Status(c), R.CHARGE, 1, math.floor(Q(c.Rt, "ChargeCap", 4)))
		H.Log(c, "곧바로 다시 차징")
		return true
	end,
}

-- 낙하 연습: `낙하` 재사용 대기 −{1}턴(최소 1)
M.Quasar_C_FallPractice = {
	Rules = {
		InfallCooldown = function(c: Card, value: number): number
			return math.max(1, value - c.V(1))
		end,
	},
}

-- 외피: (반격이 아닌) `낙하`를 쓸 때 태우기 전 [중력] 1당 [보호막] +{1}
M.Quasar_C_Hull = {
	BeforeSkill = function(c: Card, info: any)
		local g = gravity(c)
		if not isSkill(info, "Infall") or info.Counter or g <= 0 then
			return false
		end
		H.Shield(c, g * c.V(1))
		return true
	end,
}

-- 견인: `붕괴`로 차징을 시작할 때 적 전체를 {1}칸 끌어온다(보스·여러 칸 적·묶인 적은 안 끌린다 — PullToward)
M.Quasar_C_Tow = {
	BeforeSkill = function(c: Card, info: any)
		if not startsCharge(c, info) then
			return false
		end
		local me, moved = H.Ally(c), 0
		for _, enemy in H.Enemies(c) do
			for _ = 1, c.V(1) do
				if not c.Rt.Env.PullToward(enemy, me) then
					break
				end
				moved += 1
			end
		end
		return moved > 0
	end,
}

-- 무거운 낙하: `낙하`(반격 포함) 피해량 +([질량] 100당 {1}%)
M.Quasar_C_Stagger = {
	BeforeSkill = function(c: Card, info: any)
		local steps = math.floor(mass(c) / 100)
		if not isSkill(info, "Infall") or steps <= 0 then
			return false
		end
		info.Bonus += steps * c.P(1)
		return true
	end,
}

-- 정지 질량: (반격이 아닌) `낙하`로 태운 [질량]의 {1}% 가 되돌아온다(질량 효율을 받지 않는다 — 키트가 먼저 태운 뒤)
M.Quasar_C_RestMass = {
	BeforeSkill = function(c: Card, info: any)
		c.Mem.before = if isSkill(info, "Infall") and not info.Counter then mass(c) else 0
	end,
	AfterSkill = function(c: Card, info: any)
		local back = math.floor((c.Mem.before or 0) * c.P(1))
		c.Mem.before = 0
		if not isSkill(info, "Infall") or info.Counter or back <= 0 then
			return false
		end
		local cap = math.floor(Q(c.Rt, "MassCap", ClassResources.Cap(R.MASS) or 1000))
		BattleStatus.AddStack(H.Status(c), R.MASS, back, cap)
		H.Log(c, string.format("질량 %d 되돌아옴", back))
		return true
	end,
}

-- 반사면: 초대질량이 발동하면 줄인 피해의 {1}%를 공격자에게
M.Quasar_C_MirrorFace = {
	Taken = function(c: Card, info: any)
		local passive = CardEffects.Has(c.Rt, "Quasar_Supermassive")
		local cut = passive and passive.Mem.cut or 0
		if cut > 0 and cut < 1 and info.Attacker and info.Attacker.Alive then
			local reduced = info.Damage * cut / (1 - cut)
			H.Hurt(c, info.Attacker, reduced * c.P(1), "Physical")
			return true
		end
		return false
	end,
}

-- 붙잡기: [끌림] 지속 +{1}턴
M.Quasar_C_Hold = {
	Rules = {
		PullTurns = function(c: Card, value: number): number
			return value + c.V(1)
		end,
	},
}

--[[
	여운: 낙하로 질량을 태울 때 소모한 [질량] {1}당 체력 {2}. 낙하가 모든 질량을 태우므로 쓰기 직전(BeforeSkill)의 질량을 센다.
]]
M.Quasar_C_Afterglow = {
	BeforeSkill = function(c: Card, info: any)
		local amount = mass(c)
		if isSkill(info, "Infall") and not info.Counter and amount > 0 then
			H.HealFlat(c, math.floor(amount / c.V(1)) * c.V(2))
			return true
		end
		return false
	end,
}

return M
end
