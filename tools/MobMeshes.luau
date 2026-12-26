--!nocheck
--[[
	MobMeshes.luau — 2026-12-20. 가져온 models/mobs/Mobs.glb(또는 SandWorm.glb — 든 몹만 바꾸고 나머지는 둔다)를 몹 메시 창고 ReplicatedStorage.MobMeshes.<부품 이름> 으로 가른다.
	스튜디오 3D 가져오기로 Mobs.glb 를 넣은 뒤:  python tools/studio_run.py run tools/MobMeshes.luau
	자리·크기는 MobRigs(블렌더가 같이 뽑은 표)가 정하므로 여기서는 이름·크기·방향이 표와 맞는지 확인만 한다. 하나라도 다르면 아무것도 안 바꾼다.
]]
local RS = game:GetService("ReplicatedStorage")
local rigs = require(RS.Shared.Combat.MobRigs)
local marker = workspace:FindFirstChild("MobsOrigin_Marker", true)
assert(marker, "표지(MobsOrigin_Marker)가 없다 — Mobs.glb 를 먼저 가져올 것")
local imported = marker
while imported.Parent ~= workspace do
	imported = imported.Parent
end
local parts = {}
for _, d in imported:GetDescendants() do
	if d:IsA("MeshPart") then
		parts[d.Name] = d
	end
end
marker = parts.MobsOrigin_Marker
local k = 1 / marker.Size.X
-- 스튜디오는 GLB 를 아무 각도로나 돌려 놓는다. 앞 표지가 -Z 에 오게 되돌린 틀에서 잰다
local f = marker.CFrame:PointToObjectSpace(parts.MobsFront_Marker.Position)
local frame = marker.CFrame * CFrame.Angles(0, math.atan2(-f.X, -f.Z), 0)

local wrong, take = {}, {}
for id, rig in rigs do
	if not parts[rig.Parts[1].Name] then
		continue -- 이 파일에 없는 몹
	end
	for _, s in rig.Parts do
		local p = parts[s.Name]
		if not p then
			table.insert(wrong, "없음 " .. s.Name)
			continue
		end
		local rel = frame:ToObjectSpace(p.CFrame)
		local far = (rel.Position * k - Vector3.new(table.unpack(s.At))).Magnitude
		local size = (p.Size * k - Vector3.new(table.unpack(s.Size))).Magnitude
		local turn = math.deg(select(2, rel:ToAxisAngle()))
		if far > 0.05 or size > 0.05 then
			table.insert(wrong, string.format("%s 자리 %.3f 크기 %.3f 회전 %.0f", s.Name, far, size, turn))
		end
		table.insert(take, { p, s, turn, rel.Rotation })
	end
end
local turns = {}
for _, t in take do
	local key = math.round(t[3])
	turns[key] = (turns[key] or 0) + 1
end
local said = {}
for key, n in turns do
	table.insert(said, key .. "도 " .. n .. "개")
end
print("가져온 것", #take, "배율", k, "부품 회전", table.concat(said, " "))
if #wrong > 0 or #take == 0 then
	print("안 맞음", #wrong, table.concat(wrong, "\n", 1, math.min(#wrong, 12)))
	return
end
local root = RS:FindFirstChild("MobMeshes") or Instance.new("Folder")
root.Name = "MobMeshes"
for _, t in take do
	local p, s = t[1], t[2]
	local old = root:FindFirstChild(p.Name)
	if old then
		old:Destroy()
	end
	p.Size = Vector3.new(table.unpack(s.Size))
	p.CFrame = CFrame.new(table.unpack(s.At)) * t[4]
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	p.Parent = root
end
root.Parent = RS
imported:Destroy()
print("ReplicatedStorage.MobMeshes", #root:GetChildren())
