--!strict
--[[
	DamageTotal — 아군 스킬 하나가 준 총 피해를 화면 오른쪽 가운데에 띄운다.
	2026-12-22 사용자: "피해를 가했을 때, 화면 오른쪽 중간 즈음에 가한 총 피해가 나오도록 해줘. 각 스킬별로."
	타격마다 숫자가 올라가고(연타·여러 적은 더해짐), 마지막 타격 뒤 1.6초 머물다 사라진다. 다음 스킬이 오면 그 스킬로 새로 센다.
	그림체: 검은 판 + 왼쪽 붉은 칼자국 한 줄(ui-woodcut-style — 빛번짐·그라데이션 없음).
]]
local InkUi = require(script.Parent.InkUi)

local HOLD = 1.6
local W, H = 250, 92

local DamageTotal = {}
DamageTotal.__index = DamageTotal

export type DamageTotal = typeof(setmetatable({} :: {
	Root: Frame,
	Name: TextLabel,
	Number: TextLabel,
	Key: any,
	Total: number,
	Token: number,
}, DamageTotal))

function DamageTotal.new(parent: Instance): DamageTotal
	local root = InkUi.Make("Frame", {
		Name = "DamageTotal",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -28, 0.46, 0),
		Size = UDim2.fromOffset(W, H),
		BackgroundColor3 = InkUi.INK,
		BackgroundTransparency = 0.15,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 40,
	}, parent)
	InkUi.Line(root, 0, 0, 5, H, InkUi.RED, 0).ZIndex = 41
	InkUi.Text(root, "총 피해", 18, 8, W - 30, 16, { Font = Enum.Font.GothamBold, TextSize = 13, TextColor3 = InkUi.MUTED, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 41 })
	local name = InkUi.Text(root, "", 18, 8, W - 30, 16, { Font = Enum.Font.GothamBold, TextSize = 14, TextColor3 = InkUi.BODY, TextTruncate = Enum.TextTruncate.AtEnd, ZIndex = 41 })
	local number = InkUi.Text(root, "0", 14, 28, W - 26, 56, { Font = Enum.Font.GothamBlack, TextSize = 46, TextColor3 = InkUi.BONE, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 41 })
	return setmetatable({ Root = root, Name = name, Number = number, Key = nil :: any, Total = 0, Token = 0 }, DamageTotal)
end

--[[
	key = 이 스킬 재생을 가르는 값(같은 key 면 더하고, 다르면 새로 센다). amount = 이번에 더할 피해.
	crit = 이번 타격에 치명타가 있었는가(숫자가 금빛).
]]
function DamageTotal.Add(self: DamageTotal, key: any, skillName: string, amount: number, crit: boolean?)
	if amount <= 0 then
		return
	end
	local fresh = self.Key ~= key
	if fresh then
		self.Key, self.Total = key, 0
		self.Name.Text = skillName
		self.Number.TextColor3 = InkUi.BONE
		self.Root.Position = UDim2.new(1, -4, 0.46, 0)
		self.Root.BackgroundTransparency = 1
		InkUi.Tween(self.Root, 0.14, { Position = UDim2.new(1, -28, 0.46, 0), BackgroundTransparency = 0.15 })
	end
	self.Total += amount
	self.Number.Text = tostring(math.floor(self.Total + 0.5))
	if crit then
		self.Number.TextColor3 = InkUi.GOLD
	end
	-- 타격마다 한 번 튄다
	self.Number.TextSize = 54
	InkUi.Tween(self.Number, 0.12, { TextSize = 46 })
	self.Root.Visible = true
	for _, child in self.Root:GetChildren() do
		if child:IsA("TextLabel") then
			child.TextTransparency = 0
		end
	end
	self.Token += 1
	local token = self.Token
	task.delay(HOLD, function()
		if self.Token ~= token then
			return
		end
		InkUi.Tween(self.Root, 0.3, { BackgroundTransparency = 1 })
		for _, child in self.Root:GetChildren() do
			if child:IsA("TextLabel") then
				InkUi.Tween(child, 0.3, { TextTransparency = 1 })
			end
		end
		task.delay(0.32, function()
			if self.Token == token then
				self.Root.Visible = false
				self.Key = nil
			end
		end)
	end)
end

return DamageTotal
