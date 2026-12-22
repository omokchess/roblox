--!nocheck
--[[
	WeaponMeshes.luau — 2026-10-02. 블렌더 models/weapons/Weapons.fbx 를 가져온 모델을 무기 메시 창고로 가른다.

	가져온 모델 안 MeshPart 이름 "<무기Id>_<Main|Off>_<묶음>"(build_weapons.py)을
	ReplicatedStorage.WeaponMeshes.<무기Id>.<Main|Off>.<묶음> 으로 옮긴다.
	원점 표지 WeaponsOrigin_Marker(무기 공간 1×1×1)로 원점(쥐는 점)과 스터드 배율을 되찾고,
	MeshPart 마다 속성 Offset = 쥐는 점 기준 자리(CFrame)를 적는다 — CombatWeapons 가 이 값으로 Grip 에 용접한다.
	색·재질은 여기서 안 입힌다(WeaponDefinitions 의 Skins 를 CombatWeapons 가 입힌다).
	같은 무기를 다시 가져오면 그 조각(Main·Off)을 통째로 갈아 끼운다(옛 묶음은 지운다). 보고: /weaponmeshes
]]
local HS = game:GetService("HttpService")
local RS = game:GetService("ReplicatedStorage")
local lines = {}
local function say(f, ...)
	lines[#lines + 1] = string.format(f, ...)
end
local ok, err = pcall(function()
	local marker
	for _, d in workspace:GetDescendants() do
		if d:IsA("MeshPart") and d.Name == "WeaponsOrigin_Marker" then
			marker = d
			break
		end
	end
	assert(marker, "표지(WeaponsOrigin_Marker)가 없다 — Weapons.fbx 를 먼저 가져올 것")
	-- 가져온 묶음 = workspace 바로 아래 조상(GLB 는 조각마다 "_Node" 모델로 한 번 더 감싸므로 가장 가까운 Model 이 아니다)
	local imported = marker
	while imported.Parent and imported.Parent ~= workspace do
		imported = imported.Parent
	end
	if imported == marker then
		imported = workspace
	end
	local k = 1 / marker.Size.X
	say("표지 크기 %.4f → 배율 %.4f", marker.Size.X, k)
	-- 스튜디오가 GLB 를 세로축으로 반 바퀴 돌려 가져오면(2026-12-18 실제로 그랬다) 앞 표지가 +Z 에 온다 — 되돌린다
	local front = imported:FindFirstChild("WeaponsFront_Marker", true)
	local turn = CFrame.identity
	if front and marker.CFrame:PointToObjectSpace(front.CFrame.Position).Z > 0 then
		turn = CFrame.Angles(0, math.pi, 0)
		say("가져온 모델이 뒤집혀 있어 180° 되돌림")
	end
	local root = RS:FindFirstChild("WeaponMeshes")
	if not root then
		root = Instance.new("Folder")
		root.Name = "WeaponMeshes"
		root.Parent = RS
	end
	local function child(parent, name, class)
		local c = parent:FindFirstChild(name)
		if not c then
			c = Instance.new(class)
			c.Name = name
			c.Parent = parent
		end
		return c
	end
	local n, pieces = 0, {}
	for _, mp in imported:GetDescendants() do
		if not mp:IsA("MeshPart") or mp == marker or mp == front then
			continue
		end
		local wid, piece, group = string.match(mp.Name, "^(%w+)_(%a+)_(%w+)")
		if not wid or (piece ~= "Main" and piece ~= "Off") then
			say("모르는 이름 %s", mp.Name)
			continue
		end
		local holder = child(child(root, wid, "Folder"), piece, "Model")
		-- 이번에 가져온 조각은 옛 묶음을 다 비운다(2026-12-16 고급판은 묶음 이름이 바뀌어 옛 것이 남으면 겹친다)
		if not pieces[wid .. "." .. piece] then
			holder:ClearAllChildren()
		end
		local rel = marker.CFrame:ToObjectSpace(mp.CFrame)
		local offset = turn * CFrame.new(rel.Position * k) * rel.Rotation
		mp.Size = mp.Size * k
		mp.Anchored = true
		mp.CanCollide, mp.CanQuery, mp.CanTouch = false, false, false
		mp.DoubleSided = true -- 열린 조각의 속이 비쳐 보이지 않게(2026-12-23)
		mp:SetAttribute("Offset", offset)
		mp.CFrame = offset
		mp.Name = group
		mp.Parent = holder
		n += 1
		pieces[wid .. "." .. piece] = (pieces[wid .. "." .. piece] or 0) + 1
	end
	local keys = {}
	for key, c in pieces do
		keys[#keys + 1] = key .. " " .. c
	end
	table.sort(keys)
	say("메시 %d개: %s", n, table.concat(keys, ", "))
	if imported ~= workspace then
		imported:Destroy()
	end
end)
HS:PostAsync("http://127.0.0.1:34999/weaponmeshes", tostring(ok) .. " " .. tostring(err) .. "\n" .. table.concat(lines, "\n"))
