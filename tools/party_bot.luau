--[[
	party_bot.luau — 파티 전투를 끝까지 대신 두는 봇. tower_sim(탑)·boss_party_sim(탑 밖 보스)이 같이 쓴다. 2026-12-19.
	턴마다 dodge 확률로 발걸음을 써서 덜 맞는 자리를 찾고(2026-12-27 발걸음판), 패에서 값어치가 큰 카드부터 낸다. 리롤·킵은 안 쓴다.
	값어치 = 그 기술이 여태 적 하나에게 실제로 깎은 체력의 평균(등급 1배로 환산) × 등급 × 지금 맞는 적 수. 적힌 피해만 보면 여러 번 때리거나 쌓아서 세지는 기술(청의 검사·결투사)을
	안 쓰고 센 척하는 기술만 써서 직업 힘이 거꾸로 나온다(2026-12-20). 쿨타임 있는 지원기는 평균짜리 공격의 SUPPORT 배로 쳐 준다.
]]
local loadShared = require("./lune_env")

local BattleGrid = loadShared("BattleGrid")
local BattleStatus = loadShared("BattleStatus")
local ClassResources = loadShared("ClassResources")
local GridBattle = loadShared("GridBattle")

local Bot = {}

-- 기술마다 실제로 깎은 체력(등급 1배 환산) 합·횟수·맞힌 적 수 합. 한 번 돌리는 동안 계속 쌓인다
local learned: { [string]: { Sum: number, Count: number, Hits: number } } = {}
local all = { Sum = 0, Count = 0 }

-- 카드 값어치(머리 주석). 다섯 번 써 보기 전에는 적힌 피해 × 맞는 적 수
local SUPPORT = 1.5 -- 지원기 값어치 = 평균짜리 공격의 이만큼. 0.2~4 중 715조합 평균 승이 가장 높은 값

-- 자원으로 도는 기술은 지금 쓸 값어치(0~1)를 곱한다 — 사람이라면 허물 벽이 찼는데 제 살을 깎거나 빈손으로 약재를 갈지 않는다(2026-12-20)
local R = ClassResources
local READY: { [string]: (has: (string) -> number) -> number } = {
	SelfCarve = function(has) return if has(R.RUIN) <= 2 then 1 else 0.05 end,
	TearDown = function(has) return 0.25 + 0.15 * has(R.RUIN) end,
	Grind = function(has) return if has(R.HERB) >= 3 then 1 else 0.05 + 0.2 * has(R.HERB) end,
	Mix = function(has) return math.clamp(math.min(has(R.EXTRACT), has(R.EMPTY_BOTTLE)) / 3, 0.05, 1) end,
	Throw = function(has) return if has(R.POISON_BOTTLE) + has(R.FIRE_BOTTLE) + has(R.OIL_BOTTLE) > 0 then 1 else 0.3 end,
	Magnetosphere = function(has) return if has(R.RESONATE) == 0 or has(R.FIELD) > 0 and has(R.RESONATE) >= 3 then 0.3 else 1 end,
	Converge = function(has) return if has(R.RESONATE) >= 3 then 1 else 0.1 + 0.15 * has(R.RESONATE) end,
	Flare = function(has) return if has(R.RESONATE) >= 3 then 0.6 else 1.2 end,
	-- 전쟁광: 지금 상태의 증표가 8 넘게 찼을 때만 칼을 바꿔 쥔다
	CarnageSwap = function(has) return if (if has(R.ORDER) > 0 then has(R.DISCIPLINE) else has(R.CHAOS)) >= 8 then 4 else 0.02 end,
}

-- 지금 쓰면 맞는 적 수(3 까지만 센다)
local function hitCount(state: any, unitId: string, skillId: string): number
	local ok, preview = pcall(GridBattle.PreviewCells, state, unitId, skillId)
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
	return math.min(hits, 3)
end

local function worth(state: any, card: any, skills: { [string]: any }, view: any): number
	local skill = skills[view.SkillId]
	if not skill then
		return 0
	end
	local grade = GridBattle.GRADE_MULT[card.Grade] or 1
	local ready = READY[skill.Id]
	if ready then
		grade *= ready(function(id)
			return BattleStatus.Stack(state.Units[card.Unit].Status, id)
		end)
	end
	if skill.Damage <= 0 or (skill.Shape and skill.Shape.TargetSide == "Ally") then
		return (if skill.Cooldown and all.Count > 0 then SUPPORT * all.Sum / all.Count else 14) * grade
	end
	local hits = hitCount(state, card.Unit, skill.Id)
	local known = learned[skill.Id]
	return (if known and known.Count >= 5 then known.Sum / known.Hits else skill.Damage) * grade * hits
end

local function foeHealth(state: any): number
	local sum = 0
	for _, unit in state.Units do
		sum += if unit.Side == "Enemy" then math.max(0, unit.Health) else 0
	end
	return sum
end

local function allyHealth(state: any): number
	local sum = 0
	for _, unit in state.Units do
		sum += if unit.Side == "Ally" and not unit.Summon and not unit.Twin then math.max(0, unit.Health) else 0
	end
	return sum
end

-- 지금 자리로 적 차례가 오면 파티가 입을 위력(갈라진 땅까지)
local function danger(state: any): number
	local sum = 0
	for _, load in GridBattle.Foresee(state).Load do
		sum += load
	end
	for _, crack in state.Cracks or {} do
		local id = BattleGrid.Occupant(state.Grid, "Ally", crack.X, crack.Y)
		sum += if id and state.Units[id] then state.Units[id].MaxHealth * GridBattle.CRACK_HURT else 0
	end
	return sum
end

-- 발걸음 쓰기: 발걸음 하나에 위험을 가장 많이 줄이는 이동(겹치면 비켜설 칸까지)을 남은 만큼 되풀이한다
Bot.Dodged = { Danger = 0, Clear = 0 } -- 위험했던 턴 · 그중 하나도 안 맞게 된 턴
local function sidestep(state: any)
	local now = danger(state)
	if now <= 0 then
		return
	end
	Bot.Dodged.Danger += 1
	for _ = 1, GridBattle.STEPS do
		local best, bestGain = nil, 0
		for _, unit in GridBattle.Allies(state) do
			for key, cost in GridBattle.StepReach(state, unit.Id) do
				if cost > GridBattle.StepsLeft(state) then
					continue
				end
				local x, y = string.match(key, "(%d+),(%d+)")
				local cx, cy = tonumber(x) :: number, tonumber(y) :: number
				local other = BattleGrid.Occupant(state.Grid, "Ally", cx, cy)
				local pushes: { any } = { false }
				if other then
					pushes = {}
					for _, who in { unit.Id, other } do
						for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
							table.insert(pushes, { Who = who, X = cx + d[1], Y = cy + d[2] })
						end
					end
				end
				for _, push in pushes do
					if GridBattle.PlaceUnit(state, unit.Id, cx, cy, push or nil) then
						local gain = (now - danger(state)) / math.max(cost, 0.5)
						if gain > bestGain then
							best, bestGain = { unit.Id, cx, cy, push or nil }, gain
						end
						assert(GridBattle.UndoStep(state))
					end
				end
			end
		end
		if not best then
			break
		end
		assert(GridBattle.PlaceUnit(state, best[1], best[2], best[3], best[4]))
		now = danger(state)
	end
	Bot.Dodged.Clear += if now <= 0 then 1 else 0
end

-- 돌려주는 것: 턴 수. loss = { Act, Foe, End } 를 넘기면 아군 체력이 어디서 깎였는지(내 행동 · 적 공격 · 턴 끝) 더해 준다
function Bot.Fight(state: any, rng: () -> number, dodge: number, maxTurns: number, loss: any?): number
	local turns = 0
	while state.Outcome == "Ongoing" and turns < maxTurns do
		turns += 1
		GridBattle.EnemyPlan(state, rng)
		-- 비켜서기: 턴마다 dodge 확률로 한다
		if rng() < dodge then
			sidestep(state)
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
			local foe = foeHealth(state)
			local entry = state.Round.Cards and state.Round.Cards[state.Round.Next]
			local hits = if entry and entry.SkillId then math.max(1, hitCount(state, actor, entry.SkillId)) else 1
			GridBattle.ResolveUnitSkill(state, actor, rng)
			local done = math.max(0, foe - foeHealth(state)) / (GridBattle.GRADE_MULT[entry and entry.Grade] or 1)
			local id = state.Units[actor].LastSkillId
			if id and done > 0 then
				local known = learned[id] or { Sum = 0, Count = 0, Hits = 0 }
				learned[id] = known
				known.Sum, known.Count, known.Hits = known.Sum + done, known.Count + 1, known.Hits + hits
				all.Sum, all.Count = all.Sum + done, all.Count + 1
			end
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
