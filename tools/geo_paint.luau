-- geo_paint.luau — 칼로도르 틀의 천·벽화 재질(2026-12-24): 로블록스 Fabric·Slate·CorrodedMetal 결이 거칠어 무늬를 덮는다.
-- 천은 Carpet, 큰 건물 넷 안의 칠(검정·초록·파랑·잎)은 Plaster·Marble. 틀과 섬에 놓인 것 둘 다 바꾼다. kalodor_kit.py 가 틀을 지은 뒤 돌린다.
local RGB, M = Color3.fromRGB, Enum.Material
local CLOTH = { Fabric = { RGB(84, 20, 18), M.Carpet }, FabricBlue = { RGB(58, 80, 122), M.Carpet }, FabricGold = { RGB(182, 138, 62), M.Carpet } }
local PAINT = {
	Fabric = CLOTH.Fabric, FabricBlue = { RGB(48, 68, 108), M.Plaster }, FabricGold = { RGB(182, 138, 62), M.Plaster },
	Soot = { RGB(30, 28, 31), M.Plaster }, Verdigris = { RGB(52, 104, 90), M.Marble }, Herb = { RGB(82, 112, 58), M.Plaster },
}
local HALL = { Temple_Ignus = true, Basilica = true, Thermae = true, Palatium = true }
local n = 0
local function paint(m)
	for _, p in m:GetChildren() do
		local s = p:IsA("MeshPart") and (if HALL[m.Name] then PAINT else CLOTH)[p.Name]
		if s then
			p.Color, p.Material = s[1], s[2]
			n += 1
		end
	end
end
for _, m in game.ServerStorage.RomanKit:GetChildren() do paint(m) end
for _, m in workspace:GetDescendants() do
	if m:IsA("Model") and game.ServerStorage.RomanKit:FindFirstChild(m.Name) then paint(m) end
end
return "칠 " .. n
