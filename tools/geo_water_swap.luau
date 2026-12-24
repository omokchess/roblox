--!nocheck
-- 2026-12-24 굳은 물줄기를 뺀 물 메시(Water<틀>.fbx)로 틀(RomanKit)과 놓인 모델의 HotWater 를 바꾼다. 흐르는 물은 src/client/FlowView.luau
local SS = game:GetService("ServerStorage")
local out = {}
for from, name in { WaterSFountain = "S_Fountain", WaterThermae = "Thermae", WaterBasilica = "Basilica" } do
	local imp = assert(workspace:FindFirstChild(from), from)
	local mark = assert(imp:FindFirstChild("RomanOrigin_Marker", true))
	local k, new = 0.8 / mark.Size.X, nil
	for _, d in imp:GetDescendants() do
		if d:IsA("MeshPart") and d ~= mark then
			assert(not new, "메시가 둘 이상")
			new = d
		end
	end
	local rel, size, n = CFrame.new((new.Position - mark.Position) * k) * new.CFrame.Rotation, new.Size * k, 0
	local function fix(m)
		local old = {}
		for _, c in m:GetChildren() do
			if c.Name == "HotWater" and c:IsA("MeshPart") then table.insert(old, c) end
		end
		if #old == 0 then return end
		local p, s = new:Clone(), m:GetScale()
		p.Name, p.Color, p.Material, p.Transparency, p.Anchored = "HotWater", old[1].Color, old[1].Material, old[1].Transparency, true
		p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow, p.DoubleSided = false, false, false, false, true
		p.CollisionFidelity = Enum.CollisionFidelity.Box
		p.Size = size * s
		p.CFrame = m:GetPivot() * CFrame.new(rel.Position * s) * rel.Rotation
		for _, c in old do c:Destroy() end
		p.Parent = m
		n += 1
		table.insert(out, string.format("%s %s | %s", name, tostring(m:GetPivot():PointToObjectSpace(p.Position)), tostring(p.Size)))
	end
	fix(SS.RomanKit[name])
	for _, d in workspace.Surface["지열지대"]:GetDescendants() do
		if d:IsA("Model") and d.Name == name then fix(d) end
	end
	imp:Destroy()
end
return table.concat(out, "\n")
