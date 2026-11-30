--!nocheck
--[[
	Snow_Obs_Replace.luau — 2026-11-29. 천문대(Observatory) 통째 교체: 새 FBX(models/SnowTownKit_Observatory_Orrery_A_Orrery_B_Orrery_C_Orrery_D.fbx).
	미리 할 일: 새 FBX 를 Ctrl+M 으로 가져온다(workspace.SnowTownKit_Observatory_Orrery_A_Orrery_B_Orrery_C_Orrery_D).
	조립: sed -e '/--@@INSIDE@@/r tools/Snow_Inside_Observatory_data.luau' tools/Snow_Obs_Replace.luau > tools/swamp/_obs_run.luau && bash tools/job.sh tools/swamp/_obs_run.luau
	DRY_RUN = true 면 할 일만 보고한다(아무것도 바꾸지 않음). 실제는 false 로. 보고: /obsreplace. 되돌리기: Snow_Obs_Replace_Undo.luau
	  a) 새 틀 7종(Observatory·Observatory_Dome·Observatory_Scope·Orrery_A~D)을 SnowKit 에 새로 만든다. 옛 틀은 ServerStorage.Snow_Obs_Backup.Kit_<이름>_Old
	  b) 놓인 천문대(마을 아래 Observatory)를 같은 피벗·이름·부모·속성·태그로 통째 교체, 옛 모델(옛 '충돌'·'회랑' 폴더째)은 Snow_Obs_Backup.Observatory_Old
	  c) INSIDE.Observatory.coll 로 충돌 상자·등을 세운다(Snow_City2.luau 3e 절 본문과 같은 코드)
	  d) 돔·망원경·태양계 팔(회전축 B(0, 16.6, 0), 속도 24/15/9/5, 태그 SnowGear)·태그 SnowObservatory·전직 자리 ClassChangeSpot B(-12.5, -8.3) 를 3d 절과 같게 붙인다
]]
local DRY_RUN = true

--@@INSIDE@@

local RGB = Color3.fromRGB
local M = Enum.Material
local CSi = game:GetService("CollectionService")
local SS = game:GetService("ServerStorage")
local HS = game:GetService("HttpService")
local C = {
	found = { RGB(85, 86, 92), M.Slate },
	soot = { RGB(40, 38, 38), M.Slate },
	marble = { RGB(225, 225, 228), M.Marble },
	dark = { RGB(40, 40, 44), M.Slate },
	iron = { RGB(58, 60, 66), M.Metal },
	plate = { RGB(94, 98, 107), M.DiamondPlate },
	brass = { RGB(184, 145, 63), M.Metal },
	copper = { RGB(176, 106, 63), M.Metal },
	curb = { RGB(140, 139, 138), M.Concrete },
}
-- Snow_TownKit.luau 의 SKIN·HULL·NOCOLLIDE·skin() 그대로(새 재질 그룹 포함)
local SKIN = {
	Brick = { RGB(122, 64, 52), M.Brick },
	BrickDark = { RGB(90, 67, 61), M.Brick },
	Stone = { RGB(85, 86, 92), M.Slate },
	StoneTrim = { RGB(140, 139, 138), M.Concrete },
	Iron = { RGB(58, 60, 66), M.Metal },
	IronLight = { RGB(94, 98, 107), M.DiamondPlate },
	Steel = { RGB(180, 188, 198), M.Metal }, -- 칼날(2026-10-18)
	PaintGreen = { RGB(62, 110, 90), M.Wood }, -- 녹색 칠 나무(물약상점, 2026-10-18)
	SnowDrift = { RGB(238, 243, 247), M.Snow }, -- 벽 밑 눈 더미(지붕 눈과 따로 — 발자국을 재려고)
	Rail = { RGB(58, 60, 66), M.Metal }, -- 뜰 울타리 쇠 난간(2026-10-24, Iron 과 같은 모습)
	Brass = { RGB(184, 145, 63), M.Metal },
	Copper = { RGB(176, 106, 63), M.Metal },
	Verdigris = { RGB(95, 158, 140), M.CorrodedMetal },
	Timber = { RGB(90, 62, 44), M.WoodPlanks },
	RoofMetal = { RGB(53, 56, 64), M.Metal },
	SnowCap = { RGB(238, 243, 247), M.Snow },
	Glow = { RGB(225, 140, 60), M.Neon },
	Core = { RGB(255, 55, 75), M.Neon }, -- 감정의 열기. 네온은 밝게 뜨므로 붉은 쪽으로 세게 잡는다
	Soot = { RGB(43, 42, 44), M.Slate },
	Char = { RGB(31, 27, 26), M.Wood },
	Canvas = { RGB(203, 190, 158), M.Fabric },
	Banner = { RGB(124, 43, 46), M.Fabric },
	Wood = { RGB(138, 90, 54), M.Wood },
	Glass = { RGB(200, 225, 235), M.Glass }, -- 반투명으로 둔다 (skin 아래)
	Leather = { RGB(74, 46, 36), M.Leather },
	Vent = { RGB(255, 255, 255), M.SmoothPlastic },
	SignBlue = { RGB(58, 95, 168), M.SmoothPlastic },
	SignGold = { RGB(201, 162, 58), M.SmoothPlastic },
	SignTeal = { RGB(62, 156, 147), M.SmoothPlastic },
	SignRed = { RGB(168, 58, 58), M.SmoothPlastic },
	SignPurple = { RGB(107, 74, 160), M.SmoothPlastic },
	Dial = { RGB(242, 232, 200), M.SmoothPlastic },
	Marble = { RGB(225, 225, 228), M.Marble },
	DarkStone = { RGB(40, 40, 44), M.Slate },
	Felt = { RGB(46, 107, 69), M.Fabric },
	GlowTeal = { RGB(79, 224, 200), M.Neon },
	Paint = { RGB(230, 226, 214), M.SmoothPlastic }, -- 흰 칠 나무 창틀(학교)
	WinGlass = { RGB(191, 217, 230), M.Glass }, -- 진짜 창유리(들어가는 건물). 더 맑게(skin 아래)
	LampPt = { RGB(255, 255, 255), M.SmoothPlastic },
	BrassB = { RGB(184, 145, 63), M.Metal }, -- 2026-11-27 본부 3차: Brass 와 같은 모습(삼각형 한도 짝)
	TrimB = { RGB(140, 139, 138), M.Concrete }, -- StoneTrim 과 같은 모습(삼각형 한도 짝)
	DarkLog = { RGB(59, 42, 31), M.Wood }, -- 짙은 나무(판벽·문짝 — 3판과 같은 색)
	WoodFloor = { RGB(126, 82, 50), M.Wood }, -- 마루 널(Wood 와 한 톤 차 — 3판과 같은 색)
	StoneB = { RGB(75, 76, 82), M.Slate }, -- 두 톤 돌 켜(Stone 보다 한 톤 짙게)
	WallB = { RGB(110, 112, 118), M.Slate }, -- 본부 방 윗벽 겉판(2026-11-28 TrimB 보다 한 톤 짙게)
	Mortar = { RGB(46, 46, 51), M.Slate }, -- 돌 줄눈
}
local HULL = { RoofMetal = true, SnowCap = true, Canvas = true }
local NOCOLLIDE = { Glow = true, Core = true, Banner = true, Vent = true, LampPt = true, GlowTeal = true }

local function skin(p, key, modelName)
	local s = assert(SKIN[key], "모르는 재질 이름 " .. p.Name)
	p.Color = s[1]
	p.Material = s[2]
	p.Anchored = true
	p.CanCollide = not NOCOLLIDE[key] and modelName ~= "Airship"
	p.CastShadow = not NOCOLLIDE[key]
	p.CollisionFidelity = HULL[key] and Enum.CollisionFidelity.Hull
		or Enum.CollisionFidelity.PreciseConvexDecomposition
	p.RenderFidelity = Enum.RenderFidelity.Precise
	if key == "Glass" then
		p.Transparency = 0.55
		p.CastShadow = false
	elseif key == "WinGlass" then
		p.Transparency = 0.78
		p.CastShadow = false
	end
	if key == "Vent" or key == "LampPt" then
		p.Transparency = 1
		p.CanQuery = false
		p.CanTouch = false
	end
	if key == "Vent" then
		-- 김. 굴뚝 위로 천천히 올라가며 흩어진다
		local e = Instance.new("ParticleEmitter")
		e.Name = "Steam"
		e.Texture = "rbxasset://textures/particles/smoke_main.dds"
		e.Color = ColorSequence.new(RGB(235, 235, 240), RGB(200, 200, 208))
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.45),
			NumberSequenceKeypoint.new(0.6, 0.75),
			NumberSequenceKeypoint.new(1, 1),
		})
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.2), NumberSequenceKeypoint.new(1, 6) })
		e.Lifetime = NumberRange.new(3, 5)
		e.Rate = 5
		e.Speed = NumberRange.new(3, 5)
		e.SpreadAngle = Vector2.new(12, 12)
		e.Acceleration = Vector3.new(2, 1, 0)
		e.Rotation = NumberRange.new(0, 360)
		e.RotSpeed = NumberRange.new(-20, 20)
		e.LightInfluence = 1
		e.Parent = p
	elseif key == "LampPt" then
		local l = Instance.new("PointLight")
		l.Color = RGB(255, 190, 120)
		l.Brightness = 1.6
		l.Range = 20
		l.Shadows = false
		l.Parent = p
	end
end

local report = {}
local function say(f, ...)
	report[#report + 1] = string.format(f, ...)
end

local function part(name, cf, size, col, parent, shape)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = col[1]
	p.Material = col[2]
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if shape then
		p.Shape = shape
	end
	p.Parent = parent
	return p
end

local nColl, nProp, nLamp, nFire = 0, 0, 0, 0
local LAMP_DIM = {}
-- Snow_City2.luau 3e 절 본문(들어가는 건물) — e.m 에 spec 을 붙인다
local function buildInside(e, spec, kit)
			local pv = e.m:GetPivot()
			for _, p in ipairs(e.m:GetDescendants()) do
				if p:IsA("MeshPart") then -- 키트 메시만(천문대처럼 먼저 지은 충돌 상자는 둔다)
					p.CanCollide = false
				end
			end
			local fc = Instance.new("Folder")
			fc.Name = "충돌"
			fc.Parent = e.m
			for _, b in ipairs(spec.coll) do
				local p = part("Coll", pv * CFrame.new(b[1], b[2], b[3]) * CFrame.Angles(0, math.rad(b[7]), 0), Vector3.new(b[4], b[5], b[6]), C.found, fc)
				p.Transparency = 1
				p.CastShadow = false
				nColl += 1
			end
			for _, pr in ipairs(spec.props) do
				local src = if pr[1] == "@Press" then SS:FindFirstChild("Snow_PressTemplate") else kit:FindFirstChild(pr[1])
				if src then
					local m = src:Clone()
					if pr[6] ~= 1 then
						m:ScaleTo(pr[6])
					end
					m:PivotTo(pv * CFrame.new(pr[2], pr[3], pr[4]) * CFrame.Angles(0, math.rad(pr[5]), 0)
						* CFrame.Angles(math.rad(pr[7]), math.rad(pr[8]), math.rad(pr[9])))
					local col = pr[11] and C[string.lower(pr[11])]
					for _, p in ipairs(m:GetDescendants()) do
						if p:IsA("BasePart") then
							p.CanCollide = false
							if col then
								p.Color, p.Material = col[1], col[2]
							end
						end
					end
					if pr[10] then
						m:SetAttribute("Speed", pr[10])
						CSi:AddTag(m, "SnowGear")
					end
					m.Parent = e.m
					nProp += 1
				else
					say("소품 틀 없음 %s", pr[1])
				end
			end
			-- 등마다 따뜻한 점광원(블렌더 LampPt 상자 자리)
			for _, l in ipairs(spec.lamps) do
				local p = part("Lamp", pv * CFrame.new(l[1], l[2], l[3]), Vector3.new(0.2, 0.2, 0.2), C.found, fc)
				p.Transparency = 1
				p.CanCollide = false
				p.CanQuery = false
				p.CanTouch = false
				p.CastShadow = false
				local pl = Instance.new("PointLight")
				pl.Color = RGB(255, 190, 120)
				pl.Brightness = 1.4 * (LAMP_DIM[e.kind] or 1) -- 크림 회벽 방은 등이 겹쳐 너무 노랗다(2026-10-18 점검)
				pl.Range = 16
				pl.Parent = p
				nLamp += 1
			end
			-- 진짜 불(사용자 2026-10-10: 빛나는 블록 말고 불 떼는 것처럼) — 장작 위 불꽃·불티 입자 + 깜빡이는 불빛(SnowFireFlicker)
			-- NPC 설 자리(2026-10-18): 사용자가 NPC 를 놓을 곳 — 안 보이는 표지, 앞(-Z)이 NPC 가 보는 쪽
			for _, n in ipairs(spec.npc or {}) do
				local p = part("NPC자리", pv * CFrame.new(n[1], n[2] + 2.5, n[3]) * CFrame.Angles(0, math.rad(n[4]), 0), Vector3.new(4, 5, 1), C.found, fc)
				p.Transparency = 1
				p.CanCollide = false
				p.CanQuery = false
				p.CanTouch = false
				p.CastShadow = false
				p:SetAttribute("NpcSpot", true) -- 속성 이름은 영문만 된다
			end
			for _, fr in ipairs(spec.fires or {}) do
				local s = fr[4]
				local p = part("Fire", pv * CFrame.new(fr[1], fr[2], fr[3]), Vector3.new(0.9 * s, 0.2, 0.6 * s), C.found, fc)
				p.Transparency = 1
				p.CanCollide = false
				p.CanQuery = false
				p.CanTouch = false
				p.CastShadow = false
				local fl = Instance.new("ParticleEmitter")
				fl.Name = "Flame"
				fl.Texture = "rbxasset://textures/particles/fire_main.dds"
				fl.Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, RGB(255, 222, 140)),
					ColorSequenceKeypoint.new(0.45, RGB(255, 140, 45)),
					ColorSequenceKeypoint.new(1, RGB(190, 45, 20)),
				})
				fl.LightEmission = 1
				fl.LightInfluence = 0
				fl.Size = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 1.0 * s),
					NumberSequenceKeypoint.new(0.5, 0.75 * s),
					NumberSequenceKeypoint.new(1, 0.1 * s),
				})
				-- 위로 갈수록 가늘고 길게 늘인다(둥근 빛덩이 말고 불꽃 혀)
				fl.Squash = NumberSequence.new({
					NumberSequenceKeypoint.new(0, -0.3),
					NumberSequenceKeypoint.new(0.6, -1.0),
					NumberSequenceKeypoint.new(1, -1.6),
				})
				fl.Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.15),
					NumberSequenceKeypoint.new(0.7, 0.5),
					NumberSequenceKeypoint.new(1, 1),
				})
				fl.Lifetime = NumberRange.new(0.35, 0.7)
				fl.Rate = 40
				fl.Speed = NumberRange.new(1.0 * s, 2.0 * s)
				fl.SpreadAngle = Vector2.new(10, 10)
				fl.Acceleration = Vector3.new(0, 1.6 * s, 0)
				fl.Rotation = NumberRange.new(-15, 15)
				fl.RotSpeed = NumberRange.new(-25, 25)
				fl.EmissionDirection = Enum.NormalId.Top
				fl.Shape = Enum.ParticleEmitterShape.Box
				fl.Parent = p
				-- 장작 바로 위 하얗게 달아오른 속불
				local co = fl:Clone()
				co.Name = "Core"
				co.Color = ColorSequence.new(RGB(255, 245, 200), RGB(255, 190, 80))
				co.Size = NumberSequence.new(0.5 * s, 0.15 * s)
				co.Squash = NumberSequence.new(-0.4)
				co.Lifetime = NumberRange.new(0.2, 0.35)
				co.Rate = 25
				co.Speed = NumberRange.new(0.4 * s, 0.9 * s)
				co.Acceleration = Vector3.zero
				co.Parent = p
				local sp = Instance.new("ParticleEmitter")
				sp.Name = "Sparks"
				sp.Texture = "rbxasset://textures/particles/sparkles_main.dds"
				sp.Color = ColorSequence.new(RGB(255, 170, 70), RGB(255, 90, 30))
				sp.LightEmission = 1
				sp.LightInfluence = 0
				sp.Size = NumberSequence.new(0.07 * math.max(1, s), 0.02)
				sp.Lifetime = NumberRange.new(0.8, 1.6)
				sp.Rate = 4 + 3 * s
				sp.Speed = NumberRange.new(1.5 * s, 3.0 * s)
				sp.SpreadAngle = Vector2.new(25, 25)
				sp.Acceleration = Vector3.new(0, 0.8, 0)
				sp.Drag = 1.5
				sp.EmissionDirection = Enum.NormalId.Top
				sp.Parent = p
				local pl = Instance.new("PointLight")
				pl.Color = RGB(255, 150, 70)
				pl.Brightness = 1.8
				pl.Range = 8 + 8 * s
				pl.Parent = p
				CSi:AddTag(p, "SnowFire")
				nFire += 1
			end
end

local KIND = "Observatory"
local KIT_NAMES = { "Observatory", "Observatory_Dome", "Observatory_Scope", "Orrery_A", "Orrery_B", "Orrery_C", "Orrery_D" }
local PREFIX = { Obs = "Observatory", ObsIn = "Observatory", ObsDome = "Observatory_Dome", ObsScope = "Observatory_Scope", OrrA = "Orrery_A", OrrB = "Orrery_B", OrrC = "Orrery_C", OrrD = "Orrery_D" }
local IMP_PREFIX = "SnowTownKit_Observatory" -- Ctrl+M 로 가져오면 workspace.<FBX 이름> 이 된다
local MESH_PAT = "^Obs"
local BK_NAME = "Snow_Obs_Backup"
local POST = "http://127.0.0.1:34999/obsreplace"
local GENERATED_KIDS = { Foundation = true, ["충돌"] = true, ["회랑"] = true, ClassChangeSpot = true }
local COLL_KIDS = { Coll = true, Lamp = true, ["NPC자리"] = true, Fire = true }
local OWN_TAGS = { SnowGear = true, SnowFire = true, SnowObservatory = true }

-- Snow_City2.luau 3d 절과 같은 값: 블렌더 (x, y, z) → 로블록스 로컬 (-x, z, y)
local OBS_ARMS = { Orrery_A = 24, Orrery_B = 15, Orrery_C = 9, Orrery_D = 5 }
local function extraPost(nm, pv, sc, kit)
	local function B(bx, by, bz)
		return pv * CFrame.new(-bx * sc, bz * sc, by * sc)
	end
	for _, name in ipairs({ "Observatory_Dome", "Observatory_Scope", "Orrery_A", "Orrery_B", "Orrery_C", "Orrery_D" }) do
		local c = assert(kit:FindFirstChild(name), name .. " 틀이 없다"):Clone()
		if sc ~= 1 then
			c:ScaleTo(sc)
		end
		c:PivotTo(pv)
		for _, p in ipairs(c:GetDescendants()) do
			if p:IsA("BasePart") then
				p.CanCollide = false
				p.CanQuery = false
			end
		end
		c.Parent = nm
		local speed = OBS_ARMS[name]
		if speed then
			-- 태양계 모형 팔: 탁자 가운데 수직축 둘레(SnowGearSpin 은 피벗의 로컬 Z 둘레로 돌린다)
			c.WorldPivot = B(0, 16.6, 0) * CFrame.Angles(-math.pi / 2, 0, 0)
			c:SetAttribute("Speed", speed)
			CSi:AddTag(c, "SnowGear")
		end
	end
	CSi:AddTag(nm, "SnowObservatory") -- SnowObservatorySpin 이 찾는다(돔·망원경 이름은 그대로)
	local spot = part("ClassChangeSpot", B(-12.5, -8.3, 2.0 + 2.5), Vector3.new(2, 5, 2), C.iron, nm)
	spot.Transparency = 1
	spot.CanCollide = false
	spot.CanQuery = false
	spot:SetAttribute("ClassChange", "조율자")
	say("천문대: 돔·망원경·태양계 팔 넷·전직 자리 붙임")
end

local function findImport()
	for _, c in ipairs(workspace:GetChildren()) do
		if c.Name:sub(1, #IMP_PREFIX) == IMP_PREFIX then
			return c
		end
	end
	return nil
end

local ok, err = pcall(function()
	local town = workspace.Schneereich["마을"]
	local kit = assert(SS:FindFirstChild("SnowKit"), "ServerStorage.SnowKit 이 없다")
	local spec = assert(INSIDE[KIND], "INSIDE." .. KIND .. " 표가 없다")
	local olds = {}
	for _, d in ipairs(town:GetDescendants()) do
		if d.Name == KIND and d:IsA("Model") then
			olds[#olds + 1] = d
		end
	end
	assert(#olds == 1, "마을 아래 " .. KIND .. " 모델이 " .. #olds .. "개다(하나여야 한다)")
	local old = olds[1]
	local oldKit = kit:FindFirstChild(KIND)
	local imp = assert(findImport(), "workspace." .. IMP_PREFIX .. "* 가 없다 — 먼저 Ctrl+M 으로 가져올 것")
	local marker = assert(imp:FindFirstChild("SnowTownOrigin_Marker", true), "원점 표지(SnowTownOrigin_Marker)가 없다")

	-- 새 틀 재료 점검(앞머리별로 가른다)
	local groups, nameCount = {}, {}
	local nMesh = 0
	for _, p in ipairs(imp:GetDescendants()) do
		if p:IsA("BasePart") and p ~= marker then
			local pre, key = p.Name:match("^([^_]+)_(.+)$")
			local gname = assert(pre and PREFIX[pre], "FBX 에 모르는 앞머리 메시가 있다: " .. p.Name)
			assert(SKIN[key], "모르는 재질 이름 " .. p.Name)
			groups[gname] = groups[gname] or {}
			table.insert(groups[gname], { p = p, key = key })
			nameCount[key] = (nameCount[key] or 0) + 1
			nMesh += 1
		end
	end
	for _, n in ipairs(KIT_NAMES) do
		if groups[n] then
			say("새 틀 %s: 메시 %d", n, #groups[n])
		else
			-- 2026-11-30: 돔·망원경처럼 이번 FBX 에 안 든(안 바뀐) 틀은 SnowKit 의 지금 틀을 그대로 쓴다
			assert(kit:FindFirstChild(n), "FBX 에도 SnowKit 에도 " .. n .. " 이 없다")
			say("틀 %s: FBX 에 없음 → SnowKit 의 지금 틀 유지", n)
		end
	end
	local keys = {}
	for k, n in pairs(nameCount) do
		keys[#keys + 1] = k .. "x" .. n
	end
	table.sort(keys)
	say("새 틀 재료: 메시 %d · 재질 %s", nMesh, table.concat(keys, " "))

	-- 옛 모델 기록
	local pv = old:GetPivot()
	local sc = old:GetScale()
	say("옛 %s: %s 부모 %s 피벗 (%.1f, %.1f, %.1f) yaw %.1f 배율 %.3f", KIND, old:GetFullName(), old.Parent:GetFullName(),
		pv.X, pv.Y, pv.Z, math.deg(math.atan2(-pv.LookVector.X, -pv.LookVector.Z)), sc)
	local at = {}
	for k, v in pairs(old:GetAttributes()) do
		at[#at + 1] = k .. "=" .. tostring(v)
	end
	local tags = old:GetTags()
	say("옛 속성: %s · 태그: %s", #at > 0 and table.concat(at, ", ") or "없음", #tags > 0 and table.concat(tags, ", ") or "없음")
	for _, fn in ipairs({ "충돌", "회랑" }) do
		local f = old:FindFirstChild(fn)
		local n = 0
		if f then
			for _, d in ipairs(f:GetDescendants()) do
				if d:IsA("BasePart") then
					n += 1
				end
			end
		end
		say("옛 '%s' 폴더: %s, 부품 %d (옛 모델째 백업으로 간다)", fn, f and "있음" or "없음", n)
	end

	-- 옛 틀에 없는 자식 찾기
	local known = {}
	if oldKit then
		for _, c in ipairs(oldKit:GetChildren()) do
			known[c.Name] = true
		end
	end
	local extraKids, extraColl, marks = {}, {}, {}
	for _, c in ipairs(old:GetChildren()) do
		local isGen = GENERATED_KIDS[c.Name] or known[c.Name] or c.Name:match(MESH_PAT) or kit:FindFirstChild(c.Name)
			or c.Name == "Snow_PressTemplate"
		if not isGen then
			extraKids[#extraKids + 1] = c
		end
	end
	local oldColl = old:FindFirstChild("충돌")
	if oldColl then
		for _, c in ipairs(oldColl:GetChildren()) do
			if not COLL_KIDS[c.Name] then
				extraColl[#extraColl + 1] = c
			end
		end
	end
	for _, d in ipairs(old:GetDescendants()) do
		local skip = false
		for _, x in ipairs(extraKids) do
			if d == x or d:IsDescendantOf(x) then
				skip = true
			end
		end
		for _, x in ipairs(extraColl) do
			if d == x or d:IsDescendantOf(x) then
				skip = true
			end
		end
		if not skip then
			local a = {}
			for k, v in pairs(d:GetAttributes()) do
				if not (k == "NpcSpot" and d.Name == "NPC자리") and not ((k == "Speed") and CSi:HasTag(d, "SnowGear")) then
					a[#a + 1] = k .. "=" .. tostring(v)
				end
			end
			local t = {}
			for _, tg in ipairs(d:GetTags()) do
				if not OWN_TAGS[tg] then
					t[#t + 1] = tg
				end
			end
			if d:IsA("LuaSourceContainer") or #a > 0 or #t > 0 then
				marks[#marks + 1] = string.format("%s [%s] 속성 %s 태그 %s", d:GetFullName():sub(#old:GetFullName() + 2), d.ClassName,
					table.concat(a, ","), table.concat(t, ","))
			end
		end
	end
	local function names(l)
		local s = {}
		for _, x in ipairs(l) do
			s[#s + 1] = x.Name .. "(" .. x.ClassName .. ")"
		end
		return #s > 0 and table.concat(s, ", ") or "없음"
	end
	say("옛 모델의 사용자 손 탄 것 — 틀·생성물이 아닌 직접 자식: %s", names(extraKids))
	say("  충돌 폴더 안 낯선 것: %s", names(extraColl))
	say("  스크립트·속성/태그 붙은 것(위 둘 제외): %s", #marks > 0 and table.concat(marks, " | ") or "없음")
	local missing = {}
	for _, pr in ipairs(spec.props) do
		if pr[1] ~= "@Press" and not kit:FindFirstChild(pr[1]) and not groups[pr[1]] then
			missing[pr[1]] = true
		end
	end
	local ml = {}
	for k in pairs(missing) do
		ml[#ml + 1] = k
	end
	say("새 표: 충돌 %d · 소품 %d · 등 %d · 불 %d · NPC %d / 키트에도 새 FBX 에도 없는 소품 틀: %s", #spec.coll, #spec.props, #spec.lamps,
		#(spec.fires or {}), #(spec.npc or {}), #ml > 0 and table.concat(ml, ",") or "없음")
	if spec.dig then
		say("참고: 새 표의 땅 파기(dig) %d 칸은 여기서 적용하지 않는다(땅은 그대로)", #spec.dig)
	end

	if DRY_RUN then
		say("DRY_RUN — 아무것도 바꾸지 않았다. 실제로 하려면 DRY_RUN = false")
		return
	end

	-- 실제
	local bk = SS:FindFirstChild(BK_NAME)
	if not bk then
		bk = Instance.new("Folder")
		bk.Name = BK_NAME
		bk.Parent = SS
	end
	assert(not bk:FindFirstChild(KIND .. "_Old"), "백업에 " .. KIND .. "_Old 가 이미 있다 — 먼저 치울 것")
	for _, n in ipairs(KIT_NAMES) do
		assert(not (groups[n] and bk:FindFirstChild("Kit_" .. n .. "_Old")), "백업에 Kit_" .. n .. "_Old 가 이미 있다 — 먼저 치울 것")
	end
	local oldParent = old.Parent
	local oldName = old.Name
	-- 1) 새 틀들
	local o = marker.Position
	for _, n in ipairs(KIT_NAMES) do
		if not groups[n] then
			continue -- FBX 에 없는 틀은 지금 것 유지
		end
		local nk = Instance.new("Model")
		nk.Name = n
		for _, e in ipairs(groups[n]) do
			e.p.CFrame = e.p.CFrame - o
			skin(e.p, e.key, n)
			e.p.Parent = nk
		end
		nk.WorldPivot = CFrame.new()
		local prev = kit:FindFirstChild(n)
		if prev then
			prev.Name = "Kit_" .. n .. "_Old"
			prev.Parent = bk
		end
		nk.Parent = kit
	end
	imp:Destroy() -- 재료는 새 틀로 옮겼고 남은 껍데기(표지)만 지운다
	-- 2) 새 모델
	local nm = kit[KIND]:Clone()
	if sc ~= 1 then
		nm:ScaleTo(sc)
	end
	nm:PivotTo(pv)
	nm.Name = oldName
	for k, v in pairs(old:GetAttributes()) do
		nm:SetAttribute(k, v)
	end
	for _, t in ipairs(tags) do
		CSi:AddTag(nm, t)
	end
	nm.Parent = oldParent
	for _, c in ipairs(old:GetChildren()) do
		if c.Name == "Foundation" then
			c:Clone().Parent = nm
		end
	end
	buildInside({ m = nm, kind = KIND }, spec, kit)
	say("들어가는 건물: 충돌 상자 %d · 소품 %d · 등 %d · 불 %d", nColl, nProp, nLamp, nFire)
	if extraPost then
		extraPost(nm, pv, sc, kit)
	end
	-- 3) 낯선 자식 옮겨 붙임(월드 좌표 그대로)
	local nmColl = nm:FindFirstChild("충돌")
	for _, c in ipairs(extraKids) do
		c.Parent = nm
	end
	for _, c in ipairs(extraColl) do
		c.Parent = nmColl
	end
	say("옮겨 붙인 낯선 것: 자식 %d · 충돌 폴더 안 %d", #extraKids, #extraColl)
	-- 4) 옛 모델 백업(Destroy 안 함)
	local ov = Instance.new("ObjectValue")
	ov.Name = "OrigParent_Model"
	ov.Value = oldParent
	ov:SetAttribute("OrigName", oldName)
	ov.Parent = bk
	old.Name = KIND .. "_Old"
	old.Parent = bk
	say("끝: 새 %s · 옛 모델은 ServerStorage.%s.%s_Old", nm:GetFullName(), BK_NAME, KIND)
end)
if not ok then
	say("ERR %s", tostring(err))
end
local was = HS.HttpEnabled
HS.HttpEnabled = true
pcall(function()
	HS:PostAsync(POST, table.concat(report, "\n"))
end)
HS.HttpEnabled = was
print("obsreplace", #report, ok, DRY_RUN)
