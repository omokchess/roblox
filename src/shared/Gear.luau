--!strict
--[[
	Gear — 유닛 능력 = 직업 고정 스탯(PartyBalance.STATS) + 낀 장비. 순수 로직. 2026-12-18.

	가진 물건 = { Uid, Id, Holder? }(PlayerProfile.OwnedItem). Holder = 낀 유닛의 직업 Id. 한 유닛은 칸마다 하나, 한 물건은 한 유닛만.
	탑 안에서는 items 를 넘기지 않는다(장비는 탑 밖에서만 듣는다).
]]

local CharacterDefinitions = require(script.Parent.CharacterDefinitions)
local ItemCatalog = require(script.Parent.ItemCatalog)
local ItemDefinitions = require(script.Parent.ItemDefinitions)
local PartyBalance = require(script.Parent.PartyBalance)
local ProgressionDefinitions = require(script.Parent.ProgressionDefinitions)
local StatDefinitions = require(script.Parent.StatDefinitions)

export type Owned = { Uid: number, Id: string, Holder: string? }
export type Sheet = {
	Block: StatDefinitions.StatBlock,
	-- 메인 + 서브 합(전투가 쓰는 모양)
	Stats: { [string]: number },
	Health: number,
	-- 무기 공격력: 직업 기본 + 무기(제한 미달이면 절반)
	Power: number,
	Faith: number,
	-- 칸 → 낀 물건
	Worn: { [string]: Owned },
}

local Gear = {}

function Gear.Sheet(classId: string, items: { Owned }?): Sheet
	local block = StatDefinitions.NewBlock()
	for id, points in PartyBalance.STATS[classId] or {} do
		block.Main[id :: any] = points
	end
	local power = CharacterDefinitions.Get(classId).BasicPower
	local worn: { [string]: Owned } = {}
	for _, owned in items or {} do
		local item = if owned.Holder == classId then ItemCatalog.Get(owned.Id) else nil
		if item and item.Slot and not worn[item.Slot] then
			worn[item.Slot] = owned
			ItemDefinitions.ApplyBonus(block, item)
			power += ItemDefinitions.EffectiveDamage(item, block)
		end
	end
	local stats: { [string]: number } = {}
	for _, id in StatDefinitions.Order do
		stats[id] = StatDefinitions.TotalValue(block, id)
	end
	return {
		Block = block,
		Stats = stats,
		Health = ProgressionDefinitions.MaxHealthWithStats(block, CharacterDefinitions.BattleHealth(classId)),
		Power = power,
		Faith = stats.Faith,
		Worn = worn,
	}
end

-- uid 물건을 classId 가 낀다(classId 가 nil 이면 벗는다). 그 칸에 끼고 있던 것은 벗겨진다
function Gear.Equip(items: { Owned }, uid: number, classId: string?): (boolean, string?)
	local target: Owned? = nil
	for _, owned in items do
		if owned.Uid == uid then
			target = owned
		end
	end
	local item = target and ItemCatalog.Get(target.Id)
	if not target or not item then
		return false, "그런 물건이 없습니다."
	end
	if classId then
		if not PartyBalance.STATS[classId] then
			return false, "알 수 없는 직업입니다."
		end
		for _, owned in items do
			local other = ItemCatalog.Get(owned.Id)
			if owned.Holder == classId and other and other.Slot == item.Slot then
				owned.Holder = nil
			end
		end
	end
	target.Holder = classId
	return true, nil
end

-- 새 물건을 넣는다
function Gear.Add(items: { Owned }, itemId: string): Owned
	local uid = 1
	for _, owned in items do
		uid = math.max(uid, owned.Uid + 1)
	end
	local owned: Owned = { Uid = uid, Id = itemId }
	table.insert(items, owned)
	return owned
end

return Gear
