--!strict
--[[
	PartyPicker — 직업 표에서 데려갈 유닛을 넣고 빼는 화면. 탑(TowerUi)과 필드 편성(FormationUi)이 같이 쓴다. 2027-01-02.
	서는 자리는 여기서 안 정한다(사용자 "어차피 첫 턴에는 자유롭게 배치가 가능하니까"): 처음 설 칸은 HOME 에서 빈 곳.
	ui = 부른 화면의 상태. 여기서 읽고 고치는 것:
	  units { {ClassId,X,Y} } 지금 편성   menu 누른 유닛의 할 일 목록 { ClassId, X, Y, W }   info 정보를 볼 유닛
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local CharacterDefinitions = require(Shared.CharacterDefinitions)
local PartyBalance = require(Shared.PartyBalance)
local PartyDefinitions = require(Shared.PartyDefinitions)

local InkUi = require(script.Parent.InkUi)

local text, plate = InkUi.Text, InkUi.Plate
local BONE, MUTED, INK, PLATE, LIT = InkUi.BONE, InkUi.MUTED, InkUi.INK, InkUi.PLATE, InkUi.LIT
local BLACK = Enum.Font.GothamBlack
local CENTER = Enum.TextXAlignment.Center
-- 새로 넣은 유닛이 처음 설 칸(앞에서부터)
local HOME = { { 3, 2 }, { 4, 1 }, { 4, 3 }, { 5, 2 } }

local PartyPicker = {}

export type Options = {
	X: number,
	Top: number,
	W: number,
	Unlocked: { string }, -- 쓸 수 있는 직업(주인공은 늘)
	Redraw: () -> (),
	Note: ((classId: string) -> (string, Color3?))?, -- 직업 칸 아랫줄(없으면 역할군)
	Entries: ((classId: string) -> { { any } })?, -- 할 일 목록에 더 넣을 줄 { 글, 할 일 }
	Side: (x: number, y: number, w: number) -> (), -- 아래 오른쪽
}

local function className(classId: string): string
	return CharacterDefinitions.Get(classId).Name
end

function PartyPicker.Take(ui: any, units: { any })
	ui.units = {}
	for _, unit in units do
		table.insert(ui.units, { ClassId = unit.ClassId, X = unit.X, Y = unit.Y })
	end
end

local function add(ui: any, classId: string)
	for _, cell in HOME do
		local taken = false
		for _, unit in ui.units do
			taken = taken or (unit.X == cell[1] and unit.Y == cell[2])
		end
		if not taken then
			table.insert(ui.units, { ClassId = classId, X = cell[1], Y = cell[2] })
			return
		end
	end
end

-- 누른 유닛 옆에 뜨는 할 일 목록
local function unitMenu(ui: any, page: Instance, inParty: boolean, free: boolean, options: Options)
	local menu = ui.menu
	local entries = {}
	local function line(label: string, act: () -> ())
		table.insert(entries, { label, function()
			ui.menu = nil
			act()
			options.Redraw()
		end })
	end
	if inParty then
		line("빼기", function()
			for index, unit in ui.units do
				if unit.ClassId == menu.ClassId then
					table.remove(ui.units, index)
					break
				end
			end
		end)
	elseif free and #ui.units < PartyDefinitions.PARTY_SIZE then
		line("넣기", function()
			add(ui, menu.ClassId)
		end)
	end
	line("정보 보기", function()
		ui.info = menu.ClassId
	end)
	for _, more in if free and options.Entries then options.Entries(menu.ClassId) else {} do
		line(more[1], more[2])
	end
	line("닫기", function() end)
	InkUi.Menu(page, menu.X, menu.Y, menu.W, className(menu.ClassId), entries, entries[#entries][2])
end

function PartyPicker.Render(ui: any, page: Instance, options: Options)
	local X, W, top = options.X, options.W, options.Top
	local inParty: { [string]: boolean } = {}
	for _, unit in ui.units do
		inParty[unit.ClassId] = true
	end
	text(page, string.format("%d / %d명", #ui.units, PartyDefinitions.PARTY_SIZE), X + 76, top + 3, 90, 26, { TextSize = 16, TextColor3 = MUTED })

	-- 직업(두 줄 × 일곱)
	local index, cw, ch = 0, (W - 6 * 8) / 7, 66
	local function open(classId: string, x: number, y: number, w: number)
		ui.menu = { ClassId = classId, X = x, Y = y, W = w }
		options.Redraw()
	end
	local canUse: { [string]: boolean } = {}
	local classes = CharacterDefinitions.All()
	table.insert(classes, 1, CharacterDefinitions.Get(PartyDefinitions.PROTAGONIST_ID)) -- 직업 목록 밖이라 따로. 뺐다가 다시 넣을 수 있게
	for _, class in classes do
		local role = PartyBalance.ROLES[class.Id]
		if not role then
			continue
		end
		local x, y = X + (index % 7) * (cw + 8), top + 42 + (index // 7) * (ch + 8)
		index += 1
		local on, free = inParty[class.Id] == true, class.Id == PartyDefinitions.PROTAGONIST_ID or table.find(options.Unlocked, class.Id) ~= nil
		canUse[class.Id] = free
		local box = plate(page, x, y, cw, ch, function()
			open(class.Id, x, y, cw)
		end, { Name = "Class_" .. class.Id, BackgroundColor3 = if on then BONE else PLATE })
		text(box, class.Name, 4, 10, cw - 8, 24, { Font = BLACK, TextSize = 15, TextColor3 = if on then INK elseif free then BONE else MUTED, TextXAlignment = CENTER })
		local note, color = role, nil :: Color3?
		if not free then
			note = "보유하고 있지 않음."
		elseif options.Note then
			note, color = options.Note(class.Id)
		end
		text(box, note, 4, 36, cw - 8, 18, { TextSize = 13, TextColor3 = color or (if on then InkUi.PAPER_INK else MUTED), TextXAlignment = CENTER })
	end

	-- 데려갈 유닛 네 자리
	local gy, size, gap = top + 214, 133, 8
	for slot = 1, PartyDefinitions.PARTY_SIZE do
		local unit = ui.units[slot]
		local px = X + (slot - 1) * (size + gap)
		local box = plate(page, px, gy + 24, size, 88, if unit then function()
			open(unit.ClassId, px, gy + 24, size)
		end else nil, { Name = "Slot" .. slot, BackgroundColor3 = if unit then LIT else PLATE })
		text(box, if unit then className(unit.ClassId) else "비어 있음", 4, 24, size - 8, 40, { Font = BLACK, TextSize = 17, TextColor3 = if unit then BONE else MUTED, TextXAlignment = CENTER })
	end
	if #ui.units >= PartyDefinitions.PARTY_SIZE then
		text(page, "다른 유닛을 넣으려면 먼저 한 명을 빼세요.", X, gy + 122, 4 * (size + gap), 22, { TextSize = 14, TextColor3 = MUTED })
	end

	local sx = X + 4 * (size + gap) + 16
	options.Side(sx, gy, X + W - sx)
	if ui.menu then
		unitMenu(ui, page, inParty[ui.menu.ClassId] == true, canUse[ui.menu.ClassId] == true, options)
	end
end

return PartyPicker
