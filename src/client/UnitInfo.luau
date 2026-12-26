--!strict
--[[
	UnitInfo — 유닛 정보 화면(2026-12-19 사용자: "유닛 배치를 할 때 선택한 유닛의 정보를 볼 수 있게"). TowerUi 오른쪽 자리에 그린다.

	왼쪽   고정 능력(직업마다 정해진 값 — 장비는 탑 안에서 안 듣는다)
	오른쪽  탭: 스킬 / 특수·강화 스킬 / 패시브 / 전용 상태. 길면 굴린다
	        강화 = 조건이 차면 따로 열리는 스킬(BattleSkills.Upgrades), 특수 = 원래 스킬 자리를 갈아 끼우는 스킬(Focus·DuelistDefense)
	글은 전부 공용 정의(BattleSkills·ClassPassives·Keywords)에서 읽는다. 여기 따로 적는 설명은 없다.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local BattleSkills = require(Shared.BattleSkills)
local CharacterDefinitions = require(Shared.CharacterDefinitions)
local ClassPassives = require(Shared.ClassPassives)
local Gear = require(Shared.Gear)
local GridBattle = require(Shared.GridBattle)
local Keywords = require(Shared.Keywords)
local StatDefinitions = require(Shared.StatDefinitions)

local BattleHud = require(script.Parent.BattleHud)
local InkUi = require(script.Parent.InkUi)
local UiSkin = require(script.Parent.UiSkin)

local text = InkUi.Text
local BONE, BODY, MUTED, GOLD = InkUi.BONE, InkUi.BODY, InkUi.MUTED, InkUi.GOLD
local BLACK, BOLD, MEDIUM = Enum.Font.GothamBlack, Enum.Font.GothamBold, Enum.Font.GothamMedium
local RIGHT, TOP = Enum.TextXAlignment.Right, Enum.TextYAlignment.Top

local STATS_W, ART, SIZE, LINE = 214, 84, 15, 19

local UnitInfo = {}

-- 설명 글을 (x, y) 부터 w 너비로 풀어 적고 끝난 자리를 돌려준다
local function describe(parent: Instance, content: string, x: number, y: number, w: number): number
	for _, row in BattleHud.ParseDescription(content) do
		local left = x + row.Level * 16
		if row.Bullet then
			text(parent, "-", left, y, 12, LINE, { TextSize = SIZE, TextColor3 = if row.Level > 0 then MUTED else GOLD, Font = BOLD })
			left += 14
		end
		local font = if row.Head then BOLD else MEDIUM
		local wrapped, lines = InkUi.Wrap(row.Text, x + w - left, SIZE, font)
		text(parent, BattleHud.Markup(wrapped), left, y, x + w - left, lines * LINE, { TextSize = SIZE, Font = font, RichText = true, TextYAlignment = TOP, TextColor3 = if row.Head then BONE else BODY })
		y += lines * LINE + 4
	end
	return y
end

local function skillLine(classId: string, skill: any): string
	local parts = { BattleSkills.RangeLabel(skill), if skill.Id == "Throw" then "던진 병의 속성" else BattleSkills.ATTR_NAMES[BattleSkills.AttrOf(skill)] .. " 속성" }
	if skill.Damage > 0 then
		table.insert(parts, "피해량: " .. BattleSkills.DamageText(skill))
	end
	local stamina = GridBattle.BaseStamina(classId, skill)
	if stamina > 0 then
		table.insert(parts, "소모 스테미나: " .. stamina)
	end
	if (skill.Cooldown or 0) > 0 then
		table.insert(parts, string.format("쿨타임: %d턴", skill.Cooldown))
	end
	return table.concat(parts, " · ")
end

-- (x, y, w, h) 자리에 그린다. buttons = { { 이름, 누르면 } } 오른쪽 위부터 왼쪽으로
function UnitInfo.Render(page: Instance, classId: string, x: number, y: number, w: number, h: number, buttons: { { any } })
	local class = CharacterDefinitions.Get(classId)
	local right = x + w
	for _, entry in buttons do
		InkUi.Button(page, entry[1], right - 104, y, 104, 32, entry[2], { Name = "Info_" .. entry[1], TextSize = 14 })
		right -= 114
	end
	text(page, class.Name, x, y - 6, right - x, 42, { Font = BLACK, TextSize = 32, TextColor3 = BONE })
	text(page, class.Role, x, y + 38, 384, 22, { TextSize = 15, TextColor3 = MUTED })
	text(page, class.Description, x, y + 62, w, 40, { TextSize = 16, TextWrapped = true, TextYAlignment = TOP })

	local top = y + 112
	local sheet, at = Gear.Sheet(classId), top
	local function stat(name: string, value: number)
		text(page, name, x, at, 130, 24, { TextSize = 15 })
		text(page, tostring(value), x + STATS_W - 70, at, 70, 24, { TextSize = 17, TextColor3 = BONE, Font = BLACK, TextXAlignment = RIGHT })
		InkUi.Line(page, x, at + 26, STATS_W, 1, BONE, 0.85)
		at += 31
	end
	stat("최대 체력:", sheet.Health)
	stat("무기 공격력:", sheet.Power)
	for _, id in StatDefinitions.Order do
		stat((StatDefinitions.Get(id) :: any).Name, sheet.Stats[id])
	end

	local lx = x + STATS_W + 28
	local lw = w - STATS_W - 28
	local iw, py = lw - 18, 0
	local body = InkUi.Make("Frame", { Name = "InfoBody", BackgroundTransparency = 1, Position = UDim2.fromOffset(lx, top), Size = UDim2.fromOffset(lw, y + h - top) }, page)
	local list: ScrollingFrame

	local function section(title: string, note: string)
		py += if py > 0 then 14 else 0
		text(list, title, 0, py, 110, 22, { Font = BLACK, TextSize = 17, TextColor3 = GOLD })
		text(list, note, 110, py + 2, iw - 110, 20, { TextSize = 13, TextColor3 = MUTED, TextXAlignment = RIGHT })
		InkUi.Line(list, 0, py + 26, iw, 1, BONE, 0.7)
		py += 36
	end
	local function rows(skills: { any })
		for _, skill in skills do
			local art = UiSkin.SkillArt[skill.Id]
			local left = 0
			if art and art ~= "" then
				local paper = InkUi.Make("Frame", { Position = UDim2.fromOffset(0, py), Size = UDim2.fromOffset(ART, ART), BackgroundColor3 = InkUi.PAPER }, list)
				InkUi.Make("ImageLabel", { Image = art, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Crop }, paper)
				left = ART + 16
			end
			text(list, skill.Name, left, py, iw - left, 22, { Name = "Skill_" .. skill.Id, Font = BLACK, TextSize = 17, TextColor3 = BONE })
			text(list, skillLine(classId, skill), left, py + 24, iw - left, 20, { TextSize = 13, TextColor3 = MUTED })
			-- 범위는 칸 그림으로(단계·모션마다 한 장)
			local areas, ax = BattleSkills.Areas(skill), left
			local cell = if #areas > 3 then 10 else 13
			for _, area in areas do
				local _, wide = InkUi.Area(list, area.Rows, ax, py + 50, cell, 2, area.Ally)
				ax += wide + 14
			end
			local bottom = describe(list, skill.Description or "", left, py + 50 + 3 * (cell + 2) + 8, iw - left)
			py = math.max(bottom, if left > 0 then py + ART else 0) + 16
		end
	end
	local function words(entries: { any })
		for _, entry in entries do
			text(list, entry.Name, 0, py, iw, 22, { Font = BLACK, TextSize = 16, TextColor3 = if entry.Color then Color3.fromHex(entry.Color) else BONE })
			py = describe(list, entry.Description, 0, py + 26, iw) + 12
		end
	end

	local function mine(...: { any }): { any }
		local out = {}
		for _, skills in { ... } do
			for _, skill in skills do
				if skill.ClassId == classId then
					table.insert(out, skill)
				end
			end
		end
		return out
	end
	local upgrades, swaps = mine(BattleSkills.Upgrades()), mine(BattleSkills.Focus(), BattleSkills.DuelistDefense())
	local kit = ClassPassives.Get(classId)
	local states = {}
	for _, id in if kit then kit.StatusKeywords else {} do
		table.insert(states, Keywords.Get(id))
	end

	-- 탭: 굴려야만 보이던 것을 이름으로 드러낸다. 그 유닛에 없는 탭은 흐리다
	local tabs: { { any } } = {
		{ "스킬", true, function()
			text(list, "붉은 칸: 적   금색 칸: 아군   흰 점: 대상(아군 칸이면 자신)", 0, 0, iw, 20, { TextSize = 13, TextColor3 = MUTED })
			py = 28
			rows(BattleSkills.ForClass(classId))
		end },
		{ "특수·강화 스킬", #upgrades + #swaps > 0, function()
			if #upgrades > 0 then
				section("강화 스킬", "턴에 구애받지 않는 별개의 스킬로, 조건 만족시 패에 들어옵니다.")
				rows(upgrades)
			end
			if #swaps > 0 then
				section("특수 스킬", "턴에 구애받지 않는 별개의 스킬로, 조건 만족시 패에 들어옵니다.")
				rows(swaps)
			end
		end },
		{ "패시브", kit ~= nil, function()
			words(kit.Passives)
		end },
		{ "전용 상태", #states > 0, function()
			words(states)
		end },
	}
	local function show(picked: number)
		body:ClearAllChildren()
		local tw = (lw - 8 * (#tabs - 1)) / #tabs
		for index, tab in tabs do
			local on = index == picked
			InkUi.Button(body, tab[1], (index - 1) * (tw + 8), 0, tw, 34, if tab[2] and not on then function()
				show(index)
			end else nil, { Name = "InfoTab" .. index, TextSize = 14, BackgroundColor3 = if on then BONE else InkUi.PLATE, TextColor3 = if on then InkUi.INK elseif tab[2] then BONE else MUTED })
		end
		list = InkUi.Scroller(body, 0, 48, lw, y + h - top - 48)
		list.Name = "InfoList"
		py = 0
		tabs[picked][3]()
		list.CanvasSize = UDim2.fromOffset(0, py)
	end
	show(1)
end

return UnitInfo
