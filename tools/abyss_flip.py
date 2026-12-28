# -*- coding: utf-8 -*-
"""abyss_flip.py — 심연 전경(2026-12-29 3판): 대륙을 통째로 위아래로 뒤집어 매단다 → Surface.심연. 사용자: "완벽하게 똑같이 복사하고, 건물 안에 인테리어만 안 하는거야."
x · z 는 그대로, 높이만 TOP - y. 땅·벽·길·집의 부품 = 구운 메시(abyss_bake.py, 제 모양·제 빛깔·제 재질) · 나무·집·소품 틀 = 땅 위에 있는 그 메시를 그대로 복제해 반 바퀴 돌려 매단다(5 칸 이상, 밖에서 보이는 것)
집 안은 어두운 덩이로 채운다(들어갈 수 없다) · 탑은 완성된 멀쩡한 탑(models/sanc_whole_kit.py)이라 부서진 탑과 떠도는 잔해는 안 베낀다 · 쓰러진 나무와 세계수는 거울 틀(models/abyss_fallen.py)

대륙을 고친 뒤 다시 하는 순서(10분쯤):
  python tools/continent_scan.py all · python tools/abyss_scan.py · python tools/abyss_bake.py
  blender -b -P models/abyss_kit.py -- 0 3  (1 3 · 2 3 도 함께) · python tools/import_fbx.py models/AbyssLand_*.fbx · python tools/kalodor_kit.py AbyssLand · python tools/abyss_flip.py
어둠 상자 · 둘레 바다 · 고리 신전은 mire_abyss.py(늪지대3/심연). 땅 위에 있을 때는 RegionAtmosphere 가 통째로 꺼 둔다."""
import json
import os
import sys

import mire_abyss as A
from abyss_scan import HEAD
from studio_run import Studio

START = HEAD + """
local TOP, TOWER = %f, Vector3.new(%f, 73, %f)
local AT = game:GetService("HttpService"):JSONDecode([==[%s]==])
local kit = game.ServerStorage.RomanKit
local old = workspace.Surface:FindFirstChild("심연") if old then old:Destroy() end
local old = game.ServerStorage:FindFirstChild("심연_짓는중") if old then old:Destroy() end
local top = Instance.new("Folder") top.Name = "심연_짓는중" top.Parent = game.ServerStorage
"""
TOOLS = """
local n = 0
local function group(name) local m = Instance.new("Model") m.Name, m.ModelStreamingMode, m.Parent = name, Enum.ModelStreamingMode.PersistentPerPlayer, top return m end
local function put(p, m)
	n += 1
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow, p.Locked = true, false, false, false, false, true
	p.Parent = m
end
local function bare(p)                                                                       -- geo_studio 가 올릴 때 입히는 민무늬(안 입히면 나무가 새까맣다)
	if p.Material == Enum.Material.Wood then p.MaterialVariant = "광산나무" elseif p.Material == Enum.Material.WoodPlanks then p.MaterialVariant = "광산널" end
end
local V = Vector3.new(58, 44, 92) / 255
local function shade(c) local q = Vector3.new(c.R, c.G, c.B) * .7626 + V * .07 return Color3.new(q.X, q.Y, q.Z) end        -- abyss_bake.shade 와 같은 식
"""
LAND = START + TOOLS + """
local m = group("땅")
for name, at in AT do
	for _, p in kit[name]:GetChildren() do
		if p:IsA("MeshPart") then
			local q = p:Clone()
			q.CFrame = CFrame.new(at[1], TOP, at[2]) * p.CFrame
			q.DoubleSided = false
			bare(q)
			q.RenderFidelity = Enum.RenderFidelity.Precise                                  -- 멀리서 뭉개면 벼랑이 찢어져 보인다
			put(q, m)
		end
	end
end
local land = n
m = group("집 속")
for _, r in ROOM do                                                                          -- 문으로 들여다봐도 어둡고, 들어갈 수 없다
	if r[1].Y > LOW then
		local c = Instance.new("Part")
		c.Name, c.Size, c.Color, c.Material = "속", (r[2] - Vector3.one * .6) * 1.76, Color3.fromRGB(20, 15, 34), Enum.Material.SmoothPlastic
		c.CFrame = CFrame.new(r[1].X, TOP - r[1].Y, r[1].Z) * r[1].Rotation
		put(c, m)
	end
end
local homes = n - land
m = group("탑")
for _, k in kit:GetChildren() do
	if k.Name:find("^V_Whole") then
		for _, p in k:GetChildren() do
			if p:IsA("MeshPart") then
				local q = p:Clone()
				q.CFrame = CFrame.new(TOWER.X, TOP - TOWER.Y, TOWER.Z) * CFrame.Angles(math.pi, 0, 0) * p.CFrame
				q.Color = if p.Name:find("Blue") then Color3.fromRGB(150, 220, 255) else shade(p.Color)
				if p.Name:find("Blue") then q.Material = Enum.Material.Neon end
				q.RenderFidelity = Enum.RenderFidelity.Precise
				put(q, m)
			end
		end
	end
end
return string.format("땅 메시 %%d · 집 속 %%d · 탑 %%d", land, homes, n - land - homes)
"""
THINGS = HEAD + """
local TOP, root = %f, %s
local kit = game.ServerStorage.RomanKit
local top = game.ServerStorage["심연_짓는중"]
""" + TOOLS + """
local OUT = { "^V_Tw_", "^Chunk_Tower", "^Ring_", "^Swirl", "^V_Aby", "^V_Ab_", "^V_Whole" }              -- 부서진 탑과 그 잔해 · 심연 틀
local F = CFrame.new(0, 0, 0)
local function mirror(cf)                                                                    -- 높이만 뒤집은 자리(거울 틀에 쓴다): F R F
	local x, y, z, a, b, c, d, e, f, g, h, i = cf:GetComponents()
	return CFrame.new(x, TOP - y, z, a, -b, c, -d, e, -f, g, -h, i)
end
local set, order, cut = {}, {}, 0
for _, p in root:QueryDescendants("MeshPart") do
	if p.Transparency > .85 then continue end
	local k = p.Parent
	if not k:IsA("Model") then k = p end
	if not set[k] then set[k] = {} table.insert(order, k) end
	table.insert(set[k], p)
end
local m = group(root.Name)
local kinds = 0
local function copy(q, cf, m, plain)
	local c = q:Clone()
	for _, x in c:GetChildren() do if not x:IsA("SurfaceAppearance") then x:Destroy() end end
	for _, t in c:GetTags() do c:RemoveTag(t) end
	for t in c:GetAttributes() do c:SetAttribute(t, nil) end
	c.CFrame, c.Color = cf, shade(q.Color)
	if plain then bare(c) end
	put(c, m)
end
for _, k in order do
	rest()
	local skip = false
	for _, w in OUT do if k.Name:find(w) then skip = true break end end
	if skip then continue end
	local list = set[k]
	local box, size
	if k:IsA("Model") then box, size = k:GetBoundingBox() else box, size = k.CFrame, k.Size end
	if box.Y < LOW or math.max(size.X, size.Y, size.Z) < 5 or indoor(box, size) then continue end
	if not seen(box, size) then cut += 1 continue end
	kinds += 1
	local mk = (k.Name:find("^V_Fw_") or k.Name:find("^V_Wt_")) and kit:FindFirstChild("V_Ab_" .. k.Name:sub(3))
	if mk then
		local at = mirror(k:GetPivot())
		for _, q in mk:GetChildren() do if q:IsA("MeshPart") then copy(q, at * q.CFrame, m, true) end end
		continue
	end
	local ax = box.LookVector * Vector3.new(1, 0, 1)                                         -- 앞뒤 축으로 돌린다: 간판과 문이 그대로 앞을 본다
	ax = if ax.Magnitude > .1 then ax.Unit else Vector3.zAxis
	local flip = CFrame.new(box.X, TOP - box.Y, box.Z) * CFrame.fromAxisAngle(ax, math.pi) * box.Rotation
	for _, q in list do
		if math.max(q.Size.X, q.Size.Y, q.Size.Z) >= 1.5 then copy(q, flip * box:ToObjectSpace(q.CFrame), m) end
	end
end
return string.format("%%s 틀 %%d · 메시 %%d · 안 보여 뺀 것 %%d", root.Name, kinds, n, cut)
"""

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "AbyssLand.json"), encoding="utf-8"))
    st = Studio()
    try:
        print(st.run(LAND % (A.TOP, A.TOWER[0], A.TOWER[1], json.dumps({k: v["at"] for k, v in d.items() if k != "_skin"}))))
        names = json.loads(st.run('local o = {} for _, c in workspace.Surface:GetChildren() do if c.Name ~= "심연" then table.insert(o, c.Name) end end return game.HttpService:JSONEncode(o)'))
        for r in ["workspace.Schneereich", *('workspace.Surface["%s"]' % n for n in names)]:
            print(st.run(THINGS % (A.TOP, r)), flush=True)
        print(st.run('local t = game.ServerStorage["심연_짓는중"] t.Name = "심연" t.Parent = workspace.Surface return #t:QueryDescendants("MeshPart")'))
    finally:
        st.close()
