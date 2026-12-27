--!strict
--[[
	LiftGuard — 달리는 승강기에서 사람이 바닥을 뚫고 떨어지는 것을 막는다(2026-12-27).
	칸은 서버가 초속 50~60 으로 끌고 사람은 이 화면이 움직인다. 화면이 0.3초만 멎어도 칸 바닥이 사람을 지나쳐 버린다.
	방금까지 칸 안에 서 있던 사람이 바닥 밑이나 지붕 위로 빠졌으면 서 있던 높이로 도로 세운다. 옆으로 걸어 나간 사람은 건드리지 않는다.
	칸은 RigidMover.Guard 가 꼬리표 LiftRoot 와 속성 CabCenter(칸 뿌리에서 칸 가운데) · CabSize 를 달아 알려 준다.
]]
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local SUNK = 1.6 -- 서 있던 높이보다 이만큼 꺼지면 바닥을 뚫은 것
local LEAP = 9 -- 뛰어서는(7.2) 못 가는 높이. 이보다 솟으면 내려가는 칸의 지붕을 뚫은 것

local LiftGuard = {}

function LiftGuard.Start()
	local stood: { [Instance]: number? } = {} -- 칸마다 내가 서 있던 높이
	RunService.PostSimulation:Connect(function()
		local character = Players.LocalPlayer.Character
		local body = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local human = character and character:FindFirstChildWhichIsA("Humanoid")
		if not body or not human then
			return
		end
		for _, root in CollectionService:GetTagged("LiftRoot") do
			local at = (root :: BasePart).CFrame:PointToObjectSpace(body.Position)
			local off = at - (root:GetAttribute("CabCenter") :: Vector3)
			local half = (root:GetAttribute("CabSize") :: Vector3) / 2
			local y = stood[root]
			if math.abs(off.X) > half.X or math.abs(off.Z) > half.Z then
				stood[root] = nil
			elseif y and (at.Y < y - SUNK or at.Y > y + LEAP) then -- 바닥 밑 · (내려갈 때) 지붕 위
				body.CFrame += Vector3.new(0, y + 0.2 - at.Y, 0)
				body.AssemblyLinearVelocity = (root :: BasePart).AssemblyLinearVelocity
			elseif math.abs(off.Y) < half.Y and human.FloorMaterial ~= Enum.Material.Air then
				stood[root] = at.Y
			end
		end
	end)
end

return LiftGuard
