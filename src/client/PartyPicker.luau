--!strict
--[[
	PartyPicker — 직업 표와 자리 판에서 유닛을 누르고, 넣고, 옮기고, 빼는 화면. 탑(TowerUi)과 필드 편성(FormationUi)이 같이 쓴다. 2027-01-02.
	ui = 부른 화면의 상태. 여기서 읽고 고치는 것:
	  units { {ClassId,X,Y} } 지금 편성   placing 놓을 칸을 고르는 중인 유닛   menu 누른 유닛의 할 일 목록 { ClassId, X, Y, W }   info 정보를 볼 유닛
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local BattleGrid = require(Shared.BattleGrid)
local CharacterDefinitions = require(Shared.CharacterDefinitions)
local PartyBalance = require(Shared.PartyBalance)
local PartyDefinitions = require(Shared.PartyDefinitions)

local InkUi = require(script.Parent.InkUi)

local text, button, plate = InkUi.Text, InkUi.Button, InkUi.Plate
local BONE, MUTED, RED, INK, PLATE, LIT = InkUi.BONE, InkUi.MUTED, InkUi.RED, InkUi.INK, InkUi.PLATE, InkUi.LIT
local BLACK = Enum.Font.GothamBlack
local CENTER, RIGHT, TOP = Enum.TextXAlignment.Center, Enum.TextXAlignment.Right, Enum.TextYAlignment.Top

local PartyPicker = {}

export type Options = {
	X: number,
	Top: number,
	W: number,
	Unlocked: { string }, -- 쓸 수 있는 직업(주인공은 늘)
	Redraw: () -> (),
	Note: ((classId: string) -> (string, Color3?))?, -- 직업 칸 아랫줄(없으면 역할군)
	Entries: ((classId: string) -> { { any } })?, -- 할 일 목록에 더 넣을 줄 { 글, 할 일 }
	Side: (x: number, y: number, w: number) -> (), -- 자리 판 오른쪽(놓을 칸을 고르는 동안은 안 부른다)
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

local function unitAt(ui: any, x: number, y: number): any
	for _, unit in ui.units do
		if unit.X == x and unit.Y == y then
			return unit
		end
	end
	return nil
end

-- 고른 유닛을 (x, y) 에 놓는다. 파티에 있으면 옮기고(있던 유닛과 자리를 바꾼다), 없으면 빈칸에 넣거나 거기 있던 유닛과 바꾼다
local function put(ui: any, classId: string, x: number, y: number)
	local there, mine = unitAt(ui, x, y), nil
	for _, unit in ui.units do
		if unit.ClassId == classId then
			mine = unit
		end
	end
	if mine then
		if there then
			there.X, there.Y = mine.X, mine.Y
		end
		mine.X, mine.Y = x, y
	elseif there then
		there.ClassId = classId
	elseif #ui.units < PartyDefinitions.PARTY_SIZE then
		table.insert(ui.units, { ClassId = classId, X = x, Y = y })
	end
	ui.placing = nil
end

-- 누른 유닛 옆에 뜨는 할 일 목록
local function unitMenu(ui: any, page: Instance, inParty: boolean, free: boolean, options: Options)
	local menu = ui.menu
	local entries = {}
	local function add(label: string, act: () -> ())
		table.insert(entries, { label, function()
			ui.menu = nil
			act()
			options.Redraw()
		end })
	end
	if free then
		add(if inParty then "옮기기" else "배치", function()
			ui.placing = menu.ClassId
		end)
	end
	if inParty then
		add("빼기", function()
			for index, unit in ui.units do
				if unit.ClassId == menu.ClassId then
					table.remove(ui.units, index)
					break
				end
			end
		end)
	end
	add("정보 보기", function()
		ui.info = menu.ClassId
	end)
	for _, more in if free and options.Entries then options.Entries(menu.ClassId) else {} do
		add(more[1], more[2])
	end
	add("닫기", function() end)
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
		ui.placing = nil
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

	-- 자리: 왼쪽이 뒤, 오른쪽이 적 쪽(전투 화면과 같은 방향)
	local gy, size, gap = top + 214, 88, 6
	local gw = BattleGrid.DEFAULT_WIDTH * (size + gap) - gap
	text(page, "뒤", X, gy, 60, 20, { TextSize = 14, TextColor3 = MUTED })
	text(page, "앞", X + gw - 60, gy, 60, 20, { TextSize = 14, TextColor3 = MUTED, TextXAlignment = RIGHT })
	local placing = ui.placing
	local full = placing ~= nil and not inParty[placing] and #ui.units >= PartyDefinitions.PARTY_SIZE -- 꽉 찼으면 있는 유닛과만 바꾼다
	for x = 1, BattleGrid.DEFAULT_WIDTH do
		for y = 1, BattleGrid.DEFAULT_HEIGHT do
			local unit = unitAt(ui, x, y)
			local px, py = X + (BattleGrid.DEFAULT_WIDTH - x) * (size + gap), gy + 24 + (y - 1) * (size + gap)
			local can = placing ~= nil and (unit ~= nil or not full)
			local cell = button(page, if unit then className(unit.ClassId) else "", px, py, size, size, if can then function()
				put(ui, placing :: string, x, y)
				options.Redraw()
			end elseif unit and not placing then function()
				open(unit.ClassId, px, py, size)
			end else nil, { Name = string.format("Cell%d_%d", x, y), TextSize = 14, TextWrapped = true, TextColor3 = BONE, BackgroundColor3 = if unit then LIT else PLATE })
			if can then
				local stroke = cell:FindFirstChildOfClass("UIStroke") :: UIStroke
				stroke.Color, stroke.Transparency = RED, 0
			end
		end
	end

	local sx = X + gw + 24
	local sw = X + W - sx
	if placing then
		text(page, className(placing), sx, gy + 24, sw, 34, { Font = BLACK, TextSize = 24, TextColor3 = BONE })
		text(page, if full then "파티가 꽉 찼습니다. 바꿀 유닛을 고르세요." else "놓을 칸을 고르세요.", sx, gy + 62, sw, 48, { TextSize = 16, TextWrapped = true, TextYAlignment = TOP })
		button(page, "그만두기", sx, gy + 118, sw, 44, function()
			ui.placing = nil
			options.Redraw()
		end, { Name = "StopPlacing" })
	else
		options.Side(sx, gy, sw)
	end
	if ui.menu then
		unitMenu(ui, page, inParty[ui.menu.ClassId] == true, canUse[ui.menu.ClassId] == true, options)
	end
end

return PartyPicker
