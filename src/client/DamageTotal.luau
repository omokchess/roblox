--!strict
--[[
	DamageTotal — 아군 스킬 하나가 준 총 피해를 화면 오른쪽 가운데에 띄운다.
	2026-12-22 사용자: "피해를 가했을 때, 화면 오른쪽 중간 즈음에 가한 총 피해가 나오도록 해줘. 각 스킬별로." →
	"실시간으로 변화하게 하면서 동시에 폰트 디자인도 짜고 해서 보는 맛이 있게 짜줘."
	· 숫자는 직접 그린 글꼴(UiSkin DmgDigits, tools/ui/draw_desk.py)이고 먹 붓질 위에 찍힌다
	· 맞을 때마다 +피해가 날아와 부딪치고, 숫자가 그만큼 빠르게 굴러 올라간다. 바뀐 자리는 튀어 오른다
	· 세게 맞을수록 크게 튀고 흔들린다. 총합이 커질수록 뼈색 → 금 → 주황 → 붉은색으로 달아오르며 커진다
	· 마지막 타격 뒤 1.6초 머물다 붓질이 걷히듯 사라진다. 다음 스킬이 오면 새로 센다(이어 쓰는 스킬은 그대로 더한다)
]]
local RunService = game:GetService("RunService")
local InkUi = require(script.Parent.InkUi)
local UiSkin = require(script.Parent.UiSkin)

local HOLD, OUT = 1.6, 0.28
local W, H = 460, 200
local DIGIT_W, DIGIT_H, ADVANCE = 100, 128, 0.70 -- 칸 200×256, 글자끼리 다가서는 비율
local RIGHT, MID = W - 26, 108 -- 숫자 오른쪽 끝과 가운데 높이
local FLY = 0.13 -- +피해가 날아와 닿기까지

-- 총 피해가 이만큼이면 이 색(사이는 섞는다)
local HEAT: { { any } } = {
	{ 0, Color3.fromRGB(242, 232, 208) },
	{ 60, Color3.fromRGB(250, 206, 104) },
	{ 160, Color3.fromRGB(246, 138, 48) },
	{ 320, Color3.fromRGB(230, 52, 38) },
}

local DamageTotal = {}
DamageTotal.__index = DamageTotal

export type DamageTotal = typeof(setmetatable({} :: any, DamageTotal))

function DamageTotal.Heat(total: number): Color3
	for i = #HEAT, 1, -1 do
		local at, color = HEAT[i][1], HEAT[i][2]
		if total >= at then
			local up = HEAT[i + 1]
			return if up then color:Lerp(up[2], (total - at) / (up[1] - at)) else color
		end
	end
	return HEAT[1][2]
end

function DamageTotal.new(parent: Instance): DamageTotal
	local root = InkUi.Make("Frame", {
		Name = "DamageTotal",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -6, 0.42, 0),
		Size = UDim2.fromOffset(W, H),
		BackgroundTransparency = 1,
		Visible = false,
		ZIndex = 40,
	}, parent)
	local scale = InkUi.Make("UIScale", {}, root)
	-- 붓질은 오른쪽부터 그어진다(가리개 폭을 늘린다)
	local wipe = InkUi.Make("Frame", { Name = "Wipe", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ClipsDescendants = true }, root)
	InkUi.Make("ImageLabel", { Name = "Brush", Image = UiSkin.Images.DmgBrush, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, 10, 0, MID), Size = UDim2.fromOffset(W + 20, 156), BackgroundTransparency = 1 }, wipe)
	local words = InkUi.Make("CanvasGroup", { Name = "Words", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 2 }, root)
	local name = InkUi.Text(words, "", 0, 8, RIGHT, 32, { Font = Enum.Font.GothamBlack, TextSize = 27, TextColor3 = InkUi.BONE, TextXAlignment = Enum.TextXAlignment.Right, TextTruncate = Enum.TextTruncate.AtEnd, TextStrokeColor3 = Color3.new(0, 0, 0), TextStrokeTransparency = 0 })
	local hits = InkUi.Text(words, "", 0, 172, RIGHT, 24, { Font = Enum.Font.GothamBlack, TextSize = 20, TextColor3 = InkUi.BONE, TextXAlignment = Enum.TextXAlignment.Right, TextStrokeColor3 = Color3.new(0, 0, 0), TextStrokeTransparency = 0 })
	return setmetatable({
		Root = root, Scale = scale, Wipe = wipe, Words = words, Name = name, Hits = hits,
		Digits = {} :: { any }, Flying = {} :: { any },
		Key = nil :: any, Total = 0, Shown = 0, Count = 0, Idle = 0, Age = 0, Punch = 0, Shake = 0, Conn = nil :: any,
	}, DamageTotal)
end

--[[
	key = 이 스킬 재생을 가르는 값(같은 key 면 더하고, 다르면 새로 센다). amount = 이번에 더할 피해.
	crit = 이번 타격에 치명타가 있었는가(+피해가 금빛, 더 크게 튄다).
]]
function DamageTotal.Add(self: DamageTotal, key: any, skillName: string, amount: number, crit: boolean?)
	if amount <= 0 then
		return
	end
	if self.Key ~= key then
		self:Clear()
		self.Key = key
	end
	self.Name.Text = skillName -- 이어 쓰는 스킬은 합계는 두고 이름만 바뀐다
	self.Total += amount
	self.Count += 1
	self.Idle = 0
	self.Hits.Text = if self.Count > 1 then string.format("총 피해   %d타", self.Count) else "총 피해"
	-- 날아오는 +피해: 왼쪽 아래에서 숫자로
	local side = self.Count % 2 * 2 - 1
	local plus = InkUi.Text(self.Root, "+" .. math.floor(amount + 0.5), 0, 0, 120, 40, { Font = Enum.Font.GothamBlack, TextSize = if crit then 40 else 32, TextColor3 = if crit then InkUi.GOLD else InkUi.BONE, TextXAlignment = Enum.TextXAlignment.Center, TextStrokeColor3 = Color3.new(0, 0, 0), TextStrokeTransparency = 0, ZIndex = 5 })
	plus.AnchorPoint = Vector2.new(0.5, 0.5)
	table.insert(self.Flying, { Gui = plus, T = 0, Side = side, Force = math.clamp(amount / 40, 0.25, 1) * (if crit then 1.5 else 1) })
	self.Root.Visible = true
	if not self.Conn then
		self.Conn = RunService.RenderStepped:Connect(function(dt: number?)
			self:Step(math.min(dt or 1 / 60, 0.1))
		end)
	end
end

function DamageTotal.Clear(self: DamageTotal)
	for _, item in self.Flying do
		item.Gui:Destroy()
	end
	table.clear(self.Flying)
	for _, digit in self.Digits do
		digit.Gui.Visible, digit.Value = false, -1
	end
	self.Key, self.Total, self.Shown, self.Count, self.Idle, self.Age, self.Punch, self.Shake = nil, 0, 0, 0, 0, 0, 0, 0
	self.Root.Visible = false
	if self.Conn then
		self.Conn:Disconnect()
		self.Conn = nil
	end
end

function DamageTotal._draw(self: DamageTotal, dt: number)
	local text = tostring(math.floor(self.Shown + 0.5))
	local color = DamageTotal.Heat(self.Shown)
	-- 총합이 커질수록 크게(자리가 많아지면 폭 안으로)
	local grow = math.min(0.86 + math.min(self.Shown / 400, 1) * 0.3, (W - 40) / (#text * DIGIT_W * ADVANCE + 30))
	local step = DIGIT_W * ADVANCE * grow
	for i = 1, math.max(#text, #self.Digits) do
		local digit = self.Digits[i]
		if not digit then
			digit = { Value = -1, Hop = 0, Gui = InkUi.Make("ImageLabel", { Name = "Digit" .. i, Image = UiSkin.Images.DmgDigits, ImageRectSize = Vector2.new(200, 256), AnchorPoint = Vector2.new(0.5, 0.5), BackgroundTransparency = 1 }, self.Words) }
			self.Digits[i] = digit
		end
		-- i = 오른쪽에서 몇 번째 자리(자리가 늘어도 같은 자리는 같은 조각)
		digit.Gui.Visible = i <= #text
		if i > #text then
			digit.Value = -1
			continue
		end
		local value = tonumber(text:sub(#text - i + 1, #text - i + 1)) :: number
		if value ~= digit.Value then
			digit.Hop = if digit.Value < 0 then 1 else math.max(digit.Hop, 0.55)
			digit.Value = value
			digit.Gui.ImageRectOffset = Vector2.new(value % 5 * 200, value // 5 * 256)
		end
		digit.Hop *= math.exp(-dt * 11)
		local size = grow * (1 + 0.22 * digit.Hop)
		digit.Gui.Size = UDim2.fromOffset(DIGIT_W * size, DIGIT_H * size)
		digit.Gui.Position = UDim2.fromOffset(RIGHT - (i - 0.5) * step, MID - 16 * digit.Hop + (i % 2 * 4 - 2))
		digit.Gui.Rotation = (i % 2 * 2 - 1) * (2 + 7 * digit.Hop)
		digit.Gui.ImageColor3 = color:Lerp(Color3.new(1, 1, 1), math.clamp(self.Punch, 0, 1) * 0.7)
	end
end

function DamageTotal.Step(self: DamageTotal, dt: number)
	self.Age += dt
	self.Idle += dt
	local landed = self.Total
	for i = #self.Flying, 1, -1 do
		local item = self.Flying[i]
		item.T += dt
		local p = item.T / FLY
		if p >= 1 then
			self.Punch = math.max(self.Punch, item.Force)
			self.Shake = math.max(self.Shake, item.Force)
			item.Gui:Destroy()
			table.remove(self.Flying, i)
		else
			item.Gui.Position = UDim2.fromOffset(RIGHT - 70 - 150 * (1 - p * p), MID + item.Side * 62 * (1 - p * p))
			item.Gui.Rotation = item.Side * -14 * (1 - p)
			landed = math.min(landed, self.Shown) -- 닿기 전엔 숫자가 기다린다
		end
	end
	if self.Shown < landed then
		self.Shown = math.min(landed, self.Shown + math.max((landed - self.Shown) * (1 - math.exp(-dt * 13)), dt * 24))
	end
	self.Punch *= math.exp(-dt * 9)
	self.Shake *= math.exp(-dt * 8)
	self:_draw(dt)

	local camera = workspace.CurrentCamera
	local base = if camera then math.clamp(camera.ViewportSize.Y / 820, 0.55, 1.8) else 1
	self.Scale.Scale = base * (1 + 0.2 * self.Punch)
	local jolt = 9 * self.Shake
	self.Root.Position = UDim2.new(1, -6 + math.sin(self.Age * 71) * jolt, 0.42, math.cos(self.Age * 57) * jolt)
	-- 붓질: 시작할 때 오른쪽에서 왼쪽으로 그어지고, 끝날 때 오른쪽으로 걷힌다
	local gone = math.clamp((self.Idle - HOLD) / OUT, 0, 1)
	local open = 1 - (1 - math.clamp(self.Age / 0.16, 0, 1)) ^ 3
	self.Wipe.Size = UDim2.fromScale(open * (1 - gone * gone), 1)
	self.Words.GroupTransparency = gone
	if gone >= 1 then
		self:Clear()
	end
end

return DamageTotal
