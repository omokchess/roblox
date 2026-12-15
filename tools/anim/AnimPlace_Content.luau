--!nocheck
--[[
	AnimPlace_Content.luau — 애니메이션 전용 플레이스(Eclipse Animator 용)의 내용을 짓는다. (2026-12-15)
	사용자: "모션을 그냥 내가 짜야겠어. 이클립스 애니메이터도 구매 했어. 내가 애니메이션 짜기 편하게 따로 플레이스를 만들고, 이클립스 애니메이터 세팅좀 해줘."

	돌리는 곳: tools/anim/build_anim_place.luau(Lune)가 스튜디오와 같은 모듈 트리를 지은 뒤 이 파일을 돌리고
	결과를 animation/DeProfundis_Animation.rbxl 로 저장한다. 스튜디오 편집 모드에서 그대로 돌려도 같은 것을 짓는다.

	짓는 것(MotionStudio_Export.luau 와 같은 인형 — 게임 캐릭터와 같은 R6 관절, 직업 기본 무기를 GripW/GripO 모터로 쥠):
	  workspace.Rigs.<직업Id>   인형(정면 = -Z = 적 쪽). 무기 부품 이름은 W_/O_ 머리(편집기는 부품 이름이 겹치면 못 쓴다)
	  workspace.Stage           바닥·이름표·적 자리 표시(잠금 — 클릭해도 안 잡힌다)
	  ServerStorage.RBX_ANIMSAVES.<직업Id>   지금 게임 모션을 KeyframeSequence 로(이름 "Idle 대기", "Skill_PointBlank …", "Field_Walk 필드_걷기")
	                                         맞는 순간·돌진 등 사건은 KeyframeMarker(이름 = k, 값 = "i=1;to=Target")
]]
local RS = game:GetService("ReplicatedStorage")
local Client = game:GetService("StarterPlayer").StarterPlayerScripts.Client

local MotionMath = require(RS.Shared.Combat.MotionMath)
local MotionImport = require(RS.Shared.Combat.MotionImport)
local MotionKit = require(RS.Shared.Combat.MotionKit)
local CombatMotions = require(RS.Shared.Combat.CombatMotions)
local BattleSkills = require(RS.Shared.BattleSkills)
local CharacterDefinitions = require(RS.Shared.CharacterDefinitions)
local CombatRig = require(Client.Combat.CombatRig)
local CombatWeapons = require(Client.Combat.CombatWeapons)
local FieldFolder = RS.Shared.Combat:FindFirstChild("FieldMotions")

local SPACING = 12
local ENEMY_Z = -9 -- 적 자리 표시(돌진 없이 제자리에서 칠 때 닿는 거리 참고)

-- 표준 R6(게임 캐릭터와 같은 C0·C1)
local function stdRig(name, color, at)
	local rig = Instance.new("Model")
	rig.Name = name
	local function part(n, size, c)
		local p = Instance.new("Part")
		p.Name = n
		p.Size = size
		p.Color = c
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.CanCollide = false
		p.Parent = rig
		return p
	end
	local root = part("HumanoidRootPart", Vector3.new(2, 2, 1), color)
	root.Transparency = 1
	root.Anchored = true
	root.CFrame = at
	local torso = part("Torso", Vector3.new(2, 2, 1), color)
	local head = part("Head", Vector3.new(2, 1, 1), Color3.fromRGB(240, 205, 170))
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.Head
	mesh.Scale = Vector3.new(1.25, 1.25, 1.25)
	mesh.Parent = head
	local face = Instance.new("Decal")
	face.Name = "face"
	face.Texture = "rbxasset://textures/face.png"
	face.Face = Enum.NormalId.Front
	face.Parent = head
	local skin = Color3.fromRGB(240, 205, 170)
	local ra = part("Right Arm", Vector3.new(1, 2, 1), skin)
	local la = part("Left Arm", Vector3.new(1, 2, 1), skin)
	local rl = part("Right Leg", Vector3.new(1, 2, 1), color:Lerp(Color3.new(0, 0, 0), 0.35))
	local ll = part("Left Leg", Vector3.new(1, 2, 1), color:Lerp(Color3.new(0, 0, 0), 0.35))
	local function motor(parent, n, p0, p1, c0, c1)
		local m = Instance.new("Motor6D")
		m.Name = n
		m.Part0, m.Part1, m.C0, m.C1 = p0, p1, c0, c1
		m.Parent = parent
	end
	local ROOT = CFrame.new(0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0)
	motor(root, "RootJoint", root, torso, ROOT, ROOT)
	motor(torso, "Neck", torso, head, CFrame.new(0, 1, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0), CFrame.new(0, -0.5, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0))
	motor(torso, "Right Shoulder", torso, ra, CFrame.new(1, 0.5, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0), CFrame.new(-0.5, 0.5, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0))
	motor(torso, "Left Shoulder", torso, la, CFrame.new(-1, 0.5, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0), CFrame.new(0.5, 0.5, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0))
	motor(torso, "Right Hip", torso, rl, CFrame.new(1, -1, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0), CFrame.new(0.5, 1, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0))
	motor(torso, "Left Hip", torso, ll, CFrame.new(-1, -1, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0), CFrame.new(-0.5, 1, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0))
	local hum = Instance.new("Humanoid")
	hum.RigType = Enum.HumanoidRigType.R6
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.Parent = rig
	Instance.new("Animator").Parent = hum
	rig.PrimaryPart = root
	return rig
end

local JOINTS = {
	{ "HumanoidRootPart", "RootJoint", "Torso" },
	{ "Torso", "Neck", "Head" },
	{ "Torso", "Right Shoulder", "Right Arm" },
	{ "Torso", "Left Shoulder", "Left Arm" },
	{ "Torso", "Right Hip", "Right Leg" },
	{ "Torso", "Left Hip", "Left Leg" },
}

local LABEL = {
	Idle = "대기",
	GuardIdle = "가드대기",
	Held = "들림",
	Drop = "내려놓임",
	Hit = "피격",
	Guard = "방어",
	Dodge = "회피",
	Death = "쓰러짐",
}
local FIELD_LABEL = { Idle = "대기", Walk = "걷기", Run = "뛰기", Jump = "점프", Fall = "낙하", Land = "착지", Sit = "앉기" }

local function buildSequence(rig, api, gripMotors, key, label, motion)
	local compiled = MotionMath.Compile(motion)
	local frames = MotionImport.Frames(compiled)
	local seq = Instance.new("KeyframeSequence")
	seq.Name = key .. " " .. label
	seq.Loop = compiled.Loop == true
	seq.Priority = Enum.AnimationPriority.Action
	local byTime = {}
	for _, f in frames do
		api:Apply(f.pose)
		local style, dir = MotionImport.PoseEase(f.nextE)
		local kf = Instance.new("Keyframe")
		kf.Time = f.t
		local function pose(name, cf, parent)
			local p = Instance.new("Pose")
			p.Name = name
			p.CFrame = cf
			p.EasingStyle, p.EasingDirection = style, dir
			p.Weight = 1
			p.Parent = parent
			return p
		end
		local hrp = pose("HumanoidRootPart", CFrame.new(), kf)
		hrp.Weight = 0
		local made = { HumanoidRootPart = hrp }
		for _, j in JOINTS do
			local m = rig[j[1]]:FindFirstChild(j[2])
			made[j[3]] = pose(j[3], m.Transform, made[j[1]])
		end
		for slot, m in gripMotors do
			pose("Grip" .. slot, m.Transform, made[m.Part0.Name])
		end
		kf.Parent = seq
		byTime[f.t] = kf
	end
	for _, ev in compiled.Events or {} do
		local kf = nil
		for t, k in byTime do
			if math.abs(t - ev.t) < 1e-3 then
				kf = k
			end
		end
		if not kf then
			kf = Instance.new("Keyframe")
			kf.Time = ev.t
			kf.Parent = seq
			byTime[ev.t] = kf
		end
		local marker = Instance.new("KeyframeMarker")
		marker.Name = tostring(ev.k)
		marker.Value = MotionImport.EncodeEvent(ev)
		marker.Parent = kf
	end
	seq:SetAttribute("Sig", MotionImport.Signature(seq))
	return seq
end

local rigs = Instance.new("Folder")
rigs.Name = "Rigs"
local stage = Instance.new("Folder")
stage.Name = "Stage"

local function prop(name, size, cf, color, material, transparency)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored, p.Locked = true, true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.Transparency = transparency or 0
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = stage
	return p
end
local function label(part, text, size)
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(220, size or 30)
	bb.AlwaysOnTop = true
	bb.Parent = part
	local tl = Instance.new("TextLabel")
	tl.Size = UDim2.fromScale(1, 1)
	tl.BackgroundTransparency = 1
	tl.TextColor3 = Color3.new(1, 1, 1)
	tl.TextStrokeTransparency = 0.3
	tl.TextSize = 16
	tl.AutoLocalize = false
	tl.Text = text
	tl.Parent = bb
end

local classes = {}
for _, def in CharacterDefinitions.All() do
	if CombatMotions.Sets[def.Id] then
		table.insert(classes, def)
	end
end

local width = SPACING * (#classes + 1)
prop("Floor", Vector3.new(width, 1, 40), CFrame.new(SPACING * (#classes - 1) / 2, -0.5, -4), Color3.fromRGB(46, 44, 52), Enum.Material.Slate)

local store = game:GetService("ServerStorage"):FindFirstChild("RBX_ANIMSAVES") or Instance.new("Model")
store.Name = "RBX_ANIMSAVES"
store.Parent = game:GetService("ServerStorage")

local lines, total = {}, 0
for i, def in classes do
	local classId = def.Id
	local at = CFrame.new((i - 1) * SPACING, 3, 0)
	local rig = stdRig(classId, Color3.fromHSV((i * 0.11) % 1, 0.35, 0.75), at)
	rig:SetAttribute("ClassId", classId)
	rig.Parent = rigs

	local sign = prop("Name_" .. classId, Vector3.new(1, 1, 1), at * CFrame.new(0, 4.5, 0), Color3.new(1, 1, 1), nil, 1)
	sign.CanCollide = false
	label(sign, (def.Name or classId) .. " (" .. classId .. ")")
	local enemy = prop("Enemy_" .. classId, Vector3.new(4, 3, 4), CFrame.new(at.X, 1.5, ENEMY_Z), Color3.fromRGB(200, 70, 70), nil, 0.6)
	enemy.CanCollide = false
	label(enemy, "적 자리", 24)

	local api = CombatRig.new(rig)
	local gripMotors = {}
	local weapons = CombatWeapons.Attach(rig, api, nil, classId)
	-- 떠 있는 무기(오브·별)는 관절이 없어 편집기에서 못 움직인다 — 인형에선 뺀다(게임에선 코드가 돌린다)
	for _, orb in weapons.Orbs do
		orb:Destroy()
	end
	for _, line in weapons.Lines or {} do
		line.Part:Destroy()
	end
	for slot, model in weapons.Pieces do
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				d.Name = if d == model.PrimaryPart then "Grip" .. slot else slot .. "_" .. d.Name
			end
		end
		gripMotors[slot] = weapons.Motors[slot]
	end

	-- 애니메이션 편집기 저장 방식: RBX_ANIMSAVES / ObjectValue <직업>(Value = 인형) / 모션들, 인형 AnimSaves = 그 ObjectValue
	local saves = Instance.new("ObjectValue")
	saves.Name = classId
	saves.Value = rig
	saves.Parent = store
	local pointer = Instance.new("ObjectValue")
	pointer.Name = "AnimSaves"
	pointer.Value = saves
	pointer.Parent = rig

	local set = CombatMotions.Sets[classId]
	local list = {}
	if set.Stance then
		table.insert(list, { "Stance", "기본자세", { Duration = 1, Loop = true, Keys = { MotionKit.K(0, nil, set.Stance) } } })
	end
	for key, text in LABEL do
		local motion = set[key] or CombatMotions.Sets.Common[key]
		if motion and motion.Keys then
			table.insert(list, { key, text, motion })
		end
	end
	local ids, seen = {}, {}
	for _, s in BattleSkills.ForClass(classId) do
		table.insert(ids, s.Id)
	end
	for _, s in BattleSkills.Common() do
		table.insert(ids, s.Id)
	end
	for id in set.Skills or {} do
		table.insert(ids, id)
	end
	for _, s in BattleSkills.Upgrades() do
		if s.ClassId == classId then
			table.insert(ids, s.Id)
		end
	end
	for _, id in ids do
		if not seen[id] then
			seen[id] = true
			local s = BattleSkills.ById(id)
			local motion = CombatMotions.Skill(classId, id)
			if motion and motion.Keys then
				table.insert(list, { "Skill_" .. id, (s and s.Name or id):gsub("%s", "_"), motion })
			end
		end
	end
	local field = FieldFolder and FieldFolder:FindFirstChild(classId)
	if field then
		local fm = require(field)
		for key, text in FIELD_LABEL do
			if fm[key] and fm[key].Keys then
				table.insert(list, { "Field_" .. key, "필드_" .. text, fm[key] })
			end
		end
		for n, m in fm.Combo or {} do
			table.insert(list, { "Field_Combo" .. n, "필드_평타" .. n, m })
		end
	end
	table.sort(list, function(a, b)
		return a[1] < b[1]
	end)

	local n = 0
	for _, item in list do
		local ok, err = pcall(function()
			buildSequence(rig, api, gripMotors, item[1], item[2], item[3]).Parent = saves
		end)
		if ok then
			n += 1
		else
			table.insert(lines, classId .. " " .. item[1] .. " 실패: " .. tostring(err))
		end
	end
	api:Reset()
	total += n
	table.insert(lines, string.format("%s 모션 %d개", classId, n))
end
stage.Parent = workspace
rigs.Parent = workspace

return { Total = total, Lines = lines, Classes = #classes, Width = width }
