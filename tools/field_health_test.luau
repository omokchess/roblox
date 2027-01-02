-- field_health_test.luau — 필드에서 이어지는 체력(FieldHealth): 다친 채 시작, 쓰러진 유닛은 빠짐, 끝나면 남은 체력, 저장
local loadShared = require("./lune_env")
local F = loadShared("FieldHealth")
local P = loadShared("PlayerProfile")
local GridBattle = loadShared("GridBattle")
local function party()
	local list = {}
	for index, id in { "Protagonist", "Duelist", "Pulsar", "Quasar" } do
		table.insert(list, { ClassId = id, X = 7 - index, Y = 2, Health = 60, Power = 10 })
	end
	return list
end
local hp = { Protagonist = 0, Duelist = 20, Pulsar = 999 }
local ready = F.Ready(hp, party())
assert(#ready == 3 and ready[1].ClassId == "Duelist", "쓰러진 유닛이 남음")
local state = GridBattle.NewParty(1, ready, nil, { Draw = true })
assert(state.Units.player.ClassId == "Duelist" and state.Units.player.Health == 20 and state.Units.player.MaxHealth == 60, "다친 채 시작 안 함")
assert(state.Units.ally2.Health == 60, "최대 체력을 넘음")
-- 한 명만 남아도 싸운다
assert(#F.Ready({ Protagonist = 0, Duelist = 0, Pulsar = 0, Quasar = 7 }, party()) == 1)
assert(GridBattle.NewParty(1, F.Ready({ Protagonist = 0, Duelist = 0, Pulsar = 0, Quasar = 7 }, party()), nil, { Draw = true }).Units.player.Health == 7, "혼자")
state.Units.player.Health = 12.3
state.Units.ally2.Alive, state.Units.ally2.Health = false, 0
state.Units.puppet = { Side = "Ally", ClassId = "Puppeteer", Summon = true, Alive = true, Health = 3, MaxHealth = 9 }
local after = F.After(hp, state.Units)
assert(after.Protagonist == 0 and after.Duelist == 13 and after.Pulsar == 0 and after.Quasar == nil and after.Puppeteer == nil, "끝난 뒤 체력")
assert(hp.Duelist == 20, "원본을 고침")
state.Units.puppet = nil
-- 적이 먼저인 첫 턴(BattleService): 적 차례 → 아군 행동 → 턴 끝이 엔진에서 그대로 돈다
local function rng()
	return 0.5
end
GridBattle.EnemyPlan(state, rng)
assert(GridBattle.BeginTurn(state))
GridBattle.ResolveEnemyPhase(state, rng)
while state.Outcome == "Ongoing" and GridBattle.NextActor(state) do
	assert(GridBattle.ResolveUnitSkill(state, GridBattle.NextActor(state), rng))
end
GridBattle.EndTurn(state)
assert(state.Turn == 2 and state.Round.Phase == "Prepare" and #state.Planned == 0, "적이 먼저인 턴")
local profile = P.New()
profile.Slots[1].Hp = { Duelist = 13, Pulsar = -1, Quasar = 0 / 0 }
local saved = P.Sanitize(profile).Slots[1].Hp
assert(saved.Duelist == 13 and saved.Pulsar == nil and saved.Quasar == nil and next(P.Sanitize({ Slots = { {} } }).Slots[1].Hp) == nil, "저장")
-- 편성: 쓰러진 유닛이 있을 때만 최소 인원이 풀리고, 이상한 저장은 버린다
local D = loadShared("PartyDefinitions")
local two = { { ClassId = "Duelist", X = 3, Y = 1 }, { ClassId = "Pulsar", X = 4, Y = 2 } }
assert(F.AnyDown({ Duelist = 0 }) and not F.AnyDown({ Duelist = 1 }) and not F.AnyDown({}), "쓰러짐")
assert(not D.Validate(two) and D.Validate(two, false, true) and not D.Validate({}, false, true), "최소 인원")
profile.Slots[1].Party = two
assert(#P.Sanitize(profile).Slots[1].Party == 2, "편성 저장")
for _, bad in { "x", {}, { { ClassId = "Duelist", X = 9, Y = 1 } }, { { ClassId = "없는 직업", X = 1, Y = 1 } }, { { ClassId = "Duelist" } }, { two[1], two[1] } } do
	profile.Slots[1].Party = bad
	assert(P.Sanitize(profile).Slots[1].Party == nil, "이상한 편성")
end
print("field_health_test 통과")
