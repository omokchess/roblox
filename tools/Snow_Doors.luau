--!nocheck
--[[
	Snow_Doors.luau — 2026-12-05. 사용자: "3인칭 다시 복구 해줘. 대신 건물들의 문은 다 닫고, 닫은 문에 상호작용 버튼을 넣고,
	상호작용 하면 1인칭으로 바뀌면서 건물 안으로 들어가지게 해줘. 방을 따로 만들 필요는 없어. 건물 밖으로 나오면 다시 3인칭."

	설원 마을 건물 문마다 안 보이는 문 막이(Part "Door", 태그 BuildingDoor, LookVector = 바깥)를 건물 모델의 Doors 폴더에 놓는다.
	  - 3판 건물(Sn3_*): 키트 메시가 닫힌 문짝을 갖고 있다(models/snow3/lib.door_leaves). 문 자리 = tools/snow3_kit.json doors(x·y·z·폭·높이·바라봄).
	    동문(Sn3_Gate)은 마을 통로라 열어 둔다. 비행선·승강기는 탈것이라 뺀다.
	  - 옛 키트 세 채(기물군 본부·천문대·지하 카지노 정자): 문짝이 없어(본부는 안으로 연 문짝) 닫힌 널문을 파트로 짓는다(OLD, 자리는 각 build_steam_* 의 DOORWAY).
	문 막이 속성: Label(건물 이름) · RoomCF/RoomSize(건물 상자 — 이 상자를 벗어나면 3인칭으로) · Step(문 면에서 안·밖으로 세울 거리, 없으면 2.6). 들어가기·나가기·카메라는 src/client/BuildingDoors.luau.
	다시 돌려도 된다(Doors 폴더를 새로 만든다). 보고 /doors
]]
local HS = game:GetService("HttpService")
local CS = game:GetService("CollectionService")

local LABEL = {
	Sn3_Bank = "은행", Sn3_Clock = "시계탑", Sn3_Enhance = "강화소", Sn3_General = "잡화점", Sn3_Hospital = "병원",
	Sn3_Inn = "여관", Sn3_Potion = "물약 상점", Sn3_Smithy = "대장간", Sn3_Mast = "계류탑",
	Figuren_HQ = "기물군 본부", Observatory = "천문대", Casino_Gate = "지하 카지노",
}
local SKIP = { Sn3_Gate = true, Sn3_Airship = true, Sn3_AirDoor = true, Sn3_AirProp = true, Sn3_MastLift = true }
-- 옛 키트: 로블록스 로컬 문 가운데 x·z, 문 밑 y, 폭, 높이, 벽 두께(바깥 = -Z)
local OLD = {
	-- 기물군 본부: 아치 문(곧은 높이 8.7 + 반원 4.3). 2026-12-05 사용자 "기물군쪽 문 위에 이거 곡선형 나무 문짝으로" — 널을 아치 곡선까지(올린 쇠창살은 안쪽에 가려짐)
	Figuren_HQ = { x = 0, z = -33.4, y = 2.2, w = 8.6, h = 8.7, t = 1.2, arch = 4.3, embed = 0.6,
		-- 2026-12-06 사용자 "의미 없는 문들 … 의미 있는 문들로": 옆문 둘(날개 방 → 홀 문과 한 줄)·뒷문(접수대 직원 출입문).
		-- 문짝은 메시(build_steam_figuren closed_door — 겉·안 두 면)라 막이만. facing = 바깥 방향(로컬)
		extra = {
			{ x = -37.4, z = -1.0, y = 2.2, w = 4.4, h = 6.5, t = 1.2, facing = "-X" }, -- 블렌더 +x 옆
			{ x = 37.4, z = -1.0, y = 2.2, w = 4.4, h = 6.5, t = 1.2, facing = "+X" }, -- 블렌더 -x 옆
			{ x = 0, z = 31.4, y = 2.2, w = 8.0, h = 7.0, t = 1.2, facing = "+Z" }, -- 뒷문
		},
	},
	-- 천문대 문짝 자리 = 바깥 돌 문틀 안(경첩 x ±3.95, 바깥 면 반지름 22.5 + 0.4), 문 윗변 DOOR_TOP 11.7. 벽이 두꺼워 안으로 4.5 들인다
	Observatory = { x = 0, z = -22.9, y = 1.7, w = 7.9, h = 9.9, t = 1.0, step = 4.5 },
	-- 지하 카지노: 2026-12-05 사용자 "도박장 입구는 철문으로" — 메시의 쇠창살 문을 닫았다(build_steam_under GATE_CLOSED) → 널문 없이 막이만, 창살 면(-GO - 0.35)에
	Casino_Gate = { x = 0, z = -8.95, y = 0.4, w = 9.6, h = 8.6, t = 0.5, step = 3.2, plain = true },
}
local FACING = { ["-Z"] = 0, ["+Z"] = math.pi, ["-X"] = math.pi / 2, ["+X"] = -math.pi / 2 }

local RGB = Color3.fromRGB
local TIMBER, DARK, IRON, BRASS = RGB(90, 62, 44), RGB(59, 42, 31), RGB(58, 60, 66), RGB(184, 145, 63)

local report = {}
local function say(f, ...)
	report[#report + 1] = string.format(f, ...)
end

local function part(parent, name, cf, size, color, material, props)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in props or {} do
		p[k] = v
	end
	p.Parent = parent
	return p
end

--[[
	닫힌 널문(파트) — models/snow3/lib._leaf 와 같은 짜임: 세로 널(두 색 번갈아) + 앞 가로 띠 셋 + 쇠 띠 / 뒤 띠 둘 + Z 가새 + 놋쇠 빗장.
	cf = 문 밑 가운데(LookVector = 바깥), w·h = 문 구멍
]]
-- embed = 가로 띠가 문 구멍 밖으로 나가 벽(문설주·아치 돌) 속에 묻히는 길이(2026-12-06 사용자 "띠 길이를 조금 더 늘려서 벽에 묻히도록 해줘. 이 아래쪽도").
-- 문이 벽 속에 들어앉은 곳(기물군 본부)만 — 천문대는 문이 돌 문틀 앞면에 붙어 있어 늘리면 문틀 앞으로 삐져나온다
local function leaves(folder, cf, w, h, arch, embed)
	local EMBED = embed or 0
	local lw = w / 2 - 0.03
	local hh = h - 0.2
	for i, side in { -1, 1 } do
		local leaf = Instance.new("Model")
		leaf.Name = "Leaf" .. i
		leaf.Parent = folder
		local c = cf * CFrame.new(side * w / 4, 0.1 + hh / 2, 0)
		local nb = math.max(3, math.floor(lw / 1.1 + 0.5))
		for k = 1, nb do
			local u = -lw / 2 + lw * (k - 0.5) / nb
			-- 아치 문(arch = 반지름): 널을 모두 아치 꼭대기까지 곧게 올린다 — 곡선 밖으로 나간 만큼은 벽 속에 묻혀 안 보인다
			-- (2026-12-05 사용자 "어차피 직선으로 쭉 올려도 티 안 나니까 그냥 쭉 올려")
			local extra = if arch then arch + 0.1 else 0
			part(leaf, "Plank", c * CFrame.new(u, extra / 2, 0), Vector3.new(lw / nb, hh + extra, 0.35), if k % 2 == 0 then DARK else TIMBER, if k % 2 == 0 then Enum.Material.Wood else Enum.Material.WoodPlanks)
		end
		-- 앞(바깥 = -Z 쪽) 띠·쇠 띠
		for _, zz in { 0.18, 0.5, 0.82 } do
			local y = -hh / 2 + hh * zz
			part(leaf, "Band", c * CFrame.new(side * EMBED / 2, y, -0.3), Vector3.new(lw + EMBED, 0.6, 0.25), TIMBER, Enum.Material.WoodPlanks)
			part(leaf, "Strap", c * CFrame.new(0, y, -0.45), Vector3.new(lw * 0.7, 0.28, 0.06), IRON, Enum.Material.Metal)
		end
		-- 뒤(안) 띠 둘 + Z 가새 + 빗장(두 문짝이 만나는 쪽)
		local ya, yb = -hh / 2 + hh * 0.22, -hh / 2 + hh * 0.78
		for _, y in { ya, yb } do
			part(leaf, "BackBand", c * CFrame.new(side * EMBED / 2, y, 0.3), Vector3.new(lw + EMBED, 0.6, 0.25), TIMBER, Enum.Material.WoodPlanks)
		end
		local du, dz = lw - 0.7, yb - ya - 0.6
		part(leaf, "Brace", c * CFrame.new(0, (ya + yb) / 2, 0.3) * CFrame.Angles(0, 0, side * math.atan2(dz, du)), Vector3.new(math.sqrt(du * du + dz * dz), 0.5, 0.22), TIMBER, Enum.Material.WoodPlanks)
		local meet = -side
		part(leaf, "Bolt", c * CFrame.new(meet * (lw / 2 - 0.55), 0, 0.23), Vector3.new(0.9, 0.24, 0.1), BRASS, Enum.Material.Metal)
		part(leaf, "Ring", c * CFrame.new(meet * (lw / 2 - 0.45), 0, -0.25), Vector3.new(0.12, 0.6, 0.12), BRASS, Enum.Material.Metal)
	end
end

-- 아치 문 윗부분(가운데 = 문 밑 + h, 반지름 arch) 널의 가로 띠
local function archBand(folder, cf, h, arch, embed)
	local EMBED = embed or 0
	-- 아치 안 널에도 아래 문짝과 같은 가로 띠(나무 띠 + 쇠 띠)를 문짝마다(2026-12-06 사용자 "아치에도 그냥 아래에 있는 것처럼 작대기 올려줘",
	-- "아래쪽 띠 간격이랑 똑같이"). 간격은 leaves() 와 같다: 앞 띠 = 널 높이 hh 의 18·50·82% → 0.32hh 씩 위로, 뒤 띠 = 22·78% → 0.56hh 씩.
	-- 박자를 깨던 아치 밑 가로 띠(ArchSill)·아치를 따라 돈 곡선 띠는 뺐다("곡선 띠 없이 그냥 작대기만"). 돌 문틀 안쪽(반지름 arch - 0.15)에 드는 줄만,
	-- 길이 = 그 높이의 아치 폭에서 가운데 틈 0.03 까지
	local hh = h - 0.2
	local inner = arch - 0.15
	local rows = {}
	for k = 3, 6 do
		table.insert(rows, { 0.1 + hh * (0.18 + 0.32 * k) - h, true })
	end
	for k = 2, 3 do
		table.insert(rows, { 0.1 + hh * (0.22 + 0.56 * k) - h, false })
	end
	for _, row in rows do
		local dy, front = row[1], row[2]
		local half = math.sqrt(math.max(inner * inner - dy * dy, 0))
		local bw = half - 0.03
		if bw > 0.6 then
			-- 나무 띠는 아치 돌 속(반지름 arch + EMBED)까지, 쇠 띠는 보이는 길이의 70% 로 보이는 가운데에
			local full = math.sqrt(math.max((arch + EMBED) ^ 2 - dy * dy, 0)) - 0.03
			for _, side in { -1, 1 } do
				local at = cf * CFrame.new(side * (0.03 + full / 2), h + dy, 0)
				if front then
					part(folder, "ArchBand", at * CFrame.new(0, 0, -0.3), Vector3.new(full, 0.6, 0.25), TIMBER, Enum.Material.WoodPlanks)
					part(folder, "ArchStrap", cf * CFrame.new(side * (0.03 + bw / 2), h + dy, -0.45), Vector3.new(bw * 0.7, 0.28, 0.06), IRON, Enum.Material.Metal)
				else
					part(folder, "ArchBackBand", at * CFrame.new(0, 0, 0.3), Vector3.new(full, 0.6, 0.25), TIMBER, Enum.Material.WoodPlanks)
				end
			end
		end
	end
end

-- 문 막이 하나: cf = 문 밑 가운데(LookVector = 바깥)
local function blocker(model, folder, cf, w, h, t, label, step)
	local box, size = model:GetBoundingBox()
	local door = part(folder, "Door", cf * CFrame.new(0, h / 2, 0), Vector3.new(w, h, math.max(0.8, t * 0.6)), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, {
		Transparency = 1,
		CanCollide = true,
		CanQuery = true,
		CastShadow = false,
	})
	door:SetAttribute("Label", label)
	door:SetAttribute("Building", model.Name)
	door:SetAttribute("RoomCF", box)
	door:SetAttribute("RoomSize", size)
	door:SetAttribute("Step", step)
	CS:AddTag(door, "BuildingDoor")
	return door
end

local ok, err = pcall(function()
	local kit = HS:JSONDecode(HS:GetAsync("http://127.0.0.1:35001/tools/snow3_kit.json", true)).models
	local town = workspace.Schneereich["마을"]
	local placed = {}
	for _, d in town:GetDescendants() do
		if d:IsA("Model") and (kit[d.Name] or OLD[d.Name]) and not SKIP[d.Name] then
			placed[#placed + 1] = d
		end
	end
	local n = 0
	for _, model in placed do
		local old = model:FindFirstChild("Doors")
		if old then
			old:Destroy()
		end
		local folder = Instance.new("Folder")
		folder.Name = "Doors"
		local pivot = model:GetPivot()
		local label = LABEL[model.Name] or model.Name
		local spec = OLD[model.Name]
		if spec then
			local cf = pivot * CFrame.new(spec.x, spec.y, spec.z)
			blocker(model, folder, cf, spec.w, spec.h, spec.t, label, spec.step)
			if not spec.plain then
				leaves(folder, cf, spec.w, spec.h, spec.arch, spec.embed)
				if spec.arch then
					archBand(folder, cf, spec.h, spec.arch, spec.embed)
				end
			end
			n += 1
			for _, e in spec.extra or {} do
				local ecf = pivot * CFrame.new(e.x, e.y, e.z) * CFrame.Angles(0, FACING[e.facing], 0)
				blocker(model, folder, ecf, e.w, e.h, e.t, label, e.step)
				n += 1
			end
			say("%s 문 %d (%s)", model.Name, 1 + #(spec.extra or {}), if spec.plain then "메시 문" else "파트 널문")
		else
			for _, d in kit[model.Name].doors do
				assert(d.y, model.Name .. " 문 밑 높이 y 가 json 에 없다 — build_kit 다시")
				local cf = pivot * CFrame.new(d.x, d.y, d.z) * CFrame.Angles(0, FACING[d.facing], 0)
				blocker(model, folder, cf, d.width, d.height, 1.2, label)
				n += 1
			end
			say("%s 문 %d", model.Name, #kit[model.Name].doors)
		end
		folder.Parent = model
	end
	say("문 막이 %d 개", n)
end)
if not ok then
	say("ERR %s", tostring(err))
end
HS:PostAsync("http://127.0.0.1:34999/doors", table.concat(report, "\n"))
