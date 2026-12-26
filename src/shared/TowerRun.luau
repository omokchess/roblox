--!strict
--[[
	TowerRun — 탑 등반 하나의 생명주기(순수 로직). 2026-12-18 로그라이크판, 사양: 회사/탑_로그라이크_사양.md.

	  Start(파티)  → Phase "Map"     다음 방을 고른다           Enter(줄)
	                 "Battle"        Encounter · Members 로 싸움을 열고  Won / Lost
	                 "Reward"        Offers 를 하나씩           Pick / Reroll / Skip
	                 "Room"          쉼터·상점·사건             Choose
	  50층 보스를 잡으면 전리품(Offers 의 Loot)을 고르고 끝난다. 지거나 포기하면 아무것도 없이 끝난다.

	저장된 상태(PlayerProfile.TowerRun)만 고친다. 같은 상태에서 같은 선택은 늘 같은 결과다(씨앗 + Draws).
	탑 안의 카드는 여기 Units 에만 있고 등반이 끝나면 사라진다 — 탑 밖에서는 쓸 길이 없다.
]]

local AbilityCardDefinitions = require(script.Parent.AbilityCardDefinitions)
local CharacterDefinitions = require(script.Parent.CharacterDefinitions)
local Gear = require(script.Parent.Gear)
local ItemCatalog = require(script.Parent.ItemCatalog)
local PartyBalance = require(script.Parent.PartyBalance)
local PartyDefinitions = require(script.Parent.PartyDefinitions)
local PlayerProfile = require(script.Parent.PlayerProfile)
local RelicDefinitions = require(script.Parent.RelicDefinitions)
local TowerDefinitions = require(script.Parent.TowerDefinitions)
local TowerEvents = require(script.Parent.TowerEvents)
local TowerMap = require(script.Parent.TowerMap)
local TowerRewardDefinitions = require(script.Parent.TowerRewardDefinitions)
local TrialDefinitions = require(script.Parent.TrialDefinitions)

type Profile = PlayerProfile.Profile
type Run = PlayerProfile.TowerRun
type Unit = PlayerProfile.TowerUnit
type Offer = PlayerProfile.TowerOffer

local R = TowerRewardDefinitions
local TowerRun = {}

local NOT_NOW = "지금은 할 수 없습니다."

--=== 안쪽 ===--

-- 이 등반의 다음 난수
local function dice(run: Run): Random
	run.Draws += 1
	return Random.new(run.Seed * 31 + run.Draws * 7919)
end

-- 층·줄에만 매인 난수(나갔다 와도 같은 편성)
local function roomDice(run: Run): number
	return Random.new(run.Seed * 17 + run.Floor * 6151 + run.Lane * 389):NextNumber()
end

local maps: { [number]: TowerMap.Map } = {}
function TowerRun.Map(run: Run): TowerMap.Map
	local map = maps[run.Seed]
	if not map then
		-- 지도는 씨앗으로 늘 다시 만들 수 있으니 하나만 들고 있어도 된다
		maps = {}
		map = TowerMap.Generate(run.Seed)
		maps[run.Seed] = map
	end
	return map
end

function TowerRun.HasRelic(run: Run, id: string): boolean
	return table.find(run.Relics, id) ~= nil
end

local function relicValue(run: Run, id: string, slot: number?): number
	return if TowerRun.HasRelic(run, id) then (RelicDefinitions.Get(id) :: any).Values[slot or 1] else 0
end

local function trialValue(run: Run, key: string): number
	return TrialDefinitions.Sum(run.Trials, key)
end

-- 전리품 운(정예 + 시련 별)과 상자 수. extra = 별이 이만큼 더 있다면(시련 고르는 화면)
function TowerRun.LootLuck(run: Run, extra: number?): (number, number)
	local stars = TrialDefinitions.Stars(run.Trials) + (extra or 0)
	return run.Elites + stars * R.STAR_LUCK, R.Chests(stars)
end

local function unitOf(run: Run, classId: string?): Unit?
	for _, unit in run.Units do
		if unit.ClassId == classId then
			return unit
		end
	end
	return nil
end

local function cardIn(unit: Unit, cardId: string?): PlayerProfile.CardProgress?
	for _, entry in unit.Cards do
		if entry.CardId == cardId then
			return entry
		end
	end
	return nil
end

-- 카드를 얻는 유닛(주인공은 카드가 없다)
local function learners(run: Run): { Unit }
	local out = {}
	for _, unit in run.Units do
		if #AbilityCardDefinitions.GetPool(unit.ClassId, "Common") > 0 then
			table.insert(out, unit)
		end
	end
	return out
end

local function maxLevel(cardId: string): number
	local card = AbilityCardDefinitions.Get(cardId)
	return if card then AbilityCardDefinitions.MaxLevelFor(card) else 0
end

-- 카드 하나를 levels 만큼 올린다(없으면 새로)
local function learn(unit: Unit, cardId: string, levels: number)
	local entry = cardIn(unit, cardId)
	if not entry then
		entry = { CardId = cardId, Level = 0 }
		table.insert(unit.Cards, entry :: any)
	end
	(entry :: any).Level = math.min(maxLevel(cardId), (entry :: any).Level + levels)
end

local function shiftHp(run: Run, amount: number)
	for _, unit in run.Units do
		unit.Hp = math.clamp(unit.Hp + amount, 0.01, 1)
	end
end

--=== 고를 거리 ===--

local function cardPicks(run: Run, grade: string): { any }
	local random = dice(run)
	local units = learners(run)
	local targets = table.clone(units)
	-- 네 번째 의자: 아무나 한 장 더(전투·정예 보상)
	if grade ~= "Essential" and TowerRun.HasRelic(run, "FourthChair") and #units > 0 then
		table.insert(targets, units[random:NextInteger(1, #units)])
	end
	local rare = R.RARE_CHANCE + R.RARE_CHANCE_PER_ACT * (TowerDefinitions.Act(run.Floor) - 1)
	local picks, seen = {}, {}
	for _, unit in targets do
		local want = if grade == "Mixed" then (if random:NextNumber() < rare then "Rare" else "Common") else grade
		-- 그 등급이 바닥났으면 다른 등급으로
		for _, try in { want, "Rare", "Common" } do
			local found = false
			for _, card in AbilityCardDefinitions.Draw(unit.ClassId, try :: any, 2, random:NextInteger(1, 1e9), unit.Cards) do
				if not found and not seen[card.Id] then
					found, seen[card.Id] = true, true
					table.insert(picks, { ClassId = unit.ClassId, CardId = card.Id })
				end
			end
			if found then
				break
			end
		end
	end
	return picks
end

function TowerRun.RelicPicks(run: Run, tier: number, count: number): { any }
	local random = dice(run)
	local pool = {}
	for _, relic in RelicDefinitions.All() do
		if relic.Tier == tier and not TowerRun.HasRelic(run, relic.Id) and RelicDefinitions.Weight(relic, run.Odds) > 0 then
			table.insert(pool, relic)
		end
	end
	local picks: { any } = {}
	-- tag 가 있으면 그 태그 안에서만
	local function draw(tag: string?)
		local total = 0
		for _, relic in pool do
			total += if not tag or table.find(relic.Tags, tag) then RelicDefinitions.Weight(relic, run.Odds) else 0
		end
		local roll = random:NextNumber() * total
		for index, relic in pool do
			if not tag or table.find(relic.Tags, tag) then
				roll -= RelicDefinitions.Weight(relic, run.Odds)
				if roll < 0 then
					table.insert(picks, { Id = relic.Id })
					table.remove(pool, index)
					return
				end
			end
		end
	end
	-- 확정 태그부터(먼저 뽑힌 유물이 이미 그 태그면 넘어간다). 칸이 모자랄 수 있어 순서는 섞는다
	local sure = {}
	for _, tag in RelicDefinitions.TAGS do
		if run.Odds and run.Odds[tag] == "Sure" then
			table.insert(sure, random:NextInteger(1, #sure + 1), tag)
		end
	end
	for _, tag in sure do
		local have = #picks >= count
		for _, pick in picks do
			have = have or table.find((RelicDefinitions.Get(pick.Id) :: any).Tags, tag) ~= nil
		end
		if not have then
			draw(tag)
		end
	end
	while #picks < count and #pool > 0 do
		draw()
	end
	return picks
end

local function offer(run: Run, kind: string, gradeOrTier: any)
	local made: any
	if kind == "Card" then
		made = { Kind = "Card", Grade = gradeOrTier, Picks = cardPicks(run, gradeOrTier) }
	else
		made = { Kind = "Relic", Tier = gradeOrTier, Picks = TowerRun.RelicPicks(run, gradeOrTier, 3) }
	end
	-- 고를 것이 바닥났으면 프론으로
	if #made.Picks == 0 then
		run.Coin += 40
	else
		table.insert(run.Offers, made)
	end
end

local function offerLoot(run: Run)
	local luck, chests = TowerRun.LootLuck(run)
	for chest = 1, chests do
		local random = dice(run)
		local picks, seen = {}, {}
		while #picks < R.CHEST_SIZE do
			local items = ItemCatalog.OfRarity(R.LootRarity(random:NextNumber(), luck + chest - 1))
			local id = items[random:NextInteger(1, #items)].Id
			if not seen[id] then
				seen[id] = true
				table.insert(picks, { Id = id })
			end
		end
		table.insert(run.Offers, { Kind = "Loot", Picks = picks } :: any)
	end
end

-- 테마 보스를 잡으면 맨 나중에: 시련 셋 중 하나(안 골라도 된다). 이미 든 것은 빼고, 다음이 마지막 층이면 거기서도 듣는 것만
local function offerTrial(run: Run)
	local random, pool, picks = dice(run), {}, {}
	for _, trial in TrialDefinitions.All() do
		if not table.find(run.Trials or {}, trial.Id) and (trial.Final or run.Floor < TowerMap.FLOORS - 1) then
			table.insert(pool, trial.Id)
		end
	end
	while #picks < 3 and #pool > 0 do
		table.insert(picks, { Id = table.remove(pool, random:NextInteger(1, #pool)) })
	end
	if #picks > 0 then
		table.insert(run.Offers, { Kind = "Trial", Picks = picks } :: any)
	end
end

-- 테마 보스를 잡으면(2026-12-20 사용자): 파티 밖에서 쉬던 유닛 하나와 교대할 수 있다. 얻은 직업이 모두 나온다 — 다음 테마의 상성을 보고 고르라고
local function offerSwap(profile: Profile, run: Run)
	local picks = {}
	local classes = CharacterDefinitions.All()
	table.insert(classes, CharacterDefinitions.Get(PartyDefinitions.PROTAGONIST_ID))
	for _, class in classes do
		if not unitOf(run, class.Id) and PartyBalance.ROLES[class.Id] and (run.AllClasses or CharacterDefinitions.IsUnlocked(class.Id, profile)) then
			table.insert(picks, { ClassId = class.Id })
		end
	end
	if #picks > 0 then
		table.insert(run.Offers, { Kind = "Swap", Picks = picks } :: any)
	end
end

--[[
	카드 고르기(Trade, 2026-12-20 사용자 T19): 교대로 들어온 유닛이 나간 유닛의 카드 몫만큼 새 직업 카드를 고른다.
	Slots = 몫 하나에 { Grade, Level }(필수 → 희귀 → 일반, 높은 레벨부터). 맨 앞 몫의 등급에서 아직 못 든 카드가 Picks 다.
	그 등급이 바닥났으면(필수 넷 · 함께 못 드는 카드) 희귀 → 일반에서 고른다. 몫이 다 떨어지면 끝난다.
]]
local function fillTrade(run: Run, made: any): boolean
	local unit = unitOf(run, made.ClassId)
	local slot = made.Slots[1]
	if not unit or not slot then
		return false
	end
	for _, grade in { slot.Grade, "Rare", "Common" } do
		local open = {}
		for _, card in AbilityCardDefinitions.Draw(unit.ClassId, grade, 99, 1, unit.Cards) do
			open[card.Id] = not cardIn(unit, card.Id)
		end
		local picks = {}
		for _, card in AbilityCardDefinitions.GetPool(unit.ClassId, grade) do
			if open[card.Id] then
				table.insert(picks, { ClassId = unit.ClassId, CardId = card.Id })
			end
		end
		if #picks > 0 then
			made.Grade, made.Picks = grade, picks
			return true
		end
	end
	return false
end

-- leaving 이 나가고 classId 가 그 자리에 성한 몸으로 선다. 나간 유닛의 카드 몫(등급·레벨)은 카드 고르기로 받는다
local function swapUnit(run: Run, leaving: Unit, classId: string): (boolean, string?)
	local old = table.clone(leaving)
	leaving.ClassId, leaving.Hp, leaving.Cards = classId, 1, {}
	local ok, why = PartyDefinitions.Validate(run.Units)
	if not ok then
		leaving.ClassId, leaving.Hp, leaving.Cards = old.ClassId, old.Hp, old.Cards
		return false, why
	end
	local order = { Essential = 1, Rare = 2, Common = 3 }
	local slots = {}
	for _, entry in old.Cards do
		table.insert(slots, { Grade = (AbilityCardDefinitions.Get(entry.CardId) :: any).Grade, Level = entry.Level })
	end
	table.sort(slots, function(a, b)
		return if a.Grade ~= b.Grade then (order[a.Grade] or 9) < (order[b.Grade] or 9) else a.Level > b.Level
	end)
	local trade = { Kind = "Trade", ClassId = classId, Slots = slots, Picks = {} }
	if fillTrade(run, trade) then
		table.insert(run.Offers, 2, trade :: any) -- 교대(맨 앞) 바로 다음
	end
	-- 이미 뽑아 둔 카드 보상에 나간 유닛 것이 있으니 다시 뽑는다
	for _, made in run.Offers do
		if made.Kind == "Card" then
			made.Picks = cardPicks(run, made.Grade :: string)
		end
	end
	return true, nil
end

-- 남은 할 일에 맞춰 단계를 정한다. 전리품까지 다 골랐으면 등반이 끝난다
local function settle(profile: Profile, run: Run)
	if run.Fight then
		run.Phase = "Battle"
	elseif #run.Offers > 0 then
		run.Phase = "Reward"
	elseif run.Floor >= TowerMap.FLOORS then
		profile.TowerRun = nil
	else
		run.Phase = "Map"
	end
end

local function leaveRoom(profile: Profile, run: Run)
	run.EventId, run.Stock = nil, nil
	settle(profile, run)
end

--=== 시작과 끝 ===--

-- allClasses: 아직 못 얻은 직업도 데려간다(디버그 권한) · odds: 유물 확률(RelicDefinitions.ODDS)
function TowerRun.Start(profile: Profile, units: { any }, seed: number, allClasses: boolean?, odds: any): (boolean, string?)
	if profile.TowerRun then
		return false, "이미 등반중입니다."
	end
	local ok, reason = PartyDefinitions.Validate(units)
	if not ok then
		return false, reason
	end
	local cost = RelicDefinitions.OddsCost(odds or {})
	if not cost or cost > RelicDefinitions.POINTS then
		return false, "유물 확률을 다시 골라주세요."
	end
	local party: { Unit } = {}
	for _, unit in units do
		if not allClasses and not CharacterDefinitions.IsUnlocked(unit.ClassId, profile) then
			return false, string.format("아직 획득하지 못한 유닛입니다 (%s).", CharacterDefinitions.Get(unit.ClassId).Name)
		end
		table.insert(party, { ClassId = unit.ClassId, X = unit.X, Y = unit.Y, Hp = 1, Cards = {} })
	end
	profile.TowerRun = {
		Active = true,
		Seed = math.floor(seed) % 1000000 + 1,
		Floor = 0,
		Lane = 0,
		Phase = "Map",
		Coin = 0,
		RerollCount = 0,
		Draws = 0,
		Elites = 0,
		Units = party,
		Relics = {},
		Odds = if odds and next(odds) then table.clone(odds) else nil,
		Seen = {},
		Offers = {},
		AllClasses = allClasses or nil,
	}
	return true, nil
end

-- 졌거나 포기했다. 가지고 나가는 것은 없다
function TowerRun.Lost(profile: Profile): (boolean, string?)
	if not profile.TowerRun then
		return false, "등반중이 아닙니다."
	end
	profile.TowerRun = nil
	return true, nil
end

--[[
	저장본을 지금 정의와 맞춘다(들어올 때 한 번). 없어진 카드·유물은 빼고, 파티가 깨졌으면 등반을 닫는다.
	싸우다 나갔으면 Phase 가 "Battle" 로 남아 있다 — 그 싸움을 처음부터 다시 한다.
]]
function TowerRun.Repair(profile: Profile)
	local run = profile.TowerRun
	if not run then
		return
	end
	for _, unit in run.Units do
		for index = #unit.Cards, 1, -1 do
			if maxLevel(unit.Cards[index].CardId) == 0 then
				table.remove(unit.Cards, index)
			end
		end
	end
	for index = #run.Relics, 1, -1 do
		if not RelicDefinitions.Get(run.Relics[index]) then
			table.remove(run.Relics, index)
		end
	end
	local trials = run.Trials or {}
	for index = #trials, 1, -1 do
		if not TrialDefinitions.Get(trials[index]) then
			table.remove(trials, index)
		end
	end
	local broken = not PartyDefinitions.Validate(run.Units)
	for _, made in run.Offers do
		for _, pick in made.Picks do
			broken = broken
				or (pick.CardId ~= nil and maxLevel(pick.CardId) == 0)
				or (made.Kind == "Relic" and not RelicDefinitions.Get(pick.Id :: string))
				or (made.Kind == "Trial" and not TrialDefinitions.Get(pick.Id :: string))
				or (made.Kind == "Loot" and not ItemCatalog.Get(pick.Id :: string))
		end
	end
	if broken then
		profile.TowerRun = nil
	end
end

--=== 지도 ===--

function TowerRun.NextRooms(run: Run): { TowerMap.Room }
	return if run.Phase == "Map" then TowerMap.Next(TowerRun.Map(run), run.Floor, run.Lane) else {}
end

local function makeStock(run: Run): { any }
	local random = dice(run)
	local stock = {}
	local units = learners(run)
	for index, grade in { "Common", "Common", "Rare" } do
		local unit = units[(index + run.Floor) % math.max(1, #units) + 1]
		local card = unit and AbilityCardDefinitions.Draw(unit.ClassId, grade :: any, 1, random:NextInteger(1, 1e9), unit.Cards)[1]
		if card then
			table.insert(stock, { Kind = "Card", ClassId = unit.ClassId, CardId = card.Id, Price = R.PRICE[grade], Sold = false })
		end
	end
	for _, pick in TowerRun.RelicPicks(run, 1, 2) do
		table.insert(stock, { Kind = "Relic", Id = pick.Id, Price = R.PRICE.Relic, Sold = false })
	end
	table.insert(stock, { Kind = "Heal", Price = R.PRICE.Heal, Sold = false })
	return stock
end

function TowerRun.Enter(profile: Profile, lane: number): (boolean, string?)
	local run = profile.TowerRun
	if not run or run.Phase ~= "Map" then
		return false, NOT_NOW
	end
	local room: TowerMap.Room? = nil
	for _, candidate in TowerRun.NextRooms(run) do
		if candidate.Lane == lane then
			room = candidate
		end
	end
	if not room then
		return false, "갈 수 없는 방입니다."
	end
	run.Floor += 1
	run.Lane = lane
	run.RerollCount = 0
	run.Note = nil
	shiftHp(run, -trialValue(run, "Climb")) -- 긴 계단
	profile.Account.HighestFloor = math.max(profile.Account.HighestFloor, run.Floor)
	if room.Kind == "Treasure" then
		offer(run, "Card", "Essential")
		settle(profile, run)
	elseif room.Kind == "Rest" or room.Kind == "Shop" or room.Kind == "Event" then
		run.Phase = "Room"
		if room.Kind == "Shop" then
			run.Stock = makeStock(run)
		elseif room.Kind == "Event" then
			local pool = {}
			for _, event in TowerEvents.All() do
				if not table.find(run.Seen, event.Id) then
					table.insert(pool, event.Id)
				end
			end
			if #pool == 0 then
				run.Seen = {}
				pool = { TowerEvents.All()[1].Id }
			end
			run.EventId = pool[dice(run):NextInteger(1, #pool)]
			table.insert(run.Seen, run.EventId :: string)
		end
	else
		run.Fight = room.Kind
		run.Phase = "Battle"
	end
	return true, nil
end

-- 얻는 프론에 곱하는 값(얇은 지갑)
function TowerRun.CoinScale(run: Run): number
	return 1 - trialValue(run, "Coin")
end

--=== 싸움 ===--

function TowerRun.Encounter(run: Run): TowerDefinitions.Encounter?
	local fight = run.Fight
	if not fight then
		return nil
	end
	local made = TowerDefinitions.Encounter(run.Floor, fight, roomDice(run))
	local boss = fight == "Boss"
	made.HealthScale *= 1 + trialValue(run, "Health") + (if boss then trialValue(run, "BossHealth") elseif fight == "Elite" then trialValue(run, "EliteHealth") else 0)
	made.PowerScale *= 1 + trialValue(run, "Power") + (if boss then trialValue(run, "BossPower") elseif fight == "Elite" then trialValue(run, "ElitePower") else 0)
	if not boss then
		local base = #made.Enemies
		for i = 1, trialValue(run, "Extra") do
			table.insert(made.Enemies, made.Enemies[(i - 1) % base + 1])
		end
	end
	made.Shield, made.Anger = trialValue(run, "Shield"), trialValue(run, "Anger")
	return made
end

-- 다음 층 방에 들어가면 만날 적(갈 길을 고를 때 미리 본다). 싸우는 방이 아니면 nil
function TowerRun.Peek(run: Run, room: TowerMap.Room): TowerDefinitions.Encounter?
	if not table.find({ "Battle", "Elite", "Boss" }, room.Kind) then
		return nil
	end
	return TowerRun.Encounter({ Seed = run.Seed, Floor = run.Floor + 1, Lane = room.Lane, Fight = room.Kind, Trials = run.Trials } :: any)
end

-- 전투 엔진에 넘길 파티(GridBattle.PartyMember). 탑 안이라 장비는 안 넣는다. 유물은 카드처럼 모두에게 끼운다
function TowerRun.Members(run: Run): { any }
	local members = {}
	for _, unit in run.Units do
		local sheet = Gear.Sheet(unit.ClassId)
		local cards = {}
		for _, entry in unit.Cards do
			table.insert(cards, { CardId = entry.CardId, Level = entry.Level })
		end
		for _, id in run.Relics do
			if (RelicDefinitions.Get(id) :: any).Battle then
				table.insert(cards, { CardId = "Relic_" .. id, Level = 1 })
			end
		end
		table.insert(members, {
			ClassId = unit.ClassId,
			X = unit.X,
			Y = unit.Y,
			Cards = cards,
			Name = CharacterDefinitions.Get(unit.ClassId).Name,
			Health = sheet.Health,
			StartHealth = math.max(1, math.floor(sheet.Health * unit.Hp + 0.5)),
			Power = sheet.Power,
			Stats = sheet.Stats,
			Faith = sheet.Faith,
		})
	end
	return members
end

-- 이겼다. health = 직업 Id → 남은 체력 비율(0 이하 = 쓰러짐)
function TowerRun.Won(profile: Profile, health: { [string]: number }): (boolean, string?)
	local run = profile.TowerRun
	local fight = run and run.Fight
	if not run or not fight then
		return false, NOT_NOW
	end
	run.Fight = nil
	local shallow = trialValue(run, "Sleep") > 0 -- 얕은 잠
	local revive = if shallow then 0.1 else R.REVIVE
	for _, unit in run.Units do
		local left = health[unit.ClassId] or 0
		unit.Hp = if left > 0 then math.clamp(left, 0.01, 1) else revive
		if fight == "Boss" and not shallow then
			unit.Hp = math.max(unit.Hp, R.BOSS_FLOOR_HP)
		end
	end
	if TowerRun.HasRelic(run, "Bandage") then
		shiftHp(run, relicValue(run, "Bandage") / 100)
	end
	local coin = if TowerRun.HasRelic(run, "BrokenCrown") then 0 else math.floor((R.COIN[fight] + relicValue(run, "ThickPurse")) * TowerRun.CoinScale(run))
	run.Coin += coin
	run.Note = if coin > 0 then string.format("프론 +%d", coin) else nil
	if run.Floor >= TowerMap.FLOORS then
		offerLoot(run)
	elseif fight == "Boss" then
		offerSwap(profile, run)
		offer(run, "Card", "Rare")
		offer(run, "Relic", 2)
		offerTrial(run)
	elseif fight == "Elite" then
		run.Elites += 1
		offer(run, "Card", "Rare")
		offer(run, "Relic", 1)
	else
		offer(run, "Card", "Mixed")
	end
	settle(profile, run)
	return true, nil
end

--=== 보상 ===--

function TowerRun.RerollPrice(run: Run): number
	local free = if TowerRun.HasRelic(run, "CloudyMirror") then 1 else 0
	return if run.RerollCount < free then 0 else R.RerollCost(run.RerollCount - free)
end

-- out = 교대(Swap)에서 나갈 유닛의 직업 Id
function TowerRun.Pick(profile: Profile, index: number, out: any?): (boolean, string?)
	local run = profile.TowerRun
	local now = run and run.Phase == "Reward" and run.Offers[1]
	local pick = now and now.Picks[index]
	if not run or not now or not pick then
		return false, NOT_NOW
	end
	if now.Kind == "Swap" then
		local leaving = unitOf(run, out)
		if not leaving then
			return false, "제거할 유닛을 고르세요."
		end
		local name = CharacterDefinitions.Get(leaving.ClassId).Name
		local ok, why = swapUnit(run, leaving, pick.ClassId :: string)
		if not ok then
			return false, why
		end
		table.remove(run.Offers, 1)
		settle(profile, run)
		run.Note = string.format("%s 대신 %s", name, CharacterDefinitions.Get(pick.ClassId :: string).Name)
		return true, nil
	elseif now.Kind == "Trade" then
		learn(unitOf(run, pick.ClassId) :: Unit, pick.CardId :: string, (now :: any).Slots[1].Level)
		table.remove((now :: any).Slots, 1)
		run.Note = nil
		if not fillTrade(run, now) then
			table.remove(run.Offers, 1)
		end
		settle(profile, run)
		return true, nil
	elseif now.Kind == "Card" then
		learn(unitOf(run, pick.ClassId) :: Unit, pick.CardId :: string, if TowerRun.HasRelic(run, "BrokenCrown") then 2 else 1)
	elseif now.Kind == "Relic" then
		table.insert(run.Relics, pick.Id :: string)
	elseif now.Kind == "Trial" then
		run.Trials = run.Trials or {}
		table.insert(run.Trials :: { string }, pick.Id :: string)
	else
		Gear.Add(PlayerProfile.ActiveSlot(profile).Items, pick.Id :: string)
		run.Loot = run.Loot or {}
		table.insert(run.Loot :: { string }, pick.Id :: string)
	end
	run.Note = nil
	table.remove(run.Offers, 1)
	settle(profile, run)
	return true, nil
end

function TowerRun.Skip(profile: Profile): (boolean, string?)
	local run = profile.TowerRun
	if not run or run.Phase ~= "Reward" or run.Offers[1].Kind == "Loot" then
		return false, NOT_NOW
	end
	if run.Offers[1].Kind == "Trade" then
		return false, "제거한 유닛이 보유한 카드 수와 일치해야 합니다."
	end
	table.remove(run.Offers, 1)
	settle(profile, run)
	return true, nil
end

function TowerRun.Reroll(profile: Profile): (boolean, string?)
	local run = profile.TowerRun
	local now = run and run.Phase == "Reward" and run.Offers[1]
	if not run or not now or now.Kind == "Loot" or now.Kind == "Swap" or now.Kind == "Trade" or now.Kind == "Trial" then
		return false, NOT_NOW
	elseif trialValue(run, "NoReroll") > 0 then
		return false, "눈먼 거울 유물로 인해 리롤할 수 없습니다."
	end
	local price = TowerRun.RerollPrice(run)
	if run.Coin < price then
		return false, string.format("프론이 부족합니다. (%d 필요.)", price)
	end
	local picks = if now.Kind == "Card" then cardPicks(run, now.Grade :: string) else TowerRun.RelicPicks(run, now.Tier :: number, 3)
	run.Coin -= price
	run.RerollCount += 1
	now.Picks = picks
	return true, nil
end

--=== 방 ===--

-- 쉼터 · 상점에서 실제로 차는 체력 비율
function TowerRun.RestHeal(run: Run): number
	return (R.REST_HEAL + relicValue(run, "WarmBlanket") / 100) * (1 - trialValue(run, "Heal"))
end

function TowerRun.ShopHeal(run: Run): number
	return R.SHOP_HEAL * (1 - trialValue(run, "Heal"))
end

-- 상점 물건의 지금 값(행상의 명함)
function TowerRun.Price(run: Run, entry: any): number
	return math.floor(entry.Price * (1 - relicValue(run, "PeddlerCard") / 100) + 0.5)
end

function TowerRun.CanChoose(run: Run, option: TowerEvents.Option): boolean
	local need = option.Need or {}
	local cards = 0
	for _, unit in run.Units do
		cards += #unit.Cards
	end
	return run.Coin >= (need.Coin or 0) and cards >= (need.Card or 0) and #run.Relics >= (need.Relic or 0)
end

-- 무작위로 고른 카드(올릴 수 있는 것만 / 아무것이나)
local function randomCard(run: Run, growable: boolean): (Unit?, number)
	local pool = {}
	for _, unit in run.Units do
		for index, entry in unit.Cards do
			if not growable or entry.Level < maxLevel(entry.CardId) then
				table.insert(pool, { Unit = unit, Index = index })
			end
		end
	end
	if #pool == 0 then
		return nil, 0
	end
	local found = pool[dice(run):NextInteger(1, #pool)]
	return found.Unit, found.Index
end

local function cardName(cardId: string): string
	local card = AbilityCardDefinitions.Get(cardId)
	return if card then card.Name else cardId
end

local function applyEffect(run: Run, effect: TowerEvents.Effect, notes: { string })
	local kind, value = effect[1], effect[2]
	if kind == "Coin" then
		if value > 0 then
			value = math.floor(value * TowerRun.CoinScale(run)) -- 얇은 지갑: 사건에서 얻는 프론도
		end
		run.Coin = math.max(0, run.Coin + value)
		table.insert(notes, string.format("%s%d 프론", if value >= 0 then "+" else "−", math.abs(value)))
	elseif kind == "Heal" or kind == "Hurt" then
		shiftHp(run, if kind == "Heal" then value else -value)
		table.insert(notes, string.format("전체 체력 %d%% %s", value * 100, if kind == "Heal" then "회복" else "잃음"))
	elseif kind == "Card" or kind == "Relic" then
		offer(run, kind, value)
	elseif kind == "Train" then
		for _ = 1, value do
			local unit, index = randomCard(run, true)
			if unit then
				unit.Cards[index].Level += 1
				table.insert(notes, string.format("%s +1레벨", cardName(unit.Cards[index].CardId)))
			end
		end
	elseif kind == "LoseCard" then
		local unit, index = randomCard(run, false)
		if unit then
			table.insert(notes, string.format("%s 잃음", cardName(table.remove(unit.Cards, index).CardId)))
		end
	elseif kind == "LoseRelic" then
		if #run.Relics > 0 then
			local id = table.remove(run.Relics, dice(run):NextInteger(1, #run.Relics)) :: string
			table.insert(notes, string.format("%s 잃음", (RelicDefinitions.Get(id) :: any).Name))
		end
	elseif kind == "Elite" then
		run.Fight = "Elite"
		table.insert(notes, "정예가 나타남")
	elseif kind == "Flip" then
		applyEffect(run, if dice(run):NextNumber() < 0.5 then value else effect[3], notes)
	end
end

--[[
	방에서 고르기. choice =
	  쉼터 { Kind = "Heal" } · { Kind = "Train", ClassId, CardId } · { Kind = "Leave" }
	  상점 { Kind = "Buy", Index } · { Kind = "Leave" }
	  사건 { Kind = "Option", Index }
]]
function TowerRun.Choose(profile: Profile, choice: any): (boolean, string?)
	local run = profile.TowerRun
	if not run or run.Phase ~= "Room" or type(choice) ~= "table" then
		return false, NOT_NOW
	end
	local kind = choice.Kind
	if run.EventId then
		local event = TowerEvents.Get(run.EventId)
		local option = event and event.Options[choice.Index]
		if event and (kind ~= "Option" or not option) then
			return false, NOT_NOW
		end
		if option then
			if not TowerRun.CanChoose(run, option) then
				return false, "선택할 수 없습니다."
			end
			local notes: { string } = {}
			for _, effect in option.Effects do
				applyEffect(run, effect, notes)
			end
			run.Note = if #notes > 0 then table.concat(notes, " · ") else nil
		end
		leaveRoom(profile, run)
		return true, nil
	end
	if kind == "Leave" then
		leaveRoom(profile, run)
		return true, nil
	end
	if run.Stock then
		local entry = if kind == "Buy" then run.Stock[choice.Index] else nil
		if not entry or entry.Sold then
			return false, NOT_NOW
		end
		local price = TowerRun.Price(run, entry)
		if run.Coin < price then
			return false, string.format("프론이 부족합니다. (%d 필요.)", price)
		end
		run.Coin -= price
		entry.Sold = true
		if entry.Kind == "Card" then
			learn(unitOf(run, entry.ClassId) :: Unit, entry.CardId :: string, if TowerRun.HasRelic(run, "BrokenCrown") then 2 else 1)
		elseif entry.Kind == "Relic" then
			table.insert(run.Relics, entry.Id :: string)
		else
			shiftHp(run, TowerRun.ShopHeal(run))
		end
		return true, nil
	end
	-- 쉼터
	if kind == "Heal" then
		if TowerRun.HasRelic(run, "BlackHeart") then
			return false, "검은 숯 유물로 인해 회복할 수 없습니다."
		end
		local amount = TowerRun.RestHeal(run)
		shiftHp(run, amount)
		run.Note = string.format("유닛 전체 체력 회복 (%d%%)", amount * 100 + 0.5)
	elseif kind == "Train" then
		local unit = unitOf(run, choice.ClassId)
		local entry = unit and cardIn(unit, choice.CardId)
		if not entry or entry.Level >= maxLevel(entry.CardId) then
			return false, "이미 최대 레벨입니다."
		end
		entry.Level += 1
		run.Note = string.format("%s +1레벨", cardName(entry.CardId))
	else
		return false, NOT_NOW
	end
	leaveRoom(profile, run)
	return true, nil
end

--=== 요청 하나(서버 TowerService 와 시험이 쓴다) ===--

function TowerRun.Handle(profile: Profile, request: any): (boolean, string?)
	if type(request) ~= "table" then
		return false, NOT_NOW
	end
	local op, index = request.Op, tonumber(request.Index) or 0
	if op == "Enter" then
		return TowerRun.Enter(profile, index)
	elseif op == "Pick" then
		return TowerRun.Pick(profile, index, request.Out)
	elseif op == "Skip" then
		return TowerRun.Skip(profile)
	elseif op == "Reroll" then
		return TowerRun.Reroll(profile)
	elseif op == "Choose" then
		return TowerRun.Choose(profile, request.Choice)
	elseif op == "GiveUp" then
		return TowerRun.Lost(profile)
	end
	return false, NOT_NOW
end

return TowerRun
