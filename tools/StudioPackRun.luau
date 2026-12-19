--!nocheck
--[[
	StudioPackRun.luau — build_studio_pack.luau 가 만든 묶음을 제자리에 놓는다. (2026-12-19)
	커맨드 바: require(workspace.AnimWeaponPack.Run)  — 끝나면 묶음은 스스로 지워진다. 보고: 출력 창 [묶음]
	묶음에 든 이름만 건드린다. 중간에 실패하면 묶음이 남으므로 다시 넣고 돌리면 된다.
]]
local pack = script.Parent
local RS = game:GetService("ReplicatedStorage")
local function parentOf(path)
	local parts = path:split("/")
	local node = game:GetService(parts[1])
	for i = 2, #parts - 1 do
		local child = node:FindFirstChild(parts[i])
		if not child then
			child = Instance.new("Folder")
			child.Name = parts[i]
			child.Parent = node
		end
		node = child
	end
	return node, parts[#parts]
end

assert(#pack.Items:GetChildren() == pack:GetAttribute("Count"), "묶음이 덜 들어왔다")
local holders = pack.Items:GetChildren()
table.sort(holders, function(a, b)
	return a.Name < b.Name
end)
local changed, made = 0, 0
for _, holder in holders do
	local parent, name = parentOf(holder:GetAttribute("Path"))
	local new = holder:GetChildren()[1]
	local old = parent:FindFirstChild(name)
	if old then
		for _, child in old:GetChildren() do
			child.Parent = new
		end
		old:Destroy()
		changed += 1
	else
		made += 1
	end
	new.Parent = parent
	if not new:IsA("ModuleScript") then
		new.Disabled = false
	end
end

local removed = 0
for _, path in (pack:GetAttribute("Remove") :: string):split("\n") do
	if path ~= "" then
		local parent, name = parentOf(path)
		local old = parent:FindFirstChild(name)
		if old then
			old:Destroy()
			removed += 1
		end
	end
end

local weapons = 0
for _, weapon in pack.WeaponMeshes:GetChildren() do
	local old = RS.WeaponMeshes:FindFirstChild(weapon.Name)
	if old then
		old:Destroy()
	end
	weapon.Parent = RS.WeaponMeshes
	weapons += 1
end

-- 오염지대(2026-12-19 삭제): 땅은 이미 없고 빈 폴더와 봉우리 씨앗 값만 남아 있다. 비어 있을 때만 지운다
local polluted = 0
local surface = workspace:FindFirstChild("Surface")
for _, spot in if surface then { { "World", "G_오염지대" }, { "Mountains", "M_오염지대" } } else {} do
	local folder = surface:FindFirstChild(spot[1])
	local old = folder and folder:FindFirstChild(spot[2])
	if old and #old:GetDescendants() == 0 then
		old:Destroy()
		polluted += 1
	end
end
local seeds = surface and surface:FindFirstChild("_PeakSeeds")
for _, seed in if seeds then seeds:GetChildren() else {} do
	if seed.Name:match("^오염지대|") then
		seed:Destroy()
		polluted += 1
	end
end

print(string.format("[묶음] 스크립트 바꿈 %d · 새로 %d · 지움 %d, 무기 %d, 오염지대 흔적 %d", changed, made, removed, weapons, polluted))
pack:Destroy()
return true
