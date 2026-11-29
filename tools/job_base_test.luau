--[[
	job_base_test.luau — 플로리스트·퍼펫티어가 올라설 공통 기반 점검(2026-11-29 프로그래밍 1단계).
	  lune run tools/job_base_test.luau
	  1 속성 꼬리표(모든 스킬) · 2 속성 가하는/받는 피해량·훅 정보 · 3 직업별 최대 체력 · 4 장판·소환·끌어오기/밀기·대상 제외·받는 버프 효율 · 5 전투 끝 정리
	실패하면 오류로 끝난다.
]]
local loadShared = require("./lune_env")

local BattleSkills = loadShared("BattleSkills")
local BattleStatus = loadShared("BattleStatus")
local BattleGrid = loadShared("BattleGrid")
local CardEffects = loadShared("CardEffects/init")
local CharacterDefinitions = loadShared("CharacterDefinitions")
local GridBattle = loadShared("GridBattle")
local ProgressionDefinitions = loadShared("ProgressionDefinitions")
local StatDefinitions = loadShared("StatDefinitions")
loadShared("AbilityCards/init").Register()

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end

local function noCrit(): number
	return 0.99
end

local seed = 5
local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end

local function member(classId: string, x: number, y: number): any
	return { ClassId = classId, X = x, Y = y, Cards = {}, Name = classId, Health = 5000, Power = 10, Stamina = 999 }
end

local function party(members: { any }, enemies: { string }?, cells: { { number } }?): any
	return GridBattle.NewParty(1, members, {
		Name = "시험",
		Enemies = enemies or { "Slime" },
		Cells = cells or { { 1, 1 } },
		HealthScale = 1000,
		PowerScale = 1,
	}, { SkipValidate = true })
end

--=== 1. 속성 꼬리표: 모든 스킬에 8 속성 중 하나 ===--
local valid: { [string]: boolean } = {}
for _, id in BattleStatus.ATTRS do
	valid[id] = true
end
check(#BattleStatus.ATTRS == 8, "속성은 여덟")
do
	local count = 0
	local seen: { [string]: boolean } = {}
	local function scan(list: { any }, label: string)
		for _, skill in list do
			check(valid[skill.Attr], string.format("%s %s(%s) 에 속성 꼬리표가 없다/틀렸다: %s", label, skill.Id, skill.Name, tostring(skill.Attr)))
			if not seen[skill.Id] then
				seen[skill.Id] = true
				count += 1
			end
		end
	end
	for _, class in CharacterDefinitions.All() do
		scan(BattleSkills.ForClass(class.Id), class.Id)
	end
	scan(BattleSkills.ForClass("Protagonist"), "Protagonist")
	scan(BattleSkills.Upgrades(), "강화")
	scan(BattleSkills.Focus(), "집중")
	scan(BattleSkills.DuelistDefense(), "방어 태세")
	scan(BattleSkills.Common(), "공용")
	scan(BattleSkills.Enemy(), "적")
	scan(BattleSkills.Boss(), "보스")
	print("1 속성 꼬리표: 스킬 " .. count .. "개 모두 있음")
	-- 사양 4-1 대표값
	local function attr(id: string): string?
		local skill = BattleSkills.ById(id)
		return skill and skill.Attr
	end
	check(attr("ProtagonistStrike") == "Physical" and attr("Brillante") == "Holy" and attr("Collapse") == "Dark", "표 대표값 1")
	check(attr("ForcedDuel") == "Curse" and attr("SpaceCut") == "Arcane" and attr("Megrez") == "Fire", "표 대표값 2")
	check(attr("SlimeSpit") == "Nature" and attr("MemoryLeak") == "Water" and attr("CallistoPhoto") == "Fire", "표 대표값 3")
	check(attr("CallistoShower") == "Holy" and attr("CallistoSubmerge") == "Dark" and attr("Guard") == "Physical", "표 대표값 4")
end

-- 던지기는 병 따라
do
	local R = loadShared("ClassResources")
	local state = party({ member("Alchemist", 3, 1) })
	local me = GridBattle.Ally(state)
	local function throwAttr(): string
		local seen = ""
		local old = CardEffects.Fire
		CardEffects.Fire = function(runtime: any, hook: string, info: any, ...)
			if hook == "BeforeSkill" then
				seen = info.Attr
			end
			return old(runtime, hook, info, ...)
		end
		me.Cooldowns = {}
		GridBattle.ResolveSkill(state, 1, "Success", noCrit, "Throw")
		CardEffects.Fire = old
		return seen
	end
	me.Status.Stacks[R.POISON_BOTTLE], me.Status.Stacks[R.FIRE_BOTTLE], me.Status.Stacks[R.OIL_BOTTLE] = 0, 0, 0
	check(throwAttr() == "Physical", "병이 없으면 던지기는 물리")
	me.Status.Stacks[R.OIL_BOTTLE] = 1
	check(throwAttr() == "Water", "기름 병 = 물")
	me.Status.Stacks[R.FIRE_BOTTLE] = 1
	check(throwAttr() == "Fire", "화염병 = 불")
	me.Status.Stacks[R.POISON_BOTTLE] = 1
	check(throwAttr() == "Nature", "독 병 = 자연")
	print("1 던지기 속성: 병 따라 OK")
end

--=== 2. 속성 가하는/받는 피해량 · 훅 정보 ===--
local function skillDamage(setup: ((any) -> ())?): number
	local state = party({ member("Berserker", 3, 1) })
	if setup then
		setup(state)
	end
	local foe = state.Units.enemy1
	local before = foe.Health
	GridBattle.ResolveSkill(state, 1, "Success", noCrit)
	return before - foe.Health
end
local base = skillDamage()
check(base > 0, "기준 피해가 있어야 한다")
-- 광전사 1번(분쇄)은 물리
local dealtPhysical = skillDamage(function(s)
	BattleStatus.AddModifier(GridBattle.Ally(s).Status, "DamageDealt", 0.5, -1, "시험", "Physical")
end)
local dealtFire = skillDamage(function(s)
	BattleStatus.AddModifier(GridBattle.Ally(s).Status, "DamageDealt", 0.5, -1, "시험", "Fire")
end)
local dealtPlain = skillDamage(function(s)
	BattleStatus.AddModifier(GridBattle.Ally(s).Status, "DamageDealt", 0.5, -1, "시험")
end)
check(math.abs(dealtPhysical - base * 1.5) <= 1.5, string.format("물리 가하는 피해량 +50%%: %d → %d", base, dealtPhysical))
check(dealtFire == base, "불 가하는 피해량은 물리 스킬에 안 든다")
check(dealtPlain == dealtPhysical, "속성 없는 가하는 피해량 +50% 는 그대로 센다(옛 동작)")
local takenPhysical = skillDamage(function(s)
	BattleStatus.AddModifier(s.Units.enemy1.Status, "DamageTaken", 0.5, -1, "시험", "Physical")
end)
local takenFire = skillDamage(function(s)
	BattleStatus.AddModifier(s.Units.enemy1.Status, "DamageTaken", 0.5, -1, "시험", "Fire")
end)
local takenPlain = skillDamage(function(s)
	BattleStatus.AddModifier(s.Units.enemy1.Status, "DamageTaken", 0.5, -1, "시험")
end)
check(math.abs(takenPhysical - base * 1.5) <= 1.5, string.format("물리 받는 피해량 +50%%: %d → %d", base, takenPhysical))
check(takenFire == base, "불 받는 피해량은 물리 타격에 안 든다")
check(takenPlain == takenPhysical, "속성 없는 받는 피해량은 그대로")
-- 곱/합: 가하는은 곱 칸, 받는은 합 칸 — 둘을 같이 걸면 1.5 × 1.5
local both = skillDamage(function(s)
	BattleStatus.AddModifier(GridBattle.Ally(s).Status, "DamageDealt", 0.5, -1, "시험", "Physical")
	BattleStatus.AddModifier(s.Units.enemy1.Status, "DamageTaken", 0.5, -1, "시험", "Physical")
end)
check(math.abs(both - base * 2.25) <= 2.5, string.format("가하는 × 받는 = 2.25배: %d → %d", base, both))
-- 속성 한정 보정은 Total(속성 없음)에 안 센다
do
	local st = BattleStatus.New()
	BattleStatus.AddModifier(st, "DamageTaken", 0.5, -1, "시험", "Fire")
	check(BattleStatus.Total(st, "DamageTaken") == 0 and BattleStatus.Total(st, "DamageTaken", "Fire") == 0.5, "Total 속성 걸러내기")
	check(BattleStatus.Snapshot(st).Modifiers[1].Attr == "Fire", "스냅샷에 속성이 실린다")
end
print("2 속성 가하는/받는 피해량 OK")

-- 적 기술(받는 쪽): SlimeSpit = 자연, SlimeTackle = 물리 — 속성 받는 피해량이 맞는 것만 키운다
local function takenFromEnemy(skillId: string, setup: ((any) -> ())?): number
	local state = party({ member("Berserker", 1, 1) })
	if setup then
		setup(state)
	end
	local me = GridBattle.Ally(state)
	local before = me.Health
	GridBattle.ResolveDodge(state, "enemy1", "Fail", nil, BattleSkills.ById(skillId))
	return before - me.Health
end
do
	local spit = takenFromEnemy("SlimeSpit")
	local tackle = takenFromEnemy("SlimeTackle")
	check(spit > 0 and tackle > 0, "슬라임 기술이 맞는다")
	local function nature(s: any)
		BattleStatus.AddModifier(GridBattle.Ally(s).Status, "DamageTaken", 1.0, -1, "시험", "Nature")
	end
	check(math.abs(takenFromEnemy("SlimeSpit", nature) - spit * 2) <= 2, "자연 받는 피해량 +100% — 산성 침 2배")
	check(takenFromEnemy("SlimeTackle", nature) == tackle, "자연 받는 피해량은 몸통 박치기에 안 든다")
	local function enemyDealt(s: any)
		BattleStatus.AddModifier(s.Units.enemy1.Status, "DamageDealt", 1.0, -1, "시험", "Nature")
	end
	check(math.abs(takenFromEnemy("SlimeSpit", enemyDealt) - spit * 2) <= 2, "적의 자연 가하는 피해량 +100%")
	check(takenFromEnemy("SlimeTackle", enemyDealt) == tackle, "적의 자연 가하는 피해량은 물리에 안 든다")
	print("2 적 기술 속성 OK")
end

-- 훅 정보에 Attr·IsSkill: BeforeSkill · BeforeHit · Hit · AfterSkill · BeforeTaken · Taken · Damaged
do
	local seen: { [string]: any } = {}
	local old = CardEffects.Fire
	CardEffects.Fire = function(runtime: any, hook: string, info: any, ...)
		if type(info) == "table" and info.Attr then
			seen[hook] = info
		end
		return old(runtime, hook, info, ...)
	end
	local state = party({ member("Attuner", 1, 1) })
	GridBattle.ResolveSkill(state, 1, "Success", noCrit) -- 조율자 = 불
	local victim = party({ member("Berserker", 1, 1) }) -- 조율자는 보호막이 있어 피해가 안 들어간다
	GridBattle.ResolveDodge(victim, "enemy1", "Fail", nil, BattleSkills.ById("SlimeSpit"))
	CardEffects.Fire = old
	for _, hook in { "BeforeSkill", "BeforeHit", "Hit", "AfterSkill" } do
		check(seen[hook] and seen[hook].Attr == "Fire" and seen[hook].IsSkill == true, hook .. " 정보: 불·IsSkill")
	end
	for _, hook in { "BeforeTaken", "Taken", "Damaged" } do
		check(seen[hook] and seen[hook].Attr == "Nature", hook .. " 정보: 자연(산성 침) " .. tostring(seen[hook] and seen[hook].Attr))
	end
	check(seen.Taken.IsSkill == true and seen.Taken.Skill and seen.Taken.Skill.Id == "SlimeSpit", "Taken 에 IsSkill·Skill")
	print("2 훅 정보(Attr·IsSkill) OK")
end

-- 지속 피해는 꼬리표가 없다: 화상 틱은 Fire 피해지만 Attr 보정이 안 든다
do
	local state = party({ member("Berserker", 1, 1) })
	local foe = state.Units.enemy1
	BattleStatus.AddModifier(foe.Status, "DamageTaken", 5.0, -1, "시험", "Fire")
	BattleStatus.AddBurn(foe.Status, 10)
	local before = foe.Health
	GridBattle.EndTurn(state)
	local plain = state.Units.enemy1
	local expected = math.floor(plain.MaxHealth * BattleStatus.BurnRatio(10))
	check(before - plain.Health == expected, string.format("지속 피해에 속성 보정이 안 든다: %d vs %d", before - plain.Health, expected))
	print("2 지속 피해 무속성 OK")
end

--=== 3. 직업별 최대 체력 ===--
do
	local block = StatDefinitions.NewBlock()
	local rows = {}
	local classes = {}
	for _, class in CharacterDefinitions.All() do
		table.insert(classes, class.Id)
	end
	table.insert(classes, "Protagonist")
	table.insert(classes, "Florist")
	table.insert(classes, "Puppeteer")
	for _, id in classes do
		local classHealth = CharacterDefinitions.BattleHealth(id)
		local now = ProgressionDefinitions.MaxHealthWithStats(1, block, classHealth)
		local old = ProgressionDefinitions.MaxHealthWithStats(1, block)
		check(now == classHealth and old == 60, id .. " 1레벨 체력은 직업 값, 옛 값은 60")
		table.insert(rows, string.format("%s %d(옛 %d)", id, now, old))
	end
	check(CharacterDefinitions.BattleHealth("Florist") == 110 and CharacterDefinitions.BattleHealth("Puppeteer") == 70, "새 직업 값(사양 4-6)")
	check(CharacterDefinitions.BattleHealth("Protagonist") == 100, "주인공 100")
	-- 레벨 6 = +10, 체력 스탯 1점 = +4
	local vit = StatDefinitions.NewBlock()
	vit.Main.Vitality = 1
	check(ProgressionDefinitions.MaxHealthWithStats(6, vit, 110) == 110 + 10 + 4, "레벨·스탯은 직업 값 위에 그대로 얹힌다")
	check(ProgressionDefinitions.MaxHealthWithStats(6, block) == 70, "classHealth 를 안 주면 옛 60 기준(호환)")
	print("3 직업별 체력: " .. table.concat(rows, " · "))
end

--=== 4-a. 판 위 장판 ===--
do
	local state = party({ member("Berserker", 1, 1), member("Musician", 3, 3) })
	-- 자리: 2×2 가 판 안에, 덮는 자리 먼저
	for _ = 1, 60 do
		local zone = GridBattle.PlaceZone(state, { Id = "Thymus", Side = "Ally", Turns = 1, Cover = true }, rng)
		check(zone and zone.X >= 1 and zone.X <= 5 and zone.Y >= 1 and zone.Y <= 2 and zone.W == 2 and zone.H == 2, "2×2 가 6×3 안")
		local covers = false
		for _, id in { "player", "ally2" } do
			local cell = BattleGrid.CellOf(state.Grid, id)
			if cell and cell.X >= zone.X and cell.X <= zone.X + 1 and cell.Y >= zone.Y and cell.Y <= zone.Y + 1 then
				covers = true
			end
		end
		check(covers, "Cover — 아군을 덮는 자리를 먼저")
		check(#state.Zones == 1, "같은 Id 는 하나만")
	end
	GridBattle.RemoveZone(state)
	check(#state.Zones == 0, "RemoveZone")

	-- 위에 있으면 받는/가하는 피해 수정(위에 안 선 유닛은 그대로)
	GridBattle.PlaceZone(state, { Id = "Z", Side = "Ally", X = 1, Y = 1, Turns = 2, Taken = 1.0, Dealt = 0.5 })
	check(GridBattle.ZoneMod(state, "player", "Taken") == 1.0 and GridBattle.ZoneMod(state, "ally2", "Taken") == 0, "위에 선 유닛만")
	local me = GridBattle.Ally(state)
	local a = me.Health
	GridBattle.ResolveDodgeFor(state, "enemy1", "player", "Fail", nil, BattleSkills.ById("SlimeTackle"))
	local onZone = a - me.Health
	GridBattle.RemoveZone(state)
	local b = me.Health
	GridBattle.ResolveDodgeFor(state, "enemy1", "player", "Fail", nil, BattleSkills.ById("SlimeTackle"))
	local offZone = b - me.Health
	check(offZone > 0 and math.abs(onZone - offZone * 2) <= 2, string.format("장판 받는 피해량 +100%%: %d → %d", offZone, onZone))

	-- 속성 한정 장판: 자연 타격에만
	GridBattle.PlaceZone(state, { Id = "Z", Side = "Ally", X = 1, Y = 1, Turns = 2, Taken = 1.0, Attr = "Nature" })
	check(GridBattle.ZoneMod(state, "player", "Taken", "Nature") == 1.0 and GridBattle.ZoneMod(state, "player", "Taken", "Physical") == 0, "속성 한정 장판")
	GridBattle.RemoveZone(state)

	-- 가하는 피해: 장판 위에서 쓰는 스킬
	local function zoneSkillDamage(onZoneCell: boolean): number
		local s = party({ member("Berserker", 3, 1) })
		if onZoneCell then
			GridBattle.PlaceZone(s, { Id = "Z", Side = "Ally", X = 3, Y = 1, Turns = 2, Dealt = 0.5 })
		end
		local foe = s.Units.enemy1
		local before = foe.Health
		GridBattle.ResolveSkill(s, 1, "Success", noCrit)
		return before - foe.Health
	end
	local plain, boosted = zoneSkillDamage(false), zoneSkillDamage(true)
	check(math.abs(boosted - plain * 1.5) <= 1.5, string.format("장판 가하는 피해량 +50%%: %d → %d", plain, boosted))

	-- 적 진형 장판(위에 선 적이 받는 피해)
	local s2 = party({ member("Berserker", 3, 1) })
	GridBattle.PlaceZone(s2, { Id = "C", Side = "Enemy", X = 1, Y = 1, Turns = 1, Taken = 0.5 })
	local foe = s2.Units.enemy1
	local before = foe.Health
	GridBattle.ResolveSkill(s2, 1, "Success", noCrit)
	check(math.abs((before - foe.Health) - plain * 1.5) <= 1.5, "적 진형 장판 받는 피해량")

	-- 사라지는 때: 라운드 끝(EndTurn)마다 −1
	local s3 = party({ member("Berserker", 3, 1) })
	GridBattle.PlaceZone(s3, { Id = "One", Side = "Ally", X = 1, Y = 1, Turns = 1 })
	GridBattle.PlaceZone(s3, { Id = "Two", Side = "Enemy", X = 1, Y = 1, Turns = 2 })
	check(#GridBattle.Snapshot(s3).Zones == 2, "스냅샷에 장판")
	GridBattle.EndTurn(s3)
	check(#s3.Zones == 1 and s3.Zones[1].Id == "Two" and s3.Zones[1].Turns == 1, "Turns 1 은 첫 라운드 끝에, 2 는 한 번 남는다")
	GridBattle.EndTurn(s3)
	check(#s3.Zones == 0, "Turns 2 는 두 번째 라운드 끝에")
	print("4 판 위 장판 OK")
end

--=== 4-b. 소환 유닛 ===--
do
	local state = party({ member("Berserker", 2, 2), member("Musician", 6, 3) })
	local p, why = GridBattle.Summon(state, { Owner = "player", Name = "퍼펫", Health = 50, Near = "player" })
	check(p and not why, "소환 성공")
	local cell = BattleGrid.CellOf(state.Grid, p.Id)
	check(cell and cell.Side == "Ally" and math.abs(cell.X - 2) + math.abs(cell.Y - 2) == 1, "본뜬 대상에 가장 가까운 빈 칸")
	check(p.Summon and p.Owner == "player" and p.Side == "Ally", "소환 표시")
	check(#GridBattle.Allies(state) == 2 and #GridBattle.Summons(state, "player") == 1, "파티원이 아니다")
	check(GridBattle.Snapshot(state).Units[p.Id].Summon == true, "스냅샷 표시")
	check(not table.find(GridBattle.ActionOrder(state), p.Id), "행동 순서에 안 낀다")
	-- 예고 칸에 서 있으면 맞는다(슬라임 몸통 박치기 Line 2 — 적 (1,1) 줄 앞 두 칸)
	GridBattle.Summon(state, { Owner = "player", Name = "퍼펫", Health = 50, X = 1, Y = 1 })
	local front = state.Units.summon2
	state.Units.enemy1.SkillIndex = 1
	local hit = GridBattle.ThreatenedAllies(state, state.Units.enemy1)
	check(table.find(hit, front.Id), "예고 칸의 소환 유닛이 맞는다")
	local hp = front.Health
	local ok = GridBattle.ResolveDodgeFor(state, "enemy1", front.Id, "Fail", nil, BattleSkills.ById("SlimeTackle"))
	check(ok and front.Health < hp, "소환 유닛이 피해를 입는다")
	GridBattle.DebugHitPart(state, front.Id, 9999)
	check(not front.Alive and BattleGrid.CellOf(state.Grid, front.Id) == nil, "쓰러지면 사라진다")
	check(#GridBattle.Summons(state) == 1 and state.Outcome == "Ongoing", "다른 소환 유닛·전투는 그대로")
	-- 빈 칸이 없으면 소환 실패
	local made = 0
	while true do
		local unit = GridBattle.Summon(state, { Owner = "player", Name = "퍼펫", Health = 1 })
		if not unit then
			break
		end
		made += 1
		check(made < 30, "무한 소환")
	end
	local failed, reason = GridBattle.Summon(state, { Owner = "player", Name = "퍼펫", Health = 1 })
	check(failed == nil and reason and string.find(reason, "빈 칸"), "빈 칸 없으면 소환 실패 — " .. tostring(reason))
	check(#GridBattle.Summons(state) + 2 == 18, "아군 판 18칸이 다 찬다(파티 2 + 소환)")
	-- 소환 유닛이 남아도 파티원이 다 쓰러지면 패배, 끝나면 소환 유닛이 사라진다
	GridBattle.DebugSetHealth(state, "player", 0)
	GridBattle.DebugSetHealth(state, "ally2", 0)
	check(state.Outcome == "Defeat", "소환 유닛은 패배 판정을 늦추지 않는다")
	check(#GridBattle.Summons(state) == 0 and BattleGrid.CellOf(state.Grid, "summon3") == nil, "전투가 끝나면 소환 유닛이 사라진다")
	print("4 소환 유닛 OK")
end

--=== 4-c. 끌어오기·밀기 ===--
do
	local function setup(): any
		return party({ member("Berserker", 3, 2), member("Musician", 6, 2), member("Quasar", 1, 3), member("Duelist", 2, 3) })
	end
	local function at(state: any, id: string): string
		local c = BattleGrid.CellOf(state.Grid, id)
		return c.X .. "," .. c.Y
	end
	-- 대상이 같은 행 뒤쪽: 앞쪽 붙은 칸으로
	local s = setup()
	check(GridBattle.PullUnit(s, "ally2", "player") and at(s, "ally2") == "4,2", "뒤쪽 대상은 anchor 바로 뒤 칸으로")
	check(not GridBattle.PullUnit(s, "ally2", "player"), "이미 붙어 있으면 이동 없음")
	check(not GridBattle.PullUnit(s, "player", "player"), "자신을 지목하면 이동 없음")
	-- 위아래가 더 먼 쪽(같으면 위·아래 먼저)
	s = setup()
	GridBattle.PullUnit(s, "ally3", "ally2") -- ally3(1,3) anchor(6,2): |dx|=5 > |dy|=1 → 앞뒤 축, 뒤(x 작은 쪽)
	check(at(s, "ally3") == "5,2", "앞뒤 축으로 끌려온다: " .. at(s, "ally3"))
	s = setup()
	BattleGrid.Move(s.Grid, "ally2", 4, 1) -- anchor player(3,2), target (4,1): |dx|=1 = |dy|=1 → 위·아래 먼저
	GridBattle.PullUnit(s, "ally2", "player")
	check(at(s, "ally2") == "3,1", "같으면 위·아래 먼저: " .. at(s, "ally2"))
	-- 붙은 칸이 차 있으면 그 방향 쪽 빈 칸 중 anchor 에 가장 가까운 칸
	s = setup()
	BattleGrid.Place(s.Grid, "ally4", "Ally", 4, 2) -- 막는 유닛(ally4 는 (4,2) 로 옮김)
	check(GridBattle.PullUnit(s, "ally2", "player"), "차 있어도 가까운 빈 칸으로")
	local landed = BattleGrid.CellOf(s.Grid, "ally2")
	check(landed.X > 3 and math.abs(landed.X - 3) + math.abs(landed.Y - 2) == 2, "anchor 와 거리 2 의 빈 칸: " .. at(s, "ally2"))
	-- 빈 칸이 없으면 옮기지 않는다
	local wall = party({ member("Berserker", 3, 2), member("Musician", 6, 2) })
	for x = 4, 5 do
		for y = 1, 3 do
			GridBattle.Summon(wall, { Owner = "player", Name = "벽", Health = 1, X = x, Y = y })
		end
	end
	check(not GridBattle.PullUnit(wall, "ally2", "player") and at(wall, "ally2") == "6,2", "빈 칸이 없으면 옮기지 않는다")
	-- 밀기
	s = party({ member("Berserker", 3, 2), member("Musician", 4, 2) })
	check(GridBattle.PushUnit(s, "ally2", "player", 2) == 2 and at(s, "ally2") == "6,2", "2칸 민다")
	check(GridBattle.PushUnit(s, "ally2", "player", 3) == 0, "판 끝에서 멈춘다")
	s = party({ member("Berserker", 3, 2), member("Musician", 3, 1) })
	check(GridBattle.PushUnit(s, "ally2", "player", 5) == 0 and at(s, "ally2") == "3,1", "위쪽 끝에서는 안 밀린다")
	-- 적 끌어오기(옥죄임): 같은 행에서 앞열(x=1)로 빈 칸만큼
	local foe = party({ member("Berserker", 3, 2) }, { "Slime", "Slime" }, { { 4, 1 }, { 2, 1 } })
	check(GridBattle.PullToFront(foe, "enemy1") == 1 and at(foe, "enemy1") == "3,1", "앞의 적에 막히면 거기까지: " .. at(foe, "enemy1"))
	check(GridBattle.PullToFront(foe, "enemy2") == 1 and at(foe, "enemy2") == "1,1", "빈 칸이면 앞열까지")
	local boss = GridBattle.New(1, "시험", 5000, 20, "Berserker", 20, 999, {}, { Name = "칼리스토", Enemies = { "Callisto" }, HealthScale = 1, PowerScale = 1 })
	check(GridBattle.PullToFront(boss, boss.Callisto.UnitId) == 0, "보스는 안 끌린다")
	print("4 끌어오기·밀기 OK")
end

--=== 4-d. 단일 지정 대상 제외 ===--
do
	local state = party({ member("Berserker", 1, 1), member("Musician", 3, 2), member("Quasar", 3, 3) })
	GridBattle.SetUntargetable(state, "ally2", true)
	state.Units.ally2.Taunt = 5
	for _ = 1, 300 do
		local picked = GridBattle.PickTarget(state, rng)
		check(picked and picked.Id ~= "ally2", "대상 제외 유닛은 고르지 않는다(도발이 있어도)")
		check(GridBattle.RedirectTarget(state, "player", rng) ~= "ally2", "도발 가로채기에서도 빠진다")
	end
	-- 예고 칸 안에 서 있으면 맞는다
	local lane = party({ member("Berserker", 1, 1) })
	lane.Units.player.Untargetable = true
	check(table.find(GridBattle.ThreatenedAllies(lane, lane.Units.enemy1), "player"), "예고 칸에 서 있으면 맞는다")
	-- 다른 아군이 모두 쓰러지면 풀린다
	GridBattle.DebugSetHealth(state, "player", 0)
	GridBattle.DebugSetHealth(state, "ally3", 0)
	check(GridBattle.PickTarget(state, rng).Id == "ally2", "혼자 남으면 풀린다")
	print("4 대상 제외 OK")
end

--=== 4-e. 받는 버프 효율·받는 회복량·명중률(기존 보정값 재사용) ===--
do
	local st = BattleStatus.New()
	check(BattleStatus.BuffScale(st) == 1, "버프 효율 기본 1")
	BattleStatus.AddModifier(st, "BuffTaken", -0.5, -1, "퍼펫")
	check(BattleStatus.BuffScale(st) == 0.5, "퍼펫 받는 버프 효율 −50%")
	BattleStatus.AddModifier(st, "BuffTaken", 0.2, -1, "Ribes")
	check(math.abs(BattleStatus.BuffScale(st) - 0.7) < 1e-9, "+20% 가 더해진다")
	BattleStatus.AddModifier(st, "BuffTaken", -5, -1, "시험")
	check(BattleStatus.BuffScale(st) == 0, "0 밑으로는 안 내려간다")
	local state = party({ member("Berserker", 1, 1) })
	local me = GridBattle.Ally(state)
	BattleStatus.AddModifier(me.Status, "HealTaken", -0.5, -1, "시험")
	me.Health = 100
	check(BattleStatus.Total(me.Status, "HealTaken") == -0.5 and BattleStatus.Total(me.Status, "Accuracy") == 0, "받는 회복량·명중률 보정값은 이미 있다")
	print("4 받는 버프 효율 OK")
end

--=== 5. 전투가 끝나면 상태이상·장판·소환이 끝난다 ===--
do
	local state = party({ member("Berserker", 3, 1) })
	local me = GridBattle.Ally(state)
	BattleStatus.AddModifier(me.Status, "DamageDealt", 0.3, -1, "시험")
	BattleStatus.AddBurn(state.Units.enemy1.Status, 5)
	GridBattle.PlaceZone(state, { Id = "Z", Side = "Ally", Turns = 5 })
	GridBattle.Summon(state, { Owner = "player", Name = "퍼펫", Health = 10 })
	GridBattle.DebugSetHealth(state, "enemy1", 0)
	check(state.Outcome == "Victory", "승리")
	check(#state.Zones == 0 and #GridBattle.Summons(state) == 0, "승리하면 장판·소환 유닛이 사라진다")
	-- 다음 전투는 새 상태(상태 보정·자원은 전투 상태에만 있다)
	local next = party({ member("Berserker", 3, 1) })
	local fresh = GridBattle.Ally(next)
	check(#fresh.Status.Modifiers == 0 and fresh.Status.Burn == 0 and #next.Zones == 0 and next.Units.enemy1.Status.Burn == 0, "다음 전투는 상태이상 없이 시작")
	print("5 전투 끝 정리 OK")
end

print("job_base_test 통과")
