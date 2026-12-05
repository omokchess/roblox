--!strict
-- 건물 안 1인칭 + ALT 로 커서 풀기 + 회전 관성. PC(마우스 있는 기기)만.
-- 2026-12-05 사용자 "3인칭 다시 복구 … 상호작용 하면 1인칭으로 바뀌면서 건물 안으로 … 건물 밖으로 나오면 다시 3인칭":
-- 필드는 로블록스 기본 3인칭, LocalPlayer 속성 Indoors(BuildingDoors 가 문으로 들어가면 켠다)가 있는 동안만 1인칭으로 잠근다.
-- 전투·컷신 등이 카메라를 Scriptable 로 잡는 동안(CameraType ~= Custom)은 손대지 않고, 끝나 Custom 으로 돌아오면 다시 이어받는다.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local FirstPersonMath = require(game:GetService("ReplicatedStorage").Shared.FirstPersonMath)

local ALT_MODE: "hold" | "toggle" = "hold"
local HALF_LIFE = 0.07 -- 초. 작을수록 즉각적
local SENSITIVITY = 0.003 -- 마우스 1픽셀당 라디안
local PITCH_LIMIT = math.rad(80)
local THIRD_ZOOM = 12 -- 건물에서 나와 3인칭으로 돌아갈 때 카메라 거리

local FirstPersonCamera = {}

function FirstPersonCamera.Start()
	-- 모바일·패드 전용 기기는 기본 동작 유지
	if not UserInputService.MouseEnabled or UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then
		return
	end
	local player = Players.LocalPlayer
	local free = false
	local active = false
	local targetYaw, targetPitch, yaw, pitch = 0, 0, 0, 0

	-- 조준점(2026-11-29 사용자 "화면 가운데에 그 조그마한 점을 놔서 조준점을 만들어주자"): 1인칭으로 잠긴 동안만 보임
	local gui = Instance.new("ScreenGui")
	gui.Name = "Crosshair"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 5
	local dot = Instance.new("Frame")
	dot.Name = "Dot"
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.Position = UDim2.fromScale(0.5, 0.5)
	dot.Size = UDim2.fromOffset(4, 4)
	dot.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
	dot.BackgroundTransparency = 0.1
	dot.BorderSizePixel = 0
	dot.Visible = false
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = dot
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(0, 0, 0)
	stroke.Transparency = 0.45
	stroke.Thickness = 1
	stroke.Parent = dot
	dot.Parent = gui
	gui.Parent = player:WaitForChild("PlayerGui")

	local function isAlt(input: InputObject)
		return input.KeyCode == Enum.KeyCode.LeftAlt or input.KeyCode == Enum.KeyCode.RightAlt
	end
	UserInputService.InputBegan:Connect(function(input)
		if isAlt(input) and not UserInputService:GetFocusedTextBox() then
			free = if ALT_MODE == "toggle" then not free else true
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if ALT_MODE == "hold" and isAlt(input) then
			free = false
		end
	end)

	-- 1인칭을 놓는다: 마우스·몸 회전을 돌려주고, 3인칭이면 카메라를 뒤로 뺀다(LockFirstPerson 에서 Classic 으로만 바꾸면 줌이 0.5 에 남는다)
	local function release(third: boolean)
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
		UserInputService.MouseIconEnabled = true
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			humanoid.AutoRotate = true
		end
		if third then
			player.CameraMode = Enum.CameraMode.Classic
			local min = player.CameraMinZoomDistance
			player.CameraMinZoomDistance = THIRD_ZOOM
			task.delay(0.1, function()
				player.CameraMinZoomDistance = min
			end)
		end
	end

	RunService:BindToRenderStep("FirstPersonCamera", Enum.RenderPriority.Camera.Value + 1, function(dt)
		local camera = workspace.CurrentCamera
		if camera and camera.CameraType == Enum.CameraType.Custom and player:GetAttribute("Indoors") == nil then
			-- 필드: 로블록스 기본 3인칭
			if active then
				release(true)
			end
			active, free = false, false
			dot.Visible = false
			return
		end
		if not camera or camera.CameraType ~= Enum.CameraType.Custom then
			if active then
				-- 전투·컷신이 카메라를 가져갔다: 잠갔던 마우스·몸 회전을 돌려준다(안 그러면 전투 화면에서 커서가 안 보이고 격자를 못 누른다)
				release(false)
			end
			active, free = false, false
			dot.Visible = false
			return
		end
		player.CameraMode = Enum.CameraMode.LockFirstPerson
		local pitchNow, yawNow = camera.CFrame:ToOrientation()
		if not active then -- 막 이어받음: 몸이 보는 쪽(문으로 막 들어왔으면 건물 안쪽)에서 시작
			active = true
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") then
				local _, ry = root.CFrame:ToOrientation()
				yawNow, pitchNow = ry, 0
			end
			targetYaw, targetPitch, yaw, pitch = yawNow, pitchNow, yawNow, pitchNow
			UserInputService:GetMouseDelta() -- 쌓인 이동량 버림
		end
		-- 창이 열려 있으면 커서를 푼다(F2 패널 등: LocalPlayer 속성 FreeCursor = true)
		if free or player:GetAttribute("FreeCursor") == true or UserInputService:GetFocusedTextBox() then
			UserInputService.MouseBehavior = Enum.MouseBehavior.Default
			UserInputService.MouseIconEnabled = true
			UserInputService:GetMouseDelta() -- 풀린 동안 이동량은 회전에 쓰지 않는다
			dot.Visible = false
		else
			UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
			UserInputService.MouseIconEnabled = false
			dot.Visible = true
			local d = UserInputService:GetMouseDelta()
			targetYaw -= d.X * SENSITIVITY
			targetPitch = FirstPersonMath.ClampPitch(targetPitch - d.Y * SENSITIVITY, PITCH_LIMIT)
		end
		yaw = FirstPersonMath.Smooth(yaw, targetYaw, dt, HALF_LIFE)
		pitch = FirstPersonMath.Smooth(pitch, targetPitch, dt, HALF_LIFE)
		camera.CFrame = CFrame.new(camera.CFrame.Position) * CFrame.fromOrientation(pitch, yaw, 0)

		-- 몸은 카메라 yaw 를 따라감(탈것에 앉은 동안은 건드리지 않음)
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local root = humanoid and humanoid.RootPart
		if humanoid and root and not humanoid.Sit then
			humanoid.AutoRotate = false
			root.CFrame = CFrame.new(root.Position) * CFrame.Angles(0, yaw, 0)
		end
	end)
end

return FirstPersonCamera
