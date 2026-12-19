--[[
	tower_sim.luau — 봇이 탑을 실제 전투로 오른다(적 배율 맞추기). 2026-12-19.
	  lune run tools/tower_sim.luau [등반 수] [비켜설 확률 0~1] [씨앗] [파티 번호] [상수=값 …]
	  예) lune run tools/tower_sim.luau 12 0.65 1 0 HEALTH_GROWTH=1.05
	봇: 예고된 칸에 선 유닛을 확률대로 안전한 칸으로 옮기고, 패에서 (피해 × 등급 × 맞는 적 수)가 큰 카드부터 낸다.
	리롤·킵은 안 쓴다(사람은 이보다 잘한다). 파티 번호 0 = 예시 프리셋을 돌아가며.
	찍는 것: 완주율, 어디서 졌나, 테마마다 싸움 턴 수와 잃은 체력.
]]
local process = require("@lune/process")
local loadShared = require("./lune_env")

local AbilityCardDefinitions = loadShared("AbilityCardDefinitions")
local BattleGrid = loadShared("BattleGrid")
local GridBattle = loadShared("GridBattle")
local PartyBalance = loadShared("PartyBalance")
local PlayerProfile = loadShared("PlayerProfile")
local TowerDefinitions = loadShared("TowerDefinitions")
local TowerEvents = loadShared("TowerEvents")
local TowerRun = loadShared("TowerRun")
loadShared("AbilityCards/init").Register()

local climbs = tonumber(process.args[1]) or 10
local dodge = tonumber(process.args[2]) or 0.65
local seed = (tonumber(process.args[3]) or 1) * 7907 + 13
local party = tonumber(process.args[4]) or 0
for index = 5, #process.args do
	local key, value = string.match(process.args[index], "^([%w_]+)=([%d%.]+)$")
	assert(key and TowerDefinitions[key], "없는 상수: " .. process.args[index])
	TowerDefinitions[key] = tonumber(value)
end

local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end

local MAX_TURNS = 30

-- 카드 값어치: 피해 × 등급 × 맞는 적 수. 지원기는 자리를 조금만
local function worth(state: any, card: any, skills: { [string]: any }, view: any): number
	local skill = skills[view.SkillId]
	if not skill then
		return 0
	end
	local grade = GridBattle.GRADE_MULT[card.Grade] or 1
	if skill.Damage <= 0 or (skill.Shape and skill.Shape.TargetSide == "Ally") then
		return 14 * grade
	end
	local ok, preview = pcall(GridBattle.PreviewCells, state, card.Unit, skill.Id)
	local hits = 0
	if ok and preview then
		for _, motion in preview.Motions do
			for _, cell in motion do
				local at = if cell.Side == "Enemy" then BattleGrid.Occupant(state.Grid, "Enemy", cell.X, cell.Y) else nil
				if at and state.Units[at].Alive then
					hits += 1
				end
			end
		end
	end
	return skill.Damage * grade * math.min(hits, 3)
end

-- 아군 체력이 어디서 깎이나: 내 행동 · 적 공격 · 턴 끝(지속 피해·회복)
local loss = { Act = 0, Foe = 0, End = 0 }
local function allyHealth(state: any): number
	local sum = 0
	for _, unit in state.Units do
		sum += if unit.Side == "Ally" and not unit.Summon and not unit.Twin then math.max(0, unit.Health) else 0
	end
	return sum
end

-- 지금 예고대로면 누가 몇 번 맞나
local function threats(state: any): any
	local out = { Count = 0, By = {} }
	for _, threat in GridBattle.PlannedThreatList(state) do
		for _, id in threat.Targets do
			out.Count += 1
			out.By[id] = (out.By[id] or 0) + 1
		end
	end
	return out
end

local function fight(run: any): (boolean, { [string]: number }, number)
	local state = GridBattle.NewParty(run.Floor, TowerRun.Members(run), TowerRun.Encounter(run), { Draw = true })
	local turns = 0
	while state.Outcome == "Ongoing" and turns < MAX_TURNS do
		turns += 1
		GridBattle.EnemyPlan(state, rng)
		-- 비켜서기: 위협받는 유닛마다 확률대로, 맞는 수가 가장 줄어드는 빈칸으로(슬라임은 같은 행 맨 앞을 노려 자리를 옮기면 위협도 바뀐다)
		for _, unit in GridBattle.Allies(state) do
			local now = threats(state)
			if (now.By[unit.Id] or 0) > 0 and rng() < dodge then
				local from = BattleGrid.CellOf(state.Grid, unit.Id)
				local best, bestCount, home = nil, now.Count, { from.X, from.Y }
				for x = 1, state.Grid.Width do
					for y = 1, state.Grid.Height do
						if not BattleGrid.Occupant(state.Grid, "Ally", x, y) and BattleGrid.Move(state.Grid, unit.Id, x, y) then
							local count = threats(state).Count
							if count < bestCount then
								best, bestCount = { x, y }, count
							end
							BattleGrid.Move(state.Grid, unit.Id, home[1], home[2])
						end
					end
				end
				if best then
					GridBattle.PlaceUnit(state, unit.Id, best[1], best[2])
				end
			end
		end
		-- 카드 네 장
		for _ = 1, GridBattle.ActionMax(state) do
			local skills = {}
			for _, unit in GridBattle.Allies(state) do
				for _, skill in GridBattle.UnitSkillList(state, unit.Id) do
					skills[skill.Id] = skill
				end
			end
			local order = {}
			for _, view in GridBattle.CardsView(state).Hand do
				table.insert(order, { Key = view.Key, Score = worth(state, view, skills, view) })
			end
			table.sort(order, function(a, b)
				return a.Score > b.Score or (a.Score == b.Score and a.Key < b.Key)
			end)
			local played = false
			for _, entry in order do
				if entry.Score > 0 and GridBattle.PlayCard(state, entry.Key) then
					played = true
					break
				end
			end
			if not played then
				break
			end
		end
		local before = allyHealth(state)
		assert(GridBattle.BeginTurn(state))
		for _ = 1, 16 do
			local actor = GridBattle.NextActor(state)
			if not actor or state.Outcome ~= "Ongoing" then
				break
			end
			GridBattle.ResolveUnitSkill(state, actor, rng)
		end
		local act = allyHealth(state)
		if state.Outcome == "Ongoing" then
			GridBattle.ResolveEnemyPhase(state, rng)
		end
		local foes = allyHealth(state)
		GridBattle.EndTurn(state)
		loss.Act += before - act
		loss.Foe += act - foes
		loss.End += foes - allyHealth(state)
	end
	local health = {}
	for index, unit in run.Units do
		local at = state.Units[if index == 1 then "player" else "ally" .. index]
		health[unit.ClassId] = if at.Alive then at.Health / at.MaxHealth else 0
	end
	return state.Outcome == "Victory", health, turns
end

local function average(run: any): number
	local sum = 0
	for _, unit in run.Units do
		sum += unit.Hp
	end
	return sum / #run.Units
end

local function handle(profile: any, request: any)
	local ok, why = TowerRun.Handle(profile, request)
	assert(ok, why)
end

local themes = {}
for index, theme in TowerDefinitions.THEMES do
	themes[index] = { Name = theme.Name, Fights = 0, Turns = 0, Lost = 0, Deaths = 0, BossTurns = 0, Bosses = 0, BossDeaths = 0, Slow = 0 }
end
local wins, floors, battles, totalTurns = 0, {}, 0, 0
for climb = 1, climbs do
	local profile = PlayerProfile.New()
	for classId in PartyBalance.STATS do
		profile.Account.UnlockedClasses[classId] = true
	end
	local examples = PartyBalance.EXAMPLES
	local units = examples[if party > 0 then party else (climb - 1) % #examples + 1].Units
	assert(TowerRun.Start(profile, units, math.floor(rng() * 1e6)))
	local top = 0
	while profile.TowerRun do
		local run = profile.TowerRun
		top = run.Floor
		local hp = average(run)
		if run.Phase == "Map" then
			local best, bestScore = nil, -1
			for _, room in TowerRun.NextRooms(run) do
				local score = ({ Battle = 2, Event = 2.2, Shop = if run.Coin > 90 then 3.5 else 1, Rest = if hp < 0.55 then 5 else 1.5, Elite = if hp > 0.75 then 3 else 0, Treasure = 3, Boss = 3 } :: any)[room.Kind] + rng()
				if score > bestScore then
					best, bestScore = room, score
				end
			end
			handle(profile, { Op = "Enter", Index = best.Lane })
		elseif run.Phase == "Battle" then
			local boss = run.Fight == "Boss"
			local won, health, turns = fight(run)
			local stat = themes[TowerDefinitions.Act(run.Floor)]
			battles += 1
			totalTurns += turns
			if turns >= MAX_TURNS then
				stat.Slow += 1
			end
			if boss then
				stat.Bosses += 1
				stat.BossTurns += turns
			else
				stat.Fights += 1
				stat.Turns += turns
			end
			if won then
				TowerRun.Won(profile, health)
				if profile.TowerRun and not boss then
					stat.Lost += math.max(0, hp - average(run))
				end
			else
				stat.Deaths += 1
				stat.BossDeaths += if boss then 1 else 0
				TowerRun.Lost(profile)
			end
		elseif run.Phase == "Reward" then
			-- 가진 카드 강화 > 희귀 > 아무거나
			local now, best, bestScore = run.Offers[1], 1, -1
			for index, pick in now.Picks do
				local score = rng()
				if pick.CardId then
					for _, unit in run.Units do
						for _, card in unit.Cards do
							score += if card.CardId == pick.CardId then 1 else 0
						end
					end
					score += if AbilityCardDefinitions.Get(pick.CardId).Grade == "Rare" then 0.6 else 0
				end
				if score > bestScore then
					best, bestScore = index, score
				end
			end
			handle(profile, { Op = "Pick", Index = best })
		elseif run.EventId then
			local event = TowerEvents.Get(run.EventId)
			local order = {}
			for index, option in event.Options do
				local score = rng()
				for _, effect in option.Effects do
					if (effect[1] == "Hurt" and hp < 0.6) or (effect[1] == "Elite" and hp < 0.75) then
						score -= 5
					end
				end
				if TowerRun.CanChoose(run, option) then
					table.insert(order, { Index = index, Score = score })
				end
			end
			table.sort(order, function(a, b)
				return a.Score > b.Score
			end)
			handle(profile, { Op = "Choose", Choice = { Kind = "Option", Index = order[1].Index } })
		elseif run.Stock then
			for index = #run.Stock, 1, -1 do
				local entry = run.Stock[index]
				if not entry.Sold and TowerRun.Price(run, entry) <= run.Coin and (entry.Kind ~= "Heal" or hp < 0.7) then
					handle(profile, { Op = "Choose", Choice = { Kind = "Buy", Index = index } })
				end
			end
			handle(profile, { Op = "Choose", Choice = { Kind = "Leave" } })
		else
			local train
			for _, unit in run.Units do
				for _, card in unit.Cards do
					if card.Level < AbilityCardDefinitions.MaxLevelFor(AbilityCardDefinitions.Get(card.CardId)) then
						train = { Kind = "Train", ClassId = unit.ClassId, CardId = card.CardId }
					end
				end
			end
			if (hp > 0.75 and train) or not TowerRun.Handle(profile, { Op = "Choose", Choice = { Kind = "Heal" } }) then
				handle(profile, { Op = "Choose", Choice = train or { Kind = "Leave" } })
			end
		end
	end
	table.insert(floors, top)
	if #PlayerProfile.ActiveSlot(profile).Items > 0 then
		wins += 1
	end
end

table.sort(floors)
local shown = {}
for _, floor in floors do
	table.insert(shown, tostring(floor))
end
print(string.format("완주 %d/%d · 싸움 %.1f번 · 턴 %.0f (한 등반) · 멈춘 층 %s", wins, climbs, battles / climbs, totalTurns / climbs, table.concat(shown, " ")))
for _, stat in themes do
	if stat.Fights + stat.Bosses > 0 then
		print(string.format(
			"  %-12s 싸움 %3d번 평균 %.1f턴 · 잃은 체력 %.0f%% · 패배 %d(보스 %d) · 보스 %.1f턴 · 30턴 넘김 %d",
			stat.Name, stat.Fights, stat.Turns / math.max(1, stat.Fights), 100 * stat.Lost / math.max(1, stat.Fights), stat.Deaths, stat.BossDeaths, stat.BossTurns / math.max(1, stat.Bosses), stat.Slow
		))
	end
end
print(string.format("  아군 체력 변화(한 등반): 내 행동 −%.0f · 적 공격 −%.0f · 턴 끝 −%.0f", loss.Act / climbs, loss.Foe / climbs, loss.End / climbs))
