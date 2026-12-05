--!strict
--[[
	BossPage — 보스 설명 창(2026-12-05 사용자 그림대로).

	화면 오른쪽을 위아래로 꽉 채운다. 항목마다: 왼쪽 네모 아이콘 · 아이콘 밑단에 맞춘 이름 · 오른쪽 6×3 공격 범위 · 그 아래 전체 폭 설명, 항목 사이는 긴 선.
	위에서 페이즈를, 그 아래에서 기술 · 패시브 · 기믹을 고른다. 이번 턴에 쓰는 기술만 붉다. 조언하는 글을 넣지 않는다.
	설명은 줄마다 '-' 로 시작한다. 색 있는 낱말(상태이상·기술 이름)에 마우스를 올리거나 누르면 왼쪽에 설명이 뜬다.
	그림은 UiSkin 번호표와 BossIcons(아이콘 한 장).
]]

local UiSkin = require(script.Parent.UiSkin)

export type Item = { Key: string, Name: string, Text: string, Area: string?, Homing: boolean?, Now: boolean?, Head: string? }
export type View = {
	Art: string, -- UiSkin 그림 이름 뒤(BossPlate_<Art> · BossTitle_<Art>)
	Name: string,
	Phases: { string }, -- 페이즈 이름들(하나뿐이면 안 보인다)
	Phase: number, -- 보고 있는 페이즈
	Current: number, -- 지금 싸우는 페이즈
	PickPhase: (number) -> (),
	Tabs: { { Name: string, Items: { Item } } },
}

-- 화면 높이를 900 으로 보고 그린다(Fit 이 화면에 맞춰 키운다)
local W, H = 780, 900
local LEFT, TOP = 44, 286
local ICON = 108
local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local RED = Color3.fromRGB(216, 57, 44)

local function make(class: string, props: { [string]: any }, parent: Instance): any
	local instance = Instance.new(class) :: any
	for key, value in props do
		instance[key] = value
	end
	if class == "TextLabel" or class == "TextButton" then
		instance.AutoLocalize = false
	end
	instance.Parent = parent
	return instance
end

local function text(parent: Instance, body: string, size: number, color: Color3, bold: boolean, props: { [string]: any }?): TextLabel
	local label = make("TextLabel", {
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Text = body,
		RichText = true,
		TextWrapped = true,
		TextColor3 = color,
		Font = if bold then Enum.Font.GothamBold else Enum.Font.GothamMedium,
		TextSize = size,
		LineHeight = 1.25,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
	}, parent)
	for key, value in props or {} :: { [string]: any } do
		(label :: any)[key] = value
	end
	return label
end

-- 신호 잇기(lune 자동 시험의 가짜 화면에는 신호가 없다)
local function listen(button: any, event: string, fn: () -> ())
	local ok, signal = pcall(function()
		return button[event]
	end)
	if ok then
		signal:Connect(fn)
	end
end

local BossPage = {}
BossPage.__index = BossPage

-- markup: 설명 글 → RichText([키워드]·숫자 색). BattleHud 것을 받는다(서로 require 하지 않게)
-- word: 상태이상 이름 → { Color, Text }(사전에 없으면 nil)
function BossPage.new(gui: Instance, markup: (string) -> string, word: ((string) -> { Color: string, Text: string }?)?)
	local root = make("Frame", {
		Name = "BossInfo",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(W, H),
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		Active = true,
		Visible = false,
		ZIndex = 30,
	}, gui)
	-- 종이 가장자리는 왼쪽만 보이게 나머지 세 변은 화면 밖으로 민다
	local paper = make("ImageLabel", { Position = UDim2.fromOffset(0, -10), Size = UDim2.new(1, 12, 1, 20), BackgroundColor3 = INK, BorderSizePixel = 0 }, root)
	UiSkin.Set(paper, "BossPage")
	-- 낱말 설명(창 왼쪽 바깥). 종이는 창과 같다
	local tip = make("ImageLabel", {
		Name = "BossWord",
		AnchorPoint = Vector2.new(1, 0),
		Size = UDim2.fromOffset(420, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = INK,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 31,
	}, gui)
	UiSkin.Set(tip, "Dock")
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }, tip)
	make("UIPadding", { PaddingLeft = UDim.new(0, 24), PaddingRight = UDim.new(0, 22), PaddingTop = UDim.new(0, 18), PaddingBottom = UDim.new(0, 22) }, tip)
	local self = setmetatable({
		Root = root,
		Tip = tip,
		TipScale = make("UIScale", {}, tip) :: UIScale,
		TipName = text(tip, "", 28, BONE, true, { LayoutOrder = 1 }),
		TipBody = text(tip, "", 22, BONE, false, { LayoutOrder = 2 }),
		drawn = "",
		high = 720,
		word = word,
		Scale = make("UIScale", {}, root) :: UIScale,
		markup = markup,
		tab = "",
		view = nil :: View?,
		content = nil :: Frame?,
	}, BossPage)
	return self
end

export type BossPage = typeof(BossPage.new(Instance.new("Folder"), tostring))

-- 화면 높이에 맞춘다(좁은 화면에서는 폭의 6할을 넘지 않게)
function BossPage.Fit(self: BossPage, view: Vector2)
	self.Scale.Scale = math.min(view.Y / H, view.X * 0.6 / W)
	self.TipScale.Scale = self.Scale.Scale
	self.high = view.Y
	self.Root.Size = UDim2.fromOffset(W, view.Y / self.Scale.Scale)
end

function BossPage.IsOpen(self: BossPage): boolean
	return self.Root.Visible
end

function BossPage.IsOver(self: BossPage, point: Vector2): boolean
	local at, size = self.Root.AbsolutePosition, self.Root.AbsoluteSize
	return self.Root.Visible and point.X >= at.X and point.X <= at.X + size.X and point.Y >= at.Y and point.Y <= at.Y + size.Y
end

function BossPage.Hide(self: BossPage)
	self.Root.Visible = false
	self:_tip(nil, nil)
end

-- 긴 선(손으로 그은 붓줄)
local function rule(parent: Instance, order: number)
	local line = make("ImageLabel", {
		Size = UDim2.new(1, 0, 0, 7),
		BackgroundColor3 = BONE,
		BackgroundTransparency = 0.5,
		BorderSizePixel = 0,
		ImageColor3 = BONE,
		ImageTransparency = 0.15,
		LayoutOrder = order,
	}, parent)
	UiSkin.Set(line, "Brush")
end

-- 위쪽: 삽화 · 이름 · 낱말
function BossPage._hero(self: BossPage, page: Frame, view: View, names: { string })
	local plate = make("ImageLabel", {
		Position = if view.Art == "Callisto" then UDim2.fromOffset(278, -268) else UDim2.fromOffset(250, -150),
		Size = UDim2.fromOffset(540, 540),
		BackgroundTransparency = 1,
	}, page)
	UiSkin.Set(plate, "BossPlate_" .. view.Art)
	local phases = make("Frame", { Position = UDim2.fromOffset(LEFT + 2, 54), Size = UDim2.fromOffset(500, 36), BackgroundTransparency = 1 }, page)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 22) }, phases)
	for i, name in view.Phases do
		local here = i == view.Phase
		local button = make("TextButton", {
			Size = UDim2.fromOffset(0, 34),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = name,
			TextColor3 = if i == view.Current then RED else BONE,
			TextTransparency = if here then 0 else 0.5,
			Font = Enum.Font.GothamBold,
			TextSize = 24,
			LayoutOrder = i,
		}, phases)
		if here and #view.Phases > 1 then
			local line = make("ImageLabel", { Position = UDim2.new(0, -4, 1, -5), Size = UDim2.new(1, 12, 0, 6), BackgroundColor3 = BONE, BorderSizePixel = 0, ImageColor3 = button.TextColor3 }, button)
			UiSkin.Set(line, "Brush")
		end
		listen(button, "Activated", function()
			view.PickPhase(i)
		end)
	end
	local close = make("TextButton", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -16, 0, 14),
		Size = UDim2.fromOffset(52, 52),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
		Text = "✕",
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 30,
		ZIndex = 5,
	}, page)
	listen(close, "Activated", function()
		self:Hide()
	end)
	local title = make("ImageLabel", { Position = UDim2.fromOffset(LEFT - 4, 98), Size = UDim2.fromOffset(if view.Art == "Callisto" then 354 else 262, 94), BackgroundTransparency = 1 }, page)
	if not UiSkin.Set(title, "BossTitle_" .. view.Art) then
		title:Destroy()
		text(page, view.Name, 76, BONE, true, { Position = UDim2.fromOffset(LEFT - 2, 98), Size = UDim2.fromOffset(600, 90) })
	end
	local row = make("Frame", { Position = UDim2.fromOffset(LEFT, 218), Size = UDim2.new(1, -LEFT * 2, 0, 46), BackgroundTransparency = 1 }, page)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 34) }, row)
	for i, name in names do
		local here = name == self.tab
		local button = make("TextButton", {
			Size = UDim2.fromOffset(0, 46),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = name,
			TextColor3 = BONE,
			TextTransparency = if here then 0 else 0.45,
			Font = Enum.Font.GothamBold,
			TextSize = 30,
			LayoutOrder = i,
		}, row)
		if here then
			local brush = make("ImageLabel", { Position = UDim2.new(0, -6, 1, -8), Size = UDim2.new(1, 18, 0, 9), BackgroundColor3 = RED, BorderSizePixel = 0, ImageColor3 = RED }, button)
			UiSkin.Set(brush, "Brush")
		end
		listen(button, "MouseEnter", function()
			button.TextTransparency = if here then 0 else 0.1
		end)
		listen(button, "MouseLeave", function()
			button.TextTransparency = if here then 0 else 0.45
		end)
		listen(button, "Activated", function()
			if not here then
				self.tab = name
				self:_tip(nil, nil)
				self:_draw()
			end
		end)
	end
end

-- 낱말 설명 띄우기(name = nil 이면 거둔다). 상태이상은 사전에서, 기술·패시브 이름은 이 창의 항목에서 찾는다
function BossPage._find(self: BossPage, name: string): { Color: string, Text: string }?
	local found = if self.word then self.word(name) else nil
	if found then
		return found
	end
	for _, tab in (self.view :: View).Tabs do
		for _, item in tab.Items do
			if item.Name == name then
				return { Color = "#9cc4f0", Text = item.Text }
			end
		end
	end
	return nil
end

function BossPage._tip(self: BossPage, name: string?, at: GuiObject?)
	local info = if name then self:_find(name) else nil
	self.Tip.Visible = info ~= nil
	if not info or not at then
		return
	end
	self.TipName.Text = string.format('<font color="%s">%s</font>', info.Color, name :: string)
	self.TipBody.Text = self.markup(info.Text)
	self.Tip.Position = UDim2.fromOffset(self.Root.AbsolutePosition.X - 10, math.min(at.AbsolutePosition.Y - 20, self.high * 0.62))
end

-- 설명 한 줄: '-' + 낱말들. [상태이상]·`기술 이름` 은 색 있는 단추라 올리거나 누르면 설명이 뜬다
function BossPage._line(self: BossPage, parent: Instance, row: string, order: number)
	local body = row:match("^%s*(.*)$") :: string
	local indent = (#row - #body) * 5
	local holder = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = order }, parent)
	text(holder, "-", 25, BONE, true, { AutomaticSize = Enum.AutomaticSize.None, Position = UDim2.fromOffset(indent, 0), Size = UDim2.fromOffset(20, 34), TextYAlignment = Enum.TextYAlignment.Center, TextTransparency = 0.35 })
	local flow = make("Frame", { Position = UDim2.fromOffset(indent + 22, 0), Size = UDim2.new(1, -indent - 22, 0, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, holder)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Wraps = true }, flow)
	local n = 0
	local function piece(class: string, content: string): any
		n += 1
		return make(class, {
			Size = UDim2.fromOffset(0, 34),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			RichText = true,
			Text = content,
			TextColor3 = BONE,
			Font = Enum.Font.GothamMedium,
			TextSize = 25,
			LayoutOrder = n,
		}, flow)
	end
	local function plain(part: string)
		for word, gap in part:gmatch("(%S*)(%s*)") do
			if word ~= "" or gap ~= "" then
				piece("TextLabel", self.markup(word) .. (if gap ~= "" then "\u{00A0}" else ""))
			end
		end
	end
	local from = 1
	for start, mark, name, stop in body:gmatch("()([%[`])([^%]`]+)[%]`]()") do
		plain(body:sub(from, (start :: any) - 1))
		from = stop :: any
		local button = piece("TextButton", self.markup(if mark == "[" then "[" .. name .. "]" else "`" .. name .. "`"))
		if self:_find(name) then
			listen(button, "MouseEnter", function()
				self:_tip(name, button)
			end)
			listen(button, "MouseLeave", function()
				self:_tip(nil, nil)
			end)
			listen(button, "Activated", function()
				self:_tip(name, button)
			end)
		end
	end
	plain(body:sub(from))
end

-- 공격 범위: 아군 칸 6×3, 맞는 칸은 붉게(이름 오른쪽 끝)
local CELL, GAP = 28, 4
-- 유도 기술은 노린 사람이 선 칸(4, 2)에 흰 점
function BossPage._area(self: BossPage, parent: Instance, area: string, homing: boolean?)
	local board = make("Frame", {
		Name = "Area",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.fromScale(1, 1),
		Size = UDim2.fromOffset(6 * (CELL + GAP) - GAP, 3 * (CELL + GAP) - GAP),
		BackgroundTransparency = 1,
	}, parent)
	for y, row in area:split("|") do
		for x = 1, 6 do
			local hit = row:sub(x, x) == "#"
			make("Frame", {
				Position = UDim2.fromOffset((x - 1) * (CELL + GAP), (y - 1) * (CELL + GAP)),
				Size = UDim2.fromOffset(CELL, CELL),
				BackgroundColor3 = if hit then RED else BONE,
				BackgroundTransparency = if hit then 0 else 0.86,
				BorderSizePixel = 0,
			}, board)
			if homing and x == 4 and y == 2 then
				make("Frame", {
					Position = UDim2.fromOffset((x - 1) * (CELL + GAP) + 8, (y - 1) * (CELL + GAP) + 8),
					Size = UDim2.fromOffset(CELL - 16, CELL - 16),
					BackgroundColor3 = BONE,
					BorderSizePixel = 0,
					ZIndex = 2,
				}, board)
			end
		end
	end
end

-- 항목 하나: [아이콘] 이름(아이콘 밑단) / 설명(전체 폭)
function BossPage._item(self: BossPage, body: Instance, item: Item, order: number)
	local box = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = order }, body)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 12) }, box)
	local top = make("Frame", { Size = UDim2.new(1, 0, 0, ICON), BackgroundTransparency = 1, LayoutOrder = 1 }, box)
	local icon = make("ImageLabel", { Size = UDim2.fromOffset(ICON, ICON), BackgroundTransparency = 1 }, top)
	local x = ICON + 20
	if not UiSkin.Icon(icon, item.Key) then -- 이야기처럼 그림이 없는 항목은 이름만
		icon:Destroy()
		x = 0
		top.Size = UDim2.new(1, 0, 0, 48)
	end
	local name = item.Name
	if item.Head then
		name = string.format('<font size="21" transparency="0.45">%s</font>\n%s', item.Head, name)
	end
	text(top, name, 37, if item.Now then RED else BONE, true, {
		AutomaticSize = Enum.AutomaticSize.None,
		Position = UDim2.fromOffset(x, 0),
		Size = UDim2.new(1, -x - (if item.Area then 6 * (CELL + GAP) + 16 else 0), 1, 0),
		LineHeight = 1.05,
		TextYAlignment = Enum.TextYAlignment.Bottom,
	})
	if item.Area then
		self:_area(top, item.Area, item.Homing)
	end
	local lines = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = 2 }, box)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }, lines)
	for i, row in item.Text:split("\n") do
		self:_line(lines, row, i)
	end
end

function BossPage._draw(self: BossPage)
	local view = self.view
	if not view then
		return
	end
	local names: { string } = {}
	local items: { Item }? = nil
	for _, tab in view.Tabs do
		if #tab.Items > 0 then
			table.insert(names, tab.Name)
			items = if tab.Name == self.tab then tab.Items else items
		end
	end
	if not items then -- 처음 열었거나 그 장이 없어졌다 → 첫 장
		self.tab = view.Tabs[1].Name
		items = view.Tabs[1].Items
	end
	-- 새 스냅샷이 와도 읽던 자리를 지킨다
	local old = self.content
	local oldScroll = old and old:FindFirstChildWhichIsA("ScrollingFrame")
	local scrollAt = if oldScroll and old and old.Name == self.tab then (oldScroll :: ScrollingFrame).CanvasPosition else Vector2.zero
	if old then
		old:Destroy()
	end
	local page = make("Frame", { Name = self.tab, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, self.Root) :: Frame
	self.content = page
	self:_hero(page, view, names)
	local body = make("ScrollingFrame", {
		Position = UDim2.fromOffset(LEFT, TOP),
		Size = UDim2.new(1, -LEFT - 14, 1, -TOP),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = BONE,
		ScrollingDirection = Enum.ScrollingDirection.Y,
	}, page)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 20) }, body)
	make("UIPadding", { PaddingRight = UDim.new(0, 30), PaddingTop = UDim.new(0, 4), PaddingBottom = UDim.new(0, 40) }, body)
	for i, item in items :: { Item } do
		rule(body, i * 2 - 1)
		self:_item(body, item, i * 2)
	end
	body.CanvasPosition = scrollAt
end

function BossPage.Show(self: BossPage, view: View)
	self.view = view
	-- 전투 중 스냅샷이 올 때마다 불린다: 내용이 같으면 그대로 둔다(깜빡임·읽던 자리·낱말 설명을 지킨다)
	local all = { view.Name, tostring(view.Phase), tostring(view.Current) }
	for _, tab in view.Tabs do
		for _, item in tab.Items do
			table.insert(all, item.Name .. (if item.Now then "!" else "") .. item.Text)
		end
	end
	local drawn = table.concat(all, "|")
	if drawn ~= self.drawn then
		self.drawn = drawn
		self:_tip(nil, nil)
		self:_draw()
	end
	self.Root.Visible = true
end

return BossPage
