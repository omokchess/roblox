--[[
	mob_test.luau — 새 몹 셋(프레쉬룸·덩굴늑대·얼굴없는 개구리)의 규칙 시험(2026-12-20 회사/몹_사양.md 2절).
	  lune run tools/mob_test.luau
	스킬 일곱의 효과 · [포자] 4→5→10·만료 · 히트 앤 런 한 번 회피 · [진흙] 이동 제한(여러 번 끌기·자리 바꾸기) ·
	진흙 웅덩이(칸 막기·풀림·안전 칸 규칙) · 하울링 재사용 · 슬라임 난수 수 · 모르는 스킬 Id. 실패하면 오류로 끝난다.
]]
local loadShared = require("./lune_env")

local BattleGrid = loadShared("BattleGrid")
local BattleSkills = loadShared("BattleSkills")
local BattleStatus = loadShared("BattleStatus")
local EnemyDefinitions = loadShared("EnemyDefinitions")
local GridBattle = loadShared("GridBattle")
local TowerDefinitions = loadShared("TowerDefinitions")
loadShared("AbilityCards/init").Register()

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end

local seed = 11
local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end

local function member(x: number, y: number): any
	return { ClassId = "WallMason", X = x, Y = y, Cards = {}, Name = "시험", Health = 5000, Power = 10, Stamina = 999 }
end

-- members = 아군 칸 목록, cells = 적 칸 목록. 적 치명타는 꺼 둔다(피해를 딱 떨어지게 센다)
local function battle(members: { { number } }, enemies: { string }, cells: { { number } }?, healthScale: number?): any
	local list = {}
	for _, at in members do
		table.insert(list, member(at[1], at[2]))
	end
	local state = GridBattle.NewParty(1, list, {
		Name = "시험",
		Enemies = enemies,
		Cells = cells or { { 1, 1 } },
		HealthScale = healthScale or 1000,
		PowerScale = 1,
	}, { SkipValidate = true })
	for _, foe in GridBattle.AliveEnemies(state) do
		BattleStatus.AddModifier(foe.Status, "CritChance", -1, -1, "시험")
	end
	return state
end

local function skillIndex(enemy: any, skillId: string): number
	for index, skill in BattleSkills.EnemyList(enemy.DefId) do
		if skill.Id == skillId then
			return index
		end
	end
	error("그 적의 스킬이 아니다: " .. skillId)
end

-- 이 적이 이번 턴에 skillId 를 쓰는 것으로 예고한다
local function plan(state: any, enemyId: string, skillId: string)
	local enemy = state.Units[enemyId]
	enemy.SkillIndex = skillIndex(enemy, skillId)
	state.Planned = { enemyId }
end

local function modifier(unit: any, kind: string): any
	for _, m in unit.Status.Modifiers do
		if m.Kind == kind then
			return m
		end
	end
	return nil
end

-- foe 가 skillId 로 player 를 한 번 친다(실패 등급). 돌려주는 값: 받은 피해
local function hit(state: any, foeId: string, skillId: string, grade: string?): number
	local me = GridBattle.Ally(state)
	local before = me.Health
	local ok = GridBattle.ResolveDodge(state, foeId, (grade or "Fail") :: any, nil, BattleSkills.ById(skillId))
	check(ok, skillId .. " 판정")
	return before - me.Health
end

--=== 정의 ===--
do
	for _, id in { "Freshroom", "VineWolf", "FacelessFrog" } do
		check(EnemyDefinitions.IsValid(id), id .. " 정의")
		for _, skillId in EnemyDefinitions.Get(id).Skills :: any do
			check(BattleSkills.ById(skillId) ~= nil, id .. " 스킬 " .. skillId)
		end
	end
	local freshroom, wolf, frog = EnemyDefinitions.Get("Freshroom"), EnemyDefinitions.Get("VineWolf"), EnemyDefinitions.Get("FacelessFrog")
	check(freshroom.MaxHealth == 34 and freshroom.Power == 6, "프레쉬룸 34/6")
	check(wolf.MaxHealth == 58 and wolf.Power == 7, "덩굴늑대 58/7")
	check(frog.MaxHealth == 64 and frog.Power == 7, "개구리 64/7")
	check(#BattleSkills.Mobs() == 12, "몹 스킬 열둘(새 몹 일곱 + 올드룸 셋 + 샌드웜 둘)")
	check(#BattleSkills.EnemyList("Slime") == 2 and BattleSkills.EnemyList("Slime") == BattleSkills.Enemy(), "슬라임은 옛 스킬 둘")
	check(#BattleSkills.EnemyList("모르는적") == 2, "모르는 적은 슬라임 공격 둘")
	check(BattleSkills.OfEnemy("VineWolf", 99).Id == "VineHowl" and BattleSkills.OfEnemy("VineWolf", "x").Id == "VineWhip", "번호는 목록 안으로 접힌다")
	print("정의 OK")
end

--=== 스킬마다 효과 ===--
do
	-- 피해 = 공격력 + 스킬 피해 (QTE 실패 ×1, 치명타 끔)
	local cases = {
		{ "Freshroom", "HitAndRun", 6 + 9 },
		{ "VineWolf", "VineWhip", 7 + 13 },
		{ "VineWolf", "VineBite", 7 + 14 },
		{ "FacelessFrog", "FrogPounce", 7 + 18 },
		{ "FacelessFrog", "MudSpit", 7 + 10 },
	}
	for _, case in cases do
		local state = battle({ { 1, 1 } }, { case[1] :: string })
		local taken = hit(state, "enemy1", case[2] :: string)
		check(taken == case[3], string.format("%s 피해 %d (받은 %d)", case[2], case[3] :: number, taken))
	end

	-- 히트 앤 런: 닿으면 [포자] 3. 다 피하면(성공) 걸리지 않는다
	local state = battle({ { 1, 1 } }, { "Freshroom" })
	local me = GridBattle.Ally(state)
	check(hit(state, "enemy1", "HitAndRun", "Success") == 0 and BattleStatus.Total(me.Status, "Spore") == 0, "피하면 [포자] 없음")
	hit(state, "enemy1", "HitAndRun")
	local spore = modifier(me, "Spore")
	check(spore and spore.Value == 3 and spore.Turns == 3, "히트 앤 런: [포자] 3 · 걸린 턴 + 2턴")

	-- 물어뜯기: [출혈] 3
	state = battle({ { 1, 1 } }, { "VineWolf" })
	hit(state, "enemy1", "VineBite")
	check(GridBattle.Ally(state).Status.Bleed == 3, "물어뜯기: [출혈] 3")
	hit(state, "enemy1", "VineWhip")
	check(GridBattle.Ally(state).Status.Bleed == 3, "덩굴 채찍은 [출혈] 없음")

	-- 진흙 뱉기: [진흙]
	state = battle({ { 1, 1 } }, { "FacelessFrog" })
	hit(state, "enemy1", "MudSpit")
	local mud = modifier(GridBattle.Ally(state), "Mud")
	check(mud and mud.Turns == 3, "진흙 뱉기: [진흙] 걸린 턴 + 2턴")
	hit(state, "enemy1", "MudSpit")
	local count = 0
	for _, m in GridBattle.Ally(state).Status.Modifiers do
		count += if m.Kind == "Mud" then 1 else 0
	end
	check(count == 1, "[진흙]은 다시 맞아도 하나(2턴을 다시 센다)")

	-- 하울링: 피해 0 · 피할 수 없음 · 아군 전체 [치명타 확률] −15%p 2턴
	state = battle({ { 1, 1 }, { 4, 2 }, { 6, 3 } }, { "VineWolf" })
	plan(state, "enemy1", "VineHowl")
	check(#GridBattle.ThreatenedAllies(state, state.Units.enemy1) == 3, "하울링은 아군 전체에 닿는다(다른 줄이어도)")
	check(GridBattle.IsUnavoidable(state, BattleSkills.ById("VineHowl") :: any), "하울링은 피할 수 없다")
	local before = {}
	for _, ally in GridBattle.Allies(state) do
		before[ally.Id] = ally.Health
	end
	GridBattle.ResolveEnemyPhase(state)
	for _, ally in GridBattle.Allies(state) do
		check(ally.Health == before[ally.Id], "하울링은 피해 0")
		local cut = modifier(ally, "CritChance")
		check(cut and math.abs(cut.Value + 0.15) < 1e-9 and cut.Turns == 3, "하울링: [치명타 확률] −15%p 걸린 턴 + 2턴")
	end
	GridBattle.ResolveEnemyPhase(state)
	check(#GridBattle.Ally(state).Status.Modifiers == 1, "하울링 효과는 겹치지 않는다")

	-- 진흙 웅덩이는 닿는 칸이 없다(위협이 아니다)
	state = battle({ { 1, 1 } }, { "FacelessFrog" })
	plan(state, "enemy1", "MudPool")
	check(#GridBattle.ThreatenedAllies(state, state.Units.enemy1) == 0 and #GridBattle.PlanThreatCells(state, state.Units.enemy1) == 0, "진흙 웅덩이는 위협이 아님")
	print("스킬 효과 OK")
end

--=== [포자]: 5마다 +1, 4→5→10, 2턴 뒤 한꺼번에 만료 ===--
do
	local state = battle({ { 1, 1 } }, { "VineWolf" })
	local me = GridBattle.Ally(state)
	local function whip(): number
		return hit(state, "enemy1", "VineWhip")
	end
	check(whip() == 20, "포자 0: 20")
	BattleStatus.AddSpore(me.Status, 4)
	check(whip() == 20, "포자 4: 그대로")
	BattleStatus.AddSpore(me.Status, 1)
	check(whip() == 21, "포자 5: +1")
	BattleStatus.AddSpore(me.Status, 5)
	check(whip() == 22, "포자 10: +2")
	check(hit(state, "enemy1", "VineWhip", "Success") == 0, "다 피한 공격에는 안 더해진다")
	-- 한 턴 지나도 있고(2턴 중 1턴), 쌓이면 2턴을 다시 센다
	GridBattle.EndTurn(state)
	check(BattleStatus.Total(me.Status, "Spore") == 10, "한 턴 뒤에도 그대로")
	BattleStatus.AddSpore(me.Status, 1)
	GridBattle.EndTurn(state)
	check(BattleStatus.Total(me.Status, "Spore") == 11, "쌓였으니 한 턴 더(2턴을 다시 셈)")
	GridBattle.EndTurn(state)
	check(BattleStatus.Total(me.Status, "Spore") == 11, "두 번째 턴까지 간다")
	GridBattle.EndTurn(state)
	check(BattleStatus.Total(me.Status, "Spore") == 0 and whip() == 20, "안 쌓으면 2턴 뒤 전부 사라짐")
	print("[포자] OK")
end

--=== 히트 앤 런: 쓴 뒤 다음 공격 한 번을 25% 확률로 피함 ===--
do
	local function trial(roll: number): (number, boolean)
		local state = battle({ { 1, 1 } }, { "Freshroom" })
		local foe = state.Units.enemy1
		plan(state, "enemy1", "HitAndRun")
		check(foe.Evade == nil, "쓰기 전엔 피하지 못한다")
		GridBattle.EndTurn(state)
		check(foe.Evade == 0.25, "쓴 뒤 피할 준비")
		local before = foe.Health
		GridBattle.ResolveSkill(state, 1, "Success", function()
			return roll
		end)
		local hurt = before - foe.Health
		check(foe.Evade == nil, "굴린 뒤에는 피하든 맞든 사라짐")
		-- 그다음 공격은 반드시 맞는다
		local mid = foe.Health
		GridBattle.EndTurn(state)
		GridBattle.ResolveSkill(state, 1, "Success", function()
			return 0.0
		end)
		check(foe.Health < mid, "두 번째 공격은 피하지 못한다")
		return hurt, hurt == 0
	end
	local hurt, dodged = trial(0.1)
	check(dodged and hurt == 0, "굴림 0.1 < 25%: 피함")
	hurt, dodged = trial(0.9)
	check(not dodged and hurt > 0, "굴림 0.9: 맞음")
	-- 25% 경계
	_, dodged = trial(0.2499)
	check(dodged, "굴림 0.2499: 피함")
	_, dodged = trial(0.25)
	check(not dodged, "굴림 0.25: 맞음")
	-- 안 쓴 적은 피하지 못한다
	local state = battle({ { 1, 1 } }, { "Freshroom" })
	local foe = state.Units.enemy1
	local before = foe.Health
	GridBattle.ResolveSkill(state, 1, "Success", function()
		return 0.0
	end)
	check(foe.Health < before, "히트 앤 런을 안 쓴 적은 맞음")
	print("히트 앤 런 OK")
end

--=== [진흙]: 한 턴에 상하좌우 한 칸 ===--
do
	-- 두 아군. 1번(3,2)이 진흙에 맞는다
	local state = battle({ { 3, 2 }, { 5, 3 } }, { "FacelessFrog" })
	local mudded = state.Units.player
	local other = state.Units.ally2
	local frog = state.Units.enemy1
	GridBattle.ResolveDodgeFor(state, "enemy1", "player", "Fail", nil, BattleSkills.ById("MudSpit"))
	-- 진흙은 맞은 턴이 아니라 다음 준비 단계부터 센다: 턴이 끝나고 새 턴을 시작해야 시작 칸이 정해진다
	GridBattle.EndTurn(state)
	frog.Cooldowns = { FrogPounce = 99, MudSpit = 99, MudPool = 99 }
	GridBattle.EnemyPlan(state, rng)
	check(mudded.MudFrom and mudded.MudFrom.X == 3 and mudded.MudFrom.Y == 2, "시작 칸이 적힌다")
	check(other.MudFrom == nil, "진흙 없는 아군은 제한 없음")

	local function place(id: string, x: number, y: number): boolean
		return (GridBattle.PlaceUnit(state, id, x, y))
	end
	check(not place("player", 5, 2), "두 칸은 못 감")
	check(not place("player", 4, 3), "대각선은 못 감(상하좌우만)")
	check(place("player", 4, 2), "한 칸은 감")
	check(not place("player", 5, 2), "여러 번 끌어도 시작 칸(3,2) 기준 — 또 한 칸은 못 감")
	check(place("player", 4, 1) == false, "시작 칸에서 대각선이라 못 감")
	check(place("player", 3, 2), "시작 칸으로 돌아오는 건 됨")
	check(place("player", 3, 3), "시작 칸에서 아래 한 칸")
	local _, why = GridBattle.PlaceUnit(state, "player", 5, 2)
	check(why ~= nil and string.find(why, "진흙") ~= nil, "거절 이유에 [진흙]이 나온다: " .. tostring(why))

	-- 자리 바꾸기: 둘 다 규칙을 지켜야 한다
	check(place("player", 3, 2), "다시 시작 칸")
	-- 진흙 없는 아군(5,3)이 진흙 아군(3,2)과 바꾸면 진흙 쪽이 (5,3)으로 가게 되니 거절
	check(not place("ally2", 3, 2), "바꾸면 진흙 아군이 두 칸 넘게 움직여 거절")
	-- 진흙 아군을 가까이 온 아군과 바꾸는 건 된다
	check(place("ally2", 4, 2), "진흙 없는 아군이 이웃 칸으로")
	check(place("player", 4, 2), "이웃과 바꾸기(둘 다 한 칸 이내)")
	check(GridBattle.CellOf(state, "player").X == 4 and GridBattle.CellOf(state, "ally2").X == 3, "바꿔졌다")
	-- 바꾼 짝이 진흙 아군을 되돌릴 때도 시작 칸 기준이라 허용
	check(place("player", 3, 2), "다시 맞바꿔 시작 칸으로")

	-- 솔로 이동(MoveAlly)도 같은 규칙
	check(not (GridBattle.MoveAlly(state, 6, 2)), "MoveAlly 도 한 칸 제한")

	-- 만료: 진흙은 맞은 다음 준비 단계 두 번을 묶는다
	GridBattle.EndTurn(state)
	GridBattle.EnemyPlan(state, rng)
	check(mudded.MudFrom ~= nil, "두 번째 준비 단계에도 묶인다")
	GridBattle.EndTurn(state)
	check(modifier(mudded, "Mud") == nil, "2턴 뒤 [진흙] 만료")
	GridBattle.EnemyPlan(state, rng)
	check(mudded.MudFrom == nil, "만료 뒤엔 시작 칸 기록 없음")
	check(place("player", 6, 2), "만료 뒤엔 멀리 갈 수 있음")
	print("[진흙] OK")
end

--=== 진흙 웅덩이 ===--
do
	local function frogBattle(members: { { number } }): any
		local state = battle(members, { "FacelessFrog" })
		-- 다른 스킬은 쉬게 해서 웅덩이만 고르게 한다
		state.Units.enemy1.Cooldowns = { FrogPounce = 99, MudSpit = 99 }
		return state
	end
	local state = frogBattle({ { 1, 1 }, { 6, 3 } })
	GridBattle.EnemyPlan(state, rng)
	local frog = state.Units.enemy1
	check(BattleSkills.OfEnemy("FacelessFrog", frog.SkillIndex).Id == "MudPool", "웅덩이를 고름")
	check(frog.Cooldowns.MudPool == 3, "재사용 3턴")
	check(#state.MudPools == 2, "빈 칸 둘을 막음")
	local pools = {}
	for _, pool in state.MudPools do
		check(not BattleGrid.IsEnabled(state.Grid, "Ally", pool.X, pool.Y), "막힌 칸")
		check(BattleGrid.Occupant(state.Grid, "Ally", pool.X, pool.Y) == nil, "빈 칸만 막음")
		check(pool.Turns == 2, "2턴")
		table.insert(pools, pool)
	end
	check(#GridBattle.Snapshot(state).MudPools == 2, "스냅샷에 막힌 칸")
	local blocked = pools[1]
	local ok, why = GridBattle.PlaceUnit(state, "player", blocked.X, blocked.Y)
	check(not ok and why ~= nil and string.find(why, "진흙 웅덩이") ~= nil, "막힌 칸에 못 놓고 이유가 나옴: " .. tostring(why))
	-- 첫 턴이 끝나도 한 턴 더 막혀 있다
	GridBattle.EndTurn(state)
	check(#state.MudPools == 2 and not BattleGrid.IsEnabled(state.Grid, "Ally", blocked.X, blocked.Y), "한 턴 뒤에도 막힘")
	GridBattle.EnemyPlan(state, rng)
	check(frog.Cooldowns.MudPool == 2, "재사용 대기 도는 중")
	check(BattleSkills.OfEnemy("FacelessFrog", frog.SkillIndex).Id ~= "MudPool", "쿨이 도는 동안은 안 고름")
	GridBattle.EndTurn(state)
	check(#state.MudPools == 0, "두 턴이 끝나면 풀림")
	for _, pool in pools do
		check(BattleGrid.IsEnabled(state.Grid, "Ally", pool.X, pool.Y), "칸이 다시 열림")
	end
	check(GridBattle.PlaceUnit(state, "player", blocked.X, blocked.Y), "열린 칸에는 놓을 수 있음")

	-- 안전 칸 규칙: 막은 뒤 안전 칸이 (산 아군 + 1)보다 적어지면 그만큼 덜 막는다
	-- 열려 있는 아군 칸을 4개로 줄이고 아군 둘(필요 3): 빈 칸 둘 중 하나만 막을 수 있다
	state = frogBattle({ { 1, 1 }, { 2, 1 } })
	local open = { { 1, 1 }, { 2, 1 }, { 3, 1 }, { 4, 1 } }
	for x = 1, 6 do
		for y = 1, 3 do
			local keep = false
			for _, c in open do
				keep = keep or (c[1] == x and c[2] == y)
			end
			BattleGrid.SetEnabled(state.Grid, "Ally", x, y, keep)
		end
	end
	GridBattle.EnemyPlan(state, rng)
	check(#state.MudPools == 1, "안전 칸이 모자라지 않을 만큼만 막음(1칸): " .. #state.MudPools)
	check(GridBattle.SafeCellsEnough(state), "막은 뒤에도 안전 칸이 충분")
	-- 이미 모자라면 하나도 안 막는다
	state = frogBattle({ { 1, 1 }, { 2, 1 } })
	for x = 1, 6 do
		for y = 1, 3 do
			BattleGrid.SetEnabled(state.Grid, "Ally", x, y, x <= 3 and y == 1)
		end
	end
	GridBattle.EnemyPlan(state, rng)
	check(#state.MudPools == 0, "안전 칸이 이미 빠듯하면 막지 않음")
	-- 막힌 칸 때문에 안전 칸 수가 줄어든 게 SafeCells 에 반영된다
	state = frogBattle({ { 1, 1 } })
	local safeBefore = #GridBattle.SafeCells(state)
	GridBattle.EnemyPlan(state, rng)
	check(#GridBattle.SafeCells(state) == safeBefore - 2, "SafeCells 에서 막힌 칸이 빠짐")
	print("진흙 웅덩이 OK")
end

--=== 하울링 재사용 3턴 ===--
do
	local state = battle({ { 1, 1 } }, { "VineWolf" })
	local wolf = state.Units.enemy1
	local used = {}
	for turn = 1, 90 do
		GridBattle.EnemyPlan(state, rng)
		if BattleSkills.OfEnemy("VineWolf", wolf.SkillIndex).Id == "VineHowl" then
			table.insert(used, turn)
		end
		GridBattle.EndTurn(state)
	end
	check(#used >= 5, "하울링이 가끔 나옴: " .. #used)
	for index = 2, #used do
		check(used[index] - used[index - 1] >= 4, string.format("하울링 사이는 4턴 이상(%d → %d)", used[index - 1], used[index]))
	end
	-- 슬라임은 쿨이 없다: 옛 난수 한 번 그대로(고른 번호 = floor(r × 2) + 1)
	for _, case in { { 0.1, 1 }, { 0.9, 2 } } do
		for _, id in { "Slime", "Freshroom" } do
			local s = battle({ { 1, 1 } }, { id })
			local calls = 0
			GridBattle.EnemyPlan(s, function()
				calls += 1
				return case[1]
			end)
			check(calls == 3, id .. " 난수는 이동 2번 + 스킬 1번: " .. calls)
			if id == "Slime" then
				check(s.Units.enemy1.SkillIndex == case[2], "슬라임 고른 번호 " .. case[2])
			end
		end
	end
	print("하울링·난수 OK")
end

--=== 올드룸 스킬 ===--
do
	local state = battle({ { 1, 1 } }, { "Freshroom" })
	local old = battle({ { 1, 1 } }, { "Oldroom" })
	check(#old.Units.enemy1.Cooldowns == 0, "올드룸 시작")
	check(hit(old, "enemy1", "SporeSlam") == 10 + 18 and BattleStatus.Total(GridBattle.Ally(old).Status, "Spore") == 5, "내려찍기 28 · [포자] 5")
	old = battle({ { 1, 1 } }, { "Oldroom" })
	check(hit(old, "enemy1", "SporeSweep") == 10 + 13 and BattleStatus.Total(GridBattle.Ally(old).Status, "Spore") == 3, "휩쓸기 23 · [포자] 3")
	old = battle({ { 1, 1 }, { 3, 2 } }, { "Oldroom" })
	plan(old, "enemy1", "SporeCloud")
	GridBattle.ResolveEnemyPhase(old)
	for _, ally in GridBattle.Allies(old) do
		check(ally.Health == 5000 and BattleStatus.Total(ally.Status, "Spore") == 5, "포자 구름: 피해 0 · 아군 전체 [포자] 5")
	end
	check(state.Units.enemy1.Grow ~= nil, "프레쉬룸은 자라는 중")
	print("올드룸 스킬 OK")
end

--=== 자라기: 세 번째 턴이 끝날 때 올드룸 ===--
do
	local state = battle({ { 1, 1 } }, { "Freshroom" }, nil, 10)
	local foe = state.Units.enemy1
	local maxBefore = foe.MaxHealth
	check(maxBefore == 340, "층 배율 10: 프레쉬룸 340")
	foe.Health = foe.MaxHealth / 2
	BattleStatus.AddModifier(foe.Status, "DamageDealt", -0.1, -1, "시험")
	GridBattle.EndTurn(state)
	check(foe.DefId == "Freshroom" and GridBattle.Snapshot(state).Units.enemy1.GrowLeft == 2, "첫 턴 끝: 남은 2")
	GridBattle.EndTurn(state)
	check(foe.DefId == "Freshroom" and GridBattle.Snapshot(state).Units.enemy1.GrowLeft == 1, "둘째 턴 끝: 남은 1")
	GridBattle.EndTurn(state)
	check(foe.DefId == "Oldroom" and foe.Name == "올드룸", "셋째 턴 끝에 올드룸")
	check(foe.MaxHealth == 1100 and foe.Power == 10, "층 배율을 먹인 체력 1100(110×10) · 공격력")
	check(math.abs(foe.Health / foe.MaxHealth - 0.5) < 0.01, "체력 비율 그대로(반)")
	check(BattleStatus.Total(foe.Status, "DamageDealt") == -0.1, "걸린 상태이상 그대로")
	check(BattleSkills.OfEnemy(foe.DefId, foe.SkillIndex).Id == "SporeSlam" and GridBattle.Snapshot(state).Units.enemy1.GrowLeft == nil, "올드룸 스킬 · 성장 표시 끝")
	local sawGrow = false
	for _, event in state.Events do
		sawGrow = sawGrow or (event.Kind == "Grow" and event.Actor == "enemy1" and event.To == "Oldroom")
	end
	check(sawGrow, "Grow 사건")
	check(GridBattle.Snapshot(state).Units.enemy1.DefId == "Oldroom", "스냅샷 DefId 가 바뀜")
	GridBattle.EndTurn(state)
	check(foe.DefId == "Oldroom", "더는 자라지 않음")
	-- 그로기여도 자란다 · 그 전에 쓰러지면 안 자란다
	state = battle({ { 1, 1 } }, { "Freshroom", "Freshroom" }, { { 1, 1 }, { 2, 2 } })
	local stunned, dead = state.Units.enemy1, state.Units.enemy2
	stunned.Groggy.Value = 1000
	dead.Alive = false
	BattleGrid.Remove(state.Grid, "enemy2")
	for _ = 1, 3 do
		GridBattle.EndTurn(state)
	end
	check(stunned.DefId == "Oldroom", "그로기여도 자람")
	check(dead.DefId == "Freshroom", "쓰러진 몹은 안 자람")
	print("자라기 OK")
end

--=== 왕 슬라임 2×2 ===--
do
	local king = EnemyDefinitions.Get("SlimeKing")
	check(king.Block and king.Block[1] == 2 and king.Block[2] == 2 and king.Scale == 3, "왕 2×2 · Scale 3")
	for _, id in { "KingMoss", "KingSand", "KingBog", "KingOre", "KingFrost", "KingLava" } do
		check(EnemyDefinitions.Get(id).Block ~= nil, id .. " 2×2")
	end
	local state = battle({ { 1, 1 }, { 1, 2 }, { 1, 3 } }, { "SlimeKing" })
	local foe = state.Units.enemy1
	local function check4()
		check(#foe.Block == 4, "네 칸")
		for _, c in foe.Block do
			check(BattleGrid.Occupant(state.Grid, "Enemy", c[1], c[2]) == "enemy1", "네 칸 모두 차지")
		end
		local rep = GridBattle.CellOf(state, "enemy1")
		check(rep and rep.X == foe.Block[1][1] and rep.Y == foe.Block[1][2], "대표 칸은 왼쪽 위")
		local snap = GridBattle.Snapshot(state).Units.enemy1
		check(snap.Cells and #snap.Cells == 4, "스냅샷 Cells 네 칸")
		local n = 0
		for _, other in state.Grid.Occupants do
			n += if other == "enemy1" then 1 else 0
		end
		check(n == 4, "차지한 칸은 정확히 넷")
	end
	check4()
	-- 두 줄 모두 공격: 박치기는 줄마다 앞 두 칸. 왕이 1·2줄이면 3줄 아군은 안전
	local lanes = {}
	for _, c in foe.Block do
		lanes[c[2]] = true
	end
	plan(state, "enemy1", "SlimeTackle")
	local hitLanes = {}
	for _, ally in GridBattle.Allies(state) do
		local cell = GridBattle.CellOf(state, ally.Id) :: any
		hitLanes[cell.Y] = GridBattle.EnemyThreatensAlly(state, foe, nil, ally.Id)
	end
	for lane = 1, 3 do
		check((hitLanes[lane] == true) == (lanes[lane] == true), "차지한 줄만 맞는다: 줄 " .. lane)
	end
	check(next(lanes) ~= nil and (lanes[1] and lanes[2]) or (lanes[2] and lanes[3]), "두 줄 차지")
	-- 맞을 때는 한 번만: 두 줄이 같은 열을 겨눠도 한 아군은 한 번
	local saved = king.Skills
	king.Skills = { "SporeSweep" }
	local s2 = battle({ { 1, 1 }, { 1, 2 } }, { "SlimeKing" })
	plan(s2, "enemy1", "SporeSweep")
	local results = GridBattle.ResolveEnemyPhase(s2)
	king.Skills = saved
	local per: { [string]: number } = {}
	for _, r in results do
		per[r.Target] = (per[r.Target] or 0) + 1
	end
	check(per.player == 1 and per.ally2 == 1, "열 공격은 두 줄에서 닿아도 한 번만 맞음")
	-- 옮기기: 늘 2×2 가 들어가는 자리, 이리저리 옮긴다
	local seen = {}
	for _ = 1, 30 do
		GridBattle.EnemyPlan(state, rng)
		check4()
		for _, c in foe.Block do
			check(c[1] >= 1 and c[1] <= 6 and c[2] >= 1 and c[2] <= 3, "격자 안")
		end
		seen[foe.Block[1][1] .. "," .. foe.Block[1][2]] = true
		GridBattle.EndTurn(state)
	end
	local count = 0
	for _ in seen do
		count += 1
	end
	check(count >= 3, "여러 자리로 옮김: " .. count)
	check(not BattleGrid.Move(state.Grid, "enemy1", 5, 1), "밀기·끌기는 안 먹힘")
	-- 갈라짐: 왕이 있던 네 칸 안에 선다
	local dying = battle({ { 1, 1 } }, { "SlimeKing" }, nil, 0.0001)
	local before = {}
	for _, c in dying.Units.enemy1.Block do
		before[c[1] .. "," .. c[2]] = true
	end
	local lane = dying.Units.enemy1.Block[1][2]
	GridBattle.MoveAlly(dying, 1, lane)
	GridBattle.ResolveSkill(dying, 1, "Success", function()
		return 0.99
	end)
	check(not dying.Units.enemy1.Alive, "왕이 쓰러짐")
	local smalls = 0
	for id, unit in dying.Units do
		if id ~= "enemy1" and unit.Side == "Enemy" and unit.Alive then
			smalls += 1
			local cell = GridBattle.CellOf(dying, id) :: any
			check(before[cell.X .. "," .. cell.Y], "작은 슬라임은 왕이 있던 네 칸 안: " .. cell.X .. "," .. cell.Y)
		end
	end
	check(smalls == 2, "작은 슬라임 둘: " .. smalls)
	print("왕 2×2 OK")
end

--=== 탑 편성 ===--
do
	local forest, swamp = TowerDefinitions.THEMES[2], TowerDefinitions.THEMES[4]
	check(forest.Id == "Forest" and swamp.Id == "Swamp", "숲·늪")
	local function flat(list: { { string } }): string
		local out = {}
		for _, enemies in list do
			table.insert(out, table.concat(enemies, "+"))
		end
		return table.concat(out, " | ")
	end
	check(flat(forest.Battles) == "Freshroom+Freshroom+Freshroom | VineWolf+Freshroom | SlimePoison+Freshroom+Freshroom", "숲 전투 " .. flat(forest.Battles))
	check(flat(forest.Elites) == "VineWolf+VineWolf | VineWolf+Freshroom+Freshroom+SlimeHealer", "숲 정예")
	check(flat(swamp.Battles) == "FacelessFrog+SlimePoison | FacelessFrog+FacelessFrog | SlimePoison+SlimeHealer+SlimePoison", "늪 전투")
	check(flat(swamp.Elites) == "FacelessFrog+FacelessFrog+SlimeHealer | FacelessFrog+SlimePoison+SlimePoison+SlimeHard", "늪 정예")
	check(forest.Boss.Enemies[1] == "KingMoss" and swamp.Boss.Enemies[1] == "KingBog", "보스는 그대로")
	-- 한 판을 끝까지(아군이 다 맞으며) 돌려 오류가 없는지
	for _, enemies in { forest.Elites[2], swamp.Elites[2], swamp.Battles[2] } do
		local state = battle({ { 1, 1 }, { 3, 2 }, { 5, 3 } }, enemies, { { 1, 1 }, { 2, 2 }, { 3, 3 }, { 4, 1 } })
		for _ = 1, 12 do
			GridBattle.EnemyPlan(state, rng)
			GridBattle.Snapshot(state)
			GridBattle.ResolveEnemyPhase(state)
			GridBattle.EndTurn(state)
		end
	end
	print("탑 편성 OK")
end

print("MOB TEST PASSED")
