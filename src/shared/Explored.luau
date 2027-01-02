--!strict
--[[
	Explored — 걸어 본 땅(지도에 잉크가 번진 곳). 2027-01-02.
	대륙을 100 칸씩 나눈 80 × 100 칸을 글자 하나에 여섯 칸씩 담는다('0' + 0~63). 저장(Slot.Seen)과 화면(플레이어 속성 Seen)이 같은 글을 쓴다.
]]

local Explored = {}

Explored.CELL = 100
Explored.X0, Explored.Z0 = -4000, -5000 -- 대륙 지도의 왼쪽 위(tools/ui/draw_field.py 와 같다)
Explored.NX, Explored.NZ = 80, 100

local NX, NZ = Explored.NX, Explored.NZ
local LENGTH = math.ceil(NX * NZ / 6)

Explored.EMPTY = string.rep("0", LENGTH)

-- 저장본이 이상하면 빈 지도
function Explored.Clean(raw: any): string
	return if type(raw) == "string" and #raw == LENGTH and not raw:find("[^0-o]") then raw else Explored.EMPTY
end

function Explored.Cell(x: number, z: number): (number, number)
	return (x - Explored.X0) // Explored.CELL, (z - Explored.Z0) // Explored.CELL
end

function Explored.Has(seen: string, ix: number, iz: number): boolean
	if ix < 0 or iz < 0 or ix >= NX or iz >= NZ then
		return false
	end
	local n = iz * NX + ix
	return bit32.btest((seen:byte(n // 6 + 1) or 48) - 48, bit32.lshift(1, n % 6))
end

-- (ix, iz) 둘레 radius 칸을 걸어 본 곳으로. 그대로면 같은 글을 돌려준다
function Explored.Mark(seen: string, ix: number, iz: number, radius: number): string
	local bytes = { seen:byte(1, -1) }
	for dz = -radius, radius do
		for dx = -radius, radius do
			local x, z = ix + dx, iz + dz
			if dx * dx + dz * dz <= radius * (radius + 1) and x >= 0 and z >= 0 and x < NX and z < NZ then
				local n = z * NX + x
				local i = n // 6 + 1
				bytes[i] = 48 + bit32.bor(bytes[i] - 48, bit32.lshift(1, n % 6))
			end
		end
	end
	return string.char(table.unpack(bytes))
end

return Explored
