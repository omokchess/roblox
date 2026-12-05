--!strict
--[[
	BossBar — 전투 위쪽 보스 체력바(2026-12-05, 목판화 그림체). 디버그·칼리스토가 같이 쓴다.

	판 한 장: 이름 · 페이즈 · 체력 % → 굵은 체력바(눈금 = 다음 일이 일어나는 체력) → 부위(있으면) → 이번 턴 기술과 상태 한 줄.
	누르면 보스 설명 창이 열린다.
]]

local UiSkin = require(script.Parent.UiSkin)

export type Word = { Text: string, Color: Color3?, Hot: boolean? } -- Hot = 이번 턴·위험(붉게)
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

local W, PAD = 780, 22
local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local RED = Color3.fromRGB(216, 57, 44)

local function make(class: string, props: { [string]: any }, parent: Instance): any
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

-- 낱말들을 한 줄로 늘어놓는다(넘치면 다음 줄)
local function words(parent: Instance, list: { Word }, size: number, order: number)
	local row = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = order }, parent)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 16), Wraps = true }, row)
	for i, word in list do
		label(row, word.Text, size, if word.Hot then RED else word.Color or BONE, { Size = UDim2.fromOffset(0, size + 6), AutomaticSize = Enum.AutomaticSize.X, LayoutOrder = i })
	end
end

local BossBar = {}
BossBar.__index = BossBar

function BossBar.new(gui: Instance, name: string, open: () -> ())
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
	UiSkin.Set(root, "Dock")
	make("UIPadding", { PaddingLeft = UDim.new(0, PAD), PaddingRight = UDim.new(0, PAD), PaddingTop = UDim.new(0, 12), PaddingBottom = UDim.new(0, 14) }, root)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }, root)
	local scale = make("UIScale", {}, root)
	-- 신호가 없는 자동 시험에서도 만들 수 있게
	local ok, signal = pcall(function()
		return root.InputBegan
	end)
	if ok then
		signal:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
				open()
			end
		end)
	end
	return setmetatable({ Root = root, Scale = scale :: UIScale }, BossBar)
end

export type BossBar = typeof(BossBar.new(Instance.new("Folder"), "", function() end))

function BossBar.Hide(self: BossBar)
	self.Root.Visible = false
end

function BossBar.Show(self: BossBar, view: View, scale: number)
	local root = self.Root
	self.Scale.Scale = scale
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
	local bar = track(root, { Size = UDim2.new(1, 0, 0, 16), LayoutOrder = 2 }, ratio, RED)
	for _, at in view.Marks do
		make("Frame", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(at, 0, 0, -4), Size = UDim2.new(0, 4, 1, 8), BackgroundColor3 = INK, BorderSizePixel = 0, ZIndex = 2 }, bar)
		make("Frame", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(at, 0, 0, -4), Size = UDim2.new(0, 2, 1, 8), BackgroundColor3 = BONE, BorderSizePixel = 0, ZIndex = 3 }, bar)
	end
	if #view.Parts > 0 then
		local row = make("Frame", { Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = 3 }, root)
		local w = math.floor((W - PAD * 2 - (#view.Parts - 1) * 18) / #view.Parts)
		for i, part in view.Parts do
			local box = make("Frame", { Position = UDim2.fromOffset((i - 1) * (w + 18), 0), Size = UDim2.fromOffset(w, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1 }, row)
			make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }, box)
			label(box, part.Name, 15, BONE, { Size = UDim2.new(1, 0, 0, 18), LayoutOrder = 1, TextTransparency = if part.Alive then 0 else 0.6, TextTruncate = Enum.TextTruncate.AtEnd })
			track(box, { Size = UDim2.new(1, 0, 0, 6), LayoutOrder = 2 }, part.Ratio, BONE)
			if #part.Words > 0 then
				words(box, part.Words, 14, 3)
			end
		end
	end
	if #view.Words > 0 then
		words(root, view.Words, 17, 4)
	end
	root.Visible = true
end

return BossBar
