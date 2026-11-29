--[[
	florist_test.luau — 플로리스트(2026-11-29 프로그래밍 2단계) 점검.
	  lune run tools/florist_test.luau
	  1 정의·스킬·코스트 · 2 꽃가루(갱신·속성 보정·불 소모 한 번) · 3 flos 획득·버프·장판 · 4 Floresco(장착·스테미나 부족 체력·초기화·버프 꺼짐) ·
	  5 만개(매 턴·조건) · 6 봉오리 · 7 화원(체력 하한 1·나눔) · 8 낙화·가시 화원·독초 · 9 카드 표본·배선
	실패하면 오류로 끝난다.
]]
local loadShared = require("./lune_env")

local BattleSkills = loadShared("BattleSkills")
local BattleSkillEffects = loadShared("BattleSkillEffects")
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

local function giveAllFlos(state: any)
	for _, kind in R.FLOS_KINDS do
		BattleSkillEffects.GainFlos(GridBattle.Ally(state), kind)
	end
end

--=== 1. 정의 ===--
check(PartyBalance.COSTS.Florist == 5, "코스트 5")
check(CharacterDefinitions.BattleHealth("Florist") == 110, "전투 체력 110")
check(CharacterDefinitions.Get("Florist").Role == "디버핑 딜러", "역할")
do
	local state = party({ member("Florist", 3, 1) })
	local ids: { string } = {}
	for _, skill in GridBattle.SkillList(state) do
		table.insert(ids, skill.Id)
	end
	for _, id in { "Daphne", "Iris", "Lythrum" } do
		check(table.find(ids, id), "스킬 " .. id)
		check(BattleSkills.AttrOf(BattleSkills.ById(id)) == "Nature", id .. " 는 자연")
	end
	check(BattleSkills.ById("Floresco").HealthForStamina, "Floresco 는 스테미나 부족분을 체력으로")
	check(BattleSkills.ById("Iris").Shape.Cells and #BattleSkills.ById("Iris").Shape.Cells == 4, "Iris 는 ㅏ 4칸")
	check(BattleStatus.Stack(GridBattle.Ally(state).Status, R.FLOS) == 0 and GridBattle.Ally(state).Status.Stacks.Flos == 0, "전투 시작 flos 0(상태는 남는다)")
	check(#ClassPassives.Get("Florist").Passives == 4, "패시브 넷")
	for _, passive in ClassPassives.Get("Florist").Passives do
		check(CardEffects.IsWired(passive.Id), passive.Id .. " 배선")
	end
	check(CardEffects.IsWired("Florist_Kit"), "키트 배선")
end
print("1 정의 OK")

--=== 2. 꽃가루 ===--
do
	local state = party({ member("Florist", 3, 1) })
	local foe = foeOf(state)
	local first = dealt(state, "Daphne")
	check(BattleStatus.HasMark(foe.Status, R.POLLEN), "Daphne 가 꽃가루를 건다")
	check(math.abs(BattleStatus.Total(foe.Status, "DamageTaken", "Nature") - 0.2) < 1e-9, "자연 +20%")
	check(math.abs(BattleStatus.Total(foe.Status, "DamageTaken", "Fire") - 0.7) < 1e-9, "불 +70%")
	check(BattleStatus.Stack(foe.Status, R.POLLEN) == 1, "최대 1스택")
	-- 다시 걸면 3턴으로 갱신
	for _, modifier in foe.Status.Modifiers do
		if modifier.Source == "꽃가루" then
			modifier.Turns = 1
		end
	end
	local second = dealt(state, "Daphne")
	local turns = 0
	for _, modifier in foe.Status.Modifiers do
		if modifier.Source == "꽃가루" then
			turns = math.max(turns, modifier.Turns)
		end
	end
	check(turns == 3, "다시 걸면 3턴 갱신: " .. turns)
	local count = 0
	for _, modifier in foe.Status.Modifiers do
		if modifier.Source == "꽃가루" then
			count += 1
		end
	end
	check(count == 2, "속성별 보정 둘만(쌓이지 않음): " .. count)
	check(second > first * 1.1, string.format("꽃가루가 자연 피해 +20%%: %d → %d", first, second))
	-- 꽃가루가 걸리면 Daphne 가 가하는 피해량 −30%(2턴)도 걸린다
	check(math.abs(BattleStatus.Total(foe.Status, "DamageDealt") + 0.3) < 1e-9, "가하는 피해량 −30%")
end
-- 불 스킬: 모든 타격 +70%, 스킬이 끝난 뒤 한 번만 소모, 화상 3
do
	local function fireRun(withPollen: boolean): (number, any)
		local state = party({ member("Attuner", 3, 1), member("Florist", 5, 1) })
		local foe = foeOf(state)
		if withPollen then
			BattleStatus.ApplyMark(foe.Status, R.POLLEN)
		end
		local before = foe.Health
		cast(state, "Megrez")
		return before - foe.Health, foe
	end
	local plain = fireRun(false)
	local boosted, foe = fireRun(true)
	check(boosted > plain * 1.5, string.format("불 +70%%: %d → %d", plain, boosted))
	check(not BattleStatus.HasMark(foe.Status, R.POLLEN), "불 스킬에 맞으면 꽃가루 소모")
	check(foe.Status.Burn >= 3, "소모되며 화상 3 이상: " .. foe.Status.Burn)
end
-- 지속 피해(화상 틱)는 스킬이 아니라 꽃가루를 지우지 않는다
do
	local state = party({ member("Florist", 3, 1) })
	local foe = foeOf(state)
	BattleStatus.ApplyMark(foe.Status, R.POLLEN)
	BattleStatus.AddBurn(foe.Status, 5)
	GridBattle.EndTurn(state)
	check(BattleStatus.HasMark(foe.Status, R.POLLEN), "화상 틱은 꽃가루를 지우지 않는다")
end
print("2 꽃가루 OK")

--=== 3. flos ===--
do
	local state = party({ member("Florist", 3, 1) })
	local me = GridBattle.Ally(state)
	cast(state, "Daphne")
	check(BattleSkillEffects.HasFlos(me.Status, "Daphne"), "Daphne 를 쓰면 flos - Daphne")
	check(BattleStatus.Stack(me.Status, R.FLOS) == 1, "flos 1")
	cast(state, "Iris")
	cast(state, "Lythrum")
	check(BattleStatus.Stack(me.Status, R.FLOS) == 3, "세 스킬 → flos 3")
	check(not BattleSkillEffects.GainFlos(me, "Iris"), "이미 있는 종은 또 얻지 않는다")
	check(BattleSkillEffects.LoseFlos(me, "Lythrum") and BattleStatus.Stack(me.Status, R.FLOS) == 2, "한 종 잃기")
end
-- 종마다 다른 버프
do
	local strong = member("Florist", 3, 1)
	strong.Power = 300 -- 무기 공격력이 커야 +20%가 눈에 띈다
	local base = party({ strong })
	local boosted = party({ strong })
	BattleSkillEffects.GainFlos(GridBattle.Ally(boosted), "Daphne")
	local a, b = dealt(base, "Lythrum") + 0, dealt(boosted, "Lythrum")
	-- 두 번째 쪽은 Lythrum 도 얻는다. 같은 조건에서 비교하려고 Lythrum 은 둘 다 첫 시전
	check(b > a * 1.1, string.format("flos - Daphne 무기 공격력 +20%%: %d → %d", a, b))
	local state = party({ member("Florist", 3, 1) })
	local me = GridBattle.Ally(state)
	BattleSkillEffects.GainFlos(me, "Morella")
	BattleSkillEffects.GainFlos(me, "Ribes")
	cast(state, "Daphne")
	check(math.abs(BattleStatus.Total(me.Status, "DamageTaken") + 0.3) < 1e-9, "Morella 받는 피해량 −30%")
	check(math.abs(BattleStatus.Total(me.Status, "BuffTaken") - 0.2) < 1e-9, "Ribes 받는 버프 효율 +20%")
	-- Iris: 메인 대상 출혈 × 10% (최대 100%)
	local s2 = party({ member("Florist", 3, 1) })
	BattleSkillEffects.GainFlos(GridBattle.Ally(s2), "Iris")
	local s3 = party({ member("Florist", 3, 1) })
	BattleStatus.AddBleed(foeOf(s2).Status, 5)
	BattleStatus.AddBleed(foeOf(s3).Status, 5)
	check(dealt(s2, "Daphne") > dealt(s3, "Daphne") * 1.3, "flos - Iris 출혈 5 → +50%")
	-- Lythrum: 세 번째 타격마다 추가타
	local s4 = party({ member("Florist", 3, 1) })
	local s5 = party({ member("Florist", 3, 1) })
	BattleSkillEffects.GainFlos(GridBattle.Ally(s5), "Lythrum")
	check(dealt(s5, "Daphne") > dealt(s4, "Daphne"), "flos - Lythrum 추가타")
	-- Maackia: 적중 시 방어막 4(턴당 20)
	local s6 = party({ member("Florist", 3, 1) })
	BattleSkillEffects.GainFlos(GridBattle.Ally(s6), "Maackia")
	cast(s6, "Daphne")
	check(GridBattle.Ally(s6).Status.Shield == 20, "Maackia 5타 = 20 상한: " .. GridBattle.Ally(s6).Status.Shield)
	cast(s6, "Daphne")
	check(GridBattle.Ally(s6).Status.Shield == 20, "턴당 최대 20")
end
-- Cocculus · Thymus 장판 (매 턴, 준비 단계에 깔림 · 라운드 끝에 사라짐)
do
	local state = party({ member("Florist", 3, 1) })
	local me = GridBattle.Ally(state)
	BattleSkillEffects.GainFlos(me, "Cocculus")
	BattleSkillEffects.GainFlos(me, "Thymus")
	GridBattle.EndTurn(state)
	local ids: { [string]: any } = {}
	for _, zone in state.Zones do
		ids[zone.Id] = zone
	end
	check(ids["flos - Cocculus"] and ids["flos - Cocculus"].Side == "Enemy" and ids["flos - Cocculus"].Dealt == -0.3 and ids["flos - Cocculus"].Taken == 0.1, "Cocculus 적 장판")
	check(ids["flos - Thymus"] and ids["flos - Thymus"].Side == "Ally" and ids["flos - Thymus"].Dealt == 0.3 and ids["flos - Thymus"].Taken == -0.1, "Thymus 아군 장판")
	check(ids["flos - Thymus"].W == 2 and ids["flos - Thymus"].H == 2, "2×2")
	GridBattle.EndTurn(state)
	check(#state.Zones == 2, "새 장판이 다시 깔린다(앞 것은 사라짐)")
	-- flos 를 잃으면 장판이 멈춘다
	BattleSkillEffects.ResetFlos(me)
	GridBattle.EndTurn(state)
	check(#state.Zones == 0, "flos 0 이면 장판 멈춤")
end
print("3 flos OK")

--=== 4. Floresco ===--
do
	local state = party({ member("Florist", 3, 1), member("Musician", 5, 1) })
	local me = GridBattle.Ally(state)
	local foe = foeOf(state)
	local function hasFloresco(): boolean
		for _, skill in GridBattle.SkillList(state) do
			if skill.Id == "Floresco" then
				return true
			end
		end
		return false
	end
	for index, kind in R.FLOS_KINDS do
		check(not hasFloresco(), "13종까지는 Floresco 가 없다: " .. index)
		BattleSkillEffects.GainFlos(me, kind)
	end
	check(BattleStatus.Stack(me.Status, R.FLOS) == 14 and hasFloresco(), "14종이면 Floresco 장착")
	check(not BattleSkillEffects.GainRandomFlos(me, noCrit), "14 면 무작위 flos 는 아무것도 안 함")
	-- 부족한 스테미나(60 − 10 = 50)만큼 체력
	BattleStatus.AddBleed(me.Status, 4)
	BattleStatus.AddBurn(me.Status, 3)
	BattleStatus.ApplyMark(foe.Status, R.POLLEN)
	me.Cooldowns = {}
	me.Stamina = 10
	me.Health = 4900 -- 회복 여유를 같게 맞춘다
	local before = me.Health
	local hp2 = state.Units.ally2.Health
	local ok, why = GridBattle.ResolveSkill(state, 1, "Success", noCrit, "Floresco")
	check(ok, "Floresco 시전: " .. tostring(why))
	-- 스테미나가 넉넉한 같은 전투와 견줘 체력이 정확히 50 더 깎였는지
	local rich = party({ member("Florist", 3, 1), member("Musician", 5, 1) })
	giveAllFlos(rich)
	local richMe = GridBattle.Ally(rich)
	richMe.Cooldowns = {}
	richMe.Stamina = 60
	richMe.Health = 4900
	BattleStatus.AddBleed(richMe.Status, 4)
	BattleStatus.AddBurn(richMe.Status, 3)
	BattleStatus.ApplyMark(foeOf(rich).Status, R.POLLEN)
	GridBattle.ResolveSkill(rich, 1, "Success", noCrit, "Floresco")
	check(richMe.Health - me.Health == 50, string.format("스테미나 부족분 50 만큼 체력: rich %d me %d max %d before %d", richMe.Health, me.Health, me.MaxHealth, before))
	check(BattleStatus.Stack(me.Status, R.FLOS) == 0 and me.Status.Stacks.Flos == 0, "flos 0 초기화(상태는 남음)")
	for _, kind in R.FLOS_KINDS do
		check(BattleStatus.Stack(me.Status, R.FlosId(kind)) == 0, "종 초기화 " .. kind)
	end
	for _, modifier in me.Status.Modifiers do
		check(string.sub(modifier.Source, 1, 7) ~= "flos - ", "flos 버프 꺼짐: " .. modifier.Source)
	end
	check(me.Status.Bleed == 0 and me.Status.Burn == 0, "자신의 디버프 제거")
	check(foe.Status.Bleed >= 7, "적 출혈 7")
	check(not BattleStatus.HasMark(foe.Status, R.POLLEN), "꽃가루 제거")
	check(BattleStatus.Stack(foe.Status, R.BIND) == 1, "묶임")
	local floTaken = 0
	for _, modifier in foe.Status.Modifiers do
		if modifier.Source == "Floresco" then
			floTaken = modifier.Value
		end
	end
	check(math.abs(floTaken - 0.3) < 1e-9, "받는 피해량 +30%")
	check(not hasFloresco(), "초기화 뒤 Floresco 는 다시 잠긴다")
	-- 회복·보호막 (피해 5% / 3%, 상한 40) — 시험 슬라임은 체력이 커서 상한 40
	check(state.Units.ally2.Status.Shield > 0, "아군 전체 보호막: " .. state.Units.ally2.Status.Shield)
	check(state.Units.ally2.Health >= hp2, "아군 전체 회복")
end
print("4 Floresco OK")

--=== 5. 만개 ===--
do
	local state = party({ member("Florist", 3, 1) })
	local me = GridBattle.Ally(state)
	check(BattleStatus.Stack(me.Status, R.FLOS) == 0, "만개 전에는 매 턴 flos 가 없다")
	GridBattle.EndTurn(state)
	check(BattleStatus.Stack(me.Status, R.FLOS) == 0, "만개 전: 그대로")
	me.Status.Stacks.Bloom = 1
	GridBattle.EndTurn(state)
	check(BattleStatus.Stack(me.Status, R.FLOS) == 1, "만개: 매 턴 flos 1")
	GridBattle.EndTurn(state)
	check(BattleStatus.Stack(me.Status, R.FLOS) == 2, "만개: 매 턴 flos 1(없는 종)")
	check(BattleStatus.Stack(me.Status, R.BLOOM) == 1, "턴이 지나도 만개는 남는다")
	-- 만개 + 화상 7 · 꽃가루 대상을 맞히면 flos 한 개 더
	local s2 = party({ member("Florist", 3, 1) })
	local m2 = GridBattle.Ally(s2)
	m2.Status.Stacks.Bloom = 1
	local foe = foeOf(s2)
	BattleStatus.ApplyMark(foe.Status, R.POLLEN)
	BattleStatus.AddBurn(foe.Status, 8)
	cast(s2, "Daphne")
	check(BattleStatus.Stack(m2.Status, R.FLOS) == 2, "Daphne 로 얻는 1 + 조건 추가 1: " .. BattleStatus.Stack(m2.Status, R.FLOS))
	-- Floresco 뒤 만개면 flos 1
	local s3 = party({ member("Florist", 3, 1) })
	local m3 = GridBattle.Ally(s3)
	giveAllFlos(s3)
	m3.Status.Stacks.Bloom = 1
	m3.Cooldowns = {}
	m3.Stamina = 999
	GridBattle.ResolveSkill(s3, 1, "Success", noCrit, "Floresco")
	check(BattleStatus.Stack(m3.Status, R.FLOS) == 1, "Floresco 뒤 만개: flos 1")
end
print("5 만개 OK")

--=== 6. 봉오리 ===--
local function budRun(damage: number, mirror: boolean, usedAll: boolean, cards: { string }?): any
	local state = party({ member("Florist", if mirror then 1 else 4, 1, cards) }, { { 1, 1 } })
	local me = GridBattle.Ally(state)
	cast(state, "Daphne") -- 꽃가루(거울 열 판정 대상)
	if usedAll then
		cast(state, "Iris")
		cast(state, "Lythrum")
	end
	if damage > 0 then
		CardEffects.Fire(me.Runtime, "Damaged", { Amount = damage })
	end
	GridBattle.EndTurn(state)
	return me
end
do
	check(BattleStatus.Stack(budRun(50, true, true).Status, R.BLOOM) == 1, "세 조건 모두 → 만개")
	check(BattleStatus.Stack(budRun(49, true, true).Status, R.BLOOM) == 0, "받은 피해 49 → 아직")
	check(BattleStatus.Stack(budRun(50, false, true).Status, R.BLOOM) == 0, "거울 열이 아니면(x=4 ↔ 적 x=1) 아직")
	check(BattleStatus.Stack(budRun(50, true, false).Status, R.BLOOM) == 0, "세 스킬을 다 안 썼으면 아직")
	check(BattleStatus.Stack(budRun(25, true, true, { "Florist_C_Daisy" }).Status, R.BLOOM) == 0, "데이지 Lv1 조건 40 — 25 는 아직")
	check(BattleStatus.Stack(budRun(40, true, true, { "Florist_C_Daisy" }).Status, R.BLOOM) == 1, "데이지 Lv1 조건 40")
	local zinnia = budRun(0, true, true, { "Florist_R_Zinnia" })
	check(BattleStatus.Stack(zinnia.Status, R.BLOOM) == 1, "백일홍: 받은 피해 조건 없음")
	-- 보호막이 받은 피해도 센다
	local state = party({ member("Florist", 1, 1) })
	local me = GridBattle.Ally(state)
	cast(state, "Daphne")
	cast(state, "Iris")
	cast(state, "Lythrum")
	CardEffects.Fire(me.Runtime, "Absorbed", { Amount = 60 })
	GridBattle.EndTurn(state)
	check(BattleStatus.Stack(me.Status, R.BLOOM) == 1, "보호막이 받은 피해도 누적")
end
print("6 봉오리 OK")

--=== 7. 피로 물든 화원 ===--
do
	local state = party({ member("Florist", 3, 1, { "Florist_E_BloodGarden" }), member("Musician", 5, 1) })
	local me = GridBattle.Ally(state)
	local other = state.Units.ally2
	giveAllFlos(state)
	GridBattle.DebugSetHealth(state, "ally2", 10)
	me.Health, me.MaxHealth = 30, 110
	BattleSkillEffects.LoseFlos(me, "Felicia") -- Felicia 가 출혈을 지워 버리지 않게
	local before = other.Health
	local base = BattleStatus.Stack(me.Status, R.FLOS)
	cast(state, "Daphne")
	check(me.Health >= 1, "체력 1 아래로 안 간다: " .. me.Health)
	check(me.Health <= 30, "화원이 체력을 내놓았다: " .. me.Health)
	-- 줄어든 체력 29 의 40% = 11.6 → 12
	check(other.Health - before == 12 or other.Health - before == 11, "파티원 회복(줄어든 체력의 40%): " .. (other.Health - before))
	check(me.Status.Bleed >= 1, "스킬마다 출혈 1: " .. me.Status.Bleed .. " hp " .. me.Health .. " other " .. (other.Health - before))
	check(base == 13, "flos 13")
	-- flos 0 이면 체력 소모가 없다
	local s2 = party({ member("Florist", 3, 1, { "Florist_E_BloodGarden" }), member("Musician", 5, 1) })
	local m2 = GridBattle.Ally(s2)
	m2.Health, m2.MaxHealth = 50, 110
	cast(s2, "Daphne")
	check(m2.Health >= 50, "flos 0 이면 소모 없음(가한 피해 3% 회복): " .. m2.Health)
	-- 호흡·가드는 안 센다
	local s3 = party({ member("Florist", 3, 1, { "Florist_E_BloodGarden" }), member("Musician", 5, 1) })
	giveAllFlos(s3)
	local m3 = GridBattle.Ally(s3)
	local hp = m3.Health
	m3.Cooldowns = {}
	GridBattle.ResolveSkill(s3, 1, "Success", noCrit, "Guard")
	check(m3.Health == hp and m3.Status.Bleed == 0, "가드는 화원이 세지 않는다")
	-- 양귀비: Lythrum 은 2배 소모, 나눠 주지 않는다
	local s4 = party({ member("Florist", 3, 1, { "Florist_E_BloodGarden", "Florist_C_Poppy" }), member("Musician", 5, 1) })
	local m4 = GridBattle.Ally(s4)
	m4.Health, m4.MaxHealth = 100, 110
	m4.Status.Stacks.Flos = 4
	GridBattle.DebugSetHealth(s4, "ally2", 10)
	local hp4 = s4.Units.ally2.Health
	cast(s4, "Lythrum")
	check(s4.Units.ally2.Health == hp4, "양귀비: 나눠 주지 않는다")
	check(m4.Health <= 100 - 40 + 20, "양귀비: 소모 2배 (flos 5 × 5 × 2)")
end
print("7 화원 OK")

--=== 8. 낙화 · 가시 화원 · 독초 ===--
do
	local state = party({ member("Florist", 3, 1) })
	local foe = foeOf(state)
	BattleStatus.AddBurn(foe.Status, 1)
	GridBattle.EndTurn(state)
	check(foe.Status.Burn == 0 and BattleStatus.HasMark(foe.Status, R.POLLEN), "화상이 풀리면 꽃가루")
	-- 독초: 합 20 이상이면 독 2, 받는 피해량 증가
	local s2 = party({ member("Florist", 3, 1) })
	local f2 = foeOf(s2)
	BattleStatus.AddBurn(f2.Status, 12)
	BattleStatus.AddBleed(f2.Status, 10)
	cast(s2, "Daphne")
	check(f2.Status.Poison >= 2, "독초: 합 20 이상이면 독")
	local taken = 0
	for _, modifier in f2.Status.Modifiers do
		if modifier.Source == "독초" then
			taken = modifier.Value
		end
	end
	check(taken > 0 and taken <= 0.3, "독초: 받는 피해량 증가(최대 30%): " .. taken)
	-- 낙화: 합 30 이상이면 모든 타격에 추가타
	local big = member("Florist", 3, 1)
	big.Power = 3000 -- 한 타의 2%가 1 이상이 되게
	local s3 = party({ big })
	local s4 = party({ big })
	BattleStatus.AddBurn(foeOf(s3).Status, 20)
	BattleStatus.AddBleed(foeOf(s3).Status, 15)
	BattleStatus.AddBurn(foeOf(s4).Status, 5)
	BattleStatus.AddBleed(foeOf(s4).Status, 3)
	local hi, lo = dealt(s3, "Daphne"), dealt(s4, "Daphne")
	check(hi > lo, string.format("낙화 추가타: %d > %d", hi, lo))
	-- 가시 화원: flos 7 이상이면 치명 확률 증가(훅 정보)
	local s5 = party({ member("Florist", 3, 1) })
	for index = 1, 7 do
		BattleSkillEffects.GainFlos(GridBattle.Ally(s5), R.FLOS_KINDS[index])
	end
	local info = { Skill = BattleSkills.ById("Daphne"), Bonus = 0, Crit = 0, CritDamage = 0, Targets = {}, Free = false }
	CardEffects.Fire(GridBattle.Ally(s5).Runtime, "BeforeSkill", info)
	check(math.abs(info.Crit - 0.15) < 1e-9 and math.abs(info.CritDamage - 0.15) < 1e-9, "flos 7: 치명 확률·피해 +15%")
	-- 꽃가루가 이미 있는 대상에게 또 걸면 그로기 +20%
	local s6 = party({ member("Florist", 3, 1) })
	cast(s6, "Daphne")
	local first = foeOf(s6).Groggy.Value
	cast(s6, "Daphne")
	local second = foeOf(s6).Groggy.Value - first
	check(second - first >= 19, string.format("꽃가루 재부여 → 그로기 +20 더: 첫 %d 둘째 %d", first, second))
end
print("8 패시브 OK")

--=== 9. 카드 ===--
do
	local count = { Essential = 0, Rare = 0, Common = 0 }
	for grade in count do
		for _, card in AbilityCardDefinitions.GetPool("Florist", grade :: any) do
			count[grade] += 1
			check(CardEffects.IsWired(card.Id), "배선: " .. card.Id)
		end
	end
	check(count.Essential == 1 and count.Rare == 10 and count.Common == 20, "필수 1 · 희귀 10 · 일반 20")
	-- 물망초: 전투 시작 보호막
	local state = party({ member("Florist", 3, 1, { "Florist_C_ForgetMeNot" }), member("Musician", 5, 1) })
	check(GridBattle.Ally(state).Status.Shield == 8 and state.Units.ally2.Status.Shield == 8, "물망초 아군 전체 보호막 8")
	-- 수국: 꽃가루 지속 4턴
	local s2 = party({ member("Florist", 3, 1, { "Florist_C_Hydrangea" }) })
	cast(s2, "Daphne")
	local turns = 0
	for _, modifier in foeOf(s2).Status.Modifiers do
		if modifier.Source == "꽃가루" then
			turns = modifier.Turns
		end
	end
	check(turns == 4, "수국 Lv1: 4턴: " .. turns)
	-- 에델바이스: 치명 피해를 체력 1로 버티고 flos 한 종을 잃는다
	local s3 = party({ member("Florist", 3, 1, { "Florist_R_Edelweiss" }) })
	local m3 = GridBattle.Ally(s3)
	BattleSkillEffects.GainFlos(m3, "Ficus")
	BattleSkillEffects.GainFlos(m3, "Ribes")
	local save = { Cancel = false, Health = 1 }
	CardEffects.Fire(m3.Runtime, "AllyLethal", save, m3)
	check(save.Cancel and BattleStatus.Stack(m3.Status, R.FLOS) == 1 and not BattleSkillEffects.HasFlos(m3.Status, "Ribes"), "에델바이스: 가장 최근 flos(Ribes)를 잃는다")
	-- 로벨리아: Floresco 뒤 2턴 행동 불가
	local s4 = party({ member("Florist", 3, 1, { "Florist_R_Lobelia" }) })
	local m4 = GridBattle.Ally(s4)
	giveAllFlos(s4)
	cast(s4, "Floresco")
	local ok = GridBattle.ResolveSkill(s4, 1, "Success", noCrit, "Daphne")
	check(not ok, "로벨리아: 바로 행동 불가")
	GridBattle.EndTurn(s4)
	check(not (GridBattle.ResolveSkill(s4, 1, "Success", noCrit, "Daphne")), "다음 턴 행동 불가")
	GridBattle.EndTurn(s4)
	check(not (GridBattle.ResolveSkill(s4, 1, "Success", noCrit, "Daphne")), "그다음 턴도 행동 불가")
	GridBattle.EndTurn(s4)
	check((GridBattle.ResolveSkill(s4, 1, "Success", noCrit, "Daphne")), "셋째 턴부터 행동 가능")
	check(m4.NoActTurns == 0, "남은 턴 0")
end
print("9 카드 OK")

print("florist_test 통과")
