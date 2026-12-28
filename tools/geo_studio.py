# -*- coding: utf-8 -*-
"""
geo_studio.py — 지열지대를 켜져 있는 Studio 에 바로 짓는다(2026-12-23). geo_build.py 가 만든 tools/geo_out/*.json 을 읽는다.

  python tools/geo_studio.py keep               옛 섬(World.G_화산 · Roman_칼로도르)을 ServerStorage.화산_옛것_20261223 으로 옮긴다(한 번만, 지우지 않음)
  python tools/geo_studio.py push [구역 …]       구역(안 적으면 전부)을 Surface.지열지대.<구역> 에 새로 짓는다. 자기 폴더만 비운다
  python tools/geo_studio.py shots <폴더> [번호,…]   geo_out/views.json 의 자리에서 Studio 사진
  python tools/geo_studio.py play <폴더> [번호,…]    플레이로 들어가 몸을 그 자리에 세우고(안개·빛 그대로) 찍고 나온다

부품 한 줄 = [구역/무리, 이름, 모양, 재질, rgb, 크기, cf12, 비침, 부딪힘, 딸린 것{light,fire,steam,tags,attr,prompt[글, 이름]}]
틀 한 줄(kits.json) = [구역, 틀 이름, x, y, z, 돌림, 배율]   (ServerStorage.RomanKit 복제)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import continent  # noqa: E402
from studio_run import Studio, quote  # noqa: E402

OUT = os.environ.get("GEO_DATA") or os.path.join(HERE, "geo_out")
STEP = 2500
WOODY = ("광산2", "탑의성역3", "평원2", "숲3", "설원4", "이음땅", "설원동굴")

HEAD = """local HS, SS = game:GetService("HttpService"), game:GetService("ServerStorage")
local top = workspace.Surface:FindFirstChild("@TOP@") or Instance.new("Folder")
top.Name = "@TOP@" top.Parent = workspace.Surface
local function zone(n) local f = top:FindFirstChild(n) or Instance.new("Folder") f.Name = n f.Parent = top return f end
local function group(z, n) local f = zone(z) for w in n:gmatch("[^/]+") do local m = f:FindFirstChild(w) or Instance.new("Model") m.Name = w m.Parent = f f = m end return f end
""".replace("@TOP@", os.environ.get("GEO_TOP", "지열지대"))                        # 사막은 GEO_TOP=사막협곡 GEO_DATA=tools/canyon_out

DIM = float(os.environ.get("GEO_DIM", .4 if os.environ.get("GEO_TOP") == "사막협곡" else 1))   # 불빛 세기 배율(2026-12-26 사용자 "사막 조명이 많이 세")
HEAD += "local DIM = %s\n" % DIM
DX, DZ = continent.of(os.environ.get("GEO_TOP", "지열지대"))                                    # 표는 옛(섬) 좌표, 스튜디오는 대륙 좌표(2026-12-28)
DY = continent.up(os.environ.get("GEO_TOP", "지열지대"))
HEAD += "local OFF = Vector3.new(%d, %d, %d)\n" % (DX, DY, DZ)
PARTS = HEAD + """local V, C = Vector3.new, Color3.fromRGB
local data, cache = HS:JSONDecode(%s), {}
for _, r in data do
	local g = cache[r[1]]
	if not g then
		local z, n = r[1]:match("^(.-)/(.+)$")
		g = group(z, n)
		cache[r[1]] = g
	end
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.Size, p.CFrame = r[2], true, V(r[6][1], r[6][2], r[6][3]), CFrame.new(table.unpack(r[7])) + OFF
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Shape, p.Material, p.Color = Enum.PartType[r[3]], Enum.Material[r[4]], C(r[5][1], r[5][2], r[5][3])
	if DIM < 1 and r[4] == "Neon" then p.Color = p.Color:Lerp(C(70, 34, 14), 0.45) end
	p.Transparency, p.CanCollide, p.CanTouch, p.CanQuery = r[8], r[9], false, r[9]
	p.CastShadow = r[4] ~= "Neon" and math.max(r[6][1], r[6][2], r[6][3]) > 1.5 and r[8] < 0.9 and not (type(r[10]) == "table" and r[10].flat)
	local e = r[10]
	if type(e) == "table" then
		if e.light then
			local l = Instance.new("PointLight")
			l.Color, l.Range, l.Brightness = C(e.light[1], e.light[2], e.light[3]), math.min(60, e.light[4]) * (0.5 + DIM / 2), e.light[5] * DIM
			l.Parent = p
		end
		if e.fire then
			local f = Instance.new("Fire")
			f.Size, f.Heat, f.Color, f.SecondaryColor = e.fire[1], e.fire[2], C(255, 150, 64), C(150, 60, 30)
			f.Parent = p
		end
		if e.steam then
			local s = Instance.new("Smoke")
			s.Size, s.RiseVelocity, s.Opacity, s.Color = 3 * e.steam, 5, if r[2] == "온천김" then 0.06 else 0.12, C(222, 214, 206) -- 못 김이 짙으면 맞닿은 물끼리 경계가 보인다
			s.Parent = p
		end
		if e.prompt then
			local q = Instance.new("ProximityPrompt")
			q.ActionText, q.ObjectText, q.MaxActivationDistance, q.HoldDuration, q.RequiresLineOfSight = e.prompt[1], e.prompt[2], 10, 0.3, false
			q.Parent = p
		end
		if e.text then                                                    -- 돌에 새긴 글(앞 = -z)
			local s = Instance.new("SurfaceGui")
			s.Face, s.SizingMode, s.PixelsPerStud, s.LightInfluence = Enum.NormalId.Front, Enum.SurfaceGuiSizingMode.PixelsPerStud, 40, 1
			local w = Instance.new("TextLabel")
			w.Size, w.BackgroundTransparency, w.Text, w.TextWrapped, w.TextScaled = UDim2.fromScale(1, 1), 1, e.text, true, true
			w.FontFace, w.TextColor3 = Font.fromEnum(Enum.Font.SourceSansBold), C(62, 62, 58)
			w.Parent = s
			s.Parent = p
		end
		for _, tag in e.tags or {} do
			p:AddTag(tag)
			if tag == "Lava" then p.CanTouch = true end
		end
		for k, v in e.attr or {} do p:SetAttribute(k, v) end
	end
	p.Parent = g
end
return #data"""

KITS = HEAD + """local n = 0
for _, k in HS:JSONDecode(%s) do
	local m = (SS.RomanKit:FindFirstChild(k[2]) or SS.RuinsKit:FindFirstChild(k[2]) or SS.JeolhwaKit:FindFirstChild(k[2]) or SS.JeolhwaProps:FindFirstChild(k[2]) or SS.SnowKit3:FindFirstChild(k[2]) or SS.ForestKit[k[2]]):Clone()        -- 나무는 온 섬이 ForestKit 하나로
	if k[7] ~= 1 then m:ScaleTo(k[7]) end
	if DIM < 1 then
		for _, d in m:GetDescendants() do
			if d:IsA("Light") then d.Brightness *= DIM d.Range *= 0.5 + DIM / 2
			elseif d:IsA("BasePart") and d.Material == Enum.Material.Neon then d.Color = d.Color:Lerp(Color3.fromRGB(70, 34, 14), 0.45) end
		end
	end
	m:PivotTo((if k[8] then CFrame.new(table.unpack(k[8])) else CFrame.new(k[3], k[4], k[5]) * CFrame.Angles(0, math.rad(k[6]), 0)) + OFF)        -- k[8] = 기울여 놓는 틀의 자리 열둘, k[9] = 넣을 무리(mire_deep.mesh)
	local o = m:FindFirstChild("Origin")
	if o then o:Destroy() end
	m.Parent = group(k[1], k[9] or ({ U_Lift_Cab = "사슬 승강기/Sn3_MastLift" })[k[2]] or "건물")          -- 승강기 칸은 바닥과 함께 움직인다
	n += 1
end
return n"""

SPOTS = HEAD + """for _, s in HS:JSONDecode(%s) do
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.Size = s.name, true, Vector3.new(2, 2, 2)
	p.CFrame = CFrame.new(s.at[1], s.at[2], s.at[3]) * CFrame.Angles(0, math.rad(s.yaw), 0) + OFF
	p.Transparency, p.CanCollide, p.CanTouch, p.CanQuery = 1, false, false, false
	p:AddTag(s.tag)
	for k, v in s.attributes do p:SetAttribute(k, v) end
	p.Parent = group(s.zone, "자리")
end"""

MODELS = HEAD + """for _, m in HS:JSONDecode(%s) do
	local g = group(m[1], m[2])
	if m[4].Persistent then g.ModelStreamingMode = Enum.ModelStreamingMode.Persistent end        -- 멀리서 보는 풍경은 흘려 받지 않고 늘 둔다. push 뒤에는 far_land.py 표시
	for k, v in m[4] do
		if k == "ChainPath" then
			local p = HS:JSONDecode(v)
			p.x += OFF.X p.pin[1] += OFF.Y p.pin[2] += OFF.Z p.axis[1] += OFF.Y p.axis[2] += OFF.Z p.top[1] += OFF.Y p.top[2] += OFF.Z
			for _, s in p.segs do s[2] += OFF.Y s[3] += OFF.Z if s[1] == "l" then s[4] += OFF.Y s[5] += OFF.Z end end
			v = HS:JSONEncode(p)
		elseif k == "CableTop" then
			v += OFF.Y
		end
		g:SetAttribute(k, if type(v) == "table" then Vector3.new(v[1], v[2], v[3]) + (if k:match("^P%%d$") then OFF else Vector3.zero) else v)
	end
	for _, t in m[3] do g:AddTag(t) end
end"""

# 드나드는 문(2026-12-23 사용자 "건물 입장은 문이랑 상호작용 해서 들어간 후 1인칭"): 안 보이는 막이. 나머지는 src/client/BuildingDoors.luau
DOORS = HEAD + """zone("문"):ClearAllChildren()
for _, d in HS:JSONDecode(%s) do
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.Transparency, p.CastShadow, p.CanTouch = "Door", true, 1, false, false
	p.Size = Vector3.new(d[6], d[7], math.max(0.8, d[8]))
	p.CFrame = CFrame.new(d[2], d[3] + d[7] / 2, d[4]) * CFrame.Angles(0, math.rad(d[5]), 0) + OFF
	local r = d[9]
	p:SetAttribute("Label", d[1])
	p:SetAttribute("RoomCF", CFrame.new(r[1], r[2], r[3]) * CFrame.Angles(0, math.rad(r[7]), 0) + OFF)
	p:SetAttribute("RoomSize", Vector3.new(r[4], r[5], r[6]))
	p:AddTag("BuildingDoor")
	p.Parent = zone("문")
end
return #zone("문"):GetChildren()"""

MINE_WOOD = """
local MS = game:GetService("MaterialService")
for a, b in { HP_Bark = "광산나무", HP_Planks = "광산널" } do
	if not MS:FindFirstChild(b) then
		local v = MS[a]:Clone()
		v.Name, v.ColorMap, v.Parent = b, "", MS
	end
end
local function wood(root)
	for _, p in root:GetDescendants() do
		if p:IsA("BasePart") then
			if p.Material == Enum.Material.Wood then p.MaterialVariant = "광산나무" elseif p.Material == Enum.Material.WoodPlanks then p.MaterialVariant = "광산널" end
		end
	end
end
"""

KEEP = """local SS = game:GetService("ServerStorage")
local box = SS:FindFirstChild("화산_옛것_20261223") or Instance.new("Folder")
box.Name = "화산_옛것_20261223" box.Parent = SS
for _, m in { workspace.Surface.World:FindFirstChild("G_화산"), workspace.Surface:FindFirstChild("Roman_칼로도르") } do
	print("옮김", m:GetFullName(), #m:GetDescendants())
	m.Parent = box
end
print("보관", #box:GetDescendants())"""


def load(name):
    p = os.path.join(OUT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def js(v):
    return quote(json.dumps(v, ensure_ascii=False, separators=(",", ":")))


def main():
    cmd, rest = sys.argv[1], sys.argv[2:]
    st = Studio()
    try:
        if cmd == "keep":
            print(st.run(KEEP))
        elif cmd == "push":
            rows, kits, spots = load("parts.json"), load("kits.json"), load("spots.json")
            zones = rest or sorted({r[0].split("/")[0] for r in rows} | {k[0] for k in kits})
            rows = [r for r in rows if r[0].split("/")[0] in zones]
            st.run(HEAD + "for _, n in HS:JSONDecode(%s) do zone(n):ClearAllChildren() end" % js(zones))
            for i in range(0, len(rows), STEP):
                st.run(PARTS % js(rows[i:i + STEP]))
            n = st.run(KITS % js([k for k in kits if k[0] in zones])).strip()
            st.run(SPOTS % js([s for s in spots if s["zone"] in zones]))
            st.run(MODELS % js([m for m in load("models.json") if m[0] in zones]))
            if os.environ.get("GEO_TOP") in WOODY:                                              # 기본 나무 무늬는 어두운 데서 핏빛이 된다: 무늬 없이 결만 있는 갈래(mine_wood)
                st.run(HEAD + MINE_WOOD + "for _, n in HS:JSONDecode(%s) do wood(zone(n)) end" % js(zones))
            if load("carve.json"):                                                           # 땅 밑 지형(사막 협곡): 그 자리 바닷물·모래 지형을 파낸다
                st.run(HEAD + "for _, b in HS:JSONDecode(%s) do workspace.Terrain:FillBlock(CFrame.new((b[1] + b[2]) / 2 + OFF.X, -18, (b[3] + b[4]) / 2 + OFF.Z), Vector3.new(b[2] - b[1], 44, b[4] - b[3]), Enum.Material.Air) end" % js(load("carve.json")))
            doors = st.run(DOORS % js(load("doors.json"))).strip()
            print("문", doors, "지음", zones, "부품", len(rows), "틀", n)
            print(st.run(HEAD + "local o = {} for _, z in top:GetChildren() do local n = 0 for _, d in z:GetDescendants() do n += d:IsA('BasePart') and 1 or 0 end table.insert(o, z.Name .. ' ' .. n) end return table.concat(o, ' · ')"))
        elif cmd == "kits":                                                                    # 이름이 앞머리로 시작하는 틀만 더 놓는다(지우지 않는다 — 빠진 것을 채울 때)
            kits = [k for k in load("kits.json") if k[1].startswith(tuple(rest))]
            print(OUT, "틀", *(st.run(KITS % js(kits[i:i + STEP])).strip() for i in range(0, len(kits), STEP)))
            if os.environ.get("GEO_TOP") in WOODY:
                st.run(HEAD + MINE_WOOD + "wood(top)")
        elif cmd in ("shots", "play"):
            import base64
            import math
            import time
            live = cmd == "play"
            if live:
                st.tool("start_stop_play", is_start=True)
                time.sleep(14)
            want = {int(v) for v in rest[1].split(",")} if len(rest) > 1 else None
            os.makedirs(rest[0], exist_ok=True)
            for i, (name, x, z, y, tx, tz, ty, who) in enumerate(load("views.json"), 1):
                if want and i not in want:
                    continue
                x, z, tx, tz, y, ty = x + DX, z + DZ, tx + DX, tz + DZ, y + DY, ty + DY
                d = math.hypot(tx - x, tz - z)
                back, up = (12.5, 7) if who else (0, 4.5)
                cam = [x - (tx - x) / d * back, y + up, z - (tz - z) / d * back]
                if live:
                    st.run("local p = game.Players:GetPlayers()[1] local c = p.Character or p.CharacterAdded:Wait() c:PivotTo(CFrame.lookAt(Vector3.new(%f, %f, %f), Vector3.new(%f, %f, %f)))" % (x, y + 4, z, tx, y + 4, tz), "Server")
                    st.run("for _, g in game.Players.LocalPlayer.PlayerGui:GetChildren() do if g:IsA('ScreenGui') then g.Enabled = false end end", "Client")
                    time.sleep(5 if live is True else 1.5)                      # 첫 장은 지역 분위기가 바뀌는 시간을 더 준다
                    live = 1.0
                for c in st.tool("screen_capture", capture_id="ScreenCapture_1", datamodel_type="Client" if live else "Edit", camera_position=cam, look_at_position=[tx, ty, tz]):
                    if c["type"] == "image":
                        open(os.path.join(rest[0], "%02d_%s.png" % (i, name)), "wb").write(base64.b64decode(c["data"]))
                print(i, name)
            if live:
                st.tool("start_stop_play", is_start=False)
    finally:
        st.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
