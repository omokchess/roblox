--!nocheck
--[[
	geo_pack.luau — 지열지대 부품 표(tools/geo_out/parts.json·spots.json)를 rbxm 하나로 묶는다. (2026-12-20) Lune 전용.
	돌리기: python tools/geo_build.py && lune run tools/geo_pack.luau → tools/geo_out/Geothermal.rbxm (Studio "파일에서 삽입")
	부품 한 줄 = [무리, 이름, 모양, 재질, rgb, 크기, cf12, 투명, 부딪힘, 딸린 것{light,fire,steam,tags}]
]]
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local Instance, CFrame, Vector3, Color3, Enum = roblox.Instance, roblox.CFrame, roblox.Vector3, roblox.Color3, roblox.Enum

local root = Instance.new("Model")
root.Name = "지열지대"
local groups = {}
local function group(name)
	if not groups[name] then
		groups[name] = Instance.new("Model")
		groups[name].Name = name
		groups[name].Parent = root
	end
	return groups[name]
end

local function base(name, cf, size)
	local p = Instance.new("Part")
	p.Name, p.CFrame, p.Size, p.Anchored = name, cf, size, true
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	return p
end

local rows = serde.decode("json", fs.readFile("tools/geo_out/parts.json"))
for _, r in rows do
	local p = base(r[2], CFrame.new(table.unpack(r[7])), Vector3.new(table.unpack(r[6])))
	p.Shape = Enum.PartType[r[3]]
	p.Material = Enum.Material[r[4]]
	p.Color = Color3.fromRGB(table.unpack(r[5]))
	p.Transparency = r[8]
	p.CanCollide, p.CanTouch, p.CanQuery = r[9], false, r[9]
	p.CastShadow = r[4] ~= "Neon" and math.max(r[6][1], r[6][2], r[6][3]) > 1.5
	local extra = r[10]
	if type(extra) == "table" then
		if extra.light then
			local l = Instance.new("PointLight")
			l.Color, l.Range, l.Brightness = Color3.fromRGB(extra.light[1], extra.light[2], extra.light[3]), extra.light[4], extra.light[5]
			l.Parent = p
		end
		if extra.fire then
			local f = Instance.new("Fire")
			f.Size, f.Heat = extra.fire[1], extra.fire[2]
			f.Color, f.SecondaryColor = Color3.fromRGB(255, 150, 64), Color3.fromRGB(150, 60, 30)
			f.Parent = p
		end
		if extra.steam then
			local s = Instance.new("Smoke")
			s.Size, s.RiseVelocity, s.Opacity, s.Color = 3 * extra.steam, 5, 0.12, Color3.fromRGB(222, 214, 206)
			s.Parent = p
		end
		for _, tag in extra.tags or {} do
			p:AddTag(tag)
			if tag == "Lava" then
				p.CanTouch = true
			end
		end
	end
	p.Parent = group(r[1])
end

-- 보이지 않는 자리: 들판 몹(MobSpot) · 순간이동(TeleportSpot)
for _, s in serde.decode("json", fs.readFile("tools/geo_out/spots.json")) do
	local p = base(s.name, CFrame.new(s.at[1], s.at[2], s.at[3]) * CFrame.Angles(0, math.rad(s.yaw), 0), Vector3.new(2, 2, 2))
	p.Transparency, p.CanCollide, p.CanTouch, p.CanQuery = 1, false, false, false
	p:AddTag(s.tag)
	for key, value in s.attributes do
		p:SetAttribute(key, value)
	end
	p.Parent = group("자리")
end

local path = "tools/geo_out/Geothermal.rbxm"
fs.writeFile(path, roblox.serializeModel({ root }))
-- 되읽기 검사: 부품 수·자리 수가 그대로인가
local back = roblox.deserializeModel(fs.readFile(path))[1]
local parts, spots = 0, 0
for _, d in back:GetDescendants() do
	if d:IsA("BasePart") then
		parts += 1
		spots += if d:HasTag("MobSpot") or d:HasTag("TeleportSpot") then 1 else 0
	end
end
assert(parts == #rows + spots and spots > 0, "되읽은 부품 수가 다르다")
print(string.format("%s — 부품 %d · 자리 %d · %.1f MB", path, parts, spots, #fs.readFile(path) / 1e6))
