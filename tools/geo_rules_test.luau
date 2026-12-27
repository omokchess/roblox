--[[
	geo_rules_test.luau — 지열지대 규칙 시험(2026-12-19).
	  lune run tools/geo_rules_test.luau
	잠식 슬라임의 Residue(옮겨붙음·겹침·옮겨 갈 적 없음) · 세 몹 전투가 끝까지 · Doors 저장이 옛 저장을 안 깨는가 ·
	용암/문/몹 자리의 순수 계산(GeoRules). 실패하면 오류로 끝난다.
]]
local loadShared = require("./lune_env")

local BattleGrid = loadShared("BattleGrid")
local BattleStatus = loadShared("BattleStatus")
local EnemyDefinitions = loadShared("EnemyDefinitions")
local GeoRules = loadShared("GeoRules")
local GridBattle = loadShared("GridBattle")
local PartyBalance = loadShared("PartyBalance")
local PlayerProfile = loadShared("PlayerProfile")
local TowerDefinitions = loadShared("TowerDefinitions")
loadShared("AbilityCards/init").Register()
local Bot = require("./party_bot")

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end

local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-6
end

local function party(): any
	return {
		{ ClassId = "Protagonist", X = 1, Y = 2, Health = 90000, Power = 400, Stamina = 999 },
		{ ClassId = "Berserker", X = 1, Y = 1, Health = 90000, Power = 400, Stamina = 999 },
	}
end

local function bonus(state: any, id: string): number
	return BattleStatus.Total(state.Units[id].Status, "DamageDealt")
end

--=== 정의 ===--
for _, id in { "SlimeAshen", "SlimeClinker", "SlimeMourner" } do
	local def = EnemyDefinitions.Get(id)
	check(def.Id == id and def.Eroded == true and def.MotionId == "Slime", id .. " 정의")
	check(def.Traits and near(def.Traits.Residue :: number, 0.2), id .. " Residue 0.2")
	check(#def.Passives > 0 and def.Passives[#def.Passives].Name == "옮겨붙는 찌꺼기", id .. " 패시브 이름")
end
check(EnemyDefinitions.Get("SlimeAshen").MaxHealth == 36 and EnemyDefinitions.Get("SlimeAshen").Traits.Burn == 4, "불 슬라임 수치")
check(EnemyDefinitions.Get("SlimeClinker").Traits.Shield == 0.35 and EnemyDefinitions.Get("SlimeClinker").Behavior == "Guard", "단단한 슬라임 수치")
check(EnemyDefinitions.Get("SlimeMourner").Traits.Frost == 0.15, "서리 슬라임 수치")
local volcano
for _, theme in TowerDefinitions.THEMES do
	if theme.Id == "Volcano" then
		volcano = theme
	end
end
check(volcano, "지열지대 테마")
if volcano then
	local function has(list: any, want: { string }): boolean
		for _, group in list do
			if table.concat(group, ",") == table.concat(want, ",") then
				return true
			end
		end
		return false
	end
	check(has(volcano.Battles, { "SlimeAshen", "SlimeFire", "SlimeAshen", "SlimeFire", "SlimeMourner" }), "지열 전투 1")
	check(has(volcano.Battles, { "SlimeClinker", "SlimeMourner", "SlimeFire", "SlimeAshen", "SlimeFire" }), "지열 전투 2")
	check(has(volcano.Elites, { "SlimeClinker", "SlimeAshen", "SlimeAshen", "SlimeMourner", "SlimeClinker" }), "지열 정예")
	check(volcano.Boss.Enemies[1] == "KingLava", "용암 왕 그대로")
end

--=== Residue: 옮겨붙고, 체력 비율이 가장 높은 적에게, 겹친다 ===--
do
	local state = GridBattle.NewParty(1, party(), { Name = "시험", Enemies = { "SlimeAshen", "SlimeAshen", "SlimeAshen", "SlimeFire" } })
	-- 3·2번은 다쳐 있고 4번(불 슬라임)이 가장 멀쩡하다
	GridBattle.DebugSetHealth(state, "enemy2", 18)
	GridBattle.DebugSetHealth(state, "enemy3", 18)
	GridBattle.DebugHitPart(state, "enemy1", 99999)
	check(not state.Units.enemy1.Alive and near(bonus(state, "enemy4"), 0.2), "체력 비율이 가장 높은 적에게 옮겨붙음")
	check(bonus(state, "enemy2") == 0 and bonus(state, "enemy3") == 0, "다른 적에겐 안 붙음")
	GridBattle.DebugHitPart(state, "enemy2", 99999)
	check(near(bonus(state, "enemy4"), 0.4), "겹침")
	local logged = false
	for _, line in state.Log do
		logged = logged or string.find(line, "찌꺼기", 1, true) ~= nil
	end
	check(logged, "전투 기록 한 줄")
end

-- 비율이 같으면 앞 칸(작은 X, 같으면 작은 Y)
do
	local state = GridBattle.NewParty(1, party(), { Name = "시험", Enemies = { "SlimeAshen", "SlimeFire", "SlimeFire" } })
	local a, b = BattleGrid.CellOf(state.Grid, "enemy2"), BattleGrid.CellOf(state.Grid, "enemy3")
	local front = if a.X < b.X or (a.X == b.X and a.Y < b.Y) then "enemy2" else "enemy3"
	local back = if front == "enemy2" then "enemy3" else "enemy2"
	GridBattle.DebugHitPart(state, "enemy1", 99999)
	check(near(bonus(state, front), 0.2) and bonus(state, back) == 0, "같으면 앞 칸")
end

-- 옮겨 갈 적이 없으면 아무 일 없음(마지막 적)
do
	local state = GridBattle.NewParty(1, party(), { Name = "시험", Enemies = { "SlimeAshen" } })
	GridBattle.DebugHitPart(state, "enemy1", 99999)
	check(state.Outcome == "Victory", "혼자면 그냥 승리")
	for _, line in state.Log do
		check(not string.find(line, "옮겨붙", 1, true), "옮겨 갈 적이 없으면 기록도 없음")
	end
end

-- 버릇이 없는 슬라임은 안 옮긴다
do
	local state = GridBattle.NewParty(1, party(), { Name = "시험", Enemies = { "SlimeFire", "SlimeFire" } })
	GridBattle.DebugHitPart(state, "enemy1", 99999)
	check(bonus(state, "enemy2") == 0, "Residue 없는 적은 안 옮김")
end

--=== 세 몹 전투가 끝까지 ===--
for _, group in {
	{ "SlimeAshen", "SlimeFire", "SlimeAshen" },
	{ "SlimeClinker", "SlimeMourner", "SlimeFire" },
	{ "SlimeClinker", "SlimeAshen", "SlimeAshen", "SlimeMourner" },
} do
	local seed = 7
	local function rng(): number
		seed = (seed * 48271) % 2147483647
		return seed / 2147483647
	end
	local members = {}
	for _, member in party() do
		member.Health = 600
		table.insert(members, member)
	end
	local state = GridBattle.NewParty(1, members, { Name = "시험", Enemies = group }, { Draw = true })
	local turns = Bot.Fight(state, rng, 0.65, 40)
	check(state.Outcome ~= "Ongoing", table.concat(group, "·") .. " 전투가 끝까지: " .. state.Outcome .. " " .. turns)
end

--=== Doors 저장 ===--
do
	local fresh = PlayerProfile.New()
	check(PlayerProfile.ActiveSlot(fresh).Doors ~= nil and next(PlayerProfile.ActiveSlot(fresh).Doors) == nil, "새 저장은 빈 Doors")
	-- 옛 저장(Doors 없음)은 빈 표로
	local old = PlayerProfile.Sanitize({
		Version = PlayerProfile.VERSION,
		Account = {},
		Slots = { { Name = "옛", ClassId = "Berserker", RaceId = "Human", Items = {}, Gold = 5 } },
		ActiveSlot = 1,
	})
	check(old.Slots[1].Doors ~= nil and next(old.Slots[1].Doors) == nil and old.Slots[1].Gold == 5, "옛 저장은 Doors 빈 표, 나머지 그대로")
	-- 있는 저장은 이어받고, 이상한 값은 버린다
	local kept = PlayerProfile.Sanitize({
		Version = PlayerProfile.VERSION,
		Account = {},
		Slots = { { Name = "새", ClassId = "Berserker", RaceId = "Human", Items = {}, Doors = { gate1 = true, gate2 = false, [3] = true, bad = "yes" } } },
		ActiveSlot = 1,
	})
	local doors = kept.Slots[1].Doors
	check(doors.gate1 == true and doors.gate2 == nil and doors[3] == nil and doors.bad == nil, "Doors 걸러 이어받음")
	local roundTrip = PlayerProfile.Sanitize(kept)
	check(roundTrip.Slots[1].Doors.gate1 == true, "저장→불러오기에도 유지")
	check(PlayerProfile.Sanitize(PlayerProfile.Migrate({})).Slots[1].Doors ~= nil, "아주 옛 저장도 안 깨짐")
end

--=== 순수 계산 ===--
-- 네모 안 판정(회전하지 않은 10 × 6)
check(GeoRules.InsideRect(0, 0, 10, 6), "가운데는 안")
check(GeoRules.InsideRect(5, 3, 10, 6) and not GeoRules.InsideRect(5.1, 0, 10, 6) and not GeoRules.InsideRect(0, -3.1, 10, 6), "가장자리")
check(GeoRules.InsideRect(6, 0, 10, 6, 1), "margin")
check(near(GeoRules.RectDistance(0, 0, 10, 6), 0) and near(GeoRules.RectDistance(8, 0, 10, 6), 3) and near(GeoRules.RectDistance(8, 7, 10, 6), 5), "네모 바깥 거리")
-- 용암 닿음: 수면 10, 두께 4(바닥 6)
check(GeoRules.LavaTouch(true, 10.9, 10, 6), "수면 + 1 아래면 닿음")
check(not GeoRules.LavaTouch(true, 11.1, 10, 6), "수면 + 1 위는 안 닿음(점프)")
check(not GeoRules.LavaTouch(false, 9, 10, 6), "네모 밖은 안 닿음")
check(not GeoRules.LavaTouch(true, 2, 10, 6), "용암 밑 굴은 안 닿음")
-- 체력 바닥 1
check(near(GeoRules.LavaHealth(100, 100, 0.1), 90), "10% 깎임")
check(GeoRules.LavaHealth(5, 100, 0.1) == 1 or near(GeoRules.LavaHealth(5, 100, 0.1), 1), "1 아래로 안 내려감")
check(near(GeoRules.LavaHealth(1, 100, 0.1), 1) and near(GeoRules.LavaHealth(0.5, 100, 0.1), 0.5), "이미 1 이하면 그대로")
check(near(GeoRules.LavaHealth(11, 100, 0.1), 1), "정확히 1 까지")
-- 안전한 자리
check(GeoRules.IsSafe(true, false, 3) and not GeoRules.IsSafe(true, false, 2.9), "용암에서 3 이상")
check(not GeoRules.IsSafe(false, false, 50) and not GeoRules.IsSafe(true, true, 50), "공중·용암·판 위는 아님")
check(GeoRules.IsSafe(true, false, math.huge), "용암이 없으면 안전")
-- 뿜기(간헐천·증기): 3초 켜짐, 5초 꺼짐
check(GeoRules.Blowing(0, 3, 5, 0) and GeoRules.Blowing(2.9, 3, 5, 0) and not GeoRules.Blowing(3, 3, 5, 0), "뿜는 동안")
check(not GeoRules.Blowing(7.9, 3, 5, 0) and GeoRules.Blowing(8, 3, 5, 0) and GeoRules.Blowing(5, 3, 5, 3), "한 바퀴·어긋남")
-- 쉬는 시간
check(GeoRules.Ready(5, nil) and not GeoRules.Ready(5, 6.5) and GeoRules.Ready(6.5, 6.5), "쉬는 시간")
-- 몹 자리
check(GeoRules.Touches(3, 7.9, 4, 5) and not GeoRules.Touches(3, 8, 4, 5) and not GeoRules.Touches(4, 0, 4, 5), "닿음 판정")
check(GeoRules.SpotShown(100, 220, 10, nil) and not GeoRules.SpotShown(221, 220, 10, nil), "Leash")
check(not GeoRules.SpotShown(10, 220, 10, 190) and GeoRules.SpotShown(10, 220, 190, 190), "Respawn 동안 안 보임")
local ids = GeoRules.ParseEnemies("SlimeAshen, SlimeFire ,Nope,,SlimeAshen", EnemyDefinitions.IsValid)
check(table.concat(ids, "|") == "SlimeAshen|SlimeFire|SlimeAshen", "Enemies 쉼표 해석")
check(#GeoRules.ParseEnemies(nil, EnemyDefinitions.IsValid) == 0 and #GeoRules.ParseEnemies("", EnemyDefinitions.IsValid) == 0, "빈 Enemies")

print("GEO RULES TEST PASSED")
