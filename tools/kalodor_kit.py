# -*- coding: utf-8 -*-
"""kalodor_kit.py — 블렌더 칼로도르 건물·가구를 스튜디오 틀(ServerStorage.RomanKit)로 가른다. (2026-12-23)

  1) blender -b -P models/build_kalodor.py · models/kalodor_furn.py · models/kalodor_street.py → *.fbx · *.json
  2) 스튜디오 3D 가져오기로 KalodorKit.fbx · KalodorFurn.fbx · KalodorStreet.fbx 를 Workspace 에 넣는다(크기 그대로)
  3) python tools/kalodor_kit.py [KalodorKit KalodorFurn KalodorStreet]   → 이름 앞머리로 가르고, 벽·바닥 부품과 안 보이는 상자·등불을 채운다
  python tools/kalodor_kit.py doors  → 섬에 놓인 건물의 문마다 R6 가 지나갈 길(폭 5·높이 6, 밖 12 ~ 안 6)이 막혔는지 잰다
재질 빛깔은 Roman_Kit.luau 의 SKIN 표를 같이 쓴다. 블렌더 (x, y, z) = 로블록스 (-x, z, y)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio_run import Studio  # noqa: E402

MODELS = os.path.join(HERE, "..", "models")
RANGE = {"Temple_Ignus": 40, "Palatium": 46, "Basilica": 32, "Thermae": 32}         # 등불이 닿는 거리(그 밖 22)
BRIGHT = {"Temple_Ignus": .5, "Palatium": .4, "Basilica": .35, "Thermae": .25, "Temple_Small": .5, "Temple_Archive": .9}      # 흰 대리석은 되비쳐 하얗게 날아간다(그 밖 1.3)
LAMP = {   # 가구 틀마다 등불 (밝기, 거리). 없는 것은 1.3, 22. geo_rooms.py 도 이 줄을 읽는다
    "F_Window_Rect": (.32, 12), "F_Window_Rect_B": (.32, 12), "F_Window_Round": (.32, 12), "F_Window_Round_B": (.32, 12), "F_Window_Dia": (.32, 12), "F_Window_Dia_B": (.32, 12), "F_Window_H7": (.32, 13), "F_Window_H8": (.32, 13),
    "Taberna_Row": (.4, 16), "Insula_A": (.8, 20), "Insula_B": (.55, 18), "Watchtower": (.6, 18), "F_Oil_Lamp": (.5, 12),      # 작은 방은 약하게(하얗게 날아감)
    "F_Lantern_Hang": (1.2, 20), "F_Sconce": (.75, 14), "F_Still": (.9, 14), "F_Chart_Table": (.7, 12), "O_Greenhouse": (1.0, 30),
    "Z_Lantern_Post": (1.1, 30), "Z_Lantern_Hang": (1.1, 28), "Z_Lantern_Floor": (.9, 20), "Z_Hearth": (1.4, 30), "Z_Niche": (.8, 20),
}
BRIGHT.update({k: v[0] for k, v in LAMP.items()})
RANGE.update({k: v[1] for k, v in LAMP.items()})
UNDER_SKIN = """
do   -- 지하 틀(models/kalodor_under.py COLORS)에만 쓰는 빛깔
	local M = Enum.Material
	SKIN.OldIron, SKIN.Steel, SKIN.Rust, SKIN.Brass = { RGB(122, 108, 98), M.CorrodedMetal }, { RGB(119, 116, 122), M.Metal }, { RGB(110, 68, 48), M.CorrodedMetal }, { RGB(154, 120, 64), M.Metal }
	SKIN.Slate, SKIN.SlateLight, SKIN.Scale = { RGB(98, 93, 91), M.Slate }, { RGB(125, 118, 114), M.Slate }, { RGB(163, 154, 130), M.Limestone }
	SKIN.Wax, SKIN.ValveRed = { RGB(203, 189, 159), M.SmoothPlastic }, { RGB(126, 50, 38), M.Metal }
	SKIN.Flame, SKIN.FlameCore, SKIN.Coal = { RGB(168, 58, 12), M.Neon }, { RGB(206, 104, 34), M.Neon }, { RGB(130, 36, 8), M.Neon }
	NOCOLLIDE.Flame, NOCOLLIDE.FlameCore, NOCOLLIDE.Coal = true, true, true
	-- 사막 틀(models/canyon_kit.py)
	SKIN.Stone, SKIN.StoneDark, SKIN.StonePale, SKIN.Shade = { RGB(206, 150, 102), M.Sandstone }, { RGB(150, 92, 64), M.Sandstone }, { RGB(224, 186, 138), M.Limestone }, { RGB(44, 32, 28), M.SmoothPlastic }
	SKIN.ClothRed, SKIN.ClothTeal, SKIN.ClothCream, SKIN.ClothGold = { RGB(158, 62, 46), M.Fabric }, { RGB(58, 118, 120), M.Fabric }, { RGB(226, 210, 178), M.Fabric }, { RGB(206, 158, 74), M.Fabric }
	SKIN.Clay, SKIN.ClayDark, SKIN.Rope = { RGB(178, 106, 70), M.Slate }, { RGB(124, 70, 48), M.Slate }, { RGB(156, 132, 88), M.Fabric }
	SKIN.Timber, SKIN.TimberDark = { RGB(122, 90, 62), M.Wood }, { RGB(84, 64, 46), M.Wood }
	-- 늪 지하 틀(models/mire_kit.py 의 PALETTE)
	SKIN.MireWood, SKIN.MireDark, SKIN.MirePale, SKIN.MireRoof, SKIN.MireRoofDark = { RGB(104, 92, 78), M.Wood }, { RGB(74, 64, 56), M.Wood }, { RGB(142, 132, 112), M.Wood }, { RGB(70, 82, 80), M.Slate }, { RGB(54, 62, 62), M.Slate }
	SKIN.Moss, SKIN.Pane, SKIN.Linen, SKIN.LinenDark, SKIN.ClothGreen = { RGB(86, 98, 68), M.Grass }, { RGB(232, 178, 104), M.Neon }, { RGB(178, 170, 150), M.SmoothPlastic }, { RGB(138, 130, 114), M.SmoothPlastic }, { RGB(78, 104, 84), M.SmoothPlastic }
	SKIN.ClothRust, SKIN.Bark, SKIN.BarkDark, SKIN.BarkPale, SKIN.Cap = { RGB(122, 74, 56), M.SmoothPlastic }, { RGB(94, 78, 62), M.Wood }, { RGB(70, 58, 48), M.Wood }, { RGB(122, 104, 82), M.Wood }, { RGB(92, 150, 140), M.SmoothPlastic }
	SKIN.CapPale, SKIN.Gill, SKIN.StarRock, SKIN.StarPale, SKIN.StarDeep, SKIN.Soot, SKIN.MireStone = { RGB(168, 200, 180), M.SmoothPlastic }, { RGB(142, 226, 196), M.Neon }, { RGB(214, 180, 104), M.Neon }, { RGB(255, 236, 176), M.Neon }, { RGB(150, 112, 60), M.Neon }, { RGB(34, 31, 40), M.SmoothPlastic }, { RGB(90, 84, 96), M.Slate }
	SKIN.MireStoneDark, SKIN.Paper, SKIN.MireRope, SKIN.RustIron, SKIN.MireIron, SKIN.Candle = { RGB(67, 62, 74), M.Slate }, { RGB(190, 178, 148), M.SmoothPlastic }, { RGB(138, 122, 92), M.Fabric }, { RGB(76, 60, 52), M.Metal }, { RGB(92, 90, 96), M.Metal }, { RGB(203, 189, 159), M.SmoothPlastic }
	NOCOLLIDE.Pane, NOCOLLIDE.Gill, NOCOLLIDE.StarRock, NOCOLLIDE.StarPale, NOCOLLIDE.StarDeep = true, true, true, true, true
end
"""
BODY = """
local HS = game:GetService("HttpService")
local D = HS:JSONDecode([==[%s]==])
local kit = game.ServerStorage.RomanKit
local imp = assert(workspace:FindFirstChild(D.import), "가져온 모델이 없다 " .. D.import)
local marker = assert(imp:FindFirstChild("RomanOrigin_Marker", true), "원점 표지가 없다")
local k = 0.8 / marker.Size.X
local o = marker.Position
local groups = {}
for _, p in imp:GetDescendants() do
	if p:IsA("BasePart") and p ~= marker then
		local pre, key = p.Name:match("^([^_]+)_([%%a]+%%d*)")
		key = SKIN[key] and key or key:match("%%a+")        -- 재질 이름에 숫자가 든 것(Rug1)
		local name = assert(D.prefix[pre], "모르는 앞머리 " .. p.Name)
		groups[name] = groups[name] or {}
		table.insert(groups[name], { p, key })
	end
end
local function spot(m, v, name)
	local p = Instance.new("Part")
	p.Name, p.Size, p.Transparency, p.Anchored = name, Vector3.one * 0.4, 1, true
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
	p.Position = Vector3.new(-v[1], v[3], v[2])
	p.Parent = m
	return p
end
local n = 0
for name, list in groups do
	local d = D.data[name]
	local old = kit:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	m.Name = name
	for _, e in list do
		local p, s = e[1], assert(SKIN[e[2]], "모르는 재질 " .. e[1].Name)
		p.Size *= k
		p.CFrame = CFrame.new((p.Position - o) * k) * p.CFrame.Rotation
		p.Color, p.Material, p.Anchored = s[1], s[2], true
		p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
		p.DoubleSided = true
		p.CollisionFidelity = Enum.CollisionFidelity.Box
		p.CastShadow = not NOCOLLIDE[e[2]]
		if e[2] == "HotWater" then p.Transparency = 0.25 end
		if e[2] == "Vein" then p:AddTag("VeinPulse") end                                    -- 두근거리는 뿌리 빛(src/client/VeinView.luau)
		if e[2] == "Gls" then p.Transparency = 0.62 p.CastShadow = false end
		if e[2] == "GlassGreen" and name == "O_Greenhouse" then p.Transparency = 0.5 end
		p.Name = e[2]
		p.Parent = m
	end
	for _, b in d.parts do
		local p = Instance.new(if b[1] == "TRUSS" then "TrussPart" else "Part")
		p.Anchored = true
		p.Size = Vector3.new(b[5], b[7], b[6])
		p.CFrame = CFrame.new(-b[2], b[4], b[3]) * CFrame.Angles(0, math.rad(b[8]), 0)
		p.TopSurface, p.BottomSurface = 0, 0
		local s = SKIN[if b[1] == "TRUSS" then "Wood" else b[1]]
		if s then
			p.Name, p.Color, p.Material = b[1], s[1], s[2]
		else
			p.Name, p.Transparency, p.CastShadow, p.CanTouch = "막이", 1, false, false
		end
		p.Parent = m
	end
	for _, v in d.LampPt do
		local l = Instance.new("PointLight")
		l.Color, l.Brightness, l.Range, l.Shadows = RGB(255, 184, 110), D.bright[name] or 1.3, D.range[name] or 22, false
		l.Parent = spot(m, v, "등불")
	end
	for _, v in d.Vent do steam(spot(m, v, "김")) end
	m.WorldPivot = CFrame.new()
	m.Parent = kit
	n += 1
end
imp:Destroy()
return n .. "종 k=" .. k
"""
POSES = """
local D = game:GetService("HttpService"):JSONDecode([==[%s]==])
local kit, n = game.ServerStorage.RomanKit, 0
for name, parts in D do
	local old = kit:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	m.Name = name
	for part, cf in parts do
		local q = kit[part]:Clone()
		q:PivotTo(CFrame.new(table.unpack(cf)))
		q.Parent = m
	end
	local bed = kit:FindFirstChild(name .. "_Bed")
	if bed then bed:Clone().Parent = m end
	m.WorldPivot = CFrame.new()
	m.Parent = kit
	n += 1
end
return "자세 " .. n
"""
DOORS = """
local D = game:GetService("HttpService"):JSONDecode([==[%s]==])
local out, seen = {}, 0
local face = { ["-y"] = Vector3.new(0, 0, -1), ["+y"] = Vector3.new(0, 0, 1) }
for _, m in workspace:GetDescendants() do
	local ds = m:IsA("Model") and m:FindFirstAncestor("지열지대") and D[m.Name]
	if ds then
		for _, d in ds do
			seen += 1
			local f = face[d[6]]
			local cf = m:GetPivot() * CFrame.new(-d[1], d[3] + 3.7, d[2])
			local mid = cf * CFrame.new(f * 3)
			local op = OverlapParams.new()
			op.RespectCanCollide = true
			local names = {}
			for _, p in workspace:GetPartBoundsInBox(mid, Vector3.new(5, 5.4, 18), op) do
				if p.CanCollide and p.Transparency < 2 then names[p.Parent.Name .. "." .. p.Name] = true end
			end
			local t = {}
			for k in names do t[#t + 1] = k end
			if #t > 0 then out[#out + 1] = m.Name .. " @" .. tostring(mid.Position) .. " ← " .. table.concat(t, ", ") end
		end
	end
end
return "문 " .. seen .. "곳, 막힌 곳 " .. #out .. "\\n" .. table.concat(out, "\\n")
"""


OWN = ("PeakKit", "LiftKit", "MineKit", "MineKit2", "MineKit3", "SancKit", "SancTower", "GreenKit", "WoodKit", "TreeKit", "SancWhole", "AbyssLand", "FarLand", "WorldKit", "FallenKit", "PitKit", "RoomKit", "FallenFlip", "WorldFlip", "FrostKit")      # 앞머리 V01… · 빛깔을 스스로 적은 새 틀 파일


def main():
    data = json.load(open(os.path.join(MODELS, "KalodorKit.json"), encoding="utf-8"))
    hit = data.pop("_hit")
    st = Studio()
    try:
        if "doors" in sys.argv:
            print(st.run(DOORS.replace("\\\\n", "\\n") % json.dumps({k: v["doors"] for k, v in data.items()}, ensure_ascii=False)))
            return
        sys.path.insert(0, MODELS)
        src = open(os.path.join(HERE, "Roman_Kit.luau"), encoding="utf-8").read()
        head = src[:src.index("local function skin(")]
        pre = dict(re.findall(r'\("(\w+)", "(K\w+)", \w+\)', open(os.path.join(MODELS, "build_kalodor.py"), encoding="utf-8").read()))
        furn = {}
        canyon = next((a for a in ("CanyonKit", "MireKit", "MireTop", *OWN) if a in sys.argv), None)                                                        # 사막 틀은 따로(앞머리 D01… 이 KalodorDetail 과 겹친다)
        for f in (canyon,) if canyon else ("KalodorFurn", "KalodorStreet", "KalodorDetail", "KalodorUnder", "KalodorGiants", "KalodorObjects"):                                         # 가구 F00… · 길 구조물 S00…(부딪힘은 geo_props.HIT)
            rows = json.load(open(os.path.join(MODELS, f + ".json"), encoding="utf-8"))
            poses = rows.pop("_poses", {})
            own = rows.pop("_skin", 0) if f in ("MireTop", *OWN) else rows.pop("_skin", 0) and 0          # 틀 파일이 스스로 적은 빛깔
            pre.update({n: "%s%02d" % ("V" if canyon in OWN else "D", i + 1) if canyon else "%s%02d" % (f[7], i) for i, n in enumerate(rows)})
            furn.update(rows)
        for n in furn:
            w = hit.get(n)
            furn[n]["parts"] = [["", 0, w[3], w[2] / 2, w[0], w[1], w[2], 0]] if w else []
        for imp in [a for a in sys.argv[1:] if a.startswith(("Kalodor", "CanyonKit", "MireKit", "MireTop", *OWN))] or ["KalodorKit", "KalodorFurn", "KalodorDetail", "KalodorGiants", *sorted(f[:-4] for f in os.listdir(MODELS) if re.fullmatch(r"Kalodor(Street|Objects|Under)(_\d)?\.fbx", f))]:
            d = {"import": imp, "prefix": {v: k for k, v in pre.items()}, "range": RANGE, "bright": BRIGHT, "data": data if imp.startswith(("KalodorKit", "KalodorHalls")) else furn}
            print(imp, st.run(head + UNDER_SKIN + "".join("SKIN.%s = { RGB(%d, %d, %d), Enum.Material.%s }\n" % (k, *c, m) for k, (c, m) in (own or {}).items()) + BODY % json.dumps(d, ensure_ascii=False)))
            if imp == "KalodorGiants":                                                      # 부위 → 자세별 거인(부딪힘은 geo_giants.py)
                print(st.run(POSES % json.dumps({"K_Giant" + k: v["parts"] for k, v in poses.items()})))
        print(st.run(open(os.path.join(HERE, "geo_paint.luau"), encoding="utf-8").read()))      # 천·벽화 재질(새 틀은 거친 기본 재질로 지어진다)
    finally:
        st.close()


if __name__ == "__main__":
    main()
