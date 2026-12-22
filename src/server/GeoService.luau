--!strict
--[[
	GeoService — 지열지대 지하의 서버 기믹(2026-12-23). 맵이 붙인 꼬리표만 본다(tools/geo_under.py).
	  불 옮기기  EmberSource 파트에서 불씨를 들고(60초) Forge 파트(속성 Forge = 이름)에 붙인다. 붙은 불은 10분 간다.
	             모든 화로가 타면 속성 Need = "화로" 인 DoorLever 의 Locked 가 풀린다(문을 연 기록은 DoorService 가 사람마다 저장).
	  밸브       Valve 파트(속성 Channel)를 돌리면 같은 Channel 의 Lava 파트가 가라앉아 골이 마른다. 4분 뒤 다시 찬다.
	증기·간헐천·굳는 판·상승기류는 시간표만 있으면 되므로 GeoView(클라이언트)와 LavaService 가 GeoRules.Blowing 으로 따로 센다.
]]

local CollectionService = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")

local GeoService = {}

local EMBER_SECONDS = 60
local FORGE_SECONDS = 600
local DRY_SECONDS = 240
local SINK = 7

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

function GeoService.Start()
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
