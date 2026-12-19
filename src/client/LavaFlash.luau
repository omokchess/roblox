--!strict
--[[
	LavaFlash — 용암에 닿았을 때 화면 가장자리가 0.35초 붉게 번쩍임(서버 LavaService 가 Remote LavaHit 를 쏜다). 글자는 띄우지 않는다.
]]

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local LavaFlash = {}

local SECONDS = 0.35
local ORANGE = Color3.fromRGB(255, 96, 24)

function LavaFlash.Start(remotes: Instance)
	local remote = remotes:WaitForChild("LavaHit") :: RemoteEvent
	local gui = Instance.new("ScreenGui")
	gui.Name = "LavaFlash"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 50
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	-- 네 가장자리에서 안쪽으로 옅어지는 띠(비네트)
	local edges: { Frame } = {}
	for _, spec in {
		{ UDim2.fromScale(1, 0.3), UDim2.fromScale(0, 0), 90 },
		{ UDim2.fromScale(1, 0.3), UDim2.fromScale(0, 0.7), 270 },
		{ UDim2.fromScale(0.22, 1), UDim2.fromScale(0, 0), 0 },
		{ UDim2.fromScale(0.22, 1), UDim2.fromScale(0.78, 0), 180 },
	} do
		local frame = Instance.new("Frame")
		frame.Size = spec[1] :: UDim2
		frame.Position = spec[2] :: UDim2
		frame.BackgroundColor3 = ORANGE
		frame.BackgroundTransparency = 1
		frame.BorderSizePixel = 0
		local fade = Instance.new("UIGradient")
		fade.Rotation = spec[3] :: number
		fade.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(1, 1) })
		fade.Parent = frame
		frame.Parent = gui
		table.insert(edges, frame)
	end

	remote.OnClientEvent:Connect(function()
		for _, frame in edges do
			frame.BackgroundTransparency = 0.1
			TweenService:Create(frame, TweenInfo.new(SECONDS, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 }):Play()
		end
	end)
end

return LavaFlash
