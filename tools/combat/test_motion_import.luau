--[[
	test_motion_import.luau — 모션 → KeyframeSequence → 모션 되돌리기 점검(2026-09-29). Shared.Combat.MotionImport.
	  lune run tools/combat/test_motion_import.luau
	직업 모션 전부를 표준 R6 관절 Transform 으로 바꿔(CombatRig:Apply 와 같은 계산) 키프레임을 만들고, 가져오기로
	되돌린 모션의 관절 자세가 키 시각마다 원래와 같은지(0.5° · 0.02 스터드 안) 본다. 사건도 그대로 돌아와야 한다.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local Instance, CFrame, Vector3, Enum = roblox.Instance, roblox.CFrame, roblox.Vector3, roblox.Enum

local cache = {}
local function load(path: string)
	if cache[path] then
		return cache[path]
	end
	local dir = string.match(path, "^(.*)/[^/]+$")
	local function node(p)
		return setmetatable({ __path = p }, {
			__index = function(_, key)
				if key == "Parent" then
					return node(string.match(p, "^(.*)/[^/]+$") or p)
				end
				return node(p .. "/" .. key)
			end,
		})
	end
	-- selene: allow(global_usage)
	local env = setmetatable({
		script = node(path:gsub("%.luau$", "")),
		require = function(target)
			local p = rawget(target, "__path")
			return load(p .. ".luau")
		end,
		CFrame = CFrame,
		Vector3 = Vector3,
		Enum = Enum,
	}, { __index = _G })
	local fn = luau.load(fs.readFile(path), { debugName = path, environment = env })
	local result = fn()
	cache[path] = result
	local _ = dir
	return result
end

local MotionMath = load("src/shared/Combat/MotionMath.luau")
local MotionImport = load("src/shared/Combat/MotionImport.luau")

local RAD = math.pi / 180
local function rot(v, o)
	local i = o or 0
	return CFrame.fromOrientation((v[i + 1] or 0) * RAD, (v[i + 2] or 0) * RAD, (v[i + 3] or 0) * RAD)
end
local CONJ = {
	Torso = MotionImport.CHANNELS.Torso.C0,
	Head = MotionImport.CHANNELS.Head.C0,
	["Right Arm"] = MotionImport.CHANNELS["Right Arm"].C0,
	["Left Arm"] = MotionImport.CHANNELS["Left Arm"].C0,
	["Right Leg"] = MotionImport.CHANNELS["Right Leg"].C0,
	["Left Leg"] = MotionImport.CHANNELS["Left Leg"].C0,
}
local CH = { Head = "Head", ["Right Arm"] = "RArm", ["Left Arm"] = "LArm", ["Right Leg"] = "RLeg", ["Left Leg"] = "LLeg" }
local WAIST, WAIST_BACK = CFrame.new(0, -1, 0), CFrame.new(0, 1, 0)

local function quatCf(q)
	local o = if #q == 7 then 3 else 0
	local x, y, z, w = q[o + 1], q[o + 2], q[o + 3], q[o + 4]
	local n = math.sqrt(x * x + y * y + z * z + w * w)
	x, y, z, w = x / n, y / n, z / n, w / n
	return if o == 3 then CFrame.new(q[1], q[2], q[3], x, y, z, w) else CFrame.new(0, 0, 0, x, y, z, w)
end

-- CombatRig:Apply(R6) 와 같은 계산: 포즈 이름 → Transform (쿼터니언 채널이 있으면 그것 먼저, 숨은 마디는 Resolve 로 풂)
local function transforms(pose)
	pose = MotionMath.Resolve(pose)
	local root = pose.Root or { 0, 0, 0, 0, 0, 0 }
	local rootCf = if pose.RootQ then quatCf(pose.RootQ) else CFrame.new(root[1], root[2], root[3]) * rot(root, 3)
	local torsoRot = if pose.TorsoQ then quatCf(pose.TorsoQ) else rot(pose.Torso or { 0, 0, 0 })
	local out = {}
	for name, conj in CONJ do
		local r
		if name == "Torso" then
			r = rootCf * WAIST * torsoRot * WAIST_BACK
		else
			local q = pose[CH[name] .. "Q"]
			r = if q then quatCf(q) else rot(pose[CH[name]] or { 0, 0, 0 })
			if name == "Right Leg" or name == "Left Leg" then
				r = torsoRot:Inverse() * r
			end
		end
		out[name] = conj:Inverse() * r * conj
	end
	for _, slot in { "W", "O" } do
		local q, w = pose[slot .. "Q"], pose[slot]
		if q then
			out["Grip" .. slot] = quatCf(q)
		elseif w then
			out["Grip" .. slot] = CFrame.Angles(w[4] * RAD, w[5] * RAD, w[6] * RAD) * CFrame.new(w[1], w[2], w[3])
		end
	end
	return out
end

local PARENT = { Torso = "HumanoidRootPart", Head = "Torso", ["Right Arm"] = "Torso", ["Left Arm"] = "Torso", ["Right Leg"] = "Torso", ["Left Leg"] = "Torso", GripW = "Right Arm", GripO = "Left Arm" }

local function toSequence(motion)
	local c = MotionMath.Compile(motion)
	local seq = Instance.new("KeyframeSequence")
	seq.Loop = c.Loop
	for _, k in MotionImport.Frames(c) do
		local kf = Instance.new("Keyframe")
		kf.Time = k.t
		local style, dir = MotionImport.PoseEase(k.nextE or "linear")
		local made = {}
		local hrp = Instance.new("Pose")
		hrp.Name = "HumanoidRootPart"
		hrp.Weight = 0
		hrp.Parent = kf
		made.HumanoidRootPart = hrp
		local tf = transforms(k.pose)
		for _, name in { "Torso", "Head", "Right Arm", "Left Arm", "Right Leg", "Left Leg", "GripW", "GripO" } do
			if tf[name] then
				local p = Instance.new("Pose")
				p.Name = name
				p.CFrame = tf[name]
				p.EasingStyle, p.EasingDirection = style, dir
				p.Weight = 1
				p.Parent = made[PARENT[name]]
				made[name] = p
			end
		end
		kf.Parent = seq
	end
	for _, ev in c.Events do
		local kf = Instance.new("Keyframe")
		kf.Time = ev.t
		kf.Parent = seq
		local m = Instance.new("KeyframeMarker")
		m.Name = tostring(ev.k)
		m.Value = MotionImport.EncodeEvent(ev)
		m.Parent = kf
	end
	return seq, c
end

local function angleBetween(a, b)
	local d = a.Rotation:Inverse() * b.Rotation
	local _, angle = d:ToAxisAngle()
	return math.abs(angle) / RAD
end

local checked, worst, jumpWorst = 0, 0, 0
local function check(file, name, motion)
	do
		local seq, c = toSequence(motion)
		local back = MotionImport.FromSequence(seq, motion)
		local cb = MotionMath.Compile(back)
		assert(#cb.Events == #c.Events, file .. " " .. name .. " 사건 수")
		-- 같은 시각 사건은 순서가 바뀔 수 있어 (시각·이름·값)으로 줄 세워 맞춘다
		local function ordered(list)
			local copy = table.clone(list)
			table.sort(copy, function(a, b)
				local ka = string.format("%.3f|%s|%s", a.t, tostring(a.k), MotionImport.EncodeEvent(a))
				local kb = string.format("%.3f|%s|%s", b.t, tostring(b.k), MotionImport.EncodeEvent(b))
				return ka < kb
			end)
			return copy
		end
		local want, have = ordered(c.Events), ordered(cb.Events)
		for i, ev in want do
			local got = have[i]
			assert(got.k == ev.k and math.abs(got.t - ev.t) < 1e-4, file .. " " .. name .. " 사건 " .. tostring(ev.k))
			for key, v in ev do
				assert(key == "t" or got[key] == v, string.format("%s %s 사건 값 %s: %s ~= %s", file, name, key, tostring(got[key]), tostring(v)))
			end
		end
		for _, k in c.Keys do
			local a = transforms(MotionMath.Sample(c, k.t))
			local b = transforms(MotionMath.Sample(cb, k.t))
			for joint, cf in a do
				local other = b[joint]
				assert(other, file .. " " .. name .. " 관절 빠짐 " .. joint)
				local ang = angleBetween(cf, other)
				-- 몸통(RootJoint)은 자리도 본다
				local dist = (cf.Position - other.Position).Magnitude
				worst = math.max(worst, ang)
				assert(ang < 0.5 and dist < 0.02, string.format("%s %s t=%.2f %s 각 %.2f° 거리 %.3f", file, name, k.t, joint, ang, dist))
			end
			checked += 1
		end
		-- 촘촘한 키 사이(각도 보간)가 회전 보간과 크게 다르지 않아야 한다 — 같은 회전의 다른 각도로 튀면 여기서 걸린다
		for i = 2, #cb.Keys do
			local ka, kb = cb.Keys[i - 1], cb.Keys[i]
			local mid = (ka.t + kb.t) / 2
			local a = transforms(MotionMath.Sample(cb, ka.t))
			local b = transforms(MotionMath.Sample(cb, kb.t))
			local m = transforms(MotionMath.Sample(cb, mid))
			for joint, cf in m do
				local slerp = a[joint]:Lerp(b[joint], 0.5)
				local ang = angleBetween(cf, slerp)
				jumpWorst = math.max(jumpWorst, ang)
				assert(ang < 6, string.format("%s %s t=%.3f %s 키 사이 튐 %.1f°", file, name, mid, joint, ang))
			end
		end
		-- 각도 자세(코드 모션) ↔ 쿼터니언 자세(고친 모션) 섞기: 같은 자세끼리 섞으면 거의 그대로여야 한다.
		-- 코드 모션은 허리에서 굽고(Torso) 고친 모션은 몸 전체(Root)라, 섞는 잠깐(0.1초 안팎) 몸통 기울기만큼 어긋날 수 있다 — 뒤집힘만 막는다
		-- 컷신 모션(난무 — 온몸이 여러 바퀴 돈다)은 도는 도중에 섞일 일이 없으니 앞뒤 0.3초만 본다
		for _, k in c.Keys do
			if motion.Cutscene and k.t > 0.3 and k.t < c.Duration - 0.3 then
				continue
			end
			local qb = MotionMath.Sample(cb, k.t)
			for _, w in { 0.25, 0.5, 0.75 } do
				local mixed = transforms(MotionMath.Blend(k.pose, qb, w))
				-- selene: allow(shadowing)
				local want = transforms(k.pose)
				for joint, cf in want do
					local ang = angleBetween(cf, mixed[joint])
					assert(ang < 12 and (cf.Position - mixed[joint].Position).Magnitude < 0.6, string.format("%s %s 섞기 %s %.2f°", file, name, joint, ang))
				end
			end
		end
		local sig = MotionImport.Signature(seq)
		assert(sig == MotionImport.Signature(seq), "지문이 한결같아야")
	end
end
for _, file in fs.readDir("src/shared/Combat/Motions") do
	if file == "Slime.luau" or file == "Debug.luau" or not file:match("%.luau$") then
		continue
	end
	local set = load("src/shared/Combat/Motions/" .. file)
	local list = {}
	for name, m in set do
		if type(m) == "table" and m.Keys then
			list[name] = m
		end
	end
	for id, m in set.Skills or {} do
		list["Skill_" .. id] = m
	end
	for name, motion in list do
		check(file, name, motion)
	end
end
-- 필드 모션(FieldMotions/<직업>, 2026-12-13): 같은 되돌리기 점검 — 대기·걷기·뛰기·뜀·착지·앉기와 콤보(버릇은 전투처럼 덮개라 뺌)
for _, file in fs.readDir("src/shared/Combat/FieldMotions") do
	local set = load("src/shared/Combat/FieldMotions/" .. file)
	for name, m in set do
		if type(m) == "table" and m.Keys then
			check("Field/" .. file, name, m)
		end
	end
	for i, m in set.Combo or {} do
		check("Field/" .. file, "Combo" .. i, m)
	end
end

--[[
	숨은 윗팔·허벅지(2026-12-13, MotionMath 머리 주석)
	1) 실제 R6 관절(C0·Transform·C1)로 놓은 보이는 파트 = 정의대로 이은 사슬
	     팔: 몸통 · 어깨점 · 윗팔 · (0,-길이,0) · 팔뚝 · (0,-1,0)
	     다리: 골반(Root + 큰 허벅지 길이 올림) · 엉덩이점 · 허벅지 · (0,-길이,0) · 종아리 · (0,-1,0)
	     길이는 키마다(RUp[4]·RThigh[4]) — 0 · 중간 · 1 을 섞어 본다(n % 4 == 0 이면 전부 길이 0).
	   몸통 굽힘·비틀기, Root 돌림까지 섞은 자세들로 본다.
	2) 편집기 되돌리기: 숨은 마디 모션 → 키프레임(관절점이 밀린 Transform) → 모션이 같은 자세로 돌아온다.
]]
do
	local function fo(v)
		return rot(v or { 0, 0, 0 })
	end
	local C1 = {
		["Right Arm"] = CFrame.new(-0.5, 0.5, 0) * MotionImport.CHANNELS["Right Arm"].C0,
		["Left Arm"] = CFrame.new(0.5, 0.5, 0) * MotionImport.CHANNELS["Left Arm"].C0,
		["Right Leg"] = CFrame.new(0.5, 1, 0) * MotionImport.CHANNELS["Right Leg"].C0,
		["Left Leg"] = CFrame.new(-0.5, 1, 0) * MotionImport.CHANNELS["Left Leg"].C0,
	}
	local C0P = { ["Right Arm"] = Vector3.new(1, 0.5, 0), ["Left Arm"] = Vector3.new(-1, 0.5, 0), ["Right Leg"] = Vector3.new(1, -1, 0), ["Left Leg"] = Vector3.new(-1, -1, 0) }
	local LIMB = { ["Right Arm"] = "RArm", ["Left Arm"] = "LArm", ["Right Leg"] = "RLeg", ["Left Leg"] = "LLeg" }
	local seed = 7
	local function rnd(a)
		seed = (seed * 1103515245 + 12345) % 2147483648
		return (seed / 2147483648 * 2 - 1) * a
	end
	local geo = 0
	for n = 1, 200 do
		local pose = MotionMath.Neutral()
		pose.Root = { rnd(0.5), rnd(0.5), rnd(0.5), rnd(40), rnd(180), rnd(40) }
		pose.Torso = { rnd(60), rnd(60), rnd(30) }
		for _, k in { "RArm", "LArm", "RLeg", "LLeg", "RUp", "LUp", "RThigh", "LThigh" } do
			pose[k] = { rnd(120), rnd(90), rnd(90) }
		end
		for _, k in { "RUp", "LUp", "RThigh", "LThigh" } do
			local len = if n % 4 == 0 then 0 else math.abs(rnd(1))
			if n % 7 == 0 then
				len = 1
			end
			pose[k][4] = len
		end
		if n % 3 == 0 then
			pose.LUp = nil -- 왼팔은 옛 규칙 그대로
		end
		local tf = transforms(pose)
		local raise = CFrame.new(0, math.max(pose.RThigh[4], pose.LThigh[4]), 0)
		local rootCf = raise * CFrame.new(pose.Root[1], pose.Root[2], pose.Root[3]) * rot(pose.Root, 3)
		local torso = MotionImport.CHANNELS.Torso.C0 * tf.Torso * MotionImport.CHANNELS.Torso.C0:Inverse()
		for joint, limb in LIMB do
			local up = MotionMath.HIDDEN[limb]
			local got = torso * CFrame.new(C0P[joint]) * CONJ[joint] * tf[joint] * C1[joint]:Inverse()
			local want
			if limb == "RArm" or limb == "LArm" then
				if not pose[up] then
					continue
				end
				local sh = MotionMath.SHOULDER[limb]
				want = torso * CFrame.new(sh[1], sh[2], sh[3]) * fo(pose[up]) * CFrame.new(0, -pose[up][4], 0) * fo(pose[limb]) * CFrame.new(0, -1, 0)
			else
				local hp = MotionMath.HIP[limb]
				want = rootCf * CFrame.new(hp[1], hp[2], hp[3]) * fo(pose[up]) * CFrame.new(0, -pose[up][4], 0) * fo(pose[limb]) * CFrame.new(0, -1, 0)
			end
			local d = (got.Position - want.Position).Magnitude
			local a = angleBetween(got, want)
			geo = math.max(geo, d)
			assert(d < 1e-3 and a < 0.05, string.format("숨은 마디 %d %s 자리 %.4f 각 %.3f°", n, joint, d, a))
		end
		-- 옛 규칙 왼팔은 숨은 마디 없는 같은 자세와 똑같이
		if not pose.LUp then
			local plain = table.clone(pose)
			plain.RUp, plain.RThigh, plain.LThigh = nil, nil, nil
			assert(angleBetween(tf["Left Arm"], transforms(plain)["Left Arm"]) < 1e-3, "옛 왼팔이 바뀜")
		end
	end
	check("숨은마디", "시범", {
		Duration = 1,
		Keys = {
			{ t = 0, RUp = { 10, 0, 15, 0 }, RArm = { 30, 0, 0 }, LUp = { 10, 0, -15, 0 }, LArm = { 30, 0, 0 }, RThigh = { 0, 0, 0, 0 }, LThigh = { 0, 0, 0, 0 } },
			{ t = 0.4, e = "quadOut", Torso = { -25, 10, 0 }, RUp = { 150, 10, 20, 0.6 }, RArm = { 40, 0, 0 }, LUp = { 140, -10, -20, 1 }, LArm = { 50, 0, 0 }, RThigh = { 90, 0, 0, 0.6 }, RLeg = { -90, 0, 0 }, LThigh = { -30, 0, 0, 1 }, LLeg = { -20, 0, 0 }, Root = { 0, -0.9, -0.5, 0, 0, 0 } },
			{ t = 1, e = "backOut", RUp = { 20, 0, 10, 0.3 }, RArm = { 80, 0, 0 } },
		},
		Events = { { t = 0.4, k = "Hit", i = 1 } },
	})
	print(string.format("숨은 마디 점검 통과: 사슬 자세 200개 어긋남 최대 %.2g 스터드, 편집기 되돌리기 통과", geo))
end
print(string.format("모션 되돌리기 점검 통과: 키 %d개, 키 어긋남 최대 %.3f°, 키 사이 최대 %.2f°", checked, worst, jumpWorst))
