--!nocheck
--[[
	AnimPlace_Weapons.luau — 애니메이션 플레이스 인형들의 무기를 블렌더 메시(고급판)로 바꾼다. (2026-12-17)
	사용자: "무기들 모델링 끝나면 지금 애니메이션 플레이스에 적용 하고".

	돌리는 법: 이 플레이스는 HTTP 요청이 꺼져 있다(켜지 않는다) — tools/anim/build_weapon_pack.luau(Lune)가 이 파일과
	WeaponDefinitions·WeaponMeshes·광전사 새 모션을 animation/AnimWeaponPack.rbxm 하나로 묶는다.
	  1) 그 창에서 models/weapons/WeaponsHQ.glb 를 Ctrl+M 으로 가져오고
	  2) AnimWeaponPack.rbxm 을 workspace 에 넣은 뒤(파일에서 삽입)
	  3) 커맨드 바: require(workspace.AnimWeaponPack.Run)   — 끝나면 묶음은 스스로 지워진다

	하는 일
	  - 인형마다 CombatWeapon.W/O 의 GripW/GripO(모터 CombatGripW·소켓·궤적)는 그대로 두고 나머지 부품을 지운 뒤,
	    그 직업 무기 메시를 복제해 붙인다(이름 W_/O_ + 묶음, 색·재질 = 정의 Skins). 소켓 자리·궤적 색도 새 정의로.
	    무기 관절 이름이 그대로라 Eclipse 로 짠 모션(인형.AnimSaves 아래)은 건드리지 않고 그대로 맞는다.
	  - 주인공(Protagonist) 인형이 없으면 월 브레이커 인형을 복제해 줄 끝에 세운다 — 대낫은 곡괭이 지팡이와 쥐는 법(Polearm2H)이
	    같아 그 코드 모션을 빌려 쓰므로 RBX_ANIMSAVES.WallBreaker 의 모션을 RBX_ANIMSAVES.Protagonist 로 복사한다.
	  - 메시가 없는 무기(떠 있는 오브·별 — 인형엔 원래 없음)는 그대로 둔다.
	  - 광전사 코드 모션(RBX_ANIMSAVES.Berserker)을 새 대검 쥐는 자리에 맞춘 것으로 바꾼다.
	보고: 출력 창 [무기]
]]
local RS = game:GetService("ReplicatedStorage")
local SS = game:GetService("ServerStorage")
local SPACING = 12

local lines = {}
local function say(f, ...)
	lines[#lines + 1] = string.format(f, ...)
end
local function rgb(c)
	return Color3.fromRGB(c[1], c[2], c[3])
end
local function material(name)
	local ok, m = pcall(function()
		return Enum.Material[name]
	end)
	return ok and m or Enum.Material.SmoothPlastic
end

local ok, err = pcall(function()
	if workspace:FindFirstChild("WeaponsOrigin_Marker", true) then
		require(script.Parent.WeaponMeshes) -- 방금 가져온 GLB 가 있을 때만(모션만 다시 넣을 땐 창고 것을 쓴다)
	end
	local WD = require(script.Parent.WeaponDefinitions)
	local meshRoot = assert(RS:FindFirstChild("WeaponMeshes"), "ReplicatedStorage.WeaponMeshes 가 없다 — WeaponsHQ.glb 가져오기 + tools/WeaponMeshes.luau 먼저")
	local rigs, stage = workspace.Rigs, workspace.Stage
	local store = SS.RBX_ANIMSAVES

	-- 주인공 인형(월 브레이커 복제)
	if not rigs:FindFirstChild("Protagonist") then
		local base = rigs.WallBreaker
		local last = -math.huge
		for _, r in rigs:GetChildren() do
			last = math.max(last, r.HumanoidRootPart.CFrame.Position.X)
		end
		local shift = Vector3.new(last + SPACING - base.HumanoidRootPart.CFrame.Position.X, 0, 0)
		local rig = base:Clone()
		rig.Name = "Protagonist"
		rig:SetAttribute("ClassId", "Protagonist")
		for _, d in rig:GetDescendants() do
			if d:IsA("BasePart") then
				d.CFrame += shift
			end
		end
		local entry = Instance.new("ObjectValue")
		entry.Name = "Protagonist"
		entry.Value = rig
		for _, seq in store.WallBreaker:GetChildren() do
			seq:Clone().Parent = entry
		end
		entry.Parent = store
		local saves = rig:FindFirstChild("AnimSaves")
		for _, c in saves:GetChildren() do
			c:Destroy() -- 월 브레이커 쪽 Eclipse 저장은 따라오지 않게
		end
		saves.Value = entry
		rig.Parent = rigs
		for _, prefix in { "Name_", "Enemy_" } do
			local p = stage:FindFirstChild(prefix .. "WallBreaker")
			if p then
				local q = p:Clone()
				q.Name = prefix .. "Protagonist"
				q.CFrame = p.CFrame + shift
				local label = q:FindFirstChildWhichIsA("TextLabel", true)
				if label and prefix == "Name_" then
					label.Text = "주인공 (Protagonist)"
				end
				q.Parent = stage
			end
		end
		local floor = stage:FindFirstChild("Floor")
		if floor then
			floor.Size += Vector3.new(SPACING, 0, 0)
			floor.CFrame += Vector3.new(SPACING / 2, 0, 0)
		end
		say("주인공 인형 세움(월 브레이커 복제, x %+.0f) · 코드 모션 %d개 복사", shift.X, #entry:GetChildren())
	end

	-- 코드 모션 갈아 끼우기(직업별 — 손으로 짠 Eclipse 저장 rig.AnimSaves 아래는 안 건드린다)
	for _, folder in script.Parent.Motions:GetChildren() do
		local entry = store[folder.Name]
		for _, seq in folder:GetChildren() do
			local old = entry:FindFirstChild(seq.Name)
			if old then
				old:Destroy()
			end
			seq.Parent = entry
		end
		say("%s 코드 모션 %d개", folder.Name, #entry:GetChildren())
	end

	-- 무기 메시로 바꾸기
	for _, rig in rigs:GetChildren() do
		local cls = rig:GetAttribute("ClassId") or rig.Name
		local def = WD.ForClass(cls)
		local folder = rig:FindFirstChild("CombatWeapon")
		for slot, pieceName in { W = "Main", O = "Off" } do
			local model = folder and folder:FindFirstChild(slot)
			local grip = model and model:FindFirstChild("Grip" .. slot)
			local piece = def[pieceName]
			if not grip then
				if piece and piece.Hand ~= "Float" then
					say("%s %s: 인형에 쥐는 자리가 없다(%s.%s) — 빠짐", cls, slot, def.Id, pieceName)
				end
				continue
			end
			local weapon = meshRoot:FindFirstChild(def.Id)
			local meshes = weapon and weapon:FindFirstChild(pieceName)
			if not piece or not meshes or not meshes:FindFirstChildWhichIsA("MeshPart") then
				say("%s %s: %s.%s 메시 없음 — 그대로", cls, slot, def.Id, pieceName)
				continue
			end
			for _, d in model:GetChildren() do
				if d:IsA("BasePart") and d ~= grip then
					d:Destroy()
				end
			end
			local n = 0
			for _, src in meshes:GetChildren() do
				if not src:IsA("MeshPart") then
					continue
				end
				local p = src:Clone()
				local skin = piece.Skins and piece.Skins[src.Name]
				if skin then
					p.Color = rgb(skin.Color)
					p.Material = material(skin.Material)
					p.Transparency = skin.Transparency or 0
				else
					say("  %s.%s 묶음 %s: Skins 에 없음(가져온 색 그대로)", def.Id, pieceName, src.Name)
				end
				p.Name = slot .. "_" .. src.Name
				p.Anchored = false
				p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
				p.Massless = true
				p.CastShadow = p.Material ~= Enum.Material.Neon
				local offset = src:GetAttribute("Offset") or CFrame.identity
				p.CFrame = grip.CFrame * offset
				local weld = Instance.new("Weld")
				weld.Part0 = grip
				weld.Part1 = p
				weld.C0 = offset
				weld.Parent = p
				p.Parent = model
				n += 1
			end
			for name, v in piece.Sockets or {} do
				local a = grip:FindFirstChild(name)
				if a then
					a.Position = Vector3.new(v[1], v[2], v[3])
				end
			end
			local trail = grip:FindFirstChild("Trail")
			if trail and piece.Trail then
				trail.Color = ColorSequence.new(rgb(piece.Trail), Color3.new(1, 1, 1))
			end
			say("%s %s ← %s.%s 메시 %d", cls, slot, def.Id, pieceName, n)
		end
	end
end)
print("[무기] " .. tostring(ok) .. " " .. tostring(err) .. "\n" .. table.concat(lines, "\n"))
if ok then
	script.Parent:Destroy()
end
return ok
