--!strict
--[[
	GearUi — 장비 화면(2026-12-19, 사양: 회사/탑_로그라이크_사양.md 3절). TowerUi 의 "장비" 쪽을 그린다.

	왼쪽   유닛 목록     가운데   고른 유닛의 세 칸과 능력(직업 고정 + 장비 = 합)     오른쪽   가진 물건
	물건을 누르면 고른 유닛이 끼고, 낀 것을 누르면 벗는다. 장비는 탑 밖에서만 듣는다.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local CharacterDefinitions = require(Shared.CharacterDefinitions)
local Gear = require(Shared.Gear)
local ItemCatalog = require(Shared.ItemCatalog)
local ItemDefinitions = require(Shared.ItemDefinitions)
local PartyBalance = require(Shared.PartyBalance)
local StatDefinitions = require(Shared.StatDefinitions)

local InkUi = require(script.Parent.InkUi)

local text, plate = InkUi.Text, InkUi.Plate
local BONE, BODY, MUTED, GOLD, RED, PLATE, LIT = InkUi.BONE, InkUi.BODY, InkUi.MUTED, InkUi.GOLD, InkUi.RED, InkUi.PLATE, InkUi.LIT
local BLACK, BOLD = Enum.Font.GothamBlack, Enum.Font.GothamBold
local RIGHT, TOP = Enum.TextXAlignment.Right, Enum.TextYAlignment.Top

local GearUi = {}

local function statName(id: string): string
	local def = StatDefinitions.Get(id :: any)
	return if def then def.Name else id
end

-- 오르는 것 한 줄("힘 +12 · 체력 +4")
local function bonusLine(item: any): string
	local parts = {}
	for _, id in StatDefinitions.Order do
		local points = item.StatBonus and item.StatBonus[id] or 0
		if points > 0 then
			table.insert(parts, string.format("%s +%d", statName(id), points))
		end
	end
	return table.concat(parts, " · ")
end

local function rarity(item: any): any
	return ItemDefinitions.GetRarity(item.Rarity) :: any
end

-- 물건 그림 칸. 그림(UiSkin "Icon_물건_<Id>")이 생기기 전에는 부위 첫 글자
local PICTURE = 84
local function picture(parent: Instance, item: any, x: number, y: number)
	local box = InkUi.Make("Frame", { Name = "Picture", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(PICTURE, PICTURE), BackgroundColor3 = InkUi.INK }, parent)
	InkUi.Make("UIStroke", { Color = rarity(item).Color, Transparency = 0.3, Thickness = 1.5 }, box)
	InkUi.Icon(box, "물건_" .. item.Id, 4, 4, PICTURE - 8, ItemCatalog.SLOT_NAMES[item.Slot]:sub(1, 3), { ImageColor3 = MUTED })
end

-- 물건 하나를 풀어 적는다(전리품 고르기 판 · 클리어 화면)
function GearUi.Describe(parent: Instance, item: any, x: number, y: number, w: number)
	local grade = rarity(item)
	picture(parent, item, x, y)
	local side = PICTURE + 14
	text(parent, grade.Name .. " " .. ItemCatalog.SLOT_NAMES[item.Slot], x + side, y, w - side, 20, { TextSize = 14, TextColor3 = grade.Color, Font = BOLD })
	text(parent, item.Name, x + side, y + 24, w - side, 60, { TextSize = 19, TextColor3 = BONE, Font = BLACK, TextWrapped = true, TextYAlignment = TOP })
	InkUi.Line(parent, x, y + PICTURE + 14, w, 1)
	local at = y + PICTURE + 26
	if item.BaseDamage > 0 then
		text(parent, "무기 공격력", x, at, w, 24, { TextSize = 16 })
		text(parent, "+" .. item.BaseDamage, x, at, w, 24, { TextSize = 18, TextColor3 = GOLD, Font = BLACK, TextXAlignment = RIGHT })
		at += 30
	end
	for _, id in StatDefinitions.Order do
		local points = item.StatBonus and item.StatBonus[id] or 0
		if points > 0 then
			text(parent, statName(id), x, at, w, 24, { TextSize = 16 })
			text(parent, "+" .. points, x, at, w, 24, { TextSize = 18, TextColor3 = GOLD, Font = BLACK, TextXAlignment = RIGHT })
			at += 30
		end
	end
	if item.StatRequirement > 0 then
		text(parent, string.format("%s %d 필요", statName(item.PrimaryStat), item.StatRequirement), x, at + 6, w, 20, { TextSize = 13, TextColor3 = MUTED })
	end
end

-- view = { Class } (TowerUi 가 들고 있는 화면 상태) · send = TowerAction · again = 다시 그리기
function GearUi.Render(page: Instance, packet: any, view: any, send: (any) -> (), again: () -> ())
	local items = packet.Items or {}

	-- 유닛 목록
	local top, rowH = 112, 38
	local index = 0
	for _, class in CharacterDefinitions.All() do
		if not PartyBalance.STATS[class.Id] then
			continue
		end
		local on = view.Class == class.Id
		local row = plate(page, 40, top + index * (rowH + 4), 210, rowH, function()
			view.Class = class.Id
			again()
		end, { Name = "Unit_" .. class.Id, BackgroundColor3 = if on then BONE else PLATE })
		index += 1
		local worn = 0
		for _, owned in items do
			worn += if owned.Holder == class.Id then 1 else 0
		end
		text(row, class.Name, 14, 0, 130, rowH, { Font = BLACK, TextSize = 15, TextColor3 = if on then InkUi.INK else BONE })
		text(row, if worn > 0 then worn .. " / 3" else "", 130, 0, 66, rowH, { TextSize = 13, TextColor3 = if on then InkUi.PAPER_INK else MUTED, TextXAlignment = RIGHT })
	end

	-- 고른 유닛: 세 칸
	local x, w = 282, 400
	local base, sheet = Gear.Sheet(view.Class), Gear.Sheet(view.Class, items)
	text(page, CharacterDefinitions.Get(view.Class).Name, x, top - 4, w, 34, { Font = BLACK, TextSize = 26, TextColor3 = BONE })
	for order, slot in ItemCatalog.SLOTS do
		local owned = sheet.Worn[slot]
		local item = owned and ItemCatalog.Get(owned.Id)
		local box = plate(page, x, top + 42 + (order - 1) * 78, w, 70, if owned then function()
			send({ Op = "Equip", Uid = owned.Uid })
		end else nil, { Name = "Slot_" .. slot, BackgroundColor3 = if owned then LIT else PLATE })
		text(box, ItemCatalog.SLOT_NAMES[slot], 14, 0, 70, 70, { TextSize = 14, TextColor3 = MUTED })
		if item then
			local met = ItemDefinitions.MeetsRequirement(item, base.Block)
			text(box, item.Name, 92, 10, w - 106, 24, { Font = BLACK, TextSize = 17, TextColor3 = rarity(item).Color })
			text(
				box,
				(if item.BaseDamage > 0 then string.format("공격력 +%d · ", ItemDefinitions.EffectiveDamage(item, base.Block)) else "") .. bonusLine(item),
				92, 36, w - 106, 20, { TextSize = 13 }
			)
			if not met then
				text(box, string.format("%s %d 필요", statName(item.PrimaryStat), item.StatRequirement), w - 124, 10, 110, 24, { TextSize = 13, TextColor3 = RED, TextXAlignment = RIGHT })
			end
		else
			text(box, "비었음", 92, 0, w - 106, 70, { TextSize = 15, TextColor3 = MUTED })
		end
	end

	-- 능력: 직업 고정 → 장비까지
	local y = top + 290
	local function row(name: string, before: number, after: number)
		text(page, name, x, y, 160, 26, { TextSize = 16 })
		text(page, tostring(before), x + 150, y, 80, 26, { TextSize = 16, TextColor3 = MUTED, TextXAlignment = RIGHT })
		if after ~= before then
			text(page, "+" .. after - before, x + 240, y, 70, 26, { TextSize = 16, TextColor3 = GOLD, Font = BOLD, TextXAlignment = RIGHT })
		end
		text(page, tostring(after), x + w - 80, y, 80, 26, { TextSize = 18, TextColor3 = BONE, Font = BLACK, TextXAlignment = RIGHT })
		InkUi.Line(page, x, y + 28, w, 1, BONE, 0.85)
		y += 31
	end
	row("최대 체력", base.Health, sheet.Health)
	row("무기 공격력", base.Power, sheet.Power)
	for _, id in StatDefinitions.Order do
		row(statName(id), base.Stats[id], sheet.Stats[id])
	end

	-- 가진 물건: 등급 높은 것부터
	local lx, lw = 714, 526
	local sorted = table.clone(items)
	table.sort(sorted, function(a, b)
		local one, two = ItemDefinitions.RarityTier(rarity(ItemCatalog.Get(a.Id)).Id), ItemDefinitions.RarityTier(rarity(ItemCatalog.Get(b.Id)).Id)
		return if one ~= two then one > two else a.Uid < b.Uid
	end)
	text(page, string.format("가진 물건 %d", #sorted), lx, top, lw, 26, { Font = BOLD, TextSize = 17, TextColor3 = BONE })
	if #sorted == 0 then
		text(page, "탑을 끝까지 오르면 물건을 얻습니다.", lx, top + 42, lw, 26, { TextColor3 = MUTED, TextSize = 16 })
	end
	local h = 58
	local list = InkUi.Make("ScrollingFrame", {
		Position = UDim2.fromOffset(lx, top + 40),
		Size = UDim2.fromOffset(lw, 528),
		CanvasSize = UDim2.fromOffset(0, #sorted * (h + 6) + 4),
		BackgroundTransparency = 1,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = BONE,
		ScrollBarImageTransparency = 0.4,
	}, page)
	for order, owned in sorted do
		local item = ItemCatalog.Get(owned.Id) :: any
		local mine = owned.Holder == view.Class
		local line = plate(list, 2, 2 + (order - 1) * (h + 6), lw - 14, h, function()
			send({ Op = "Equip", Uid = owned.Uid, ClassId = if mine then nil else view.Class })
		end, { Name = "Item" .. owned.Uid, BackgroundColor3 = if mine then LIT else PLATE })
		text(line, item.Name, 14, 7, 300, 24, { Font = BLACK, TextSize = 16, TextColor3 = rarity(item).Color })
		text(line, (if item.BaseDamage > 0 then string.format("공격력 +%d · ", item.BaseDamage) else "") .. bonusLine(item), 14, 32, 340, 20, { TextSize = 13, TextColor3 = BODY })
		text(line, rarity(item).Name .. " " .. ItemCatalog.SLOT_NAMES[item.Slot], lw - 174, 7, 146, 24, { TextSize = 13, TextColor3 = MUTED, TextXAlignment = RIGHT })
		if owned.Holder then
			text(line, CharacterDefinitions.Get(owned.Holder).Name, lw - 174, 32, 146, 20, { TextSize = 13, TextColor3 = if mine then GOLD else MUTED, TextXAlignment = RIGHT })
		end
	end
end

return GearUi
