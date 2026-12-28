# -*- coding: utf-8 -*-
"""abyss_flip.py — 심연 전경(2026-12-28 2판): 뒤집힌 대륙을 매단다 → Surface.심연. 어느 쪽에서 봐도 온전하다(1판은 창 세 곳에서 보이는 조각만 있어 "세계가 아예 깨져" 보였다).
사용자: "건물들 내부 구현 안 하고 들어가지도 못하게 해서 최대한 최적화" · "아래로 파인 지형들 고려해서" · "심연쪽 탑은 완성된 멀쩡한 탑으로". x · z 는 그대로, 높이만 y → TOP - y.
  땅 · 집 부품 · 나무 = 구운 메시 타일(abyss_bake.py → models/abyss_kit.py)   큰 구조물 = 틀을 통째로 반 바퀴 돌려 매단 것, 집이면 속을 채운다   탑 = models/sanc_whole_kit.py

대륙을 고친 뒤 다시 하는 순서(3분쯤):
  python tools/continent_scan.py all · python tools/abyss_scan.py · python tools/abyss_bake.py · blender -b -P models/abyss_kit.py
  python tools/import_fbx.py models/AbyssLand_1.fbx … _6.fbx · python tools/kalodor_kit.py AbyssLand · python tools/abyss_flip.py
어둠 상자 · 둘레 바다 · 고리 신전은 mire_abyss.py(늪지대3/심연). 땅 위에 있을 때는 RegionAtmosphere 가 통째로 꺼 둔다."""
import json
import os
import sys

import mire_abyss as A
from abyss_scan import HEAD
from studio_run import Studio

CODE = HEAD + """
local TOP, TOWER = %f, Vector3.new(%f, 13, %f)
local AT = game:GetService("HttpService"):JSONDecode([==[%s]==])
local kit = game.ServerStorage.RomanKit
local old = workspace.Surface:FindFirstChild("심연") if old then old:Destroy() end
local top = Instance.new("Folder") top.Name = "심연"
local n = 0
local function group(name) local m = Instance.new("Model") m.Name, m.ModelStreamingMode, m.Parent = name, Enum.ModelStreamingMode.Persistent, top return m end
local function put(p, m)
	n += 1
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow, p.Locked = true, false, false, false, false, true
	p.Parent = m
end
local V = Color3.fromRGB(58, 44, 92)
local function dark(c, k)
	local g = (c.R + c.G + c.B) / 3
	return Color3.new(g, g, g):Lerp(c, .8):Lerp(Color3.new(), 1 - .74 * k):Lerp(V, .3)
end
-- 1. 땅
local m = group("땅")
for name, at in AT do
	for _, p in kit[name]:GetChildren() do
		if p:IsA("MeshPart") then
			local q = p:Clone()
			q.CFrame = CFrame.new(at[1], TOP, at[2]) * p.CFrame
			q.DoubleSided = false
			q.RenderFidelity = Enum.RenderFidelity.Precise                                  -- 멀리서 뭉개면 층진 벼랑이 찢어져 보인다
			put(q, m)
		end
	end
end
local land = n
-- 2. 큰 구조물: 틀째로 뒤집는다(조각마다 돌리면 어긋난다)
local OUT = { "^V_Tw_", "^Chunk_Tower", "^Ring_", "^Swirl", "^V_Vine", "^V_Tuft", "^V_Ceil", "^V_Pulse", "^V_Rail", "^V_Stage", "^V_Cage", "^V_Aby", "^V_Whole", "^U_", "^D_", "^K_", "^V_Tub", "^Y_Den", "^Y_House", "^Y_Scale", "^Y_Vault", "^V_Globe", "^O_Hearth", "^V_Win", "^V_Frame" }
local HOUSE = { "^Basilica", "^Building_", "^Casino_Under", "^Figuren", "^Granary", "^Insula", "^Observatory$", "^Palace_Main", "^Palatium", "^Shop_Row", "^Shrine_Tower", "^Sn3_[BCEGHIPST][lonam]", "^Taberna", "^Temple_", "^Thermae", "^O_Ruin_Temple", "^O_Greenhouse", "^Watchtower", "^V_Tower", "^Edge_Tower", "^Tower_Bell" }
local function any(list, s) for _, w in list do if s:find(w) then return true end end end
m = group("구조물")
local done, homes = {}, 0
for _, root in roots do for _, p in root:QueryDescendants("MeshPart") do
	local k, s = p.Parent, p.Size
	local a = math.max(s.X, s.Y, s.Z)
	if k:IsA("Model") and not done[k] and p.Transparency < .5 and a >= 20 and s.X + s.Y + s.Z - a - math.min(s.X, s.Y, s.Z) >= 14 and p.Position.Y > -230 and not tree(k.Name) and not any(OUT, k.Name) and not any(HOUSE, k.Name) or (k:IsA("Model") and not done[k] and any(HOUSE, k.Name)) then
		done[k] = true
		if seen(p) or any(HOUSE, k.Name) then
			local box, size = k:GetBoundingBox()
			local ax = box.RightVector * Vector3.new(1, 0, 1)
			ax = if ax.Magnitude > .1 then ax.Unit else Vector3.xAxis
			local flip = CFrame.new(box.X, TOP - box.Y, box.Z) * CFrame.fromAxisAngle(ax, math.pi) * box.Rotation
			for _, q in k:GetDescendants() do
				if q:IsA("MeshPart") and q.Transparency < .9 and math.max(q.Size.X, q.Size.Y, q.Size.Z) >= 8 and (not any(HOUSE, k.Name) or seen(q)) then
					local c = q:Clone()
					c:ClearAllChildren()
					for _, t in c:GetTags() do c:RemoveTag(t) end
					for t in c:GetAttributes() do c:SetAttribute(t, nil) end
					c.CFrame = flip * box:ToObjectSpace(q.CFrame)
					c.Color = if q.Material == Enum.Material.Neon then Color3.fromRGB(150, 84, 226) else dark(q.Color, .75)
					put(c, m)
				end
			end
			if any(HOUSE, k.Name) then                                                           -- 속을 채운 덩이: 문으로 들여다보여도 어둡고, 들어갈 수 없다
				local c = Instance.new("Part")
				c.Name, c.Size, c.Color, c.Material = "속", Vector3.new(size.X * .6, size.Y * .55, size.Z * .6), Color3.fromRGB(20, 15, 34), Enum.Material.SmoothPlastic
				c.CFrame = flip * CFrame.new(0, -size.Y * .2, 0)
				put(c, m)
				homes += 1
			end
		end
	end
	rest()
end end
local build = n - land
-- 3. 완성된 탑
m = group("탑")
for _, k in kit:GetChildren() do
	if k.Name:find("^V_Whole") then
		for _, p in k:GetChildren() do
			if p:IsA("MeshPart") then
				local q = p:Clone()
				q.CFrame = CFrame.new(TOWER.X, TOP - TOWER.Y, TOWER.Z) * CFrame.Angles(math.pi, 0, 0) * p.CFrame
				q.Color = if p.Name:find("Blue") then Color3.fromRGB(176, 130, 255) else dark(p.Color, 1.12)
				if p.Name:find("Blue") then q.Material = Enum.Material.Neon end
				q.RenderFidelity = Enum.RenderFidelity.Precise
				put(q, m)
			end
		end
	end
end
top.Parent = workspace.Surface
return string.format("땅 메시 %%d · 구조물 %%d(집 %%d) · 탑 %%d", land, build, homes, n - land - build)
"""

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "AbyssLand.json"), encoding="utf-8"))
    st = Studio()
    try:
        print(st.run(CODE % (A.TOP, A.TOWER[0], A.TOWER[1], json.dumps({k: v["at"] for k, v in d.items() if k != "_skin"}))))
    finally:
        st.close()
