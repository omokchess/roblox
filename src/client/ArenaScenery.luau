--!strict
--[[
	ArenaScenery — 하늘 전장 둘레의 테마 배경(2026-12-19 "각 테마에 맞춰서 배경도 바뀌게 해줘").

	  Show(id, origin, parent)  ArenaThemes/<id> 자료대로 부품을 parent 아래 폴더 하나에 짓는다(앞것은 지운다). 모르는 id = Plains
	  Hide()                    지운다
	자리는 격자 한가운데(origin) 기준이고 바닥 윗면이 y 0 이다. 싸우는 사람 화면에만 있다(부딪히지 않고 광선에도 안 맞는다).
	자료는 손 배치표다 — 고치면 tools/arena/preview.py 로 그려 보고 검사까지 통과시킬 것.
]]

local ArenaScenery = {}

export type Theme = {
	Colors: { [string]: { number } },
	-- 무리 하나 = 이름 · 자리 { x, y, z, 돌림(도) } · 부품 줄 { 모양, 색, 재료, sx, sy, sz, x, y, z, rx?, ry?, rz?, 투명도? }
	Groups: { { Name: string, At: { number }, Parts: { { any } } } },
	Lights: { { number } }, -- { x, y, z, r, g, b, 범위, 세기 }
}

local SMALL = 6 -- 가장 긴 변이 이보다 짧으면 그림자를 끈다

local current: Folder? = nil

local function newPart(shape: string): BasePart
	if shape == "Wedge" then
		return Instance.new("WedgePart")
	end
	local p = Instance.new("Part")
	p.Shape = if shape == "Cylinder" then Enum.PartType.Cylinder elseif shape == "Ball" then Enum.PartType.Ball else Enum.PartType.Block
	return p
end

local function still(p: BasePart)
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
end

function ArenaScenery.Hide()
	if current then
		current:Destroy()
		current = nil
	end
end

function ArenaScenery.Show(id: string, origin: CFrame, parent: Instance)
	ArenaScenery.Hide()
	local themes = script.Parent.ArenaThemes
	local theme: Theme = require(themes:FindFirstChild(id) or themes.Plains) :: any
	local folder = Instance.new("Folder")
	folder.Name = "ArenaScenery"

	for _, group in theme.Groups do
		local at = group.At
		local base = origin * CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(at[4] or 0), 0)
		for _, r in group.Parts do
			local p = newPart(r[1])
			still(p)
			p.Name = group.Name
			p.Color = Color3.fromRGB(table.unpack(theme.Colors[r[2]]))
			p.Material = (Enum.Material :: any)[r[3]]
			p.Size = Vector3.new(r[4], r[5], r[6])
			p.CFrame = base * CFrame.new(r[7], r[8], r[9]) * CFrame.fromOrientation(math.rad(r[10] or 0), math.rad(r[11] or 0), math.rad(r[12] or 0))
			p.Transparency = r[13] or 0
			p.CastShadow = p.Transparency == 0 and p.Material ~= Enum.Material.Neon and math.max(r[4], r[5], r[6]) >= SMALL
			p.Parent = folder
		end
	end

	if #theme.Lights > 0 then
		-- 빛은 보이지 않는 조각 하나에 붙인 자리표(Attachment)마다 하나
		local holder = Instance.new("Part")
		still(holder)
		holder.Name = "Lights"
		holder.Transparency = 1
		holder.CastShadow = false
		holder.Size = Vector3.one
		holder.CFrame = origin
		for _, l in theme.Lights do
			local spot = Instance.new("Attachment")
			spot.Position = Vector3.new(l[1], l[2], l[3])
			local light = Instance.new("PointLight")
			light.Color = Color3.fromRGB(l[4], l[5], l[6])
			light.Range = l[7]
			light.Brightness = l[8]
			light.Shadows = false
			light.Parent = spot
			spot.Parent = holder
		end
		holder.Parent = folder
	end

	folder.Parent = parent
	current = folder
end

return ArenaScenery
