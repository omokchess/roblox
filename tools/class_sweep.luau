-- 코스트 실험: 주인공 뺀 13직업에서 4명을 고르는 715조합을 같은 싸움들에 세운다(카드·장비 없음). 인자: 몫 나머지 모드
local process = require("@lune/process")
local loadShared = require("./lune_env")
local Gear = loadShared("Gear")
local GridBattle = loadShared("GridBattle")
local PartyBalance = loadShared("PartyBalance")
local TowerDefinitions = loadShared("TowerDefinitions")
loadShared("AbilityCards/init").Register()
local Bot = require("./party_bot")

local parts, mine = tonumber(process.args[1]) or 1, tonumber(process.args[2]) or 0
local ONLY, scale = process.args[3], tonumber(process.args[4]) or 1
if ONLY then
	for _, skill in loadShared("BattleSkills").ForClass(ONLY) do
		skill.Damage *= scale
	end
	local septa = loadShared("BattleSkills").ById("Septentriones")
	if ONLY == "Attuner" and septa then
		septa.Damage *= scale
	end
end
-- 융해 폭발 배율 시험(MELT_K)
local MELT_K = tonumber(process.args[5]) or 1
local BS = loadShared("BattleStatus")
local melt = BS.MeltDamage
BS.MeltDamage = function(burn: number, n: number): number
	return melt(burn, n) * MELT_K
end
-- 하나씩 꺼 보기(쉼표로): power meltbonus burn faith
local OFF = "," .. (process.args[6] or "") .. ","
local function off(name: string): boolean
	return string.find(OFF, "," .. name .. ",", 1, true) ~= nil
end
local FX = loadShared("BattleSkillEffects")
if off("meltbonus") then
	for key in FX.MELT_DAMAGE_PER_STACK do
		FX.MELT_DAMAGE_PER_STACK[key] = 0
	end
end
local AT = loadShared("CardEffects/init")
for _, name in { "Alkaid", "Mizar", "Phecda", "Dubhe" } do
	if off(name) then
		table.clear(AT.Handler("Attuner_" .. name))
	end
end
if off("burn") then
	BS.BURN_BASE_RATIO, BS.BURN_PER_STACK_RATIO = 0, 0
end
local FIGHTS = { { 14, "Boss" }, { 21, "Boss" }, { 24, "Elite" }, { 28, "Boss" }, { 31, "Battle" }, { 35, "Boss" }, { 38, "Elite" }, { 42, "Boss" }, { 45, "Elite" }, { 49, "Boss" } }
local ids = {}
for id in PartyBalance.COSTS do
	if id ~= "Protagonist" then
		table.insert(ids, id)
	end
end
table.sort(ids)
-- 앞에 설수록 작은 값
local FRONT = { ["탱커"] = 1, ["딜러"] = 2, ["소환사"] = 3, ["디버퍼"] = 4, ["지원"] = 5 }
local SEATS = { { 1, 2 }, { 3, 2 }, { 5, 2 }, { 6, 2 } }
local count = 0
for a = 1, #ids do
	for b = a + 1, #ids do
		for c = b + 1, #ids do
			for d = c + 1, #ids do
				count += 1
				if count % parts ~= mine then
					continue
				end
				local team = { ids[a], ids[b], ids[c], ids[d] }
				if ONLY and not table.find(team, ONLY) then
					continue
				end
				local cost = 0
				for _, id in team do
					cost += PartyBalance.COSTS[id]
				end
				table.sort(team, function(p, q)
					local fp, fq = FRONT[PartyBalance.ROLES[p]] or 3, FRONT[PartyBalance.ROLES[q]] or 3
					return fp < fq or (fp == fq and p < q)
				end)
				local wins, turns, marks = 0, 0, ""
				for index, spec in FIGHTS do
					local seed = 7919 * index + 11
					local function rng(): number
						seed = (seed * 48271) % 2147483647
						return seed / 2147483647
					end
					local members = {}
					for k, id in team do
						local sheet = Gear.Sheet(id)
						if id == ONLY then
							if off("power") then
								sheet.Power = 1
							end
							if off("faith") then
								sheet.Stats.Faith, sheet.Faith = 1, 1
							end
						end
						members[k] = { ClassId = id, X = SEATS[k][1], Y = SEATS[k][2], Cards = {}, Stats = sheet.Stats, Health = sheet.Health, Power = sheet.Power, Faith = sheet.Faith }
					end
					local state = GridBattle.NewParty(spec[1], members, TowerDefinitions.Encounter(spec[1], spec[2], rng()), { Draw = true, SkipValidate = true })
					local n = Bot.Fight(state, rng, 0.65, 30)
					local won = state.Outcome == "Victory"
					wins += if won then 1 else 0
					turns += if won then n else 30
					marks ..= if won then "1" else "0"
				end
				print(string.format("%s,%d,%d,%.2f,%s", table.concat(team, "+"), cost, wins, turns / #FIGHTS, marks))
			end
		end
	end
end
