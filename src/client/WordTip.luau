--!strict
--[[
	WordTip — 낱말·아이콘 설명 창(2026-12-05). 보스 설명 창의 색 낱말, 보스 체력바 아이콘, 효과 아이콘이 같이 쓴다.

	첫 장 = 올린 낱말. 그 아래 = 첫 장 설명에 나오는 [낱말]·`이름` 들(한 단계만 — 그 장들의 낱말은 더 펼치지 않는다).
	세로로 넘치면 옆 줄로 넘어간다. edge 를 주면 그 창 왼쪽 바깥에, 없으면 at 아래(화면 아래쪽이면 위)에 뜬다.
]]

local UiSkin = require(script.Parent.UiSkin)

export type Info = { Color: string?, Text: string }

local W, GAP = 420, 8
local BONE = Color3.fromRGB(235, 226, 205)

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	local instance = Instance.new(class) :: any
	for key, value in props do
		instance[key] = value
	end
	if class == "TextLabel" then
		instance.AutoLocalize = false
	end
	instance.Parent = parent
	return instance
end

-- 화면 위 크기·자리(자동 시험의 가짜 화면에는 없어 0)
local function abs(object: Instance, key: string): Vector2
	local ok, value = pcall(function()
		return (object :: any)[key]
	end)
	return if ok then value else Vector2.zero
end

local WordTip = {}
WordTip.__index = WordTip

-- markup: 설명 글 → RichText. find: 낱말 → 설명(모르면 nil)
function WordTip.new(gui: Instance, markup: (string) -> string, find: (string) -> Info?)
	local root = make("Frame", { Name = "WordTip", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 40 }, gui)
	return setmetatable({ Root = root, markup = markup, find = find, cards = {} :: { GuiObject }, at = nil :: GuiObject?, edge = nil :: GuiObject?, scale = 1 }, WordTip)
end

export type WordTip = typeof(WordTip.new(Instance.new("Folder"), tostring, function(_: string): Info?
	return nil
end))

function WordTip._card(self: WordTip, name: string, info: Info, icon: string?, count: string?)
	local card = make("ImageLabel", {
		Name = "Card",
		Size = UDim2.fromOffset(W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Color3.fromRGB(21, 17, 15),
		BorderSizePixel = 0,
		ZIndex = 40,
	}, self.Root)
	UiSkin.Set(card, "WordTip")
	make("UIScale", { Scale = self.scale }, card)
	local inner = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, ZIndex = 40 }, card)
	make("UIPadding", { PaddingLeft = UDim.new(0, 22), PaddingRight = UDim.new(0, 20), PaddingTop = UDim.new(0, 16), PaddingBottom = UDim.new(0, 20) }, inner)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }, inner)
	local head = make("Frame", { Size = UDim2.new(1, 0, 0, 34), BackgroundTransparency = 1, LayoutOrder = 1, ZIndex = 40 }, inner)
	local x = 0
	local picture = make("ImageLabel", { Size = UDim2.fromOffset(34, 34), BackgroundTransparency = 1, ZIndex = 40 }, head)
	if UiSkin.Icon(picture, icon or name) then
		x = 44
	else
		picture:Destroy()
	end
	local title = string.format('<font color="%s">%s</font>', info.Color or "#ebe2cd", name)
	if count and count ~= "" then
		title ..= string.format('  <font transparency="0.35">%s</font>', count)
	end
	make("TextLabel", {
		Position = UDim2.fromOffset(x, 0),
		Size = UDim2.new(1, -x, 1, 0),
		BackgroundTransparency = 1,
		RichText = true,
		Text = title,
		TextColor3 = BONE,
		Font = Enum.Font.GothamBlack,
		TextSize = 26,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
		ZIndex = 40,
	}, head)
	make("TextLabel", {
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		RichText = true,
		TextWrapped = true,
		Text = self.markup(info.Text),
		TextColor3 = BONE,
		Font = Enum.Font.GothamMedium,
		TextSize = 21,
		LineHeight = 1.2,
		TextXAlignment = Enum.TextXAlignment.Left,
		LayoutOrder = 2,
		ZIndex = 40,
	}, inner)
	table.insert(self.cards, card)
	-- 크기가 정해지면 자리를 다시 잡는다(글 높이는 한 박자 늦게 나온다)
	local ok, signal = pcall(function()
		return card:GetPropertyChangedSignal("AbsoluteSize")
	end)
	if ok then
		signal:Connect(function()
			self:_place()
		end)
	end
end

--[[
	띄운다. info 가 없으면 find(name) 으로 찾는다. icon = 아이콘 키(없으면 name), count = 이름 옆 수.
	edge = 이 창 왼쪽 바깥에 붙인다(보스 설명 창). 없으면 at 옆.
]]
function WordTip.Show(self: WordTip, name: string, at: GuiObject, info: Info?, icon: string?, count: string?, edge: GuiObject?)
	self:Hide()
	local main = info or self.find(name)
	if not main then
		return
	end
	local view = abs(self.Root, "AbsoluteSize")
	self.scale = math.clamp((if view.Y > 0 then view.Y else 900) / 900, 0.7, 1.4)
	self.at, self.edge = at, edge
	self:_card(name, main, icon, count)
	local seen = { [name] = true }
	for word in main.Text:gmatch("[%[`]([^%]`]+)[%]`]") do
		local link = if seen[word] then nil else self.find(word)
		seen[word] = true
		if link then
			self:_card(word, link)
		end
	end
	self.Root.Visible = true
	self:_place()
end

function WordTip.Hide(self: WordTip)
	for _, card in self.cards do
		card:Destroy()
	end
	self.cards = {}
	self.at = nil
	self.Root.Visible = false
end

function WordTip.IsShowing(self: WordTip, at: GuiObject): boolean
	return self.at == at
end

-- 장들을 줄로 쌓고(넘치면 옆 줄) 화면 안에 놓는다
function WordTip._place(self: WordTip)
	local at = self.at
	if not at then
		return
	end
	local view = abs(self.Root, "AbsoluteSize")
	if view.Y <= 0 then
		return
	end
	local origin = self.Root.AbsolutePosition
	local w = W * self.scale
	local spots, col, y, tall = {}, 0, 0, 0
	for i, card in self.cards do
		local h = card.AbsoluteSize.Y
		if y > 0 and y + h > view.Y - 20 then
			col += 1
			y = 0
		end
		spots[i] = Vector2.new(col, y)
		y += h + GAP
		tall = math.max(tall, y - GAP)
	end
	local span = (col + 1) * (w + GAP) - GAP
	local spot = at.AbsolutePosition - origin
	local left, step, top
	local edge = self.edge
	if edge then
		left = edge.AbsolutePosition.X - origin.X - GAP - w
		step = -(w + GAP)
		top = spot.Y - 20
	else
		left = math.clamp(spot.X, 10, math.max(10, view.X - 10 - span))
		step = w + GAP
		top = if spot.Y < view.Y / 2 then spot.Y + at.AbsoluteSize.Y + GAP else spot.Y - GAP - tall
	end
	top = math.clamp(top, 10, math.max(10, view.Y - 10 - tall))
	for i, card in self.cards do
		card.Position = UDim2.fromOffset(left + spots[i].X * step, top + spots[i].Y)
	end
end

return WordTip
