--[[
	step_test.luau — 발걸음(회사/발걸음_사양.md) 규칙 점검. 2026-12-27.
	  lune run tools/step_test.luau
]]
local loadShared = require("./lune_env")
local BattleGrid = loadShared("BattleGrid")
local BattleStatus = loadShared("BattleStatus")
local BattleSkills = loadShared("BattleSkills")
local EnemyDefinitions = loadShared("EnemyDefinitions")
local GridBattle = loadShared("GridBattle")
local R = loadShared("ClassResources")
local TowerDefinitions = loadShared("TowerDefinitions")
loadShared("AbilityCards/init").Register()

local seed = 7
local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end
local function make(members: { any }, enemies: { string }?, turn: number?): any
	for _, m in members do
		m.Health = m.Health or 1000
	end
	local state = GridBattle.NewParty(1, members, { Enemies = enemies or { "Slime" }, HealthScale = 100, PowerScale = 1 }, { Draw = true })
	state.Turn = turn or 2
	GridBattle.DrawHands(state, rng)
	return state
end
local function at(state: any, id: string): string
	local c = BattleGrid.CellOf(state.Grid, id)
	return c.X .. "," .. c.Y
end
local function eq(a: any, b: any, what: string)
	assert(a == b, string.format("%s: %s ≠ %s", what, tostring(a), tostring(b)))
end
local place = GridBattle.PlaceUnit

-- 1. 세 칸을 나눠 쓰고, 모자라면 거절, 무르면 돌아온다
local s = make({ { ClassId = "Pulsar", X = 1, Y = 1 }, { ClassId = "Musician", X = 4, Y = 3 } })
assert(place(s, "player", 3, 1))
eq(GridBattle.StepsLeft(s), 1, "두 칸 뒤 남은 발걸음")
assert(not place(s, "ally2", 4, 1), "두 칸은 모자라야")
assert(place(s, "ally2", 4, 2))
eq(GridBattle.StepsLeft(s), 0, "다 씀")
assert(GridBattle.UndoStep(s) and GridBattle.UndoStep(s))
eq(GridBattle.StepsLeft(s), 3, "무르기 뒤")
eq(at(s, "player") .. " " .. at(s, "ally2"), "1,1 4,3", "무르기 자리")
assert(not GridBattle.UndoStep(s), "더 무를 것 없음")
eq(s.Units.ally2.Moved == true or s.Moved, false, "안 움직인 것으로")

-- 2. 첫 턴은 공짜(멀리 맞바꾸기까지)
s = make({ { ClassId = "Pulsar", X = 1, Y = 1 }, { ClassId = "Musician", X = 6, Y = 3 } }, nil, 1)
assert(place(s, "player", 6, 3))
eq(at(s, "player") .. " " .. at(s, "ally2") .. " " .. GridBattle.StepsLeft(s), "6,3 1,1 3", "첫 턴 맞바꾸기")

-- 3. 겹침: 누가 어디로 비켜설지
local function pair(first: string?): any
	return make({ { ClassId = first or "Pulsar", X = 2, Y = 2 }, { ClassId = "Musician", X = 3, Y = 2 }, { ClassId = "WallMason", X = 3, Y = 3 } })
end
s = pair()
assert(place(s, "player", 3, 2, { Who = "ally2", X = 3, Y = 1 }))
eq(at(s, "player") .. " " .. at(s, "ally2") .. " " .. GridBattle.StepsLeft(s), "3,2 3,1 2", "밀기")
GridBattle.UndoStep(s)
eq(at(s, "player") .. " " .. at(s, "ally2") .. " " .. GridBattle.StepsLeft(s), "2,2 3,2 3", "밀기 무르기")
assert(place(s, "player", 3, 2, { Who = "player", X = 4, Y = 2 }))
eq(at(s, "player") .. " " .. at(s, "ally2") .. " " .. GridBattle.StepsLeft(s), "4,2 3,2 2", "내가 비켜서기")
s = pair()
assert(not place(s, "player", 3, 2, { Who = "ally2", X = 3, Y = 3 }), "막힌 칸으로는 못 민다")
assert(not place(s, "player", 3, 2, { Who = "ally2", X = 5, Y = 2 }), "보통 유닛은 한 칸만")
assert(not place(s, "player", 3, 2, { Who = "player", X = 2, Y = 2 }), "제자리 거절")
assert(not place(s, "player", 3, 2, { Who = "ally3", X = 2, Y = 2 }), "남의 유닛 거절")
assert(place(s, "player", 3, 2), "고르지 않으면 맞바꾸기")
eq(at(s, "ally2"), "2,2", "맞바꾸기")
s = pair("Berserker")
assert(place(s, "player", 3, 2, { Who = "ally2", X = 5, Y = 2 }), "전쟁광은 두 칸")

-- 4. 묶임은 두 배, 청의 검사 첫 칸 공짜
s = pair()
BattleStatus.AddStack(s.Units.player.Status, R.BIND, 1, 1)
eq(GridBattle.StepReach(s, "player")["2,1"], 2, "묶인 한 칸")
s = pair("AzureBlade")
assert(place(s, "player", 2, 1))
eq(GridBattle.StepsLeft(s), 3, "청의 검사 첫 칸")
eq(GridBattle.StepReach(s, "player")["1,1"], 1, "둘째 칸부터는 하나")
GridBattle.UndoStep(s)
eq(GridBattle.StepReach(s, "player")["2,1"], 0, "무르면 다시 공짜")

-- 5. 퀘이사: 움직이면 끊기는 차징도 무르면 돌아온다
s = make({ { ClassId = "Quasar", X = 2, Y = 2 }, { ClassId = "Musician", X = 5, Y = 2 } })
BattleStatus.AddStack(s.Units.player.Status, R.CHARGE, 2, 3)
place(s, "player", 2, 1)
eq(BattleStatus.Stack(s.Units.player.Status, R.CHARGE), 0, "차징 끊김")
GridBattle.UndoStep(s)
eq(BattleStatus.Stack(s.Units.player.Status, R.CHARGE), 2, "차징 복구")

-- 6. 발걸음 둘 → 리롤 하나. 쓴 뒤에는 못 무르고, 그 앞 이동은 무를 수 있다
s = pair()
place(s, "player", 1, 2)
assert(GridBattle.TradeSteps(s) and not GridBattle.TradeSteps(s))
for _ = 1, 3 do
	assert(GridBattle.Reroll(s, "Grade", rng))
end
assert(not GridBattle.Reroll(s, "Grade", rng), "넷째는 안 됨")
assert(GridBattle.UndoStep(s))
eq(at(s, "player") .. " " .. GridBattle.StepsLeft(s), "2,2 1", "쓴 리롤은 남고 이동만 무름")

-- 7. 버티고 선 자세
s = pair()
place(s, "player", 1, 2)
GridBattle.BeginTurn(s)
local function planted(id: string): boolean
	for _, m in s.Units[id].Status.Modifiers do
		if m.Source == "버티고 선 자세" and m.Value == GridBattle.PLANTED then
			return true
		end
	end
	return false
end
eq(planted("player"), false, "움직인 유닛")
eq(planted("ally3"), true, "버틴 유닛")

-- 8. 적이 민다: 미리 본 자리 = 실제 자리, 뒤에 아군이 있으면 버틴다
local function charge(members: { any }): any
	local state = make(members, { "Slime" })
	BattleGrid.Move(state.Grid, "enemy1", 1, 2)
	state.Units.enemy1.SkillIndex = 1
	state.Planned = { "enemy1" }
	return state
end
s = charge({ { ClassId = "Pulsar", X = 2, Y = 2 }, { ClassId = "Musician", X = 5, Y = 3 } })
local saw = GridBattle.Foresee(s)
eq(#saw.Shoves, 1, "밀림 예고")
eq(at(s, "player"), "2,2", "미리 보기는 판을 안 건드린다")
s.Round.Phase = "Enemy"
GridBattle.ResolveEnemyPhase(s, rng)
eq(at(s, "player"), saw.Shoves[1].ToX .. "," .. saw.Shoves[1].ToY, "밀린 자리")
s = charge({ { ClassId = "Pulsar", X = 2, Y = 2 }, { ClassId = "Musician", X = 3, Y = 2 }, { ClassId = "WallMason", X = 4, Y = 2 } })
for _, shove in GridBattle.Foresee(s).Shoves do
	assert(shove.Id ~= "player" or not shove.ToX, "뒤가 막히면 버틴다")
end

-- 9. 월 필그림이 옆 아군 대신 맞는다. 끄면 안 맞는다
s = charge({ { ClassId = "Pulsar", X = 2, Y = 2 }, { ClassId = "WallPilgrim", X = 2, Y = 1 } })
eq(GridBattle.Foresee(s).Hits.ally2, 1, "대신 맞기")
GridBattle.SetCover(s, "ally2", false)
eq(GridBattle.Foresee(s).Hits.ally2, nil, "끔")

-- 10. 큰 공격: 한 턴 앞 예고 그대로 나오고, 빈칸이 갈라지고, 다음 턴 끝에 다친다
s = make({ { ClassId = "Pulsar", X = 2, Y = 2 }, { ClassId = "Musician", X = 5, Y = 3 } }, { "SlimeKing" })
GridBattle.EnemyPlan(s, rng)
local king = s.Units.enemy1
local told = assert(king.Foretell, "두 턴 앞 예고")
GridBattle.EndTurn(s)
GridBattle.EnemyPlan(s, rng)
eq(king.Plans[1].SkillId, told.SkillId, "예고한 공격")
eq(king.Plans[1].Cells, told.Cells, "예고한 칸")
assert(#GridBattle.SafeCells(s) >= 3)
s.Round.Phase = "Enemy"
GridBattle.ResolveEnemyPhase(s, rng)
assert(#s.Cracks >= 4, "빈칸이 갈라짐")
GridBattle.EndTurn(s)
assert(#s.Cracks >= 4, "다음 턴까지 남음")
local hurt = s.Units.player
BattleGrid.Move(s.Grid, "player", s.Cracks[1].X, s.Cracks[1].Y)
local before = hurt.Health
GridBattle.SettleCracks(s)
eq(#s.Cracks, 0, "메워짐")
assert(math.abs(before - hurt.Health - hurt.MaxHealth * GridBattle.CRACK_HURT) <= hurt.MaxHealth * 0.01, "갈라진 땅 피해")

-- 11. 나눠 맞기: 둘이 서면 절반, 아무도 없으면 모두
local function share(cells: { { number } }): { number }
	local state = make({ { ClassId = "Musician", X = 1, Y = 1 }, { ClassId = "Quasar", X = 2, Y = 1 } }, { "KingMoss" }, 4)
	local foe = state.Units.enemy1
	foe.Plans = { { SkillId = "KingShare", Strike = 1, Cells = cells } }
	foe.Plan = foe.Plans[1]
	state.Planned = { "enemy1" }
	state.Round.Phase = "Enemy"
	foe.Power = 100 -- 보호막·벽에 다 막히지 않을 만큼
	local out = {}
	for _, r in GridBattle.ResolveEnemyPhase(state, rng) do
		table.insert(out, r.Taken)
	end
	return out
end
local two, one, none = share({ { 1, 1 }, { 2, 1 }, { 1, 2 }, { 2, 2 } }), share({ { 1, 1 }, { 1, 2 } }), share({ { 5, 2 }, { 6, 2 } })
eq(#two, 2, "둘이 나눔")
eq(#one, 1, "혼자")
eq(#none, 2, "비면 모두")
assert(two[1] < one[1] * 0.7, "나눈 피해가 더 작다: " .. two[1] .. " / " .. one[1])

-- 12. 잡몹 싸움은 늘 다섯 이상
for _, theme in TowerDefinitions.THEMES do
	for _, lists in { theme.Battles, theme.Elites } do
		for _, list in lists do
			assert(#list >= EnemyDefinitions.CROWD, theme.Name .. " 편성이 다섯보다 적다")
		end
	end
end
eq(#EnemyDefinitions.Crowd({ "SlimeAshen", "SlimeFire" }), 5, "들판 채우기")
eq(#EnemyDefinitions.Crowd({ "KingLava" }), 1, "보스는 그대로")
assert(BattleSkills.ById("KingCrush"))
print("발걸음 점검 통과")
