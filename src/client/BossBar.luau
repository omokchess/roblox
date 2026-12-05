--!strict
--[[
	BossBar — 전투 위쪽 보스 체력바(2026-12-05, 목판화 그림체). 디버그·칼리스토가 같이 쓴다.

	판 한 장: 이름 · 페이즈 · 체력 % → 굵은 체력바(눈금 = 다음 일이 일어나는 체력) → 부위(있으면) → 아이콘 줄.
	아이콘 줄(2026-12-05 사용자: "보스한테 보이는 것들 다 아이콘으로"): 이번 턴 기술(밑줄 붉게) · 스테미나 · 특수 스택 · 상태이상.
	아이콘 옆에 수, 올리거나 누르면 WordTip 이 설명을 띄운다. 판 빈 곳을 누르면 보스 설명 창이 열린다.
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
	Marks: { number }, -- 체력바 눈금(0~1)
	Parts: { Part },
	Words: { Word },
}
type Tip = { Show: (any, string, GuiObject, any?, string?, string?) -> (), Hide: (any) -> () }

local W, PAD = 800, 34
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
	local root = make("ImageLabel", {
		Name = name,
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 104),
		Size = UDim2.fromOffset(W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = INK,
		BorderSizePixel = 0,
		Active = true,
		Visible = false,
	}, gui)
	UiSkin.Set(root, "BossTop")
	-- 판 테두리(Rim)가 안쪽 여백·줄 세우기에 끌려가지 않게 글은 한 겹 안에 둔다
	local body = make("Frame", { Name = "Body", Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, root)
	make("UIPadding", { PaddingLeft = UDim.new(0, PAD), PaddingRight = UDim.new(0, PAD), PaddingTop = UDim.new(0, 14), PaddingBottom = UDim.new(0, 16) }, body)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }, body)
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

-- 아이콘 + 수 하나. 올리면(누르면) 설명
function BossBar._icon(self: BossBar, parent: Instance, word: Word, size: number, order: number)
	local item = make("TextButton", {
		Size = UDim2.fromOffset(0, size),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		AutoButtonColor = false,
		Text = "",
		LayoutOrder = order,
	}, parent)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, VerticalAlignment = Enum.VerticalAlignment.Center, Padding = UDim.new(0, 4) }, item)
	local picture = make("ImageLabel", { Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, LayoutOrder = 1 }, item)
	if not UiSkin.Icon(picture, word.Icon or word.Name) then
		picture:Destroy() -- 그림이 없으면 이름을 적는다
		label(item, word.Name, size * 0.5, if word.Hot then RED else BONE, { Size = UDim2.fromOffset(0, size), AutomaticSize = Enum.AutomaticSize.X, LayoutOrder = 1 })
	elseif word.Hot then
		make("Frame", { AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 2, 1, 3), Size = UDim2.new(1, -4, 0, 3), BackgroundColor3 = RED, BorderSizePixel = 0 }, picture)
	end
	if word.Count and word.Count ~= "" then
		label(item, word.Count, math.floor(size * 0.5), if word.Hot then RED else BONE, { Size = UDim2.fromOffset(0, size), AutomaticSize = Enum.AutomaticSize.X, Font = Enum.Font.GothamBlack, LayoutOrder = 2 })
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
function BossBar._icons(self: BossBar, parent: Instance, list: { Word }, size: number, order: number)
	local row = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = order }, parent)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, math.floor(size * 0.45)), Wraps = true }, row)
	local seen: { [string]: boolean } = {}
	for i, word in list do
		if not seen[word.Name] then
			seen[word.Name] = true
			self:_icon(row, word, size, i)
		end
	end
end

local function sign(view: View): string
	local all = { view.Name, view.Phase, view.Note, tostring(view.Health), tostring(view.MaxHealth), table.concat(view.Marks, ",") }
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
	local ratio = view.Health / math.max(view.MaxHealth, 1)
	local top = make("Frame", { Size = UDim2.new(1, 0, 0, 34), BackgroundTransparency = 1, LayoutOrder = 1 }, root)
	local title = make("ImageLabel", { Size = UDim2.fromOffset(if view.Art == "Callisto" then 121 else 90, 32), BackgroundTransparency = 1 }, top)
	local x = title.Size.X.Offset + 18
	if not UiSkin.Set(title, "BossTitle_" .. view.Art) then
		title:Destroy()
		label(top, view.Name, 26, BONE, { Size = UDim2.fromOffset(140, 34) })
		x = 150
	end
	label(top, view.Phase, 18, RED, { Position = UDim2.fromOffset(x, 4), Size = UDim2.fromOffset(80, 28) })
	label(top, view.Note, 16, BONE, { Position = UDim2.fromOffset(x + 78, 4), Size = UDim2.new(1, -x - 330, 0, 28), TextTransparency = 0.45, TextTruncate = Enum.TextTruncate.AtEnd })
	label(top, string.format("%d%%", math.ceil(ratio * 100)), 28, BONE, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(90, 34),
		Font = Enum.Font.GothamBlack,
		TextXAlignment = Enum.TextXAlignment.Right,
	})
	label(top, string.format("%s / %s", comma(view.Health), comma(view.MaxHealth)), 16, BONE, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -92, 0, 4),
		Size = UDim2.fromOffset(200, 28),
		TextTransparency = 0.45,
		TextXAlignment = Enum.TextXAlignment.Right,
	})
	-- 체력바 뒤 검은 상자(바보다 사방 5 큼) — 2026-12-05 사용자 "보스 체력바 아래로 체력바보다 약간 더 큰 박스를 놔서 체력바가 조금 더 잘 보이게"
	local backing = make("Frame", { Name = "HpBox", Size = UDim2.new(1, 0, 0, 26), BackgroundColor3 = Color3.fromRGB(10, 8, 7), BackgroundTransparency = 0.05, BorderSizePixel = 0, LayoutOrder = 2 }, root)
	local bar = track(backing, { Position = UDim2.fromOffset(5, 5), Size = UDim2.new(1, -10, 1, -10) }, ratio, RED)
	for _, at in view.Marks do
		make("Frame", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(at, 0, 0, -4), Size = UDim2.new(0, 4, 1, 8), BackgroundColor3 = INK, BorderSizePixel = 0, ZIndex = 2 }, bar)
		make("Frame", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(at, 0, 0, -4), Size = UDim2.new(0, 2, 1, 8), BackgroundColor3 = BONE, BorderSizePixel = 0, ZIndex = 3 }, bar)
	end
	if #view.Parts > 0 then
		local row = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = 3 }, root)
		local w = math.floor((W - PAD * 2 - (#view.Parts - 1) * 18) / #view.Parts)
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
	if #view.Words > 0 then
		self:_icons(root, view.Words, 36, 4)
	end
end

return BossBar
