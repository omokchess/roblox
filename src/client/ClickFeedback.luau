--!strict
-- 누름 반응(2026-12-04 사용자 "터치 피드백이 있어야 할듯"): 누른 자리 표시 + 누른 단추 번쩍 + 짧은 소리. 마우스·터치 둘 다.
-- 1인칭으로 마우스가 잠긴 동안(필드)은 나오지 않는다.

local Players = game:GetService("Players")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local OUT = TweenInfo.new(0.22, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local INK = Color3.fromRGB(240, 232, 214)

local ClickFeedback = {}

function ClickFeedback.Start()
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	local gui = Instance.new("ScreenGui")
	gui.Name = "ClickFeedback"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 1000
	gui.Parent = playerGui
	local tick = Instance.new("Sound")
	tick.Name = "UiTick"
	tick.SoundId = "rbxasset://sounds/volume_slider.ogg"
	tick.Volume = 0.25
	tick.PlaybackSpeed = 1.5
	tick.Parent = gui

	local function fade(frame: GuiObject, goal: { [string]: any })
		local tween = TweenService:Create(frame, OUT, goal)
		tween.Completed:Once(function()
			frame:Destroy()
		end)
		tween:Play()
	end

	UserInputService.InputBegan:Connect(function(input)
		if input.UserInputType ~= Enum.UserInputType.MouseButton1 and input.UserInputType ~= Enum.UserInputType.Touch then
			return
		end
		if UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter then
			return
		end
		local x, y = input.Position.X, input.Position.Y
		-- 누른 단추: 같은 자리에 밝은 판을 덮었다가 거둔다(단추 안 배치를 건드리지 않게 따로 그린다)
		for _, object in (playerGui :: PlayerGui):GetGuiObjectsAtPosition(x, y) do
			if object:IsA("GuiButton") then
				-- 화면을 다 덮는 단추(탑 화면 바탕 · 메뉴 가림막)는 빈 곳이다 — 번쩍이지도 소리 내지도 않는다
				if object.AbsoluteSize.X >= gui.AbsoluteSize.X * 0.95 and object.AbsoluteSize.Y >= gui.AbsoluteSize.Y * 0.9 then
					return
				end
				local flash = Instance.new("Frame")
				flash.Position = UDim2.fromOffset(object.AbsolutePosition.X, object.AbsolutePosition.Y)
				flash.Size = UDim2.fromOffset(object.AbsoluteSize.X, object.AbsoluteSize.Y)
				flash.BackgroundColor3 = INK
				flash.BackgroundTransparency = 0.55
				flash.BorderSizePixel = 0
				flash.Parent = gui
				local corner = object:FindFirstChildOfClass("UICorner")
				if corner then
					corner:Clone().Parent = flash
				end
				fade(flash, { BackgroundTransparency = 1 })
				SoundService:PlayLocalSound(tick)
				return
			end
		end
		-- 그 밖(전투 판): 누른 자리 점
		local dot = Instance.new("Frame")
		dot.AnchorPoint = Vector2.new(0.5, 0.5)
		dot.Position = UDim2.fromOffset(x, y)
		dot.Size = UDim2.fromOffset(10, 10)
		dot.BackgroundColor3 = INK
		dot.BackgroundTransparency = 0.25
		dot.BorderSizePixel = 0
		dot.Rotation = 45
		dot.Parent = gui
		fade(dot, { Size = UDim2.fromOffset(26, 26), BackgroundTransparency = 1 })
	end)
end

return ClickFeedback
