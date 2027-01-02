--!strict
--[[
	CoinToss — 싸우기 전 동전 던지기. 어느 쪽이 먼저인지는 서버가 반반으로 정하고(BattleService), 여기는 보여 주기만 한다. 2027-01-02.
	금빛 면 = 선공(우리가 먼저), 붉은 면 = 후공(적이 먼저). 동전은 위아래로 돈다(2027-01-02 사용자).
]]

local TweenService = game:GetService("TweenService")

local InkUi = require(script.Parent.InkUi)
local UiSkin = require(script.Parent.UiSkin)

local SIZE, TURNS, TURN = 150, 9, 0.13
local COIN = Vector2.new(1, 2) * 128 -- FieldIcons 의 골드 동전
local RED = Color3.fromRGB(255, 92, 84)

local CoinToss = {}

-- foe = 적이 먼저
function CoinToss.Show(gui: GuiBase2d, foe: boolean)
	local canvas = InkUi.Canvas(gui)
	canvas.Name, canvas.ZIndex = "CoinToss", 40
	-- 그림이라야 눌렸을 때 타원이 된다(UICorner 는 알약처럼 눌린다)
	local coin = InkUi.Make("ImageLabel", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(640, 330), Size = UDim2.fromOffset(SIZE, SIZE), BackgroundTransparency = 1, ZIndex = 40 }, canvas)
	UiSkin.Set(coin, "FieldIcons")
	coin.ImageRectSize, coin.ImageRectOffset = Vector2.new(128, 128), COIN
	local function face(red: boolean)
		coin.ImageColor3 = if red then RED else Color3.new(1, 1, 1)
	end
	face(not foe)
	task.spawn(function()
		local up = TweenInfo.new(TURN * TURNS / 2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, true)
		TweenService:Create(coin, up, { Position = UDim2.fromOffset(640, 190) }):Play()
		local half = TweenInfo.new(TURN / 2, Enum.EasingStyle.Linear)
		for turn = 1, TURNS do
			TweenService:Create(coin, half, { Size = UDim2.fromOffset(SIZE, 4) }):Play()
			task.wait(TURN / 2)
			face((turn % 2 == 1) == foe) -- 홀수 번 뒤집어 정해진 면으로 떨어진다
			TweenService:Create(coin, half, { Size = UDim2.fromOffset(SIZE, SIZE) }):Play()
			task.wait(TURN / 2)
		end
		InkUi.Make("TextLabel", {
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.fromOffset(640, 402),
			Size = UDim2.fromOffset(400, 44),
			BackgroundTransparency = 1,
			Font = Enum.Font.GothamBlack,
			TextSize = 32,
			Text = if foe then "후공" else "선공",
			TextColor3 = if foe then InkUi.RED else InkUi.BONE,
			TextStrokeColor3 = InkUi.INK,
			TextStrokeTransparency = 0,
			ZIndex = 41,
		}, canvas)
		task.wait(1.3)
		canvas:Destroy()
	end)
end

return CoinToss
