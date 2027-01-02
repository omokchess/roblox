--!strict
--[[
	PlayerProfile — 저장 데이터 스키마(v3)와 기본값·마이그레이션.

	사양 출처: 추가&수정.md 전반

	기존 v2는 모션 팩만 담고 있었다(Packs / Equipped / SelectedCharacterId / HighestFloor).
	여기에 육성·아이템·명예·탑 진행을 얹으면서 **저장 단위를 셋으로 나눴다.**

	  Account  계정 단위 — 슬롯을 새로 만들거나 죽어도 유지된다.
	           명예, 모션 팩, 모션 장착, 프리셋 슬롯 수, 최고 도달 층.
	           └ 사양 근거: "명예는 계정에 귀속되므로, 슬롯을 새로 만들거나
	                        사망 후 부활 해도 유지됨"

	  Slots    캐릭터(프리셋) 단위 — 아이템, 선행/악행 수치.
	           └ 사양 근거: "무료로 주어지는 프리셋은 최대 3개"
	           레벨·스탯 포인트는 없앴다(2026-12-18 사용자). 옛 저장분의 Level/Stats/UnspentPoints 는 읽지 않는다.

	  TowerRun 탑 등반 중에만 존재하는 일시 상태(규칙은 TowerRun 모듈). 방을 하나 지날 때마다 저장하고, 다시 들어오면 이어서 오른다.

	이 모듈은 순수 데이터라 서버·클라이언트 양쪽에서 같은 타입을 본다.
]]

local Explored = require(script.Parent.Explored)
local FieldHealth = require(script.Parent.FieldHealth)
local HonorDefinitions = require(script.Parent.HonorDefinitions)
local PartyDefinitions = require(script.Parent.PartyDefinitions)
local Potions = require(script.Parent.Potions)
local TowerRewardDefinitions = require(script.Parent.TowerRewardDefinitions)

local PROFILE_VERSION = 3

-- 가진 물건 하나(장착 규칙은 Gear, 물건 자료는 ItemCatalog)
export type OwnedItem = {
	Uid: number,
	Id: string,
	-- 낀 유닛의 직업 Id
	Holder: string?,
	-- 새겨진 수식어. 장비당 최대 1개(사양).
	Affix: string?,
}

export type CardProgress = { CardId: string, Level: number }

export type TowerUnit = {
	ClassId: string,
	X: number,
	Y: number,
	-- 지금 체력 / 최대 체력(0~1)
	Hp: number,
	Cards: { CardProgress },
}

--[[
	고를 거리 한 벌(보상·전리품). 여러 벌이면 앞에서부터 하나씩.
	  Card  Picks = { { ClassId, CardId } }   Relic  Picks = { { Id } }   Loot  Picks = { { Id } }(ItemCatalog)
]]
export type TowerOffer = {
	-- Swap = 테마 보스를 잡으면 유닛 하나와 교대(Picks 의 ClassId = 들어올 수 있는 직업)
	-- Trade = 교대로 들어온 유닛(ClassId)이 나간 유닛의 카드 몫(Slots, 몫마다 등급·레벨)만큼 카드를 고른다(TowerRun fillTrade)
	Kind: "Card" | "Relic" | "Loot" | "Swap" | "Trade" | "Trial",
	-- 카드 등급("Mixed" = 장마다 따로 굴림) / 유물 티어
	Grade: string?,
	Tier: number?,
	Picks: { { ClassId: string?, CardId: string?, Id: string? } },
	ClassId: string?,
	Slots: { { Grade: string, Level: number } }?,
}

export type TowerRun = {
	Active: boolean,
	-- 지도·편성·뽑기가 전부 이 씨앗에서 나온다
	Seed: number,
	-- 지금 있는 층과 줄(0층 = 아직 안 올랐다)
	Floor: number,
	Lane: number,
	Phase: "Map" | "Battle" | "Reward" | "Room",
	Coin: number,
	-- 층을 옮기면 0으로
	RerollCount: number,
	-- 지금까지 굴린 횟수(같은 씨앗에서 매번 다른 값을 내는 데 쓴다)
	Draws: number,
	Elites: number,
	Units: { TowerUnit },
	Relics: { string },
	-- 시작할 때 고른 유물 확률 { [태그] = "Up" | "Sure" | "Ban" }(RelicDefinitions.ODDS)
	Odds: { [string]: string }?,
	-- 고른 시련 Id(TrialDefinitions)
	Trials: { string }?,
	-- 겪은 사건 Id
	Seen: { string },
	Offers: { TowerOffer },
	-- 50층에서 고른 전리품 Id(클리어 화면이 보여 준다)
	Loot: { string }?,
	-- 디버그 권한으로 시작한 등반: 교대 때 못 얻은 직업도 나온다
	AllClasses: boolean?,
	-- 지금 방: 싸움의 종류(사건에서 정예를 만나면 지도와 다르다) · 사건 · 상점 물건
	Fight: string?,
	EventId: string?,
	Stock: { { Kind: string, ClassId: string?, CardId: string?, Id: string?, Price: number, Sold: boolean } }?,
	-- 방금 일어난 일(화면 한 줄)
	Note: string?,
}

export type Slot = {
	Name: string,
	ClassId: string,
	RaceId: string,
	Items: { OwnedItem },
	Gold: number,
	-- 사망 시 갈 차원을 정하는 값(세계관.md).
	GoodDeeds: number,
	EvilDeeds: number,
	-- 한 번 연 사람에게만 열리는 문(태그 OwnDoor 의 DoorId). 없는 옛 저장은 빈 표(2026-12-19)
	Doors: { [string]: boolean },
	-- 걸어 본 땅(Explored). 없는 옛 저장은 빈 지도(2027-01-02)
	Seen: string,
	-- 필드에서 이어지는 체력(FieldHealth). 없으면 가득(2027-01-02)
	Hp: FieldHealth.Hp,
	-- 필드 편성(편성 창 FormationUi). 없으면 기본 편성(2027-01-02)
	Party: { PartyDefinitions.Member }?,
	-- 남은 포션(Potions)
	Potions: Potions.Count,
}

export type Account = {
	-- 계정 귀속. 기본 150, 최대 300.
	Honor: number,
	-- 구매로 늘어나는 프리셋 슬롯 수. 무료 3.
	PresetSlots: number,
	HighestFloor: number,
	-- v2에서 이어받는 모션 데이터.
	Packs: { [string]: any },
	Equipped: { [string]: string },
	SelectedCharacterId: string,
	-- 조건부 획득 직업 중 연 것(조율자·청의 검사). 조건이 정해지기 전에는 디버그로만 채워진다
	UnlockedClasses: { [string]: boolean },
}

export type Profile = {
	Version: number,
	Account: Account,
	Slots: { Slot },
	ActiveSlot: number,
	TowerRun: TowerRun?,
}

local PlayerProfile = {}

PlayerProfile.VERSION = PROFILE_VERSION

--=== 기본값 ===--

function PlayerProfile.NewSlot(name: string, classId: string, raceId: string): Slot
	return {
		Name = name,
		ClassId = classId,
		RaceId = raceId,
		Items = {},
		Gold = 0,
		GoodDeeds = 0,
		EvilDeeds = 0,
		Doors = {},
		Seen = Explored.EMPTY,
		Hp = {},
		Potions = Potions.Clean(nil),
	}
end

function PlayerProfile.New(): Profile
	return {
		Version = PROFILE_VERSION,
		Account = {
			Honor = HonorDefinitions.DEFAULT_HONOR,
			PresetSlots = TowerRewardDefinitions.FREE_PRESETS,
			HighestFloor = 0,
			Packs = {},
			Equipped = {},
			SelectedCharacterId = "Berserker",
			UnlockedClasses = {},
		},
		Slots = { PlayerProfile.NewSlot("1번 프리셋", "Berserker", "Human") },
		ActiveSlot = 1,
		TowerRun = nil,
	}
end

--=== 마이그레이션 ===--

--[[
	v2(모션 전용) → v3.
	모션 데이터는 계정 쪽으로 옮기고, 육성 데이터는 기본값으로 시작한다.
	이미 v3면 손대지 않는다.
]]
function PlayerProfile.Migrate(raw: any): Profile
	if type(raw) ~= "table" then
		return PlayerProfile.New()
	end

	if raw.Version == PROFILE_VERSION and raw.Account and raw.Slots then
		return PlayerProfile.Sanitize(raw)
	end

	-- v2 형태를 흡수한다.
	local profile = PlayerProfile.New()
	profile.Account.Packs = if type(raw.Packs) == "table" then raw.Packs else {}
	profile.Account.Equipped = if type(raw.Equipped) == "table" then raw.Equipped else {}
	profile.Account.SelectedCharacterId = if type(raw.SelectedCharacterId) == "string"
		then raw.SelectedCharacterId
		else "Berserker"
	profile.Account.HighestFloor = if type(raw.HighestFloor) == "number" then raw.HighestFloor else 0

	return profile
end

--=== 검증 ===--

-- 물건 목록: 옛 탑의 기본 무기(TowerBasic_*)는 버리고, 번호(Uid)가 없거나 겹치면 새로 매긴다. 모르는 물건도 지우지는 않는다
local function sanitizeItems(raw: any): { OwnedItem }
	local items: { OwnedItem } = {}
	local top = 0
	local used: { [number]: boolean } = {}
	if type(raw) ~= "table" then
		return items
	end
	for _, item in raw do
		if type(item) == "table" and type(item.Id) == "string" and string.sub(item.Id, 1, 11) ~= "TowerBasic_" then
			if type(item.Uid) ~= "number" or used[item.Uid] then
				item.Uid = nil
			else
				used[item.Uid] = true
				top = math.max(top, item.Uid)
			end
			table.insert(items, item)
		end
	end
	for _, item in items do
		if not item.Uid then
			top += 1
			item.Uid = top
		end
	end
	return items
end

-- 필드 편성: 모양이나 구성이 틀리면 버린다(기본 편성으로)
local function sanitizeParty(raw: any): { PartyDefinitions.Member }?
	if type(raw) ~= "table" then
		return nil
	end
	local units: { PartyDefinitions.Member } = {}
	for _, unit in raw do
		if type(unit) ~= "table" or type(unit.ClassId) ~= "string" or type(unit.X) ~= "number" or type(unit.Y) ~= "number" then
			return nil
		end
		table.insert(units, { ClassId = unit.ClassId, X = unit.X, Y = unit.Y })
	end
	return if PartyDefinitions.Validate(units, false, true) then units else nil
end

--[[
	저장본을 신뢰하지 않고 값 범위를 강제한다.
	DataStore가 오래된 값이나 조작된 값을 돌려줄 수 있기 때문이다.
]]
function PlayerProfile.Sanitize(raw: any): Profile
	local profile = PlayerProfile.New()

	if type(raw) ~= "table" then
		return profile
	end

	local account = if type(raw.Account) == "table" then raw.Account else {}

	profile.Account.Honor = HonorDefinitions.Clamp(
		if type(account.Honor) == "number" then account.Honor else HonorDefinitions.DEFAULT_HONOR
	)
	profile.Account.PresetSlots = math.max(
		if type(account.PresetSlots) == "number" then math.floor(account.PresetSlots) else 0,
		TowerRewardDefinitions.FREE_PRESETS
	)
	profile.Account.HighestFloor = math.clamp(
		if type(account.HighestFloor) == "number" then math.floor(account.HighestFloor) else 0,
		0,
		TowerRewardDefinitions.MAX_FLOOR
	)
	profile.Account.Packs = if type(account.Packs) == "table" then account.Packs else {}
	profile.Account.Equipped = if type(account.Equipped) == "table" then account.Equipped else {}
	profile.Account.SelectedCharacterId = if type(account.SelectedCharacterId) == "string"
		then account.SelectedCharacterId
		else "Berserker"
	if type(account.UnlockedClasses) == "table" then
		for id, open in account.UnlockedClasses do
			if type(id) == "string" and open == true then
				profile.Account.UnlockedClasses[id] = true
			end
		end
	end

	-- 슬롯
	local slots: { Slot } = {}
	if type(raw.Slots) == "table" then
		for _, rawSlot in raw.Slots do
			if type(rawSlot) == "table" then
				local slot = PlayerProfile.NewSlot(
					if type(rawSlot.Name) == "string" then rawSlot.Name else "프리셋",
					if type(rawSlot.ClassId) == "string" then rawSlot.ClassId else "Berserker",
					if type(rawSlot.RaceId) == "string" then rawSlot.RaceId else "Human"
				)
				slot.Gold = math.max(if type(rawSlot.Gold) == "number" then math.floor(rawSlot.Gold) else 0, 0)
				slot.GoodDeeds =
					math.max(if type(rawSlot.GoodDeeds) == "number" then math.floor(rawSlot.GoodDeeds) else 0, 0)
				slot.EvilDeeds =
					math.max(if type(rawSlot.EvilDeeds) == "number" then math.floor(rawSlot.EvilDeeds) else 0, 0)
				slot.Items = sanitizeItems(rawSlot.Items)
				if type(rawSlot.Doors) == "table" then
					for id, opened in rawSlot.Doors do
						if type(id) == "string" and opened == true and #id <= 64 then
							slot.Doors[id] = true
						end
					end
				end
				slot.Seen = Explored.Clean(rawSlot.Seen)
				slot.Hp = FieldHealth.Clean(rawSlot.Hp)
				slot.Party = sanitizeParty(rawSlot.Party)
				slot.Potions = Potions.Clean(rawSlot.Potions)
				table.insert(slots, slot)
			end
		end
	end

	if #slots == 0 then
		slots = { PlayerProfile.NewSlot("1번 프리셋", "Berserker", "Human") }
	end
	profile.Slots = slots
	profile.ActiveSlot =
		math.clamp(if type(raw.ActiveSlot) == "number" then math.floor(raw.ActiveSlot) else 1, 1, #slots)

	--[[
		탑 진행은 활성일 때만 이어받는다. 안쪽(카드·유물·방)은 TowerRun.Repair 가 정의와 맞춰 본다.
		옛 탑(씨앗 없음)의 등반은 이어 갈 수 없다 — 맡겨 둔 장비만 돌려주고 닫는다.
	]]
	local run = raw.TowerRun
	if type(run) == "table" and run.Active == true then
		if type(run.Seed) == "number" and type(run.Floor) == "number" and type(run.Units) == "table" then
			profile.TowerRun = run
		elseif type(run.StoredItems) == "table" then
			local slot = profile.Slots[profile.ActiveSlot]
			local all = table.clone(slot.Items) :: { any }
			table.move(run.StoredItems, 1, #run.StoredItems, #all + 1, all)
			slot.Items = sanitizeItems(all)
		end
	end

	return profile
end

--=== 조회 도우미 ===--

function PlayerProfile.ActiveSlot(profile: Profile): Slot
	return profile.Slots[profile.ActiveSlot] or profile.Slots[1]
end

-- 프리셋을 하나 더 만들 수 있는지. 무료 3개를 넘으면 구매가 필요하다.
function PlayerProfile.CanAddSlot(profile: Profile): (boolean, number)
	local owned = #profile.Slots
	if owned < profile.Account.PresetSlots then
		return true, 0
	end
	return false, TowerRewardDefinitions.EXTRA_PRESET_ROBUX
end

return PlayerProfile
