--!strict
--[[
	UnitInfo — 유닛 정보 화면(2026-12-19 사용자: "유닛 배치를 할 때 선택한 유닛의 정보를 볼 수 있게"). TowerUi 오른쪽 자리에 그린다.

	왼쪽   고정 능력(직업마다 정해진 값 — 장비는 탑 안에서 안 듣는다)
	오른쪽  스킬(그림 · 한 줄 정보 · 설명) → 패시브 → 전용 상태. 길면 굴린다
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
local PartyDefinitions = require(Shared.PartyDefinitions)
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
	local parts = { BattleSkills.RangeLabel(skill) }
	local shape = BattleSkills.ShapeText(skill)
	if shape ~= "" then
		table.insert(parts, shape)
	end
	if skill.Damage > 0 then
		table.insert(parts, "피해 " .. skill.Damage)
	end
	local stamina = GridBattle.BaseStamina(classId, skill)
	if stamina > 0 then
		table.insert(parts, "스테미나 " .. stamina)
	end
	if (skill.Cooldown or 0) > 0 then
		table.insert(parts, string.format("재사용 %d턴", skill.Cooldown))
	end
	return table.concat(parts, "  ·  ")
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
	text(page, string.format("코스트 %d", PartyDefinitions.Cost(classId) or 0), x, y + 38, 90, 22, { TextSize = 15, Font = BOLD, TextColor3 = GOLD })
	text(page, class.Role, x + 84, y + 38, 300, 22, { TextSize = 15, TextColor3 = MUTED })
	text(page, class.Description, x, y + 62, w, 40, { TextSize = 16, TextWrapped = true, TextYAlignment = TOP })

	local top = y + 112
	local sheet, at = Gear.Sheet(classId), top
	local function stat(name: string, value: number)
		text(page, name, x, at, 130, 24, { TextSize = 15 })
		text(page, tostring(value), x + STATS_W - 70, at, 70, 24, { TextSize = 17, TextColor3 = BONE, Font = BLACK, TextXAlignment = RIGHT })
		InkUi.Line(page, x, at + 26, STATS_W, 1, BONE, 0.85)
		at += 31
	end
	stat("최대 체력", sheet.Health)
	stat("무기 공격력", sheet.Power)
	for _, id in StatDefinitions.Order do
		stat((StatDefinitions.Get(id) :: any).Name, sheet.Stats[id])
	end

	local lx = x + STATS_W + 28
	local lw = w - STATS_W - 28
	local list = InkUi.Scroller(page, lx, top, lw, y + h - top)
	list.Name = "InfoList"
	local iw, py = lw - 18, 0
	local function section(title: string)
		py += if py > 0 then 14 else 0
		text(list, title, 0, py, iw, 22, { Font = BLACK, TextSize = 17, TextColor3 = GOLD })
		InkUi.Line(list, 0, py + 26, iw, 1, BONE, 0.7)
		py += 36
	end

	local function row(skill: any)
		local art = UiSkin.SkillArt[skill.Id]
		local left = 0
		if art and art ~= "" then
			local paper = InkUi.Make("Frame", { Position = UDim2.fromOffset(0, py), Size = UDim2.fromOffset(ART, ART), BackgroundColor3 = InkUi.PAPER }, list)
			InkUi.Make("ImageLabel", { Image = art, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Crop }, paper)
			left = ART + 16
		end
		text(list, skill.Name, left, py, iw - left, 22, { Font = BLACK, TextSize = 17, TextColor3 = BONE })
		text(list, skillLine(classId, skill), left, py + 24, iw - left, 20, { TextSize = 13, TextColor3 = MUTED })
		local bottom = describe(list, skill.Description or "", left, py + 50, iw - left)
		py = math.max(bottom, if left > 0 then py + ART else 0) + 16
	end
	section("스킬")
	for _, skill in BattleSkills.ForClass(classId) do
		row(skill)
	end
	local upgrades = {}
	for _, skill in BattleSkills.Upgrades() do
		if skill.ClassId == classId then
			table.insert(upgrades, skill)
		end
	end
	if #upgrades > 0 then
		section("조건이 맞으면 열리는 스킬")
		for _, skill in upgrades do
			row(skill)
		end
	end
	local kit = ClassPassives.Get(classId)
	if kit then
		section("패시브")
		for _, passive in kit.Passives do
			text(list, passive.Name, 0, py, iw, 22, { Font = BLACK, TextSize = 16, TextColor3 = BONE })
			py = describe(list, passive.Description, 0, py + 26, iw) + 12
		end
		section("전용 상태")
		for _, id in kit.StatusKeywords do
			local word = Keywords.Get(id) :: any
			if word then
				text(list, word.Name, 0, py, iw, 22, { Font = BLACK, TextSize = 16, TextColor3 = if word.Color then Color3.fromHex(word.Color) else GOLD })
				py = describe(list, word.Description, 0, py + 26, iw) + 12
			end
		end
	end
	list.CanvasSize = UDim2.fromOffset(0, py)
end

return UnitInfo
