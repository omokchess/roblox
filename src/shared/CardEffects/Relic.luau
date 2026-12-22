--!strict
--[[
	탑 유물의 전투 효과. 2026-12-18. 글·수치는 RelicDefinitions, 여기는 같은 Id 로 훅만.
	서버가 파티원 모두의 카드 목록에 { CardId = "Relic_<Id>", Level = 1 } 로 끼우므로(TowerRun.Members) 훅은 유닛마다 따로 돈다.
]]

local BattleStatus = require(script.Parent.Parent.BattleStatus)
local RelicDefinitions = require(script.Parent.Parent.RelicDefinitions)

type Card = any

return function(CardEffects: any): { [string]: any }
local H = CardEffects.H

local function values(id: string): { number }
	return (RelicDefinitions.Get(id) :: RelicDefinitions.Relic).Values
end

local function shield(c: Card, percent: number)
	H.Shield(c, H.Ally(c).MaxHealth * percent / 100)
end

-- 조건이 맞는 동안만 거는 보정: 턴 시작과 체력·자리가 바뀔 때마다 다시 건다
local function whileTrue(kind: string, amount: number, test: (Card) -> boolean): { [string]: any }
	local function refresh(c: Card)
		H.Clear(c)
		if test(c) then
			H.Mod(c, kind, amount, -1)
		end
	end
	return { BattleStart = refresh, TurnStart = refresh, Move = refresh, Damaged = refresh, Healed = refresh, BeforeSkill = refresh, BeforeTaken = refresh }
end

-- 같은 행에 다른 아군이 있나
local function paired(c: Card): boolean
	local cell = H.Cell(c)
	for _, ally in H.Allies(c) do
		local other = if ally.Id ~= H.Ally(c).Id and ally.Alive then H.Cell(c, ally) else nil
		if cell and other and other.Y == cell.Y then
			return true
		end
	end
	return false
end

local function bonusAgainst(id: string, test: (any, { number }) -> boolean, slot: number): { [string]: any }
	local v = values(id)
	return {
		BeforeHit = function(_: Card, info: any)
			if test(info.Target, v) then
				info.Bonus += v[slot] / 100
			end
		end,
	}
end

local M: { [string]: any } = {}

M.ColdIron = {
	BattleStart = function(c: Card)
		if H.IsFront(c) then
			shield(c, values("ColdIron")[1])
		end
	end,
}
M.BackWind = whileTrue("DamageDealt", values("BackWind")[1] / 100, H.IsBack)
M.Footprints = whileTrue("DamageDealt", values("Footprints")[1] / 100, paired)
M.LoneStake = whileTrue("DamageTaken", -values("LoneStake")[1] / 100, function(c: Card): boolean
	return not paired(c)
end)
M.Hourglass = {
	TurnEnd = function(c: Card, info: any)
		if not info.Moved then
			shield(c, values("Hourglass")[1])
		end
	end,
}
M.FirstBell = {
	TurnStart = function(c: Card, turn: number)
		if turn == 1 then
			H.Mod(c, "DamageDealt", values("FirstBell")[1] / 100, 1)
		end
	end,
}
M.LateBell = {
	TurnStart = function(c: Card, turn: number)
		local v = values("LateBell")
		H.Clear(c)
		if turn >= 4 then
			H.Mod(c, "DamageDealt", math.min(v[2], v[1] * (turn - 3)) / 100, -1)
		end
	end,
}
M.DryWell = {
	TurnStart = function(c: Card)
		local v = values("DryWell")
		if H.HealthRatio(c) <= v[1] / 100 then
			H.Heal(c, v[2] / 100)
		end
	end,
}
M.LastCandle = whileTrue("DamageTaken", -values("LastCandle")[2] / 100, function(c: Card): boolean
	return H.HealthRatio(c) <= values("LastCandle")[1] / 100
end)
M.FullCup = whileTrue("CritChance", values("FullCup")[2] / 100, function(c: Card): boolean
	return H.HealthRatio(c) >= values("FullCup")[1] / 100
end)
M.BloodTooth = {
	Kill = function(c: Card)
		H.Heal(c, values("BloodTooth")[1] / 100)
	end,
}
M.HunterMark = bonusAgainst("HunterMark", function(target: any): boolean
	return target.Health >= target.MaxHealth
end, 1)
M.CoffinNail = bonusAgainst("CoffinNail", function(target: any, v: { number }): boolean
	return target.Health <= target.MaxHealth * v[1] / 100
end, 2)
M.WetFlint = bonusAgainst("WetFlint", function(target: any): boolean
	local status: BattleStatus.State = target.Status
	return status.Bleed > 0 or status.Poison > 0 or status.Burn > 0
end, 1)
M.ThornCrown = {
	Taken = function(c: Card, info: any)
		if info.Attacker and info.Attacker.Alive then
			H.Hurt(c, info.Attacker, H.Ally(c).MaxHealth * values("ThornCrown")[1] / 100)
		end
	end,
}
M.BlackHeart = {
	BattleStart = function(c: Card)
		H.Mod(c, "DamageDealt", values("BlackHeart")[1] / 100, -1)
	end,
}
M.KingSlime = {
	BattleStart = function(c: Card)
		shield(c, values("KingSlime")[1])
	end,
}
M.AbyssEye = {
	BattleStart = function(c: Card)
		local v = values("AbyssEye")
		H.Mod(c, "DamageDealt", v[1] / 100, -1)
		H.Mod(c, "DamageTaken", v[2] / 100, -1, "받음")
	end,
}
M.IronVow = whileTrue("DamageTaken", -values("IronVow")[2] / 100, H.IsFront)
M.GuillotineRope = whileTrue("DamageDealt", values("GuillotineRope")[2] / 100, function(c: Card): boolean
	return H.HealthRatio(c) <= values("GuillotineRope")[1] / 100
end)
M.StarLens = {
	BattleStart = function(c: Card)
		local v = values("StarLens")
		H.Mod(c, "CritChance", v[1] / 100, -1)
		H.Mod(c, "CritDamage", v[2] / 100, -1, "치명")
	end,
}
-- 전투당 1회(파티 전체에서 한 번): 쓰러질 유닛이 체력 {1}%로 되살아나고 1턴 동안 무적(damageUnit 이 SafeUntil 을 본다). 2026-12-23 사용자
M.OpenDoor = {
	Lethal = function(c: Card, save: any)
		local state = H.State(c)
		if save.Cancel or c.Rt.Quiet or state.OpenDoorUsed then
			return false
		end
		state.OpenDoorUsed = true
		save.Cancel = true
		save.Health = H.Ally(c).MaxHealth * values("OpenDoor")[1] / 100
		H.Ally(c).SafeUntil = state.Turn + 1
		H.Log(c, H.Ally(c).Name .. " 부활 — 1턴 동안 무적")
		return true
	end,
}
M.EndlessMarch = {
	TurnStart = H.Clear,
	Move = function(c: Card)
		H.Clear(c)
		H.Mod(c, "DamageDealt", values("EndlessMarch")[1] / 100, 1)
	end,
}
M.SixScales = {
	TurnStart = function(c: Card)
		H.Heal(c, values("SixScales")[1] / 100)
	end,
}

local out: { [string]: any } = {}
for id, handler in M do
	out["Relic_" .. id] = handler
end
return out
end
