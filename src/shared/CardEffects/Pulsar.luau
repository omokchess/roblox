--!strict
--[[
	펄서 — 직업 키트·패시브·카드 34장의 전투 효과. (CardEffects 2판, 2026-09-28)

	키트(Pulsar_Kit)
	  2026-12-20 사용자 리메이크. 흐름: 섬광([공명] 1 → 자전이 [자기장]) → 자기권·맞기로 [공명] 3 → 수렴 3발.
	  [공명] 상한 3(임계 자속 +), 턴이 지나도 줄지 않는다. 1당 가하는 피해 +20%(BattleStatus.DealtTerms). 수렴이 전부 쓴다(플라이휠은 남긴다).
	  반격 = [자기장]을 두른 아군이 맞을 때 [공명]을 쓰지 않고 나가는 수렴 첫 발(GridBattle fieldStruck). 스킬 훅의 정보에 Counter = true.
	  [감극] 지속(보정값 "감극")이 끝나면 스택도 비운다(고정 극이 붙잡는다).
	  [자기장]이 끝나면 `FieldEnd` 훅을 쏜다(재충전·방출 조율·여광).
	  아군 명중률(불완전한 빛)이 깎였으면 그만큼 스킬이 빗나간다.

	축(CardAxes): 결계(Ward, 자기장·반격) · 연쇄(Chain, 감극) · 연사(Volley, 공명·수렴) · 비호(Aegis, 섬광·아군)
	자리: 정지장(서 있기)·반격 — 제자리에서 맞받아치는 후열 포대. 수렴(원거리)은 뒤에서도 닿는다.
]]

local BattleSkillEffects = require(script.Parent.Parent.BattleSkillEffects)
local BattleSkills = require(script.Parent.Parent.BattleSkills)
local BattleStatus = require(script.Parent.Parent.BattleStatus)
local ClassResources = require(script.Parent.Parent.ClassResources)

local R = ClassResources

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H
local Q = CardEffects.Query

local function isSkill(info: any, id: string): boolean
	return info.Skill ~= nil and info.Skill.Id == id
end

local function hasField(c: Card): boolean
	return BattleSkillEffects.HasField(H.Status(c))
end

local function resonate(c: Card): number
	return H.Stack(c, R.RESONATE)
end

local function depolarOf(unit: any): number
	return BattleStatus.Stack(unit.Status, R.DEPOLAR)
end

local function applyDepolar(c: Card, unit: any, amount: number)
	BattleSkillEffects.ApplyDepolar(unit.Status, amount, math.floor(Q(c.Rt, "DepolarTurns", 2)), Q(c.Rt, "DepolarPer", 0.15))
end

local function shiftField(c: Card, delta: number)
	BattleSkillEffects.ShiftField(H.Status(c), delta)
end

local function near(c: Card, from: any, radius: number): { any }
	local center = H.Cell(c, from)
	local list = {}
	if not center then
		return list
	end
	for _, enemy in H.Enemies(c) do
		local cell = H.Cell(c, enemy)
		if enemy ~= from and cell and math.abs(cell.X - center.X) <= radius and math.abs(cell.Y - center.Y) <= radius then
			table.insert(list, enemy)
		end
	end
	return list
end

local M: { [string]: any } = {}

--=== 키트 ===--

M.Pulsar_Kit = {
	TurnStart = function(c: Card)
		-- 지속이 끝난 감극은 스택도 비운다
		for _, enemy in H.Enemies(c) do
			if depolarOf(enemy) > 0 then
				local alive = false
				for _, modifier in enemy.Status.Modifiers do
					if modifier.Source == "감극" then
						alive = true
					end
				end
				if not alive then
					BattleStatus.SpendAll(enemy.Status, R.DEPOLAR)
				end
			end
		end
		-- 자기장이 끝났으면 카드에 알린다
		local now = hasField(c)
		if c.Mem.field and not now then
			BattleStatus.SpendAll(H.Status(c), R.FIELD)
			CardEffects.Fire(c.Rt, "FieldEnd", {})
		end
		c.Mem.field = now
	end,
	TurnEnd = function(c: Card)
		c.Mem.field = c.Mem.field or hasField(c)
	end,
	BeforeSkill = function(c: Card, info: any)
		-- 아군 명중률(불완전한 빛): 깎인 만큼 빗나간다
		local accuracy = BattleStatus.Total(H.Status(c), "Accuracy")
		if accuracy < 0 and (info.Skill.Damage or 0) > 0 and H.Rng(c) < -accuracy then
			info.Mult = 0
			H.Log(c, "빗나갔다")
		end
	end,
}

--=== 패시브 ===--

-- 별들의 등대: 전투 시작 시 아군 전체 주는 피해 +20%, 2턴. 그동안 아군이 적을 잡으면 공명 1 (등대 증폭·점등이 고친다)
M.Pulsar_Beacon = {
	BattleStart = function(c: Card)
		local bonus = Q(c.Rt, "BeaconBonus", 0.2)
		local turns = math.floor(Q(c.Rt, "BeaconTurns", 2))
		local shield = Q(c.Rt, "BeaconShield", 0)
		for _, ally in H.Allies(c) do
			H.ModOn(c, ally, "DamageDealt", bonus, turns)
			if shield > 0 then
				BattleStatus.AddShield(ally.Status, math.floor(shield))
			end
		end
	end,
	AllyKill = function(c: Card)
		if H.State(c).Turn <= math.floor(Q(c.Rt, "BeaconTurns", 2)) then
			H.Gain(c, R.RESONATE, 1)
		end
	end,
}

-- 중성자: 매 턴 도발 3 (파티에서 적이 나를 노린다. 솔로에서는 적이 늘 나를 노린다)
M.Pulsar_Neutron = {
	TurnStart = function(c: Card)
		local ally = H.Ally(c)
		ally.Taunt = math.max(ally.Taunt, 3)
	end,
}

-- 자전: [자기장]이 있으면 스테미나 회복 +20%. [자기장] 없이 [공명]을 얻으면 [자기장] 1, 3턴 주는 피해 +15%
M.Pulsar_Spin = {
	TurnEnd = function(c: Card)
		H.Clear(c)
		if hasField(c) then
			H.Mod(c, "StaminaGain", 0.2, 2) -- 보정값은 턴 끝에 1 줄어든 다음 회복이 본다
		end
	end,
	Gain = function(c: Card, id: string)
		if id == R.RESONATE and not hasField(c) then
			BattleSkillEffects.ApplyField(H.Status(c), BattleSkillEffects.FIELD_TURNS)
			H.Clear(c, "kick")
			H.Mod(c, "DamageDealt", 0.15, BattleSkillEffects.FIELD_TURNS, "kick")
			H.Log(c, "자기장을 두른다")
		end
	end,
}

--=== 필수 ===--

--[[
	불완전한 빛: 수렴이 늘 공명 {1}을 쓴 것처럼 나가고, 쓸 때마다 +{2}% (최대 {3}번).
	대신 쓸 때마다 자신의 명중률 −{4}% 영구. 반격은 세지 않는다.
]]
M.Pulsar_E_ImperfectLight = {
	Rules = {
		ConvergeShots = function(c: Card, _value: number): number
			return c.V(1)
		end,
	},
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Converge") and not info.Counter then
			info.Bonus += math.min(c.Mem.uses or 0, c.V(3)) * c.P(2)
		end
	end,
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Converge") and not info.Counter then
			c.Mem.uses = (c.Mem.uses or 0) + 1
			H.Mod(c, "Accuracy", -c.P(4), -1, tostring(c.Mem.uses))
		end
	end,
}

-- 핵파스타: 자기장 {1}턴, 반격 +{2}%, 감극 중첩당 ×{3}
M.Pulsar_E_NuclearPasta = {
	Rules = {
		FieldTurns = function(c: Card, value: number): number
			return value - 3 + c.V(1)
		end,
		DepolarPer = function(c: Card, value: number): number
			return value * c.V(3)
		end,
	},
	BeforeSkill = function(c: Card, info: any)
		if info.Counter then
			info.Bonus += c.P(2)
		end
	end,
}

-- 열화된 초신성: 섬광 명중률 −{1}%, 화상 {2} 더. 섬광을 쓰면 아군 전체 피해 +{3}% {4}턴
M.Pulsar_E_DimSupernova = {
	Rules = {
		FlareBurn = function(c: Card, value: number): number
			return value + c.V(2)
		end,
		FlareAccuracy = function(c: Card, value: number): number
			return value - 0.3 + c.P(1)
		end,
	},
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Flare") then
			for _, ally in H.Allies(c) do
				H.ModOn(c, ally, "DamageDealt", c.P(3), c.V(4))
			end
			return true
		end
		return false
	end,
}

-- 정지 궤도(파티): 자기장이 다른 아군에게(펄서가 대신 반격), 반격 ×{1}, 자기권 재사용 대기 {2}턴
M.Pulsar_E_Geostationary = {
	Party = true,
	Rules = {
		FieldOnOther = function(_c: Card, _value: number): number
			return 1
		end,
	},
	BeforeSkill = function(c: Card, info: any)
		if info.Counter then
			info.Mult *= c.V(1)
		end
	end,
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Magnetosphere") then
			H.Ally(c).Cooldowns.Magnetosphere = c.V(2)
		end
	end,
}

--=== 희귀 ===--

-- 임계 자속: 자기장 동안 공명 상한 +{1}. 공명이 상한이면 자기장 +{2}턴(턴마다 한 번)
M.Pulsar_R_CriticalFlux = {
	Rules = {
		ResonateCap = function(c: Card, value: number): number
			return if hasField(c) then value + c.V(1) else value
		end,
	},
	Gain = function(c: Card, id: string)
		if id == R.RESONATE and hasField(c) and resonate(c) >= Q(c.Rt, "ResonateCap", 3) and H.PerTurn(c, "extend", 1) then
			shiftField(c, c.V(2))
			H.Log(c, "자기장이 길어진다")
			return true
		end
		return false
	end,
}

-- 고정 극: 섬광을 맞은 적은 {1}턴 동안 감극을 잃지 않는다
M.Pulsar_R_Lock = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Flare") then
			return
		end
		c.Mem.locked = c.Mem.locked or {}
		local turn = H.State(c).Turn
		for _, enemy in H.Enemies(c) do
			c.Mem.locked[enemy.Id] = turn + c.V(1)
		end
	end,
	TurnStart = function(c: Card, turn: number)
		for _, enemy in H.Enemies(c) do
			local untilTurn = c.Mem.locked and c.Mem.locked[enemy.Id]
			if untilTurn and turn <= untilTurn and depolarOf(enemy) > 0 then
				applyDepolar(c, enemy, 0)
			end
		end
	end,
}

-- 유도: 자기장 동안 수렴의 첫 발이 감극을 {1} 더
M.Pulsar_R_Induction = {
	Rules = {
		ConvergeDepolarBonus = function(c: Card, value: number): number
			return if hasField(c) then value + c.V(1) else value
		end,
	},
}

-- 방전: 반격 피해가 인접한 적에게도 {1}%
M.Pulsar_R_Arc = {
	-- 쓰러지면 칸이 비므로 쏘기 전에 둘레를 적어 둔다
	BeforeSkill = function(c: Card, info: any)
		c.Mem.near = if info.Counter then near(c, info.Targets[1], 1) else nil
	end,
	AfterSkill = function(c: Card, info: any)
		if not info.Counter or info.Total <= 0 then
			return false
		end
		for _, enemy in c.Mem.near do
			if enemy.Alive then
				H.Hurt(c, enemy, info.Total * c.P(1), "Physical")
			end
		end
		return #c.Mem.near > 0
	end,
}

-- 플라이휠: 수렴을 써도 공명이 {1} 남는다
M.Pulsar_R_Flywheel = {
	Rules = {
		ResonateFloor = function(c: Card, value: number): number
			return math.max(value, c.V(1))
		end,
	},
}

-- 등대 증폭: 별들의 등대 +{1}% → +{2}%, {3}턴 더
M.Pulsar_R_Beacon = {
	Rules = {
		BeaconBonus = function(c: Card, value: number): number
			return value - c.P(1) + c.P(2)
		end,
		BeaconTurns = function(c: Card, value: number): number
			return value + c.V(3)
		end,
	},
}

-- 재충전: 자기장이 끝날 때 재사용 대기 {1}턴 감소
M.Pulsar_R_Recharge = {
	FieldEnd = function(c: Card)
		for id, left in H.Ally(c).Cooldowns do
			H.Ally(c).Cooldowns[id] = math.max(0, left - c.V(1))
		end
		return true
	end,
}

-- 정밀 조율: [감극]이 있는 대상에게 수렴 피해 +{1}%
-- (2026-11-08 QTE 삭제 — 옛 '수렴 QTE 성공 보너스'. Id 는 저장 키라 그대로)
M.Pulsar_R_QteMastery = {
	Rules = {
		ConvergeBonus = function(c: Card, value: number): number
			return value + c.P(1)
		end,
	},
}

-- 접지: 감극 {1}중첩인 적에게 피해 +{2}%
M.Pulsar_R_Grounding = {
	BeforeHit = function(c: Card, info: any)
		if depolarOf(info.Target) >= c.V(1) then
			info.Bonus += c.P(2)
		end
	end,
}

-- 차폐(2026-10-09 그로기 삭제로 변경): 자기장 동안 받는 피해 −{1}%. 가드·패링 없이 맞을 때마다 자기장 −{2}턴(2026-11-08 글만 '방어에 실패해' → '가드를 쓰지 않고')
M.Pulsar_R_Shroud = {
	BeforeTaken = function(c: Card, info: any)
		if hasField(c) then
			info.Mult *= 1 - c.P(1)
		end
	end,
	Defend = function(c: Card, info: any)
		if hasField(c) and info.Grade == "Fail" and c.V(2) > 0 then
			shiftField(c, -c.V(2))
		end
	end,
}

--=== 일반 ===--

-- 반사 강화: 반격 기본 피해 +{1}
M.Pulsar_C_ReflectUp = {
	BeforeSkill = function(c: Card, info: any)
		if info.Counter then
			info.Flat += c.V(1)
		end
	end,
}

-- 감극 활용: 감극 3중첩인 적을 맞히면 감극을 터뜨려 중첩 × 6 고정 피해(2026-10-28 리메 — 옛 감극 1중첩당 피해 +3%)
M.Pulsar_C_DepolarDamage = {
	Hit = function(c: Card, info: any)
		local target = info.Target
		local stacks = depolarOf(target)
		if not target.Alive or stacks < 3 then
			return false
		end
		BattleStatus.SpendAll(target.Status, R.DEPOLAR)
		H.Hurt(c, target, stacks * c.V(1))
		H.Log(c, "감극 활용 — 극이 터졌다")
		return true
	end,
}

-- 회전: 자기장이 있으면 턴 끝에 스테미나 +{1}
M.Pulsar_C_Spin = {
	TurnEnd = function(c: Card)
		if hasField(c) then
			local ally = H.Ally(c)
			ally.Stamina = math.min(ally.MaxStamina, ally.Stamina + c.V(1))
		end
	end,
}

-- 궤도: 수렴을 쓴 다음 턴에는 스킬 스테미나 −{1}%
M.Pulsar_C_Orbit = {
	Rules = {
		StaminaCost = function(c: Card, value: number): number
			return if c.Mem.turn == H.State(c).Turn then value * (1 - c.P(1)) else value
		end,
	},
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Converge") and not info.Counter then
			c.Mem.turn = H.State(c).Turn + 1
		end
	end,
}

-- 잔광: 섬광이 {1} 피해도 준다
M.Pulsar_C_Afterglow = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Flare") then
			return false
		end
		for _, unit in c.Mem.targets or {} do
			if unit.Alive then
				H.Hurt(c, unit, c.V(1), "Physical")
			end
		end
		c.Mem.targets = nil
		return true
	end,
	-- 섬광은 피해 0 스킬이라 Hits 가 비어 있다 — 맞은 적은 BeforeSkill 의 Targets 로 센다
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Flare") then
			c.Mem.targets = info.Targets
		end
	end,
}

-- 인력: 자기장 중 공격받으면 35% 확률로 공격한 적에게 감극 1(2026-10-28 리메 — 옛 파티 전용 — 중성자 표적 확률 +8%(솔로에서 효과 없음))
M.Pulsar_C_Attraction = {
	Defend = function(c: Card, info: any)
		local attacker = info.Attacker
		if hasField(c) and attacker and attacker.Alive and H.Rng(c) < c.P(1) then
			applyDepolar(c, attacker, 1)
			return true
		end
		return false
	end,
}

-- 자화: 전투 시작 시 자기장 {1}턴
M.Pulsar_C_Magnetize = {
	BattleStart = function(c: Card)
		BattleSkillEffects.ApplyField(H.Status(c), c.V(1))
	end,
}

-- 역류: 반격으로 적을 처치하면 공명 {1}
M.Pulsar_C_Backflow = {
	AfterSkill = function(c: Card, info: any)
		if info.Counter and info.Kills > 0 then
			H.Gain(c, R.RESONATE, c.V(1))
			return true
		end
		return false
	end,
}

-- 잔류: 감극 지속 +{1}턴
M.Pulsar_C_Residue = {
	Rules = {
		DepolarTurns = function(c: Card, value: number): number
			return value + c.V(1)
		end,
	},
}

-- 집속: 수렴 피해 +{1}%
M.Pulsar_C_Focused = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Converge") then
			info.Bonus += c.P(1)
		end
	end,
}

-- 수호광: 전투당 1회, 체력이 절반 아래로 떨어지면 최대 체력 15% 보호막(2026-10-28 리메 — 옛 체력 절반 아래면 받는 피해 −8%)
M.Pulsar_C_GuardLight = {
	Damaged = function(c: Card)
		local ally = H.Ally(c)
		if ally.Alive and H.HealthRatio(c) < 0.5 and CardEffects.PerBattle(c, "guard", 1) then
			H.Shield(c, ally.MaxHealth * c.P(1))
			H.Log(c, "수호광")
			return true
		end
		return false
	end,
}

-- 정지장: 이동하지 않은 턴에는 반격 +{1}%
M.Pulsar_C_StaticField = {
	BeforeSkill = function(c: Card, info: any)
		if info.Counter and not H.State(c).Moved then
			info.Bonus += c.P(1)
		end
	end,
}

-- 잔상: 섬광을 쓰면 보호막 6(자기장이 있으면 두 배)(2026-10-28 리메 — 옛 섬광 명중률 감소 +5%p)
M.Pulsar_C_Afterimage = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Flare") then
			return false
		end
		H.Shield(c, c.V(1) * (if hasField(c) then 2 else 1))
		return true
	end,
}

-- 반동 제어: 수렴을 {1}번 쓸 때마다 다음 턴 받는 피해 −{2}%
M.Pulsar_C_RecoilControl = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Converge") or info.Counter then
			return false
		end
		c.Mem.uses = (c.Mem.uses or 0) + 1
		if c.Mem.uses >= c.V(1) then
			c.Mem.uses = 0
			H.Mod(c, "DamageTaken", -c.P(2), 2)
			return true
		end
		return false
	end,
}

-- 중계: 감극 걸린 적을 처치하면 남은 중첩의 {1}%가 가장 가까운 적에게
M.Pulsar_C_Relay = {
	Kill = function(c: Card, info: any)
		local stacks = depolarOf(info.Target)
		if stacks <= 0 then
			return false
		end
		local from = c.Mem.lastCell and c.Mem.lastCell[info.Target.Id]
		local best, bestDistance = nil, math.huge
		for _, enemy in H.Enemies(c) do
			local cell = H.Cell(c, enemy)
			if cell then
				local distance = if from then math.abs(cell.X - from.X) + math.abs(cell.Y - from.Y) else 0
				if distance < bestDistance then
					best, bestDistance = enemy, distance
				end
			end
		end
		local moved = math.floor(stacks * c.P(1))
		if best and moved > 0 then
			applyDepolar(c, best, moved)
			return true
		end
		return false
	end,
	-- 쓰러지면 칸이 비므로 맞기 전에 자리를 적어 둔다
	BeforeHit = function(c: Card, info: any)
		c.Mem.lastCell = c.Mem.lastCell or {}
		c.Mem.lastCell[info.Target.Id] = H.Cell(c, info.Target)
	end,
}

-- 점등: 별들의 등대가 보호막 {1}도
M.Pulsar_C_LightUp = {
	Rules = {
		BeaconShield = function(c: Card, value: number): number
			return value + c.V(1)
		end,
	},
}

-- 코일: 공명 {1}스택당 수렴 피해 +{2}%, 최대 {3}%
M.Pulsar_C_Coil = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Converge") then
			info.Bonus += math.min(math.floor(resonate(c) / c.V(1)) * c.P(2), c.P(3))
		end
	end,
}

-- 방출 조율: 자기장이 끝날 때 주변 {1}칸 적에게 수렴 첫 발 피해의 {2}%
M.Pulsar_C_Discharge = {
	FieldEnd = function(c: Card)
		local mine = H.Cell(c)
		local count = 0
		for _, enemy in H.Enemies(c) do
			local cell = H.Cell(c, enemy)
			-- 적 칸은 반대편 격자라 중앙선을 사이에 두고 잰다(열 합)
			if mine and cell and mine.X + cell.X - 1 <= c.V(1) + 1 and math.abs(cell.Y - mine.Y) <= c.V(1) then
				H.Hurt(c, enemy, BattleSkills.ById("Converge").Damage * c.P(2), "Physical")
				count += 1
			end
		end
		if count > 0 then
			H.Log(c, string.format("자기장이 터졌다 — %d기", count))
		end
		return count > 0
	end,
}

-- 수렴 강화(Id Pulsar_C_FixedAim, 옛 이름 고정 조준): 공명을 3 쓰지 않아도 {1}% 확률로 첫 발이 감극 2
M.Pulsar_C_FixedAim = {
	Rules = {
		ConvergeBurstChance = function(c: Card, value: number): number
			return value + c.P(1)
		end,
	},
}

-- 여광: 자기장이 끝난 다음 턴까지 받는 피해 감소의 {1}%가 남는다
M.Pulsar_C_Trailing = {
	FieldEnd = function(c: Card)
		H.Mod(c, "DamageTaken", BattleSkillEffects.FIELD_TAKEN * c.P(1), 1)
		return true
	end,
}

return M
end
