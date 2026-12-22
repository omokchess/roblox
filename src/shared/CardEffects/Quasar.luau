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

	축(CardAxes): 닻(Anchor, 질량) · 도발(Taunt, 버티기) · 차징(Charge) · 과부하(Overload, 특이점)
	자리: 강착(인접한 적)·끌림 — 앞에서 적을 끌어안는 탱커.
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

-- 붙어 선 적: 나와 적이 둘 다 중앙선 쪽(열 합 3 이하)이고 줄 차이 1 이하
local function adjacentEnemies(c: Card): { any }
	local mine = H.Cell(c)
	local list = {}
	if not mine then
		return list
	end
	for _, enemy in H.Enemies(c) do
		local cell = H.Cell(c, enemy)
		if cell and mine.X + cell.X <= 3 and math.abs(cell.Y - mine.Y) <= 1 then
			table.insert(list, enemy)
		end
	end
	return list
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

-- 질량 구간으로 본 특이점 단계(범위·타수) — 카드가 올린다(SingularityTier)
local function singularityTier(c: Card): number
	local spent = c.Mem.massBefore or 0
	local tier = if spent >= 900 then 3 elseif spent >= 600 then 2 else 1
	return math.max(tier, math.floor(Q(c.Rt, "SingularityTier", 0)))
end
local function rememberMass(c: Card, info: any)
	if isSkill(info, "Singularity") then
		c.Mem.massBefore = mass(c)
	end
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

--=== 필수 ===--

-- 거센 빛: 질량 획득 효율 −50%, 상한 {1}→{2}
M.Quasar_E_FierceLight = {
	Rules = {
		MassGain = function(_c: Card, value: number): number
			return value * 0.5
		end,
		MassCap = function(c: Card, _value: number): number
			return c.V(2)
		end,
	},
}

-- 블랙홀: 초대질량이 [끌림]·확률과 상관없이 늘 발동, 감소폭 {1}%, {2}% 확률로 완전 무효화
M.Quasar_E_BlackHole = {
	Rules = {
		SupermassiveAlways = function(_c: Card, _value: number): number
			return 1
		end,
		SupermassiveCut = function(c: Card, _value: number): number
			return c.P(1)
		end,
		SupermassiveNullify = function(c: Card, value: number): number
			return value + c.P(2)
		end,
	},
}

--[[
	사건의 지평선: 붕괴 차징 중에는 아군이 받는 피해를 대신 받는다(파티) — 그 피해는 {1}% 줄고 [질량]으로 바뀐다.
	솔로에서는 자기가 받는 피해에 그대로 걸린다: 차징 중 받는 피해 −{1}%, 받은 피해 1당 [질량] 1.
]]
M.Quasar_E_EventHorizon = {
	BeforeTaken = function(c: Card, info: any)
		if charge(c) > 0 then
			info.Mult *= 1 - c.P(1)
			return true
		end
		return false
	end,
	Taken = function(c: Card, info: any)
		if charge(c) > 0 then
			gainMass(c, math.floor(info.Damage))
		end
	end,
}

-- 광속 붕괴: 특이점이 늘 {1}단계로 나간다(범위·타수·보너스). 대신 쓴 뒤 [질량]을 전부 소모하고 {2}턴 동안 질량을 얻지 못한다.
M.Quasar_E_LightspeedCollapse = {
	Rules = {
		SingularityGrow = function(_c: Card, _value: number): number
			return 2 -- 3단계 범위·타수
		end,
		SingularityTier = function(c: Card, value: number): number
			return math.max(value, c.V(1))
		end,
		MassGain = function(c: Card, value: number): number
			local until_ = c.Mem.lock or 0
			return if H.State(c).Turn <= until_ then 0 else value
		end,
	},
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Singularity") then
			H.Spend(c, R.MASS, mass(c))
			c.Mem.lock = H.State(c).Turn + c.V(2)
			H.Log(c, string.format("질량을 모두 소모 — %d턴 동안 질량을 얻지 못한다", c.V(2)))
			return true
		end
		return false
	end,
}

--=== 희귀 ===--

-- 차징 방호: 붕괴 차징 중 받는 피해량 −{1}%
M.Quasar_R_ChargeGuard = {
	BeforeTaken = function(c: Card, info: any)
		if charge(c) > 0 then
			info.Mult *= 1 - c.P(1)
		end
	end,
}

-- 대신 짊어지기(파티): 아군을 대신 맞으면 질량 +{1}. 솔로에는 대신 맞을 아군이 없다.
M.Quasar_R_ShoulderIt = {
	Party = true,
	Guarded = function(c: Card)
		gainMass(c, c.V(1))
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

-- 강착: 턴 시작마다 붙어 선 적 하나당 질량 {1}
M.Quasar_R_Accretion = {
	TurnStart = function(c: Card)
		local count = #adjacentEnemies(c)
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

-- 제트: 특이점이 {1}단계로 나가면 맞은 적에게 [끌림] {2}턴
M.Quasar_R_Jet = {
	BeforeSkill = rememberMass,
	Hit = function(c: Card, info: any)
		if isSkill(info, "Singularity") and info.Target.Alive and singularityTier(c) >= c.V(1) then
			local extra = math.floor(Q(c.Rt, "PullTurns", BattleSkillEffects.PULL_TURNS)) - BattleSkillEffects.PULL_TURNS
			BattleSkillEffects.ApplyPull(info.Target.Status, c.V(2) + extra)
		end
	end,
}

-- 적색편이: [끌림]이 있는 적이 주는 피해량 −{1}%
M.Quasar_R_Redshift = {
	BeforeTaken = function(c: Card, info: any)
		if hasPull(info.Attacker) then
			info.Mult *= 1 - c.P(1)
		end
	end,
}

-- 고밀도: 질량 {1} 이상이면 받는 피해량 −{2}% 더
local function highDensity(c: Card)
	H.Clear(c)
	if mass(c) >= c.V(1) then
		H.Mod(c, "DamageTaken", -c.P(2), -1)
	end
end
M.Quasar_R_HighDensity = {
	BattleStart = highDensity,
	TurnStart = highDensity,
	Gain = highDensity,
	Spend = highDensity,
}

-- 반발(파티): 아군을 대신 맞은 뒤 다음 공격 +{1}%
M.Quasar_R_Recoil = {
	Party = true,
	Guarded = function(c: Card)
		c.Mem.primed = true
	end,
	BeforeSkill = function(c: Card, info: any)
		if c.Mem.primed and info.Skill.Damage > 0 then
			c.Mem.primed = false
			info.Bonus += c.P(1)
		end
	end,
}

-- 과충전: 붕괴를 3턴 차징하고 쓰면 사용 후 질량 +{1}
M.Quasar_R_Overcharge = {
	BeforeSkill = function(c: Card, info: any)
		c.Mem.fullCharge = isSkill(info, "Collapse") and charge(c) - 1 >= 3
	end,
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Collapse") and c.Mem.fullCharge then
			c.Mem.fullCharge = false
			gainMass(c, c.V(1))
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

-- 중력 압착: [끌림]이 있는 적을 맞히면 {1}% 확률로 1칸 더 끌어와 고정 피해 10
M.Quasar_C_GravityCrush = {
	Hit = function(c: Card, info: any)
		local target = info.Target
		if not target.Alive or not hasPull(target) or H.Rng(c) >= c.P(1) then
			return false
		end
		c.Rt.Env.Pull(1, { [target.Id] = true })
		H.Hurt(c, target, 10)
		return true
	end,
}

-- 씨앗 질량: 전투 시작 시 질량 {1}
M.Quasar_C_SeedMass = {
	BattleStart = function(c: Card)
		gainMass(c, c.V(1))
	end,
}

-- 흡수 / 방출: 피격 시 / 스킬로 피해를 줄 때 질량 {1}
M.Quasar_C_Absorb = {
	Taken = function(c: Card)
		gainMass(c, c.V(1))
		return true
	end,
}
M.Quasar_C_Emit = {
	AfterSkill = function(c: Card, info: any)
		if (info.Total or 0) > 0 then
			gainMass(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 덩치(파티): 붙어 선 적이 나를 노릴 확률 +{1}%. 솔로에서는 적이 늘 나를 노린다.
M.Quasar_C_Bulk = {
	Party = true,
}

-- 포식 질량: 처치하면 질량 {1}
M.Quasar_C_FeedMass = {
	Kill = function(c: Card)
		gainMass(c, c.V(1))
	end,
}

-- 고정: 붕괴 차징 중 받는 피해 −{1}%, 턴 시작마다 질량 {2}
M.Quasar_C_Planted = {
	BeforeTaken = function(c: Card, info: any)
		if charge(c) > 0 then
			info.Mult *= 1 - c.P(1)
		end
	end,
	TurnStart = function(c: Card)
		if charge(c) > 0 then
			gainMass(c, c.V(2))
			return true
		end
		return false
	end,
}

-- 광륜: 턴 시작 시 질량 250마다 보호막 {1}
M.Quasar_C_Halo = {
	TurnStart = function(c: Card)
		local amount = math.floor(mass(c) / 250) * c.V(1)
		if amount < 1 then
			return false
		end
		H.Shield(c, amount)
		return true
	end,
}

-- 냉각: 질량 {1} 이상에서 특이점을 쓰면 재사용 대기 {2}턴 더 감소
M.Quasar_C_Cooling = {
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Singularity") and mass(c) >= c.V(1) then
			local cooldowns = H.Ally(c).Cooldowns
			cooldowns.Singularity = math.max(0, (cooldowns.Singularity or 0) - c.V(2))
			return true
		end
		return false
	end,
}

-- 충격파: 특이점 {1}단계면 맞은 적 둘레 {2}칸의 다른 적에게 {3} 추가 피해
M.Quasar_C_Shockwave = {
	BeforeSkill = rememberMass,
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Singularity") or singularityTier(c) < c.V(1) then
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

-- 조수 간만: 붕괴를 3턴 차징 전에 발동하면, 그때까지의 차징 {1}턴당 질량 {2}
M.Quasar_C_TidalSwing = {
	BeforeSkill = function(c: Card, info: any)
		c.Mem.early = 0
		local turns = charge(c) - 1
		if isSkill(info, "Collapse") and turns >= 1 and turns < 3 then
			c.Mem.early = turns
		end
	end,
	AfterSkill = function(c: Card)
		if (c.Mem.early or 0) > 0 then
			gainMass(c, math.floor(c.Mem.early / c.V(1)) * c.V(2))
			c.Mem.early = 0
			return true
		end
		return false
	end,
}

-- 낙하 연습: 낙하로 처치하면 질량 {1}
M.Quasar_C_FallPractice = {
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Infall") and (info.Kills or 0) > 0 then
			gainMass(c, c.V(1))
			return true
		end
		return false
	end,
}

-- 외피: 전투 시작 시 최대 체력 {1}% 보호막
M.Quasar_C_Hull = {
	BattleStart = function(c: Card)
		H.Shield(c, H.Ally(c).MaxHealth * c.P(1))
	end,
}

-- 견인: 차징을 시작한 턴에도 적이 {1}칸 끌려온다
M.Quasar_C_Tow = {
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Collapse") and charge(c) > 0 then
			c.Rt.Env.Pull(c.V(1))
			return true
		end
		return false
	end,
}

-- 휘청임: 특이점을 맞은 적은 {1}턴 동안 주는 피해 −{2}%
M.Quasar_C_Stagger = {
	Hit = function(c: Card, info: any)
		if isSkill(info, "Singularity") and info.Target.Alive then
			H.ModOn(c, info.Target, "DamageDealt", -c.P(2), c.V(1))
		end
	end,
}

-- 정지 질량: 이동하지 않은 턴에는 질량 {1}
M.Quasar_C_RestMass = {
	TurnEnd = function(c: Card, info: any)
		if not info.Moved then
			gainMass(c, c.V(1))
			return true
		end
		return false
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
