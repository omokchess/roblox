--!nocheck
--[[
	Snow_CasinoPitFill.luau — 2026-11-29. 경매장(Casino_Gate) 둘레 땅 구멍 메우기.
	옮기며(Snow_Town3_MoveKeep) 방 경계 상자 +0.5 로 Land 를 잘라 정자 옆 땅이 넓게 뚫려 지하가 보인다.
	  1) Casino_Under 경계 상자 둘레(+2)를 1 스터드 격자로, 칸마다 다섯 점(가운데 + 네 귀)에서 Surface.R_설원3(Land)만 레이캐스트 → 한 점이라도 지면(높이 59.7)이 없으면 뚫린 칸
	  2) 칸마다 메울 바닥 = (그 자리 Land 윗면, 방 부품 윗면 레이 — Casino_Under 만 맞힘) 중 높은 쪽 → 방 안을 침범하지 않는다. 방 부품이 없는 칸은 방 천장 높이(전 칸 중 지면 아래 최고)
	  3) 칸 묶기(movekeep_test 로 시험한 mergeCells) → '마을' 몸통(바닥~57.7) + '마을_눈'(두께 2, 윗면 59.7). 재질·색은 Gate 가까운 둘레 Land 의 같은 이름 부품 표본
	  4) 계단 입구 16×16(Casino_Gate 피벗 가운데, 세계 축 정사각 = INSIDE.dig 첫 칸·나선 계단 축)은 비운다. 둘레 Land 상자와 겹치는 부분은 잘라내(subtract) 같은 평면 겹침이 없다
	조립 없이 그대로 job.sh. DRY_RUN = true 면 계획만 보고(아무것도 안 바꿈). 실제는 false. 보고: /casinopit. 되돌리기: Snow_CasinoPitFill_Undo.luau
]]
local DRY_RUN = true

local GROUND = 59.7
local SNOW_T = 2
local SHAFT = 16 -- 계단 입구 정사각 한 변(Snow_Inside_data Casino_Gate.dig 첫 칸 16×16)
local BODY_NAME, SNOW_NAME = "마을", "마을_눈"

--@@PURE_BEGIN
-- 상자 = { x0, x1, y0, y1, z0, z1 } (축 정렬)
local function newBox(x0, x1, y0, y1, z0, z1)
	return { x0 = x0, x1 = x1, y0 = y0, y1 = y1, z0 = z0, z1 = z1 }
end

local function intersects(a, b)
	return a.x0 < b.x1 and b.x0 < a.x1 and a.y0 < b.y1 and b.y0 < a.y1 and a.z0 < b.z1 and b.z0 < a.z1
end

-- a 에서 b 를 뺀 조각들(겹치지 않으면 {a}, 겹치면 최대 6 조각). 조각끼리 안 겹친다
local function subtract(a, b)
	if not intersects(a, b) then
		return { a }
	end
	local ix0, ix1 = math.max(a.x0, b.x0), math.min(a.x1, b.x1)
	local iy0, iy1 = math.max(a.y0, b.y0), math.min(a.y1, b.y1)
	local iz0, iz1 = math.max(a.z0, b.z0), math.min(a.z1, b.z1)
	local out = {}
	if a.x0 < ix0 then
		out[#out + 1] = newBox(a.x0, ix0, a.y0, a.y1, a.z0, a.z1)
	end
	if ix1 < a.x1 then
		out[#out + 1] = newBox(ix1, a.x1, a.y0, a.y1, a.z0, a.z1)
	end
	if a.y0 < iy0 then
		out[#out + 1] = newBox(ix0, ix1, a.y0, iy0, a.z0, a.z1)
	end
	if iy1 < a.y1 then
		out[#out + 1] = newBox(ix0, ix1, iy1, a.y1, a.z0, a.z1)
	end
	if a.z0 < iz0 then
		out[#out + 1] = newBox(ix0, ix1, iy0, iy1, a.z0, iz0)
	end
	if iz1 < a.z1 then
		out[#out + 1] = newBox(ix0, ix1, iy0, iy1, iz1, a.z1)
	end
	return out
end

-- 칸 묶기. cells = { {i, j}, ... } → 직사각형 { i0, i1, j0, j1 }(끝 포함) 여럿. 합 = 칸 수, 겹침 없음
local function mergeCells(cells)
	local set = {}
	for _, c in ipairs(cells) do
		set[c[1] .. "," .. c[2]] = true
	end
	local order = {}
	for _, c in ipairs(cells) do
		order[#order + 1] = c
	end
	table.sort(order, function(p, q)
		if p[2] ~= q[2] then
			return p[2] < q[2]
		end
		return p[1] < q[1]
	end)
	local rects = {}
	for _, c in ipairs(order) do
		local i0, j0 = c[1], c[2]
		if set[i0 .. "," .. j0] then
			local i1 = i0
			while set[(i1 + 1) .. "," .. j0] do
				i1 += 1
			end
			local j1 = j0
			while true do
				local full = true
				for i = i0, i1 do
					if not set[i .. "," .. (j1 + 1)] then
						full = false
						break
					end
				end
				if not full then
					break
				end
				j1 += 1
			end
			for j = j0, j1 do
				for i = i0, i1 do
					set[i .. "," .. j] = nil
				end
			end
			rects[#rects + 1] = { i0 = i0, i1 = i1, j0 = j0, j1 = j1 }
		end
	end
	return rects
end
--@@PURE_END

local report = {}
local function say(fmt, ...)
	report[#report + 1] = string.format(fmt, ...)
end

local function boxOfPart(p)
	local c, s = p.CFrame, p.Size / 2
	local r, u, l = c.RightVector, c.UpVector, c.LookVector
	local hx = math.abs(r.X) * s.X + math.abs(u.X) * s.Y + math.abs(l.X) * s.Z
	local hy = math.abs(r.Y) * s.X + math.abs(u.Y) * s.Y + math.abs(l.Y) * s.Z
	local hz = math.abs(r.Z) * s.X + math.abs(u.Z) * s.Y + math.abs(l.Z) * s.Z
	local P = c.Position
	return newBox(P.X - hx, P.X + hx, P.Y - hy, P.Y + hy, P.Z - hz, P.Z + hz)
end

local function partsOf(root)
	local out = {}
	if root:IsA("BasePart") then
		out[1] = root
	end
	for _, d in ipairs(root:GetDescendants()) do
		if d:IsA("BasePart") then
			out[#out + 1] = d
		end
	end
	return out
end

local function axisAligned(p)
	local c = p.CFrame
	return math.abs(c.RightVector.X) > 0.9999 and math.abs(c.UpVector.Y) > 0.9999 and c.RightVector.X > 0 and c.UpVector.Y > 0
end

local SAMP = { { 0.5, 0.5 }, { 0.25, 0.25 }, { 0.75, 0.25 }, { 0.25, 0.75 }, { 0.75, 0.75 } }
local NEG = -math.huge

local okRun, errRun = pcall(function()
	local SS = game:GetService("ServerStorage")
	local town = assert(workspace.Schneereich["마을"], "Schneereich.마을 이 없다")
	local gate = assert(town:FindFirstChild("경매장") and town["경매장"]:FindFirstChild("Casino_Gate"), "마을.경매장.Casino_Gate 가 없다")
	local under = assert(gate:FindFirstChild("Casino_Under"), "Casino_Gate.Casino_Under 가 없다")
	local G = assert(workspace:FindFirstChild("Surface") and workspace.Surface:FindFirstChild("R_설원3"), "Surface.R_설원3 이 없다")
	local land = G:FindFirstChild("Land") or G
	say("모드: %s", DRY_RUN and "DRY_RUN(아무것도 안 바꿈)" or "실제")
	if SS:FindFirstChild("Snow_CasinoPit_Backup") then
		say("멈춤: ServerStorage.Snow_CasinoPit_Backup 이 이미 있다 — Snow_CasinoPitFill_Undo 를 먼저 돌려라")
		return
	end

	local pivot = gate:GetPivot()
	local underParts = partsOf(under)
	assert(#underParts > 0, "Casino_Under 에 부품이 없다")
	local ub
	for _, p in ipairs(underParts) do
		local q = boxOfPart(p)
		if not ub then
			ub = q
		else
			ub = newBox(math.min(ub.x0, q.x0), math.max(ub.x1, q.x1), math.min(ub.y0, q.y0), math.max(ub.y1, q.y1), math.min(ub.z0, q.z0), math.max(ub.z1, q.z1))
		end
	end
	say("Casino_Under 경계 x %.1f~%.1f y %.1f~%.1f z %.1f~%.1f · Gate 피벗 (%.1f, %.1f, %.1f)", ub.x0, ub.x1, ub.y0, ub.y1, ub.z0, ub.z1, pivot.X, pivot.Y, pivot.Z)

	local gx0, gx1 = math.floor(ub.x0) - 2, math.ceil(ub.x1) + 2
	local gz0, gz1 = math.floor(ub.z0) - 2, math.ceil(ub.z1) + 2
	local shaft = newBox(pivot.X - SHAFT / 2, pivot.X + SHAFT / 2, -1e4, 1e4, pivot.Z - SHAFT / 2, pivot.Z + SHAFT / 2)

	local rpG = RaycastParams.new()
	rpG.FilterType = Enum.RaycastFilterType.Include
	rpG.FilterDescendantsInstances = { G }
	local rpU = RaycastParams.new()
	rpU.FilterType = Enum.RaycastFilterType.Include
	rpU.FilterDescendantsInstances = { under }

	--==================================================================== 1. 뚫린 칸 재기
	local cellInfo, roomCeil, nHole, nShaftCells = {}, NEG, 0, 0
	local function cast(x, z, rp)
		local h = workspace:Raycast(Vector3.new(x, 900, z), Vector3.new(0, -1800, 0), rp)
		return h and h.Position.Y
	end
	for j = 0, gz1 - gz0 - 1 do
		for i = 0, gx1 - gx0 - 1 do
			local cx, cz = gx0 + i, gz0 + j
			local isHole, bottom = false, NEG
			for _, s in ipairs(SAMP) do
				local ly = cast(cx + s[1], cz + s[2], rpG)
				if (not ly) or ly < GROUND - 0.3 then
					isHole = true
					local uy = cast(cx + s[1], cz + s[2], rpU)
					if uy and uy < GROUND - 0.3 then
						roomCeil = math.max(roomCeil, uy)
					end
					bottom = math.max(bottom, ly or NEG, (uy and uy < GROUND - 0.3) and uy or NEG)
				end
			end
			if isHole then
				nHole += 1
				-- 가운데가 계단 입구 안인 칸은 세지 않는다(입구는 비운다. 걸친 칸은 아래 subtract 가 자른다)
				if cx + 0.5 > shaft.x0 and cx + 0.5 < shaft.x1 and cz + 0.5 > shaft.z0 and cz + 0.5 < shaft.z1 then
					nShaftCells += 1
				else
					cellInfo[#cellInfo + 1] = { i, j, bottom }
				end
			end
		end
	end
	if roomCeil == NEG then
		say("멈춤: 방 천장 높이를 못 잰다(방 부품에 레이가 안 맞음 — CanQuery 확인)")
		return
	end
	say("격자 x %d~%d z %d~%d: 뚫린 칸 %d(그중 계단 입구 안 %d) · 방 천장(지면 아래 방 부품 윗면 최고) %.2f", gx0, gx1, gz0, gz1, nHole, nShaftCells, roomCeil)

	local groups, nSkip = {}, 0
	local minB, maxB = math.huge, -math.huge
	for _, c in ipairs(cellInfo) do
		local b = c[3] == NEG and roomCeil or c[3]
		if b >= GROUND - 0.05 then
			nSkip += 1
		else
			-- 바닥을 1 스터드 단위로 올려 묶는다(방 천장 위 빈틈 ≤1 은 안 보이고, 상자 수가 크게 준다)
			local k = math.min(math.ceil(b), math.floor((GROUND - 0.2) * 100) / 100)
			groups[k] = groups[k] or {}
			table.insert(groups[k], { c[1], c[2] })
			minB, maxB = math.min(minB, k), math.max(maxB, k)
		end
	end
	say("메울 칸 %d (지면 높이라 건너뜀 %d) · 바닥 높이 %.2f ~ %.2f", #cellInfo - nSkip, nSkip, minB == math.huge and 0 or minB, maxB == -math.huge and 0 or maxB)

	--==================================================================== 2. 둘레 Land 상자·표본 색
	local win = newBox(gx0 - 1, gx1 + 1, -1e4, 1e4, gz0 - 1, gz1 + 1)
	local landBoxes, nOdd = {}, 0
	local sb, ss, sbD, ssD = nil, nil, math.huge, math.huge
	for _, p in ipairs(partsOf(land)) do
		local pb = boxOfPart(p)
		if intersects(pb, win) then
			if p:IsA("Part") and p.Shape == Enum.PartType.Block and axisAligned(p) then
				landBoxes[#landBoxes + 1] = pb
			else
				nOdd += 1
			end
		end
		local d = (p.Position - pivot.Position).Magnitude
		if p.Name == BODY_NAME and d < sbD then
			sb, sbD = p, d
		elseif p.Name == SNOW_NAME and d < ssD then
			ss, ssD = p, d
		end
	end
	local bodyCol = sb and { sb.Color, sb.Material } or { Color3.fromRGB(85, 86, 92), Enum.Material.Slate }
	local snowCol = ss and { ss.Color, ss.Material } or { Color3.fromRGB(238, 243, 247), Enum.Material.Snow }
	say("둘레 Land 상자 %d 개(겹침 자르기용) · 회전·비상자 %d 개(자르지 못함) · 표본 '%s' %s · '%s' %s", #landBoxes, nOdd, BODY_NAME,
		sb and sb:GetFullName():gsub("^.*R_설원3%.", "") or "없음(기본색)", SNOW_NAME, ss and ss:GetFullName():gsub("^.*R_설원3%.", "") or "없음(기본색)")

	--==================================================================== 3. 칸 묶기 → 상자 → 겹침 자르기
	local boxes, nRect = {}, 0
	local function cut(b, tag)
		local pieces = { b, }
		local cutters = { shaft }
		for _, lb in ipairs(landBoxes) do
			cutters[#cutters + 1] = lb
		end
		for _, c in ipairs(cutters) do
			local nxt = {}
			for _, q in ipairs(pieces) do
				for _, r in ipairs(subtract(q, c)) do
					if r.x1 - r.x0 > 0.05 and r.y1 - r.y0 > 0.05 and r.z1 - r.z0 > 0.05 then
						nxt[#nxt + 1] = r
					end
				end
			end
			pieces = nxt
		end
		for _, q in ipairs(pieces) do
			boxes[#boxes + 1] = { b = q, tag = tag }
		end
	end
	local bodyTop = GROUND - SNOW_T
	for bottom, cells in pairs(groups) do
		for _, r in ipairs(mergeCells(cells)) do
			nRect += 1
			local x0, x1, z0, z1 = gx0 + r.i0, gx0 + r.i1 + 1, gz0 + r.j0, gz0 + r.j1 + 1
			if bottom < bodyTop then
				cut(newBox(x0, x1, bottom, bodyTop, z0, z1), "body")
			end
			cut(newBox(x0, x1, math.max(bottom, bodyTop), GROUND, z0, z1), "snow")
		end
	end
	local nBody, nSnow, nUnder = 0, 0, 0
	for _, e in ipairs(boxes) do
		if e.tag == "body" then
			nBody += 1
		else
			nSnow += 1
		end
		for _, p in ipairs(underParts) do
			if intersects(e.b, boxOfPart(p)) then
				nUnder += 1
				break
			end
		end
	end
	say("직사각형 %d 개 → 상자 %d 개(몸통 %d · 눈 %d, 계단 입구·둘레 Land 겹침 잘라낸 뒤). 방 부품 경계 상자와 겹치는 상자 %d (방 부품이 큰 메시면 경계 상자 탓 — 레이로 바닥을 잡았으니 실제 침범 아님)", nRect, #boxes, nBody, nSnow, nUnder)

	if DRY_RUN then
		say("DRY_RUN 끝 — 바꾼 것 없음")
		return
	end

	--==================================================================== 실행
	local bk = Instance.new("Folder")
	bk.Name = "Snow_CasinoPit_Backup"
	for _, e in ipairs(boxes) do
		local b = e.b
		local p = Instance.new("Part")
		p.Anchored = true
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		if e.tag == "body" then
			p.Name, p.Color, p.Material = BODY_NAME, bodyCol[1], bodyCol[2]
			p.Parent = (sb and sb.Parent) or land
		else
			p.Name, p.Color, p.Material = SNOW_NAME, snowCol[1], snowCol[2]
			p.Parent = (ss and ss.Parent) or land
		end
		p.Size = Vector3.new(b.x1 - b.x0, b.y1 - b.y0, b.z1 - b.z0)
		p.CFrame = CFrame.new((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, (b.z0 + b.z1) / 2)
		p:SetAttribute("CasinoPitFill", true)
		local ov = Instance.new("ObjectValue")
		ov.Name = "Made"
		ov.Value = p
		ov.Parent = bk
	end
	bk.Parent = SS
	say("실행: 상자 %d 개를 Land 에 더함(속성 CasinoPitFill). 백업 = ServerStorage.Snow_CasinoPit_Backup(만든 상자 목록)", #boxes)
end)
if not okRun then
	say("ERR %s", tostring(errRun))
end
print(table.concat(report, "\n"))
local HS = game:GetService("HttpService")
local was = HS.HttpEnabled
HS.HttpEnabled = true
pcall(function()
	HS:PostAsync("http://127.0.0.1:34999/casinopit", table.concat(report, "\n"))
end)
HS.HttpEnabled = was
