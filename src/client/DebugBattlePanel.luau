--!strict
--[[
	DebugBattlePanel — 전투 **디버그** 창. (2026-09-28 처음, 2026-12-26 다시 만듦)

	2026-12-26 사용자: "F2 디버그 패널을 쓰기 편하고, 적 체력 조절 뭐 등등 할 수 있게 해서 기능추가 하고 몹들 다 선택할 수 있게 해서 새로 만들고"
	F2 또는 왼쪽 위 버튼으로 연다. 창은 하나고 탭이 셋이다. [전투 시작]은 어느 탭에서나 누른다.
	  파티     직업·자리·카드·프리셋
	  적       몹 전부에서 골라 칸에 놓기 · 한 마리씩 체력·공격력 · 전체 배율 · 전장 · 시험 편의
	  전투 중  적·아군 체력을 숫자로 · 몹 더 부르기 · 상태이상 · 직업 자원 · 재생 속도 · 승리/패배/재시작

	모든 것은 서버에 **의도만** 보낸다(BattleAction). 판정·값 검사는 `BattleService` 가 한다.
	호버는 MouseEnter/Leave 대신 매 프레임 마우스 자리로 판정한다 — 줄을 옮길 때 옛 줄의 Leave 가 새 줄의 Enter 뒤에 와서 미리보기를 끈다.
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local AbilityCardDefinitions = require(ReplicatedStorage.Shared.AbilityCardDefinitions)
local AbilityCards = require(ReplicatedStorage.Shared.AbilityCards)
local BattleGrid = require(ReplicatedStorage.Shared.BattleGrid)
local EnemyDefinitions = require(ReplicatedStorage.Shared.EnemyDefinitions)
local CharacterDefinitions = require(ReplicatedStorage.Shared.CharacterDefinitions)
local ClassResources = require(ReplicatedStorage.Shared.ClassResources)
local Keywords = require(ReplicatedStorage.Shared.Keywords)
local Gear = require(ReplicatedStorage.Shared.Gear)
local PartyBalance = require(ReplicatedStorage.Shared.PartyBalance)
local PartyDefinitions = require(ReplicatedStorage.Shared.PartyDefinitions)
local StatDefinitions = require(ReplicatedStorage.Shared.StatDefinitions)

local BattleStore = require(script.Parent.BattleStore)
local CardView = require(script.Parent.CardView)

local make = CardView.Make

local SIDE_WIDTH = 340
local C = Color3.fromRGB
local BG = C(16, 17, 22)
local CARD = C(26, 28, 36)
local LINE = C(52, 56, 70)
local TEXT = C(226, 228, 236)
local DIM = C(150, 154, 170)
local GOLD = C(255, 205, 90)
local GOOD = C(64, 160, 104)
local BAD = C(170, 58, 64)
local BLUE = C(52, 110, 190)

local TABS = { { Id = "Party", Name = "파티" }, { Id = "Foes", Name = "적" }, { Id = "Battle", Name = "전투 중" } }
local WIDTH, HEIGHT = BattleGrid.DEFAULT_WIDTH, BattleGrid.DEFAULT_HEIGHT

-- 서버에 의도만 보낸다(판정·검사는 BattleService). _build 의 빠른 줄도 쓰므로 위에 둔다.
local function send(request: { [string]: any })
	BattleStore.Send(request)
end

local DebugBattlePanel = {}
DebugBattlePanel.__index = DebugBattlePanel

function DebugBattlePanel.new(remotes: Folder, towerUi: any)
	local self = setmetatable({}, DebugBattlePanel)
	self.Remotes = remotes
	self.towerUi = towerUi
	self.state = nil :: any
	self.snapshot = nil :: any
	self.tab = "Party"
	self.partyUnit = nil :: string?
	self.open = false
	-- 적 탭: 짜 놓은 적({ Id, X, Y, Health, Power } — 0 = 정의대로) · 칸에 놓을 몹 · 고른 적
	self.foes = { { Id = "Slime", X = 1, Y = 2, Health = 0, Power = 0 } } :: { any }
	self.foeBrush = nil :: string?
	self.foePicked = nil :: number?
	self.foeMsg = ""
	-- 전투 탭: 상태이상을 걸 대상("Enemies" · "AllAllies" · 유닛 Id)과 양, 더 부를 몹
	self.statusTarget = "Enemies"
	self.statusAmount = 10
	self.spawnId = "Slime"
	-- 호버 대상({ Gui, Key, Show, Paint? }) — 탭을 다시 그릴 때마다 새로 채운다
	self.hoverGui = nil :: GuiObject?
	self.hoverPaint = nil :: ((boolean) -> ())?
	self.sideKey = nil :: string?
	-- 파티 편성 창(화면 가운데) 상태. 코드는 파일 끝 '파티 편성 창' 절
	self.partyHover = {} :: { any }
	self.party = { Units = {}, Brush = nil, Selected = nil, Lifted = false, Data = nil, PresetKey = nil, Confirm = nil, Msg = "", Valid = false, ServerMsg = "" } :: any
	-- 클라이언트에도 카드 풀을 등록한다(순수 자료). 카드 탭이 직업 카드 전부를 보여 준다.
	AbilityCards.Register()
	self:_build()
	RunService.RenderStepped:Connect(function()
		self:_pollHover()
	end)

	BattleStore.Subscribe(function(state)
		-- 전투가 시작되면 창을 접는다(판을 가린다). 전투 중 명령은 위쪽 빠른 줄이나 F2 로
		local wasInBattle = self.state and self.state.InBattle
		if state and state.InBattle and not wasInBattle and self.open then
			self:SetOpen(false)
		end
		self.state = state
		self.quickBar.Visible = state ~= nil and state.CanDebug == true and state.InBattle == true
		self.toggle.Visible = state ~= nil
		if not state then
			self:SetOpen(false)
		end
		if state and state.Message and state.Message ~= "" and state.Message ~= self.party.ServerMsg then
			self.party.ServerMsg = state.Message
			self.party.Msg = state.Message
			self.foeMsg = state.Message
		end
		self:_refresh()
	end)
	local folder = remotes :: any
	folder.GridState.OnClientEvent:Connect(function(snapshot)
		self.snapshot = snapshot
		if self.open and self.tab == "Battle" then
			self:_refresh()
		end
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		if input.KeyCode == Enum.KeyCode.F2 and self.state then
			self:SetOpen(not self.open)
		end
	end)
	return self
end

--=== 틀 ===--

function DebugBattlePanel:_build()
	local gui = make("ScreenGui", {
		Name = "DebugBattleGui",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = 15,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	}, Players.LocalPlayer:WaitForChild("PlayerGui"))
	self.Gui = gui

	self.toggle = make("TextButton", {
		Name = "DebugToggle",
		Size = UDim2.fromOffset(150, 32),
		Position = UDim2.fromOffset(12, 60),
		BackgroundColor3 = C(40, 30, 60),
		BorderSizePixel = 0,
		Text = "전투 디버그  (F2)",
		TextColor3 = GOLD,
		Font = Enum.Font.GothamBold,
		TextSize = 13,
		Visible = false,
	}, gui)
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, self.toggle)
	make("UIStroke", { Color = C(120, 90, 170), Thickness = 1 }, self.toggle)
	self.toggle.Activated:Connect(function()
		self:SetOpen(not self.open)
	end)

	-- 전투 중 빠른 줄(화면 위 가운데). 전투 판을 가리지 않는 크기.
	local quick = make("Frame", {
		Name = "QuickBar",
		AnchorPoint = Vector2.new(0.5, 0),
		Size = UDim2.fromOffset(500, 34),
		Position = UDim2.new(0.5, 0, 0, 8),
		BackgroundColor3 = BG,
		BackgroundTransparency = 0.15,
		BorderSizePixel = 0,
		Visible = false,
	}, gui)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, quick)
	make("UIStroke", { Color = LINE, Thickness = 1 }, quick)
	make("UIPadding", { PaddingLeft = UDim.new(0, 4), PaddingRight = UDim.new(0, 4), PaddingTop = UDim.new(0, 3), PaddingBottom = UDim.new(0, 3) }, quick)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }, quick)
	for index, entry in {
		{ "승리", "Win", GOOD },
		{ "패배", "Lose", BAD },
		{ "재시작", "Restart" },
		{ "쿨 초기화", "ClearCooldowns" },
		{ "회복", "HealAll" },
		{ "그만두기", "End" },
		{ "창 F2", "Panel", C(70, 56, 110) },
	} do
		local b = make("TextButton", {
			Size = UDim2.new(0, if index == 7 then 76 else 64, 1, 0),
			BackgroundColor3 = entry[3] or C(44, 48, 62),
			BorderSizePixel = 0,
			Text = entry[1],
			TextColor3 = TEXT,
			Font = Enum.Font.GothamBold,
			TextSize = 13,
			LayoutOrder = index,
		}, quick)
		make("UICorner", { CornerRadius = UDim.new(0, 6) }, b)
		b.Activated:Connect(function()
			if entry[2] == "Panel" then
				self:SetOpen(not self.open)
			else
				send({ Kind = entry[2] })
			end
		end)
	end
	self.quickBar = quick

	-- 곁 창: 파티 탭에서 올린 카드
	local side = make("ScrollingFrame", {
		Name = "Side",
		Size = UDim2.new(0, SIDE_WIDTH, 1, -120),
		Position = UDim2.fromOffset(12, 60),
		BackgroundColor3 = BG,
		BackgroundTransparency = 0.04,
		BorderSizePixel = 0,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		Visible = false,
	}, gui)
	make("UICorner", { CornerRadius = UDim.new(0, 10) }, side)
	make("UIStroke", { Color = LINE, Thickness = 1 }, side)
	self.side = side
	self.sideBody = make("Frame", { Size = UDim2.new(1, -6, 0, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, side)
	self:_buildParty()
	self:_buildPages()
end

function DebugBattlePanel:SetOpen(open: boolean)
	self.open = open and self.state ~= nil
	-- 1인칭 고정(FirstPersonCamera)이 커서를 풀도록: 창이 열려 있는 동안 FreeCursor
	Players.LocalPlayer:SetAttribute("FreeCursor", self.open)
	self.pw.Win.Visible = self.open
	if self.open then
		local fighting = self.state.InBattle == true
		self:_setTab(if fighting then "Battle" elseif self.tab == "Battle" then "Party" else self.tab)
	else
		self.side.Visible = false
	end
end

function DebugBattlePanel:_setTab(id: string)
	self.tab = id
	self.side.Visible = false
	self.sideKey = nil
	self.hoverGui = nil
	self.hoverPaint = nil
	self:_refresh()
	if id == "Party" and not self.party.Data then
		self:_presetCall({ Op = "List" })
	end
end

--=== 작은 부품 ===--

local function hexOf(color: Color3): string
	return "#" .. color:ToHex()
end

local function dim(content: string): string
	return string.format('<font color="%s">%s</font>', hexOf(DIM), content)
end

-- 부품을 LayoutOrder 순서대로 붙여 주는 도우미
local function column(parent: Instance): (string?, number?) -> Frame
	make("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }, parent)
	make("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 10), PaddingBottom = UDim.new(0, 12) }, parent)
	local order = 0
	return function(title: string?, height: number?): Frame
		order += 1
		local box = make("Frame", {
			Size = UDim2.new(1, 0, 0, height or 0),
			AutomaticSize = if height then Enum.AutomaticSize.None else Enum.AutomaticSize.Y,
			BackgroundColor3 = CARD,
			BorderSizePixel = 0,
			LayoutOrder = order,
		}, parent)
		make("UICorner", { CornerRadius = UDim.new(0, 8) }, box)
		make("UIPadding", {
			PaddingLeft = UDim.new(0, 10),
			PaddingRight = UDim.new(0, 10),
			PaddingTop = UDim.new(0, 8),
			PaddingBottom = UDim.new(0, 10),
		}, box)
		make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }, box)
		if title then
			make("TextLabel", {
				Size = UDim2.new(1, 0, 0, 18),
				BackgroundTransparency = 1,
				Text = title,
				TextColor3 = GOLD,
				Font = Enum.Font.GothamBold,
				TextSize = 14,
				TextXAlignment = Enum.TextXAlignment.Left,
				RichText = true,
				LayoutOrder = 0,
			}, box)
		end
		return box
	end
end

local function row(parent: Instance, order: number, height: number?): Frame
	local frame = make("Frame", {
		Size = UDim2.new(1, 0, 0, height or 30),
		BackgroundTransparency = 1,
		LayoutOrder = order,
	}, parent)
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		Padding = UDim.new(0, 5),
		VerticalAlignment = Enum.VerticalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
	}, frame)
	return frame
end

local function button(parent: Instance, text: string, width: number, color: Color3?, onClick: (() -> ())?, order: number?): TextButton
	local b = make("TextButton", {
		Size = UDim2.new(0, width, 1, 0),
		BackgroundColor3 = color or C(44, 48, 62),
		BorderSizePixel = 0,
		Text = text,
		TextColor3 = TEXT,
		Font = Enum.Font.GothamBold,
		TextSize = 13,
		TextWrapped = true,
		RichText = true,
		LayoutOrder = order or 0,
		AutoButtonColor = true,
	}, parent)
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, b)
	if onClick then
		b.Activated:Connect(onClick)
	end
	return b
end

local function label(parent: Instance, text: string, width: number, order: number?, color: Color3?, align: Enum.TextXAlignment?): TextLabel
	return make("TextLabel", {
		Size = UDim2.new(0, width, 1, 0),
		BackgroundTransparency = 1,
		Text = text,
		TextColor3 = color or TEXT,
		Font = Enum.Font.Gotham,
		TextSize = 13,
		TextXAlignment = align or Enum.TextXAlignment.Left,
		RichText = true,
		TextTruncate = Enum.TextTruncate.AtEnd,
		LayoutOrder = order or 0,
	}, parent)
end

-- 한 줄을 똑같이 나눠 쓰는 버튼들: { 글, 누르면, 색? }
local function buttons(parent: Instance, order: number, entries: { { any } }, height: number?): Frame
	local line = row(parent, order, height)
	for index, entry in entries do
		button(line, entry[1], 0, entry[3], entry[2], index).Size = UDim2.new(1 / #entries, -5 * (#entries - 1) / #entries, 1, 0)
	end
	return line
end

local function toggle(parent: Instance, order: number, text: string, value: boolean, onChange: (boolean) -> ())
	local line = row(parent, order)
	label(line, text, 0, 1).Size = UDim2.new(1, -75, 1, 0)
	button(line, if value then "켜짐" else "꺼짐", 70, if value then GOOD else nil, function()
		onChange(not value)
	end, 2)
end

-- 숫자를 바로 적는 칸. 엔터나 바깥 클릭으로 확정하고, 숫자가 아니면 원래 값으로 돌아간다. hint = 비웠을 때 흐린 글
local function numberBox(parent: Instance, name: string, value: string, width: number, order: number, onSet: (number) -> (), hint: string?): TextBox
	local box = make("TextBox", {
		Name = name,
		Size = UDim2.new(0, width, 1, 0),
		BackgroundColor3 = C(12, 13, 17),
		BorderSizePixel = 0,
		Text = value,
		PlaceholderText = hint or "",
		PlaceholderColor3 = DIM,
		TextColor3 = GOLD,
		Font = Enum.Font.GothamBold,
		TextSize = 13,
		ClearTextOnFocus = false,
		LayoutOrder = order,
	}, parent)
	make("UICorner", { CornerRadius = UDim.new(0, 5) }, box)
	make("UIStroke", { Color = LINE, Thickness = 1, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, box)
	box.FocusLost:Connect(function()
		local typed = box.Text:gsub("[,%s×x]", "")
		local n = if typed == "" and hint then 0 else tonumber(typed)
		if not n or n ~= n or n < 0 then
			box.Text = value
		elseif typed ~= value then
			onSet(math.min(n, 1e7))
		end
	end)
	return box
end

local function fmt(n: number): string
	if n % 1 == 0 then
		return tostring(math.floor(n))
	end
	return (string.format("%.3f", n):gsub("0+$", ""):gsub("%.$", ""))
end

--=== 다시 그리기 ===--

function DebugBattlePanel:_refresh()
	if not self.open or not self.state then
		return
	end
	-- 숫자를 적는 중이면 칸을 새로 만들지 않는다(적던 글이 날아간다). 다 적으면 그때 그린다
	local typing = UserInputService:GetFocusedTextBox()
	if typing and self.tab ~= "Party" and typing:IsDescendantOf(self.pw.Win) then
		if not self.waiting then
			self.waiting = true
			typing.FocusLost:Once(function()
				self.waiting = false
				task.defer(function()
					self:_refresh()
				end)
			end)
		end
		return
	end
	local pw, fighting = self.pw, self.state.InBattle == true
	for id, b in pw.Tabs do
		b.BackgroundColor3 = if id == self.tab then C(92, 72, 150) else CARD
		pw.Pages[id].Visible = id == self.tab
	end
	pw.Start.Text = if fighting then "새로 시작" else "전투 시작"
	if self.tab == "Party" then
		self:_partyRefresh()
	else
		pw.Reason.Text = if self.tab == "Foes" then self.foeMsg elseif fighting then "" else dim("전투를 시작하면 여기서 체력·상태를 바꿉니다.")
		if self.tab == "Foes" then
			self:_foesPage()
		else
			self:_battlePage()
		end
		for _, d in pw.Pages[self.tab]:GetDescendants() do
			if d:IsA("TextLabel") or d:IsA("TextButton") or d:IsA("TextBox") then
				d.AutoLocalize = false
			end
		end
	end
end

local function patch(config: { [string]: any })
	send({ Kind = "SetConfig", Config = config })
end

-- 혼자 서는 적(부위 보스 · 칼리스토)
local function isBoss(id: string): boolean
	local def = EnemyDefinitions.Get(id)
	return def.Parts ~= nil or def.Solo == true
end

local function inside(gui: GuiObject, point: Vector2): boolean
	local at, size = gui.AbsolutePosition, gui.AbsoluteSize
	return point.X >= at.X and point.X < at.X + size.X and point.Y >= at.Y and point.Y < at.Y + size.Y
end

-- 매 프레임: 파티 편성 창의 마우스 아래 직업(설명)·카드(미리보기)를 보인다
function DebugBattlePanel:_pollHover()
	if self.open and self.tab == "Party" then
		self:_pollPartyHover()
	end
end

-- 곁 창을 비우고 세로 목록 하나를 연다
function DebugBattlePanel:_sideReset(): Frame
	for _, child in self.sideBody:GetChildren() do
		child:Destroy()
	end
	make("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }, self.sideBody)
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 12),
		PaddingRight = UDim.new(0, 8),
		PaddingTop = UDim.new(0, 12),
		PaddingBottom = UDim.new(0, 14),
	}, self.sideBody)
	self.side.CanvasPosition = Vector2.zero
	self.side.Visible = true
	return self.sideBody
end

-- 폭을 다 쓰고 높이는 글에 맞추는 글 한 덩이
local function text(parent: Instance, content: string, order: number, size: number?, color: Color3?, bold: boolean?): TextLabel
	return make("TextLabel", {
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Text = content,
		TextColor3 = color or TEXT,
		Font = if bold then Enum.Font.GothamBold else Enum.Font.Gotham,
		TextSize = size or 13,
		TextWrapped = true,
		RichText = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		LineHeight = 1.1,
		LayoutOrder = order,
	}, parent)
end

-- 어두운 상자(색 테두리). 안에 text 를 차례로 붙인다
local function tile(parent: Instance, order: number, accent: Color3): Frame
	local box = make("Frame", {
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		LayoutOrder = order,
	}, parent)
	make("UICorner", { CornerRadius = UDim.new(0, 7) }, box)
	make("UIStroke", { Color = accent, Thickness = 1, Transparency = 0.55 }, box)
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 10),
		PaddingRight = UDim.new(0, 9),
		PaddingTop = UDim.new(0, 7),
		PaddingBottom = UDim.new(0, 8),
	}, box)
	make("UIListLayout", { Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }, box)
	return box
end

-- 직업 정보: 액티브(1·2·3번 · 강화 · [집중력] 변형) · 패시브 · 전용 상태

--[[
	카드 글을 칠한다: 지금 레벨 값은 노랑, 다음 레벨 값은 초록 "▸값", [키워드] 하늘색, `스킬` 굵게.
	`AbilityCardDefinitions.Describe` 는 대괄호를 벗겨 키워드 색이 사라지므로 여기서 따로 칠한다.
	없는 카드(level 0)는 Lv1 값을 보인다.
]]
local function cardText(entry: any, level: number, maxLevel: number): string
	local now = math.max(level, 1)
	local nextLevel = if level >= 1 and level < maxLevel then level + 1 else nil
	local content = CardView.BreakSentences(entry.Description or "")
	content = content:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;")
	local slot = 0
	content = content:gsub("{([%d%.%-]+)}(%%?)", function(shown: string, unit: string): string
		slot += 1
		local ladder = entry.Levels and entry.Levels[slot]
		if not ladder or #ladder == 0 then
			return string.format('<font color="%s"><b>%s%s</b></font>', hexOf(GOLD), shown, unit)
		end
		local out = string.format('<font color="%s"><b>%s%s</b></font>', hexOf(GOLD), fmt(ladder[math.min(now, #ladder)]), unit)
		if nextLevel and ladder[nextLevel] then
			out ..= string.format('<font color="rgb(120,220,140)" size="12"> ▸%s%s</font>', fmt(ladder[nextLevel]), unit)
		end
		return out
	end)
	content = content:gsub("%[([^%]]+)%]", '<font color="rgb(120,200,255)">%1</font>')
	content = content:gsub("`([^`]+)`", "<b>%1</b>")
	return content
end

-- 사다리마다 글에서 그 자리 바로 앞 몇 글자(무엇의 값인지)와 뒤 단위(%)
local function ladderLabels(description: string): { { string } }
	local labels = {}
	local last = 1
	for start, finish in description:gmatch("(){[%d%.%-]+}()") do
		local before = description:sub(last, start - 1):gsub("[%[%]`]", ""):gsub("^%s+", ""):gsub("%s+$", "")
		local length = utf8.len(before) or #before
		if length > 12 then
			before = "…" .. before:sub(utf8.offset(before, length - 11) or 1)
		end
		table.insert(labels, { before, if description:sub(finish, finish) == "%" then "%" else "" })
		last = finish
	end
	return labels
end

-- 카드: 실제 카드 모양 + 지금/다음 값 칠한 효과 + 레벨별 수치 + 키워드 풀이 + 배타·파티
function DebugBattlePanel:_showCard(entry: any, level: number, maxLevel: number)
	local body = self:_sideReset()
	local holder = make("Frame", { Size = UDim2.fromOffset(250, 350), BackgroundTransparency = 1, LayoutOrder = 1 }, body)
	CardView.Build(holder, {
		Id = entry.Id,
		Name = entry.Name,
		Grade = entry.Grade,
		ClassId = entry.ClassId,
		Tags = entry.Tags,
		Art = entry.Art,
		Level = level,
		MaxLevel = maxLevel,
		Description = AbilityCardDefinitions.Describe(entry, math.max(level, 1)),
	}, { TextSize = 15 })

	local state = if level == 0 then "보유 안 함 — Lv1 값" elseif level >= maxLevel then string.format("Lv %d/%d 최대", level, maxLevel) else string.format("Lv %d/%d · 초록 ▸ = Lv %d", level, maxLevel, level + 1)
	local effect = tile(body, 2, CardView.GRADE_STYLE[entry.Grade] and CardView.GRADE_STYLE[entry.Grade].Edge or GOLD)
	text(effect, string.format("효과  %s", dim(state)), 1, 13, GOLD, true)
	text(effect, cardText(entry, level, maxLevel), 2, 14, TEXT)

	local ladders = entry.Levels or {}
	if #ladders > 0 then
		local table_ = tile(body, 3, GOLD)
		text(table_, "레벨별 수치", 1, 13, GOLD, true)
		local labels = ladderLabels(entry.Description or "")
		for slot, ladder in ladders do
			local cells = {}
			for at, value in ladder do
				local shown = fmt(value) .. (labels[slot] and labels[slot][2] or "")
				if at == level then
					shown = string.format('<font color="%s"><b><u>%s</u></b></font>', hexOf(GOLD), shown)
				elseif at == level + 1 then
					shown = string.format('<font color="rgb(120,220,140)">%s</font>', shown)
				else
					shown = dim(shown)
				end
				table.insert(cells, shown)
			end
			local caption = labels[slot] and labels[slot][1] or ""
			text(table_, dim(if caption ~= "" then caption else "수치 " .. slot), 2 * slot, 11, DIM)
			text(table_, table.concat(cells, dim("  ·  ")), 2 * slot + 1, 13, TEXT)
		end
	end

	local shown = 0
	for _, name in Keywords.Mentioned(entry.Description or "") do
		local keyword = Keywords.ByName(name)
		if keyword and shown < 6 then
			shown += 1
			local box = tile(body, 10 + shown, C(120, 200, 255))
			text(box, keyword.Name, 1, 13, C(120, 200, 255), true)
			text(box, keyword.Description, 2, 12, DIM)
		end
	end

	local notes = {}
	if entry.Party then
		table.insert(notes, "파티 전제 — 혼자면 효과가 없거나 약하다.")
	end
	if entry.Excludes and #entry.Excludes > 0 then
		local names = {}
		for _, id in entry.Excludes do
			local other = AbilityCardDefinitions.Get(id)
			table.insert(names, other and other.Name or id)
		end
		table.insert(notes, "호환 불가: " .. table.concat(names, ", "))
	end
	if #notes > 0 then
		local box = tile(body, 30, BAD)
		text(box, table.concat(notes, "\n"), 1, 12, TEXT)
	end
end

--=== 창과 파티 탭 ===--
--[[
	2026-11-08 사용자: "프리셋 저장 기능을 만들어두고, 예시 프리셋으로 3개정도 · F2 디버그 패널에서 전부 다 조정 할 수 있어야 해.
	왼쪽 패널에만 안 떠도 되고, 화면 가운데에 떠도 되니까." · "한계 코스트를 8로 설정 후, 각 코스트에 맞춰 직업들을 배치."
	사양: 파티전투_사양.md 4·5절. 시작하면 서버에 StartParty { Party = { Units }, Config = { Foes } } 를 보낸다.

	  왼쪽   직업 목록(역할, 올리면 설명) → 고르고 칸을 눌러 놓는다
	  가운데 6×3 아군 격자(왼쪽이 뒤열 x=6, 오른쪽이 앞열 x=1) · 칸마다 행동 순번 · 놓인 유닛을 누르면 오른쪽에서 편집
	         (눌러서 든 상태에서 다른 칸을 누르면 옮기고, 유닛이 있는 칸이면 자리를 바꾼다)
	  오른쪽 고른 유닛의 스탯 · 카드(레벨 올리고 내리기·빼기·무작위·지우기, 올리면 카드 미리보기)
	  아래   프리셋 줄(예시 3개 + 저장분) · 이름 · 저장/불러오기/지우기
]]

local RED_TEXT = "rgb(255,120,120)"

local function copyUnit(unit: any): any
	local cards = {}
	for _, card in unit.Cards or {} do
		table.insert(cards, { CardId = card.CardId, Level = card.Level })
	end
	return { ClassId = unit.ClassId, X = unit.X, Y = unit.Y, Cards = cards }
end

local function copyUnits(units: { any }): { any }
	local out = {}
	for _, unit in units do
		table.insert(out, copyUnit(unit))
	end
	return out
end

function DebugBattlePanel:_buildParty()
	local win = make("Frame", {
		Name = "Window",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(0.92, 0.92),
		BackgroundColor3 = BG,
		BackgroundTransparency = 0.02,
		BorderSizePixel = 0,
		Visible = false,
	}, self.Gui)
	make("UICorner", { CornerRadius = UDim.new(0, 10) }, win)
	make("UIStroke", { Color = LINE, Thickness = 1 }, win)
	make("UISizeConstraint", { MinSize = Vector2.new(900, 520), MaxSize = Vector2.new(1180, 740) }, win)
	-- 곁 창(카드 미리보기)이 이 창 위에 뜨도록
	self.side.ZIndex = 5
	local pw: any = { Win = win, Cells = {} }
	self.pw = pw

	-- 머리 줄: 탭 셋 · 안내 글 · 탑 오르기 · 전투 시작 · 닫기
	pw.Tabs, pw.Pages = {}, {}
	local head = make("Frame", { Position = UDim2.fromOffset(10, 9), Size = UDim2.new(1, -20, 0, 32), BackgroundTransparency = 1 }, win)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 5), SortOrder = Enum.SortOrder.LayoutOrder }, head)
	for index, tab in TABS do
		local b = button(head, tab.Name, 92, CARD, function()
			self:_setTab(tab.Id)
		end, index)
		b.Name = "Tab_" .. tab.Id
		b.TextSize = 15
		pw.Tabs[tab.Id] = b
		pw.Pages[tab.Id] = make("Frame", { Name = "Page_" .. tab.Id, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false }, win)
	end
	pw.Reason = label(head, "", 0, 10)
	pw.Reason.Size = UDim2.new(1, -3 * 97 - 100 - 150 - 32 - 15, 1, 0)
	-- 짠 파티 그대로 탑 시작 화면으로
	button(head, "탑 오르기", 100, nil, function()
		self:SetOpen(false)
		self.towerUi:SetOpen(true, self.party.Units)
	end, 11)
	pw.Start = button(head, "전투 시작", 150, BAD, function()
		self:_partyStart()
	end, 12)
	pw.Start.Name = "Start"
	pw.Start.TextSize = 15
	button(head, "X", 32, CARD, function()
		self:SetOpen(false)
	end, 13)
	win = pw.Pages.Party -- 아래는 모두 파티 탭 안

	-- 왼쪽: 직업 목록 + 설명
	local left = make("Frame", { Position = UDim2.fromOffset(10, 48), Size = UDim2.new(0, 236, 1, -258), BackgroundTransparency = 1 }, win)
	pw.ClassList = make("ScrollingFrame", {
		Size = UDim2.new(1, 0, 1, -168),
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, left)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, pw.ClassList)
	make("UIListLayout", { Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }, pw.ClassList)
	make("UIPadding", { PaddingLeft = UDim.new(0, 5), PaddingRight = UDim.new(0, 5), PaddingTop = UDim.new(0, 5), PaddingBottom = UDim.new(0, 5) }, pw.ClassList)
	pw.Tip = make("TextLabel", {
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, 160),
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		Text = "",
		RichText = true,
		TextColor3 = TEXT,
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
	}, left)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, pw.Tip)
	make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }, pw.Tip)

	-- 가운데: 6×3 아군 격자
	local mid = make("Frame", { Position = UDim2.fromOffset(256, 48), Size = UDim2.new(1, -636, 1, -258), BackgroundTransparency = 1 }, win)
	make("TextLabel", {
		Size = UDim2.new(0.5, 0, 0, 20),
		BackgroundTransparency = 1,
		Text = "◀ 뒤열 (x=6)",
		TextColor3 = DIM,
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, mid)
	make("TextLabel", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.new(0.5, 0, 0, 20),
		BackgroundTransparency = 1,
		Text = "앞열 (x=1) ▶ 적",
		TextColor3 = DIM,
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextXAlignment = Enum.TextXAlignment.Right,
	}, mid)
	local grid = make("Frame", { Position = UDim2.fromOffset(0, 24), Size = UDim2.new(1, 0, 0, 3 * 66), BackgroundTransparency = 1 }, mid)
	for x = 1, BattleGrid.DEFAULT_WIDTH do
		pw.Cells[x] = {}
		for y = 1, BattleGrid.DEFAULT_HEIGHT do
			local cell = make("TextButton", {
				Size = UDim2.new(1 / 6, -4, 0, 62),
				Position = UDim2.new((BattleGrid.DEFAULT_WIDTH - x) / 6, 2, 0, (y - 1) * 66),
				BackgroundColor3 = C(40, 44, 56),
				BorderSizePixel = 0,
				Text = "",
				RichText = true,
				TextColor3 = DIM,
				Font = Enum.Font.GothamBold,
				TextSize = 12,
				TextWrapped = true,
			}, grid)
			make("UICorner", { CornerRadius = UDim.new(0, 5) }, cell)
			local stroke = make("UIStroke", { Color = GOLD, Thickness = 2, Enabled = false, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, cell)
			cell.Activated:Connect(function()
				self:_partyCell(x, y)
			end)
			pw.Cells[x][y] = { Button = cell, Stroke = stroke }
		end
	end
	local info = make("Frame", { Position = UDim2.fromOffset(0, 24 + 3 * 66 + 8), Size = UDim2.new(1, 0, 1, -(24 + 3 * 66 + 8)), BackgroundTransparency = 1 }, mid)
	make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }, info)
	local function infoText(order: number, color: Color3): TextLabel
		return make("TextLabel", {
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			Text = "",
			RichText = true,
			TextColor3 = color,
			Font = Enum.Font.Gotham,
			TextSize = 13,
			TextWrapped = true,
			TextXAlignment = Enum.TextXAlignment.Left,
			LayoutOrder = order,
		}, info)
	end
	pw.Order = infoText(1, TEXT)
	pw.Hint = infoText(2, DIM)

	-- 오른쪽: 고른 유닛 편집
	pw.Editor = make("ScrollingFrame", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -10, 0, 48),
		Size = UDim2.new(0, 360, 1, -258),
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, win)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, pw.Editor)
	make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }, pw.Editor)
	make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 10) }, pw.Editor)

	-- 아래: 프리셋 줄
	local bottom = make("Frame", { Position = UDim2.new(0, 10, 1, -200), Size = UDim2.new(1, -20, 0, 190), BackgroundTransparency = 1 }, win)
	pw.Persist = make("TextLabel", {
		Size = UDim2.new(1, -430, 0, 18),
		BackgroundTransparency = 1,
		Text = "",
		RichText = true,
		TextColor3 = DIM,
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, bottom)
	pw.PresetList = make("ScrollingFrame", {
		Position = UDim2.fromOffset(0, 20),
		Size = UDim2.new(1, -430, 1, -20),
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, bottom)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, pw.PresetList)
	make("UIListLayout", { Padding = UDim.new(0, 3), SortOrder = Enum.SortOrder.LayoutOrder }, pw.PresetList)
	make("UIPadding", { PaddingLeft = UDim.new(0, 5), PaddingRight = UDim.new(0, 5), PaddingTop = UDim.new(0, 5), PaddingBottom = UDim.new(0, 5) }, pw.PresetList)

	local controls = make("Frame", { AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.new(0, 420, 1, 0), BackgroundTransparency = 1 }, bottom)
	pw.NameBox = make("TextBox", {
		Size = UDim2.new(1, 0, 0, 28),
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		Text = "",
		PlaceholderText = "프리셋 이름 (40자까지)",
		PlaceholderColor3 = DIM,
		TextColor3 = TEXT,
		Font = Enum.Font.Gotham,
		TextSize = 13,
		ClearTextOnFocus = false,
		TextXAlignment = Enum.TextXAlignment.Left,
	}, controls)
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, pw.NameBox)
	make("UIPadding", { PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }, pw.NameBox)
	pw.NameBox:GetPropertyChangedSignal("Text"):Connect(function()
		self.party.Confirm = nil
		pw.Save.Text = "저장"
	end)
	local actions = make("Frame", { Position = UDim2.fromOffset(0, 32), Size = UDim2.new(1, 0, 0, 30), BackgroundTransparency = 1 }, controls)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 5), SortOrder = Enum.SortOrder.LayoutOrder }, actions)
	pw.Save = button(actions, "저장", 140, C(60, 110, 70), function()
		self:_partySave()
	end, 1)
	button(actions, "불러오기", 130, nil, function()
		self:_partyLoad()
	end, 2)
	button(actions, "지우기", 130, nil, function()
		self:_partyDelete()
	end, 3)
	-- 안내·오류 글(예시 설명이 길어서 스크롤)
	local msgBox = make("ScrollingFrame", {
		Position = UDim2.fromOffset(0, 68),
		Size = UDim2.new(1, 0, 0, 122),
		BackgroundColor3 = CARD,
		BorderSizePixel = 0,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, controls)
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, msgBox)
	make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), PaddingTop = UDim.new(0, 4), PaddingBottom = UDim.new(0, 4) }, msgBox)
	pw.Msg = make("TextLabel", {
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Text = "",
		RichText = true,
		TextColor3 = TEXT,
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
	}, msgBox)
end

--=== 편성 상태 ===--

function DebugBattlePanel:_partyUnitAt(x: number, y: number): any
	for _, unit in self.party.Units do
		if unit.X == x and unit.Y == y then
			return unit
		end
	end
	return nil
end

function DebugBattlePanel:_partyUnitOf(classId: string?): any
	for _, unit in self.party.Units do
		if unit.ClassId == classId then
			return unit
		end
	end
	return nil
end

function DebugBattlePanel:_partyMsg(content: string, bad: boolean?)
	self.party.Msg = if bad then string.format('<font color="%s">%s</font>', RED_TEXT, content) else content
	self.pw.Msg.Text = self.party.Msg
end

function DebugBattlePanel:_partyClass(classId: string): any
	for _, entry in self.state.Classes or {} do
		if entry.Id == classId then
			return entry
		end
	end
	return nil
end

-- 칸을 눌렀을 때: 놓기(직업을 고른 채) · 고르기 · 든 유닛 옮기기/자리 바꾸기
function DebugBattlePanel:_partyCell(x: number, y: number)
	local p = self.party
	local at = self:_partyUnitAt(x, y)
	if p.Brush then
		if at then
			self:_partyMsg("직업은 빈 칸에 놓습니다.", true)
			return
		end
		local existing = self:_partyUnitOf(p.Brush)
		if existing then
			existing.X, existing.Y = x, y
		elseif #p.Units >= PartyDefinitions.PARTY_SIZE then
			self:_partyMsg(string.format("파티는 %d명까지입니다. 다른 유닛을 먼저 빼세요.", PartyDefinitions.PARTY_SIZE), true)
			return
		else
			table.insert(p.Units, { ClassId = p.Brush, X = x, Y = y, Cards = {} })
		end
		p.Selected, p.Brush, p.Lifted = p.Brush, nil, false
	elseif at then
		local lifted = self:_partyUnitOf(p.Selected)
		if p.Lifted and lifted and lifted ~= at then
			lifted.X, lifted.Y, at.X, at.Y = at.X, at.Y, lifted.X, lifted.Y
			p.Lifted = false
		elseif p.Lifted and lifted == at then
			p.Lifted = false
		else
			p.Selected, p.Lifted = at.ClassId, true
		end
	else
		local lifted = self:_partyUnitOf(p.Selected)
		if p.Lifted and lifted then
			lifted.X, lifted.Y = x, y
			p.Lifted = false
		end
	end
	self:_partyRefresh()
end

function DebugBattlePanel:_partyRemove(classId: string)
	local p = self.party
	for index, unit in p.Units do
		if unit.ClassId == classId then
			table.remove(p.Units, index)
			break
		end
	end
	if p.Selected == classId then
		p.Selected, p.Lifted = nil, false
	end
	self:_partyRefresh()
end

local function setCardLevel(unit: any, cardId: string, level: number)
	for index, card in unit.Cards do
		if card.CardId == cardId then
			if level <= 0 then
				table.remove(unit.Cards, index)
			else
				card.Level = level
			end
			return
		end
	end
	if level > 0 then
		table.insert(unit.Cards, { CardId = cardId, Level = level })
	end
end

-- 무작위 카드 5장(서로 배타인 카드는 피한다)
local function randomCards(classId: string): { any }
	local rng = Random.new()
	local all: { any } = {}
	for _, grade in { "Essential", "Rare", "Common" } do
		for _, card in AbilityCardDefinitions.GetPool(classId, grade :: any) do
			table.insert(all, card)
		end
	end
	local picked: { any } = {}
	local blocked: { [string]: boolean } = {}
	while #all > 0 and #picked < 5 do
		local card = table.remove(all, rng:NextInteger(1, #all))
		if not blocked[card.Id] then
			table.insert(picked, { CardId = card.Id, Level = rng:NextInteger(1, AbilityCardDefinitions.MaxLevelFor(card)) })
			for _, other in card.Excludes or {} do
				blocked[other] = true
			end
		end
	end
	return picked
end

--=== 그리기 ===--

function DebugBattlePanel:_partyRefresh()
	if not self.open or self.tab ~= "Party" or not self.state then
		return
	end
	local pw, p = self.pw, self.party
	self.partyHover = {}
	self.hoverGui = nil
	self.hoverPaint = nil

	local ok, reason = PartyDefinitions.Validate(p.Units)
	p.Valid = ok
	pw.Reason.Text = if ok then "" elseif #p.Units == 0 then dim(reason or "") else string.format('<font color="%s">%s</font>', RED_TEXT, reason or "")
	pw.Start.BackgroundColor3 = if ok then BAD else C(70, 60, 64)
	pw.Msg.Text = p.Msg
	pw.Save.Text = if p.Confirm then "덮어쓰기? 한 번 더" else "저장"
	local data = p.Data
	pw.Persist.Text = if not data then "저장: 불러오는 중…" elseif data.Persistent then "저장: DataStore (DebugPartyPresets)" else '<font color="rgb(255,190,110)">저장: 이 서버 메모리만</font> — 서버를 닫으면 사라집니다'

	self:_partyClasses()
	self:_partyGrid()
	self:_partyEditor()
	self:_partyPresets()
	for _, d in pw.Pages.Party:GetDescendants() do
		if d:IsA("TextLabel") or d:IsA("TextButton") or d:IsA("TextBox") then
			d.AutoLocalize = false
		end
	end
end

function DebugBattlePanel:_partyTip(classId: string?)
	local tip = self.pw.Tip
	if not classId then
		tip.Text = dim("직업에 마우스를 올리면 역할과 설명이 보입니다.")
		return
	end
	local entry = self:_partyClass(classId)
	tip.Text = string.format(
		"<b>%s</b>  %s\n%s",
		if entry then entry.Name else classId,
		dim(PartyBalance.ROLES[classId] or ""),
		CharacterDefinitions.Get(classId).Description
	)
end

function DebugBattlePanel:_partyClasses()
	local pw, p = self.pw, self.party
	for _, child in pw.ClassList:GetChildren() do
		if child:IsA("TextButton") then
			child:Destroy()
		end
	end
	local order = 0
	for _, entry in self.state.Classes or {} do
		if not PartyBalance.ROLES[entry.Id] then
			continue
		end
		order += 1
		local placed = self:_partyUnitOf(entry.Id) ~= nil
		local brush = p.Brush == entry.Id
		local b = make("TextButton", {
			Size = UDim2.new(1, 0, 0, 42),
			BackgroundColor3 = if brush then BLUE elseif placed then CARD:Lerp(entry.Color, 0.28) else C(44, 48, 62),
			BorderSizePixel = 0,
			Text = string.format('<b>%s</b>\n<font size="11" color="rgb(170,174,190)">%s%s</font>', entry.Name, PartyBalance.ROLES[entry.Id] or "", if placed then " · 배치됨" else ""),
			RichText = true,
			TextColor3 = TEXT,
			Font = Enum.Font.Gotham,
			TextSize = 13,
			TextXAlignment = Enum.TextXAlignment.Left,
			LayoutOrder = order,
		}, pw.ClassList)
		make("UICorner", { CornerRadius = UDim.new(0, 6) }, b)
		make("UIPadding", { PaddingLeft = UDim.new(0, 10) }, b)
		if placed and p.Selected == entry.Id or brush then
			make("UIStroke", { Color = if brush then BLUE else GOLD, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, b)
		end
		b.Activated:Connect(function()
			if placed then
				p.Selected, p.Brush, p.Lifted = entry.Id, nil, false
			else
				p.Brush = if p.Brush == entry.Id then nil else entry.Id
				p.Lifted = false
			end
			self:_partyRefresh()
		end)
		table.insert(self.partyHover, {
			Gui = b,
			Area = pw.ClassList,
			Key = "class:" .. entry.Id,
			Show = function()
				self.side.Visible = false
				self:_partyTip(entry.Id)
			end,
		})
	end
	if not self.sideKey then
		self:_partyTip(nil)
	end
end

function DebugBattlePanel:_partyGrid()
	local pw, p = self.pw, self.party
	local orders: { [any]: number } = {}
	for index, unit in PartyDefinitions.ActionOrder(p.Units) do
		orders[unit] = index
	end
	for x = 1, BattleGrid.DEFAULT_WIDTH do
		for y = 1, BattleGrid.DEFAULT_HEIGHT do
			local cell = pw.Cells[x][y]
			local unit = self:_partyUnitAt(x, y)
			local button_ = cell.Button
			if unit then
				local entry = self:_partyClass(unit.ClassId)
				button_.BackgroundColor3 = if entry then CARD:Lerp(entry.Color, 0.4) else C(60, 64, 80)
				button_.TextColor3 = TEXT
				button_.Text = string.format('<font color="rgb(255,205,90)" size="14">%d</font>  %s\n<font size="11" color="rgb(200,204,216)">카드 %d</font>', orders[unit] or 0, if entry then entry.Name else unit.ClassId, #unit.Cards)
				cell.Stroke.Enabled = p.Selected == unit.ClassId
				cell.Stroke.Color = if p.Lifted then BLUE else GOLD
			else
				button_.BackgroundColor3 = if p.Brush or p.Lifted then C(50, 56, 72) else C(40, 44, 56)
				button_.TextColor3 = DIM
				button_.Text = if x == 1 then "전열" elseif x == BattleGrid.DEFAULT_WIDTH then "후열" else ""
				cell.Stroke.Enabled = false
			end
		end
	end
	local names = {}
	for index, unit in PartyDefinitions.ActionOrder(p.Units) do
		local entry = self:_partyClass(unit.ClassId)
		table.insert(names, string.format("%d %s", index, if entry then entry.Name else unit.ClassId))
	end
	pw.Order.Text = if #names > 0 then "행동 순서  " .. table.concat(names, "  →  ") else dim("행동 순서  (유닛 없음)")
	pw.Hint.Text = if p.Brush then
		"고른 직업을 놓을 빈 칸을 누르세요. (왼쪽 목록에서 다시 누르면 취소)"
		elseif p.Lifted then "유닛을 들었습니다. 옮길 칸을 누르세요 (유닛이 있는 칸이면 자리 바꿈, 다시 누르면 놓기)."
		else "① 왼쪽에서 직업을 고르고 빈 칸을 눌러 놓는다  ② 놓인 유닛을 누르면 오른쪽에서 편집하고 든 상태가 된다  ③ 순번 = 행동 순서(행 위 → 아래, 같은 행은 왼쪽 → 오른쪽)"
end

function DebugBattlePanel:_partyEditor()
	local pw, p = self.pw, self.party
	local editor = pw.Editor
	local scroll = editor.CanvasPosition
	for _, child in editor:GetChildren() do
		if not child:IsA("UIListLayout") and not child:IsA("UIPadding") then
			child:Destroy()
		end
	end
	local unit = self:_partyUnitOf(p.Selected)
	if not unit then
		make("TextLabel", {
			Size = UDim2.new(1, 0, 0, 60),
			BackgroundTransparency = 1,
			Text = "놓인 유닛을 누르면 여기서 카드를 고칩니다.",
			TextColor3 = DIM,
			Font = Enum.Font.Gotham,
			TextSize = 13,
			TextWrapped = true,
		}, editor)
		return
	end
	local entry = self:_partyClass(unit.ClassId)
	local order = 0
	local function nextOrder(): number
		order += 1
		return order
	end
	make("TextLabel", {
		Size = UDim2.new(1, 0, 0, 40),
		BackgroundTransparency = 1,
		Text = string.format('<font size="18" color="%s"><b>%s</b></font>  %s\n%s', hexOf(if entry then entry.Color else TEXT), if entry then entry.Name else unit.ClassId, dim(PartyBalance.ROLES[unit.ClassId] or ""), dim(string.format("칸 (%d, %d)", unit.X, unit.Y))),
		RichText = true,
		TextColor3 = TEXT,
		Font = Enum.Font.Gotham,
		TextSize = 13,
		TextXAlignment = Enum.TextXAlignment.Left,
		LayoutOrder = nextOrder(),
	}, editor)
	-- 스탯은 직업마다 정해져 있다(늘리는 길은 장비뿐 — 탑 화면의 장비)
	local sheet = Gear.Sheet(unit.ClassId)
	local words = { "최대 체력 " .. sheet.Health, "무기 공격력 " .. sheet.Power }
	for _, statId in StatDefinitions.Order do
		if (sheet.Stats[statId] or 0) > 0 then
			table.insert(words, (StatDefinitions.Get(statId) :: any).Name .. " " .. sheet.Stats[statId])
		end
	end
	make("TextLabel", {
		Size = UDim2.new(1, 0, 0, 34),
		BackgroundTransparency = 1,
		Text = table.concat(words, " · "),
		TextColor3 = DIM,
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		LayoutOrder = nextOrder(),
	}, editor)
	local actions = row(editor, nextOrder(), 30)
	button(actions, "무작위 카드", 96, C(60, 110, 70), function()
		unit.Cards = randomCards(unit.ClassId)
		self:_partyRefresh()
	end, 1)
	button(actions, "카드 모두 빼기", 104, nil, function()
		unit.Cards = {}
		self:_partyRefresh()
	end, 2)
	button(actions, "유닛 빼기", 84, BAD, function()
		self:_partyRemove(unit.ClassId)
	end, 3)

	local have: { [string]: number } = {}
	for _, card in unit.Cards do
		have[card.CardId] = card.Level
	end
	for _, grade in { "Essential", "Rare", "Common" } do
		local pool = AbilityCardDefinitions.GetPool(unit.ClassId, grade :: any)
		if #pool == 0 then
			continue
		end
		local style = CardView.GRADE_STYLE[grade]
		make("TextLabel", {
			Size = UDim2.new(1, 0, 0, 20),
			BackgroundTransparency = 1,
			Text = string.format('<font color="#%s">%s</font>  %d장', style.Edge:ToHex(), style.Name, #pool),
			RichText = true,
			TextColor3 = GOLD,
			Font = Enum.Font.GothamBold,
			TextSize = 14,
			TextXAlignment = Enum.TextXAlignment.Left,
			LayoutOrder = nextOrder(),
		}, editor)
		local sorted = table.clone(pool)
		table.sort(sorted, function(a, b)
			return a.Name < b.Name
		end)
		for _, card in sorted do
			local maxLevel = AbilityCardDefinitions.MaxLevelFor(card)
			local level = have[card.Id] or 0
			local line = row(editor, nextOrder(), 30)
			line.BackgroundColor3 = C(70, 58, 112)
			make("UICorner", { CornerRadius = UDim.new(0, 5) }, line)
			local lit = make("UIStroke", { Color = GOLD, Thickness = 1.5, Enabled = false }, line)
			local thumbHolder = make("Frame", { Size = UDim2.fromOffset(28, 28), BackgroundTransparency = 1, LayoutOrder = 1 }, line)
			CardView.Thumb(thumbHolder, card, 28)
			local name = label(line, card.Name, 108, 2, if level > 0 then TEXT else DIM)
			label(line, if level > 0 then string.format("Lv %d/%d", level, maxLevel) else string.format("−/%d", maxLevel), 50, 3, if level > 0 then GOLD else DIM, Enum.TextXAlignment.Center)
			button(line, "−", 26, nil, function()
				setCardLevel(unit, card.Id, level - 1)
				self:_partyRefresh()
			end, 4)
			button(line, "+", 26, nil, function()
				setCardLevel(unit, card.Id, math.min(level + 1, maxLevel))
				self:_partyRefresh()
			end, 5)
			button(line, "최대", 40, nil, function()
				setCardLevel(unit, card.Id, maxLevel)
				self:_partyRefresh()
			end, 6)
			table.insert(self.partyHover, {
				Gui = line,
				Area = editor,
				Key = string.format("card:%s:%d", card.Id, level),
				Show = function()
					self:_showCard(card, level, maxLevel)
				end,
				Paint = function(on: boolean)
					line.BackgroundTransparency = if on then 0.2 else 1
					lit.Enabled = on
					name.TextColor3 = if on then Color3.new(1, 1, 1) elseif level > 0 then TEXT else DIM
				end,
			})
		end
	end
	task.defer(function()
		editor.CanvasPosition = scroll
	end)
end

-- 프리셋 줄: 예시(지울 수 없음) 먼저, 그 뒤 저장분
local function presetEntries(data: any): { any }
	local entries = {}
	for index, example in (if data then data.Examples else PartyDefinitions.Examples()) or {} do
		table.insert(entries, { Key = "E:" .. index, Name = example.Name, Units = example.Units, Example = true, Note = example.Note })
	end
	for _, saved in (if data then data.Presets else nil) or {} do
		table.insert(entries, { Key = "S:" .. saved.Name, Name = saved.Name, Units = saved.Units, Example = false })
	end
	return entries
end

function DebugBattlePanel:_partyPresets()
	local pw, p = self.pw, self.party
	for _, child in pw.PresetList:GetChildren() do
		if child:IsA("TextButton") then
			child:Destroy()
		end
	end
	for index, entry in presetEntries(p.Data) do
		local picked = p.PresetKey == entry.Key
		local b = make("TextButton", {
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundColor3 = if picked then BLUE else C(44, 48, 62),
			BorderSizePixel = 0,
			Text = string.format('%s%s   <font color="rgb(150,154,170)">유닛 %d</font>', if entry.Example then '<font color="rgb(255,205,90)">[예시]</font> ' else "", entry.Name, #entry.Units),
			RichText = true,
			TextColor3 = TEXT,
			Font = Enum.Font.Gotham,
			TextSize = 13,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
			LayoutOrder = index,
		}, pw.PresetList)
		make("UICorner", { CornerRadius = UDim.new(0, 5) }, b)
		make("UIPadding", { PaddingLeft = UDim.new(0, 8) }, b)
		b.Activated:Connect(function()
			p.PresetKey = entry.Key
			p.Confirm = nil
			if not entry.Example then
				pw.NameBox.Text = entry.Name
			end
			self:_partyMsg(entry.Note or "", false)
			self:_partyPresets()
		end)
	end
	for _, d in pw.PresetList:GetDescendants() do
		if d:IsA("TextButton") then
			d.AutoLocalize = false
		end
	end
end

--=== 프리셋 동작 ===--

local function selectedEntry(self: any): any
	for _, entry in presetEntries(self.party.Data) do
		if entry.Key == self.party.PresetKey then
			return entry
		end
	end
	return nil
end

-- 서버 PartyPresets 원격에 요청하고 응답(Presets·Examples·Persistent·Error)을 받아 창을 고친다
function DebugBattlePanel:_presetCall(request: { [string]: any }, okMessage: string?)
	local remote = (self.Remotes :: any):FindFirstChild("PartyPresets")
	if not remote then
		self:_partyMsg("서버에 PartyPresets 원격이 없습니다 (서버를 새로 동기화하세요).", true)
		return
	end
	task.spawn(function()
		local ok, reply = pcall(function()
			return remote:InvokeServer(request)
		end)
		if not ok or type(reply) ~= "table" then
			self:_partyMsg("저장소에 닿지 못했습니다.", true)
			return
		end
		self.party.Data = reply
		if reply.Error then
			self:_partyMsg(reply.Error, true)
		elseif okMessage then
			self:_partyMsg(okMessage, false)
		end
		self:_partyRefresh()
	end)
end

function DebugBattlePanel:_partySave()
	local p = self.party
	local name = self.pw.NameBox.Text:gsub("^%s+", ""):gsub("%s+$", "")
	if name == "" then
		self:_partyMsg("저장할 이름을 적으세요.", true)
		return
	end
	if #p.Units == 0 then
		self:_partyMsg("유닛이 한 명도 없습니다.", true)
		return
	end
	local ok, reason = PartyDefinitions.Validate(p.Units)
	if not ok then
		self:_partyMsg(reason or "파티 구성이 맞지 않습니다.", true)
		return
	end
	for _, entry in presetEntries(p.Data) do
		if entry.Name == name then
			if entry.Example then
				self:_partyMsg("예시와 같은 이름으로는 저장할 수 없습니다.", true)
				return
			end
			if p.Confirm ~= name then
				p.Confirm = name
				self.pw.Save.Text = "덮어쓰기? 한 번 더"
				self:_partyMsg(string.format("'%s' 저장분이 이미 있습니다. 덮어쓰려면 [저장]을 한 번 더 누르세요.", name), false)
				return
			end
		end
	end
	p.Confirm = nil
	p.PresetKey = "S:" .. name
	self:_presetCall({ Op = "Save", Name = name, Units = copyUnits(p.Units) }, string.format("'%s' 저장했습니다.", name))
end

function DebugBattlePanel:_partyLoad()
	local p = self.party
	local entry = selectedEntry(self)
	if not entry then
		self:_partyMsg("불러올 프리셋을 아래 목록에서 고르세요.", true)
		return
	end
	p.Units = copyUnits(entry.Units)
	-- 옛 프리셋(2026-11-28 이전)은 4명이 넘을 수 있다 — 넘치면 뒤쪽 유닛부터 뺀다
	local dropped = 0
	while #p.Units > PartyDefinitions.PARTY_SIZE do
		table.remove(p.Units)
		dropped += 1
	end
	local first = PartyDefinitions.ActionOrder(p.Units)[1]
	p.Selected, p.Brush, p.Lifted, p.Confirm = if first then first.ClassId else nil, nil, false, nil
	self:_partyMsg(
		string.format("'%s' 을 불러왔습니다.%s", entry.Name, if dropped > 0 then string.format(" 4명을 넘어 %d명을 뺐습니다.", dropped) else ""),
		false
	)
	self:_partyRefresh()
end

function DebugBattlePanel:_partyDelete()
	local p = self.party
	local entry = selectedEntry(self)
	if not entry then
		self:_partyMsg("지울 프리셋을 아래 목록에서 고르세요.", true)
		return
	end
	if entry.Example then
		self:_partyMsg("예시 프리셋은 지울 수 없습니다.", true)
		return
	end
	p.Confirm = nil
	p.PresetKey = nil
	self:_presetCall({ Op = "Delete", Name = entry.Name }, string.format("'%s' 지웠습니다.", entry.Name))
end

-- 어느 탭에서나: 짜 놓은 파티와 적으로 전투를 연다. 모자란 게 있으면 그 탭으로 데려간다
function DebugBattlePanel:_partyStart()
	local p = self.party
	local ok, reason = PartyDefinitions.Validate(p.Units)
	if not ok then
		self:_setTab("Party")
		self:_partyMsg(reason or "파티 구성이 맞지 않습니다.", true)
		return
	elseif #self.foes == 0 then
		self.foeMsg = string.format('<font color="%s">적이 없습니다. 왼쪽에서 골라 놓으세요.</font>', RED_TEXT)
		self:_setTab("Foes")
		return
	end
	self:_partyMsg("전투를 시작합니다…", false)
	send({ Kind = "StartParty", Party = { Units = copyUnits(p.Units) }, Config = { Foes = self.foes } })
end

--=== 적 탭 ===--

-- 몹 목록의 묶음. 여기 없는 새 몹은 [그 밖]으로 저절로 들어간다
local FOE_GROUPS = {
	{ "보스", { "Debug", "Callisto", "KingSand" } },
	{ "큰 몹", { "SlimeKing", "KingMoss", "KingBog", "KingOre", "KingFrost", "KingLava" } },
	{ "숲", { "Freshroom", "Oldroom", "VineWolf", "FacelessFrog" } },
	{ "슬라임", { "Slime", "SlimeHard", "SlimeAngry", "SlimePoison", "SlimeFire", "SlimeHealer", "SlimeFrost", "SlimeSmall" } },
	{ "잠식된 슬라임", { "SlimeAshen", "SlimeClinker", "SlimeMourner" } },
}
do
	local known: { [string]: boolean } = {}
	for _, group in FOE_GROUPS do
		for _, id in group[2] :: any do
			known[id] = true
		end
	end
	local rest = {}
	for _, def in EnemyDefinitions.All() do
		if not known[def.Id] then
			table.insert(rest, def.Id)
		end
	end
	if #rest > 0 then
		table.insert(FOE_GROUPS, { "그 밖", rest })
	end
end

local function sizeOf(id: string): (number, number)
	local def = EnemyDefinitions.Get(id)
	if def.Parts then
		return WIDTH, HEIGHT
	end
	local block = def.Block or { 1, 1 }
	return block[1], block[2]
end

local function comma(n: number): string
	local out = tostring(math.floor(n)):reverse():gsub("(%d%d%d)", "%1,"):reverse()
	return (out:gsub("^,", ""))
end

local function scrollList(parent: Instance, name: string, position: UDim2, size: UDim2): ScrollingFrame
	local list = make("ScrollingFrame", {
		Name = name,
		Position = position,
		Size = size,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, parent)
	return list
end

-- 스크롤 자리를 지키며 비운다
local function wipe(list: ScrollingFrame)
	local at = list.CanvasPosition
	list:ClearAllChildren()
	task.defer(function()
		list.CanvasPosition = at
	end)
end

function DebugBattlePanel:_buildPages()
	local pw = self.pw
	local foes, battle = pw.Pages.Foes, pw.Pages.Battle
	pw.FoeList = scrollList(foes, "FoeList", UDim2.fromOffset(10, 50), UDim2.new(0, 290, 1, -60))
	pw.FoeMid = scrollList(foes, "FoeMid", UDim2.fromOffset(310, 50), UDim2.new(1, -650, 1, -60))
	pw.FoeSet = scrollList(foes, "FoeSet", UDim2.new(1, -330, 0, 50), UDim2.new(0, 320, 1, -60))
	pw.BattleLeft = scrollList(battle, "BattleLeft", UDim2.fromOffset(10, 50), UDim2.new(0.6, -15, 1, -60))
	pw.BattleRight = scrollList(battle, "BattleRight", UDim2.new(0.6, 5, 0, 50), UDim2.new(0.4, -15, 1, -60))
end

-- (x, y)에 이 몹을 놓았을 때 겹치는 적(skip 은 빼고 본다)
function DebugBattlePanel:_foeAt(id: string, x: number, y: number, skip: number?): number?
	local w, h = sizeOf(id)
	for index, foe in self.foes do
		local fw, fh = sizeOf(foe.Id)
		if index ~= skip and x < foe.X + fw and foe.X < x + w and y < foe.Y + fh and foe.Y < y + h then
			return index
		end
	end
	return nil
end

function DebugBattlePanel:_foesChanged(message: string?, bad: boolean?)
	self.foeMsg = if not message then "" elseif bad then string.format('<font color="%s">%s</font>', RED_TEXT, message) else message
	if #self.foes > 0 then
		patch({ Foes = self.foes })
	end
	self:_refresh()
end

-- 몹을 놓는다. x·y 가 없으면 앞 열부터 빈 자리를 찾는다. 놓았으면 참
function DebugBattlePanel:_foePlace(id: string, x: number?, y: number?): boolean
	local w, h = sizeOf(id)
	-- 혼자 싸우는 보스는 다른 적과 못 선다: 새로 놓는 쪽만 남긴다
	if isBoss(id) or (self.foes[1] and isBoss(self.foes[1].Id)) then
		table.clear(self.foes)
	end
	local spots: { { number } } = {}
	if x and y then
		spots = { { math.min(x, WIDTH - w + 1), math.min(y, HEIGHT - h + 1) } }
	else
		for front = 1, WIDTH - w + 1 do
			for _, lane in { 2, 1, 3 } do
				if lane + h - 1 <= HEIGHT then
					table.insert(spots, { front, lane })
				end
			end
		end
	end
	for _, spot in spots do
		if not self:_foeAt(id, spot[1], spot[2]) then
			table.insert(self.foes, { Id = id, X = spot[1], Y = spot[2], Health = 0, Power = 0 })
			return true
		end
	end
	return false
end

function DebugBattlePanel:_foesPage()
	local pw, config, foes = self.pw, self.state.Config, self.foes
	local picked = self.foePicked and foes[self.foePicked]

	--== 왼쪽: 몹 전부 ==--
	wipe(pw.FoeList)
	local section = column(pw.FoeList)
	for _, group in FOE_GROUPS do
		local box = section(group[1] :: string)
		for index, id in group[2] :: any do
			local def = EnemyDefinitions.Get(id)
			local w, h = sizeOf(id)
			local line = row(box, index, 38)
			local swatch = make("Frame", { Size = UDim2.new(0, 6, 1, 0), BackgroundColor3 = def.Color, BorderSizePixel = 0, LayoutOrder = 1 }, line)
			make("UICorner", { CornerRadius = UDim.new(0, 3) }, swatch)
			local size = if isBoss(id) then " · 혼자" elseif w * h > 1 then string.format(" · %d×%d칸", w, h) else ""
			local b = button(line, string.format("<b>%s</b>\n%s", def.Name, dim(string.format("체력 %s · 공격 %d%s", comma(def.MaxHealth), def.Power, size))), 0, if self.foeBrush == id then BLUE else nil, function()
				self.foeBrush = if self.foeBrush == id then nil else id
				self.foePicked = nil
				self.foeMsg = if self.foeBrush then string.format("%s — 놓을 칸을 누르세요.", def.Name) else ""
				self:_refresh()
			end, 2)
			b.Name = "Pick_" .. id
			b.Size = UDim2.new(1, -52, 1, 0)
			b.Font = Enum.Font.Gotham
			b.TextXAlignment = Enum.TextXAlignment.Left
			make("UIPadding", { PaddingLeft = UDim.new(0, 8) }, b)
			button(line, "+", 36, C(60, 110, 70), function()
				local ok = self:_foePlace(id)
				self.foePicked = if ok then #self.foes else nil
				self:_foesChanged(if ok then nil else "들어갈 빈 칸이 없습니다.", true)
			end, 3).Name = "Add_" .. id
		end
	end

	--== 가운데: 놓는 판 · 고른 적 ==--
	wipe(pw.FoeMid)
	section = column(pw.FoeMid)
	local board = section(string.format("적 진영  %s", dim(string.format("%d마리 · 왼쪽이 앞 열", #foes))))
	local grid = make("Frame", { Size = UDim2.new(1, 0, 0, HEIGHT * 62), BackgroundTransparency = 1, LayoutOrder = 1 }, board)
	local function cell(name: string, x: number, y: number, w: number, h: number, props: { [string]: any }): TextButton
		local b = make("TextButton", {
			Name = name,
			Size = UDim2.new(w / WIDTH, -4, 0, h * 62 - 4),
			Position = UDim2.new((x - 1) / WIDTH, 2, 0, (y - 1) * 62 + 2),
			BackgroundColor3 = C(40, 44, 56),
			BorderSizePixel = 0,
			Text = "",
			TextColor3 = DIM,
			RichText = true,
			TextWrapped = true,
			Font = Enum.Font.GothamBold,
			TextSize = 12,
		}, grid)
		for key, value in props do
			(b :: any)[key] = value
		end
		make("UICorner", { CornerRadius = UDim.new(0, 5) }, b)
		return b
	end
	for x = 1, WIDTH do
		for y = 1, HEIGHT do
			cell(string.format("Cell_%d_%d", x, y), x, y, 1, 1, { Text = if x == 1 then "앞" elseif x == WIDTH then "뒤" else "" }).Activated:Connect(function()
				if self.foeBrush then
					local ok = self:_foePlace(self.foeBrush, x, y)
					self:_foesChanged(if ok then nil else "그 자리에는 들어가지 않습니다.", true)
				elseif picked then
					local w, h = sizeOf(picked.Id)
					local tx, ty = math.min(x, WIDTH - w + 1), math.min(y, HEIGHT - h + 1)
					if self:_foeAt(picked.Id, tx, ty, self.foePicked) then
						self:_foesChanged("그 자리에는 들어가지 않습니다.", true)
					else
						picked.X, picked.Y = tx, ty
						self:_foesChanged()
					end
				end
			end)
		end
	end
	local function remove(index: number)
		table.remove(foes, index)
		self.foePicked = nil
		self:_foesChanged()
	end
	for index, foe in foes do
		local def = EnemyDefinitions.Get(foe.Id)
		local w, h = sizeOf(foe.Id)
		local health = (if foe.Health > 0 then foe.Health else def.MaxHealth) * config.HealthScale
		local b = cell("Foe_" .. index, foe.X, foe.Y, w, h, {
			BackgroundColor3 = CARD:Lerp(def.Color, 0.45),
			TextColor3 = TEXT,
			ZIndex = 2,
			Text = string.format('%s\n<font size="11" color="rgb(255,205,90)">%s</font>', def.Name, comma(math.max(1, health))),
		})
		if index == self.foePicked then
			make("UIStroke", { Color = GOLD, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, b)
		end
		b.Activated:Connect(function()
			self.foePicked = if self.foePicked == index then nil else index
			self.foeBrush = nil
			self.foeMsg = ""
			self:_refresh()
		end)
		b.MouseButton2Click:Connect(function()
			remove(index)
		end)
	end
	text(board, dim("왼쪽에서 몹을 고르고 칸을 누르면 놓입니다. [+]는 빈 자리에 바로 놓습니다.\n놓인 적: 누르면 고르기(다른 칸을 누르면 옮김) · 오른쪽 클릭하면 빼기"), 2, 12)
	buttons(board, 3, {
		{
			"빈 칸 가득 채우기",
			function()
				local id = self.foeBrush or (picked and picked.Id) or (foes[1] and foes[1].Id)
				if id and not isBoss(id) then
					for _ = 1, WIDTH * HEIGHT do
						self:_foePlace(id)
					end
					self:_foesChanged()
				end
			end,
		},
		{
			"무작위 다섯",
			function()
				local all = {}
				for _, def in EnemyDefinitions.All() do
					if not isBoss(def.Id) then
						table.insert(all, def.Id)
					end
				end
				table.clear(foes)
				self.foePicked = nil
				for _ = 1, 40 do
					if #foes < 5 then
						self:_foePlace(all[math.random(#all)])
					end
				end
				self:_foesChanged()
			end,
		},
		{
			"모두 빼기",
			function()
				table.clear(foes)
				self.foePicked = nil
				self:_foesChanged()
			end,
			BAD,
		},
	})
	if picked then
		local index = self.foePicked :: number
		local def = EnemyDefinitions.Get(picked.Id)
		local box = section(string.format("고른 적  %s", def.Name))
		local function stat(order: number, name: string, key: string, base: number, scale: number)
			local now = if picked[key] > 0 then picked[key] else base
			local line = row(box, order)
			label(line, name, 50, 1)
			numberBox(line, "Foe" .. key, fmt(now), 90, 2, function(n)
				picked[key] = math.floor(n)
				self:_foesChanged()
			end, tostring(base))
			for step, entry in { { "÷2", 0.5 }, { "×2", 2 }, { "×10", 10 } } do
				button(line, entry[1] :: string, 44, nil, function()
					picked[key] = math.clamp(math.floor(now * (entry[2] :: number)), 1, 1e7)
					self:_foesChanged()
				end, 2 + step)
			end
			button(line, "원래대로", 66, nil, function()
				picked[key] = 0
				self:_foesChanged()
			end, 6)
			label(line, if scale ~= 1 then dim(string.format("전투 %s", comma(math.max(1, now * scale)))) else "", 110, 7)
		end
		stat(1, "체력", "Health", def.MaxHealth, config.HealthScale)
		if def.Power > 0 then
			stat(2, "공격력", "Power", def.Power, config.PowerScale)
		end
		buttons(box, 3, {
			{
				"같은 몹 모두에게",
				function()
					for _, foe in foes do
						if foe.Id == picked.Id then
							foe.Health, foe.Power = picked.Health, picked.Power
						end
					end
					self:_foesChanged("같은 몹에 모두 넣었습니다.")
				end,
			},
			{
				"빼기",
				function()
					remove(index)
				end,
				BAD,
			},
		})
	end
	-- 몹 설명: 고른 적이나 놓으려는 몹
	local shown = self.foeBrush or (picked and picked.Id)
	if shown then
		local def = EnemyDefinitions.Get(shown)
		local info = section(string.format("%s  %s", def.Name, dim("설명")))
		local order = 0
		for _, list in { def.Passives or {}, def.Gimmicks or {} } do
			for _, entry in list :: any do
				order += 1
				text(info, string.format("<b>%s</b>\n%s", entry.Name, dim(entry.Description)), order, 12)
			end
		end
		if order == 0 then
			text(info, dim("패시브와 기믹이 없습니다."), 1, 12)
		end
	end

	--== 오른쪽: 전체 설정 ==--
	wipe(pw.FoeSet)
	section = column(pw.FoeSet)
	local arena = section("전장")
	local places = {}
	for index, place in { { "Sky", "하늘" }, { "Field", "지금 서 있는 앞" } } do
		places[index] = { place[2], function()
			patch({ Arena = place[1] })
		end, if config.Arena == place[1] then BLUE else nil } :: any
	end
	buttons(arena, 1, places)
	local scale = section("전체 배율")
	local function ratio(order: number, name: string, key: string, steps: { number })
		local line = row(scale, order)
		label(line, name, 76, 1)
		numberBox(line, key, fmt(config[key]), 56, 2, function(n)
			patch({ [key] = n })
		end)
		for index, step in steps do
			button(line, "×" .. fmt(step), 42, if config[key] == step then BLUE else nil, function()
				patch({ [key] = step })
			end, 2 + index)
		end
	end
	ratio(1, "적 체력", "HealthScale", { 0.1, 1, 10 })
	ratio(2, "적 공격력", "PowerScale", { 0.5, 1, 3 })
	ratio(3, "아군 피해", "AllyDamageScale", { 1, 10, 100 })
	local weapon = row(scale, 4)
	label(weapon, "무기 공격력", 76, 1)
	numberBox(weapon, "WeaponPower", if config.WeaponPower > 0 then tostring(config.WeaponPower) else "", 56, 2, function(n)
		patch({ WeaponPower = n })
	end, "기본")
	label(weapon, dim("비우면 직업·장비 값"), 140, 3)
	local cheats = section("시험 편의")
	for index, entry in {
		{ "God", "아군 무적" },
		{ "NoCooldown", "재사용 대기 없음" },
		{ "Freeze", "적이 행동하지 않음" },
	} do
		toggle(cheats, index, entry[2], config[entry[1]] == true, function(value)
			patch({ [entry[1]] = value })
		end)
	end
	text(cheats, dim("전투 중에 바꿔도 바로 먹습니다. 배율과 편성은 다음 전투부터 먹습니다."), 9, 12)
end

--=== 전투 중 탭 ===--

local STATUS = {
	{ "Bleed", "출혈" },
	{ "Poison", "독" },
	{ "Burn", "화상" },
	{ "Oil", "기름" },
	{ "Shield", "보호막" },
	{ "Groggy", "그로기" },
	{ "Taunt", "도발" },
	{ "Clear", "모두 걷기" },
}

function DebugBattlePanel:_battlePage()
	local pw, state, snapshot = self.pw, self.state, self.snapshot
	wipe(pw.BattleLeft)
	wipe(pw.BattleRight)
	local left, right = column(pw.BattleLeft), column(pw.BattleRight)
	if not state.InBattle or not snapshot then
		text(left(nil), dim("전투 중이 아닙니다. 위쪽 [전투 시작]을 누르세요."), 1)
		return
	end

	local rank: { [string]: number } = {}
	for index, id in snapshot.Party and snapshot.Party.Order or {} do
		rank[id] = index
	end
	local sides: { [string]: { any } } = { Enemy = {}, Ally = {} }
	for _, unit in snapshot.Units or {} do
		if sides[unit.Side] then
			table.insert(sides[unit.Side], unit)
		end
	end
	for _, list in sides do
		table.sort(list, function(a, b)
			local ra, rb = rank[a.Id] or 99, rank[b.Id] or 99
			if ra ~= rb then
				return ra < rb
			elseif #a.Id ~= #b.Id then
				return #a.Id < #b.Id
			end
			return a.Id < b.Id
		end)
	end
	-- 사라진 유닛을 고르고 있었으면 적 전체로
	local target = snapshot.Units[self.statusTarget]
	if not target and self.statusTarget ~= "Enemies" and self.statusTarget ~= "AllAllies" then
		self.statusTarget = "Enemies"
	end

	--== 왼쪽: 적·아군 체력 ==--
	local function unitRow(box: Instance, index: number, unit: any)
		local id, ally = unit.Id, unit.Side == "Ally"
		local line = row(box, index)
		local function set(request: { [string]: any })
			request.Kind, request.Id = "SetHealth", id
			send(request)
		end
		local name = button(line, string.format("%s %s", unit.Name, dim(if unit.X then string.format("%d,%d", unit.X, unit.Y) else "")), 0, if self.statusTarget == id then BLUE else nil, function()
			self.statusTarget = id
			self:_refresh()
		end, 1)
		name.Name = "Unit_" .. id
		name.Size = UDim2.new(1, if ally then -345 else -412, 1, 0)
		name.TextXAlignment = Enum.TextXAlignment.Left
		name.TextWrapped = false
		name.TextTruncate = Enum.TextTruncate.AtEnd
		make("UIPadding", { PaddingLeft = UDim.new(0, 8) }, name)
		if not unit.Alive then
			label(line, dim("쓰러짐"), 80, 2)
			return
		end
		numberBox(line, "Health_" .. id, tostring(unit.Health), 78, 2, function(n)
			-- 최대보다 크게 적으면 최대 체력도 함께 올린다
			set({ Value = n, Max = if n > unit.MaxHealth then n else nil })
		end)
		label(line, "/", 8, 3, DIM)
		numberBox(line, "Max_" .. id, tostring(unit.MaxHealth), 78, 4, function(n)
			set({ Max = math.max(1, n) })
		end)
		if not ally then
			numberBox(line, "Power_" .. id, tostring(unit.Power or 0), 62, 5, function(n)
				set({ Power = n })
			end)
		end
		button(line, "1", 28, nil, function()
			set({ Value = 1 })
		end, 6)
		button(line, "½", 28, nil, function()
			set({ Value = math.max(1, math.floor(unit.MaxHealth / 2)) })
		end, 7)
		button(line, "가득", 40, nil, function()
			set({ Value = unit.MaxHealth })
		end, 8)
		button(line, "처치", 40, BAD, function()
			send({ Kind = "KillEnemy", Id = id })
		end, 9)
	end
	local foes = left(string.format("적  %s", dim(string.format("%d턴 · 체력 / 최대 · 공격력 — 숫자를 눌러 고침", snapshot.Turn or 0))))
	for index, unit in sides.Enemy do
		unitRow(foes, index, unit)
	end
	local mine = left(string.format("아군  %s", dim("체력 / 최대 — 이름을 누르면 오른쪽에서 상태·자원을 줍니다")))
	for index, unit in sides.Ally do
		unitRow(mine, index, unit)
	end

	--== 오른쪽 ==--
	local flow = right("흐름")
	local function kind(name: string, extra: { [string]: any }?): () -> ()
		return function()
			local request: { [string]: any } = { Kind = name }
			for key, value in extra or {} do
				request[key] = value
			end
			send(request)
		end
	end
	buttons(flow, 1, { { "승리", kind("Win"), GOOD }, { "패배", kind("Lose"), BAD }, { "재시작", kind("Restart") }, { "그만두기", kind("End") } })
	buttons(flow, 2, { { "아군 회복", kind("HealAll") }, { "모두 회복", kind("HealAll", { Enemies = true }) }, { "대기 초기화", kind("ClearCooldowns") } })
	local speeds = {}
	local speed = workspace:GetAttribute("CombatTimeScale") or 1
	for index, value in { 0.25, 0.5, 1 } do
		speeds[index] = { if value == 1 then "보통 속도" else "×" .. fmt(value), function()
			workspace:SetAttribute("CombatTimeScale", value)
			self:_refresh()
		end, if speed == value then BLUE else nil } :: any
	end
	buttons(flow, 3, speeds)

	local config = state.Config
	local cheats = right("시험 편의")
	for index, entry in {
		{ "God", "아군 무적" },
		{ "NoCooldown", "재사용 대기 없음" },
		{ "Freeze", "적이 행동하지 않음 (다음 턴부터)" },
	} do
		toggle(cheats, index, entry[2], config[entry[1]] == true, function(value)
			patch({ [entry[1]] = value })
		end)
	end

	-- 몹 더 부르기: 앞뒤 화살표로 고른다(혼자 싸우는 보스는 뺀다)
	local kinds, at = {}, 1
	for _, group in FOE_GROUPS do
		for _, id in group[2] :: any do
			if not isBoss(id) then
				table.insert(kinds, id)
				at = if id == self.spawnId then #kinds else at
			end
		end
	end
	local spawn = right("몹 더 부르기")
	local function step(by: number): () -> ()
		return function()
			self.spawnId = kinds[(at - 1 + by) % #kinds + 1]
			self:_refresh()
		end
	end
	local line = row(spawn, 1)
	button(line, "◀", 34, nil, step(-1), 1)
	label(line, EnemyDefinitions.Get(self.spawnId).Name, 0, 2, GOLD, Enum.TextXAlignment.Center).Size = UDim2.new(1, -34 * 2 - 70 - 15, 1, 0)
	button(line, "▶", 34, nil, step(1), 3)
	button(line, "부르기", 70, C(60, 110, 70), function()
		send({ Kind = "SpawnEnemy", Id = self.spawnId })
	end, 4).Name = "Spawn"

	-- 상태이상
	local status = right(string.format("상태이상  %s", dim(if target then target.Name else "")))
	local targets = {}
	for index, entry in { { "Enemies", "적 전체" }, { "AllAllies", "아군 전체" } } do
		targets[index] = { entry[2], function()
			self.statusTarget = entry[1]
			self:_refresh()
		end, if self.statusTarget == entry[1] then BLUE else nil } :: any
	end
	if target then
		table.insert(targets, { target.Name, function() end, BLUE })
	end
	buttons(status, 1, targets)
	local amount = row(status, 2)
	label(amount, "양", 30, 1)
	numberBox(amount, "StatusAmount", tostring(self.statusAmount), 60, 2, function(n)
		self.statusAmount = math.clamp(math.floor(n), 1, 999)
		self:_refresh()
	end)
	for index, value in { 1, 5, 10, 50 } do
		button(amount, tostring(value), 40, if self.statusAmount == value then BLUE else nil, function()
			self.statusAmount = value
			self:_refresh()
		end, 2 + index)
	end
	for first = 1, #STATUS, 4 do
		local entries = {}
		for index = first, math.min(first + 3, #STATUS) do
			local entry = STATUS[index]
			table.insert(entries, { entry[2], function()
				send({ Kind = "ApplyStatus", Target = if target then "One" else self.statusTarget, UnitId = target and target.Id, Status = entry[1], Amount = self.statusAmount })
			end, if entry[1] == "Clear" then BAD else nil } :: any)
		end
		buttons(status, 2 + first, entries)
	end

	-- 직업 자원: 고른 아군
	if target and target.Side == "Ally" and target.ClassId then
		local ids = ClassResources.ForClass(target.ClassId)
		if #ids > 0 then
			local box = right(string.format("자원  %s", dim(target.Name)))
			for index, id in ids do
				local each = row(box, index, 26)
				label(each, ClassResources.Label(id), 0, 1).Size = UDim2.new(1, -36 - 4 * 41, 1, 0)
				label(each, tostring(target.Stacks and target.Stacks[id] or 0), 36, 2, GOLD, Enum.TextXAlignment.Center)
				for nth, by in { -1, 1, 5 } do
					button(each, if by > 0 then "+" .. by else tostring(by), 36, nil, function()
						send({ Kind = "GiveStack", Id = id, Amount = by, UnitId = target.Id })
					end, 2 + nth)
				end
			end
		end
	end
end

-- 매 프레임: 마우스 아래 직업(설명)·카드(미리보기)를 보인다
function DebugBattlePanel:_pollPartyHover()
	local mouse = UserInputService:GetMouseLocation() - GuiService:GetGuiInset()
	local found = nil
	for _, target in self.partyHover do
		if target.Gui.Parent and inside(target.Area, mouse) and inside(target.Gui, mouse) then
			found = target
			break
		end
	end
	local gui = found and found.Gui
	if gui ~= self.hoverGui then
		if self.hoverPaint then
			self.hoverPaint(false)
		end
		self.hoverGui = gui
		self.hoverPaint = found and found.Paint
		if self.hoverPaint then
			self.hoverPaint(true)
		end
	end
	local key = if found then found.Key else nil
	if key ~= self.sideKey then
		self.sideKey = key
		if found then
			found.Show()
		else
			self.side.Visible = false
			self:_partyTip(nil)
		end
	end
end

return DebugBattlePanel
