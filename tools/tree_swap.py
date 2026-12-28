# -*- coding: utf-8 -*-
"""tree_swap.py — 틀을 다시 가져온 뒤 이미 놓인 것을 새 틀로 바꿔 끼운다. (2026-12-28 나무를 가닥 줄기로 새로 지으며)

  python tools/tree_swap.py keep               → 옛 틀(RomanKit.V_* · ForestKit)을 ServerStorage._옛틀 로 복사해 둔다
  python tools/import_fbx.py models/TreeKit.fbx models/WoodKit.fbx models/GreenKit.fbx ; python tools/kalodor_kit.py TreeKit (WoodKit · GreenKit 도 하나씩)
  python tools/tree_swap.py forest             → V_Oak_A … 를 ForestKit.Oak_A … 로(+ 눈나무 Snow_*)
  python tools/tree_swap.py swap               → 온 Workspace 에서 세 틀 파일의 옛 메시를 새 틀로(자리·배율·태그·속성·불빛 그대로). 다른 틀은 건드리지 않는다
  python tools/tree_swap.py done               → _옛틀 을 지운다"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_run import Studio  # noqa: E402

TREES = ("Oak_A", "Oak_B", "Giant_A", "Birch_A", "Pine_A", "Pine_B", "Bush_A", "Bush_B", "Log_A", "Palm_A", "Palm_B")
KEEP = """
assert(not SS:FindFirstChild("_옛틀"), "_옛틀 이 이미 있다: 먼저 swap · done")
local f, n = Instance.new("Folder"), 0
f.Name, f.Parent = "_옛틀", SS
for _, k in { SS.RomanKit, SS.ForestKit } do for _, m in k:GetChildren() do
	if k == SS.ForestKit or m.Name:find("^V_") then m:Clone().Parent = f n += 1 end
end end
return "간직 " .. n
"""
FOREST = """
local FK, n = SS.ForestKit, 0
local NAMES = { "Oak_A", "Oak_B", "Giant_A", "Birch_A", "Pine_A", "Pine_B", "Bush_A", "Bush_B", "Log_A", "Palm_A", "Palm_B" }
local function put(src, name, snow)
	local m = src:Clone()
	m.Name = name
	for _, p in m:GetChildren() do
		local hard = p.Name == "Wood"
		p.CollisionFidelity = if hard then Enum.CollisionFidelity.Hull else Enum.CollisionFidelity.Box
		p.CanCollide, p.CanQuery, p.CanTouch = hard, hard, false
		p.DoubleSided = name:find("Palm") ~= nil
		p.RenderFidelity = Enum.RenderFidelity.Automatic                                     -- 멀면 저절로 성글게
		if snow and p.Name == "LeafA" then p.Color, p.Material = Color3.fromRGB(232, 240, 248), Enum.Material.Snow end
		if snow and p.Name == "LeafB" then p.Color, p.Material = Color3.fromRGB(104, 132, 142), Enum.Material.Snow end
	end
	local o = Instance.new("Part")
	o.Name, o.Size, o.Transparency, o.Anchored = "Origin", Vector3.one, 1, true
	o.CanCollide, o.CanQuery, o.CanTouch = false, false, false
	o.CFrame, o.Parent = CFrame.new(), m
	m.PrimaryPart = o
	local old = FK:FindFirstChild(name)
	if old then old:Destroy() end
	m.Parent = FK
	n += 1
end
for _, k in NAMES do
	local src = assert(SS.RomanKit:FindFirstChild("V_" .. k), "틀이 없다 V_" .. k)
	put(src, k)
	if k == "Pine_A" or k == "Pine_B" or k == "Birch_A" then put(src, "Snow_" .. k, true) end
	src:Destroy()
end
return "숲 틀 " .. n
"""
SWAP = """
local old, n, miss, by, ONLY = SS["_옛틀"], 0, 0, {}, game:GetService("HttpService"):JSONDecode([[%s]])
local todo = {}
for _, m in workspace:GetDescendants() do if m:IsA("Model") and ONLY[m.Name] and old:FindFirstChild(m.Name) then table.insert(todo, m) end end
for _, m in todo do
	local a, b = old[m.Name], SS.ForestKit:FindFirstChild(m.Name) or SS.RomanKit:FindFirstChild(m.Name)
	if not b then continue end
	-- 같은 메시가 아직 놓여 있나: 그 조각으로 자리와 배율을 되짚는다(피벗은 못 믿는다)
	local at, s
	local ids = {}
	for _, p in a:GetChildren() do if p:IsA("MeshPart") then ids[p.MeshId] = p end end
	for _, p in m:GetChildren() do
		local q = p:IsA("MeshPart") and ids[p.MeshId]
		if q then
			s = p.Size.X / q.Size.X
			local rel = a:GetPivot():ToObjectSpace(q.CFrame)
			at = p.CFrame * (CFrame.new(rel.Position * s) * rel.Rotation):Inverse()
			break
		end
	end
	if not at then miss += 1 continue end
	local c = b:Clone()
	local dim = nil
	if math.abs(s - 1) > 0.001 then c:ScaleTo(s) end
	c:PivotTo(at)
	local o = c:FindFirstChild("Origin")
	if o then o:Destroy() end
	for k, v in m:GetAttributes() do c:SetAttribute(k, v) end
	for _, t in m:GetTags() do c:AddTag(t) end
	for _, p in m:GetChildren() do if not p:IsA("MeshPart") and p.Name ~= "Origin" and p.Name ~= "막이" and not c:FindFirstChild(p.Name) then p.Parent = c end end
	for _, p in m:GetDescendants() do                                                        -- 자리마다 낮춘 불빛은 그대로
		local q = (p:IsA("Light") and c:FindFirstChildWhichIsA(p.ClassName, true)) or (p:IsA("BasePart") and p.Material == Enum.Material.Neon and c:FindFirstChild(p.Name))
		if q and p:IsA("Light") then q.Brightness, q.Range, q.Color, q.Enabled = p.Brightness, p.Range, p.Color, p.Enabled elseif q then q.Color = p.Color end
	end
	c.Parent = m.Parent
	m:Destroy()
	n += 1
	by[c.Name] = (by[c.Name] or 0) + 1
end
local t = {}
for k, v in by do table.insert(t, k .. " " .. v) end
table.sort(t)
return "바꿈 " .. n .. " · 옛 메시가 없는 것(이미 새 틀) " .. miss .. "\\n" .. table.concat(t, ", ")
"""
DONE = """SS["_옛틀"]:Destroy() return "치움" """

if __name__ == "__main__":
    st = Studio()
    try:
        kits = [k for f in ("TreeKit", "WoodKit", "GreenKit") for k in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", f + ".json"), encoding="utf-8")) if k[0] != "_"]
        if "나무만" in sys.argv:                                                                 # 나무 틀만 바뀌었을 때(다른 틀 소품은 안 건드린다)
            sys.argv.remove("나무만")
            kits = ["V_" + t for t in TREES]
        only = {k[2:] if k in ("V_" + t for t in TREES) else k: True for k in kits} | {"Snow_Pine_A": True, "Snow_Pine_B": True, "Snow_Birch_A": True}
        for a in sys.argv[1:]:
            print(st.run('local SS = game:GetService("ServerStorage")\n' + {"keep": KEEP, "forest": FOREST, "swap": SWAP % json.dumps(only), "done": DONE}[a]))
    finally:
        st.close()
