--[[
	party_bot.luau — 파티 전투를 끝까지 대신 두는 봇. tower_sim(탑)·boss_party_sim(탑 밖 보스)이 같이 쓴다. 2026-12-19.
	예고된 칸에 선 유닛을 dodge 확률로 안전한 칸에 옮기고, 패에서 (피해 × 등급 × 맞는 적 수)가 큰 카드부터 낸다. 리롤·킵은 안 쓴다.
]]
local loadShared = require("./lune_env")

local BattleGrid = loadShared("BattleGrid")
local GridBattle = loadShared("GridBattle")

local Bot = {}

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

-- 돌려주는 것: 턴 수. loss = { Act, Foe, End } 를 넘기면 아군 체력이 어디서 깎였는지(내 행동 · 적 공격 · 턴 끝) 더해 준다
function Bot.Fight(state: any, rng: () -> number, dodge: number, maxTurns: number, loss: any?): number
	local turns = 0
	while state.Outcome == "Ongoing" and turns < maxTurns do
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
		if loss then
			loss.Act += before - act
			loss.Foe += act - foes
			loss.End += foes - allyHealth(state)
		end
	end
	return turns
end

return Bot
