--!strict
--[[
	GeoService — 지열지대 지하의 서버 기믹(2026-12-23). 맵이 붙인 꼬리표만 본다(tools/geo_under.py).
	  불 옮기기  EmberSource 파트에서 불씨를 들고(60초) Forge 파트(속성 Forge = 이름)에 붙인다. 붙은 불은 10분 간다.
	             모든 화로가 타면 속성 Need = "화로" 인 DoorLever 의 Locked 가 풀린다(문을 연 기록은 DoorService 가 사람마다 저장).
	  밸브       Valve 파트(속성 Channel)를 돌리면 같은 Channel 의 Lava 파트가 가라앉아 골이 마른다. 4분 뒤 다시 찬다.
	빛길       LightSource 파트(앞 = 빛이 나가는 쪽)의 빛이 LightMirror 모델(돌리면 45도)에 되튀어 LightGoal 파트에 닿으면
	             속성 Need = "빛" 인 DoorLever 의 Locked 가 3분 풀린다. 그 뒤 거울이 처음 자리로 돌아간다(tools/canyon_dungeon.py).
	증기·간헐천·굳는 판·상승기류는 시간표만 있으면 되므로 GeoView(클라이언트)와 LavaService 가 GeoRules.Blowing 으로 따로 센다.
]]

local CollectionService = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")

local GeoService = {}

local EMBER_SECONDS = 60
local FORGE_SECONDS = 600
local DRY_SECONDS = 240
local SINK = 7
local LIGHT_SECONDS = 180
local LIGHT_REACH = 400

local function prompt(part: Instance, action: string, object: string, hold: number, run: (Player) -> ()): ProximityPrompt?
	if not part:IsA("BasePart") or part:FindFirstChild("GeoPrompt") then
		return nil
	end
	local p = Instance.new("ProximityPrompt")
	p.Name = "GeoPrompt"
	p.ActionText, p.ObjectText = action, object
	p.HoldDuration, p.MaxActivationDistance, p.RequiresLineOfSight = hold, 20, false
	p.Triggered:Connect(run)
	p.Parent = part
	return p
end

-- 태그 붙은 것 모두에(나중에 생긴 것도)
local function each(tag: string, run: (Instance) -> ())
	for _, instance in CollectionService:GetTagged(tag) do
		run(instance)
	end
	CollectionService:GetInstanceAddedSignal(tag):Connect(run)
end

local function giveEmber(player: Player)
	local character = player.Character
	local arm = character and character:FindFirstChild("Right Arm")
	if not (character and arm and arm:IsA("BasePart")) or character:FindFirstChild("Ember") then
		return
	end
	local ember = Instance.new("Part")
	ember.Name = "Ember"
	ember.Size = Vector3.new(0.7, 0.7, 0.7)
	ember.Color = Color3.fromRGB(255, 132, 44)
	ember.Material = Enum.Material.Neon
	ember.CanCollide, ember.CanQuery, ember.CanTouch, ember.Massless = false, false, false, true
	ember.CFrame = arm.CFrame * CFrame.new(0, -1.3, 0)
	local fire = Instance.new("Fire")
	fire.Size, fire.Heat = 3, 6
	fire.Parent = ember
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 140, 60), 20, 2
	light.Parent = ember
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1, weld.Parent = arm, ember, ember
	ember.Parent = character
	task.delay(EMBER_SECONDS, function()
		ember:Destroy()
	end)
end

local function setLit(forge: Instance, lit: boolean)
	forge:SetAttribute("Lit", lit)
	for _, child in forge:GetChildren() do
		if child:IsA("Fire") or child:IsA("PointLight") then
			child.Enabled = lit
		end
	end
	local p = forge:FindFirstChild("GeoPrompt")
	if p and p:IsA("ProximityPrompt") then
		p.Enabled = not lit
	end
	-- 하나라도 꺼져 있으면 잠긴다
	local all = true
	for _, other in CollectionService:GetTagged("Forge") do
		all = all and other:GetAttribute("Lit") == true
	end
	for _, lever in CollectionService:GetTagged("DoorLever") do
		if lever:GetAttribute("Need") == "화로" then
			lever:SetAttribute("Locked", not all)
		end
	end
end

-- 빛길: 광원마다 하나. 벽·거울·문에 광선을 쏘아 빛줄기를 다시 그린다
local function startLight(source: BasePart)
	local zone = source:FindFirstAncestor("던전")
	if not zone then
		return
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include -- 사람은 빛을 막지 않는다
	params.FilterDescendantsInstances = { zone }
	local beams = Instance.new("Folder")
	beams.Name = "빛줄기"
	beams.Parent = workspace -- 광선에 걸리지 않게 던전 밖에
	local mirrors: { [Model]: CFrame } = {}
	local reached = false

	local function setLocked(locked: boolean)
		for _, lever in CollectionService:GetTagged("DoorLever") do
			if lever:GetAttribute("Need") == "빛" then
				lever:SetAttribute("Locked", locked)
			end
		end
	end

	-- 빛이 문의 해 문양에 닿으면 그 자리(문짝 사이 틈으로 새지 않게 여기서 끊는다)
	local function touchesGoal(from: Vector3, to: Vector3): Vector3?
		for _, goal in CollectionService:GetTagged("LightGoal") do
			if goal:IsA("BasePart") then
				local dir = (to - from).Unit
				local along = (goal.Position - from):Dot(dir)
				if along > 0 and (from + dir * along - goal.Position).Magnitude < goal.Size.Y / 2 and along < (to - from).Magnitude + 3 then
					return from + dir * along
				end
			end
		end
		return nil
	end

	local trace: () -> ()
	local function reset()
		reached = false
		setLocked(true)
		for mirror, home in mirrors do
			mirror:PivotTo(home)
		end
		trace()
	end

	function trace()
		beams:ClearAllChildren()
		local from, dir = source.Position, source.CFrame.LookVector
		for _ = 1, 8 do
			local hit = workspace:Raycast(from + dir * 2, dir * LIGHT_REACH, params)
			local mirror = hit and hit.Instance:FindFirstAncestorOfClass("Model")
			while mirror and not mirrors[mirror] do
				mirror = mirror:FindFirstAncestorOfClass("Model")
			end
			local to = if mirror
				then Vector3.new(mirror:GetPivot().X, from.Y, mirror:GetPivot().Z)
				elseif hit then hit.Position
				else from + dir * LIGHT_REACH
			local goal = touchesGoal(from, to)
			to = goal or to
			local beam = Instance.new("Part")
			beam.Name, beam.Anchored = "빛", true
			beam.CanCollide, beam.CanQuery, beam.CanTouch, beam.CastShadow = false, false, false, false
			beam.Material, beam.Color, beam.Transparency = Enum.Material.Neon, Color3.fromRGB(240, 208, 156), 0.4
			beam.Size = Vector3.new(0.4, 0.4, (to - from).Magnitude)
			beam.CFrame = CFrame.lookAt((from + to) / 2, to)
			beam.Parent = beams
			if goal and not reached then
				reached = true
				setLocked(false)
				task.delay(LIGHT_SECONDS, reset)
			end
			if goal or not mirror then
				break
			end
			local normal = mirror:GetPivot().LookVector
			local facing = dir:Dot(normal)
			if math.abs(facing) < 0.2 then
				break -- 거울 옆날에 맞음
			end
			dir = (dir - normal * 2 * facing).Unit
			from = to
		end
	end

	each("LightMirror", function(instance)
		if not instance:IsA("Model") or mirrors[instance] then
			return
		end
		local face = instance:FindFirstChild("거울면")
		if not (face and face:IsA("BasePart")) then
			return
		end
		instance.PrimaryPart = face -- 돌리는 축 = 거울 면 가운데
		mirrors[instance] = instance:GetPivot()
		prompt(face, "거울 돌리기", "", 0, function()
			if not reached then -- 문이 열려 있는 동안은 그대로 둔다
				instance:PivotTo(instance:GetPivot() * CFrame.Angles(0, math.rad(45), 0))
				trace()
			end
		end)
		trace()
	end)
	setLocked(true)
	trace()
end

function GeoService.Start()
	each("LightSource", function(source)
		if source:IsA("BasePart") then
			startLight(source)
		end
	end)
	each("EmberSource", function(source)
		prompt(source, "불씨 들기", "불의 글라디우스", 0.4, giveEmber)
	end)
	each("Forge", function(forge)
		prompt(forge, "불 붙이기", "식은 화로", 0.6, function(player)
			local ember = player.Character and player.Character:FindFirstChild("Ember")
			if not ember or forge:GetAttribute("Lit") then
				return
			end
			ember:Destroy()
			setLit(forge, true)
			task.delay(FORGE_SECONDS, setLit, forge, false)
		end)
		setLit(forge, false)
	end)
	local dry: { [string]: boolean } = {}
	each("Valve", function(valve)
		prompt(valve, "밸브 돌리기", "용암 수문", 0.8, function()
			local channel = valve:GetAttribute("Channel")
			if type(channel) ~= "string" or dry[channel] then
				return
			end
			dry[channel] = true
			local info = TweenInfo.new(2.5, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
			local moved: { [BasePart]: CFrame } = {}
			for _, lava in CollectionService:GetTagged("Lava") do
				if lava:IsA("BasePart") and lava:GetAttribute("Channel") == channel then
					moved[lava] = lava.CFrame
					TweenService:Create(lava, info, { CFrame = lava.CFrame - Vector3.new(0, SINK, 0) }):Play()
				end
			end
			task.delay(DRY_SECONDS, function()
				for lava, home in moved do
					TweenService:Create(lava, info, { CFrame = home }):Play()
				end
				dry[channel] = nil
			end)
		end)
	end)
end

return GeoService
