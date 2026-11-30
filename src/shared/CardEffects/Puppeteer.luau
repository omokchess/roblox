--!strict
--[[
	퍼펫티어 — 직업 키트·패시브 셋·카드 33장(필수 3 · 희귀 10 · 일반 20)의 전투 효과 (2026-11-29, `직업사양_플로리스트_퍼펫티어.md`).

	키트(Puppeteer_Kit): [실] 스택당 파티 가하는 피해량 +10%·받는 피해량 −10%(퍼펫티어 자신은 「성사」가 신앙심으로 바꾼다) · 최대 체력 질의(MaxHealthRatio) ·
	실이 가득하면(지정할 마리오네트 자리가 없으면) 스킬 기본 피해량 +1씩.
	패시브 셋(Puppeteer_Actor · _Gap · _Sacred): ClassPassives 의 Id 와 같다. 배우 선택·간극·성사의 실제 판정은 엔진(GridBattle.PickActor · ResolveEnemyPhase ·
	BattleStatus.DefenseToFaith)이 한다 — 여기는 "늘 가진 카드"로 배선만 한다.
	카드 훅은 퍼펫티어의 카드 실행기로 엔진이 쏜다(GridBattle "퍼펫티어" 절 머리말의 목록). 퍼펫 페널티 따위 수치는 규칙 질의(Rules)로 엔진이 읽는다.
	축(CardAxes): 실(Chain) · 꼭두각시(Mark) · 퍼펫(Construct) · 신앙(Faith)
]]

local BattleSkillEffects = require(script.Parent.Parent.BattleSkillEffects)
local BattleStatus = require(script.Parent.Parent.BattleStatus)
local ClassResources = require(script.Parent.Parent.ClassResources)
local GroggyGauge = require(script.Parent.Parent.GroggyGauge)

local R = ClassResources

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H

local function turn(c: Card): number
	return H.State(c).Turn
end

local function thread(c: Card): number
	return H.Stack(c, R.THREAD)
end

local function puppets(c: Card): { any }
	return c.Rt.Env.Puppets()
end

local function marionettes(c: Card): { any }
	return c.Rt.Env.Marionettes()
end

local function rngOf(c: Card): () -> number
	return function()
		return H.Rng(c)
	end
end

local function shieldTo(unit: any, amount: number)
	BattleStatus.AddShield(unit.Status, math.floor(amount * BattleStatus.BuffScale(unit.Status)))
end

local function addFaith(c: Card, amount: number)
	local ally = H.Ally(c)
	ally.Faith = (ally.Faith or 0) + math.floor(amount)
end

-- 턴마다 풀리는 합계 한도(바늘땀): 이번 턴에 더 쓸 수 있는 몫만 돌려주고 쓴 것으로 센다
local function budget(c: Card, key: string, limit: number, want: number): number
	local mem = c.Mem
	if mem[key .. "Turn"] ~= turn(c) then
		mem[key .. "Turn"], mem[key .. "Sum"] = turn(c), 0
	end
	local give = math.max(0, math.min(want, limit - mem[key .. "Sum"]))
	mem[key .. "Sum"] += give
	return give
end

local function healPct(c: Card, unit: any, ratio: number): number
	return c.Rt.Env.Heal(unit, math.floor(unit.MaxHealth * ratio))
end

--[[
	최대 체력 보정(질의 MaxHealthRatio — 덧칠한 유약·손끝 굳은살·세 번째 줄): 기본 최대 체력에 비율을 곱한 몫을 얹는다.
	이미 얹은 몫(Mem.hpApplied)을 빼고 새로 맞춘다 — 늘어난 몫은 현재 체력도 같이 늘리고, 줄어들면 현재 체력을 새 최대 아래로 깎는다.
]]
local function syncHealth(c: Card)
	local ally = H.Ally(c)
	local ratio = CardEffects.Query(c.Rt, "MaxHealthRatio", 0)
	local applied = c.Mem.hpApplied or 0
	local base = ally.MaxHealth - applied
	local want = math.floor(base * ratio)
	local delta = want - applied
	if delta ~= 0 then
		ally.MaxHealth = math.max(1, ally.MaxHealth + delta)
		if delta > 0 then
			ally.Health = math.min(ally.MaxHealth, ally.Health + delta)
		else
			ally.Health = math.min(ally.Health, ally.MaxHealth)
		end
		c.Mem.hpApplied = want
	end
end

-- [실] 스택당 파티(퍼펫 포함) 가하는 피해량·방어력 +10%(+신앙의 실). 받는 버프 효율을 곱한다. 퍼펫티어의 방어는 「성사」가 신앙심으로 바꾼다
local function syncThread(c: Card)
	local count = thread(c)
	local per = 0.1 + CardEffects.Query(c.Rt, "ThreadBonus", 0)
	local units = {}
	for _, member in H.Allies(c) do
		table.insert(units, member)
	end
	for _, puppet in puppets(c) do
		table.insert(units, puppet)
	end
	for _, unit in units do
		BattleStatus.RemoveBySource(unit.Status, "실 - 공격")
		BattleStatus.RemoveBySource(unit.Status, "실 - 방어")
		if count > 0 and unit.Alive then
			local scale = BattleStatus.BuffScale(unit.Status)
			BattleStatus.AddModifier(unit.Status, "DamageDealt", per * count * scale, -1, "실 - 공격")
			BattleStatus.AddModifier(unit.Status, "DamageTaken", -per * count * scale, -1, "실 - 방어")
		end
	end
end

-- 인형의 박수: 필드의 퍼펫당 아군 피해량·명중률 +x%
local function syncApplause(c: Card)
	local count = #puppets(c)
	for _, member in H.Allies(c) do
		BattleStatus.RemoveBySource(member.Status, "박수")
		if count > 0 then
			local value = c.P(1) * count * BattleStatus.BuffScale(member.Status)
			BattleStatus.AddModifier(member.Status, "DamageDealt", value, -1, "박수")
			BattleStatus.AddModifier(member.Status, "Accuracy", value, -1, "박수")
		end
	end
end

local M: { [string]: any } = {}

--=== 키트 ===--

local function kitSync(c: Card)
	H.Status(c).DefenseToFaith = true -- 「성사(聖糸)」
	syncHealth(c)
	syncThread(c)
end

M.Puppeteer_Kit = {
	BattleStart = function(c: Card)
		kitSync(c)
	end,
	TurnStart = function(c: Card)
		kitSync(c)
		return false
	end,
	AfterSkill = function(c: Card, _info: any)
		kitSync(c)
	end,
	-- [실]이 가득하면(지정할 마리오네트 자리가 없으면) 스킬 기본 피해량 +1씩(사양 실). 퍼펫티어 자신의 피해 스킬만
	BeforeSkill = function(c: Card, info: any)
		local skill = info.Skill
		if skill and skill.Damage > 0 and thread(c) > 0 and c.Rt.Env.Ally().ClassId == "Puppeteer" then
			local tools = c.Rt.Env
			if tools.ActorFull and tools.ActorFull() then
				info.Flat += thread(c)
			end
		end
	end,
}

--=== 패시브 ===--

-- 배우 선택 · 간극 · 성사: 판정은 엔진. 늘 가진 카드로 배선만 한다
M.Puppeteer_Actor = {}
M.Puppeteer_Gap = {}
M.Puppeteer_Sacred = {
	BattleStart = function(c: Card)
		H.Status(c).DefenseToFaith = true
	end,
}

--=== 필수 (3) ===--

M.Puppeteer_E_Mass = {
	Rules = {
		MimicNeed = function(_c: Card, value: number): number
			return math.min(value, 2)
		end,
		MimicCooldown = function(_c: Card, _value: number): number
			return 2
		end,
		PuppetsPerMimic = function(_c: Card, _value: number): number
			return 2
		end,
		PuppetCut = function(_c: Card, _value: number): number
			return 0.8
		end,
		PuppetCap = function(_c: Card, _value: number): number
			return 4
		end,
	},
}

M.Puppeteer_E_Masterpiece = {
	Rules = {
		MimicCooldown = function(_c: Card, _value: number): number
			return 10
		end,
		PuppetCap = function(_c: Card, _value: number): number
			return 1
		end,
		PuppetPenalty = function(_c: Card, _value: number): number
			return 0
		end,
		PuppetHealthMul = function(_c: Card, value: number): number
			return value + 0.5
		end,
		-- 공격력 +50% 는 본뜬 대상 코스트 3 이하일 때만(엔진 spawnPuppet 이 코스트를 본다 — 사양 4-8 ①)
		PuppetAttackBonus = function(_c: Card, value: number): number
			return value + 0.5
		end,
		PuppetBleed = function(_c: Card, _value: number): number
			return 2
		end,
	},
}

M.Puppeteer_E_Glaze = {
	Rules = {
		MaxHealthRatio = function(c: Card, value: number): number
			return value + c.P(1)
		end,
	},
	TurnStart = function(c: Card)
		-- [마리오네트]가 있는 동안(= [퍼펫티어]) 매 턴 시작 [보호막]
		if H.Stack(c, R.PUPPETEER) > 0 then
			shieldTo(H.Ally(c), H.Ally(c).MaxHealth * c.P(2))
		end
		return false
	end,
}

--=== 일반 (20) ===--

M.Puppeteer_C_Prayer = {
	PuppeteerGain = function(c: Card, _info: any)
		addFaith(c, c.V(1))
	end,
}

M.Puppeteer_C_Stitch = {
	Status = function(c: Card, info: any)
		if info.Kind ~= "Bleed" or not CardEffects.PerTurn(c, "stitch", c.V(2)) then
			return
		end
		for _, puppet in puppets(c) do
			healPct(c, puppet, c.P(1))
		end
		for _, unit in marionettes(c) do
			healPct(c, unit, c.P(1))
		end
	end,
}

M.Puppeteer_C_Price = {
	MarionetteReturned = function(c: Card, info: any)
		addFaith(c, (info.Damage or 0) * c.P(1))
	end,
}

M.Puppeteer_C_CurseDoll = {
	Hit = function(c: Card, info: any)
		if info.Attr == "Curse" and info.Target and info.Target.Alive then
			BattleStatus.RemoveBySource(info.Target.Status, "저주 인형")
			BattleStatus.AddModifier(info.Target.Status, "DamageTaken", c.P(1), 2, "저주 인형", "Curse")
		end
	end,
}

M.Puppeteer_C_TunedString = {
	MarionetteSkill = function(c: Card, _info: any)
		addFaith(c, c.V(1))
	end,
}

M.Puppeteer_C_Stage = {
	ActorPicked = function(c: Card, info: any)
		shieldTo(info.Unit, c.V(1))
	end,
}

M.Puppeteer_C_Understudy = {
	PuppetSummoned = function(c: Card, info: any)
		info.Puppet.Taunt = math.min(20, info.Puppet.Taunt + c.V(1))
	end,
}

M.Puppeteer_C_Stuffing = {
	PuppetSummoned = function(c: Card, info: any)
		local source = info.Source
		local max = if source.Marionette then source.Marionette.PriorMax else source.MaxHealth
		shieldTo(info.Puppet, max * c.P(1))
	end,
}

M.Puppeteer_C_Stitching = {
	Hit = function(c: Card, info: any)
		local target = info.Target
		if not target or target.Status.Bleed <= 0 then
			return
		end
		local list = marionettes(c)
		if #list == 0 then
			return
		end
		local give = budget(c, "needle", c.V(2), c.V(1))
		if give <= 0 then
			return
		end
		for _, unit in list do
			c.Rt.Env.Heal(unit, give)
		end
	end,
}

M.Puppeteer_C_Untied = {
	Released = function(c: Card, info: any)
		local unit = info.Unit
		for _ = 1, c.V(1) do
			BattleSkillEffects.RemoveOneDebuff(unit.Status, rngOf(c))
		end
		shieldTo(unit, c.V(2))
	end,
}

M.Puppeteer_C_Curtain = {
	Rules = {
		ReturnHurtRatio = function(c: Card, _value: number): number
			return c.P(1)
		end,
	},
}

M.Puppeteer_C_Encore = {
	Rules = {
		RevelHeal = function(c: Card, _value: number): number
			return c.P(1)
		end,
	},
}

M.Puppeteer_C_Wrap = {
	Pulled = function(c: Card, info: any)
		local target = info.Target
		if target and target.Alive then
			BattleSkillEffects.TryBind(target.Status)
			GroggyGauge.Add(target.Groggy, c.V(1))
		end
	end,
}

M.Puppeteer_C_Callus = {
	Rules = {
		MaxHealthRatio = function(c: Card, value: number): number
			return value + c.P(1) * thread(c)
		end,
	},
}

M.Puppeteer_C_Tears = {
	PuppetFell = function(c: Card, _info: any)
		for _, member in H.Allies(c) do
			c.Rt.Env.Heal(member, c.V(1))
		end
	end,
}

-- 퍼펫 패시브·스킬 발동 확률: 엔진에 확률 판정 자리가 없어(퍼펫은 정해진 번호의 스킬을 그대로 쓴다) 질의만 둔다 — 보류
M.Puppeteer_C_Trace = {
	Rules = {
		PuppetProc = function(c: Card, _value: number): number
			return c.P(1)
		end,
	},
}

M.Puppeteer_C_ThinThread = {
	Rules = {
		MarionetteCut = function(c: Card, _value: number): number
			return c.P(1)
		end,
	},
}

M.Puppeteer_C_NameTag = {
	MasteryAdded = function(c: Card, _info: any)
		for _, member in H.Allies(c) do
			shieldTo(member, c.V(1))
		end
	end,
}

M.Puppeteer_C_TornStage = {
	BeforeSkill = function(c: Card, info: any)
		local skill = info.Skill
		if skill and (skill.Id == "ThreadInstinct" or skill.Id == "Constrict") then
			info.Bonus += c.P(1)
		end
	end,
	AfterSkill = function(c: Card, info: any)
		local skill = info.Skill
		if skill and (skill.Id == "ThreadInstinct" or skill.Id == "Constrict") then
			BattleStatus.AddBleed(H.Status(c), c.V(2))
		end
	end,
}

M.Puppeteer_C_BloodThread = {
	BattleStart = function(c: Card)
		BattleStatus.RemoveBySource(H.Status(c), "카드:Puppeteer_C_BloodThread")
		H.Mod(c, "HealTaken", -c.P(1), -1)
	end,
	-- 거는 [출혈] +1: 적에게 출혈이 새로 걸렸을 때 하나 더(이 훅은 앞뒤 비교라 다시 부르지 않는다)
	Status = function(_c: Card, info: any)
		if info.Kind == "Bleed" and info.Target and info.Target.Alive then
			BattleStatus.AddBleed(info.Target.Status, 1)
		end
	end,
}

--=== 희귀 (10) ===--

M.Puppeteer_R_Applause = {
	TurnStart = function(c: Card)
		syncApplause(c)
		return false
	end,
	AfterSkill = function(c: Card, _info: any)
		syncApplause(c)
	end,
	PuppetSummoned = function(c: Card, _info: any)
		syncApplause(c)
	end,
	PuppetFell = function(c: Card, _info: any)
		syncApplause(c)
	end,
}

M.Puppeteer_R_Padding = {
	-- 모조를 쓸 때마다 퍼펫 최대 체력 +x%(최대 50%) — 퍼펫을 세우기 전에 올린다
	Mimic = function(c: Card, _info: any)
		c.Mem.bonus = math.min(0.5, (c.Mem.bonus or 0) + c.P(1))
	end,
	Rules = {
		PuppetHealthMul = function(c: Card, value: number): number
			return value + (c.Mem.bonus or 0)
		end,
	},
}

M.Puppeteer_R_SpinningNight = {
	BattleStart = function(c: Card)
		BattleStatus.AddStack(H.Status(c), R.THREAD, 1, math.floor(CardEffects.Query(c.Rt, "ThreadCap", 2)))
	end,
}

M.Puppeteer_R_NoUnderstudy = {
	-- 전투당 1회, 자신이 치명 피해를 받으면 퍼펫 하나가 대신 무너지고 자신은 체력 x% 로 버틴다(퍼펫이 없으면 안 됨)
	Lethal = function(c: Card, save: any)
		local list = puppets(c)
		if #list == 0 or not H.PerBattle(c, "understudy", 1) then
			return
		end
		local puppet = list[1]
		c.Rt.Env.Damage(puppet, puppet.Health + puppet.MaxHealth, "True", true)
		save.Cancel = true
		save.Health = math.max(1, math.floor(H.Ally(c).MaxHealth * c.P(1)))
		H.Log(c, "퍼펫이 대신 무너졌다")
	end,
}

M.Puppeteer_R_Bond = {
	Rules = {
		StunIgnore = function(c: Card, _value: number): number
			return c.V(1)
		end,
		StunShare = function(_c: Card, _value: number): number
			return 1
		end,
	},
}

M.Puppeteer_R_Crumble = {
	-- 마리오네트가 되돌아올 때 그 아군 행의 적 전체에 [출혈] x, 그로기 +10%
	MarionetteReturned = function(c: Card, info: any)
		local cell = H.Cell(c, info.Unit)
		if not cell then
			return
		end
		for _, enemy in H.Enemies(c) do
			local other = H.Cell(c, enemy)
			if other and other.Y == cell.Y then
				BattleStatus.AddBleed(enemy.Status, c.V(1))
				GroggyGauge.Add(enemy.Groggy, 10)
			end
		end
	end,
}

M.Puppeteer_R_FaithThread = {
	Rules = {
		ThreadBonus = function(c: Card, value: number): number
			local steps = math.floor((H.Ally(c).Faith or 0) / math.max(1, c.V(1)))
			return value + math.min(c.P(2), steps / 100)
		end,
	},
}

M.Puppeteer_R_SecondDebut = {
	Rules = {
		MarionetteStart = function(c: Card, _value: number): number
			return c.V(1)
		end,
	},
}

M.Puppeteer_R_PerfectCopy = {
	Rules = {
		PuppetCut = function(c: Card, value: number): number
			return value - (0.5 - c.P(1))
		end,
	},
	-- 퍼펫이 쓰러지면 자신 최대 체력 x% 피해(이걸로 죽을 수 있다)
	PuppetFell = function(c: Card, _info: any)
		local ally = H.Ally(c)
		if ally.Alive then
			c.Rt.Env.Damage(ally, math.floor(ally.MaxHealth * c.P(2)), "True", true)
		end
	end,
}

M.Puppeteer_R_ThirdString = {
	Rules = {
		ThreadCap = function(_c: Card, _value: number): number
			return 3
		end,
		MarionetteCap = function(_c: Card, _value: number): number
			return 3
		end,
		MaxHealthRatio = function(c: Card, value: number): number
			return value - c.P(1) * thread(c)
		end,
	},
}

return M
end
