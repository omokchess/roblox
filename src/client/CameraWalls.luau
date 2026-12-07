--!strict
--[[
	CameraWalls — 카메라가 벽을 못 뚫게 + 건물 안 점프 막기. (2026-12-07)

	사용자: "전체적으로 브릭들에 카메라 충돌 판정을 넣어서 카메라가 벽을 못 뚫게 하고, 실내에선 점프를 막아두자."
	로블록스 기본 카메라(Popper)는 불투명하고 CanCollide 인 파트만 가린다. 블렌더 건물은 보이는 메시(CanCollide 끔) +
	투명한 충돌 상자(건물 안 "충돌" 폴더)로 나뉘어 있어 둘 다 카메라를 막지 못했다.
	→ 기본 카메라가 자리를 잡은 뒤(RenderPriority.Camera + 2, 1인칭 잠금 다음) 머리 → 카메라 사이를 쏘아
	  몸이 실제로 부딪히는 것(CanCollide 인 파트·지형 — 충돌 상자 포함)에 닿으면 그 앞으로 당긴다.
	  1인칭(카메라가 머리에 붙음)은 눈앞 NEAR 안에 벽이 있으면 뒤로 물려 벽 속이 보이지 않게 한다.
	점프: LocalPlayer 속성 Indoors(BuildingDoors 가 문으로 들어가면 켠다)가 있는 동안 Humanoid 의 Jumping 상태를 끈다.
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local NEAR = 0.6 -- 카메라와 벽 사이에 남길 틈

local CameraWalls = {}

function CameraWalls.Start()
	local player = Players.LocalPlayer
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = true
	params.RespectCanCollide = true -- 몸이 부딪히는 것만 카메라를 막는다(CanCollide 끈 장식 메시는 그 뒤 충돌 상자가 막는다)

	local function cast(from: Vector3, dir: Vector3, character: Instance): RaycastResult?
		params.FilterDescendantsInstances = { character, workspace.CurrentCamera :: Instance }
		return workspace:Raycast(from, dir, params)
	end

	RunService:BindToRenderStep("CameraWalls", Enum.RenderPriority.Camera.Value + 2, function()
		local camera = workspace.CurrentCamera
		local character = player.Character
		local head = character and character:FindFirstChild("Head")
		if not camera or camera.CameraType ~= Enum.CameraType.Custom or not head or not head:IsA("BasePart") then
			return -- 전투·컷신(Scriptable)은 손대지 않는다
		end
		local cf = camera.CFrame
		local focus = head.Position
		local offset = cf.Position - focus
		local dist = offset.Magnitude
		if dist > 1 then
			-- 3인칭: 머리 → 카메라 사이에 벽이 있으면 그 앞으로
			local hit = cast(focus, offset.Unit * (dist + NEAR), character :: Instance)
			if hit then
				local keep = math.max(0.5, (hit.Position - focus).Magnitude - NEAR)
				if keep < dist then
					camera.CFrame = cf - cf.Position + focus + offset.Unit * keep
				end
			end
		else
			-- 1인칭: 눈앞 NEAR 안에 벽이 있으면 그만큼 뒤로 물린다(머리 속에서 쏘아 벽 상자 안에서 시작하지 않게)
			local look = cf.LookVector
			local start = focus - look * 0.4
			local hit = cast(start, look * (0.4 + NEAR), character :: Instance)
			if hit then
				local back = 0.4 + NEAR - (hit.Position - start).Magnitude
				camera.CFrame = cf - look * back
			end
		end
	end)

	-- 건물 안 점프 막기
	local function applyJump()
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, player:GetAttribute("Indoors") == nil)
		end
	end
	player:GetAttributeChangedSignal("Indoors"):Connect(applyJump)
	player.CharacterAdded:Connect(function(character)
		character:WaitForChild("Humanoid", 10)
		applyJump()
	end)
	applyJump()
end

return CameraWalls
