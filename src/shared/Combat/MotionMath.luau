--!strict
--[[
	MotionMath — 전투 모션의 **수치 계산**(가속 곡선·키 채우기·보간·섞기). (2026-09-28)

	Roblox 객체를 전혀 안 쓰는 순수 계산이라 Lune 으로 시험하고, 블렌더 미리보기 도구도
	같은 규칙을 따른다(tools/combat/preview_motion.py).

	모션 자료 모양(직업별 모션 파일이 이렇게 쓴다)
	  {
	    Duration = 1.1,          -- 초
	    Loop = false,            -- 대기 자세처럼 되풀이하면 true
	    Smooth = false,          -- 되풀이를 키에서 멈추지 않는 매끈한 곡선으로(숨 쉬는 대기, smoothSample)
	    BlendIn = 0.08,          -- 앞 자세에서 넘어오는 시간
	    BlendOut = 0.16,         -- 끝나고 대기 자세로 돌아가는 시간(Hold 면 안 돌아감)
	    Keys = {
	      { t = 0, Torso = {x,y,z}, RArm = {...}, Root = {x,y,z, rx,ry,rz}, W = {...} },
	      { t = 0.2, e = "backOut", RArm = {...} },   -- e = 이 키로 **들어오는** 곡선
	    },
	    Events = { { t = 0.3, k = "Hit", i = 1 }, { t = 0.25, k = "Vfx", fx = "Slash", ... } },
	  }

	관절 각도는 **캐릭터 공간 도(°)** 다: X = 오른쪽 축(앞뒤로 숙임), Y = 위 축(돌기), Z = 뒤 축(옆으로 기욺).
	  - 팔·다리: X+ 면 앞으로 든다(90 = 수평으로 앞). 오른팔 Z+ 는 바깥으로 벌림, 왼팔은 Z- 가 바깥.
	  - 몸통·머리: X- 면 앞으로 숙이고 X+ 면 뒤로 젖힌다. Y+ 는 왼쪽으로 돈다. Z+ 는 왼쪽으로 기운다.
	    몸통은 **허리(몸통 아래 가운데)** 에서 굽는다 — 다리는 따라 돌지 않는다.
	  - 다리는 골반(Root) 기준이다. 몸통을 숙여도 다리는 그대로 서 있다.
	  - Root: 몸 전체(다리까지)의 자리(스터드, x 오른쪽 · y 위 · z 뒤)와 회전(도).
	  - W / O: 오른손 무기 / 왼손 무기의 쥔 점 기준 자리·회전(무기 공간, WeaponDefinitions 주석).
	    회전은 관절과 달리 CFrame.Angles 순서다: {x,y,z, 숙임, 비틀기, 기울기}
	      숙임 0 = 팔에 직각(팔을 내리면 앞을 봄), -90 = 팔과 일직선(찌르기), 90 = 팔 쪽으로 거꾸로
	      비틀기 = 날 길이 축으로 돌림(날이 향하는 쪽을 바꿈), 기울기 = 날 면 안에서 좌우로 젖힘
	    자리(x,y,z)는 돌린 **뒤의 무기 자기 축**으로 민다: y- 면 무기를 길이 방향으로 손 쪽으로 당긴다
	      (바이올린을 턱까지 끌어오기, 도끼 자루를 짧게 잡기 …)
	  - WAt / OAt: {n} 그 무기를 매단 곳(없거나 0 = WeaponDefinitions 의 Hand, 1 = 오른손, 2 = 왼손, 3 = 몸통). W·O 값은 그 자리의 공간에서 읽는다.
	    바뀌는 키는 e = "step" 으로 0.001초 앞 키와 짝지어 적는다(사이 값이 재생되지 않게) — 전쟁광 두 대검, CombatRig.Apply
	  - RElbow·LElbow·RKnee·LKnee 는 R15 몸에만 먹는다(R6 에선 무시).
	키에 없는 관절은 **앞 키 값을 그대로 이어 받는다**(첫 키에 없으면 0).

	숨은 윗팔·허벅지(2026-12-13, 철학 3 "R6 팔다리 = 팔뚝·종아리" — 사용자 그림으로 확정, 같은 날 정정: 늘 붙어 있다가 순간에만 떨어진다)
	  R6 팔 파트 = 팔꿈치 아래(팔뚝+손), 다리 파트 = 무릎 아래(종아리+발). 그 위 윗팔·허벅지는 **안 보이는 마디**다.
	  마디의 **길이는 키마다 움직이는 값**이다: 0 이면 보이는 팔다리가 몸에 붙어 옛 R6 모습 그대로, 늘리면 몸에서 떨어진다(과장).
	  평소(대기·걷기)는 0 으로 붙이고, 공격·뛰기 같은 순간에만 길이를 키워 떼어 놓는다.
	  채널(관절과 같은 fromOrientation 뜻 + 넷째 값 길이):
	    RUp · LUp        {x,y,z, 길이}  윗팔. 몸통 공간, 어깨점(SHOULDER) 기준
	    RThigh · LThigh  {x,y,z, 길이}  허벅지. 골반(Root) 공간, 엉덩이점(HIP) 기준
	    길이는 스터드, 적지 않으면 0. 다른 값처럼 키 사이 보간·Smooth·섞기·버릇을 거친다.
	    UPPER_ARM·THIGH(1.0)는 **권장 최대 길이**일 뿐 막지 않는다(그림·검사 도구가 기준으로 쓴다).
	  이 채널이 있는 팔다리는 RArm·LArm·RLeg·LLeg 의 뜻이 바뀐다: **윗팔·허벅지에 대한 상대 회전**(팔꿈치·무릎에서 돈다).
	    윗팔을 돌리면 팔뚝이 같이 돈다. 보이는 파트의 위 가운데(파트 안 (0,1,0))가 팔꿈치·무릎 자리다.
	    길이 0 이면 팔뚝은 R6 관절점(어깨·엉덩이)에 붙어 돈다(윗팔 회전은 팔 전체를 어깨에서 돌리는 것).
	  팔은 팔마다(RUp 만 있으면 오른팔만), 다리는 둘이 함께다: RThigh·LThigh 중 하나라도 있으면 두 다리 다 새 규칙(없는 쪽 0 · 길이 0)이고
	    **몸 전체가 두 허벅지 길이 중 큰 쪽만큼 올라간다**(Root y 0 = 곧게 선 더 긴 다리의 발끝이 땅, 짧은 쪽은 그만큼 뜬다.
	    큰 쪽을 쓰는 이유: 어느 발도 땅을 뚫지 않는다. HumanoidRootPart 는 그대로, 몸통이 RootJoint 로 올라감). 길이 0 이면 올림 0 = 옛 키 그대로.
	  숨은 마디 채널이 하나도 없는 자세는 옛 규칙 그대로다(Resolve 가 같은 표를 돌려준다).
	  재생: Resolve 가 숨은 마디 팔다리를 **최종 자세 채널**로 푼다 — 쿼터니언 채널 7칸 RArmQ … {x,y,z,qx,qy,qz,qw}
	    = 옛 관절점에서 민 자리 + 돌림(팔은 몸통 공간, 다리는 골반 공간). 돌림만 있는 옛 값(4칸) = 자리 0 인 같은 뜻이다.
	  섞기(Blend): 둘 다 Resolve 해 최종 자세로 섞는다
	    (돌림은 쿼터니언, 자리는 직선) — 같은 몸에서 옛 모션 ↔ 새 모션이 이어져도 튀지 않는다. 올라간 몸 높이도 Root 에 녹아 섞인다.
	  버릇(Fidget)은 팔다리 단위로 덮는다: 팔뚝(RArm)이나 윗팔(RUp) 하나라도 적으면 그 팔의 숨은 마디도 버릇 것(없으면 지움).
	  숨은 마디 팔다리는 각도 채널(RArm …)로만 적는다(쿼터니언 RArmQ 는 Resolve 가 덮어씀).
]]

local MotionMath = {}

export type Pose = { [string]: { number } }

MotionMath.JOINTS = { "Torso", "Head", "RArm", "LArm", "RElbow", "LElbow", "RLeg", "LLeg", "RKnee", "LKnee" }
MotionMath.SIX = { "Root", "W", "O" }

-- 숨은 마디(위 주석). JOINTS 에 넣지 않는다 — 넣으면 옛 모션도 0 으로 채워져 새 규칙이 돼 버린다
-- 길이는 키마다 RUp[4]·RThigh[4]. 아래 둘은 **권장 최대 길이**(스터드) — 넘어도 막지 않는다
MotionMath.UPPER_ARM = 1.0
MotionMath.THIGH = 1.0
MotionMath.HIDDEN = { RArm = "RUp", LArm = "LUp", RLeg = "RThigh", LLeg = "LThigh" }
-- 어깨점 = 서 있는 R6 팔 파트의 위 가운데(몸통 위 모서리 높이). 길이 0·회전 0 이면 팔 파트가 옛 R6 자리 그대로
MotionMath.SHOULDER = { RArm = { 1.5, 1, 0 }, LArm = { -1.5, 1, 0 } } -- 몸통 공간(몸통 가운데 기준)
MotionMath.HIP = { RLeg = { 0.5, -1, 0 }, LLeg = { -0.5, -1, 0 } } -- 골반 공간(Root 기준)

--=== 가속 곡선 ===--
local PI = math.pi
local ease: { [string]: (number) -> number } = {}
ease.linear = function(x)
	return x
end
ease.sineIn = function(x)
	return 1 - math.cos(x * PI / 2)
end
ease.sineOut = function(x)
	return math.sin(x * PI / 2)
end
ease.sineInOut = function(x)
	return -(math.cos(PI * x) - 1) / 2
end
ease.quadIn = function(x)
	return x * x
end
ease.quadOut = function(x)
	return 1 - (1 - x) * (1 - x)
end
ease.quadInOut = function(x)
	return if x < 0.5 then 2 * x * x else 1 - (-2 * x + 2) ^ 2 / 2
end
ease.cubicIn = function(x)
	return x * x * x
end
ease.cubicOut = function(x)
	return 1 - (1 - x) ^ 3
end
ease.cubicInOut = function(x)
	return if x < 0.5 then 4 * x * x * x else 1 - (-2 * x + 2) ^ 3 / 2
end
ease.quartOut = function(x)
	return 1 - (1 - x) ^ 4
end
ease.quartIn = function(x)
	return x ^ 4
end
ease.expoOut = function(x)
	return if x >= 1 then 1 else 1 - 2 ^ (-10 * x)
end
ease.expoIn = function(x)
	return if x <= 0 then 0 else 2 ^ (10 * x - 10)
end
ease.backOut = function(x)
	local c1 = 1.70158
	local c3 = c1 + 1
	return 1 + c3 * (x - 1) ^ 3 + c1 * (x - 1) ^ 2
end
ease.backIn = function(x)
	local c1 = 1.70158
	return (c1 + 1) * x * x * x - c1 * x * x
end
ease.backInOut = function(x)
	local c2 = 1.70158 * 1.525
	return if x < 0.5
		then ((2 * x) ^ 2 * ((c2 + 1) * 2 * x - c2)) / 2
		else ((2 * x - 2) ^ 2 * ((c2 + 1) * (x * 2 - 2) + c2) + 2) / 2
end
ease.elasticOut = function(x)
	if x <= 0 or x >= 1 then
		return x
	end
	return 2 ^ (-10 * x) * math.sin((x * 10 - 0.75) * (2 * PI) / 3) + 1
end
ease.bounceOut = function(x)
	local n1, d1 = 7.5625, 2.75
	if x < 1 / d1 then
		return n1 * x * x
	elseif x < 2 / d1 then
		x -= 1.5 / d1
		return n1 * x * x + 0.75
	elseif x < 2.5 / d1 then
		x -= 2.25 / d1
		return n1 * x * x + 0.9375
	end
	x -= 2.625 / d1
	return n1 * x * x + 0.984375
end
-- 앞 값을 붙잡고 있다가 끝에서 툭 바뀐다(순간 자세 전환)
ease.step = function(x)
	return if x >= 1 then 1 else 0
end
MotionMath.Ease = ease

local function curve(name: string?): (number) -> number
	return ease[name or "sineInOut"] or ease.sineInOut
end

--=== 키 채우기 ===--

local ZERO3 = { 0, 0, 0 }
local ZERO6 = { 0, 0, 0, 0, 0, 0 }

--[[
	모션을 재생하기 좋은 꼴로 바꾼다: 시간순 정렬, 빠진 관절은 앞 키에서 이어 받기, 사건 정렬.
	같은 모션을 여러 번 쓰므로 한 번만 하고 결과를 모션 표에 달아 둔다(`_c`).
]]
function MotionMath.Compile(motion: any): any
	if motion._c then
		return motion._c
	end
	local keys = table.clone(motion.Keys or {})
	table.sort(keys, function(a, b)
		return (a.t or 0) < (b.t or 0)
	end)
	local out = {}
	-- 채널 이름과 길이: 사람 관절 + 키에 나오는 다른 채널(슬라임의 Body 같은 것)
	local sizes: { [string]: number } = {}
	for _, name in MotionMath.JOINTS do
		sizes[name] = 3
	end
	for _, name in MotionMath.SIX do
		sizes[name] = 6
	end
	for _, key in keys do
		for name, v in key do
			if type(v) == "table" and sizes[name] == nil then
				sizes[name] = #v
			end
		end
	end
	-- 숨은 마디는 {x,y,z,길이} 4칸으로 통일(키마다 3칸/4칸이 섞여도 길이가 안 빠진다)
	for _, up in MotionMath.HIDDEN do
		if sizes[up] then
			sizes[up] = 4
		end
	end
	local prev: { [string]: { number } } = {}
	for name, size in sizes do
		prev[name] = if size == 3 then ZERO3 elseif size == 6 then ZERO6 else table.create(size, 0)
	end
	for _, key in keys do
		local pose: { [string]: { number } } = {}
		for name, size in sizes do
			local v = key[name]
			if v then
				local filled = table.create(size, 0)
				for i = 1, size do
					filled[i] = v[i] or 0
				end
				pose[name] = filled
			else
				pose[name] = prev[name]
			end
		end
		prev = pose
		table.insert(out, { t = key.t or 0, e = key.e, pose = pose })
	end
	if #out == 0 then
		out[1] = { t = 0, pose = table.clone(prev) }
	end
	local events = table.clone(motion.Events or {})
	table.sort(events, function(a, b)
		return (a.t or 0) < (b.t or 0)
	end)
	local compiled = {
		Keys = out,
		Events = events,
		Duration = motion.Duration or out[#out].t,
		Loop = motion.Loop == true,
		Smooth = motion.Smooth == true and motion.Loop == true,
		BlendIn = motion.BlendIn or 0.08,
		BlendOut = motion.BlendOut or 0.16,
		Hold = motion.Hold == true,
	}
	motion._c = compiled
	return compiled
end

local function lerpArray(a: { number }, b: { number }, alpha: number): { number }
	local r = table.create(#a)
	for i = 1, #a do
		r[i] = a[i] + (b[i] - a[i]) * alpha
	end
	return r
end

-- 회전 칸: 관절은 셋 다, Root·W·O 는 4~6번째
local ANGLE_FROM: { [string]: number } = {}
for _, name in MotionMath.JOINTS do
	ANGLE_FROM[name] = 1
end
for _, name in MotionMath.SIX do
	ANGLE_FROM[name] = 4
end
for _, name in MotionMath.HIDDEN do
	ANGLE_FROM[name] = 1
end

--[[
	두 자세 섞기(w=0 이면 a, 1 이면 b).
	섞기(모션 사이 넘어가기)에서는 회전을 **가까운 쪽으로** 돈다 — 한 바퀴 돈 회피(Root 회전 372°)가
	대기 자세(12°)로 돌아갈 때 거꾸로 한 바퀴 되감지 않게. 키 사이 보간(Sample)은 적힌 대로 돈다.
]]
local function blendArray(a: { number }, b: { number }, w: number, from: number?): { number }
	local r = table.create(#a)
	for i = 1, #a do
		local d = (b[i] or 0) - a[i]
		-- 숨은 마디(4칸, 첫 칸부터 각도) 의 넷째 값은 길이라 감지 않는다
		if from and i >= from and not (#a == 4 and from == 1 and i == 4) then
			d = (d + 180) % 360 - 180
		end
		r[i] = a[i] + d * w
	end
	return r
end

--[[
	무기(W·O) 회전은 키 사이를 **쿼터니언 최단 호(slerp)** 로 잇는다(2026-09-30). 오일러 세 값을 따로 선형 보간하면
	크게 휘두를 때(머리 위 → 땅) 날이 엉뚱하게 비틀리며 돈다. 다만 어느 한 값이라도 180° 넘게 바뀌면
	일부러 한 바퀴 이상 돌리는 것(칼 돌리기 -120 → -400)이라 적힌 대로 오일러로 돈다.
]]
local RAD = math.pi / 180
local function anglesQuat(v: { number }): { number }
	local function ax(i: number, deg: number)
		local h = deg * RAD / 2
		local q = { 0, 0, 0, math.cos(h) }
		q[i] = math.sin(h)
		return q
	end
	local function mul(a: { number }, b: { number }): { number }
		return {
			a[4] * b[1] + a[1] * b[4] + a[2] * b[3] - a[3] * b[2],
			a[4] * b[2] - a[1] * b[3] + a[2] * b[4] + a[3] * b[1],
			a[4] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[4],
			a[4] * b[4] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
		}
	end
	return mul(mul(ax(1, v[4]), ax(2, v[5])), ax(3, v[6]))
end

local function slerpWeapon(a: { number }, b: { number }, alpha: number): { number }
	if alpha <= 0 then
		return a
	elseif alpha >= 1 then
		return b
	end
	for i = 4, 6 do
		if math.abs(b[i] - a[i]) > 180 then
			return lerpArray(a, b, alpha)
		end
	end
	local qa, qb = anglesQuat(a), anglesQuat(b)
	local dot = qa[1] * qb[1] + qa[2] * qb[2] + qa[3] * qb[3] + qa[4] * qb[4]
	if dot < 0 then
		dot = -dot
		qb = { -qb[1], -qb[2], -qb[3], -qb[4] }
	end
	local wa, wb
	if dot > 0.9995 then
		wa, wb = 1 - alpha, alpha
	else
		local th = math.acos(math.clamp(dot, -1, 1))
		local sn = math.sin(th)
		wa, wb = math.sin((1 - alpha) * th) / sn, math.sin(alpha * th) / sn
	end
	local x, y, z, w = qa[1] * wa + qb[1] * wb, qa[2] * wa + qb[2] * wb, qa[3] * wa + qb[3] * wb, qa[4] * wa + qb[4] * wb
	local n = math.sqrt(x * x + y * y + z * z + w * w)
	x, y, z, w = x / n, y / n, z / n, w / n
	-- CFrame.Angles(Rx·Ry·Rz) 로 되돌리고, 선형 보간 값에 가까운 쪽으로 감는다(섞기가 되감지 않게)
	local r02 = 2 * (x * z + y * w)
	local r12 = 2 * (y * z - x * w)
	local r22 = 1 - 2 * (x * x + y * y)
	local r01 = 2 * (x * y - z * w)
	local r00 = 1 - 2 * (y * y + z * z)
	local ref = {}
	for i = 1, 3 do
		ref[i] = a[i + 3] + (b[i + 3] - a[i + 3]) * alpha
	end
	local e
	if math.abs(r02) > 0.99999 then
		-- 짐벌(비틀기 ±90°): 숙임·기울기가 한 축으로 겹친다 — 기울기는 보간 값을 쓰고 숙임으로 나머지를 채운다
		local r10 = 2 * (x * y + z * w)
		local r11 = 1 - 2 * (x * x + z * z)
		local sum = math.atan2(r10, r11) / RAD
		local c = ref[3]
		e = if r02 > 0 then { sum - c, 90, c } else { c - sum, -90, c }
	else
		e = { math.atan2(-r12, r22) / RAD, math.asin(r02) / RAD, math.atan2(-r01, r00) / RAD }
	end
	local r = table.create(6)
	for i = 1, 3 do
		r[i] = a[i] + (b[i] - a[i]) * alpha
		r[i + 3] = e[i] + 360 * math.round((ref[i] - e[i]) / 360)
	end
	return r
end

--[[
	부드러운 되풀이(Smooth = true — 2026-10-02 사용자: "끊기는 느낌이 아니라 부드럽게 숨을 쉬고 있는 느낌").
	키마다 sineInOut 으로 들어가면 키마다 속도가 0 이 돼 키 수만큼 뚝뚝 멈춘다. 대신 키를 모두 지나는
	**주기 캣멀-롬 곡선**(시간 간격을 따르는 에르미트)으로 이어 키에서 멈추지 않는다 — 마지막 키 → 첫 키도 같은 곡선.
	키의 e 는 쓰지 않는다. 숨 쉬기처럼 작게 흔드는 대기용이라 무기도 오일러 값을 그대로 잇는다(한 바퀴 돌리기는 넣지 말 것).
]]
local function smoothSample(compiled: any, t: number): Pose
	local keys = compiled.Keys
	local n, D = #keys, compiled.Duration
	local function at(i: number): ({ [string]: { number } }, number)
		local k = keys[(i - 1) % n + 1]
		return k.pose, k.t + math.floor((i - 1) / n) * D
	end
	local i = n
	for j = 1, n do
		if t < keys[j].t then
			i = j - 1
			break
		end
	end
	local p0, t0 = at(i - 1)
	local p1, t1 = at(i)
	local p2, t2 = at(i + 1)
	local p3, t3 = at(i + 2)
	local span = math.max(1e-4, t2 - t1)
	local s = (t - t1) / span
	local s2, s3 = s * s, s * s * s
	local h00, h10, h01, h11 = 2 * s3 - 3 * s2 + 1, s3 - 2 * s2 + s, -2 * s3 + 3 * s2, s3 - s2
	local k1, k2 = span / math.max(1e-4, t2 - t0), span / math.max(1e-4, t3 - t1)
	local pose = {}
	for name, a in p1 do
		local b, before, after = p2[name], p0[name], p3[name]
		local r = table.create(#a)
		for c = 1, #a do
			r[c] = h00 * a[c] + h10 * (b[c] - before[c]) * k1 + h01 * b[c] + h11 * (after[c] - a[c]) * k2
		end
		pose[name] = r
	end
	return pose
end

-- 시각 t 의 자세. 되풀이 모션은 t 를 길이로 감는다.
function MotionMath.Sample(compiled: any, t: number): Pose
	local keys = compiled.Keys
	if compiled.Loop and compiled.Duration > 0 then
		t = t % compiled.Duration
	end
	if compiled.Smooth and #keys > 1 then
		return smoothSample(compiled, t)
	end
	if t <= keys[1].t then
		return keys[1].pose
	end
	for i = 2, #keys do
		local b = keys[i]
		if t <= b.t then
			local a = keys[i - 1]
			local span = math.max(1e-4, b.t - a.t)
			local alpha = curve(b.e)((t - a.t) / span)
			local pose = {}
			for name, va in a.pose do
				pose[name] = if name == "W" or name == "O" then slerpWeapon(va, b.pose[name], alpha) else lerpArray(va, b.pose[name], alpha)
			end
			return pose
		end
	end
	-- 되풀이면 마지막 키에서 첫 키로 이어서 감는다(한 바퀴 돌린 값은 되감지 않게 가까운 쪽으로)
	local last = keys[#keys]
	if compiled.Loop and #keys > 1 then
		local span = math.max(1e-4, compiled.Duration - last.t)
		local alpha = curve(keys[1].e)((t - last.t) / span)
		local pose = {}
		for name, va in last.pose do
			pose[name] = blendArray(va, keys[1].pose[name], alpha, ANGLE_FROM[name])
		end
		return pose
	end
	return last.pose
end

--=== 쿼터니언 채널(편집기로 고친 모션) ===--
--[[
	스튜디오 애니메이션 편집기로 고친 모션(MotionImport)은 각도 대신 **쿼터니언**으로 적는다 — 편집기는 회전을 쿼터니언으로
	잇는데 각도로 옮기면 팔을 수평(90°)으로 든 근처(짐벌)에서 값이 튀기 때문이다. 채널 이름 뒤에 Q:
	  관절(Torso 빼고) {qx, qy, qz, qw}          (캐릭터 공간 회전 — 각도 채널과 같은 뜻)
	  RootQ           {x, y, z, qx, qy, qz, qw}   (몸 전체 자리·회전)
	  WQ · OQ         {x, y, z, qx, qy, qz, qw}   (무기 모터 Transform 그대로: 자리 = 돌린 뒤가 아니라 모터 공간)
	키 사이는 성분별로 섞고(촘촘한 키라 nlerp 로 충분) 쓸 때 정규화한다. 각도 채널과 섞을 때는 각도 쪽을 쿼터니언으로 바꾼다.
]]
MotionMath.Q_OF = {
	Root = "RootQ",
	Torso = "TorsoQ",
	Head = "HeadQ",
	RArm = "RArmQ",
	LArm = "LArmQ",
	RLeg = "RLegQ",
	LLeg = "LLegQ",
	W = "WQ",
	O = "OQ",
}

local function qmul(a: { number }, b: { number }): { number }
	local ax, ay, az, aw = a[1], a[2], a[3], a[4]
	local bx, by, bz, bw = b[1], b[2], b[3], b[4]
	return {
		aw * bx + ax * bw + ay * bz - az * by,
		aw * by - ax * bz + ay * bw + az * bx,
		aw * bz + ax * by - ay * bx + az * bw,
		aw * bw - ax * bx - ay * by - az * bz,
	}
end

local function qaxis(i: number, deg: number): { number }
	local h = deg * math.pi / 360
	local q = { 0, 0, 0, math.cos(h) }
	q[i] = math.sin(h)
	return q
end

-- 도 세 개 → 쿼터니언. order "YXZ" = CFrame.fromOrientation(관절·Root), "XYZ" = CFrame.Angles(무기)
function MotionMath.EulerQuat(x: number, y: number, z: number, order: string): { number }
	if order == "XYZ" then
		return qmul(qmul(qaxis(1, x), qaxis(2, y)), qaxis(3, z))
	end
	return qmul(qmul(qaxis(2, y), qaxis(1, x)), qaxis(3, z))
end

-- 쿼터니언으로 벡터 돌리기
local function qrot(q: { number }, v: { number }): { number }
	local r = qmul(qmul(q, { v[1], v[2], v[3], 0 }), { -q[1], -q[2], -q[3], q[4] })
	return { r[1], r[2], r[3] }
end

-- 각도 채널 값 → 같은 뜻의 쿼터니언 채널 값
function MotionMath.ToQ(name: string, v: { number }): { number }
	if name == "W" or name == "O" then
		local q = MotionMath.EulerQuat(v[4], v[5], v[6], "XYZ")
		local p = qrot(q, { v[1], v[2], v[3] })
		return { p[1], p[2], p[3], q[1], q[2], q[3], q[4] }
	elseif name == "Root" then
		local q = MotionMath.EulerQuat(v[4], v[5], v[6], "YXZ")
		return { v[1], v[2], v[3], q[1], q[2], q[3], q[4] }
	end
	return MotionMath.EulerQuat(v[1], v[2], v[3], "YXZ")
end

--[[
	숨은 마디 풀기(머리 주석). 숨은 마디가 있는 팔다리를 최종 자세 채널(7칸)로 바꾸고 숨은 마디 채널은 지운다.
	최종 채널은 CombatRig 가 옛 쿼터니언 채널처럼 입힌다: 파트 = 옛 관절점 + 자리 → 돌림 → 파트 안 관절점(R6 C1)만큼 되돌림.
	옛 관절점: 팔 = 몸통 공간 R6 C0 자리, 다리 = 골반 공간 (0,-1,0) + 몸통돌림·(±1,0,0) (다리는 몸통 굽힘을 되돌려 받는다)
]]
local OLD_PIVOT: { [string]: { number } } =
	{ RArm = { 1, 0.5, 0 }, LArm = { -1, 0.5, 0 }, RLeg = { 1, 0, 0 }, LLeg = { -1, 0, 0 } }
-- 파트 위 가운데(팔꿈치·무릎) (0,-1,0) + R6 C1 자리
local TO_C1: { [string]: { number } } =
	{ RArm = { -0.5, -0.5, 0 }, LArm = { 0.5, -0.5, 0 }, RLeg = { 0.5, 0, 0 }, LLeg = { -0.5, 0, 0 } }

function MotionMath.Resolve(pose: Pose): Pose
	local legs = pose.RThigh ~= nil or pose.LThigh ~= nil
	if not (legs or pose.RUp or pose.LUp) then
		return pose
	end
	local out = table.clone(pose)
	local torsoQ = pose.TorsoQ or MotionMath.ToQ("Torso", pose.Torso or ZERO3)
	for limb, up in MotionMath.HIDDEN do
		local isLeg = limb == "RLeg" or limb == "LLeg"
		out[up] = nil
		if not (pose[up] or (isLeg and legs)) then
			continue
		end
		local u = pose[up] or ZERO3
		local len = u[4] or 0
		local qUp = MotionMath.EulerQuat(u[1], u[2], u[3], "YXZ")
		local q = qmul(qUp, MotionMath.ToQ(limb, pose[limb] or ZERO3))
		local joint = if isLeg then MotionMath.HIP[limb] else MotionMath.SHOULDER[limb]
		local bend = qrot(qUp, { 0, -len, 0 })
		local pivot = OLD_PIVOT[limb]
		if isLeg then
			pivot = qrot(torsoQ, pivot)
			pivot[2] -= 1
		end
		local c = qrot(q, TO_C1[limb])
		local p = table.create(3)
		for i = 1, 3 do
			p[i] = joint[i] + bend[i] - pivot[i] + c[i]
		end
		out[limb .. "Q"] = { p[1], p[2], p[3], q[1], q[2], q[3], q[4] }
	end
	if legs then
		local key = if pose.RootQ then "RootQ" else "Root"
		local r = table.clone(pose[key] or ZERO6)
			-- 몸 올림 = 두 허벅지 길이 중 큰 쪽(머리 주석). 길이 0 이면 올림 0
		local lift = math.max((pose.RThigh or ZERO3)[4] or 0, (pose.LThigh or ZERO3)[4] or 0)
		r[2] += lift
		out[key] = r
	end
	return out
end

-- 쿼터니언 섞기(짧은 쪽으로). from = 쿼터니언이 시작하는 칸(관절 1, Root·W·O 4)
local function blendQuat(a: { number }, b: { number }, w: number, from: number): { number }
	local dot = 0
	for i = from, from + 3 do
		dot += a[i] * b[i]
	end
	local sign = if dot < 0 then -1 else 1
	local r = table.create(#a)
	for i = 1, #a do
		local bi = if i >= from then b[i] * sign else b[i]
		r[i] = a[i] + (bi - a[i]) * w
	end
	local n = math.sqrt(r[from] ^ 2 + r[from + 1] ^ 2 + r[from + 2] ^ 2 + r[from + 3] ^ 2)
	if n > 1e-6 then
		for i = from, from + 3 do
			r[i] /= n
		end
	end
	return r
end

function MotionMath.Blend(a: Pose, b: Pose, w: number): Pose
	if w <= 0 then
		return a
	elseif w >= 1 then
		return b
	end
	-- 숨은 마디는 최종 자세로 풀고 돌림은 모두 쿼터니언으로 섞는다(2026-12-24 사용자: "다리가 자꾸 지 혼자 움직였다가 원래대로 돌아와 … 검이 한바퀴 돌면서").
	-- 같은 자세도 각도 표기는 여럿이라 각도 채널을 하나씩 섞으면 팔다리·칼이 엉뚱한 길로 돈다 — tools/combat/test_spin.luau 가 잰다
	-- (숨은 마디가 없는 몸 = 몹·옛 모션은 각도 채널을 그대로 읽으므로 건드리지 않는다. Root 는 늘 각도로 남긴다)
	local ra, rb = MotionMath.Resolve(a), MotionMath.Resolve(b)
	local quat: { [string]: boolean } = {}
	if ra ~= a or rb ~= b then
		a, b = ra, rb
		for base in MotionMath.Q_OF do
			if base ~= "Root" and a[base] and b[base] then
				quat[base] = true
			end
		end
	end
	local pose = {}
	for name in a do
		if string.sub(name, -1) == "Q" then
			quat[string.sub(name, 1, -2)] = true
		end
	end
	for name in b do
		if string.sub(name, -1) == "Q" then
			quat[string.sub(name, 1, -2)] = true
		end
	end
	for base in quat do
		local qa = a[base .. "Q"] or (a[base] and MotionMath.ToQ(base, a[base]))
		local qb = b[base .. "Q"] or (b[base] and MotionMath.ToQ(base, b[base]))
		if qa and qb then
			-- 돌림만 있는 관절(4칸) ↔ 숨은 마디를 푼 관절(7칸): 4칸 쪽 = 자리 0 인 같은 뜻
			if #qa < #qb then
				qa = { 0, 0, 0, table.unpack(qa) }
			elseif #qb < #qa then
				qb = { 0, 0, 0, table.unpack(qb) }
			end
			pose[base .. "Q"] = blendQuat(qa, qb, w, if #qa == 7 then 4 else 1)
		else
			pose[base .. "Q"] = qa or qb
		end
	end
	for name, va in a do
		if pose[name] ~= nil or quat[name] then
			continue
		end
		local vb = b[name]
		pose[name] = if vb then blendArray(va, vb, w, ANGLE_FROM[name]) else va
	end
	-- a 에 없는 채널은 0 에서 섞는다
	for name, vb in b do
		if a[name] == nil and pose[name] == nil and not quat[name] then
			pose[name] = lerpArray(table.create(#vb, 0), vb, w)
		end
	end
	-- 매단 곳(WAt·OAt)이 다른 두 자세: 값이 서로 다른 공간에 적혀 있어 섞으면 칼이 엉뚱한 데로 난다 → 가려는 쪽 것을 바로 쓴다
	for _, slot in { "W", "O" } do
		local at = slot .. "At"
		local x, y = a[at], b[at]
		if (x or y) and math.round(if x then x[1] else 0) ~= math.round(if y then y[1] else 0) then
			pose[at], pose[slot], pose[slot .. "Q"] = b[at], b[slot], b[slot .. "Q"]
		end
	end
	return pose
end

--=== 꽂힌 칼(등에 멘 검집) ===--
--[[
	2026-12-23 사용자: "검이 검집 밖으로 빤짝하고 튀어나가는 경우가 있어 … 그러다가 다시 돌아오고"
	칼(W)은 오른손에, 검집(O)은 몸통에 붙어 있다. 모션이 넘어갈 때 팔 각도를 채널마다 섞으면 손이 잠깐 엉뚱한 길로 돌고 칼이 그 손을 따라 튀어나간다.
	→ 섞는 두 자세가 모두 칼을 꽂고 있으면 손이 아니라 **검집을 기준으로** 칼 자리를 섞는다(BlendSheathed).
	자리·돌림은 모두 몸통 공간 {x,y,z,qx,qy,qz,qw}.
]]
local function join(a: { number }, b: { number }): { number }
	local p = qrot({ a[4], a[5], a[6], a[7] }, b)
	local q = qmul({ a[4], a[5], a[6], a[7] }, { b[4], b[5], b[6], b[7] })
	return { a[1] + p[1], a[2] + p[2], a[3] + p[3], q[1], q[2], q[3], q[4] }
end
local function unit(a: { number }): { number }
	local n = math.sqrt(a[4] ^ 2 + a[5] ^ 2 + a[6] ^ 2 + a[7] ^ 2)
	return { a[1], a[2], a[3], a[4] / n, a[5] / n, a[6] / n, a[7] / n }
end
local function undo(a: { number }): { number }
	local q = { -a[4], -a[5], -a[6], a[7] }
	local p = qrot(q, a)
	return { -p[1], -p[2], -p[3], q[1], q[2], q[3], q[4] }
end
-- 오른손 쥠 자리(R6 오른팔 관절 C0·C1 + CombatWeapons.GRIP_C0)
local ARM_C0, ARM_C1 = { 1, 0.5, 0, 0, 0, 0, 1 }, { 0.5, -0.5, 0, 0, 0, 0, 1 }
local GRIP = { 0, -1, 0, -math.sqrt(0.5), 0, 0, math.sqrt(0.5) }
local SHEATH_Y = 1.027 -- 다 꽂혔을 때 칼 쥔 점에서 검집 기준점까지(WeaponDefinitions.Odachi)
local SHEATH_LEN = 4.9 -- 이만큼까지 뽑혀도 칼끝은 아직 검집 안

local function gripAt(pose: Pose): { number }
	local arm = pose.RArmQ or MotionMath.ToQ("RArm", pose.RArm or ZERO3)
	if #arm == 4 then
		arm = { 0, 0, 0, table.unpack(arm) }
	end
	return join(join(join(ARM_C0, unit(arm)), ARM_C1), GRIP)
end

-- 검집에서 본 칼 자리
local function inSheath(pose: Pose): { number }
	local p = MotionMath.Resolve(pose)
	local w = p.WQ or MotionMath.ToQ("W", p.W or ZERO6)
	local o = p.OQ or MotionMath.ToQ("O", p.O or ZERO6)
	return join(undo(unit(o)), join(gripAt(p), unit(w)))
end

-- 칼이 검집 축에서 벗어난 정도(스터드). 0 = 꽂혀 있거나 축을 따라 뽑히는 중, 뽑아 든 자세는 큰 값
function MotionMath.SheathOff(pose: Pose): number
	local r = inSheath(pose)
	local axis = qrot({ r[4], r[5], r[6], r[7] }, { 0, 1, 0 })
	-- 검집 입 높이를 지나는 날 위의 점이 입 한가운데에서 비킨 거리 + 날이 기운 만큼 3스터드 앞에서 벌어지는 거리
	local s = -r[2] / math.max(axis[2], 0.05)
	local side = math.sqrt((r[1] + axis[1] * s) ^ 2 + (r[3] + axis[3] * s) ^ 2)
	local open = 3 * math.sqrt(axis[1] ^ 2 + axis[3] ^ 2)
	local deep = math.max(0, -SHEATH_LEN - SHEATH_Y - r[2], r[2] + SHEATH_Y - 0.1)
	return if axis[2] <= 0 then 9 else math.max(side, open - 0.45, deep)
end

local SHEATHED = 0.12 -- SheathOff 가 이보다 작으면 꽂힌(또는 축을 따라 뽑히는) 것

-- Blend 와 같되, 두 자세가 모두 칼을 꽂고 있으면 검집을 먼저 잇고 칼은 그 안에 남긴다
function MotionMath.BlendSheathed(a: Pose, b: Pose, w: number): Pose
	local pose = MotionMath.Blend(a, b, w)
	if w <= 0 or w >= 1 or MotionMath.SheathOff(a) > SHEATHED or MotionMath.SheathOff(b) > SHEATHED then
		return pose
	end
	local function mix(x: { number }, y: { number }): { number }
		local r = blendQuat(x, y, w, 4)
		local n = math.sqrt(r[4] ^ 2 + r[5] ^ 2 + r[6] ^ 2 + r[7] ^ 2)
		for i = 4, 7 do
			r[i] /= n
		end
		return r
	end
	local out = table.clone(pose)
	local sheath = mix(a.OQ or MotionMath.ToQ("O", a.O or ZERO6), b.OQ or MotionMath.ToQ("O", b.O or ZERO6))
	local sword = join(sheath, mix(inSheath(a), inSheath(b)))
	out.O, out.W = nil :: any, nil :: any
	out.OQ, out.WQ = sheath, join(undo(gripAt(MotionMath.Resolve(pose))), sword)
	return out
end

-- 빈 자세(모든 관절 0)
function MotionMath.Neutral(): Pose
	local pose = {}
	for _, name in MotionMath.JOINTS do
		pose[name] = ZERO3
	end
	for _, name in MotionMath.SIX do
		pose[name] = ZERO6
	end
	return pose
end

return MotionMath
