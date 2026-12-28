--!strict
--[[
	VeinView — 숲 「맥동」의 뿌리 속 빛(2026-12-28). 심장이 뛰듯 두 번 밝아졌다 잦아들고, 그 빛이 바깥 뿌리에서 구덩이로 모여든다.
	태그 VeinPulse 가 붙은 네온 조각(tools/kalodor_kit.py)의 색만 이 화면에서 바꾼다.
]]

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local VeinView = {}

local HEART = Vector3.new(1950, -20, -2182) -- 뿌리 매듭(tools/wood_dress.py pulse, 대륙 좌표)
local DARK, LIT = Color3.fromRGB(26, 70, 56), Color3.fromRGB(62, 142, 106)
local BEAT, REACH = 2.6, 520 -- 한 박자(초), 이만큼 가까울 때만

-- 두근: 박자 안에서 큰 뜀 하나, 작은 뜀 하나
local function pulse(u: number): number
	return math.exp(-((u - 0.2) / 0.09) ^ 2) + 0.6 * math.exp(-((u - 0.44) / 0.1) ^ 2)
end

function VeinView.Start()
	local wait = 0
	RunService.Heartbeat:Connect(function(dt)
		wait += dt
		local camera = workspace.CurrentCamera
		if wait < 0.05 or not camera or (camera.CFrame.Position - HEART).Magnitude > REACH then
			return
		end
		wait = 0
		for _, part in CollectionService:GetTagged("VeinPulse") do
			if part:IsA("BasePart") then
				local u = (os.clock() / BEAT + (part.Position - HEART).Magnitude / 260) % 1
				part.Color = DARK:Lerp(LIT, math.min(1, pulse(u)))
			end
		end
	end)
end

return VeinView
