--[[
	puppeteer_test.luau — 퍼펫티어(2026-11-29 프로그래밍 3단계) 점검.
	  lune run tools/puppeteer_test.luau
	  1 정의·스킬·코스트 · 2 배우 선택(끌어오기 방향·묶임·퍼펫티어 상태) · 3 마리오네트 스택 두 경로 · 4 되돌아오기(전투당 3회 한도·20% 피해·기존 위치) ·
	  5 실(대상 수·파티 공방·성사) · 6 스킬(실 보너스·옥죄임 끌기·환락의 춤) · 7 모조(소환·페널티·퍼펫 행동 연동) · 8 걸작(코스트 조건·퍼펫 상한) ·
	  9 간극 · 10 풀기 · 11 카드 표본·배선
	실패하면 오류로 끝난다.
]]
local loadShared = require("./lune_env")

local BattleSkills = loadShared("BattleSkills")
local BattleStatus = loadShared("BattleStatus")
local CardEffects = loadShared("CardEffects/init")
local CharacterDefinitions = loadShared("CharacterDefinitions")
local ClassPassives = loadShared("ClassPassives")
local PartyBalance = loadShared("PartyBalance")
local GridBattle = loadShared("GridBattle")
local R = loadShared("ClassResources")
local AbilityCardDefinitions = loadShared("AbilityCardDefinitions")
loadShared("AbilityCards/init").Register()

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end

local function noCrit(): number
	return 0.99
end

local function member(classId: string, x: number, y: number, cards: { string }?): any
	local owned = {}
	for _, id in cards or {} do
		table.insert(owned, { CardId = id, Level = 1 })
	end
	return { ClassId = classId, X = x, Y = y, Cards = owned, Name = classId, Health = 5000, Power = 300, Stamina = 999 }
end

local function party(members: { any }, cells: { { number } }?): any
	return GridBattle.NewParty(1, members, {
		Name = "시험",
		Enemies = { "Slime" },
		Cells = cells or { { 1, 1 } },
		HealthScale = 1000,
		PowerScale = 1,
	}, { SkipValidate = true })
end

-- 기본 파티: 퍼펫티어(player, 2·1) · 음악가(ally2, 5·1) · 조율자(ally3, 5·3) · 청의 검사(ally4, 4·2)
local function standard(cards: { string }?): any
	return party({
		member("Puppeteer", 2, 1, cards),
		member("Musician", 5, 1),
		member("Attuner", 5, 3),
		member("AzureBlade", 4, 2),
	})
end

local function cast(state: any, skillId: string): boolean
	local me = GridBattle.Ally(state)
	me.Cooldowns = {}
	me.Stamina = 999
	local ok, why = GridBattle.ResolveSkill(state, 1, "Success", noCrit, skillId)
	check(ok, skillId .. " 시전 실패: " .. tostring(why))
	return ok
end

local function foeOf(state: any): any
	return state.Units.enemy1
end

local function dealt(state: any, skillId: string): number
	local foe = foeOf(state)
	local before = foe.Health
	cast(state, skillId)
	return before - foe.Health
end

-- 퍼펫티어의 카드 실행기로 피해를 넣는다(마리오네트를 쓰러뜨리는 데)
local function hurt(state: any, unit: any, amount: number)
	state.Units.player.Runtime.Env.Damage(unit, amount, "True", true)
end

local function cellOf(state: any, id: string): any
	return GridBattle.CellOf(state, id)
end

local function pick(state: any, targetId: string)
	local ok, why = GridBattle.PickActor(state, "player", targetId)
	check(ok, "배우 선택 실패: " .. tostring(why))
end

-- 한 턴: 행동 순서대로 해소(고른 스킬은 SetUnitSkill 로)
local function runTurn(state: any, chosen: { [string]: string }?)
	for id, skillId in chosen or {} do
		local ok, why = GridBattle.SetUnitSkill(state, id, skillId)
		check(ok, id .. " 스킬 고르기 실패 " .. skillId .. ": " .. tostring(why))
	end
	local ok, why = GridBattle.BeginTurn(state)
	check(ok, "턴 시작 실패: " .. tostring(why))
	while true do
		local id = GridBattle.NextActor(state)
		if not id then
			break
		end
		GridBattle.ResolveUnitSkill(state, id, noCrit)
	end
end

local function endTurn(state: any)
	state.Planned = {}
	GridBattle.EndTurn(state)
end

local function skillIds(state: any): { string }
	local ids: { string } = {}
	for _, skill in GridBattle.SkillList(state) do
		table.insert(ids, skill.Id)
	end
	return ids
end

local function modifierSum(unit: any, kind: string, source: string): number
	local total = 0
	for _, modifier in unit.Status.Modifiers do
		if modifier.Kind == kind and modifier.Source == source then
			total += modifier.Value
		end
	end
	return total
end

--=== 1. 정의 ===--
check(PartyBalance.COSTS.Puppeteer == 3, "코스트 3")
check(CharacterDefinitions.BattleHealth("Puppeteer") == 70, "전투 체력 70")
check(CharacterDefinitions.Get("Puppeteer").Role == "소환사", "역할")
check(CharacterDefinitions.Get("Puppeteer").BasicPower == 12, "무기 공격력 12")
do
	local state = standard()
	local ids = skillIds(state)
	check(table.concat(ids, ",") == "ThreadInstinct,Constrict,RevelDance,Guard,Meditate", "기본 스킬 목록: " .. table.concat(ids, ","))
	for id, attr in { ThreadInstinct = "Physical", Constrict = "Curse", RevelDance = "Curse", Mimic = "Curse" } do
		check(BattleSkills.AttrOf(BattleSkills.ById(id)) == attr, id .. " 속성 " .. attr)
	end
	check(BattleSkills.ById("Unbind").Cooldown == 0 and BattleSkills.ById("Unbind").Stamina == 0, "풀기는 쿨·스테미나 0")
	check(#ClassPassives.Get("Puppeteer").Passives == 3, "패시브 셋")
	for _, passive in ClassPassives.Get("Puppeteer").Passives do
		check(CardEffects.IsWired(passive.Id), passive.Id .. " 배선")
	end
	check(ClassPassives.Get("Puppeteer").Passives[2].Name == "간극" and ClassPassives.Get("Puppeteer").Passives[3].Name == "성사(聖糸)", "확정 이름")
	check(CardEffects.IsWired("Puppeteer_Kit"), "키트 배선")
	check(GridBattle.Ally(state).Status.DefenseToFaith == true, "성사 켜짐")
end
print("1 정의 OK")

--=== 2. 배우 선택 ===--
do
	local state = standard()
	local me = GridBattle.Ally(state)
	check(#GridBattle.ActorCandidates(state, "player") == 4, "지목 후보는 자신 포함 넷")
	-- 위·아래가 더 먼 쪽(조율자 5·3 vs 퍼펫티어 2·1: dx=3, dy=2 → 앞뒤 축): 퍼펫티어 뒤 한 칸(3·1)
	pick(state, "ally3")
	local c3 = cellOf(state, "ally3")
	check(c3.X == 3 and c3.Y == 1, string.format("끌어오기 방향(앞뒤 축): %d·%d", c3.X, c3.Y))
	local target = state.Units.ally3
	check(target.Marionette and target.Marionette.Owner == "player", "마리오네트 기록")
	check(target.Marionette.Origin.X == 5 and target.Marionette.Origin.Y == 3, "묶이기 전 칸 기록")
	check(target.Marionette.Prior == 5000 and target.MaxHealth == 2500 and target.Health == 2500, "최대 체력 50% · 현재 체력 min")
	check(BattleStatus.Stack(target.Status, R.STRUNG) == 1, "실에 묶임")
	check(BattleStatus.Stack(me.Status, R.PUPPETEER) == 1 and me.Untargetable == true, "퍼펫티어 상태 · 대상 제외")
	check(table.concat(skillIds(state), ","):find("Unbind"), "풀기가 호흡 옆에 선다")
	local ok = GridBattle.PlaceUnit(state, "ally3", 6, 3)
	check(not ok, "묶인 마리오네트는 못 움직인다")
	-- 자리가 한 명뿐 — 둘째 지목은 [실] 없이는 안 된다
	check(#GridBattle.ActorCandidates(state, "player") == 0, "실 0 이면 지목 자리가 가득")
	local picked = GridBattle.PickActor(state, "player", "ally2")
	check(not picked, "둘째 지목은 거절")
	-- 위·아래 축(조율자와 같은 축이 아님): 청의 검사 4·2 vs 퍼펫티어 2·1 — dx=2 dy=1 → 앞뒤 축 → 3·1 이 차 있으니 그 방향 빈 칸 중 가장 가까운 곳
	BattleStatus.AddStack(me.Status, R.THREAD, 1, 2)
	pick(state, "ally4")
	local c4 = cellOf(state, "ally4")
	check(c4.X > 2 and (c4.X ~= 3 or c4.Y ~= 1), string.format("차 있으면 그 방향 쪽 빈 칸: %d·%d", c4.X, c4.Y))
	check(math.abs(c4.X - 2) + math.abs(c4.Y - 1) <= 3, "퍼펫티어 가까이")
end
-- 방향 규칙 둘: 같은 행이면 앞뒤 축(+x 쪽) · 위·아래 축
do
	local state = party({ member("Puppeteer", 2, 2), member("Musician", 6, 2) })
	pick(state, "ally2")
	check(cellOf(state, "ally2").X == 3 and cellOf(state, "ally2").Y == 2, "같은 행 → 바로 뒤 칸")
	local state2 = party({ member("Puppeteer", 3, 2), member("Musician", 3, 1) })
	pick(state2, "ally2")
	check(cellOf(state2, "ally2").X == 3 and cellOf(state2, "ally2").Y == 1, "이미 붙은 위쪽은 그대로")
	local state3 = party({ member("Puppeteer", 3, 1), member("Musician", 3, 3) })
	pick(state3, "ally2")
	check(cellOf(state3, "ally2").Y == 2 and cellOf(state3, "ally2").X == 3, "위·아래 축: 아래로 붙는다")
	-- 자신을 지목하면 이동·묶임 없음
	local state4 = party({ member("Puppeteer", 3, 1), member("Musician", 3, 3) })
	pick(state4, "player")
	check(cellOf(state4, "player").X == 3 and cellOf(state4, "player").Y == 1, "자신 지목은 이동 없음")
	check(BattleStatus.Stack(state4.Units.player.Status, R.STRUNG) == 0 and BattleStatus.Stack(state4.Units.player.Status, R.PUPPETEER) == 1, "자신은 묶이지 않는다")
	check(GridBattle.PlaceUnit(state4, "player", 4, 1), "자신이 마리오네트여도 움직인다")
end
print("2 배우 선택 OK")

--=== 3. 마리오네트 스택: 스킬을 쓸 때마다 +1 · 되돌아올 때 +1 ===--
do
	local state = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) })
	local musician = state.Units.ally2
	pick(state, "ally2")
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == 0, "붙은 직후 스택 0")
	runTurn(state, { ally2 = "Guard" })
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == 0, "가드는 세지 않는다")
	endTurn(state)
	local list = GridBattle.UnitSkillList(state, "ally2")
	local attackId = list[1].Id
	runTurn(state, { ally2 = attackId })
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == 1, "스킬을 쓸 때마다 +1: " .. BattleStatus.Stack(musician.Status, R.MARIONETTE))
	endTurn(state)
	-- 두 번째 경로: 체력을 다 써서 되돌아올 때 +1
	hurt(state, musician, 99999)
	check(musician.Alive and BattleStatus.Stack(musician.Status, R.MARIONETTE) == 2, "되돌아올 때 +1: " .. BattleStatus.Stack(musician.Status, R.MARIONETTE))
	check(not musician.Marionette and BattleStatus.Stack(state.Units.player.Status, R.PUPPETEER) == 0, "되돌아오면 풀린다(스택 유지)")
	-- 풀린 뒤에 쓰는 스킬은 세지 않는다
	local before = BattleStatus.Stack(musician.Status, R.MARIONETTE)
	runTurn(state, { ally2 = attackId })
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == before, "풀린 뒤엔 세지 않는다")
	-- 숙달: 3 이 되면 이름이 목록에 오른다
	endTurn(state)
	pick(state, "ally2")
	runTurn(state, { ally2 = attackId })
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == 3, "스택 3")
	check(BattleStatus.Stack(state.Units.player.Status, R.MASTERY) == 1 and state.Units.player.MasteryNames[1] == "Musician", "숙달 목록")
	check(table.concat(skillIds(state), ","):find("Mimic"), "스택 3 이면 모조가 열린다")
end
print("3 스택 OK")

--=== 4. 되돌아오기 ===--
do
	local state = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) })
	local musician, owner = state.Units.ally2, state.Units.player
	local ownerBefore = owner.Health
	pick(state, "ally2")
	musician.Health = 1200 -- 묶인 뒤 체력(최대 2500)
	hurt(state, musician, 99999)
	check(musician.Alive and musician.Health == 5000, "부여 전 체력으로: " .. musician.Health)
	check(musician.MaxHealth == 5000 and not musician.Marionette, "최대 체력 복구 · 풀림")
	local back = cellOf(state, "ally2")
	check(back.X == 5 and back.Y == 1, string.format("기존 위치로: %d·%d", back.X, back.Y))
	check(owner.Health == ownerBefore - 1000, "퍼펫티어가 최대 체력 20% 피해: " .. (ownerBefore - owner.Health))
	check(state.PuppetReturns == 1, "되돌아오기 센다")
	-- 한도: 전투당 3회, 4번째는 그대로 쓰러진다
	for round = 2, 3 do
		pick(state, "ally2")
		hurt(state, musician, 99999)
		check(musician.Alive, "되돌아옴 " .. round)
	end
	check(state.PuppetReturns == 3 and BattleStatus.Stack(musician.Status, R.MARIONETTE) == 3, "세 번 되돌아옴 · 스택 3")
	pick(state, "ally2")
	hurt(state, musician, 99999)
	check(not musician.Alive, "네 번째는 쓰러진다(한도 3회)")
	check(owner.Health == ownerBefore - 3000, "넷째는 퍼펫티어 피해 없음")
end
-- 퍼펫티어 자신이 마리오네트: 되돌아오면 자신이 20% 피해
do
	local state = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) })
	local owner = state.Units.player
	pick(state, "player")
	check(owner.MaxHealth == 2500, "자신 지목도 최대 체력 −50%")
	hurt(state, owner, 99999)
	check(owner.Alive and owner.MaxHealth == 5000 and owner.Health == 5000 - 1000, "자신: 되돌아오고 20% 피해: " .. owner.Health)
end
print("4 되돌아오기 OK")

--=== 5. 실 ===--
do
	local state = standard()
	local me = GridBattle.Ally(state)
	check(GridBattle.MarionetteLimit(state, "player") == 1, "실 0 → 대상 1")
	BattleStatus.AddStack(me.Status, R.THREAD, 1, 2)
	check(GridBattle.MarionetteLimit(state, "player") == 2, "실 1 → 대상 2")
	BattleStatus.AddStack(me.Status, R.THREAD, 1, 2)
	check(GridBattle.MarionetteLimit(state, "player") == 2, "실 2 → 대상 총 2")
	state.Units.player.Runtime.Env.PuppeteerSync()
	-- 실의 파티 공·방 +10%/스택(턴 시작에 맞춘다)
	runTurn(state)
	endTurn(state)
	local musician = state.Units.ally2
	check(math.abs(modifierSum(musician, "DamageDealt", "실 - 공격") - 0.2) < 1e-9, "파티 가하는 피해 +20%")
	check(math.abs(modifierSum(musician, "DamageTaken", "실 - 방어") + 0.2) < 1e-9, "파티 받는 피해 −20%")
	-- 퍼펫티어 자신: 「성사」가 방어력 증가를 신앙심으로 바꾼다
	check(modifierSum(me, "DamageTaken", "실 - 방어") == 0, "퍼펫티어는 받는 피해 감소가 안 붙는다")
	check(modifierSum(me, "Faith", "실 - 방어") == 20 and GridBattle.FaithOf(me) == 20, "성사: 신앙심 +20")
	BattleStatus.AddModifier(me.Status, "DamageTaken", -0.15, 1, "가드")
	check(modifierSum(me, "DamageTaken", "가드") == -0.15, "가드는 그대로")
	BattleStatus.AddModifier(me.Status, "DamageTaken", -0.15, 1, "시험 방어력")
	check(modifierSum(me, "Faith", "시험 방어력") == 15, "방어력 −15%p → 신앙심 +15")
end
print("5 실 OK")

--=== 6. 스킬: 실 보너스 · 옥죄임 끌기 · 환락의 춤 ===--
do
	local plain = party({ member("Puppeteer", 2, 1) }, { { 3, 1 } })
	local base = dealt(plain, "ThreadInstinct")
	check(base > 0 and foeOf(plain).Status.Bleed >= 2, "실과 본능: 피해 + 출혈 2")
	local threaded = party({ member("Puppeteer", 2, 1) }, { { 3, 1 } })
	BattleStatus.AddStack(GridBattle.Ally(threaded).Status, R.THREAD, 1, 2)
	local more = dealt(threaded, "ThreadInstinct")
	check(more > base * 1.2, string.format("[실]당 +25%%: %d → %d", base, more))
	-- 옥죄임: 가장 가까운 적을 앞열(x=1)로
	local constrict = party({ member("Puppeteer", 2, 1) }, { { 4, 1 } })
	local gained = dealt(constrict, "Constrict")
	check(cellOf(constrict, "enemy1").X == 1, "옥죄임이 적을 앞열로 끌어온다: " .. cellOf(constrict, "enemy1").X)
	local twoHits = party({ member("Puppeteer", 2, 1) }, { { 4, 1 } })
	local only = dealt(twoHits, "ThreadInstinct")
	check(gained > only, "옥죄임은 7×2 에 2×4+8 이 더 붙는다")
	-- 필드 마리오네트당 마지막 타 +10%
	local fielded = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) }, { { 4, 1 } })
	BattleStatus.AddStack(fielded.Units.ally2.Status, R.MARIONETTE, 3, 3)
	local withField = dealt(fielded, "Constrict")
	check(withField > gained, "필드 [마리오네트]가 마지막 타를 키운다")
	-- 환락의 춤: 적 진형 전체 · 마리오네트당 +12.5% · 증가분 절반 회복
	local dance = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) }, { { 4, 3 } })
	local d0 = dealt(dance, "RevelDance")
	check(d0 > 0 and foeOf(dance).Status.Bleed >= 5, "환락의 춤은 다른 행의 적도 친다 + 출혈 5")
	local danceB = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) }, { { 4, 3 } })
	BattleStatus.AddStack(danceB.Units.ally2.Status, R.MARIONETTE, 2, 3)
	danceB.Units.player.Health = 100
	local d2 = dealt(danceB, "RevelDance")
	check(d2 > d0 * 1.2, string.format("마리오네트당 +12.5%%: %d → %d", d0, d2))
	check(danceB.Units.player.Health > 100, "증가분의 절반만큼 자신 회복")
end
print("6 스킬 OK")

--=== 7. 모조 ===--
do
	local state = standard()
	local me = GridBattle.Ally(state)
	check(not table.concat(skillIds(state), ","):find("Mimic"), "스택이 모자라면 모조가 없다")
	BattleStatus.AddStack(state.Units.ally2.Status, R.MARIONETTE, 3, 3)
	check(table.concat(skillIds(state), ","):find("Mimic"), "스택 3 이면 모조")
	local before = #GridBattle.Allies(state)
	cast(state, "Mimic")
	local puppets = GridBattle.Summons(state, "player")
	check(#puppets == 1, "퍼펫 하나")
	local puppet = puppets[1]
	check(puppet.ClassId == "Musician" and puppet.Summon and puppet.Owner == "player", "본뜬 직업·소환 유닛")
	check(puppet.MaxHealth == 2500, "본뜬 대상 최대 체력의 50%: " .. puppet.MaxHealth)
	check(#GridBattle.Allies(state) == before, "퍼펫은 파티원이 아니다")
	check(cellOf(state, puppet.Id) ~= nil, "퍼펫이 칸을 차지")
	check(BattleStatus.Stack(me.Status, R.THREAD) == 1, "모조는 [실] 1")
	check(modifierSum(puppet, "DamageDealt", "퍼펫") == -0.5 and modifierSum(puppet, "HealDealt", "퍼펫") == -0.5 and modifierSum(puppet, "BuffTaken", "퍼펫") == -0.5, "페널티: 피해·회복 −50% · 버프 효율 −50%")
	check(me.Cooldowns.Mimic == 5, "모조 쿨 5")
	-- 퍼펫티어가 행동하면 퍼펫이 같은 번호의 스킬로 행동
	endTurn(state)
	local before2 = state.EventSeq
	runTurn(state, { player = "ThreadInstinct" })
	local actor, order = {}, {}
	for _, event in state.Events do
		if event.Seq > before2 and event.Kind == "Skill" then
			table.insert(order, event.Actor)
			actor[event.Actor] = event.SkillId
		end
	end
	check(actor[puppet.Id] ~= nil, "퍼펫이 행동했다")
	local ownerIndex, puppetIndex = table.find(order, "player"), table.find(order, puppet.Id)
	check(ownerIndex and puppetIndex and puppetIndex == ownerIndex + 1, "퍼펫은 퍼펫티어 바로 뒤에 행동: " .. table.concat(order, ","))
	local musicianFirst = GridBattle.UnitSkillList(state, "ally2")[1].Id
	check(actor[puppet.Id] == musicianFirst, "같은 번호(1번)의 본뜬 직업 스킬: " .. tostring(actor[puppet.Id]))
	check(puppet.Status.Bleed >= 1, "스킬마다 퍼펫 [출혈] 1")
	check((puppet.Cooldowns[musicianFirst] or 0) >= 1 or GridBattle.UnitSkillList(state, "ally2")[1].Cooldown == nil, "퍼펫 쿨 +1")
	-- 공격 외 행동(가드)이면 1번
	endTurn(state)
	puppet.Cooldowns = {}
	local before3 = state.EventSeq
	runTurn(state, { player = "Guard" })
	local gotSkill = false
	for _, event in state.Events do
		if event.Seq > before3 and event.Kind == "Skill" and event.Actor == puppet.Id then
			gotSkill = true
		end
	end
	check(gotSkill, "퍼펫티어가 가드여도 퍼펫은 1번 스킬로 행동")
	-- 퍼펫이 쓰러지면 사라진다(되돌아오지 않는다)
	hurt(state, puppet, 99999)
	check(not puppet.Alive and #GridBattle.Summons(state, "player") == 0, "퍼펫은 쓰러지면 사라진다")
end
-- 빈 칸이 없으면 모조 불가
do
	local state = standard()
	BattleStatus.AddStack(state.Units.ally2.Status, R.MARIONETTE, 3, 3)
	local filler = 0
	while GridBattle.Summon(state, { Owner = "ally2", Name = "채움", Health = 10 }) do
		filler += 1
	end
	check(filler > 0, "빈 칸을 채웠다")
	local me = GridBattle.Ally(state)
	me.Cooldowns, me.Stamina = {}, 999
	local ok, why = GridBattle.ResolveSkill(state, 1, "Success", noCrit, "Mimic")
	check(not ok and tostring(why):find("빈 칸"), "빈 칸이 없으면 모조 불가: " .. tostring(why))
	check(me.Stamina == 999, "실패하면 스테미나를 쓰지 않는다")
end
print("7 모조 OK")

--=== 8. 불량품 대량생산 · 단 하나의 걸작(코스트 조건) ===--
do
	-- 대량생산: 마리오네트 2 이상이어도 모조 · 쿨 2 · 두 마리씩 · 피해 감소 80%
	local state = standard({ "Puppeteer_E_Mass" })
	BattleStatus.AddStack(state.Units.ally2.Status, R.MARIONETTE, 2, 3)
	check(table.concat(skillIds(state), ","):find("Mimic"), "스택 2 로 모조")
	cast(state, "Mimic")
	local list = GridBattle.Summons(state, "player")
	check(#list == 2, "퍼펫이 두 마리씩")
	check(math.abs(modifierSum(list[1], "DamageDealt", "퍼펫") + 0.8) < 1e-9, "피해량 감소 80%")
	check(GridBattle.Ally(state).Cooldowns.Mimic == 2, "모조 쿨 2")
	-- 상한 4: 두 번 더 쓰면 가장 오래된 퍼펫이 무너진다
	for _ = 1, 2 do
		GridBattle.Ally(state).Cooldowns = {}
		cast(state, "Mimic")
	end
	check(#GridBattle.Summons(state, "player") == 4, "퍼펫 상한 4")
end
do
	-- 걸작: 코스트 3 이하(음악가 2)면 공격력 +50%·페널티 없음·상한 1·출혈 2·쿨 10
	local state = standard({ "Puppeteer_E_Masterpiece" })
	BattleStatus.AddStack(state.Units.ally2.Status, R.MARIONETTE, 3, 3)
	cast(state, "Mimic")
	local puppet = GridBattle.Summons(state, "player")[1]
	check(puppet and puppet.MaxHealth == 3750, "최대 체력 +50%: " .. tostring(puppet and puppet.MaxHealth))
	check(modifierSum(puppet, "DamageDealt", "퍼펫") == 0.5 and modifierSum(puppet, "HealDealt", "퍼펫") == 0 and modifierSum(puppet, "BuffTaken", "퍼펫") == 0, "코스트 2 → 공격력 +50%, 페널티 없음")
	check(puppet.Penalty == false, "쿨 +1 페널티도 없음")
	check(GridBattle.Ally(state).Cooldowns.Mimic == 10, "모조 쿨 10")
	GridBattle.Ally(state).Cooldowns = {}
	cast(state, "Mimic")
	check(#GridBattle.Summons(state, "player") == 1, "퍼펫은 한 마리만")
	-- 조율자(코스트 4)를 본뜨면 +50% 가 없다
	local state2 = standard({ "Puppeteer_E_Masterpiece" })
	BattleStatus.AddStack(state2.Units.ally3.Status, R.MARIONETTE, 3, 3)
	cast(state2, "Mimic")
	local second = GridBattle.Summons(state2, "player")[1]
	check(second.ClassId == "Attuner", "조율자를 본떴다")
	check(modifierSum(second, "DamageDealt", "퍼펫") == 0, "코스트 4 → 공격력 +50% 없음(사양 4-8 ①)")
	check(second.MaxHealth == 3750, "체력 +50% 는 그대로")
	-- 퍼펫은 강화 스킬(4번)을 쓰지 않는다: 조율자 칠성이 가득 차도 1~3번만
	BattleStatus.AddStack(second.Status, R.STAR, 7, 7)
	local used = {}
	runTurn(state2, { player = "ThreadInstinct" })
	for _, event in state2.Events do
		if event.Kind == "Skill" and event.Actor == second.Id then
			used[event.SkillId] = true
		end
	end
	check(next(used) ~= nil and not used.Septentriones, "퍼펫은 강화 스킬을 쓰지 않는다")
end
print("8 대량생산·걸작 OK")

--=== 9. 간극 ===--
do
	local state = party({ member("Puppeteer", 2, 1), member("Musician", 5, 1) })
	local owner, musician = state.Units.player, state.Units.ally2
	pick(state, "ally2")
	check(cellOf(state, "ally2").X == 3 and cellOf(state, "ally2").Y == 1, "같은 행 붙음")
	BattleStatus.AddModifier(musician.Status, "AutoParry", 1.0, -1, "시험") -- 상한 50% 까지 올라간다
	local foe = foeOf(state)
	foe.SkillIndex = 2 -- 산성 침(앞 3열)
	local evaded, gapped, both = 0, 0, 0
	for _ = 1, 60 do
		musician.Health, owner.Health = musician.MaxHealth, owner.MaxHealth
		state.Planned = { "enemy1" }
		local mBefore, oBefore = musician.Health, owner.Health
		GridBattle.ResolveEnemyPhase(state, nil)
		local mHurt, oHurt = musician.Health < mBefore, owner.Health < oBefore
		if not mHurt then
			evaded += 1
			if not oHurt then
				gapped += 1
			end
		else
			both += 1
			check(oHurt, "마리오네트가 맞으면 퍼펫티어도 맞는다")
		end
		if not musician.Marionette then
			pick(state, "ally2")
		end
	end
	check(evaded > 0 and gapped == evaded, string.format("마리오네트가 피한 %d번 모두 퍼펫티어도 피했다(%d)", evaded, gapped))
	check(both > 0, "맞은 때도 있었다(시험 신뢰도)")
end
print("9 간극 OK")

--=== 10. 풀기 ===--
do
	local state = standard()
	local me = state.Units.player
	pick(state, "ally2")
	BattleStatus.AddStack(state.Units.ally2.Status, R.MARIONETTE, 2, 3)
	local musician = state.Units.ally2
	local hp = musician.Health
	cast(state, "Unbind")
	check(not musician.Marionette and BattleStatus.Stack(musician.Status, R.STRUNG) == 0, "풀기로 풀린다")
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == 2, "스택은 유지")
	check(musician.MaxHealth == 5000 and musician.Health == hp, "최대 체력만 돌아오고 현재 체력은 그대로")
	check(BattleStatus.Stack(me.Status, R.PUPPETEER) == 0 and me.Untargetable == nil, "퍼펫티어 상태 끝")
	check(not table.concat(skillIds(state), ","):find("Unbind"), "풀기는 [퍼펫티어]가 있는 동안만")
	-- (음악가는 시작에 [묶임] 1 이 있다 — 한 턴 보낸 뒤 움직여 본다)
	endTurn(state)
	check((GridBattle.PlaceUnit(state, "ally2", 3, 2)), "풀리면 움직일 수 있다")
	-- 다시 지목 가능 · 스택 유지
	pick(state, "ally2")
	check(BattleStatus.Stack(musician.Status, R.MARIONETTE) == 2, "다시 지목해도 스택 유지")
end
print("10 풀기 OK")

--=== 11. 카드 ===--
do
	local counts = { Essential = 0, Rare = 0, Common = 0 }
	for grade in counts do
		for _, card in AbilityCardDefinitions.GetPool("Puppeteer", grade :: any) do
			counts[grade] += 1
			check(CardEffects.IsWired(card.Id), card.Id .. " 배선")
		end
	end
	check(counts.Essential == 3 and counts.Rare == 10 and counts.Common == 20, string.format("카드 3/10/20: %d/%d/%d", counts.Essential, counts.Rare, counts.Common))
	-- 덧칠한 유약: 최대 체력 +20% · 마리오네트가 있으면 턴 시작 보호막
	local glaze = standard({ "Puppeteer_E_Glaze" })
	check(glaze.Units.player.MaxHealth == 6000, "최대 체력 +20%: " .. glaze.Units.player.MaxHealth)
	pick(glaze, "ally2")
	endTurn(glaze)
	check(glaze.Units.player.Status.Shield == BattleStatus.SHIELD_CAP, "[마리오네트]가 있으면 매 턴 보호막: " .. glaze.Units.player.Status.Shield)
	-- 무대에 서는 기도: [퍼펫티어]를 얻을 때 신앙심 +10
	local prayer = standard({ "Puppeteer_C_Prayer" })
	local f0 = prayer.Units.player.Faith
	pick(prayer, "ally2")
	check(prayer.Units.player.Faith == f0 + 10, "신앙심 +10")
	-- 커튼콜: 되돌아올 때 피해 16%
	local curtain = party({ member("Puppeteer", 2, 1, { "Puppeteer_C_Curtain" }), member("Musician", 5, 1) })
	pick(curtain, "ally2")
	local h0 = curtain.Units.player.Health
	hurt(curtain, curtain.Units.ally2, 99999)
	check(h0 - curtain.Units.player.Health == 800, "되돌아오기 피해 16%: " .. (h0 - curtain.Units.player.Health))
	-- 얇은 실: 마리오네트 최대 체력 −45%
	local thin = standard({ "Puppeteer_C_ThinThread" })
	pick(thin, "ally2")
	check(thin.Units.ally2.MaxHealth == 2750, "최대 체력 −45%: " .. thin.Units.ally2.MaxHealth)
	-- 두 번째 첫 무대: 스택 1 로 시작
	local debut = standard({ "Puppeteer_R_SecondDebut" })
	pick(debut, "ally2")
	check(BattleStatus.Stack(debut.Units.ally2.Status, R.MARIONETTE) == 1, "스택 1 로 시작")
	-- 세 번째 줄: 실 최대 3 · 지정 3명
	local third = standard({ "Puppeteer_R_ThirdString" })
	BattleStatus.AddStack(third.Units.player.Status, R.THREAD, 3, 3)
	check(GridBattle.MarionetteLimit(third, "player") == 3, "마리오네트 최대 3명")
	-- 실 잣는 밤: 전투 시작 [실] 1
	local night = standard({ "Puppeteer_R_SpinningNight" })
	check(BattleStatus.Stack(night.Units.player.Status, R.THREAD) == 1, "전투 시작 실 1")
	-- 손끝 굳은살: 실 1당 최대 체력 +4%
	local callus = standard({ "Puppeteer_C_Callus", "Puppeteer_R_SpinningNight" })
	check(callus.Units.player.MaxHealth == 5200, "굳은살: 실 1 → +4%: " .. callus.Units.player.MaxHealth)
	-- 인형의 박수: 퍼펫 수 × 2.5%
	local applause = standard({ "Puppeteer_R_Applause" })
	BattleStatus.AddStack(applause.Units.ally2.Status, R.MARIONETTE, 3, 3)
	cast(applause, "Mimic")
	check(math.abs(modifierSum(applause.Units.ally2, "DamageDealt", "박수") - 0.025) < 1e-9, "필드 퍼펫당 +2.5%")
	-- 저주 인형: 저주 스킬 적중 대상 2턴 저주 받는 피해 +4%
	local curse = party({ member("Puppeteer", 2, 1, { "Puppeteer_C_CurseDoll" }) }, { { 3, 1 } })
	dealt(curse, "Constrict")
	check(math.abs(modifierSum(foeOf(curse), "DamageTaken", "저주 인형") - 0.04) < 1e-9, "저주 인형 +4%")
	-- 끈 감기: 옥죄임으로 끌어온 적이 묶인다
	local wrap = party({ member("Puppeteer", 2, 1, { "Puppeteer_C_Wrap" }) }, { { 4, 1 } })
	dealt(wrap, "Constrict")
	check(BattleStatus.Stack(foeOf(wrap).Status, R.BIND) > 0, "끌어온 적 [묶임]")
	-- 피 묻은 실: 출혈 +1 · 받는 회복량 −30%
	local bloodied = party({ member("Puppeteer", 2, 1, { "Puppeteer_C_BloodThread" }) }, { { 3, 1 } })
	dealt(bloodied, "ThreadInstinct")
	check(foeOf(bloodied).Status.Bleed >= 3, "거는 출혈 +1: " .. foeOf(bloodied).Status.Bleed)
	check(math.abs(BattleStatus.Total(bloodied.Units.player.Status, "HealTaken") + 0.3) < 1e-9, "받는 회복량 −30%")
	-- 완벽한 모방 리스크: 퍼펫이 쓰러지면 최대 체력 30% 피해
	local copy = party({ member("Puppeteer", 2, 1, { "Puppeteer_R_PerfectCopy" }), member("Musician", 5, 1) })
	BattleStatus.AddStack(copy.Units.ally2.Status, R.MARIONETTE, 3, 3)
	cast(copy, "Mimic")
	local puppet = GridBattle.Summons(copy, "player")[1]
	check(math.abs(modifierSum(puppet, "DamageDealt", "퍼펫") + 0.3) < 1e-9, "피해 감소 30%")
	local h1 = copy.Units.player.Health
	hurt(copy, puppet, 99999)
	check(h1 - copy.Units.player.Health == 1500, "퍼펫이 쓰러지면 최대 체력 30% 피해: " .. (h1 - copy.Units.player.Health))
end
print("11 카드 OK")

print("puppeteer_test 통과")
