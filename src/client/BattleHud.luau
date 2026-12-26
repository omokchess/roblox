--!strict
--[[
	BattleHud — 전투 화면에서 손에 닿는 UI. (2026-09-29)
	  스킬 슬롯(단축키 1~6) · 공격 버튼(Space) · 태세(Q) · 나가기 · 체력/스테미나 · 상태 줄 · 기록 줄
	  스킬 설명 말풍선 · QTE 판 · 판정 글자

	사용자 요청: "버튼들이 다 너무 작고, 버튼 홀딩 했을 때 보이는 설명이 칸에 비해 너무 길거나 줄바꿈이 많아서
	읽기 힘들어. AI티 나지 않게 여러 게임 UI 레퍼런스를 찾아본 후에 UI를 만들어줘."

	참고한 것
	  - Darkest Dungeon · Slay the Spire: 스킬 칸 모서리에 단축키, 설명은 **고정 폭**, 키워드 풀이는 옆에 따로 상자
	  - 툴팁 글 쓰기(Infinite Crisis 툴팁 문서, "tooltips in tooltips"): 폭을 고정하고 글머리 목록은 매단 들여쓰기,
	    숫자·키워드만 색으로 튀게, 넘치면 높이를 잘라 스크롤
	  - Helldivers 2 스트라타젬: 방향 입력은 글자가 아니라 **키캡 줄**, 지금 누를 것만 밝게
	  - Clair Obscur: Expedition 33: 타이밍은 줄어드는 고리, 결과는 가운데에 크게 한 번
	모양: 둥근 알약·그라데이션 대신 먹빛 판 + 뼛빛 1px 선 + 모서리 꺾쇠, 각진 모서리.

	판정·서버 통신은 BattleClient 가 한다. 여기는 그리기와 클릭·마우스 올림만.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local BattleSkills = require(ReplicatedStorage.Shared.BattleSkills)
local EnemyDefinitions = require(ReplicatedStorage.Shared.EnemyDefinitions)
local GridBattle = require(ReplicatedStorage.Shared.GridBattle)
local Keywords = require(ReplicatedStorage.Shared.Keywords)
local QteDefinitions = require(ReplicatedStorage.Shared.QteDefinitions)

local BossBar = require(script.Parent.BossBar)
local BossPage = require(script.Parent.BossPage)
local InkUi = require(script.Parent.InkUi)
local WordTip = require(script.Parent.WordTip)
local UiSkin = require(script.Parent.UiSkin)

local BattleHud = {}
BattleHud.__index = BattleHud

-- 먹빛 판 · 뼛빛 선
local INK = Color3.fromRGB(21, 17, 15)
local INK_2 = Color3.fromRGB(28, 26, 31)
local BONE = Color3.fromRGB(235, 226, 205)
local BODY = Color3.fromRGB(204, 196, 182)
local MUTED = Color3.fromRGB(146, 138, 124)
local CRIMSON = Color3.fromRGB(200, 58, 50)
local GOLD = Color3.fromRGB(236, 186, 78)
local STEEL = Color3.fromRGB(128, 160, 196)
local TEAL = Color3.fromRGB(86, 214, 172)
local RED = Color3.fromRGB(216, 57, 44)
local STAMINA = Color3.fromRGB(206, 214, 110)

local SLOT_W, SLOT_H, SLOT_GAP = 132, 88, 8
local ACTION_W = 200
local TIP_W, GLOSS_W = 480, 320
local QTE_W, QTE_H = 580, 250
-- 3연타 QTE 의 반대 방향 비트 색
local REVERSE = Color3.fromRGB(190, 110, 255)
-- 고리 QTE 에서 반지름 1 이 몇 px 인가
local RING_R = 72

local KIND = {
	Class = { Label = "직업 스킬", Color = CRIMSON },
	Upgrade = { Label = "강화", Color = GOLD },
	Common = { Label = "공용", Color = STEEL },
}
local KEYWORD_KIND = { Buff = "버프", Debuff = "디버프", Status = "상태이상", Resource = "자원", Neutral = "중립" }
local DIRECTION_GLYPH = { Up = "▲", Right = "▶", Down = "▼", Left = "◀" }

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	-- UiSkin 에 같은 이름의 그림이 적혀 있으면 네모 판을 그 그림으로
	local skin = class == "Frame" and UiSkin.Has(props.Name)
	local instance = Instance.new(if skin then "ImageLabel" else class)
	for key, value in props do
		(instance :: any)[key] = value
	end
	if skin then
		UiSkin.Set(instance :: any, props.Name)
	end
	if parent then
		instance.Parent = parent
	end
	return instance
end

local function stroke(parent: Instance, color: Color3, transparency: number?, thickness: number?): UIStroke
	return make("UIStroke", {
		Color = color,
		Transparency = transparency or 0,
		Thickness = thickness or 1,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	}, parent)
end

-- 모서리 꺾쇠: 네 귀퉁이 바깥으로 3px 나간 ㄱ자
local function brackets(parent: Instance, color: Color3, len: number)
	for _, c in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
		local at = UDim2.new(c.X, (c.X * 2 - 1) * 3, c.Y, (c.Y * 2 - 1) * 3)
		for _, size in { UDim2.fromOffset(len, 2), UDim2.fromOffset(2, len) } do
			make("Frame", { AnchorPoint = c, Position = at, Size = size, BackgroundColor3 = color, BorderSizePixel = 0 }, parent)
		end
	end
end

local function keycap(parent: Instance, text: string, w: number, h: number, textSize: number): TextLabel
	local cap = make("TextLabel", {
		Size = UDim2.fromOffset(w, h),
		BackgroundColor3 = INK_2,
		BorderSizePixel = 0,
		Text = text,
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = textSize,
	}, parent)
	stroke(cap, BONE, 0.45)
	-- 아랫단 그늘(눌리는 키처럼)
	make("Frame", {
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, 3),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.45,
		BorderSizePixel = 0,
	}, cap)
	return cap
end

local function hex(c: Color3): string
	return string.format("#%02x%02x%02x", math.floor(c.R * 255 + 0.5), math.floor(c.G * 255 + 0.5), math.floor(c.B * 255 + 0.5))
end

local function escape(s: string): string
	return (s:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"))
end

--[[
	설명 글 → RichText. `[낱말]` 은 괄호를 떼고 키워드 색으로, 숫자(+10%, 3 …)는 밝게 굵게.
	숫자는 괄호 바깥에서만 칠한다(키워드 이름을 깨지 않게).
]]
local NUMBER = '<font color="#fff2d2"><b>%0</b></font>'
function BattleHud.Markup(text: string): string
	local out = {}
	local last = 1
	local function numbers(s: string): string
		return (escape(s):gsub("[%+%-]?%d+%%?", NUMBER):gsub('−(<font color="#%x+"><b>)', "%1−"))
	end
	-- `기술 이름` 은 기호를 빼고 하늘색 굵은 글씨로
	local function plain(s: string)
		local from = 1
		for start, name, stop in s:gmatch("()`([^`]+)`()") do
			table.insert(out, numbers(s:sub(from, (start :: any) - 1)))
			table.insert(out, string.format('<font color="#9cc4f0"><b>%s</b></font>', escape(name)))
			from = stop :: any
		end
		table.insert(out, numbers(s:sub(from)))
	end
	for start, name, stop in text:gmatch("()%[([^%]]+)%]()") do
		plain(text:sub(last, (start :: any) - 1))
		local keyword = Keywords.ByName((name:gsub("\n", " ")))
		local color = if keyword and (keyword :: any).Color then (keyword :: any).Color else hex(GOLD)
		table.insert(out, string.format('<font color="%s"><b>%s</b></font>', color, escape(name)))
		last = stop :: any
	end
	plain(text:sub(last))
	return table.concat(out)
end

export type Row = { Level: number, Text: string, Bullet: boolean, Head: boolean }

--[[
	스킬 설명을 줄 단위로 쪼갠다. "- " 글머리와 앞 칸(두 칸 = 한 단계)을 걷어 내고,
	아래에 더 깊은 줄을 거느린 줄은 소제목(Head)으로 표시한다(예: "약재 3 소모").
]]
-- 앞줄에 딸린 조건(이미 ~가 있으면 · 없으면 · 끊지 못하면): 앞줄 아래로 들여 쓴다
local CONDITION = { "^이미 ", "^[^.,:]-있으면 ", "^[^.,:]-없으면 ", "^끊지 못하면 ", "^끊으면 " }

function BattleHud.ParseDescription(text: string): { Row }
	local rows: { Row } = {}
	for line in (text .. "\n"):gmatch("(.-)\n") do
		local spaces, body = line:match("^( *)(.-)%s*$")
		if body and body ~= "" then
			local bullet = body:sub(1, 2) == "- "
			local level = math.floor(#(spaces :: string) / 2)
			local content = if bullet then body:sub(3) else body
			for _, pattern in CONDITION do
				if bullet and level == 0 and #rows > 0 and content:find(pattern) then
					level = 1
				end
			end
			-- "[이름]: 내용" 은 이름과 내용을 두 줄로
			local head, rest = content:match("^([^%[%]:]*%[[^%]]+%]): (.+)$")
			table.insert(rows, { Level = level, Text = head or content, Bullet = bullet, Head = false })
			if rest then
				table.insert(rows, { Level = level + 1, Text = rest, Bullet = true, Head = false })
			end
		end
	end
	for i, row in rows do
		local nextRow = rows[i + 1]
		row.Head = nextRow ~= nil and nextRow.Level > row.Level
	end
	return rows
end

--[[
	설명 글 → 줄들(첫 단계 글머리는 accent 색 마름모, 그 아래는 짧은 줄표, 두 칸 들여쓰기 = 한 단계).
	스킬 설명 말풍선과 보스 정보 창이 같이 쓴다(2026-10-02 사용자: 보스 스킬 설명도 플레이어 스킬 설명 양식으로).
	dim = 부서진 부위처럼 흐리게.
]]
local function describe(parent: Instance, text: string, accent: Color3, firstOrder: number?, dim: boolean?)
	for i, row in BattleHud.ParseDescription(text) do
		local line = make("Frame", {
			Size = UDim2.new(1, -6, 0, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			LayoutOrder = (firstOrder or 0) + i,
		}, parent)
		local top = if row.Level == 0 and i > 1 then 5 else 0
		local left = row.Level * 18
		if row.Bullet then
			make("TextLabel", {
				Position = UDim2.fromOffset(left, top),
				Size = UDim2.fromOffset(12, 20),
				BackgroundTransparency = 1,
				Text = "-",
				TextYAlignment = Enum.TextYAlignment.Top,
				TextColor3 = if dim or row.Level > 0 then MUTED else accent,
				Font = Enum.Font.GothamBold,
				TextSize = 17,
			}, line)
			left += 15
		end
		make("TextLabel", {
			Position = UDim2.fromOffset(left, top),
			Size = UDim2.new(1, -left, 0, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			Text = BattleHud.Markup(row.Text),
			RichText = true,
			TextWrapped = true,
			TextColor3 = if dim then MUTED elseif row.Head then BONE else BODY,
			Font = if row.Head then Enum.Font.GothamBold else Enum.Font.GothamMedium,
			TextSize = 17,
			LineHeight = 1.1,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
		}, line)
	end
end

export type Callbacks = {
	Select: (index: number) -> (),
	Attack: () -> (),
	Stance: () -> (),
	Exit: () -> (),
	-- 판 층 켜고 끄기. 바뀐 뒤 켜졌는지 돌려준다
	Layer: (name: string) -> boolean,
}

function BattleHud.new(gui: ScreenGui, callbacks: Callbacks)
	local self = setmetatable({}, BattleHud) :: any
	self.gui = gui
	self.callbacks = callbacks
	self.skills = {}
	self.slots = {}
	self.selected = 1
	self.scale = 1
	self.active = false
	self.hovered = nil
	self.tipFor = nil
	self.overTip = false
	self.stanceShown = false

	self:_buildDock()
	self:_buildTip()
	self:_buildQte()
	self:_buildCallistoExtras()
	self:_buildTop()
	-- 낱말·아이콘 설명(보스 창의 색 낱말·보스 체력바 아이콘·효과 아이콘이 같이 쓴다)
	self.words = WordTip.new(self.gui, BattleHud.Markup, function(name: string)
		return self:_word(name)
	end)
	self.bossBar = BossBar.new(self.gui, "BossBar", function()
		self:_toggleBossInfo()
	end, self.words)
	self.callistoBar = BossBar.new(self.gui, "CallistoBar", function()
		self:_toggleBossInfo()
	end, self.words)
	self.bossPage = BossPage.new(self.gui, BattleHud.Markup, self.words)

	local camera = workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(function()
			self:_rescale()
		end)
	end
	self:_rescale()
	return self
end

--=== 아래 판: 슬롯 · 공격 · 태세 · 체력 · 상태 ===--

function BattleHud:_buildDock()
	local dock = make("Frame", {
		Name = "Dock",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -18),
		Size = UDim2.fromOffset(ACTION_W, SLOT_H),
		BackgroundTransparency = 1,
		Visible = false,
	}, self.gui)
	self.dock = dock
	self.dockScale = make("UIScale", {}, dock)
	self.slotRow = make("Frame", { Name = "Slots", BackgroundTransparency = 1, Size = UDim2.new(1, -(ACTION_W + 14), 1, 0) }, dock)

	-- 공격(오른쪽 끝, Space). 고른 스킬 이름과 못 쓰는 까닭이 아래 줄에 뜬다
	local attack = make("TextButton", {
		Name = "Attack",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.fromScale(1, 1),
		Size = UDim2.fromOffset(ACTION_W, SLOT_H),
		AutoButtonColor = false,
		BackgroundColor3 = Color3.fromRGB(112, 28, 28),
		BorderSizePixel = 0,
		Text = "",
	}, dock)
	self.attackStroke = stroke(attack, Color3.fromRGB(240, 128, 108), 0.3)
	brackets(attack, BONE, 10)
	self.attackTitle = make("TextLabel", {
		Position = UDim2.fromOffset(16, 10),
		Size = UDim2.new(1, -32, 0, 32),
		BackgroundTransparency = 1,
		Text = "공격",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 28,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, attack)
	self.attackSub = make("TextLabel", {
		Position = UDim2.fromOffset(16, 44),
		Size = UDim2.new(1, -32, 0, 16),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = Color3.fromRGB(236, 190, 176),
		Font = Enum.Font.GothamMedium,
		TextSize = 13,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}, attack)
	local space = keycap(attack, "SPACE", 60, 20, 11)
	space.AnchorPoint = Vector2.new(1, 1)
	space.Position = UDim2.new(1, -10, 1, -9)
	attack.Activated:Connect(function()
		self.callbacks.Attack()
	end)
	self.attack = attack

	-- 결투사 태세(공격 버튼 위, Q)
	local stance = make("TextButton", {
		Name = "Stance",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, 0, 0, -10),
		Size = UDim2.fromOffset(ACTION_W, 32),
		AutoButtonColor = false,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.08,
		BorderSizePixel = 0,
		Text = "",
		Visible = false,
	}, dock)
	self.stanceStroke = stroke(stance, BONE, 0.6)
	self.stanceText = make("TextLabel", {
		Position = UDim2.fromOffset(12, 0),
		Size = UDim2.new(1, -46, 1, 0),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBold,
		TextSize = 14,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, stance)
	self.stanceKey = keycap(stance, "Q", 22, 20, 12)
	self.stanceKey.AnchorPoint = Vector2.new(1, 0.5)
	self.stanceKey.Position = UDim2.new(1, -8, 0.5, 0)
	stance.Activated:Connect(function()
		self.callbacks.Stance()
	end)
	self.stance = stance

	-- 슬롯 줄 위: 체력·스테미나 막대와 상태 줄
	local vitals = make("Frame", {
		Name = "Vitals",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromOffset(0, -10),
		Size = UDim2.fromOffset(200, 34),
		BackgroundTransparency = 1,
	}, dock)
	local function bar(y: number, h: number, color: Color3): (Frame, TextLabel)
		local back = make("Frame", {
			Position = UDim2.fromOffset(0, y),
			Size = UDim2.new(1, 0, 0, h),
			BackgroundColor3 = INK,
			BackgroundTransparency = 0.1,
			BorderSizePixel = 0,
		}, vitals)
		stroke(back, BONE, 0.7)
		local fill = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, BorderSizePixel = 0 }, back)
		local label = make("TextLabel", {
			Position = UDim2.fromOffset(6, 0),
			Size = UDim2.new(1, -12, 1, 0),
			BackgroundTransparency = 1,
			Text = "",
			TextColor3 = BONE,
			Font = Enum.Font.GothamBold,
			TextSize = h - 4,
			TextXAlignment = Enum.TextXAlignment.Left,
			ZIndex = 2,
		}, back)
		make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1, Transparency = 0.3, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, label)
		return fill, label
	end
	self.hpFill, self.hpText = bar(0, 18, Color3.fromRGB(150, 36, 40))
	self.staminaFill, self.staminaText = bar(22, 14, Color3.fromRGB(110, 118, 50))

	-- 효과 아이콘 줄: 체력 막대 위(2026-09-29 요청: 글씨 대신 아이콘, 누르고 있거나 모바일은 눌러서 설명)
	self.effectRow = make("Frame", {
		Name = "Effects",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromOffset(0, -52),
		Size = UDim2.fromOffset(900, 40),
		BackgroundTransparency = 1,
	}, dock)
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		VerticalAlignment = Enum.VerticalAlignment.Bottom,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, 6),
	}, self.effectRow)
	self.effectIcons = {}

end

--[[
	효과 아이콘 하나(글자 기호 + 개수, 음표는 모서리마다 기호+개수). 솔로 효과 줄(SetEffects)과 파티 아래 창(PartyHud)이 같이 쓴다.
	e = { Id, Name, Glyph, Color, Count?, Multi?, Desc }. 마우스 올림/눌림 연결은 부른 쪽이 한다.
]]
function BattleHud.EffectIcon(parent: Instance, e: any, order: number): TextButton
	local icon = make("TextButton", {
		Name = e.Id,
		Size = UDim2.fromOffset(38, 38),
		AutoButtonColor = false,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.05,
		BorderSizePixel = 0,
		Text = "",
		LayoutOrder = order,
	}, parent)
	make("TextLabel", {
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = e.Glyph,
		TextColor3 = e.Color,
		Font = Enum.Font.GothamBlack,
		TextSize = 23,
	}, icon)
	--[[ 숫자 여럿(음표): 모서리마다 기호 + 개수. BR 오른쪽 아래 · BL 왼쪽 아래 · TL 왼쪽 위.
	     기호는 제 숫자 쪽으로 조금씩 비켜 겹치되 색·테두리로 또렷하게(2026-10-04 사용자) ]]
	if e.Multi then
		local SPOT = {
			-- { 기호 자리(가운데 비율), 숫자 자리·정렬 }
			BR = { Vector2.new(0.68, 0.6), UDim2.new(1, -2, 1, 0), Vector2.new(1, 1), Enum.TextXAlignment.Right },
			BL = { Vector2.new(0.36, 0.66), UDim2.new(0, 2, 1, 0), Vector2.new(0, 1), Enum.TextXAlignment.Left },
			TL = { Vector2.new(0.5, 0.42), UDim2.new(0, 2, 0, 1), Vector2.new(0, 0), Enum.TextXAlignment.Left },
		}
		for zi, m in e.Multi do
			local spot = SPOT[m[3]]
			local g = make("TextLabel", {
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(spot[1].X, spot[1].Y),
				Size = UDim2.fromOffset(22, 22),
				BackgroundTransparency = 1,
				Text = m[1],
				TextColor3 = m[4],
				Font = Enum.Font.GothamBlack,
				TextSize = 18,
				ZIndex = 2 + zi,
			}, icon)
			make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1.2, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, g)
			local n = make("TextLabel", {
				AnchorPoint = spot[3],
				Position = spot[2],
				Size = UDim2.fromOffset(18, 13),
				BackgroundTransparency = 1,
				Text = tostring(m[2]),
				TextColor3 = m[4],
				Font = Enum.Font.GothamBlack,
				TextSize = 12,
				TextXAlignment = spot[4],
				ZIndex = 6,
			}, icon)
			make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, n)
		end
	end
	if e.Count then
		local count = make("TextLabel", {
			AnchorPoint = Vector2.new(1, 1),
			Position = UDim2.new(1, -2, 1, 0),
			Size = UDim2.fromOffset(30, 14),
			BackgroundTransparency = 1,
			Text = tostring(e.Count),
			TextColor3 = BONE,
			Font = Enum.Font.GothamBlack,
			TextSize = 12,
			TextXAlignment = Enum.TextXAlignment.Right,
			ZIndex = 2,
		}, icon)
		make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, count)
	end
	return icon
end

--[[
	걸린 효과 아이콘. effects = { { Id, Name, Glyph, Color, Count?, Desc } }.
	목록(Id·수)이 같으면 다시 찍지 않는다 — 마우스를 올린 채 스냅샷이 와도 말풍선이 꺼지지 않게.
	  PC       마우스를 올리거나 누르고 있으면 설명
	  모바일   누르면 설명이 켜지고, 다시 누르면 꺼진다
]]
function BattleHud:SetEffects(effects: { any })
	local parts = {}
	for _, e in effects do
		local multi = ""
		for _, m in e.Multi or {} do
			multi ..= "," .. tostring(m[2])
		end
		table.insert(parts, string.format("%s:%s%s", e.Id, tostring(e.Count), multi))
	end
	local sig = table.concat(parts, ";")
	self.effects = {}
	for _, e in effects do
		self.effects[e.Id] = e
	end
	if sig == self.effectSig then
		return
	end
	self.effectSig = sig
	for _, icon in self.effectIcons do
		icon:Destroy()
	end
	self.effectIcons = {}
	for order, e in effects do
		local icon = BattleHud.EffectIcon(self.effectRow, e, order)
		local id = e.Id
		icon.MouseEnter:Connect(function()
			self:_showEffect(id, icon)
		end)
		icon.MouseButton1Down:Connect(function()
			self:_showEffect(id, icon)
		end)
		icon.MouseLeave:Connect(function()
			if self.effectPinned ~= id then
				self:_hideEffect(id)
			end
		end)
		icon.Activated:Connect(function(input: InputObject?)
			-- 터치: 눌러서 켜고 다시 눌러 끈다
			if input and input.UserInputType == Enum.UserInputType.Touch then
				if self.effectPinned == id then
					self.effectPinned = nil
					self:_hideEffect(id)
				else
					self.effectPinned = id
					self:_showEffect(id, icon)
				end
			end
		end)
		self.effectIcons[order] = icon
	end
	-- 켜 둔 효과가 사라졌으면 말풍선도 끈다
	if self.effectShown and not self.effects[self.effectShown] then
		self:_hideEffect(self.effectShown)
	end
end

function BattleHud:_showEffect(id: string, icon: GuiObject)
	local e = self.effects and self.effects[id]
	if e then
		self:ShowEffectTip(e, icon)
	end
end

-- 효과(상태이상·자원) 설명 말풍선. 솔로 효과 줄과 파티 아래 창이 같이 쓴다
function BattleHud:ShowEffectTip(e: any, icon: GuiObject)
	self.effectShown = e.Id
	self.words:Show(e.Name, icon, { Color = hex(e.Color), Text = e.Desc or "" }, nil, if e.Count then tostring(e.Count) else nil)
end

function BattleHud:HideEffectTip()
	self.effectShown = nil
	self.words:Hide()
end

function BattleHud:HideSkillTipSoon(key: any)
	self:_hideTipSoon(key)
end

function BattleHud:_hideEffect(id: string)
	if self.effectShown == id then
		self.effectShown = nil
		self.words:Hide()
	end
end

-- 위: 기록 한 줄(가운데)과 나가기(오른쪽)
function BattleHud:_buildTop()
	self.log = make("TextLabel", {
		Name = "Log",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 68),
		Size = UDim2.fromOffset(0, 30),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.2,
		BorderSizePixel = 0,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamMedium,
		TextSize = 15,
		Visible = false,
	}, self.gui)
	make("UIPadding", { PaddingLeft = UDim.new(0, 16), PaddingRight = UDim.new(0, 16) }, self.log)
	make("UISizeConstraint", { MaxSize = Vector2.new(820, 30) }, self.log)

	self.exit = make("TextButton", {
		Name = "BattleExit",
		AnchorPoint = Vector2.new(1, 1),
		-- 오른쪽, 책상(화면 아래 35%) 바로 위. 오른쪽 위 구석은 행동 순서 자리(2026-12-26)
		Position = UDim2.new(1, -12, 0.65, -8),
		Size = UDim2.fromOffset(150, 38),
		AutoButtonColor = false,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.08,
		BorderSizePixel = 0,
		Text = "전투 나가기",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBold,
		TextSize = 17,
		Visible = false,
	}, self.gui)
	self.exit.Activated:Connect(function()
		self.callbacks.Exit()
	end)

	-- 판 층 고르기(2026-10-09 사용자: 기믹 레이어·공격범위 레이어를 골라 보기). 나가기 위 버튼 둘, 누를 때마다 켜고 끈다
	self.layerBar = make("Frame", {
		Name = "BoardLayers",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -12, 0.65, -52),
		Size = UDim2.fromOffset(150, 30),
		BackgroundTransparency = 1,
		Visible = false,
	}, self.gui)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }, self.layerBar)
	for order, spec in { { "Gimmick", "기믹" }, { "Range", "공격 범위" } } do
		local name, label = spec[1], spec[2]
		local button = make("TextButton", {
			Name = name,
			Size = UDim2.fromOffset(if name == "Range" then 82 else 62, 30),
			AutoButtonColor = false,
			BackgroundColor3 = INK,
			BackgroundTransparency = 0.08,
			BorderSizePixel = 0,
			Text = label,
			Font = Enum.Font.GothamBold,
			TextSize = 13,
			LayoutOrder = order,
		}, self.layerBar)
		local function show(on: boolean)
			button.TextColor3 = BONE
			button.TextTransparency = if on then 0 else 0.6
		end
		show(true)
		button.Activated:Connect(function()
			show(self.callbacks.Layer(name))
		end)
	end
end

--[[
	화면이 좁으면 판 전체를 줄인다(스킬 6개 + 공격 버튼이 1060px 남짓).
	말풍선·QTE 도 같은 배율.
]]
function BattleHud:_rescale()
	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	local need = self.dock.Size.X.Offset + 40
	self.scale = math.clamp(math.min(view.X / need, view.Y / 700), 0.6, 1)
	self.bossPage:Fit(view)
	for _, s in { self.dockScale, self.tipScale, self.glossScale, self.qteScale } do
		s.Scale = self.scale
	end
end

--[[
	보스 체력바(2026-10-03 사용자: "보스 체력도 잘 보이게 체력바를 놓고, 부위별로 체력 볼 수 있게").
	화면 위 가운데. 한 줄씩:
	  이름 · 페이즈 · 체력 합          큰 체력바(페이즈 눈금 75/50/25%)
	  부위 넷(부위 색 · 이름 · 체력)     보스 스테미나 + 상태(과부하·회복 불가·버프·충전)
	  이번 턴: 부위마다 예고한 행동(부위 색)
	스냅샷이 올 때마다 다시 그린다(가볍다). 보스가 없으면 숨긴다.
]]
local function comma(n: number): string
	local s = tostring(math.floor(n)):reverse():gsub("(%d%d%d)", "%1,"):reverse()
	return (s:gsub("^,", ""))
end

-- 몸에 걸린 상태이상(지속 피해 넷 + 스택): 이름 수치, 사전 색
local DOTS = { { "Bleed", "출혈" }, { "Poison", "독" }, { "Burn", "화상" }, { "Oil", "기름" } }
-- 체력바 아이콘: 걸린 상태이상(아이콘 키 = 사전 이름)
local function statusWords(unit: any?, bare: boolean?): { any } -- bare = 보호막은 빼고(바로 따로 그린다)
	local out = {}
	if not unit then
		return out
	end
	if not bare and (unit.Shield or 0) > 0 then
		table.insert(out, { Name = "보호막", Count = comma(unit.Shield) })
	end
	for _, dot in DOTS do
		if (unit[dot[1]] or 0) > 0 then
			table.insert(out, { Name = dot[2], Count = tostring(unit[dot[1]]) })
		end
	end
	local ids = {}
	for id, count in unit.Stacks or {} do
		if count > 0 then
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	for _, id in ids do
		local keyword = Keywords.Get(id)
		table.insert(out, { Name = if keyword then keyword.Name else id, Count = tostring(unit.Stacks[id]) })
	end
	return out
end

-- 이번 턴에 쓰는 기술(아이콘 키 = 기술 Id, 같은 기술은 ×n)
local function plannedWords(unit: any?, out: { any })
	local count: { [string]: number }, order = {}, {}
	for _, plan in (unit and unit.Alive and (unit.Plans or (unit.Plan and { unit.Plan }))) or {} do
		local skill = BattleSkills.ById(plan.SkillId)
		if skill and not plan.Canceled then
			if not count[skill.Id] then
				table.insert(order, skill)
			end
			count[skill.Id] = (count[skill.Id] or 0) + 1
		end
	end
	for _, skill in order do
		table.insert(out, { Name = skill.Name, Icon = skill.Id, Count = if count[skill.Id] > 1 then "×" .. count[skill.Id] else nil, Hot = true })
	end
end

-- 부위·페이지가 없는 보스(EnemyDefinitions Boss = true — 샌드웜): 그 유닛. 체력바·정보 창은 칼리스토 것을 같이 쓴다
local function soloBoss(snapshot: any?): any?
	for _, unit in snapshot and snapshot.Units or {} do
		if unit.Side == "Enemy" and unit.DefId and (EnemyDefinitions.Get(unit.DefId) :: any).Boss then
			return unit
		end
	end
	return nil
end

-- 보스 체력바를 누르면 설명 창이 열린다(다시 누르면 닫힘)
function BattleHud:_toggleBossInfo()
	local snapshot = self.barSnapshot
	if self:IsBossInfoOpen() then
		self:HideBossInfo()
	elseif snapshot and snapshot.Boss then
		self:ShowBossInfo(snapshot)
	elseif snapshot and snapshot.Callisto then
		self:ShowCallistoInfo(snapshot)
	elseif soloBoss(snapshot) then
		self:ShowSoloInfo(snapshot)
	end
end

function BattleHud:SetBoss(snapshot: any?)
	self.barSnapshot = snapshot or self.barSnapshot
	local boss = snapshot and snapshot.Boss
	if not self.active or not boss then
		self.bossBar:Hide()
		return
	end
	local def = EnemyDefinitions.Get(boss.Id)
	local units: { [string]: any } = {}
	for _, unit in snapshot.Units or {} do
		if unit.Part then
			units[unit.Part] = unit
		end
	end
	local hp, maxHp = 0, 0
	local parts, words = {}, {}
	for _, part in def.Parts or {} do
		local unit = units[part.Key]
		if unit then
			hp += math.max(0, unit.Health or 0)
			maxHp += unit.MaxHealth or 0
		end
		plannedWords(unit, words)
		table.insert(parts, {
			Name = part.Name,
			Ratio = if unit and (unit.MaxHealth or 0) > 0 then (unit.Health or 0) / unit.MaxHealth else 0,
			Alive = unit ~= nil and unit.Alive == true,
			Words = if unit and unit.Alive then statusWords(unit) else {},
		})
	end
	local function add(word: any)
		table.insert(words, word)
	end
	local charge = boss.Charge
	if charge and not charge.Broken and charge.Stage ~= "Release" then
		local skill = BattleSkills.ById(charge.SkillId)
		add({ Name = if skill then skill.Name else "충전", Icon = charge.SkillId, Count = string.format("끊기 %s / %s", comma(charge.Dealt or 0), comma(charge.Need or 0)), Hot = true })
	end
	add({ Name = "보스 스테미나", Count = string.format("%d / %d", math.floor(boss.Stamina or 0), math.max(1, boss.MaxStamina or 100)) })
	if boss.Overheat then
		add({ Name = "과부하", Hot = true, Text = "- 이번 턴 공격하지 않음(칸 기믹만).\n- 받는 피해 +50%." })
	end
	if (boss.NoHeal or 0) > 0 then
		add({ Name = "회복 불가", Count = boss.NoHeal .. "턴", Hot = true })
	end
	for _, buff in boss.Buffs or {} do
		add({ Name = buff.Name, Count = if (buff.Turns or -1) > 0 then buff.Turns .. "턴" else nil })
	end
	if (boss.AdaptCount or 0) > 0 then
		local skill = BattleSkills.ById(boss.AdaptSkill or "")
		add({ Name = "적응형 패치", Count = string.format("%s −%d%%", if skill then skill.Name else "", math.floor(GridBattle.ADAPT_CUT * boss.AdaptCount * 100 + 0.5)) })
	end
	-- 다음 턴 연계 예고: "이름: 내용"
	for _, note in boss.ComboNotes or {} do
		local name, rest = note:match("^(.-):%s*(.+)$")
		add({ Name = name or note, Text = "- " .. (rest or note), Hot = true })
	end
	local note = ""
	for _, v in GridBattle.BOSS_VARIANTS do
		note = if v.Id == boss.Variant then v.Name else note
	end
	for _, v in GridBattle.BOSS_LAST_STANDS do
		note = if v.Id == boss.LastStand then v.Name else note
	end
	self.bossBar:Show({
		Art = def.Id,
		Name = def.Name,
		Phase = string.format("%d페이즈", boss.Phase or 1),
		Note = note,
		Health = hp,
		MaxHealth = maxHp,
		Marks = boss.PhaseAt or {},
		Parts = parts,
		Words = words,
	}, self.scale)
end

function BattleHud:SetActive(on: boolean)
	self.active = on
	if not on and self.bossBar then
		self.bossBar:Hide()
	end
	if not on and self.callistoBar then
		self.callistoBar:Hide()
	end
	self.dock.Visible = on and not self.partyMode
	self.exit.Visible = on
	self.layerBar.Visible = on
	self.stance.Visible = on and self.stanceShown
	if not on then
		self.log.Visible = false
		self.effectPinned = nil
		self.words:Hide()
		self:_hideTip()
		self:HideBossInfo()
		self:QteClose()
	end
end

-- 파티 전투(2026-11-08): 아래 스킬 바·공격 버튼 판(솔로용)을 감춘다. 파티 화면은 PartyHud 가 그린다
function BattleHud:SetPartyMode(on: boolean)
	self.partyMode = on
	self.dock.Visible = self.active and not on
	-- 파티 전투: 아래 판 바로 위(위쪽은 보스 체력바 자리)
	self.log.Position = if on then UDim2.new(0.5, 0, 1, -262) else UDim2.new(0.5, 0, 0, 136)
end

-- 파티 전투: 기록 한 줄을 화면 바닥에서 px 위(아래 띠 바로 위)에
function BattleHud:SetLogBottom(px: number)
	if self.partyMode then
		self.log.Position = UDim2.new(0.5, 0, 1, -px - 30)
	end
end

function BattleHud:SetLog(text: string?)
	self.log.Visible = self.active and text ~= nil and text ~= ""
	self.log.Text = text or ""
end

function BattleHud:SetVitals(hp: number, maxHp: number, stamina: number, maxStamina: number)
	self.hpFill.Size = UDim2.fromScale(math.clamp(hp / math.max(maxHp, 1), 0, 1), 1)
	self.hpText.Text = string.format("체력  %d / %d", hp, maxHp)
	self.staminaFill.Size = UDim2.fromScale(math.clamp(stamina / math.max(maxStamina, 1), 0, 1), 1)
	self.staminaText.Text = string.format("스테미나  %d / %d", math.floor(stamina), maxStamina)
end

--[[
	스킬 목록. rebuild 가 참이면 슬롯을 새로 찍는다(직업·강화가 바뀌어 개수·순서가 달라졌을 때).
	아니면 쿨타임 같은 값만 바꿔 든다.
]]
function BattleHud:SetSkills(skills: { any }, rebuild: boolean)
	self.skills = skills
	if not rebuild and #self.slots == #skills then
		return
	end
	self:_hideTip()
	for _, slot in self.slots do
		slot.Button:Destroy()
	end
	self.slots = {}
	local rowW = #skills * SLOT_W + math.max(#skills - 1, 0) * SLOT_GAP
	self.dock.Size = UDim2.fromOffset(rowW + 14 + ACTION_W, SLOT_H)
	for index, skill in skills do
		self.slots[index] = self:_makeSlot(index, skill)
	end
	self:_rescale()
end

function BattleHud:_makeSlot(index: number, skill: any): any
	local kind = KIND[skill.Kind] or KIND.Class
	local button = make("TextButton", {
		Name = "Slot" .. index,
		Position = UDim2.fromOffset((index - 1) * (SLOT_W + SLOT_GAP), 0),
		Size = UDim2.fromOffset(SLOT_W, SLOT_H),
		AutoButtonColor = false,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.06,
		BorderSizePixel = 0,
		Text = "",
	}, self.slotRow)
	local edge = stroke(button, BONE, 0.72)
	-- 종류 띠(위): 직업 붉게 · 강화 금 · 공용 쇠빛
	make("Frame", { Size = UDim2.new(1, 0, 0, 3), BackgroundColor3 = kind.Color, BorderSizePixel = 0 }, button)
	local key = keycap(button, tostring(index), 20, 20, 12)
	key.Position = UDim2.fromOffset(7, 10)
	make("TextLabel", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -8, 0, 12),
		Size = UDim2.fromOffset(80, 16),
		BackgroundTransparency = 1,
		Text = if skill.Kind == "Class" then (skill.RangeLabel or "") else kind.Label,
		TextColor3 = if skill.Kind == "Class" then MUTED else kind.Color,
		Font = Enum.Font.GothamBold,
		TextSize = 12,
		TextXAlignment = Enum.TextXAlignment.Right,
	}, button)
	local name = make("TextLabel", {
		Position = UDim2.fromOffset(9, 34),
		Size = UDim2.new(1, -18, 0, 34),
		BackgroundTransparency = 1,
		Text = skill.Name,
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextScaled = true,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Center,
	}, button)
	make("UITextSizeConstraint", { MinTextSize = 11, MaxTextSize = 17 }, name)
	local meta = make("TextLabel", {
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.new(0, 9, 1, -7),
		Size = UDim2.new(1, -18, 0, 15),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = MUTED,
		Font = Enum.Font.GothamBold,
		TextSize = 12,
		RichText = true,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, button)
	-- 쿨타임·잠김 덮개: 큰 숫자 하나
	local cover = make("Frame", {
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.3,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 3,
	}, button)
	local big = make("TextLabel", {
		Position = UDim2.fromOffset(0, 16),
		Size = UDim2.new(1, 0, 0, 40),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 36,
		ZIndex = 3,
	}, cover)
	local caption = make("TextLabel", {
		Position = UDim2.fromOffset(0, 58),
		Size = UDim2.new(1, 0, 0, 16),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = MUTED,
		Font = Enum.Font.GothamBold,
		TextSize = 12,
		ZIndex = 3,
	}, cover)

	button.Activated:Connect(function()
		self.callbacks.Select(index)
	end)
	button.MouseEnter:Connect(function()
		self.hovered = index
		self:_showTip(index)
		self:_paintSlot(index)
	end)
	button.MouseLeave:Connect(function()
		if self.hovered == index then
			self.hovered = nil
		end
		self:_paintSlot(index)
		self:_hideTipSoon(index)
	end)
	return { Button = button, Edge = edge, Name = name, Meta = meta, Cover = cover, Big = big, Caption = caption }
end

--[[
	매번 칠하는 값(BattleClient._paintTiles 가 부른다).
	  info = { Selected, Stamina, Stunned }
]]
function BattleHud:Paint(info: { Selected: number, Stamina: number, Stunned: boolean })
	self.selected = info.Selected
	self.stamina = info.Stamina
	self.stunned = info.Stunned
	for index in self.slots do
		self:_paintSlot(index)
	end
	self:_paintAttack()
end

-- 쓸 수 없는 까닭(없으면 nil)
function BattleHud:_blocker(skill: any): string?
	if not skill then
		return "스킬 없음"
	end
	if (skill.CooldownLeft or 0) > 0 then
		return string.format("재사용 대기 %d턴", skill.CooldownLeft)
	end
	if skill.Blocked then
		return "카드로 잠김"
	end
	if (skill.StaminaCost or 0) > (self.stamina or 0) then
		return string.format("스테미나 부족 %d/%d", math.floor(self.stamina or 0), skill.StaminaCost)
	end
	return nil
end

function BattleHud:_paintSlot(index: number)
	local slot = self.slots[index]
	local skill = self.skills[index]
	if not slot or not skill then
		return
	end
	local selected = index == self.selected
	local cooldown = skill.CooldownLeft or 0
	local cost = skill.StaminaCost or 0
	local lacking = cost > (self.stamina or 0)

	slot.Button.Position = UDim2.fromOffset((index - 1) * (SLOT_W + SLOT_GAP), if selected then -8 else 0)
	slot.Button.BackgroundColor3 = if selected then Color3.fromRGB(34, 29, 22) else INK
	slot.Edge.Color = if selected then GOLD else BONE
	slot.Edge.Thickness = if selected then 2 else 1
	slot.Edge.Transparency = if selected then 0 elseif self.hovered == index then 0.3 else 0.72

	local parts = {}
	if (skill.Damage or 0) > 0 then
		table.insert(parts, string.format('피해 <font color="%s">%s</font>', hex(BONE), BattleSkills.DamageText(skill)))
	end
	if cost > 0 then
		table.insert(parts, string.format('<font color="%s">◆ %d</font>', hex(if lacking then RED else STAMINA), cost))
	end
	if (skill.Cooldown or 0) > 0 then
		table.insert(parts, string.format("재사용 %d", skill.Cooldown))
	end
	slot.Meta.Text = table.concat(parts, "   ")
	slot.Name.TextTransparency = if lacking then 0.45 else 0

	slot.Cover.Visible = cooldown > 0 or skill.Blocked == true
	if cooldown > 0 then
		slot.Big.Text = tostring(cooldown)
		slot.Caption.Text = "턴 뒤 사용"
	elseif skill.Blocked then
		slot.Big.Text = "✕"
		slot.Caption.Text = "카드로 잠김"
	end
end

function BattleHud:_paintAttack()
	local skill = self.skills[self.selected]
	local reason = if self.stunned then nil else self:_blocker(skill)
	local ready = reason == nil and not self.qteOpen
	self.attackTitle.Text = if self.stunned then "쉬기" elseif skill and (skill.Damage or 0) <= 0 then "사용" else "공격"
	self.attackSub.Text = if self.stunned then "그로기 — 이번 턴을 넘긴다" else (reason or (skill and skill.Name or ""))
	self.attack.BackgroundColor3 = if ready then Color3.fromRGB(112, 28, 28) else Color3.fromRGB(38, 34, 34)
	self.attackStroke.Transparency = if ready then 0.3 else 0.75
	self.attackTitle.TextColor3 = if ready then BONE else MUTED
	self.attackSub.TextColor3 = if reason then Color3.fromRGB(240, 140, 120) else Color3.fromRGB(236, 190, 176)
end

function BattleHud:SetStance(stance: any?)
	self.stanceShown = stance ~= nil
	self.stance.Visible = self.active and stance ~= nil
	if not stance then
		return
	end
	local now = if stance.Attack then "공격" else "방어"
	local nextOne = if stance.Attack then "방어" else "공격"
	local usable = not stance.Locked and not stance.Used
	if stance.Locked then
		self.stanceText.Text = now .. " 태세 · 카드로 고정"
	elseif stance.Used then
		self.stanceText.Text = now .. " 태세 · 이번 턴 전환함"
	else
		self.stanceText.Text = string.format("%s 태세  →  %s", now, nextOne)
	end
	self.stanceStroke.Color = if not usable then BONE elseif stance.Attack then STEEL else CRIMSON
	self.stanceStroke.Transparency = if usable then 0.1 else 0.7
	self.stanceText.TextColor3 = if usable then BONE else MUTED
	self.stanceKey.Visible = usable
end

--=== 스킬 설명 말풍선 ===--

function BattleHud:_buildTip()
	local tip = make("Frame", {
		Name = "SkillTip",
		AnchorPoint = Vector2.new(0, 1),
		Size = UDim2.fromOffset(TIP_W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.03,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 10,
	}, self.gui)
	self.tip = tip
	self.tipScale = make("UIScale", {}, tip)
	local inner = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, tip)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder }, inner)
	tip.MouseEnter:Connect(function()
		self.overTip = true
	end)
	tip.MouseLeave:Connect(function()
		self.overTip = false
		self:_hideTipSoon(self.tipFor)
	end)

	local header = make("Frame", { Size = UDim2.new(1, 0, 0, 64), BackgroundTransparency = 1, LayoutOrder = 1 }, inner)
	self.tipHeader = header
	self.tipName = make("TextLabel", {
		Position = UDim2.fromOffset(20, 14),
		Size = UDim2.new(1, -130, 0, 28),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 24,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}, header)
	self.tipKind = make("TextLabel", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -14, 0, 16),
		Size = UDim2.fromOffset(0, 20),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = CRIMSON,
		Font = Enum.Font.GothamBold,
		TextSize = 12,
	}, header)
	self.tipStats = make("TextLabel", {
		Position = UDim2.fromOffset(20, 44),
		Size = UDim2.new(1, -30, 0, 16),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = MUTED,
		Font = Enum.Font.GothamBold,
		TextSize = 15,
		RichText = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}, header)

	make("Frame", {
		Size = UDim2.new(1, -28, 0, 1),
		Position = UDim2.fromOffset(14, 0),
		BackgroundColor3 = BONE,
		BackgroundTransparency = 0.82,
		BorderSizePixel = 0,
		LayoutOrder = 2,
	}, inner)

	local pad = make("Frame", {
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		LayoutOrder = 3,
	}, inner)
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 13),
		PaddingRight = UDim.new(0, 10),
		PaddingTop = UDim.new(0, 8),
		PaddingBottom = UDim.new(0, 10),
	}, pad)
	-- 설명: 높이는 글 길이만큼, 화면을 넘으면 잘라서 스크롤
	self.tipBody = make("ScrollingFrame", {
		Size = UDim2.new(1, 0, 0, 40),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		ScrollBarThickness = 3,
		ScrollBarImageColor3 = BONE,
		ScrollingDirection = Enum.ScrollingDirection.Y,
	}, pad)
	-- 왼쪽 위에 매단 표지판(파티 전투)에만: 밧줄 둘과 스킬 카드 쪽지
	self.tipHang = {}
	for _, at in { 40, TIP_W - 40 } do
		local rope = make("ImageLabel", { Name = "Rope", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(at, 12), Size = UDim2.fromOffset(20, 100), BackgroundTransparency = 1 }, tip)
		UiSkin.Set(rope, "Rope")
		table.insert(self.tipHang, rope)
	end
	self.tipNote = make("ImageLabel", { Name = "SkillNote", Position = UDim2.fromOffset(18, 12), Size = UDim2.fromOffset(112, 82), Rotation = -3, BackgroundTransparency = 1, ZIndex = 3 }, tip)
	self.tipArt = make("ImageLabel", { Name = "Art", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit }, self.tipNote)
	local pin = make("ImageLabel", { Name = "Pin", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.04), Size = UDim2.fromOffset(20, 20), BackgroundTransparency = 1 }, self.tipNote)
	UiSkin.Set(pin, "KeepPin")
	table.insert(self.tipHang, self.tipNote)
	self.tipLayout = make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }, self.tipBody)
	self.tipLayout:GetPropertyChangedSignal("AbsoluteContentSize"):Connect(function()
		self:_fitTip()
	end)

	-- 키워드 풀이(말풍선 옆, 최대 3개)
	self.gloss = make("Frame", {
		Name = "Glossary",
		AnchorPoint = Vector2.new(0, 1),
		Size = UDim2.fromOffset(GLOSS_W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = false,
		ZIndex = 10,
	}, self.gui)
	self.glossScale = make("UIScale", {}, self.gloss)
	self.glossLayout = make("UIListLayout", {
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, 6),
		VerticalAlignment = Enum.VerticalAlignment.Bottom,
	}, self.gloss)
end

function BattleHud:_fitTip()
	local s = self.tipScale.Scale
	local content = self.tipLayout.AbsoluteContentSize.Y / math.max(s, 0.01)
	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	if self.tipCorner then
		-- 책상 위까지 다 들어가게: 글이 길면 표지판을 통째로 줄인다(마우스가 카드에 있어 스크롤할 수 없다)
		local whole = 64 + self.tipHeader.Size.Y.Offset + 19
		s = math.min(s, math.max(view.Y * 0.64 / (whole + content), self.tipBig * 0.66))
		self.tipScale.Scale, self.glossScale.Scale = s, s
		self.tip.Position = UDim2.fromOffset(12, math.floor(64 * s))
		self.tipMax = math.max(120, view.Y * 0.64 / s - whole)
	end
	local height = math.min(content, self.tipMax or 400)
	self.tipBody.Size = UDim2.new(1, 0, 0, height)
	self.tipBody.CanvasSize = UDim2.fromOffset(0, content)
	if self.tipCorner then
		-- 풀이는 표지판 아래로 잇고, 책상에 닿을 만큼 길면 오른쪽으로 비킨다
		local top = self.tip.Position.Y.Offset
		local bottom = top + (self.tipHeader.Size.Y.Offset + 19 + height) * s + 8
		if bottom + self.glossLayout.AbsoluteContentSize.Y > view.Y * 0.64 then
			self.gloss.Position = UDim2.fromOffset(12 + TIP_W * s + 8, math.max(top, 102)) -- 순서 줄(48~96) 아래
		else
			self.gloss.Position = UDim2.fromOffset(12, bottom)
		end
	end
end

local function statPart(label: string, value: string, color: Color3?): string
	return string.format('%s <font color="%s">%s</font>', label, hex(color or BONE), value)
end

function BattleHud:_showTip(index: number)
	local slot = self.slots[index]
	if slot then
		self:ShowSkillTip(self.skills[index], slot.Button, index)
	end
end

--[[
	스킬 설명 말풍선을 anchor(스킬 칸) 위에 띄운다. 솔로 스킬 바와 파티 아래 창(PartyHud)이 같이 쓴다.
	key = 어느 칸의 말풍선인지(솔로는 슬롯 번호) — _hideTipSoon(key) 가 같은 칸일 때만 닫는다.
	key 가 "party" 면 카드 위가 아니라 화면 왼쪽 위 구석에 밧줄로 매단 큰 표지판으로 띄운다
	(2026-12-22 사용자 "화면 왼쪽 위 구석에 큰 글씨로 테마에 맞는 UI배경과 함께").
]]
function BattleHud:ShowSkillTip(skill: any, anchor: GuiObject, key: any)
	if not skill or not anchor then
		return
	end
	self.tipFor = key
	self.hideToken = nil
	local kind = KIND[skill.Kind] or KIND.Class

	self.tipName.Text = skill.Name
	self.tipKind.Text = kind.Label
	self.tipKind.TextColor3 = kind.Color

	local stats = { statPart("", skill.RangeLabel or "") }
	if (skill.Damage or 0) > 0 then
		table.insert(stats, statPart("피해", BattleSkills.DamageText(skill)))
		if skill.Attr then
			local edge = skill.Edge or 0
			table.insert(stats, if edge > 0 then statPart("", skill.Attr .. " · 약점", STAMINA) elseif edge < 0 then statPart("", skill.Attr .. " · 내성", RED) else statPart("", skill.Attr))
		end
	end
	if (skill.StaminaCost or 0) > 0 then
		table.insert(stats, statPart("스테미나", tostring(skill.StaminaCost), STAMINA))
	end
	if (skill.CooldownLeft or 0) > 0 then
		table.insert(stats, statPart("재사용", string.format("%d턴 남음", skill.CooldownLeft), RED))
	elseif (skill.Cooldown or 0) > 0 then
		table.insert(stats, statPart("재사용", string.format("%d턴", skill.Cooldown)))
	end
	self.tipStats.Text = table.concat(stats, string.format('<font color="%s">   |   </font>', hex(Color3.fromRGB(80, 74, 66))))

	for _, child in self.tipBody:GetChildren() do
		if child:IsA("Frame") then
			child:Destroy()
		end
	end
	describe(self.tipBody, skill.Description or "", kind.Color)

	-- 키워드 풀이: 사전에 있는 것 앞에서 셋. 풀이는 상태이상 아이콘처럼 사전 글 전부(2026-10-04 사용자)
	for _, child in self.gloss:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local shown = 0
	for _, name in Keywords.Mentioned(skill.Description or "") do
		local keyword = Keywords.ByName(name)
		if not keyword or shown >= 3 then
			continue
		end
		shown += 1
		local color = (keyword :: any).Color or hex(GOLD)
		local box = make("Frame", {
			Name = "GlossBox",
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundColor3 = INK,
			BackgroundTransparency = 0.05,
			BorderSizePixel = 0,
			LayoutOrder = shown,
		}, self.gloss)
		box = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, box)
		make("UIPadding", {
			PaddingLeft = UDim.new(0, 14),
			PaddingRight = UDim.new(0, 12),
			PaddingTop = UDim.new(0, 9),
			PaddingBottom = UDim.new(0, 11),
		}, box)
		make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }, box)
		make("TextLabel", {
			Size = UDim2.new(1, 0, 0, 18),
			BackgroundTransparency = 1,
			RichText = true,
			Text = string.format(
				'<font color="%s"><b>%s</b></font>   <font color="%s">%s</font>',
				color,
				escape(keyword.Name),
				hex(MUTED),
				KEYWORD_KIND[keyword.Kind] or ""
			),
			TextColor3 = BONE,
			Font = Enum.Font.GothamBold,
			TextSize = 14,
			TextXAlignment = Enum.TextXAlignment.Left,
			LayoutOrder = 1,
		}, box)
		make("TextLabel", {
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			RichText = true,
			TextWrapped = true,
			Text = BattleHud.Markup(keyword.Description or ""),
			TextColor3 = BODY,
			Font = Enum.Font.GothamMedium,
			TextSize = 13,
			LineHeight = 1.1,
			TextXAlignment = Enum.TextXAlignment.Left,
			LayoutOrder = 2,
		}, box)
	end

	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	local corner = key == "party"
	self.tipCorner = corner
	self.tipBig = math.clamp(math.min(view.X / 1480, view.Y / 640), 0.6, 2)
	for _, item in self.tipHang do
		item.Visible = corner
	end
	local art = UiSkin.SkillArt[tostring(skill.Id)]
	local noted = corner and art ~= nil and art ~= ""
	self.tipNote.Visible = noted
	if noted then
		self.tipArt.Image = art
		UiSkin.Set(self.tipNote, "SkillPaper_" .. (skill.CardGrade or "Silver"))
		self.tipNote.ImageRectSize = Vector2.new(512, 375)
	end
	local left = if noted then 142 else 20
	-- 범위는 글이 아니라 칸 그림으로(단계·모션마다 한 장). 이름·수치 아래 빈자리에
	for _, child in self.tipHeader:GetChildren() do
		if child.Name == "Area" then
			child:Destroy()
		end
	end
	local areas, at, areaY = skill.Areas or {}, left, if noted then 86 else 68
	local cell = if #areas > 3 then 8 else 12
	for _, area in areas do
		local _, wide = InkUi.Area(self.tipHeader, area.Rows, at, areaY, cell, 2, area.Ally)
		at += wide + 12
	end
	self.tipHeader.Size = UDim2.new(1, 0, 0, if #areas > 0 then areaY + 3 * (cell + 2) + 8 elseif noted then 104 elseif corner then 76 else 64)
	-- 매단 표지판은 갈래를 이름 위로 올리고 이름이 온 폭을 쓴다(긴 이름은 글자를 줄인다)
	local nameW = TIP_W - left - (if noted then 16 else 110)
	self.tipName.Position = UDim2.fromOffset(left, if noted then 28 else 14)
	self.tipName.Size = UDim2.fromOffset(nameW, 30)
	self.tipName.TextSize = if corner then math.clamp(math.floor(nameW / math.max(utf8.len(skill.Name) or 1, 1) * 1.08), 15, 27) else 24
	self.tipKind.Position = UDim2.new(1, -16, 0, if noted then 10 else 16)
	self.tipStats.Position = UDim2.fromOffset(left, if noted then 62 else 44)
	self.tipStats.Size = UDim2.new(1, -left - 12, 0, if noted then 34 else 18)
	self.tipStats.TextWrapped = noted
	self.tipStats.TextYAlignment = if noted then Enum.TextYAlignment.Top else Enum.TextYAlignment.Center
	self.gloss.Visible = shown > 0
	self.tip.Visible = true
	self.tipBody.CanvasPosition = Vector2.zero
	if corner then
		self.tipScale.Scale = self.tipBig
		self.tip.AnchorPoint, self.gloss.AnchorPoint = Vector2.zero, Vector2.zero
		self.glossLayout.VerticalAlignment = Enum.VerticalAlignment.Top
		self:_fitTip()
		task.defer(function() -- 풀이 높이는 한 박자 뒤에 정해진다
			if self.tipFor == key and self.tip.Visible then
				self:_fitTip()
			end
		end)
		return
	end
	-- 자리: 슬롯 위 가운데, 화면 안으로. 풀이는 오른쪽(자리가 없으면 왼쪽)
	local s = self.scale
	self.tipScale.Scale, self.glossScale.Scale = s, s
	self.tip.AnchorPoint, self.gloss.AnchorPoint = Vector2.new(0, 1), Vector2.new(0, 1)
	self.glossLayout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	local slotTop = anchor.AbsolutePosition.Y
	local bottom = view.Y - slotTop + 14
	local x = anchor.AbsolutePosition.X + anchor.AbsoluteSize.X / 2 - TIP_W * s / 2
	x = math.clamp(x, 12, view.X - 12 - TIP_W * s)
	self.tipMax = math.max(120, (slotTop - 14 - 70) / s - self.tipHeader.Size.Y.Offset - 26)
	self.tip.Position = UDim2.new(0, x, 1, -bottom)
	local gx = x + TIP_W * s + 8
	if gx + GLOSS_W * s > view.X - 12 then
		gx = x - 8 - GLOSS_W * s
	end
	self.gloss.Position = UDim2.new(0, gx, 1, -bottom)
	self:_fitTip()
end

function BattleHud:_hideTip()
	self.tip.Visible = false
	self.gloss.Visible = false
	self.tipFor = nil
end

-- 슬롯에서 말풍선으로 마우스를 옮기는 틈(스크롤하려고)엔 닫지 않는다
function BattleHud:_hideTipSoon(index: any)
	local token = {}
	self.hideToken = token
	task.delay(0.15, function()
		if self.hideToken == token and not self.overTip and self.hovered == nil and self.tipFor == index then
			self:_hideTip()
		end
	end)
end

--=== 보스 설명 낱장(BossPage) ===--

-- 범위는 판 그림(Area)이 보여 주므로 범위를 말하는 줄은 뺀다(딸린 줄은 들여 쓴다)
local RANGE = { "^쫓는 ", "^아군이 선 ", "^아군 칸 ", "^노린 아군", "^대상 하나를", "^판 전체", "^피해 %d+%.$" }

-- 기술: 피해 한 줄 + 나머지 효과. power = 피해 배율(칼리스토는 정의의 두 배가 들어간다)
local function moveItem(move: any, planned: { [string]: boolean }, head: string?, power: number?): any
	local skill = if move.Id then BattleSkills.ById(move.Id) :: any else nil
	local body = (if skill then skill.Description else move.Description) or ""
	local lines, stats = {}, {}
	if skill and (skill.Damage or 0) > 0 then
		table.insert(stats, string.format("피해 %d", skill.Damage * (power or 1)))
		table.insert(stats, if skill.Unavoidable then "회피·막기 불가" elseif skill.GuardOnly then "회피 불가" elseif skill.DodgeOnly then "막기 불가" else nil)
	end
	local homing = body:find("쫓") ~= nil
	if homing then
		table.insert(stats, "[유도]")
	end
	if #stats > 0 then
		table.insert(lines, table.concat(stats, ", "))
	end
	for _, row in BattleHud.ParseDescription(body) do
		local range = false
		for _, pattern in RANGE do
			range = range or (skill ~= nil and skill.Area ~= nil and row.Level == 0 and row.Text:find(pattern) ~= nil)
		end
		-- 범위 말고 다른 정보가 든 줄은 남긴다(체력의 20% 피해 · 5턴 동안 · 무작위)
		if not row.Text:find("^피해") and (row.Text:find("%%") or row.Text:find("턴") or row.Text:find("무작위") or row.Text:find("다른 줄")) then
			range = false
		end
		if not range then
			table.insert(lines, string.rep("      ", row.Level) .. row.Text)
		end
	end
	return {
		Key = move.Id or move.Name,
		Name = if skill then skill.Name else move.Name or "",
		Text = table.concat(lines, "\n"),
		Area = if skill then skill.Area else nil,
		Homing = homing,
		Now = move.Id ~= nil and planned[move.Id] == true,
		Head = head,
	}
end

local function traitItem(entry: any, head: string?): any
	local lines = {}
	for _, row in BattleHud.ParseDescription(entry.Description) do
		table.insert(lines, string.rep("      ", row.Level) .. row.Text)
	end
	return { Key = entry.Key or entry.Name, Name = entry.Name, Text = table.concat(lines, "\n"), Head = head }
end

-- 이번 턴에 쓰는 기술 표시
local function markPlanned(unit: any, planned: { [string]: boolean })
	for _, plan in (unit.Plans or (unit.Plan and { unit.Plan })) or {} do
		planned[plan.SkillId] = true
	end
end

function BattleHud:IsBossInfoOpen(): boolean
	return self.bossPage:IsOpen()
end

-- 화면 점이 창 위인가(창 밖을 누르면 닫는다)
function BattleHud:IsOverBossInfo(point: Vector2): boolean
	return self.bossPage:IsOver(point)
end

function BattleHud:HideBossInfo()
	self.bossPage:Hide()
end

-- 볼 페이즈: 고른 것 → 보던 것 → 지금 페이즈. 싸우는 페이즈가 바뀌면 새 페이즈로 따라간다
function BattleHud:_pickPhase(id: string, current: number, pick: number?)
	local seen = id .. current
	if pick then
		self.bossPick = pick
	elseif not self.bossPage:IsOpen() or self.bossSeen ~= seen then
		self.bossPick = current
	end
	self.bossSeen = seen
end

-- 부위 보스(디버그)
-- 보스 창 항목 글(들여쓰기 6칸, '-' 없음) → 설명 장 글(줄마다 '-', 들여쓰기 3칸)
local function dashed(body: string): string
	local out = {}
	for _, row in body:split("\n") do
		local pad, rest = row:match("^(%s*)(.*)$")
		table.insert(out, string.rep("   ", #(pad :: string) // 6) .. "- " .. (rest :: string))
	end
	return table.concat(out, "\n")
end

-- 낱말 설명(WordTip): 상태이상 사전 → 지금 싸우는 보스의 기술·패시브·기믹 → 보스 버프·판 변주. 모르면 nil
function BattleHud:_word(name: string): any?
	local keyword = Keywords.ByName(name) :: any
	if keyword then
		return { Color = keyword.Color or hex(GOLD), Text = keyword.Description }
	end
	local snapshot = self.barSnapshot
	local id = if snapshot and snapshot.Boss then snapshot.Boss.Id elseif snapshot and snapshot.Callisto then "Callisto" else (soloBoss(snapshot) or {}).DefId
	if not id or not EnemyDefinitions.IsValid(id) then
		return nil
	end
	local def = EnemyDefinitions.Get(id) :: any
	local sources = { def }
	for _, list in { def.Parts or {}, def.Pages or {} } do
		for _, source in list do
			table.insert(sources, source)
		end
	end
	for _, source in sources do
		for _, move in source.Moves or {} do
			local skill = if move.Id then BattleSkills.ById(move.Id) else nil
			if (if skill then skill.Name else move.Name) == name then
				return { Color = "#9cc4f0", Text = dashed(moveItem(move, {}, nil, if id == "Callisto" then GridBattle.CallistoDamage else nil).Text) }
			end
		end
		for _, list in { source.Passives or {}, source.Gimmicks or {} } do
			for _, entry in list do
				if entry.Name == name then
					return { Color = "#9cc4f0", Text = dashed(traitItem(entry).Text) }
				end
			end
		end
	end
	for _, buff in GridBattle.BOSS_BUFFS do
		if buff.Name == name then
			local lines = {}
			for _, row in { { buff.Damage, "- 가하는 피해 +%d%%." }, { buff.Regen, "- 스테미나 회복 +%d." }, { buff.CostCut, "- 스킬 비용 −%d%%." } } do
				if row[1] then
					table.insert(lines, string.format(row[2], math.floor(row[1] * (if row[1] < 1 then 100 else 1) + 0.5)))
				end
			end
			if buff.NoGuard then
				table.insert(lines, "- 가드로 막을 수 없음.")
			end
			table.insert(lines, if buff.Turns == math.huge then "- 전투 끝까지." else string.format("- %d턴 동안.", buff.Turns))
			return { Text = table.concat(lines, "\n") }
		end
	end
	for _, list in { GridBattle.BOSS_VARIANTS, GridBattle.BOSS_LAST_STANDS } do
		for _, v in list do
			if v.Name == name then
				return { Text = "- " .. v.Text }
			end
		end
	end
	return nil
end

function BattleHud:ShowBossInfo(snapshot: any, pick: number?)
	self.barSnapshot = snapshot or self.barSnapshot
	local boss = snapshot and snapshot.Boss
	if not boss then
		return
	end
	local def = EnemyDefinitions.Get(boss.Id) :: any
	local current = boss.Phase or 1
	self:_pickPhase(boss.Id, current, pick)
	local phase = self.bossPick
	local alive: { [string]: any } = {}
	for _, unit in snapshot.Units or {} do
		if unit.Part and (unit.Alive or phase ~= current) then
			alive[unit.Part] = unit
		end
	end
	local planned: { [string]: boolean } = {}
	local moves, passives, gimmicks = {}, {}, {}
	local partName: { [string]: string } = {}
	for _, part in def.Parts or {} do
		partName[part.Key] = part.Name
		if alive[part.Key] and phase == current then
			markPlanned(alive[part.Key], planned)
		end
	end
	-- 그 페이즈에 새로 생긴 것부터, 이어서 앞 페이즈에서 이어지는 것
	for _, fresh in { true, false } do
		for _, part in def.Parts or {} do
			for _, move in (alive[part.Key] and part.Moves) or {} do
				local from = move.Phase or 1
				if from <= phase and (from == phase) == fresh then
					table.insert(moves, moveItem(move, planned, part.Name))
				end
			end
		end
		for _, pair in { { def.Passives or {}, passives }, { def.Gimmicks or {}, gimmicks } } do
			for _, entry in pair[1] do
				local from = entry.Phase or 1
				if (not entry.Part or alive[entry.Part]) and from <= phase and (from == phase) == fresh then
					table.insert(pair[2], traitItem(entry, entry.Part and partName[entry.Part]))
				end
			end
		end
	end
	for _, part in def.Parts or {} do
		if alive[part.Key] and part.Break then
			table.insert(gimmicks, traitItem({ Key = "부위 파괴", Name = "부위 파괴", Description = part.Break }, part.Name))
		end
	end
	self.bossPage:Show({
		Art = def.Id,
		Name = def.Name,
		Phases = { "1페이즈", "2페이즈", "3페이즈", "4페이즈" },
		Phase = phase,
		Current = current,
		PickPhase = function(n: number)
			self:ShowBossInfo(snapshot, n)
		end,
		Tabs = { { Name = "기술", Items = moves }, { Name = "패시브", Items = passives }, { Name = "기믹", Items = gimmicks } },
	})
end

--=== 칼리스토(2026-10-31 히든 보스) — 체력바 · 정보 창 ===--

--[[
	위 가운데 체력바: 이름 · 페이즈 · 체력, 큰 체력바, 꼬리표(작은 곰 자리 · 장판 남은 턴 · 이번 턴 예고).
	snapshot.Callisto 가 없으면 숨긴다. 체력은 맞는 순간마다 줄어드는 보이는 값(BattleClient._hpView).
]]
function BattleHud:SetCallisto(snapshot: any?)
	self.barSnapshot = snapshot or self.barSnapshot
	local view = snapshot and snapshot.Callisto
	local solo = if self.active and not view then soloBoss(snapshot) else nil
	if solo then
		local words: { any } = {}
		plannedWords(solo, words)
		if solo.Stunned then
			table.insert(words, { Name = "그로기" })
		end
		for _, word in statusWords(solo, true) do
			table.insert(words, word)
		end
		local def = EnemyDefinitions.Get(solo.DefId)
		self.callistoBar:Show({
			Art = def.Id,
			Name = def.Name,
			Phase = if solo.Health <= solo.MaxHealth * GridBattle.WORM_HUNGER then "2페이즈" else "1페이즈",
			Note = "",
			Health = math.max(0, solo.Health or 0),
			MaxHealth = math.max(1, solo.MaxHealth or 1),
			Shield = solo.Shield or 0,
			MaxShield = math.max(solo.Shield or 0, math.floor((solo.MaxHealth or 0) * ((def.Traits or {} :: any).Shield or 0))),
			Marks = { GridBattle.WORM_HUNGER },
			Parts = {},
			Words = words,
		}, self.scale)
		return
	end
	local unit = view and snapshot.Units and snapshot.Units[view.UnitId]
	if not self.active or not unit then
		self.callistoBar:Hide()
		return
	end
	local words: { any } = {}
	local function add(word: any)
		table.insert(words, word)
	end
	plannedWords(unit, words)
	if view.Dipper then
		local skill = BattleSkills.ById("CallistoDipper")
		add({ Name = if skill then skill.Name else "북두칠성", Icon = "CallistoDipper", Count = "다음 턴", Hot = true })
	end
	if unit.Stunned then
		add({ Name = "그로기" })
	end
	if view.UrsaMinor then
		add({ Name = "작은 곰 자리" })
	end
	if (view.Field or 0) > 0 then
		add({ Name = "뭇별 아래에 잠기리", Icon = "CallistoSubmerge", Count = view.Field .. "턴" })
	end
	if view.Page >= 2 then
		add({ Name = "성위 - 칠성", Count = string.format("%d / 7", view.Seven or 0) })
		if (view.Aliot or 0) > 0 then
			add({ Name = "알리오스", Icon = "CallistoAlioth", Count = view.Aliot .. "턴" })
		end
		if view.AlcorId then
			add({ Name = "알코르" })
		end
		if (view.Blink or 0) > 0 then
			add({ Name = "성위 - 점멸", Count = tostring(view.Blink) })
		end
	end
	for _, word in statusWords(unit, true) do
		table.insert(words, word)
	end
	local def = EnemyDefinitions.Get("Callisto")
	self.callistoBar:Show({
		Art = def.Id,
		Name = def.Name,
		Phase = string.format("%d페이즈", view.Page),
		Note = (view.PageName:gsub(" " .. def.Name .. "$", "")),
		Health = math.max(0, unit.Health or 0),
		MaxHealth = math.max(1, unit.MaxHealth or 1),
		Shield = unit.Shield or 0,
		MaxShield = unit.Shield or 0,
		-- 1페이즈 50%(작은 곰 자리) · 2·3페이즈 65%(칠성군) · 3페이즈 1%(끝)
		Marks = if view.Page == 1 then { 0.5 } elseif view.Page == 2 then { 0.65 } else { 0.65, 0.01 },
		Parts = {},
		Words = words,
	}, self.scale)
end

function BattleHud:ShowSoloInfo(snapshot: any)
	self.barSnapshot = snapshot or self.barSnapshot
	local unit = soloBoss(snapshot)
	if not unit then
		self:HideBossInfo()
		return
	end
	local def = EnemyDefinitions.Get(unit.DefId) :: any
	local planned: { [string]: boolean } = {}
	markPlanned(unit, planned)
	local tabs = { { Name = "기술", Items = {} }, { Name = "패시브", Items = {} }, { Name = "기믹", Items = {} } }
	for _, id in def.Skills or {} do
		local item = moveItem({ Id = id }, planned)
		local skill = BattleSkills.ById(id) :: any
		item.Text = item.Text:gsub("^피해 %d+", "피해 " .. skill.Damage + (unit.Power or def.Power)) -- 실제로 들어가는 값(공격력 포함)
		item.Area = nil -- 칸은 뼈·아군 자리를 따라가 정해진 그림이 없다(판 위 주황 칸이 보여 준다)
		table.insert(tabs[1].Items, item)
	end
	for i, list in { def.Passives or {}, def.Gimmicks or {} } do
		for _, entry in list do
			table.insert(tabs[i + 1].Items, traitItem(entry))
		end
	end
	self.bossPage:Show({ Art = def.Id, Name = def.Name, Phases = {}, Phase = 1, Current = 1, PickPhase = function() end, Tabs = tabs })
end

function BattleHud:ShowCallistoInfo(snapshot: any, pick: number?)
	self.barSnapshot = snapshot or self.barSnapshot
	local view = snapshot and snapshot.Callisto
	if not view then
		return
	end
	local def = EnemyDefinitions.Get("Callisto") :: any
	self:_pickPhase("Callisto", view.Page, pick)
	local page = (def.Pages or {})[self.bossPick]
	if not page then
		return
	end
	local planned: { [string]: boolean } = {}
	local moves, passives, gimmicks = {}, {}, {}
	local unit = snapshot.Units and snapshot.Units[view.UnitId]
	if unit and self.bossPick == view.Page then
		markPlanned(unit, planned)
	end
	local seen: { [string]: boolean } = {}
	for _, move in page.Moves do
		if not seen[move.Id] then
			seen[move.Id] = true
			table.insert(moves, moveItem(move, planned, nil, GridBattle.CallistoDamage))
		end
	end
	for _, pair in { { page.Passives, passives }, { def.Passives or {}, passives }, { def.Gimmicks or {}, gimmicks } } do
		for _, entry in pair[1] do
			table.insert(pair[2], traitItem(entry))
		end
	end
	self.bossPage:Show({
		Art = def.Id,
		Name = def.Name,
		Phases = { "1페이즈", "2페이즈", "3페이즈" },
		Phase = self.bossPick,
		Current = view.Page,
		PickPhase = function(n: number)
			self:ShowCallistoInfo(snapshot, n)
		end,
		Tabs = { { Name = "기술", Items = moves }, { Name = "패시브", Items = passives }, { Name = "기믹", Items = gimmicks } },
	})
end

--=== QTE ===--

local function ring(parent: Instance, color: Color3, transparency: number): (Frame, UIStroke)
	local frame = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		BackgroundTransparency = 1,
	}, parent)
	make("UICorner", { CornerRadius = UDim.new(0.5, 0) }, frame)
	return frame, stroke(frame, color, transparency, 2)
end

-- 바깥으로 두께를 그리는 선(UIStroke)을 써서 반지름 r1~r2 띠를 그린다
local function setBand(frame: Frame, line: UIStroke, r1: number, r2: number)
	r1 = math.max(r1, 0)
	frame.Size = UDim2.fromOffset(r1 * 2, r1 * 2)
	line.Thickness = math.max(r2 - r1, 1)
end

--[[
	칼리스토 추가 표시(2026-11-06 밤): 기믹 칩(추적 공격 4종) · 핀 폴 게이지 · 컷인(FINISHER · PIN!).
	칩의 Icon 은 아트팀 아이콘(칼·발·쌍둥이 별·로프)이 들어올 자리 — 지금은 비어 있다(Image 만 채우면 됨).
]]
function BattleHud:_buildCallistoExtras()
	local gimmickFrame = make("Frame", {
		Name = "GimmickChip",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0.17),
		Size = UDim2.fromOffset(420, 32),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.2,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 18,
	}, self.gui)
	self.gimmickStroke = stroke(gimmickFrame, MUTED, 0.2, 2)
	self.gimmickIcon = make("ImageLabel", { Name = "Icon", Position = UDim2.fromOffset(4, 4), Size = UDim2.fromOffset(24, 24), BackgroundTransparency = 1, Image = "", ZIndex = 19 }, gimmickFrame)
	self.gimmickText = make("TextLabel", {
		Position = UDim2.fromOffset(34, 0),
		Size = UDim2.new(1, -40, 1, 0),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = MUTED,
		Font = Enum.Font.GothamBold,
		TextSize = 15,
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 19,
	}, gimmickFrame)
	self.gimmickChip = gimmickFrame
	self.pinLabel = make("TextLabel", {
		Name = "PinGauge",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0.12),
		Size = UDim2.fromOffset(300, 30),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 18,
		Visible = false,
		ZIndex = 18,
	}, self.gui)
end

-- 기믹 칩: info = { Name, Reduce, Text, Met } 또는 nil(숨김). 미충족 회색 → 충족 금색 + 체크
function BattleHud:SetGimmick(info: any?)
	local frame = self.gimmickChip
	if not frame then
		return
	end
	frame.Visible = info ~= nil
	if not info then
		self.gimmickMet = nil
		return
	end
	local color = if info.Met then GOLD else MUTED
	self.gimmickText.Text = string.format("%s, 받는 피해 −%d%%", info.Text, math.floor(info.Reduce * 100 + 0.5))
	self.gimmickText.TextColor3 = color
	self.gimmickStroke.Color = color
	self.gimmickMet = info.Met
end

-- 핀 폴 게이지: finisher = { Pin, Failed } 또는 nil
function BattleHud:SetPin(finisher: any?)
	local label = self.pinLabel
	if not label then
		return
	end
	label.Visible = finisher ~= nil
	if finisher then
		label.Text = string.format("핀 폴 %d/2%s", finisher.Pin or 0, if finisher.Failed then "  (실패)" else "")
		label.TextColor3 = if finisher.Failed then MUTED else GOLD
	end
end


function BattleHud:_buildQte()
	self.qteDim = make("Frame", {
		Name = "QteDim",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.5,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 20,
	}, self.gui)
	local panel = make("Frame", {
		Name = "Qte",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.58),
		Size = UDim2.fromOffset(QTE_W, QTE_H),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.04,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 21,
	}, self.gui)
	self.qtePanel = panel
	self.qteScale = make("UIScale", {}, panel)
	stroke(panel, BONE, 0.72)
	brackets(panel, BONE, 16)

	local head = make("Frame", {
		Position = UDim2.fromOffset(20, 16),
		Size = UDim2.new(1, -40, 0, 30),
		BackgroundTransparency = 1,
	}, panel)
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, 12),
	}, head)
	local function tag(order: number): TextLabel
		local label = make("TextLabel", {
			Size = UDim2.fromOffset(0, 24),
			AutomaticSize = Enum.AutomaticSize.X,
			BorderSizePixel = 0,
			Text = "",
			TextColor3 = INK,
			Font = Enum.Font.GothamBlack,
			TextSize = 13,
			LayoutOrder = order,
		}, head)
		make("UIPadding", { PaddingLeft = UDim.new(0, 9), PaddingRight = UDim.new(0, 9) }, label)
		return label
	end
	self.qteRole = tag(1)
	self.qteTitle = make("TextLabel", {
		Size = UDim2.fromOffset(0, 30),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 23,
		LayoutOrder = 2,
	}, head)
	self.qteFlag = tag(3)
	self.qteFlag.BackgroundColor3 = RED
	self.qteFlag.TextColor3 = BONE

	self.qteHint = make("TextLabel", {
		Position = UDim2.fromOffset(20, 52),
		Size = UDim2.new(1, -40, 0, 20),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = MUTED,
		Font = Enum.Font.GothamMedium,
		TextSize = 15,
		RichText = true,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, panel)

	local body = make("Frame", {
		Position = UDim2.fromOffset(20, 82),
		Size = UDim2.new(1, -40, 0, 146),
		BackgroundTransparency = 1,
	}, panel)

	-- 스윕: 긴 바, 초록 칸, 커서
	local sweep = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false }, body)
	local track = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.new(1, -10, 0, 34),
		BackgroundColor3 = INK_2,
		BorderSizePixel = 0,
	}, sweep)
	stroke(track, BONE, 0.7)
	for i = 1, 9 do
		make("Frame", {
			Position = UDim2.fromScale(i / 10, 0.25),
			Size = UDim2.new(0, 1, 0.5, 0),
			BackgroundColor3 = BONE,
			BackgroundTransparency = 0.85,
			BorderSizePixel = 0,
		}, track)
	end
	self.sweepZone = make("Frame", { BackgroundColor3 = TEAL, BackgroundTransparency = 0.45, BorderSizePixel = 0 }, track)
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0),
		Size = UDim2.new(0, 2, 1, 0),
		BackgroundColor3 = TEAL,
		BorderSizePixel = 0,
	}, self.sweepZone)
	self.sweepCursor = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Size = UDim2.new(0, 5, 1, 22),
		BackgroundColor3 = BONE,
		BorderSizePixel = 0,
		ZIndex = 3,
	}, track)
	stroke(self.sweepCursor, Color3.new(0, 0, 0), 0.3)
	self.qteSweep = sweep

	-- 고리: 초록 띠(성공)·옅은 띠(막기/보통)·줄어드는 흰 고리
	local ringBox = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(RING_R * 2 + 10, RING_R * 2 + 10),
		BackgroundTransparency = 1,
		Visible = false,
	}, body)
	self.bandPartial = { ring(ringBox, TEAL, 0.84) }
	self.bandSuccess = { ring(ringBox, TEAL, 0.45) }
	self.ringTarget = { ring(ringBox, TEAL, 0) }
	self.ringOuter = { ring(ringBox, BONE, 0) }
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(4, 4),
		BackgroundColor3 = BONE,
		BorderSizePixel = 0,
	}, ringBox)
	self.qteRing = ringBox

	-- 연타: 키캡 + 큰 숫자 + 눈금 바
	local mash = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false }, body)
	self.mashKey = keycap(mash, "SPACE", 180, 62, 22)
	self.mashKey.AnchorPoint = Vector2.new(0, 0.5)
	self.mashKey.Position = UDim2.new(0, 30, 0.42, 0)
	self.mashCount = make("TextLabel", {
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -30, 0.42, 0),
		Size = UDim2.fromOffset(240, 70),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 56,
		RichText = true,
		TextXAlignment = Enum.TextXAlignment.Right,
	}, mash)
	self.mashBar = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -6),
		Size = UDim2.new(1, -60, 0, 12),
		BackgroundColor3 = INK_2,
		BorderSizePixel = 0,
	}, mash)
	stroke(self.mashBar, BONE, 0.7)
	self.mashPartial = make("Frame", { BackgroundColor3 = TEAL, BackgroundTransparency = 0.8, BorderSizePixel = 0 }, self.mashBar)
	self.mashSuccess = make("Frame", { BackgroundColor3 = TEAL, BackgroundTransparency = 0.35, BorderSizePixel = 0 }, self.mashBar)
	self.mashFill = make("Frame", { BackgroundColor3 = BONE, BorderSizePixel = 0, ZIndex = 2 }, self.mashBar)
	self.qteMash = mash

	-- 방향: 키캡 줄
	local dir = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false }, body)
	local row = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.4),
		Size = UDim2.new(1, 0, 0, 80),
		BackgroundTransparency = 1,
	}, dir)
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, 9),
	}, row)
	self.dirCaps = {}
	self.dirRowLayout = row:FindFirstChildOfClass("UIListLayout")
	for i = 1, QteDefinitions.COMMAND_MAX do
		-- 크고 굵게(2026-09-29 요청: 화살표가 잘 안 보인다). 글자에 검은 테를 둘러 어떤 칸 색에서도 읽히게
		local cap = keycap(row, "", 68, 68, 40)
		make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, cap)
		cap.LayoutOrder = i
		cap.Visible = false
		-- 크기는 고정(2026-09-29 요청: 둠칫거리면 알아보기 힘들다) — 차례는 색과 테두리로만
		self.dirCaps[i] = { Cap = cap, Stroke = cap:FindFirstChildOfClass("UIStroke") }
	end
	self.dirNote = make("TextLabel", {
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -4),
		Size = UDim2.new(1, 0, 0, 18),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = MUTED,
		Font = Enum.Font.GothamBold,
		TextSize = 14,
		RichText = true,
	}, dir)
	self.qteDir = dir

	-- 남은 시간(판 아래 가장자리가 줄어든다)
	self.qteTimer = make("Frame", {
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, 4),
		BackgroundColor3 = BONE,
		BorderSizePixel = 0,
	}, panel)

	-- 판정 글자(판이 닫힌 뒤에도 잠깐 남는다)
	self.flash = make("TextLabel", {
		Name = "Grade",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.56),
		Size = UDim2.fromOffset(600, 64),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 50,
		Visible = false,
		ZIndex = 23,
	}, self.gui)
	self.flashStroke = make("UIStroke", {
		Color = Color3.new(0, 0, 0),
		Thickness = 2.5,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual,
	}, self.flash)
	self.flashSub = make("TextLabel", {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 1, 2),
		Size = UDim2.fromOffset(600, 22),
		BackgroundTransparency = 1,
		Text = "",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBold,
		TextSize = 18,
		ZIndex = 23,
	}, self.flash)
	self.flashSubStroke = make("UIStroke", {
		Color = Color3.new(0, 0, 0),
		Thickness = 2,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual,
	}, self.flashSub)
end

--[[
	QTE 를 연다.
	  role    "Skill" | "Dodge"
	  title   스킬 이름 / 적 공격 이름
	  word    Dodge 일 때 "회피" 또는 "패리"(결투사)
	  flag    빨간 딱지(가드 불가 따위). 없으면 nil
]]
function BattleHud:QteOpen(challenge: any, role: string, title: string, word: string, flag: string?)
	self.qteOpen = true
	self:_hideTip()
	self.qteDim.Visible = true
	self.qtePanel.Visible = true
	self.qteRole.Text = if role == "Skill" then "공격" else word
	self.qteRole.BackgroundColor3 = if role == "Skill" then CRIMSON else STEEL
	self.qteTitle.Text = title
	self.qteFlag.Text = flag or ""
	self.qteFlag.Visible = flag ~= nil
	self.qteMarks = {}

	local kind = challenge.Type
	self.qteSweep.Visible = kind == "Sweep"
	self.qteRing.Visible = kind == "Forge" or kind == "Parry"
	self.qteMash.Visible = kind == "Mash"
	self.qteDir.Visible = kind == "Directional"

	local key = string.format('<font color="%s"><b>SPACE</b></font> 또는 <font color="%s"><b>클릭</b></font>', hex(BONE), hex(BONE))
	if kind == "Sweep" then
		self.qteHint.Text = key .. " — 흰 막대가 초록 칸 안에 들어왔을 때"
	elseif kind == "Forge" or kind == "Parry" then
		self.qteHint.Text = key .. " — 줄어드는 흰 고리가 초록 띠에 겹칠 때"
	elseif kind == "Mash" then
		local goal = challenge.Goal or 8
		self.qteHint.Text = string.format(
			'<font color="%s"><b>SPACE</b></font>를 딱 <font color="%s"><b>%d</b></font>번 — %d번까지 성공, 넘치면 감점',
			hex(BONE),
			hex(TEAL),
			goal,
			goal + 1
		)
		-- 눈금: 0 ~ 목표+3. 성공(목표·목표+1)과 보통(±2) 구간
		local total = goal + 3
		self.mashTotal = total
		self.mashPartial.Position = UDim2.fromScale(math.max(goal - 2, 0) / total, 0)
		self.mashPartial.Size = UDim2.fromScale((math.min(goal + 2, total) - math.max(goal - 2, 0)) / total, 1)
		self.mashSuccess.Position = UDim2.fromScale((goal - 0.5) / total, 0)
		self.mashSuccess.Size = UDim2.fromScale(2 / total, 1)
	else
		local mistakes = QteDefinitions.COMMAND_DODGE_MISTAKES + (challenge.Forgive or 0)
		self.qteHint.Text = string.format(
			'<font color="%s"><b>방향키</b></font> 또는 <font color="%s"><b>WASD</b></font> — 왼쪽부터 순서대로 (%d번 틀려도 %s)',
			hex(BONE),
			hex(BONE),
			mistakes,
			word
		)
		local directions = challenge.ExpectedDirections or {}
		-- 3연타 QTE(화살표 15개)는 키캡을 줄여 한 줄에 담는다
		local chain = challenge.BeatSize ~= nil
		local size = if chain then 24 else 68
		self.dirRowLayout.Padding = UDim.new(0, if chain then 2 else 9)
		if chain then
			self.qteHint.Text = string.format(
				'<font color="%s"><b>방향키</b></font> 또는 <font color="%s"><b>WASD</b></font> — %d개씩 %d비트, 비트마다 한 번도 틀리면 안 됨',
				hex(BONE), hex(BONE), challenge.BeatSize, challenge.BeatCount or 1
			) .. string.format('   <font color="%s"><b>비트 2 는 반대로!</b></font>', hex(REVERSE))
		end
		for i, cap in self.dirCaps do
			cap.Cap.Visible = directions[i] ~= nil
			cap.Cap.Text = DIRECTION_GLYPH[directions[i]] or ""
			cap.Cap.Size = UDim2.fromOffset(size, size)
			cap.Cap.TextSize = if chain then 15 else 40
		end
	end
	self:_paintAttack()
end

-- 방향 입력 하나의 결과(맞았나)를 기억한다 — 틀린 키캡은 붉게 남는다
function BattleHud:QteMark(index: number, ok: boolean)
	self.qteMarks = self.qteMarks or {}
	self.qteMarks[index] = ok
end

function BattleHud:QteTick(challenge: any, visual: { [string]: any }, elapsed: number)
	local kind = challenge.Type
	local progress = math.clamp(elapsed / math.max(challenge.DurationMs, 1), 0, 1)
	self.qteTimer.Size = UDim2.new(1 - progress, 0, 0, 4)
	self.qteTimer.BackgroundColor3 = if progress > 0.7 then RED else BONE

	if kind == "Sweep" then
		local center = tonumber(visual.targetPosition) or 0.5
		local gap = tonumber(visual.successGap) or 0.12
		self.sweepZone.Position = UDim2.fromScale(math.clamp(center - gap, 0, 1), 0)
		self.sweepZone.Size = UDim2.fromScale(math.clamp(gap * 2, 0.02, 1), 1)
		local cursor = math.clamp(tonumber(visual.position) or 0, 0, 1)
		self.sweepCursor.Position = UDim2.fromScale(cursor, 0.5)
		self.sweepCursor.BackgroundColor3 = if math.abs(cursor - center) <= gap then TEAL else BONE
	elseif kind == "Forge" or kind == "Parry" then
		-- 단조는 VisualState 에 간격이 없다: Judge 의 0.11 / 0.22 와 같게
		local target = tonumber(visual.targetRadius) or 0.3
		local good = tonumber(visual.successGap) or 0.11
		local okay = tonumber(visual.partialGap) or 0.22
		local outer = tonumber(visual.outerRadius) or 1
		setBand(self.bandPartial[1], self.bandPartial[2], (target - okay) * RING_R, (target + okay) * RING_R)
		setBand(self.bandSuccess[1], self.bandSuccess[2], (target - good) * RING_R, (target + good) * RING_R)
		setBand(self.ringTarget[1], self.ringTarget[2], target * RING_R - 1, target * RING_R + 1)
		setBand(self.ringOuter[1], self.ringOuter[2], outer * RING_R - 1.5, outer * RING_R + 1.5)
		local near = math.abs(outer - target)
		self.ringOuter[2].Color = if near <= good then TEAL elseif near <= okay then GOLD else BONE
		self.ringOuter[2].Transparency = 1 - (tonumber(visual.indicatorOpacity) or 1)
	elseif kind == "Mash" then
		local count = tonumber(visual.count) or 0
		local goal = math.max(tonumber(visual.goal) or 8, 1)
		local total = self.mashTotal or (goal + 3)
		local over = count > goal + 1
		local color = if over then RED elseif count >= goal then TEAL else BONE
		self.mashCount.Text = string.format('<font color="%s">%d</font><font size="26" color="%s">  / %d</font>', hex(color), count, hex(MUTED), goal)
		self.mashFill.Size = UDim2.fromScale(math.clamp(count / total, 0, 1), 1)
		self.mashFill.BackgroundColor3 = color
	else
		local directions = visual.expectedDirections or {}
		local current = (tonumber(visual.sequenceIndex) or 0) + 1
		local marks = self.qteMarks or {}
		for i, cap in self.dirCaps do
			if not directions[i] then
				continue
			end
			local label, line = cap.Cap, cap.Stroke
			local beatOf = if visual.beatSize then math.ceil(i / visual.beatSize) else 0
			local reverse = visual.reverseBeats ~= nil and visual.reverseBeats[beatOf] == true
			if reverse and i >= current then
				-- 반대 비트: 보라 키캡 + 화살표 사이에 "반대" 표시(글자를 ⇄ 붙임)
				label.BackgroundColor3 = if i == current then REVERSE else Color3.fromRGB(58, 34, 84)
				label.TextColor3 = if i == current then INK else REVERSE
				label.TextTransparency = 0
				line.Color = REVERSE
				line.Transparency = 0
				line.Thickness = if i == current then 2 else 1
			elseif i < current then
				local ok = marks[i] ~= false
				-- 넣은 것: 흐리게(맞음 초록 / 틀림 빨강)
				label.BackgroundColor3 = if ok then Color3.fromRGB(18, 42, 36) else Color3.fromRGB(74, 20, 20)
				label.TextColor3 = if ok then TEAL else RED
				label.TextTransparency = if ok then 0.45 else 0
				line.Color = if ok then TEAL else RED
				line.Transparency = 0.5
				line.Thickness = 1
			elseif i == current then
				-- 지금 차례: 금색으로 채우고 화살표는 먹색(가장 대비가 크다)
				label.BackgroundColor3 = GOLD
				label.TextColor3 = INK
				label.TextTransparency = 0
				line.Color = Color3.new(1, 1, 1)
				line.Transparency = 0
				line.Thickness = 2
			else
				-- 아직: 밝은 뼛빛 화살표
				label.BackgroundColor3 = Color3.fromRGB(44, 40, 48)
				label.TextColor3 = BONE
				label.TextTransparency = 0
				line.Color = BONE
				line.Transparency = 0.3
				line.Thickness = 1
			end
		end
		local mistakes = tonumber(visual.mistakes) or 0
		if visual.beatSize then
			local beat = math.min(visual.beatCount or 1, math.ceil(current / visual.beatSize))
			local mine = (visual.beatMistakes or {})[beat] or 0
			local flip = visual.reverseBeats ~= nil and visual.reverseBeats[beat] == true
			self.dirNote.Text = (if flip then string.format('<font color="%s"><b>반대 방향으로 누르세요!</b></font>   ', hex(REVERSE)) else "") .. string.format(
				'비트 <b>%d / %d</b>   ·   이번 비트 틀림 <font color="%s"><b>%d</b></font>   ·   0번 %s, 1번 막기',
				beat, visual.beatCount or 1, hex(if mine > QteDefinitions.CHAIN_DODGE_MISTAKES + (challenge.Forgive or 0) then RED else BONE), mine, self.qteRole.Text
			)
			return
		end
		self.dirNote.Text = string.format(
			'틀림 <font color="%s"><b>%d</b></font>   ·   %d번까지 %s, %d번까지 막기',
			hex(if mistakes > QteDefinitions.COMMAND_DODGE_MISTAKES + (challenge.Forgive or 0) then RED else BONE),
			mistakes,
			QteDefinitions.COMMAND_DODGE_MISTAKES + (challenge.Forgive or 0),
			self.qteRole.Text,
			QteDefinitions.COMMAND_GUARD_MISTAKES + (challenge.Forgive or 0)
		)
	end
end

function BattleHud:QteClose()
	self.qteOpen = false
	self.qteDim.Visible = false
	self.qtePanel.Visible = false
	if self.skills then
		self:_paintAttack()
	end
end

--[[
	화면 가운데 큰 글자 한 번(판정·과부하 알림). 0.35초 머물다 위로 흐려진다.
]]
function BattleHud:Flash(text: string, sub: string?, color: Color3)
	local label, subLabel = self.flash, self.flashSub
	for _, t in self.flashTweens or {} do
		t:Cancel()
	end
	label.Visible = true
	label.Text = text
	label.TextColor3 = color
	label.Position = UDim2.fromScale(0.5, 0.56)
	subLabel.Text = sub or ""
	label.TextTransparency, subLabel.TextTransparency = 0, 0
	self.flashStroke.Transparency, self.flashSubStroke.Transparency = 0, 0
	local info = TweenInfo.new(0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.4)
	self.flashTweens = {
		TweenService:Create(label, info, { TextTransparency = 1, Position = UDim2.fromScale(0.5, 0.52) }),
		TweenService:Create(subLabel, info, { TextTransparency = 1 }),
		TweenService:Create(self.flashStroke, info, { Transparency = 1 }),
		TweenService:Create(self.flashSubStroke, info, { Transparency = 1 }),
	}
	for _, t in self.flashTweens do
		t:Play()
	end
end

-- QTE 등급 → 글자
function BattleHud:FlashGrade(role: string, grade: string, word: string)
	local mult = QteDefinitions.Multipliers[role :: any][grade :: any]
	if role == "Skill" then
		local text = if grade == "Success" then "완벽" elseif grade == "Partial" then "보통" else "실패"
		self:Flash(text, string.format("피해 ×%s", tostring(mult)), if grade == "Success" then GOLD elseif grade == "Partial" then BONE else RED)
	else
		local text = if grade == "Success" then word elseif grade == "Partial" then "막음" else "피격"
		-- 결투사 패리는 피해를 다 막지 않는다(GridBattle.PARRY_KEEP — 10% 는 받고 원래 피해의 45% 를 되돌림)
		local sub = if grade == "Success" and word == "패링" then "받는 피해량 −90%"
			elseif grade == "Success" then "피해 없음"
			elseif grade == "Partial" then "피해 절반" else "피해 그대로"
		self:Flash(text, sub, if grade == "Success" then TEAL elseif grade == "Partial" then BONE else RED)
	end
end

BattleHud.Colors = { Gold = GOLD, Red = RED, Teal = TEAL, Buff = Color3.fromRGB(70, 225, 255) }

return BattleHud
