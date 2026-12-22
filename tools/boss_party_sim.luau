--[[
	boss_party_sim.luau — 탑 밖 보스(칼리스토·디버그)를 카드 없는 파티 + 장비로 자동 전투해 세기를 잰다. 2026-12-19.
	  lune run tools/boss_party_sim.luau [보스] [비켜설 확률] [판 수] [체력 배율] [공격 배율] [장비 등급, 쉼표로]
	  예) lune run tools/boss_party_sim.luau Debug 0.6 6 1 1 Epic,Legendary
	보스 자리에 "Slime,SlimeFire" 처럼 쉼표로 적으면 들판 잡몹 싸움을 잰다(남은 아군 체력도 찍는다).
	장비 = 유닛마다 그 등급에서 주력 스탯을 가장 많이 주는 무기·방어구·장신구(None 이면 맨몸). 파티 = 예시 셋을 돌아가며.
	찍는 것: 이긴 판, 턴 수, 한 턴에 준 피해, 남은 보스 체력.
]]
local process = require("@lune/process")
local loadShared = require("./lune_env")

local CharacterDefinitions = loadShared("CharacterDefinitions")
local Gear = loadShared("Gear")
local GridBattle = loadShared("GridBattle")
local ItemCatalog = loadShared("ItemCatalog")
local PartyBalance = loadShared("PartyBalance")
loadShared("AbilityCards/init").Register()
local Bot = require("./party_bot")

local args = process.args
local bossId = args[1] or "Debug"
local dodge = tonumber(args[2]) or 0.6
local games = tonumber(args[3]) or 6
local healthScale, powerScale = tonumber(args[4]) or 1, tonumber(args[5]) or 1
local MAX_TURNS = 60

local seed = 4241
local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end

local function best(classId: string, rarity: string): { any }
	local stats = PartyBalance.STATS[classId]
	local main, most = "Strength", 0
	for id, points in stats do
		if id ~= "Vitality" and (points > most or (points == most and id < main)) then
			main, most = id, points
		end
	end
	local items = {}
	for _, slot in ItemCatalog.SLOTS do
		local pick, top = nil, -1
		for _, item in ItemCatalog.OfRarity(rarity) do
			local score = item.Slot == slot and (item.StatBonus[main] or 0) * 10 + (item.StatBonus.Vitality or 0) or -1
			if score > top then
				pick, top = item, score
			end
		end
		table.insert(items, { Uid = #items + 1, Id = pick.Id, Holder = classId })
	end
	return items
end

for rarity in string.gmatch(args[6] or "None,Rare,Epic,Legendary", "[^,]+") do
	local wins, turns, dealt, left, hp, lines = 0, 0, 0, 0, 0, {}
	for game = 1, games do
		local members = {}
		for _, unit in PartyBalance.EXAMPLES[(game - 1) % #PartyBalance.EXAMPLES + 1].Units do
			local sheet = Gear.Sheet(unit.ClassId, if rarity == "None" then nil else best(unit.ClassId, rarity))
			table.insert(members, {
				ClassId = unit.ClassId,
				X = unit.X,
				Y = unit.Y,
				Cards = {},
				Name = CharacterDefinitions.Get(unit.ClassId).Name,
				Health = sheet.Health,
				Power = sheet.Power,
				Stats = sheet.Stats,
				Faith = sheet.Faith,
			})
		end
		local state = GridBattle.NewParty(game * 7, members, { Name = bossId, Enemies = string.split(bossId, ","), HealthScale = healthScale, PowerScale = powerScale }, { Draw = true })
		local taken = 0
		local last: { [string]: number } = {}
		-- 보스가 페이즈마다 체력을 새로 채우므로 준 피해는 사건이 아니라 줄어든 체력의 합으로 센다
		local count = Bot.Fight(state, function()
			for id, unit in state.Units do
				if unit.Side == "Enemy" then
					taken += math.max(0, (last[id] or unit.Health) - unit.Health)
					last[id] = unit.Health
				end
			end
			return rng()
		end, dodge, MAX_TURNS)
		local remain = 0
		for _, unit in state.Units do
			remain += if unit.Side == "Enemy" then math.max(0, unit.Health) else 0
		end
		for _, unit in GridBattle.Allies(state) do
			hp += unit.Health / unit.MaxHealth / #members
		end
		wins += if state.Outcome == "Victory" then 1 else 0
		turns += count
		dealt += taken
		left += remain
		table.insert(lines, string.format("%s%d", if state.Outcome == "Victory" then "승" elseif state.Outcome == "Defeat" then "패" else "끝안남", count) .. (if state.Callisto then "/" .. state.Callisto.Page .. "쪽" else ""))
	end
	print(string.format("%-9s 이김 %d/%d · %.1f턴 · 턴당 피해 %.0f · 남은 보스 체력 %.0f · 남은 아군 체력 %.0f%%   %s", rarity, wins, games, turns / games, dealt / turns, left / games, 100 * hp / games, if games <= 6 then table.concat(lines, " ") else ""))
end
