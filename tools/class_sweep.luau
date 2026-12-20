--[[
	class_sweep.luau — 직업 힘 재기: 주인공 뺀 13직업의 4인 715조합을 같은 탑 싸움 10판에 세운다(카드·장비 없음). 2026-12-20.
	돌리기는 `python tools/class_sweep.py`(나눠 돌리고 표로 묶는다). 인자: 몫 나머지 [이 직업이 든 조합만]
	한계: 봇은 버프·벽을 때맞춰 못 쓴다 → 음악가·월 메이슨은 실제보다 낮게 나온다.
]]
local process = require("@lune/process")
local loadShared = require("./lune_env")
local Gear = loadShared("Gear")
local GridBattle = loadShared("GridBattle")
local PartyBalance = loadShared("PartyBalance")
local TowerDefinitions = loadShared("TowerDefinitions")
loadShared("AbilityCards/init").Register()
local Bot = require("./party_bot")

local parts, mine, ONLY = tonumber(process.args[1]) or 1, tonumber(process.args[2]) or 0, process.args[3]
local FIGHTS = { { 14, "Boss" }, { 21, "Boss" }, { 24, "Elite" }, { 28, "Boss" }, { 31, "Battle" }, { 35, "Boss" }, { 38, "Elite" }, { 42, "Boss" }, { 45, "Elite" }, { 49, "Boss" } }
local ids = {}
for id in PartyBalance.ROLES do
	if id ~= "Protagonist" then
		table.insert(ids, id)
	end
end
table.sort(ids)
-- 앞에 설수록 작은 값
local FRONT = { ["탱커"] = 1, ["딜러"] = 2, ["소환사"] = 3, ["디버퍼"] = 4, ["지원"] = 5 }
local SEATS = { { 1, 2 }, { 3, 2 }, { 5, 2 }, { 6, 2 } }

local function fightAll(team: { string })
	table.sort(team, function(p, q)
		local fp, fq = FRONT[PartyBalance.ROLES[p]] or 3, FRONT[PartyBalance.ROLES[q]] or 3
		return fp < fq or (fp == fq and p < q)
	end)
	local wins, turns = 0, 0
	for index, spec in FIGHTS do
		local seed = 7919 * index + 11
		local function rng(): number
			seed = (seed * 48271) % 2147483647
			return seed / 2147483647
		end
		local members = {}
		for k, id in team do
			local sheet = Gear.Sheet(id)
			members[k] = { ClassId = id, X = SEATS[k][1], Y = SEATS[k][2], Cards = {}, Stats = sheet.Stats, Health = sheet.Health, Power = sheet.Power, Faith = sheet.Faith }
		end
		local state = GridBattle.NewParty(spec[1], members, TowerDefinitions.Encounter(spec[1], spec[2], rng()), { Draw = true })
		local n = Bot.Fight(state, rng, 0.65, 30)
		local won = state.Outcome == "Victory"
		wins += if won then 1 else 0
		turns += if won then n else 30
	end
	print(string.format("%s,%d,%.2f", table.concat(team, "+"), wins, turns / #FIGHTS))
end

local count = 0
for a = 1, #ids do
	for b = a + 1, #ids do
		for c = b + 1, #ids do
			for d = c + 1, #ids do
				local team = { ids[a], ids[b], ids[c], ids[d] }
				if ONLY and not table.find(team, ONLY) then
					continue
				end
				count += 1
				if count % parts == mine then
					fightAll(team)
				end
			end
		end
	end
end
