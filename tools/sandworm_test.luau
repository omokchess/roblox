--[[
	sandworm_test.luau — 샌드웜(KingSand) 규칙 시험(2026-12-26).  lune run tools/sandworm_test.luau
	3×4 칸 · 공격마다 뼈 셋 · 밟아 부수기 · 공격으로 부수기 · 삼키기/자기 진영 먹기 → [포식] · [포식] 수만큼 몰아치기 후 소모 · 안전 칸 · 그로기.
]]
local loadShared = require("./lune_env")
local BattleGrid, BattleStatus, GridBattle = loadShared("BattleGrid"), loadShared("BattleStatus"), loadShared("GridBattle")
local GroggyGauge = loadShared("GroggyGauge")
loadShared("AbilityCards/init").Register()

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end
local seed = 5
local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end
local function battle(cells: { { number } }): (any, any)
	local list = {}
	for _, at in cells do
		table.insert(list, { ClassId = "WallMason", X = at[1], Y = at[2], Cards = {}, Name = "시험", Health = 50000, Power = 10, Stamina = 999 })
	end
	local state = GridBattle.NewParty(1, list, { Name = "시험", Enemies = { "KingSand" }, HealthScale = 1000, PowerScale = 1 }, { SkipValidate = true })
	return state, state.Units.enemy1
end
local function gorge(worm: any): number
	return BattleStatus.Stack(worm.Status, "Gorge")
end
local function turn(state: any)
	GridBattle.ResolveEnemyPhase(state)
	GridBattle.EndTurn(state)
end

-- 크기: 세 줄 × 네 칸
local state, worm = battle({ { 1, 1 }, { 3, 2 }, { 5, 3 } })
check(#worm.Block == 12, "열두 칸")
for y = 1, 3 do
	check(BattleGrid.UnitInLane(state.Grid, "Enemy", "enemy1", y), "세 줄 모두")
end
-- 첫 턴: 뼈가 없으니 삼키기 한 번, 끝나면 뼈 셋
GridBattle.EnemyPlan(state, rng)
check(#worm.Plans == 1 and worm.Plans[1].SkillId == "SandDevour" and #worm.Plans[1].Cells == 6, "첫 턴은 삼키기(줄 하나)")
turn(state)
check(#state.Bones == 3 and gorge(worm) == 0, "공격 뒤 뼈 셋")

-- 뼈를 손으로 놓고 센다: 아군 줄 2에 셋(하나는 밟음), 자기 진영 5·6열에 둘
state, worm = battle({ { 1, 2 }, { 6, 1 }, { 6, 3 } })
check(BattleGrid.CellOf(state.Grid, "enemy1").X == 1, "앞에서부터 선다")
state.Bones = { { Side = "Ally", X = 1, Y = 2 }, { Side = "Ally", X = 3, Y = 2 }, { Side = "Ally", X = 4, Y = 2 }, { Side = "Ally", X = 2, Y = 1 }, { Side = "Enemy", X = 5, Y = 1 }, { Side = "Enemy", X = 6, Y = 3 } }
GridBattle.EnemyPlan(state, rng)
check(worm.Plans[1].Cells[1][2] == 2, "뼈가 가장 많은 줄을 고름")
turn(state)
check(gorge(worm) == 4, "삼킨 둘(밟은 것 빼고) + 자기 진영 둘 = 4, 실제 " .. gorge(worm))
check(BattleGrid.CellOf(state.Grid, "enemy1").X == 3, "뼈 있는 뒤쪽으로 옮김")
check(#state.Bones == 1 + 3, "남은 하나 + 새 셋")

-- 몰아치기: [포식] 수만큼, 안전 칸은 남기고, 쓰고 나면 소모
state.Bones = {}
GridBattle.EnemyPlan(state, rng)
check(#worm.Plans == 4 and #state.Planned == 4, "포식 4 = 네 번")
for _, plan in worm.Plans do
	check(plan.SkillId == "SandBarrage" and #plan.Cells == 4, "2×2")
end
check(GridBattle.SafeCellsEnough(state), "안전 칸")
local hits = #GridBattle.ResolveEnemyPhase(state)
check(hits >= 4, "안 비키면 번마다 맞음 " .. hits)
GridBattle.EndTurn(state)
check(gorge(worm) == 0 and #state.Bones == 3, "모두 소모, 뼈는 공격 한 번에 셋(번마다 셋이 아님)")
GridBattle.EnemyPlan(state, rng)
check(worm.Plans[1].SkillId == "SandDevour", "다음은 삼키기")

-- 상한 6 · 여섯 번이어도 안전 칸 (씨앗 여럿)
for _ = 1, 200 do
	state, worm = battle({ { math.floor(rng() * 6) + 1, 1 }, { math.floor(rng() * 6) + 1, 2 }, { math.floor(rng() * 6) + 1, 3 } })
	worm.Plans = { { SkillId = "SandDevour", Cells = {} } }
	BattleStatus.AddStack(worm.Status, "Gorge", 9, 6)
	GridBattle.EnemyPlan(state, rng)
	check(#worm.Plans == 6 and GridBattle.SafeCellsEnough(state), "여섯 번 · 안전 칸")
end

-- 아군 공격이 지나간 줄의 앞쪽 뼈가 부서진다
state, worm = battle({ { 1, 1 } })
GridBattle.EnemyPlan(state, rng)
local size = worm.Block
BattleGrid.Remove(state.Grid, "enemy1")
for _, c in size do
	c[1] += 2
end
BattleGrid.PlaceBlock(state.Grid, "enemy1", "Enemy", size)
state.Bones = { { Side = "Enemy", X = 1, Y = 1 }, { Side = "Enemy", X = 1, Y = 3 } }
local ok, why = GridBattle.ResolveSkill(state, 1, "Success", rng)
check(ok, why or "")
check(#state.Bones == 1 and state.Bones[1].Y == 3, "맞은 줄 앞의 뼈만 부서짐 " .. #state.Bones)

-- 그로기면 먹지도 뿌리지도 않는다
state, worm = battle({ { 1, 1 } })
GridBattle.EnemyPlan(state, rng)
state.Bones = { { Side = "Enemy", X = 5, Y = 1 } }
GroggyGauge.Add(worm.Groggy, 9999)
check(GroggyGauge.IsStunned(worm.Groggy), "그로기")
turn(state)
check(#state.Bones == 1 and gorge(worm) == 0, "그로기 동안 그대로")

-- 연출 사건: 맞으면 몇 번째·어느 칸인지, 아무도 안 맞아도 헛치는 연출(Cast) 하나
state, worm = battle({ { 1, 1 }, { 1, 2 } })
GridBattle.EnemyPlan(state, rng)
local lane = worm.Plans[1].Cells[1][2]
state.Events = {}
GridBattle.ResolveEnemyPhase(state)
check(lane == 3 or (state.Events[1].Kind == "EnemyAttack" and state.Events[1].Strike == 1 and #state.Events[1].Cells == 6), "맞은 사건에 칸")
worm.Plans[1].Cells = { { 6, 3 } }
state.Events = {}
GridBattle.ResolveEnemyPhase(state)
check(#state.Events == 1 and state.Events[1].Kind == "Cast" and #state.Events[1].Cells == 1, "헛친 연출")
-- 땅울림: 남은 [포식] × 공격력 20% 를 아군 모두가 받는다(비켜서도). 2페이즈: 삼키기 + 몰아치기를 한 턴에, 뼈 여섯, 안전 칸은 남는다
state, worm = battle({ { 1, 1 }, { 3, 2 } })
GridBattle.EnemyPlan(state, rng)
state.Bones = {}
worm.Plans[1].Cells = { { 6, 3 } }
BattleStatus.AddStack(worm.Status, "Gorge", 5, 6)
local before2 = {}
for id, u in state.Units do
	before2[id] = u.Health
end
turn(state)
local hurt = 0
for id, u in state.Units do
	if u.Side == "Ally" then
		check(before2[id] - u.Health == 11, "땅울림 11(공격력 11 × 0.2 × 5), 실제 " .. before2[id] - u.Health)
		hurt += 1
	end
end
check(hurt == 2, "아군 모두")
worm.Health = math.floor(worm.MaxHealth * 0.5)
for _ = 1, 100 do
	BattleStatus.AddStack(worm.Status, "Gorge", 6, 6)
	GridBattle.EnemyPlan(state, rng)
	check(#worm.Plans == 7 and worm.Plans[1].SkillId == "SandDevour" and worm.Plans[7].SkillId == "SandBarrage", "한 턴에 둘 다")
	check(GridBattle.SafeCellsEnough(state), "2페이즈 안전 칸")
end
state.Bones = {}
turn(state)
check(#state.Bones == 6 and gorge(worm) == 0, "공격 둘 = 뼈 여섯, 포식 소모 " .. #state.Bones)
-- 음악가 Cresc. al forte: 단계마다 앞·위·아래로 넓어진다(판은 세 줄)
local BattleSkills = loadShared("BattleSkills")
local forte = BattleSkills.ById("CrescendoAlForte")
local before = 0
for grow = 0, 3 do
	local cells = BattleSkills.Cells(state.Grid, "Ally", 1, forte.Shape, grow, 1)
	local low = 0
	for _, c in cells do
		low = math.max(low, c.Y)
	end
	check(#cells > before and low == math.min(3, 2 + grow), "넓어짐 " .. grow .. " 칸 " .. #cells .. " 아래 " .. low)
	before = #cells
end

-- 보호막이 받은 피해도 준 피해로 뜨고(0 이 아니라), 비례하는 뒤 타격도 나간다(2026-12-26)
local function hitWith(shield: number): (number, number)
	local s = GridBattle.NewParty(1, { { ClassId = "Puppeteer", X = 2, Y = 2, Cards = {}, Name = "시험", Health = 60, Power = 10 } }, { Name = "시험", Enemies = { "KingSand" }, HealthScale = 1, PowerScale = 1 }, { SkipValidate = true })
	local foe = s.Units.enemy1
	foe.Status.Shield = shield
	local before = foe.Health + shield
	GridBattle.ResolveSkill(s, 1, "Perfect", function()
		return 0.5
	end, "Constrict")
	local shown = 0
	for _, list in s.Events[#s.Events].Hits do
		for _, h in list do
			shown += h.Damage
		end
	end
	return before - foe.Health - foe.Status.Shield, shown
end
local bare, bareShown = hitWith(0)
for _, shield in { 6500, 9 } do
	local lost, shown = hitWith(shield)
	check(lost == bare and shown == bareShown and shown > 0, string.format("보호막 %d: 깎임 %d/%d 표시 %d/%d", shield, lost, bare, shown, bareShown))
end

state.Bones = { { Side = "Ally", X = 1, Y = 1 } }
check(GridBattle.Snapshot(state).Bones, "스냅샷에 뼈")
print("SANDWORM TEST PASSED")
