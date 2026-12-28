--!strict
--[[
	Continent — 대륙 합치기(2026-12-28)에서 지역마다 옮긴 값. 지역 안 좌표를 쓰는 코드와 배치표는 옛(섬) 좌표를 그대로 두고 여기서 바꿔 쓴다.
	  대륙 좌표 = 옛 좌표 + (Dx, Dz)      대륙 한가운데 = (0, 0)      도구 쪽 같은 표: tools/continent.py(값을 바꾸면 둘 다)
	  Dy = 지역을 들어 올린 높이(고원). 지역 안 높이 = 대륙 높이 - Dy
	Box = 옛 좌표로 잰 지역 네모 { x0, x1, z0, z1 }
]]

local Continent = {}

export type Region = { Name: string, Dx: number, Dz: number, Dy: number, Box: { number } }

Continent.Regions = {
	{ Name = "설원", Dx = 2320, Dz = 236, Dy = 320, Box = { -5480, -2640, -4460, -2300 } },
	{ Name = "광산", Dx = -1952, Dz = -600, Dy = 200, Box = { 2150, 3700, -3500, -2100 } },
	{ Name = "평원", Dx = -2860, Dz = -1572, Dy = 160, Box = { -300, 1100, 70, 1070 } },
	{ Name = "탑의성역", Dx = -552, Dz = 868, Dy = 60, Box = { -300, 1100, -2167, -767 } },
	{ Name = "숲", Dx = 4152, Dz = -2492, Dy = 90, Box = { -3400, -550, 100, 3010 } },
	{ Name = "사막", Dx = -5252, Dz = 1216, Dy = 220, Box = { 1683, 3698, -1577, 378 } },
	{ Name = "화산", Dx = 2852, Dz = 6092, Dy = 120, Box = { -2553, -393, -5323, -1948 } },
	{ Name = "늪지대", Dx = -3160, Dz = 1200, Dy = 0, Box = { 1360, 3300, 440, 2580 } },
} :: { Region }

-- 이 자리에서 가장 가까운 지역: 이름, 옛 좌표 x · z, 지역 네모까지 거리(안이면 0), 들어 올린 높이
function Continent.Locate(x: number, z: number): (string, number, number, number, number)
	local best, bx, bz, gap, lift = "", x, z, math.huge, 0
	for _, r in Continent.Regions do
		local ox, oz, b = x - r.Dx, z - r.Dz, r.Box
		local d = math.max(b[1] - ox, ox - b[2], 0) ^ 2 + math.max(b[3] - oz, oz - b[4], 0) ^ 2
		if d < gap then
			best, bx, bz, gap, lift = r.Name, ox, oz, d, r.Dy
		end
	end
	return best, bx, bz, math.sqrt(gap), lift
end

return Continent
