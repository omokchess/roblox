--!strict
--[[
	UiSkin — 전투 UI 그림 번호표(2026-12-04 사용자 "UI 나중에 이미지 넣을거니까 유동성 있게").

	그림을 바꾸려면 여기 번호만 바꾼다: 이름 = "rbxassetid://번호". 비어 있으면 그림 없이 색과 글자로 나온다.
	지금 그림은 tools/ui/draw_ui.py 로 그린 임시본(목판화). 같은 이름·비율로 그려 끼우면 그대로 맞는다.

	이 표에 이름을 새로 적으면 BattleHud·PartyHud 에서 Name 이 같은 네모 판(Frame)에도 그 그림이 깔린다
	(Slice 에 같은 이름으로 적으면 9칸 늘리기).
]]

local BossIcons = require(script.Parent.BossIcons)

local UiSkin = {}

UiSkin.Images = {
	BossPage = "rbxassetid://128815764575340", -- 보스 설명 창 바탕: 나무 간판 780×900
	Dock = "rbxassetid://85085079873185", -- 크기가 변하는 판의 나무 무늬(아래 Tile): 전투 아래 판
	BossTop = "rbxassetid://85085079873185", -- 보스 체력바 바탕
	OrderSign = "rbxassetid://123540998978782", -- 행동 순서: 화살표 표지판, 높이 48
	WordTip = "rbxassetid://85085079873185", -- 낱말 설명 장
	SignRim = "rbxassetid://85075619939165", -- 판 테두리·네 모서리 못(9칸 늘리기)
	SkillTip = "rbxassetid://85085079873185", -- 스킬 말풍선
	GlossBox = "rbxassetid://85085079873185", -- 말풍선 옆 낱말 풀이
	BossPlate_Callisto = "rbxassetid://135005090570650", -- 보스 삽화 420×420
	BossPlate_Debug = "rbxassetid://134004383786006",
	BossTitle_Callisto = "rbxassetid://130169044933458", -- 보스 이름 264×70
	BossTitle_Debug = "rbxassetid://81652248326429", -- 196×70
	TurnStart = "rbxassetid://137701092881195", -- 턴 시작 도장 240×72
	Brush = "rbxassetid://101779869946492", -- 고른 낱말 밑 붓줄(흰색 — 게임에서 물들인다)
} :: { [string]: string }

-- 9칸 늘리기: { 늘어날 가운데 네모(그림 픽셀), 그림 1픽셀이 화면에서 차지하는 크기 }
UiSkin.Slice = {
	OrderSign = { Rect.new(60, 40, 380, 104), 1 / 3 },
	SignRim = { Rect.new(48, 48, 240, 240), 1 / 3 },
} :: { [string]: { any } }

--[[
	크기가 글 길이·스킬 수에 따라 변하는 판(2026-12-05 사용자: 늘린 그림이 깨져 보임).
	나무 무늬(512×208, 널 4장)를 늘리지 않고 이어 붙이고, 테두리·못(SignRim)은 위에 한 겹 얹는다(자식 "Rim").
	그래서 이 판들에는 여백·줄 세우기(UIPadding·UIListLayout)를 바로 달지 말고 한 겹 안쪽 Frame 에 단다.
	자기 그림으로 바꾸면 여기서 이름을 빼면 된다(그러면 그림 한 장을 그대로 깐다).
]]
UiSkin.Tile = { Dock = true, SkillTip = true, GlossBox = true, BossTop = true, WordTip = true } :: { [string]: boolean }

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
	if UiSkin.Tile[name] then
		label.ScaleType = Enum.ScaleType.Tile
		label.TileSize = UDim2.fromOffset(512, 208)
		if UiSkin.Has("SignRim") and not label:FindFirstChild("Rim") then
			local rim = Instance.new("ImageLabel")
			rim.Name = "Rim"
			rim.Size = UDim2.fromScale(1, 1)
			rim.ZIndex = label.ZIndex
			UiSkin.Set(rim, "SignRim")
			rim.Parent = label
		end
		return true
	end
	local slice = UiSkin.Slice[name]
	if slice then
		label.ScaleType = Enum.ScaleType.Slice
		label.SliceCenter = slice[1]
		label.SliceScale = slice[2]
	end
	return true
end

-- 보스 기술·패시브·기믹 아이콘. Images 에 ["Icon_<이름>"] 이 있으면 그 그림, 없으면 BossIcons 한 장에서 잘라 쓴다
function UiSkin.Icon(image: ImageLabel, key: string): boolean
	if UiSkin.Set(image, "Icon_" .. key) then
		return true
	end
	local n = BossIcons.Index[key]
	local sheet = if n and n >= 64 then BossIcons.Status else BossIcons.Sheet
	if not n or sheet == "" then
		return false
	end
	n %= 64
	local cell = BossIcons.Cell
	image.Image = sheet
	image.ImageRectSize = Vector2.new(cell, cell)
	image.ImageRectOffset = Vector2.new(n % BossIcons.Cols, n // BossIcons.Cols) * cell
	return true
end

return UiSkin
