--!strict
--[[
	UiSkin — 전투 UI 그림 번호표(2026-12-04 사용자 "UI 나중에 이미지 넣을거니까 유동성 있게").

	그림을 바꾸려면 여기 번호만 바꾼다: 이름 = "rbxassetid://번호". 비어 있으면 그림 없이 색과 글자로 나온다.
	지금 그림은 tools/ui/draw_ui.py 로 그린 임시본(목판화). 같은 이름·비율로 그려 끼우면 그대로 맞는다.

	이 표에 이름을 새로 적으면 BattleHud·PartyHud 에서 Name 이 같은 네모 판(Frame)에도 그 그림이 깔린다
	(Slice 에 같은 이름으로 늘어나지 않을 가운데 네모를 적으면 9칸 늘리기).
]]

local BossIcons = require(script.Parent.BossIcons)

local UiSkin = {}

UiSkin.Images = {
	BossPage = "rbxassetid://117235529842060", -- 보스 낱장 바탕 560×640
	Dock = "rbxassetid://117235529842060", -- 전투 아래 판 · 순서 띠(보스 낱장과 같은 종이, 9칸 늘리기)
	SkillTip = "rbxassetid://117235529842060", -- 스킬 말풍선
	EffectTip = "rbxassetid://117235529842060", -- 상태이상 말풍선
	GlossBox = "rbxassetid://117235529842060", -- 말풍선 옆 낱말 풀이
	BossPlate_Callisto = "rbxassetid://135005090570650", -- 보스 삽화 420×420
	BossPlate_Debug = "rbxassetid://134004383786006",
	BossTitle_Callisto = "rbxassetid://130169044933458", -- 보스 이름 264×70
	BossTitle_Debug = "rbxassetid://81652248326429", -- 196×70
	TurnStart = "rbxassetid://137701092881195", -- 턴 시작 도장 240×72
	Brush = "rbxassetid://101779869946492", -- 고른 낱말 밑 붓줄(흰색 — 게임에서 물들인다)
} :: { [string]: string }

local PAPER = Rect.new(24, 24, 872, 1000)
UiSkin.Slice = { Dock = PAPER, SkillTip = PAPER, GlossBox = PAPER, EffectTip = PAPER } :: { [string]: Rect }

-- 번호가 적혀 있나
function UiSkin.Has(name: string?): boolean
	local id = name and UiSkin.Images[name]
	return id ~= nil and id ~= ""
end

-- 그림을 깐다(바탕색은 숨김). 번호가 없으면 아무것도 안 하고 false
function UiSkin.Set(image: ImageLabel | ImageButton, name: string): boolean
	if not UiSkin.Has(name) then
		return false
	end
	local label = image :: ImageLabel
	label.Image = UiSkin.Images[name]
	label.BackgroundTransparency = 1
	local slice = UiSkin.Slice[name]
	if slice then
		label.ScaleType = Enum.ScaleType.Slice
		label.SliceCenter = slice
	end
	return true
end

-- 보스 기술·패시브·기믹 아이콘. Images 에 ["Icon_<이름>"] 이 있으면 그 그림, 없으면 BossIcons 한 장에서 잘라 쓴다
function UiSkin.Icon(image: ImageLabel, key: string): boolean
	if UiSkin.Set(image, "Icon_" .. key) then
		return true
	end
	local n = BossIcons.Index[key]
	if not n or BossIcons.Sheet == "" then
		return false
	end
	local cell = BossIcons.Cell
	image.Image = BossIcons.Sheet
	image.ImageRectSize = Vector2.new(cell, cell)
	image.ImageRectOffset = Vector2.new(n % BossIcons.Cols, n // BossIcons.Cols) * cell
	return true
end

return UiSkin
