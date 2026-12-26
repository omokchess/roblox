--!strict
--[[
	BossBar — 화면 맨 위 보스 체력바. 디버그·칼리스토·샌드웜이 같이 쓴다.

	2026-12-26 사용자 그림: 바탕 판 없이 굵은 체력바(붉은 줄, 가운데 수치) → 조금 좁은 보호막 바(푸른 줄) →
	왼쪽 네모 아이콘들 · 가운데 보스 이름 · 오른쪽 페이즈. 부위가 있는 보스는 그 밑에 부위 줄.
	네모 = 이번 턴 기술(붉은 테두리) · 스테미나 · 특수 스택 · 상태이상. 올리거나 누르면 WordTip 설명, 빈 곳을 누르면 보스 설명 창.
]]

local UiSkin = require(script.Parent.UiSkin)

-- Icon = 아이콘 키(없으면 Name), Count = 옆에 적는 수, Text = 설명(없으면 Name 으로 찾는다), Hot = 이번 턴·위험
export type Word = { Name: string, Icon: string?, Count: string?, Text: string?, Hot: boolean? }
export type Part = { Name: string, Ratio: number, Alive: boolean, Words: { Word } }
export type View = {
	Art: string,
	Name: string,
	Phase: string,
	Note: string, -- 페이즈 옆 옅은 글(판 변주 등)
	Health: number,
	MaxHealth: number,
	Shield: number?,
	MaxShield: number?, -- 없거나 0 이면 보호막 바를 안 그린다
	Marks: { number }, -- 체력바 눈금(0~1)
	Parts: { Part },
	Words: { Word },
}
type Tip = { Show: (any, string, GuiObject, any?, string?, string?) -> (), Hide: (any) -> () }

local W, INSET, BOX = 900, 22, 44 -- 바 폭 · 보호막 바가 양옆으로 들어간 만큼 · 아이콘 네모
local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local RED = Color3.fromRGB(216, 57, 44)
local HP = Color3.fromRGB(158, 16, 28)
local SHIELD = Color3.fromRGB(63, 72, 204)
local BLACK = Color3.fromRGB(8, 6, 6)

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

local function label(parent: Instance, text: string, size: number, color: Color3, props: { [string]: any }): TextLabel
	local all: { [string]: any } = {
		BackgroundTransparency = 1,
		Text = text,
		TextColor3 = color,
		Font = Enum.Font.GothamBold,
		TextSize = size,
		TextXAlignment = Enum.TextXAlignment.Left,
	}
	for key, value in props do
		all[key] = value
	end
	return make("TextLabel", all, parent)
end

local function listen(object: any, event: string, fn: (...any) -> ())
	local ok, signal = pcall(function()
		return object[event]
	end)
	if ok then
		signal:Connect(fn)
	end
end

local function comma(n: number): string
	return (tostring(math.floor(n + 0.5)):reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", ""))
end

local function track(parent: Instance, props: { [string]: any }, ratio: number, color: Color3): Frame
	props.BackgroundColor3 = BONE
	props.BackgroundTransparency = 0.85
	props.BorderSizePixel = 0
	local frame = make("Frame", props, parent)
	make("Frame", { Size = UDim2.fromScale(math.clamp(ratio, 0, 1), 1), BackgroundColor3 = color, BorderSizePixel = 0 }, frame)
	return frame
end

local BossBar = {}
BossBar.__index = BossBar

function BossBar.new(gui: Instance, name: string, open: () -> (), tip: Tip)
	local root = make("Frame", {
		Name = name,
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 6),
		Size = UDim2.fromOffset(W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Active = true,
		Visible = false,
	}, gui)
	local body = make("Frame", { Name = "Body", Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, root)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 4) }, body)
	local self = setmetatable({ Root = root, Body = body, Scale = make("UIScale", {}, root) :: UIScale, tip = tip, drawn = "", over = nil :: GuiObject? }, BossBar)
	listen(root, "InputBegan", function(input: InputObject)
		local press = input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch
		if press and not self.over then
			open()
		end
	end)
	return self
end

export type BossBar = typeof(BossBar.new(Instance.new("Folder"), "", function() end, (nil :: any) :: Tip))

function BossBar.Hide(self: BossBar)
	self.Root.Visible = false
	self.drawn = ""
	self:_leave()
end

function BossBar._leave(self: BossBar)
	if self.over then
		self.over = nil
		self.tip:Hide()
	end
end

-- 그림이 없는 이름을 네모 안에 적는다: 띄어 쓴 곳에서 줄을 바꾸고, 네 글자는 두 자씩
local function squareName(name: string): (string, number)
	local lines, longest = {}, 1
	for word in name:gmatch("%S+") do
		local n = utf8.len(word) or 1
		if n == 4 then
			local at = utf8.offset(word, 3) :: number
			table.insert(lines, word:sub(1, at - 1))
			table.insert(lines, word:sub(at))
			n = 2
		else
			table.insert(lines, word)
		end
		longest = math.max(longest, n)
	end
	return table.concat(lines, "\n"), longest
end

-- 네모 하나: 그림(없으면 이름) + 오른쪽 아래 수. 긴 수는 네모 옆에. 올리면(누르면) 설명
function BossBar._icon(self: BossBar, parent: Instance, word: Word, size: number, order: number)
	local count = word.Count or ""
	local long = (utf8.len(count) or 0) > 4
	local item = make("TextButton", { Size = UDim2.fromOffset(size, size), AutomaticSize = if long then Enum.AutomaticSize.X else Enum.AutomaticSize.None, BackgroundTransparency = 1, AutoButtonColor = false, Text = "", LayoutOrder = order }, parent)
	local box = make("Frame", { Size = UDim2.fromOffset(size, size), BackgroundColor3 = if word.Hot then RED else BLACK, BorderSizePixel = 0 }, item)
	local face = make("Frame", { Position = UDim2.fromOffset(2, 2), Size = UDim2.new(1, -4, 1, -4), BackgroundColor3 = INK, BorderSizePixel = 0 }, box)
	local picture = make("ImageLabel", { Position = UDim2.fromOffset(2, 2), Size = UDim2.new(1, -4, 1, -4), BackgroundTransparency = 1 }, face)
	if not UiSkin.Icon(picture, word.Icon or word.Name) then
		picture:Destroy()
		local text, longest = squareName(word.Name)
		local room = size - 6
		local lines = select(2, text:gsub("\n", "")) + 1
		local high = if count ~= "" and not long then room - 10 else room
		label(face, text, math.clamp(math.floor(math.min(room / longest, high / lines / 1.05)), 9, 17), if word.Hot then RED else BONE, { Size = UDim2.new(1, 0, 0, high + 2), TextXAlignment = Enum.TextXAlignment.Center, LineHeight = 0.95 })
	end
	if long then
		label(item, count, 15, if word.Hot then RED else BONE, { Position = UDim2.fromOffset(size + 5, 0), Size = UDim2.fromOffset(0, size), AutomaticSize = Enum.AutomaticSize.X, Font = Enum.Font.GothamBlack })
	elseif count ~= "" then
		label(box, count, math.floor(size * 0.36), BONE, { AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -3, 1, -1), Size = UDim2.fromOffset(size, math.floor(size * 0.4)), Font = Enum.Font.GothamBlack, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 3 })
	end
	local function show()
		self.over = item
		self.tip:Show(word.Name, item, if word.Text then { Text = word.Text } else nil, word.Icon, word.Count)
	end
	listen(item, "MouseEnter", show)
	listen(item, "MouseLeave", function()
		if self.over == item then
			self:_leave()
		end
	end)
	listen(item, "Activated", function()
		if self.over == item then
			self:_leave()
		else
			show()
		end
	end)
end

-- 아이콘 줄(넘치면 다음 줄). 같은 이름은 한 번만
function BossBar._icons(self: BossBar, parent: Instance, list: { Word }, size: number, order: number, width: UDim2?)
	local row = make("Frame", { Size = width or UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = order }, parent)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 5), Wraps = true }, row)
	local seen: { [string]: boolean } = {}
	for i, word in list do
		if not seen[word.Name] then
			seen[word.Name] = true
			self:_icon(row, word, size, i)
		end
	end
end

local function sign(view: View): string
	local all = { view.Name, view.Phase, view.Note, tostring(view.Health), tostring(view.MaxHealth), tostring(view.Shield), tostring(view.MaxShield), table.concat(view.Marks, ",") }
	local function words(list: { Word })
		for _, w in list do
			table.insert(all, string.format("%s/%s/%s/%s/%s", w.Name, w.Icon or "", w.Count or "", w.Text or "", tostring(w.Hot)))
		end
	end
	words(view.Words)
	for _, part in view.Parts do
		table.insert(all, string.format("%s/%.4f/%s", part.Name, part.Ratio, tostring(part.Alive)))
		words(part.Words)
	end
	return table.concat(all, "|")
end

function BossBar.Show(self: BossBar, view: View, scale: number)
	self.Scale.Scale = scale
	self.Root.Visible = true
	-- 스냅샷마다 불린다: 그대로면 다시 그리지 않는다(올려 둔 설명이 꺼지지 않게)
	local drawn = sign(view)
	if drawn == self.drawn then
		return
	end
	self.drawn = drawn
	self:_leave()
	local root = self.Body
	for _, child in root:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	-- 검은 테두리 안에 바 하나, 가운데 수치
	local function gauge(name: string, order: number, width: number, height: number, now: number, max: number, color: Color3): Frame
		local back = make("Frame", { Name = name, Size = UDim2.fromOffset(width, height), BackgroundColor3 = BLACK, BorderSizePixel = 0, LayoutOrder = order }, root)
		local bar = track(back, { Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -8) }, now / math.max(max, 1), color)
		label(back, string.format("%s / %s", comma(now), comma(max)), math.floor(height * 0.56), Color3.new(1, 1, 1), { Size = UDim2.fromScale(1, 1), Font = Enum.Font.GothamBlack, TextXAlignment = Enum.TextXAlignment.Center, ZIndex = 4 })
		return bar
	end
	local bar = gauge("HpBox", 1, W, 42, view.Health, view.MaxHealth, HP)
	for _, at in view.Marks do
		make("Frame", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(at, 0), Size = UDim2.new(0, 6, 1, 0), BackgroundColor3 = BLACK, BorderSizePixel = 0, ZIndex = 2 }, bar)
		make("Frame", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(at, 0), Size = UDim2.new(0, 2, 1, 0), BackgroundColor3 = BONE, BorderSizePixel = 0, ZIndex = 3 }, bar)
	end
	if (view.MaxShield or 0) > 0 then
		gauge("ShieldBox", 2, W - INSET * 2, 28, view.Shield or 0, view.MaxShield :: number, SHIELD)
	end
	local under = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = 3 }, root)
	self:_icons(under, view.Words, BOX, 1, UDim2.fromOffset(W / 2 - 120, 0))
	local title = make("ImageLabel", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 2), Size = UDim2.fromOffset(if view.Art == "Callisto" then 151 else 112, 40), BackgroundTransparency = 1 }, under)
	if not UiSkin.Set(title, "BossTitle_" .. view.Art) then
		title:Destroy()
		label(under, view.Name, 30, BONE, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(240, BOX), Font = Enum.Font.GothamBlack, TextXAlignment = Enum.TextXAlignment.Center })
	end
	label(under, if view.Note ~= "" then view.Phase .. "  " .. view.Note else view.Phase, 17, BONE, { AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.fromOffset(W / 2 - 130, 26), TextXAlignment = Enum.TextXAlignment.Right, TextTruncate = Enum.TextTruncate.AtEnd })
	if #view.Parts > 0 then
		local row = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = 4 }, root)
		local w = math.floor((W - (#view.Parts - 1) * 18) / #view.Parts)
		for i, part in view.Parts do
			local box = make("Frame", { Position = UDim2.fromOffset((i - 1) * (w + 18), 0), Size = UDim2.fromOffset(w, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, row)
			make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }, box)
			label(box, part.Name, 15, BONE, { Size = UDim2.new(1, 0, 0, 18), LayoutOrder = 1, TextTransparency = if part.Alive then 0 else 0.6, TextTruncate = Enum.TextTruncate.AtEnd })
			track(box, { Size = UDim2.new(1, 0, 0, 6), LayoutOrder = 2 }, part.Ratio, BONE)
			if #part.Words > 0 then
				self:_icons(box, part.Words, 26, 3)
			end
		end
	end
end

return BossBar
