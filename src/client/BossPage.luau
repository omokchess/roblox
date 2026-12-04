--!strict
--[[
	BossPage — 보스 설명 낱장(2026-12-04 사용자 "그 보스 설명 그걸 수정해줘 … 너무 난해해" → 같은 날 "공략 탭은 그냥 없애줘").

	위에 삽화와 이름, 아래에 기술 목록(이름 · 맞는 범위 · 피해). 이번 턴에 쓰는 기술만 붉다. 줄을 누르면 설명이 펼쳐진다.
	특성·이야기는 아래 낱말로 넘긴다. 조언하는 글을 넣지 않는다. 상자·꼬리표·색 막대를 쓰지 않는다. 그림은 UiSkin 번호표.
]]

local UiSkin = require(script.Parent.UiSkin)

export type Item = { Name: string, Text: string, Number: string?, More: string?, Now: boolean?, Head: string? }
export type View = {
	Art: string, -- UiSkin 그림 이름 뒤(BossPlate_<Art> · BossTitle_<Art>)
	Name: string,
	Sub: string,
	Tabs: { { Name: string, Items: { Item } } },
}

local W, H = 560, 640
local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local RED = Color3.fromRGB(216, 57, 44)
local LEFT = 38
local TOP = 268 -- 목록이 시작하는 높이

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
		LineHeight = 1.2,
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
function BossPage.new(gui: Instance, markup: (string) -> string)
	local root = make("ImageLabel", {
		Name = "BossPage",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -36, 0.5, -10),
		Size = UDim2.fromOffset(W, H),
		BackgroundColor3 = INK,
		BorderSizePixel = 0,
		Active = true,
		Visible = false,
		ZIndex = 12,
	}, gui)
	UiSkin.Set(root, "BossPage")
	local self = setmetatable({
		Root = root,
		Scale = make("UIScale", {}, root) :: UIScale,
		markup = markup,
		tab = "",
		open = {} :: { [string]: boolean },
		view = nil :: View?,
		content = nil :: Frame?,
	}, BossPage)
	return self
end

export type BossPage = typeof(BossPage.new(Instance.new("Folder"), tostring))

function BossPage.IsOpen(self: BossPage): boolean
	return self.Root.Visible
end

function BossPage.IsOver(self: BossPage, point: Vector2): boolean
	local at, size = self.Root.AbsolutePosition, self.Root.AbsoluteSize
	return self.Root.Visible and point.X >= at.X and point.X <= at.X + size.X and point.Y >= at.Y and point.Y <= at.Y + size.Y
end

function BossPage.Hide(self: BossPage)
	self.Root.Visible = false
	self.tab = ""
	self.open = {}
end

-- 아래 낱말 하나(고른 것은 밝고 붓줄이 그어진다)
function BossPage._word(self: BossPage, parent: Instance, label: string, on: boolean, order: number, press: () -> ())
	local button = make("TextButton", {
		Size = UDim2.fromOffset(0, 30),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Text = label,
		TextColor3 = BONE,
		TextTransparency = if on then 0 else 0.45,
		Font = Enum.Font.GothamBold,
		TextSize = 17,
		LayoutOrder = order,
	}, parent)
	if on then
		local brush = make("ImageLabel", {
			Position = UDim2.new(0, -5, 1, -6),
			Size = UDim2.new(1, 14, 0, 6),
			BackgroundColor3 = RED,
			BorderSizePixel = 0,
			ImageColor3 = RED,
		}, button)
		UiSkin.Set(brush, "Brush")
	else
		listen(button, "MouseEnter", function()
			button.TextTransparency = 0.1
		end)
		listen(button, "MouseLeave", function()
			button.TextTransparency = 0.45
		end)
	end
	listen(button, "Activated", press)
end

function BossPage._scroll(self: BossPage, parent: Instance): ScrollingFrame
	local frame = make("ScrollingFrame", {
		Position = UDim2.fromOffset(LEFT, TOP),
		Size = UDim2.new(1, -LEFT - 22, 0, H - 66 - TOP),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 3,
		ScrollBarImageColor3 = BONE,
		ScrollingDirection = Enum.ScrollingDirection.Y,
	}, parent)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 12) }, frame)
	make("UIPadding", { PaddingRight = UDim.new(0, 16) }, frame)
	return frame
end

-- 위쪽: 삽화 · 이름
function BossPage._hero(self: BossPage, page: Frame, view: View)
	local window = make("Frame", { Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -8), BackgroundTransparency = 1, ClipsDescendants = true }, page)
	local plate = make("ImageLabel", {
		Position = if view.Art == "Callisto" then UDim2.fromOffset(196, -190) else UDim2.fromOffset(150, -122),
		Size = UDim2.fromOffset(420, 420),
		BackgroundTransparency = 1,
	}, window)
	UiSkin.Set(plate, "BossPlate_" .. view.Art)
	text(page, view.Sub, 17, RED, true, { Position = UDim2.fromOffset(LEFT + 2, 146), Size = UDim2.fromOffset(300, 20) })
	local title = make("ImageLabel", { Position = UDim2.fromOffset(LEFT - 4, 172), Size = UDim2.fromOffset(if view.Art == "Callisto" then 264 else 196, 70), BackgroundTransparency = 1 }, page)
	if not UiSkin.Set(title, "BossTitle_" .. view.Art) then
		title:Destroy()
		text(page, view.Name, 56, BONE, true, { Position = UDim2.fromOffset(LEFT - 2, 172), Size = UDim2.fromOffset(420, 60) })
	end
end

-- 아래쪽: 이름 + 한 줄 + 오른쪽 피해. 누르면 설명이 펼쳐진다
function BossPage._list(self: BossPage, page: Frame, items: { Item })
	local body = self:_scroll(page)
	local head: string? = nil
	for i, item in items do
		if item.Head and item.Head ~= head then
			text(body, item.Head, 14, BONE, true, { LayoutOrder = i * 2 - 1, TextTransparency = 0.45 })
		end
		head = item.Head
		local key = self.tab .. item.Name
		local open = self.open[key] == true and item.More ~= nil
		local button = make("TextButton", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, Text = "", LayoutOrder = i * 2 }, body)
		make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 1) }, button)
		local top = make("Frame", { Size = UDim2.new(1, 0, 0, 24), BackgroundTransparency = 1, LayoutOrder = 1 }, button)
		local color = if item.Now then RED else BONE
		text(top, item.Name, 19, color, true, { Size = UDim2.new(1, -60, 0, 24) })
		if item.Number then
			text(top, item.Number, 30, color, false, {
				Font = Enum.Font.GrenzeGotisch,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 0, 0, -4),
				Size = UDim2.fromOffset(60, 32),
				TextXAlignment = Enum.TextXAlignment.Right,
			})
		end
		text(button, self.markup(item.Text), 15, BONE, false, { LayoutOrder = 2, TextTransparency = 0.2 })
		if open then
			text(button, self.markup(item.More :: string), 14, BONE, false, { LayoutOrder = 3, TextTransparency = 0.35 })
		end
		listen(button, "Activated", function()
			if item.More then
				self.open[key] = not open
				self:_draw()
			end
		end)
	end
end

function BossPage._draw(self: BossPage)
	local view = self.view
	if not view then
		return
	end
	-- 펼치거나 새 스냅샷이 와도 읽던 자리를 지킨다
	local old = self.content
	local oldScroll = old and old:FindFirstChildWhichIsA("ScrollingFrame")
	local scrollAt = if oldScroll and old and old.Name == self.tab then (oldScroll :: ScrollingFrame).CanvasPosition else Vector2.zero
	if old then
		old:Destroy()
	end
	local page = make("Frame", { Name = self.tab, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, self.Root) :: Frame
	self.content = page
	self:_hero(page, view)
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
		page.Name = self.tab
		items = view.Tabs[1].Items
	end
	self:_list(page, items :: { Item })
	local foot = make("Frame", { Position = UDim2.new(0, LEFT, 1, -52), Size = UDim2.new(1, -LEFT * 2, 0, 30), BackgroundTransparency = 1 }, page)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 26) }, foot)
	for i, name in names do
		self:_word(foot, name, name == self.tab, i, function()
			if self.tab ~= name then
				self.tab = name
				self:_draw()
			end
		end)
	end
	local scroll = page:FindFirstChildWhichIsA("ScrollingFrame")
	if scroll then
		(scroll :: ScrollingFrame).CanvasPosition = scrollAt
	end
end

function BossPage.Show(self: BossPage, view: View)
	self.view = view
	self:_draw()
	self.Root.Visible = true
end

return BossPage
