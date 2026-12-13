--[[
	test_motion_math.luau — MotionMath 의 섞기 규칙 검사. (2026-09-28)
	돌리는 법: lune run tools/combat/test_motion_math.luau
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local MotionMath = luau.load(luau.compile(fs.readFile("src/shared/Combat/MotionMath.luau")), { debugName = "MotionMath" })()

local function near(a, b, msg)
	assert(math.abs(a - b) < 1e-3, string.format("%s: %s ~= %s", msg, tostring(a), tostring(b)))
end

-- 1) 섞기는 회전을 가까운 쪽으로: 372° → 12° 는 제자리
local a = MotionMath.Neutral()
a.Root = { 0, 0, 0, 0, 372, 0 }
local b = MotionMath.Neutral()
b.Root = { 0, 0, 0, 0, 12, 0 }
near(MotionMath.Blend(a, b, 0.5).Root[5], 372, "블렌드 한 바퀴 되감기")
-- 자리(1~3번)는 그대로 섞는다
a.Root = { 0, 2, 0, 0, 0, 0 }
b.Root = { 0, 0, 0, 0, 0, 0 }
near(MotionMath.Blend(a, b, 0.5).Root[2], 1, "블렌드 자리")

-- 2) 되풀이 이음새: 마지막 키 424° → 첫 키 64° 사이에서 되감지 않는다
local loop = MotionMath.Compile({
	Duration = 2,
	Loop = true,
	Keys = { { t = 0, W = { 0, 0, 0, 64, 0, 0 } }, { t = 1, W = { 0, 0, 0, 424, 0, 0 } } },
})
local mid = MotionMath.Sample(loop, 1.5).W[4]
assert(math.abs(((mid - 64) + 180) % 360 - 180) < 1e-3, "이음새에서 한 바퀴 되감음: " .. mid)

-- 3) 사람 관절 말고 다른 채널(슬라임 Body)도 이어 받는다
local slime = MotionMath.Compile({
	Duration = 1,
	Keys = { { t = 0, Body = { 10, -10, 10 } }, { t = 1, Root = { 0, 1, 0, 0, 0, 0 } } },
})
near(MotionMath.Sample(slime, 1).Body[2], -10, "Body 이어 받기")
near(MotionMath.Sample(slime, 0.5).Root[2], 0.5, "Root 보간")

-- 4) 무기 회전은 최단 호(slerp): 한 축만 돌면 선형과 같고, 180° 넘게 바뀌면 적힌 대로(칼 돌리기)
local function samp(w0, w1, t)
	return MotionMath.Sample(MotionMath.Compile({ Duration = 1, Keys = { { t = 0, W = w0 }, { t = 1, e = "linear", W = w1 } } }), t).W
end
near(samp({ 0, 0, 0, 0, 0, 0 }, { 0, 0, 0, 90, 0, 0 }, 0.5)[4], 45, "한 축 slerp")
near(samp({ 0, 0, 0, -120, 0, 0 }, { 0, 0, 0, -400, 0, 0 }, 0.5)[4], -260, "칼 돌리기는 오일러")
near(samp({ 0.2, 0, 0, 10, 0, 0 }, { 0.6, 0, 0, 10, 0, 0 }, 0.5)[1], 0.4, "무기 자리 보간")
-- 두 축이 함께 바뀌면: 결과 회전이 두 끝 사이 최단 호의 가운데(두 끝과 같은 각도만큼 떨어짐)
do
	local function R(v)
		local r = math.pi / 180
		local cx, sx, cy, sy, cz, sz = math.cos(v[4] * r), math.sin(v[4] * r), math.cos(v[5] * r), math.sin(v[5] * r), math.cos(v[6] * r), math.sin(v[6] * r)
		-- Rx·Ry·Rz 의 셋째 열(무기 +Z)과 둘째 열(+Y)
		return { sy, -sx * cy, cx * cy }, { -cy * sz, cx * cz - sx * sy * sz, sx * cz + cx * sy * sz }
	end
	local a, b = { 0, 0, 0, 20, -60, 30 }, { 0, 0, 0, 110, -5, -120 }
	local m = samp(a, b, 0.5)
	local function ang(p, q)
		local pz, py = R(p)
		local qz, qy = R(q)
		local d = (pz[1] * qz[1] + pz[2] * qz[2] + pz[3] * qz[3] + py[1] * qy[1] + py[2] * qy[2] + py[3] * qy[3]) / 2
		return d
	end
	near(ang(a, m), ang(m, b), "slerp 가운데")
	-- 짐벌(비틀기 90°) 끝에서도 회전이 맞는다
	local g0, g1 = { 0, 0, 0, -164, 90, 0 }, { 0, 0, 0, -70, 90, 0 }
	local gm = samp(g0, g1, 0.5)
	near(ang(g0, gm), ang(gm, g1), "짐벌 slerp 가운데")
end

-- 부드러운 되풀이(Smooth): 키를 그대로 지나되 키에서 멈추지 않고, 이음새(마지막 → 첫 키)도 이어진다
do
	local sm = MotionMath.Compile({
		Duration = 3,
		Loop = true,
		Smooth = true,
		Keys = { { t = 0, Torso = { 0, 0, 0 } }, { t = 1, Torso = { 10, 0, 0 } }, { t = 2, Torso = { 20, 0, 0 } } },
	})
	local function x(t)
		return MotionMath.Sample(sm, t).Torso[1]
	end
	near(x(1), 10, "Smooth 키 지남")
	near(x(3), x(0), "Smooth 한 바퀴")
	assert(x(1.01) - x(0.99) > 0.15, "Smooth 는 키에서 멈추지 않는다")
	assert(math.abs((x(3 - 1e-3) - x(3 - 2e-3)) - (x(1e-3) - x(0))) < 1e-2, "Smooth 이음새 속도 이어짐")
end

-- 숨은 윗팔·허벅지(2026-12-13, MotionMath 머리 주석). 실제 R6 관절로 맞춘 검사는 test_motion_import 에 있다
do
	local MM = MotionMath
	local Lu, Lt = MM.UPPER_ARM, MM.THIGH
	local function vnear(a, b, msg)
		for i = 1, #b do
			near(a[i], b[i], msg .. "[" .. i .. "]")
		end
	end
	-- 숨은 마디가 없으면 같은 표 그대로, 키에 없으면 채널도 안 생긴다(옛 모션 불변)
	local old = MM.Neutral()
	old.RArm = { 30, 10, 0 }
	assert(MM.Resolve(old) == old, "옛 자세는 Resolve 가 그대로 돌려줘야")
	local oc = MM.Compile({ Duration = 1, Keys = { { t = 0, RArm = { 10, 0, 0 } } } })
	assert(MM.Sample(oc, 0).RUp == nil and MM.Sample(oc, 0).RThigh == nil, "옛 모션에 숨은 마디가 생김")
	-- 윗팔·팔뚝 0: 팔뚝 위 가운데가 어깨점 아래 Lu. 7칸 = 옛 관절점(1,0.5,0)에서 민 자리 → (0, -0.5-Lu, 0)
	local p = MM.Neutral()
	p.RUp = { 0, 0, 0 }
	local r = MM.Resolve(p)
	assert(r.RUp == nil and #r.RArmQ == 7 and r.LArmQ == nil and r.Root[2] == 0, "오른팔만 풀림")
	vnear(r.RArmQ, { 0, -0.5 - Lu, 0, 0, 0, 0, 1 }, "곧게 매달린 팔뚝")
	-- 윗팔 앞 90, 팔뚝 0: 팔 전체 수평 앞. 팔뚝 가운데 = 어깨(1.5,0.5,0) + 앞(-z)으로 Lu + 1
	--   7칸 뜻: 가운데 = (1,0.5,0) + 자리 + 돌림·(0.5,-0.5,0)
	p.RUp = { 90, 0, 0 }
	r = MM.Resolve(p)
	local s = math.sqrt(0.5)
	vnear({ r.RArmQ[4], r.RArmQ[5], r.RArmQ[6], r.RArmQ[7] }, { s, 0, 0, s }, "윗팔이 팔뚝을 같이 돌림")
	-- 돌림(x 90)·(0.5,-0.5,0) = (0.5, 0, -0.5)
	vnear({ 1 + r.RArmQ[1] + 0.5, 0.5 + r.RArmQ[2], r.RArmQ[3] - 0.5 }, { 1.5, 0.5, -Lu - 1 }, "수평 앞 팔뚝 자리")
	-- 다리: 허벅지가 하나라도 있으면 두 다리 다 풀리고 몸이 Lt 올라간다. 종아리 가운데는 옛 다리 자리 그대로(발끝이 땅)
	local q = MM.Neutral()
	q.RThigh = { 0, 0, 0 }
	r = MM.Resolve(q)
	near(r.Root[2], Lt, "허벅지만큼 몸 올림")
	vnear(r.RLegQ, { 0, -Lt, 0, 0, 0, 0, 1 }, "오른 종아리")
	vnear(r.LLegQ, { 0, -Lt, 0, 0, 0, 0, 1 }, "왼 종아리(없는 허벅지 = 0)")
	-- 섞기: 옛 ↔ 새는 최종 자세로 이어진다(양 끝이 각자의 최종 자세, 몸 높이도 이어짐)
	local a = MM.Neutral()
	a.RArm = { 40, 0, 10 }
	local b = MM.Neutral()
	b.RUp, b.RArm, b.RThigh, b.RLeg = { 60, 0, 20 }, { 50, 0, 0 }, { 70, 0, 0 }, { -80, 0, 0 }
	local ra, rb = MM.Resolve(a), MM.Resolve(b)
	local function sameQ(x, y, msg)
		local sign = if x[4] * y[4] + x[5] * y[5] + x[6] * y[6] + x[7] * y[7] < 0 then -1 else 1
		for i = 1, 7 do
			assert(math.abs(x[i] - (if i >= 4 then y[i] * sign else y[i])) < 1e-3, msg .. " " .. i)
		end
	end
	local lo, hi = MM.Blend(a, b, 1e-6), MM.Blend(a, b, 1 - 1e-6)
	sameQ(lo.RArmQ, { 0, 0, 0, table.unpack(MM.ToQ("RArm", ra.RArm)) }, "섞기 시작 = 옛 팔")
	sameQ(hi.RArmQ, rb.RArmQ, "섞기 끝 = 새 팔")
	sameQ(hi.RLegQ, rb.RLegQ, "섞기 끝 = 새 다리")
	near(lo.Root[2], 0, "섞기 시작 몸 높이")
	near(hi.Root[2], Lt, "섞기 끝 몸 높이")
	assert(lo.RUp == nil and hi.RThigh == nil, "섞은 자세는 최종 채널만")
	-- 섞은 자세를 다시 옛/새 자세와 섞어도 된다(재생기 lastPose → 다음 동작)
	sameQ(MM.Blend(hi, a, 1 - 1e-6).RArmQ, { 0, 0, 0, table.unpack(MM.ToQ("RArm", a.RArm)) }, "다시 옛 팔로")
	-- 같은 숨은 마디끼리는 채널 값으로 섞는다(윗팔·팔뚝 각자, 가까운 쪽으로)
	local b2 = table.clone(b)
	b2.RUp = { 420, 0, 20 }
	near(MM.Blend(b, b2, 0.5).RUp[1], 60, "숨은 마디 한 바퀴 되감기 없음")
	near(MM.Blend(b, b2, 0.5).RArm[1], 50, "숨은 마디끼리 채널 섞기")
end

print("MotionMath 검사 통과")
