--!strict
--[[
	플로리스트 — 직업 키트·패시브 넷·카드 31장(필수 1·희귀 10·일반 20)의 전투 효과 (2026-11-29, `직업사양_플로리스트_퍼펫티어.md`).

	키트(Florist_Kit): flos 14종의 버프(얻은 종마다) · 만개의 매 턴 flos · Cocculus/Thymus 장판. 스킬이 flos 를 얻는 일은 BattleSkillEffects(floristEffects).
	패시브 넷(Florist_Bud · _ThornGarden · _Fallen · _Nightshade): ClassPassives 의 Id 와 같다. 늘 가진 카드로 앞에 끼워진다.
	축(CardAxes): 꽃가루(Mark) · 시듦(Burn) · 수호(Aegis) · 벼랑(Brink)
]]

local BattleSkillEffects = require(script.Parent.Parent.BattleSkillEffects)
local BattleStatus = require(script.Parent.Parent.BattleStatus)
local ClassResources = require(script.Parent.Parent.ClassResources)
local GroggyGauge = require(script.Parent.Parent.GroggyGauge)

local R = ClassResources

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H
local Q = CardEffects.Query

local function isSkill(info: any, id: string): boolean
	return info.Skill ~= nil and info.Skill.Id == id
end

local function turn(c: Card): number
	return H.State(c).Turn
end

local function has(c: Card, kind: string): boolean
	return BattleSkillEffects.HasFlos(H.Status(c), kind)
end

local function flosCount(c: Card): number
	return BattleSkillEffects.FlosCount(H.Status(c))
end

local function pollen(unit: any): boolean
	return unit ~= nil and BattleStatus.HasMark(unit.Status, R.POLLEN)
end

local function shieldTo(unit: any, amount: number)
	BattleStatus.AddShield(unit.Status, math.floor(amount * BattleStatus.BuffScale(unit.Status)))
end

local function rngOf(c: Card): () -> number
	return function()
		return H.Rng(c)
	end
end

local function ratio(unit: any): number
	return if unit.MaxHealth > 0 then unit.Health / unit.MaxHealth else 1
end

-- 자신을 뺀 살아 있는 아군
local function others(c: Card): { any }
	local list = {}
	for _, member in H.Allies(c) do
		if member ~= H.Ally(c) and member.Alive then
			table.insert(list, member)
		end
	end
	return list
end

-- 체력 비율이 가장 낮은 아군(자신을 뺀)
local function lowest(c: Card): any?
	local best: any? = nil
	for _, member in others(c) do
		if best == nil or ratio(member) < ratio(best) then
			best = member
		end
	end
	return best
end

local function restoreStamina(c: Card, amount: number)
	local ally = H.Ally(c)
	ally.Stamina = math.min(ally.MaxStamina, ally.Stamina + math.floor(amount))
end

-- 이 칸의 같은 열(거울: 아군 x 와 적 x 가 같다)에 [꽃가루] 적이 있는지
local function mirrorPollen(c: Card): boolean
	local cell = H.Cell(c)
	if not cell then
		return false
	end
	for _, enemy in H.Enemies(c) do
		local other = H.Cell(c, enemy)
		if other and other.X == cell.X and pollen(enemy) then
			return true
		end
	end
	return false
end

-- 칸 하나 차이(상하좌우)로 붙은 적
local function adjacent(c: Card, target: any): { any }
	local list = {}
	local from = H.Cell(c, target)
	if not from then
		return list
	end
	for _, enemy in H.Enemies(c) do
		local cell = H.Cell(c, enemy)
		if enemy ~= target and cell and math.abs(cell.X - from.X) + math.abs(cell.Y - from.Y) == 1 then
			table.insert(list, enemy)
		end
	end
	return list
end

--[[
	flos 가 건 보정값 중 늘 켜져 있는 것(Morella · Ribes). 켜고 끄는 때마다(턴 시작·스킬 뒤) 맞춘다 — 없으면 지우고, 있으면 다시 건다.
	Daphne(무기 공격력 +20%)는 아래 키트의 Rules(WeaponPowerScale).
]]
local function sync(c: Card)
	for _, member in H.Allies(c) do
		BattleStatus.RemoveBySource(member.Status, "flos - Ribes")
		if has(c, "Ribes") then
			BattleStatus.AddModifier(member.Status, "BuffTaken", 0.2, -1, "flos - Ribes")
		end
	end
	local status = H.Status(c)
	BattleStatus.RemoveBySource(status, "flos - Morella")
	if has(c, "Morella") then
		BattleStatus.AddModifier(status, "DamageTaken", -0.3, -1, "flos - Morella")
	end
end

-- flos - Phedimus: 체력 30% 이하가 되면 받는 회복량 ×2 · 받는 버프 효율 +40%(3턴)
local function phedimusOn(unit: any)
	BattleStatus.RemoveBySource(unit.Status, "flos - Phedimus")
	BattleStatus.AddModifier(unit.Status, "HealTaken", 1, 3, "flos - Phedimus")
	BattleStatus.AddModifier(unit.Status, "BuffTaken", 0.4, 3, "flos - Phedimus")
end

local function checkPhedimus(c: Card)
	local ally = H.Ally(c)
	if has(c, "Phedimus") and ratio(ally) <= 0.3 and H.PerBattle(c, "phedimus", 1) then
		phedimusOn(ally)
		H.Log(c, "flos - Phedimus")
	end
end

-- 타격 하나를 센다(flos - Lythrum 추가타 · flos - Abelia). dmg = 이 타격의 피해. 추가타는 공격력 버프·치명타를 받지 않는다
local function countHit(c: Card, target: any, dmg: number, attr: string?)
	local mem = c.Mem
	if has(c, "Lythrum") then
		mem.lythrum = (mem.lythrum or 0) + 1
		if mem.lythrum % 3 == 0 and target.Alive then
			local extra = math.floor(dmg * 0.2 + 0.5)
			if extra > 0 then
				c.Rt.Env.Damage(target, extra, "Physical", true, nil, attr)
				H.Log(c, string.format("flos - Lythrum 추가타 %d", extra))
			end
		end
	end
	if has(c, "Abelia") then
		mem.abelia = (mem.abelia or 0) + 1
		if mem.abelia % 2 == 0 and target.Alive then
			BattleStatus.RemoveBySource(target.Status, "flos - Abelia")
			BattleStatus.AddModifier(target.Status, "Accuracy", -0.05, 3, "flos - Abelia")
		end
	end
end

local function placeZones(c: Card)
	local env = c.Rt.Env
	if has(c, "Cocculus") then
		env.PlaceZone({ Id = "flos - Cocculus", Side = "Enemy", Turns = 1, Dealt = -0.3, Taken = 0.1, Cover = true })
	end
	if has(c, "Thymus") then
		env.PlaceZone({ Id = "flos - Thymus", Side = "Ally", Turns = 1, Dealt = 0.3, Taken = -0.1, Cover = true })
	end
end

--=== 키트 ===--

local M: { [string]: any } = {}

M.Florist_Kit = {
	Rules = {
		-- flos - Daphne: 무기 공격력 +20%
		WeaponPowerScale = function(c: Card, value: number): number
			return if has(c, "Daphne") then value * 1.2 else value
		end,
	},
	TurnStart = function(c: Card)
		local ally = H.Ally(c)
		if (ally.NoActTurns or 0) > 0 then
			return false -- 행동 불가(로벨리아): 장판도 꺼진다
		end
		local status = H.Status(c)
		if BattleStatus.Stack(status, R.BLOOM) > 0 then
			local kind = BattleSkillEffects.GainRandomFlos(ally, rngOf(c))
			if kind then
				H.Log(c, "만개 — flos - " .. kind)
			end
		end
		sync(c)
		placeZones(c)
		return false
	end,
	TurnEnd = function(c: Card)
		local ally = H.Ally(c)
		if (ally.NoActTurns or 0) > 0 then
			ally.NoActTurns -= 1
		end
	end,
	BeforeSkill = function(c: Card, info: any)
		c.Mem.bloomGrant = false
		local main = info.Main
		if has(c, "Iris") and main then
			info.Bonus += math.min(1, 0.1 * main.Status.Bleed)
		end
		if has(c, "Ochana") and main then
			info.Bonus += 0.05 * BattleSkillEffects.DebuffKinds(main.Status)
		end
	end,
	Hit = function(c: Card, info: any)
		if not info.IsSkill then
			return
		end
		local target = info.Target
		local status = H.Status(c)
		-- 만개: 꽃가루가 걸리고 [화상] 7 이상인 대상을 맞히면 flos 하나 더(스킬당 한 번)
		if BattleStatus.Stack(status, R.BLOOM) > 0 and not c.Mem.bloomGrant and pollen(target) and target.Status.Burn >= 7 then
			c.Mem.bloomGrant = true
			local kind = BattleSkillEffects.GainRandomFlos(H.Ally(c), rngOf(c))
			if kind then
				H.Log(c, "만개 — flos - " .. kind)
			end
		end
		if has(c, "Maackia") then
			local mem = c.Mem
			if mem.maackiaTurn ~= turn(c) then
				mem.maackiaTurn, mem.maackiaSum = turn(c), 0
			end
			local give = math.min(4, 20 - mem.maackiaSum)
			if give > 0 then
				mem.maackiaSum += give
				shieldTo(H.Ally(c), give)
			end
		end
		if has(c, "Felicia") and H.Rng(c) < 0.2 then
			local list = H.Allies(c)
			local start = math.floor(H.Rng(c) * #list)
			for offset = 0, #list - 1 do
				local member = list[(start + offset) % #list + 1]
				if BattleSkillEffects.RemoveOneDebuff(member.Status, rngOf(c)) then
					break
				end
			end
		end
		countHit(c, target, info.Damage or 0, info.Attr)
	end,
	Healed = function(c: Card, info: any)
		if not has(c, "Ficus") then
			return
		end
		local mem = c.Mem
		if mem.ficusTurn ~= turn(c) then
			mem.ficusTurn, mem.ficusSum = turn(c), 0
		end
		mem.ficusSum += info.Amount
		local status = H.Status(c)
		BattleStatus.RemoveBySource(status, "flos - Ficus")
		BattleStatus.AddModifier(status, "CritChance", math.clamp(mem.ficusSum / H.Ally(c).MaxHealth, 0.1, 0.3), 1, "flos - Ficus")
	end,
	Damaged = function(c: Card, _info: any)
		checkPhedimus(c)
	end,
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Floresco") then
			-- flos 가 0 이 됐다: 장판도 멈춘다
			c.Rt.Env.RemoveZone("flos - Cocculus")
			c.Rt.Env.RemoveZone("flos - Thymus")
		elseif isSkill(info, "Meditate") and has(c, "Lychnis") then
			-- 명상: 내 행(같은 Y)에서 가장 앞(x 가 작은) 적에게 불꽃
			local cell = H.Cell(c)
			local best: any? = nil
			local bestX = math.huge
			for _, enemy in H.Enemies(c) do
				local other = H.Cell(c, enemy)
				if cell and other and other.Y == cell.Y and other.X < bestX then
					best, bestX = enemy, other.X
				end
			end
			if best then
				c.Rt.Env.MarkHit(best, "Fire")
				BattleStatus.AddBurn(best.Status, 5)
				BattleStatus.RemoveBySource(best.Status, "flos - Lychnis")
				BattleStatus.AddModifier(best.Status, "DamageTaken", 0.1, 2, "flos - Lychnis")
				H.Log(c, "flos - Lychnis 불꽃")
			end
		end
		sync(c)
		checkPhedimus(c)
	end,
}

--=== 패시브 ===--

-- 봉오리: 전투 시작 flos 0(ClassResources.StartingStacks) · 세 조건이 다 차면 [만개]
local function checkBloom(c: Card)
	local status = H.Status(c)
	local mem = c.Mem
	if BattleStatus.Stack(status, R.BLOOM) > 0 then
		return
	end
	local used = mem.used or {}
	local damageOk = Q(c.Rt, "BloomNoDamage", 0) >= 1 or (mem.taken or 0) >= Q(c.Rt, "BloomDamage", 50)
	if used.Daphne and used.Iris and used.Lythrum and mem.mirror and damageOk then
		BattleStatus.AddStack(status, R.BLOOM, 1, 1)
		BattleStatus.RemoveBySource(status, "카드:Florist_R_Zinnia")
		H.Log(c, "만개!")
	end
end

M.Florist_Bud = {
	AfterSkill = function(c: Card, info: any)
		if info.Skill and (info.Skill.Id == "Daphne" or info.Skill.Id == "Iris" or info.Skill.Id == "Lythrum") then
			c.Mem.used = c.Mem.used or {}
			c.Mem.used[info.Skill.Id] = true
			checkBloom(c)
		end
	end,
	TurnEnd = function(c: Card)
		if mirrorPollen(c) then
			c.Mem.mirror = true
			checkBloom(c)
		end
	end,
	Damaged = function(c: Card, info: any)
		c.Mem.taken = (c.Mem.taken or 0) + info.Amount + (info.Absorbed or 0)
		checkBloom(c)
	end,
	Absorbed = function(c: Card, info: any)
		c.Mem.taken = (c.Mem.taken or 0) + info.Amount
		checkBloom(c)
	end,
}

M.Florist_ThornGarden = {
	BeforeSkill = function(c: Card, info: any)
		if flosCount(c) >= 7 then
			info.Crit += 0.15
			info.CritDamage += 0.15
		end
	end,
	Hit = function(c: Card, info: any)
		local main = info.Main or info.Target
		if info.IsSkill and info.Crit and pollen(main) then
			if H.Rng(c) < 0.5 then
				BattleStatus.AddBurn(main.Status, 1)
			else
				BattleStatus.AddBleed(main.Status, 1)
			end
		end
	end,
	MarkApplied = function(_c: Card, info: any)
		if info.Refreshed and info.Main then
			GroggyGauge.Add(info.Main.Groggy, 20)
		end
	end,
}

M.Florist_Fallen = {
	DotCleared = function(c: Card, info: any)
		local target = info.Target
		if not target.Alive then
			return
		end
		c.Rt.Env.Mark(target, R.POLLEN)
		if Q(c.Rt, "FallenSpread", 0) >= 1 then
			for _, near in adjacent(c, target) do
				c.Rt.Env.Mark(near, R.POLLEN)
			end
		end
	end,
	Hit = function(c: Card, info: any)
		local target = info.Target
		if not info.IsSkill or not target.Alive or target.Status.Burn + target.Status.Bleed < 30 then
			return
		end
		local status = H.Status(c)
		local amount = (info.Damage or 0) * 0.02 * (1 + BattleStatus.Total(status, "DamageDealt", info.Attr))
		local crit = H.Rng(c) < 0.05 + BattleStatus.Total(status, "CritChance")
		if crit then
			amount *= BattleStatus.CritMultiplier(BattleStatus.Total(status, "CritDamage"))
		end
		-- 한 타의 2%는 1 도 안 될 때가 많다 — 모자란 소수는 다음 타격으로 넘긴다
		c.Mem.carry = (c.Mem.carry or 0) + amount
		amount = math.floor(c.Mem.carry)
		c.Mem.carry -= amount
		if amount > 0 then
			c.Rt.Env.Damage(target, amount, "Physical", true, nil, info.Attr)
		end
		countHit(c, target, amount, info.Attr)
	end,
}

M.Florist_Nightshade = {
	Hit = function(_c: Card, info: any)
		local main = info.Main or info.Target
		if info.IsSkill and info.Target.Alive and main.Status.Burn + main.Status.Bleed >= 20 then
			BattleStatus.AddPoison(info.Target.Status, 2)
		end
	end,
	AfterSkill = function(_c: Card, info: any)
		local main = info.Main
		if not main or not info.IsSkill then
			return
		end
		local sum = main.Status.Burn + main.Status.Bleed
		if sum <= 0 then
			return
		end
		for _, target in info.Targets or {} do
			if target.Alive then
				BattleStatus.RemoveBySource(target.Status, "독초")
				BattleStatus.AddModifier(target.Status, "DamageTaken", math.min(0.3, 0.02 * sum), 2, "독초")
			end
		end
	end,
}

--=== 필수 ===--

local function gardenSkill(info: any): boolean
	return info.Skill ~= nil and not info.Free and info.Skill.Id ~= "Guard" and info.Skill.Id ~= "Meditate" and info.Skill.Id ~= "Release"
end

-- 화원: 쓸 때마다 flos×5 체력(1 아래로 안 감)을 내놓고 40%를 파티원에게 나눠 준다. 내놓는 체력은 피해가 아니다(보호막·봉오리 누적에 안 든다)
local function garden(c: Card, info: any)
	local ally = H.Ally(c)
	local flos = flosCount(c)
	local cost = flos * Q(c.Rt, "GardenPer", 5)
	local poppy = isSkill(info, "Lythrum") and CardEffects.Has(c.Rt, "Florist_C_Poppy") ~= nil
	if poppy then
		cost *= 2
	end
	local lost = math.min(math.floor(cost), ally.Health - 1)
	if lost > 0 then
		ally.Health -= lost
	end
	info.Crit += 0.3
	info.CritDamage += 0.03 * flos
	BattleStatus.AddBleed(ally.Status, math.floor(Q(c.Rt, "GardenBleed", 1)))
	if lost <= 0 or poppy then
		checkPhedimus(c)
		return
	end
	local pool = lost * math.max(0, Q(c.Rt, "GardenShare", 0.4))
	local members = others(c)
	if #members > 0 then
		local gives: { { Unit: any, Amount: number } } = {}
		local cotton = CardEffects.Has(c.Rt, "Florist_R_Cotton")
		if cotton then
			table.insert(gives, { Unit = lowest(c), Amount = pool * cotton.P(1) })
		else
			for _, member in members do
				table.insert(gives, { Unit = member, Amount = pool / #members })
			end
		end
		local narcissus = CardEffects.Has(c.Rt, "Florist_R_Narcissus")
		local camellia = CardEffects.Has(c.Rt, "Florist_C_Camellia")
		for _, give in gives do
			local amount = math.floor(give.Amount + 0.5)
			local gained = c.Rt.Env.Heal(give.Unit, amount)
			if narcissus and amount > gained then
				local mem = narcissus.Mem
				if mem.turn ~= turn(c) then
					mem.turn, mem.sum = turn(c), {}
				end
				local room = math.max(0, narcissus.V(1) - (mem.sum[give.Unit.Id] or 0))
				local over = math.min(room, amount - gained)
				mem.sum[give.Unit.Id] = (mem.sum[give.Unit.Id] or 0) + over
				shieldTo(give.Unit, over)
			end
			if camellia and gained > 0 then
				H.ModOn(camellia, give.Unit, "DamageTaken", -camellia.P(1), 1)
			end
		end
	end
	checkPhedimus(c)
end

M.Florist_E_BloodGarden = {
	BeforeSkill = function(c: Card, info: any)
		if gardenSkill(info) then
			garden(c, info)
			return true
		end
		return false
	end,
	AfterSkill = function(c: Card, info: any)
		if not gardenSkill(info) then
			return false
		end
		local mem = c.Mem
		if mem.turn ~= turn(c) then
			mem.turn, mem.healed = turn(c), 0
		end
		local give = math.min(60 - mem.healed, math.floor((info.Total or 0) * 0.03))
		if give > 0 then
			mem.healed += H.HealFlat(c, give)
		end
		return true
	end,
}

--=== 일반 20 ===--

-- 물망초: 전투 시작 시 아군 전체 보호막
M.Florist_C_ForgetMeNot = {
	BattleStart = function(c: Card)
		for _, member in H.Allies(c) do
			shieldTo(member, c.V(1))
		end
		return true
	end,
}

-- 안개꽃: [꽃가루]가 걸린 적이 쓰러지면 아군 디버프 1개 제거 · 체력 회복
M.Florist_C_Gypsophila = {
	EnemyFell = function(c: Card, info: any)
		if not pollen(info.Target) then
			return false
		end
		for _, member in H.Allies(c) do
			BattleSkillEffects.RemoveOneDebuff(member.Status, rngOf(c))
			c.Rt.Env.Heal(member, c.V(1))
		end
		return true
	end,
}

-- 라벤더: 호흡하면 자신을 뺀 아군 디버프 1스택 제거 · 자신 스테미나
M.Florist_C_Lavender = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Meditate") then
			return false
		end
		for _, member in others(c) do
			BattleSkillEffects.RemoveOneDebuff(member.Status, rngOf(c))
		end
		restoreStamina(c, c.V(1))
		return true
	end,
}

-- 해바라기: Thymus 장판 위 아군 [받는 버프 효율]
M.Florist_C_Sunflower = {
	ActStart = function(c: Card)
		for _, member in H.Allies(c) do
			if c.Rt.Env.InZone(member, "flos - Thymus") then
				H.ModOn(c, member, "BuffTaken", c.P(1), 1)
			end
		end
	end,
}

-- 은방울꽃: 화원 회복 비율
M.Florist_C_LilyValley = {
	Rules = {
		GardenShare = function(c: Card, _value: number): number
			return c.P(1)
		end,
	},
}

-- 민들레: [꽃가루]를 걸 때마다 자신을 뺀 가장 체력 낮은 아군 회복(턴당 상한)
M.Florist_C_Dandelion = {
	MarkApplied = function(c: Card, info: any)
		local target = lowest(c)
		if info.Mark ~= R.POLLEN or not target then
			return false
		end
		local mem = c.Mem
		if mem.turn ~= turn(c) then
			mem.turn, mem.sum = turn(c), 0
		end
		local give = math.min(c.V(1), c.V(2) - mem.sum)
		if give <= 0 then
			return false
		end
		mem.sum += c.Rt.Env.Heal(target, give)
		return true
	end,
}

-- 동백: 화원 회복을 받은 아군 그 턴 [받는 피해량] 감소(화원 함수가 이 카드를 찾아 건다)
M.Florist_C_Camellia = {}

-- 수국: [꽃가루] 지속
M.Florist_C_Hydrangea = {
	Rules = {
		PollenTurns = function(c: Card, _value: number): number
			return c.V(1)
		end,
	},
}

-- 데이지: 봉오리의 누적 받은 피해 조건 완화
M.Florist_C_Daisy = {
	Rules = {
		BloomDamage = function(c: Card, _value: number): number
			return c.V(1)
		end,
	},
}

-- 카네이션: Floresco 회복·보호막 상한
M.Florist_C_Carnation = {
	Rules = {
		FlorescoCap = function(c: Card, _value: number): number
			return c.V(1)
		end,
	},
}

-- 백합: Floresco 뒤 자신을 뺀 아군 디버프 제거
M.Florist_C_Lily = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Floresco") then
			return false
		end
		for _, member in others(c) do
			for _ = 1, c.V(1) do
				BattleSkillEffects.RemoveOneDebuff(member.Status, rngOf(c))
			end
		end
		return true
	end,
}

-- 튤립: Thymus 장판 위에서 턴을 마친 아군 회복
M.Florist_C_Tulip = {
	TurnEnd = function(c: Card)
		for _, member in H.Allies(c) do
			if c.Rt.Env.InZone(member, "flos - Thymus") then
				c.Rt.Env.Heal(member, c.V(1))
			end
		end
	end,
}

-- 코스모스: 거울 열에 [꽃가루] 적이 있으면 자신 [받는 피해량] 감소
local function cosmos(c: Card)
	H.Clear(c)
	if mirrorPollen(c) then
		H.Mod(c, "DamageTaken", -c.P(1), 1)
	end
end

M.Florist_C_Cosmos = {
	TurnStart = cosmos,
	ActStart = cosmos,
	Move = cosmos,
	AfterSkill = cosmos,
}

-- 제비꽃: Cocculus 장판 위 적 [명중률] 추가 감소
M.Florist_C_Violet = {
	ActStart = function(c: Card)
		for _, enemy in H.Enemies(c) do
			if c.Rt.Env.InZone(enemy, "flos - Cocculus") then
				H.ModOn(c, enemy, "Accuracy", -c.P(1), 1)
			end
		end
	end,
}

-- 메리골드: [화상]이 있는 적에게 [꽃가루]를 걸면 [화상] 추가
M.Florist_C_Marigold = {
	MarkApplied = function(c: Card, info: any)
		if info.Mark ~= R.POLLEN or info.Target.Status.Burn <= 0 or not H.PerTurn(c, "marigold", c.V(2)) then
			return false
		end
		BattleStatus.AddBurn(info.Target.Status, c.V(1))
		return true
	end,
}

-- 맨드라미(속성): 아군의 불 스킬이 [꽃가루]를 지우면 그 아군 회복·보호막
M.Florist_C_Cockscomb = {
	MarkConsumed = function(c: Card, info: any)
		local source = info.Source
		if info.Attr ~= "Fire" or not source or not source.Alive then
			return false
		end
		c.Rt.Env.Heal(source, c.V(1))
		shieldTo(source, c.V(2))
		return true
	end,
}

-- 나팔꽃: Iris 가 맞힌 [출혈] 적 1명당 아군 전체 보호막(턴당 상한)
M.Florist_C_MorningGlory = {
	AfterSkill = function(c: Card, info: any)
		if not isSkill(info, "Iris") then
			return false
		end
		local count = 0
		for _, target in info.Targets or {} do
			if target.Alive and target.Status.Bleed > 0 then
				count += 1
			end
		end
		local give = math.min(count * c.V(1), c.V(2))
		if give > 0 then
			for _, member in H.Allies(c) do
				shieldTo(member, give)
			end
		end
		return give > 0
	end,
}

-- 꽃무릇(대미지): [출혈] 적에게 [가하는 피해량]. 화원 자기 [출혈] 증가
M.Florist_C_Spider = {
	BeforeHit = function(c: Card, info: any)
		if info.Target.Status.Bleed > 0 then
			info.Bonus += c.P(1)
		end
	end,
	Rules = {
		GardenBleed = function(c: Card, _value: number): number
			return c.V(2)
		end,
	},
}

-- 양귀비(대미지): Lythrum [가하는 피해량]. 대가는 화원 함수(Lythrum 의 체력 소모 2배·나눔 없음)
M.Florist_C_Poppy = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Lythrum") then
			info.Bonus += c.P(1)
			return true
		end
		return false
	end,
}

-- 협죽도(대미지): [화상] 7 이상 적을 칠 때 [가하는 피해량]. 그런 적을 맞힌 스킬마다 자신 [화상]
M.Florist_C_Oleander = {
	BeforeSkill = function(c: Card)
		c.Mem.hit = false
	end,
	BeforeHit = function(c: Card, info: any)
		if info.Target.Status.Burn >= 7 then
			info.Bonus += c.P(1)
			c.Mem.hit = true
		end
	end,
	AfterSkill = function(c: Card)
		if c.Mem.hit then
			c.Mem.hit = false
			BattleStatus.AddBurn(H.Status(c), c.V(2))
			return true
		end
		return false
	end,
}

--=== 희귀 10 ===--

-- 에델바이스: 아군이 치명 피해를 받으면 체력 1로 버틴다. 대신 가장 최근 flos 하나를 잃는다
M.Florist_R_Edelweiss = {
	AllyLethal = function(c: Card, save: any)
		if save.Cancel or not H.PerBattle(c, "edelweiss", c.V(1)) then
			return false
		end
		save.Cancel, save.Health = true, 1
		local ally = H.Ally(c)
		local order = ally.FlosOrder
		local last = order and order[#order]
		if last then
			BattleSkillEffects.LoseFlos(ally, last)
		end
		H.Log(c, "체력 1로 버틴다")
		return true
	end,
}

-- 연꽃: 매 턴 끝 아군 전체 디버프 1종 제거, 제거한 1개당 보호막
M.Florist_R_Lotus = {
	TurnEnd = function(c: Card)
		for _, member in H.Allies(c) do
			if BattleSkillEffects.RemoveOneDebuff(member.Status, rngOf(c)) then
				shieldTo(member, c.V(1))
			end
		end
	end,
}

-- 목화: 화원 회복을 가장 체력 낮은 아군 하나에게 몰아 준다(화원 함수가 이 카드를 찾는다)
M.Florist_R_Cotton = {}

-- 미모사: flos - Phedimus 가 아군 누구나 — 체력 30% 이하가 된 그 아군이 받는다
M.Florist_R_Mimosa = {
	AllyHurt = function(c: Card, info: any)
		local unit = info.Unit
		if unit == H.Ally(c) or not has(c, "Phedimus") or ratio(unit) > 0.3 or not H.PerBattle(c, "mimosa", c.V(1)) then
			return false
		end
		phedimusOn(unit)
		H.Log(c, unit.Name .. " — flos - Phedimus")
		return true
	end,
}

-- 스노드롭: 아군이 처음 쓰러질 때(전투당 1회) 아군 전체 디버프 전부 제거, 2턴 받는 피해량 감소
M.Florist_R_Snowdrop = {
	AllyFell = function(c: Card)
		if not H.PerBattle(c, "snowdrop", 1) then
			return false
		end
		for _, member in H.Allies(c) do
			BattleSkillEffects.ClearDebuffs(member.Status)
			H.ModOn(c, member, "DamageTaken", -c.P(1), 2)
		end
		return true
	end,
}

-- 백일홍: 봉오리에서 누적 받은 피해 조건을 뺀다. 대신 만개 전까지 자신 [받는 회복량] 감소(만개하면 봉오리가 지운다)
M.Florist_R_Zinnia = {
	BattleStart = function(c: Card)
		H.Mod(c, "HealTaken", -c.P(1), -1)
		return true
	end,
	Rules = {
		BloomNoDamage = function(_c: Card, _value: number): number
			return 1
		end,
	},
}

-- 벚꽃: 낙화가 건 [꽃가루]를 상하좌우 적에게도(낙화가 질의로 본다)
M.Florist_R_Cherry = {
	Rules = {
		FallenSpread = function(_c: Card, _value: number): number
			return 1
		end,
	},
}

-- 수선화: 화원 회복이 넘친 만큼 보호막(화원 함수가 이 카드를 찾는다)
M.Florist_R_Narcissus = {}

-- 아마릴리스(대미지): [만개]인 동안 모든 스킬 [가하는 피해량]. 대가: 화원 체력 소모 ×, 나눠 주는 회복 20%p 감소
M.Florist_R_Amaryllis = {
	BeforeSkill = function(c: Card, info: any)
		if BattleStatus.Stack(H.Status(c), R.BLOOM) > 0 then
			info.Bonus += c.P(1)
			return true
		end
		return false
	end,
	Rules = {
		GardenPer = function(c: Card, _value: number): number
			return c.V(2)
		end,
		GardenShare = function(_c: Card, value: number): number
			return math.max(0, value - 0.2)
		end,
	},
}

-- 로벨리아(대미지): Floresco 피해 증가. 대가: 쓰고 나서 다음 2턴 행동 불가(장판도 꺼진다)
M.Florist_R_Lobelia = {
	BeforeSkill = function(c: Card, info: any)
		if isSkill(info, "Floresco") then
			info.Bonus += c.P(1)
			return true
		end
		return false
	end,
	AfterSkill = function(c: Card, info: any)
		if isSkill(info, "Floresco") then
			-- 이번 턴 끝(TurnEnd 가 1 줄인다)부터 세어 다음 2턴
			H.Ally(c).NoActTurns = 3
			H.Log(c, "다음 2턴 행동 불가")
			return true
		end
		return false
	end,
}

return M
end
