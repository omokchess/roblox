--[[
	export.luau — 전장 배경 자료(src/client/ArenaThemes/<Id>.luau)를 검사하고 JSON 으로 내보낸다(Lune).
	  $LUNE run tools/arena/export.luau Plains [Volcano ...]   → tools/arena/out/<Id>.json, 어긋난 것이 있으면 목록을 찍고 실패(1)
	검사: 색·재료·모양 이름 · 부품 250 · 빛 6 · 비켜야 할 자리 · 같은 평면으로 겹친 면(윗면 0.08, 나머지 0.03) · 땅에 닿지 않고 뜬 부품(반투명 제외)
]]
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local CFrame, Vector3 = roblox.CFrame :: any, roblox.Vector3 :: any

local MAX_PARTS, MAX_LIGHTS = 250, 6
local SHAPES = { Block = true, Wedge = true, Cylinder = true, Ball = true }

-- 무리 자리(At) × 부품 자리. ArenaScenery.Show 와 같은 식이다.
local function placed(at, row)
	return CFrame.new(at[1], at[2], at[3])
		* CFrame.Angles(0, math.rad(at[4] or 0), 0)
		* CFrame.new(row[7], row[8], row[9])
		* CFrame.fromOrientation(math.rad(row[10] or 0), math.rad(row[11] or 0), math.rad(row[12] or 0))
end

local function box(cf, size)
	return { P = cf.Position, A = { cf.RightVector, cf.UpVector, -cf.LookVector }, H = { size.X / 2, size.Y / 2, size.Z / 2 } }
end
local function radius(b, n)
	return b.H[1] * math.abs(b.A[1]:Dot(n)) + b.H[2] * math.abs(b.A[2]:Dot(n)) + b.H[3] * math.abs(b.A[3]:Dot(n))
end
-- 두 상자가 pad 만큼 벌려도 닿나(분리축)
local function touch(a, b, pad)
	local d = b.P - a.P
	local axes = { a.A[1], a.A[2], a.A[3], b.A[1], b.A[2], b.A[3] }
	for i = 1, 3 do
		for j = 1, 3 do
			local c = a.A[i]:Cross(b.A[j])
			if c.Magnitude > 0.01 then
				table.insert(axes, c.Unit)
			end
		end
	end
	for _, n in axes do
		if math.abs(d:Dot(n)) > radius(a, n) + radius(b, n) + pad then
			return false
		end
	end
	return true
end
-- 같은 쪽을 보는 두 면이 같은 평면에서 겹치나(반짝임)
local function coplanar(a, b)
	for i = 1, 3 do
		for j = 1, 3 do
			local dot = a.A[i]:Dot(b.A[j])
			if math.abs(dot) > 0.9998 then
				for _, s in { 1, -1 } do
					local n = a.A[i] * s
					local gap = math.abs((b.P - a.P):Dot(n) + b.H[j] - a.H[i])
					local isTop = n.Y > 0.99
					if n.Y > -0.99 and gap < (if isTop then 0.08 else 0.03) then
						local u, v = i % 3 + 1, (i + 1) % 3 + 1
						local p, q = j % 3 + 1, (j + 1) % 3 + 1
						local d, hit = b.P - a.P, true
						for _, ax in { a.A[u], a.A[v], b.A[p], b.A[q] } do
							local ra = a.H[u] * math.abs(a.A[u]:Dot(ax)) + a.H[v] * math.abs(a.A[v]:Dot(ax))
							local rb = b.H[p] * math.abs(b.A[p]:Dot(ax)) + b.H[q] * math.abs(b.A[q]:Dot(ax))
							if math.abs(d:Dot(ax)) > ra + rb - 0.05 then
								hit = false
							end
						end
						if hit then
							return if isTop then "윗면" else "옆면", gap
						end
					end
				end
			end
		end
	end
	return nil
end

local GRID = box(CFrame.new(0, 50.03, 0), Vector3.new(92, 100, 26)) -- 격자 둘레 4 스터드
local FRONT = box(CFrame.new(0, 53, 23), Vector3.new(120, 100, 26)) -- 카메라와 격자 사이는 높이 3 이하

local failed = false
for _, id in process.args do
	local theme = require("../../src/client/ArenaThemes/" .. id) :: any
	local bad, out, boxes = {}, {}, {}
	local function fail(f, ...)
		table.insert(bad, string.format(f, ...))
	end
	for _, g in theme.Groups do
		for k, r in g.Parts do
			local label = string.format("%s[%d]", g.Name, k)
			local color = theme.Colors[r[2]]
			if not SHAPES[r[1]] then
				fail("%s 모르는 모양 %s", label, tostring(r[1]))
			end
			if not color then
				fail("%s 없는 색 %s", label, tostring(r[2]))
			end
			if not pcall(function()
				return (roblox :: any).Enum.Material[r[3]].Name
			end) then
				fail("%s 없는 재료 %s", label, tostring(r[3]))
			end
			local cf, size = placed(g.At, r), Vector3.new(r[4], r[5], r[6])
			local b = box(cf, size)
			b.Label, b.Solid, b.Shape, b.Ground = label, (r[13] or 0) == 0, r[1], string.find(g.Name, "^바닥") ~= nil
			b.R = size.Magnitude / 2
			table.insert(boxes, b)
			if touch(b, GRID, -0.01) then
				fail("%s 격자 둘레(|x|<46, |z|<13)를 침범", label)
			end
			if touch(b, FRONT, -0.01) then
				fail("%s 앞마당(|x|<60, z 10..36)에서 높이 3 을 넘음", label)
			end
			table.insert(out, {
				shape = r[1], rgb = color or { 255, 0, 255 }, material = r[3], size = { r[4], r[5], r[6] },
				cf = { cf:GetComponents() }, t = r[13] or 0, group = g.Name,
			})
		end
	end
	if #out > MAX_PARTS then
		fail("부품 %d개 > %d", #out, MAX_PARTS)
	end
	if #theme.Lights > MAX_LIGHTS then
		fail("빛 %d개 > %d", #theme.Lights, MAX_LIGHTS)
	end
	-- 짝마다: 겹친 면 · 닿음(땅까지 이어지나)
	local near = {}
	for i, a in boxes do
		near[i] = near[i] or {}
		for j = i + 1, #boxes do
			local b = boxes[j]
			near[j] = near[j] or {}
			if (a.P - b.P).Magnitude <= a.R + b.R + 0.1 and touch(a, b, 0.05) then
				table.insert(near[i], j)
				table.insert(near[j], i)
				if a.Shape == "Block" and b.Shape == "Block" then
					local kind, gap = coplanar(a, b)
					if kind then
						fail("%s ↔ %s %s 겹침(차이 %.3f)", a.Label, b.Label, kind, gap)
					end
				end
			end
		end
	end
	local seen, stack = {}, {}
	for i, b in boxes do
		if b.Ground then
			seen[i] = true
			table.insert(stack, i)
		end
	end
	while #stack > 0 do
		for _, j in near[table.remove(stack) :: number] do
			if not seen[j] then
				seen[j] = true
				table.insert(stack, j)
			end
		end
	end
	for i, b in boxes do
		if b.Solid and not seen[i] then
			fail("%s 공중에 떠 있음(땅까지 이어지지 않음)", b.Label)
		end
	end

	fs.writeFile("tools/arena/out/" .. id .. ".json", serde.encode("json", { id = id, parts = out, lights = theme.Lights }))
	print(string.format("%s: 부품 %d · 빛 %d · 어긋남 %d", id, #out, #theme.Lights, #bad))
	for _, line in bad do
		print("  X " .. line)
	end
	failed = failed or #bad > 0
end
if failed then
	process.exit(1)
end
