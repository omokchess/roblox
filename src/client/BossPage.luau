--!strict
--[[
	BossPage — 보스 설명 낱장(2026-12-04 사용자 "그냥 그 보스 설명 그걸 수정해줘 … 너무 난해해").

	옛 창은 부위 탭 × 액티브/패시브/기믹 탭 × 꼬리표라 무엇부터 읽을지 몰랐다. 이제 첫 장은 세 가지뿐이다:
	이번 턴에 오는 것 · 이기는 법 서너 줄. 나머지(기술·특성·이야기)는 아래 낱말을 눌러 넘기고, 줄을 누르면 자세한 글이 펼쳐진다.
	그림체: 검은 목판을 파낸 흰 선, 붉은색은 이번 턴에만. 상자·꼬리표·색 막대를 쓰지 않는다. 그림은 UiSkin 번호표.
]]

local UiSkin = require(script.Parent.UiSkin)

export type Item = { Name: string, Text: string, More: string?, Now: boolean?, Head: string? }
export type View = {
	Art: string, -- UiSkin 그림 이름 뒤(BossPlate_<Art> · BossTitle_<Art>)
	Name: string,
	Sub: string,
	Now: { Item }, -- 이번 턴에 쓰는 기술
	Guide: { { string } }, -- { 굵은 말, 이어지는 말 }
	Tabs: { { Name: string, Items: { Item } } },
}

local W, H = 560, 640
local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local RED = Color3.fromRGB(216, 57, 44)
local LEFT = 38
local FIRST = "공략"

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
		tab = FIRST,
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
	self.tab = FIRST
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

function BossPage._scroll(self: BossPage, parent: Instance, top: number, gap: number): ScrollingFrame
	local frame = make("ScrollingFrame", {
		Position = UDim2.fromOffset(LEFT, top),
		Size = UDim2.new(1, -LEFT - 22, 0, H - 66 - top),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 3,
		ScrollBarImageColor3 = BONE,
		ScrollingDirection = Enum.ScrollingDirection.Y,
	}, parent)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, gap) }, frame)
	make("UIPadding", { PaddingRight = UDim.new(0, 16) }, frame)
	return frame
end

-- 첫 장: 삽화 · 이름 · 이번 턴 · 이기는 법
function BossPage._first(self: BossPage, page: Frame, view: View)
	local window = make("Frame", { Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -8), BackgroundTransparency = 1, ClipsDescendants = true }, page)
	local plate = make("ImageLabel", { Position = if view.Art == "Callisto" then UDim2.fromOffset(186, -154) else UDim2.fromOffset(134, -104), Size = UDim2.fromOffset(430, 430), BackgroundTransparency = 1 }, window)
	UiSkin.Set(plate, "BossPlate_" .. view.Art)
	text(page, view.Sub, 17, RED, true, { Position = UDim2.fromOffset(LEFT + 2, 182), Size = UDim2.fromOffset(300, 20) })
	local title = make("ImageLabel", { Position = UDim2.fromOffset(LEFT - 4, 208), Size = UDim2.fromOffset(300, 70), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit }, page)
	if UiSkin.Set(title, "BossTitle_" .. view.Art) then
		title.Size = UDim2.fromOffset(if view.Art == "Callisto" then 264 else 196, 70)
	else
		title:Destroy()
		text(page, view.Name, 56, BONE, true, { Position = UDim2.fromOffset(LEFT - 2, 208), Size = UDim2.fromOffset(420, 60) })
	end
	local body = self:_scroll(page, 304, 6)
	local order = 0
	for _, now in view.Now do
		order += 2
		text(body, "이번 턴, " .. now.Name, 20, RED, true, { LayoutOrder = order })
		text(body, self.markup(now.Text), 16, BONE, false, { LayoutOrder = order + 1 })
	end
	make("Frame", { Size = UDim2.new(1, 0, 0, 8), BackgroundTransparency = 1, LayoutOrder = 90 }, body)
	for i, tip in view.Guide do
		local row = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = 100 + i }, body)
		text(row, tostring(i), 34, BONE, false, { Font = Enum.Font.GrenzeGotisch, Position = UDim2.fromOffset(0, -8), Size = UDim2.fromOffset(28, 34) })
		text(row, string.format("<b>%s</b> %s", tip[1], self.markup(tip[2])), 16, BONE, false, { Position = UDim2.fromOffset(32, 0), Size = UDim2.new(1, -32, 0, 0) })
	end
end

-- 나머지 장: 이름 + 한 줄. 누르면 자세한 글이 펼쳐진다
function BossPage._list(self: BossPage, page: Frame, view: View, items: { Item })
	text(page, view.Name, 26, BONE, true, { Position = UDim2.fromOffset(LEFT, 30), Size = UDim2.fromOffset(400, 32) })
	local body = self:_scroll(page, 82, 14)
	local head: string? = nil
	for i, item in items do
		if item.Head and item.Head ~= head then
			text(body, item.Head, 14, RED, true, { LayoutOrder = i * 2 - 1 })
		end
		head = item.Head
		local key = self.tab .. item.Name
		local open = self.open[key] == true and item.More ~= nil
		local button = make("TextButton", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, Text = "", LayoutOrder = i * 2 }, body)
		make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }, button)
		text(button, item.Name, 18, if item.Now then RED else BONE, true, { LayoutOrder = 1 })
		text(button, self.markup(item.Text), 15, BONE, false, { LayoutOrder = 2, TextTransparency = 0.15 })
		if open then
			text(button, self.markup(item.More :: string), 14, BONE, false, { LayoutOrder = 3, TextTransparency = 0.3 })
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
	local shown = false
	for _, tab in view.Tabs do
		if tab.Name == self.tab then
			self:_list(page, view, tab.Items)
			shown = true
		end
	end
	if not shown then
		self.tab = FIRST
		self:_first(page, view)
	end
	local foot = make("Frame", { Position = UDim2.new(0, LEFT, 1, -52), Size = UDim2.new(1, -LEFT * 2, 0, 30), BackgroundTransparency = 1 }, page)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 26) }, foot)
	local names = { FIRST }
	for _, tab in view.Tabs do
		if #tab.Items > 0 then
			table.insert(names, tab.Name)
		end
	end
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
