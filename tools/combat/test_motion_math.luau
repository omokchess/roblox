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
	-- 길이 0 · 회전 0 = 옛 R6 서 있는 자리 그대로: 7칸 자리 0, 돌림 없음, 몸 올림 0
	local p = MM.Neutral()
	p.RUp = { 0, 0, 0 }
	local r = MM.Resolve(p)
	assert(r.RUp == nil and #r.RArmQ == 7 and r.LArmQ == nil and r.Root[2] == 0, "오른팔만 풀림")
	vnear(r.RArmQ, { 0, 0, 0, 0, 0, 0, 1 }, "길이 0 팔 = 옛 자리")
	p.RUp = { 0, 0, 0, 0 }
	vnear(MM.Resolve(p).RArmQ, { 0, 0, 0, 0, 0, 0, 1 }, "길이 0 명시")
	-- 길이 0 + 윗팔 회전 = 옛 규칙의 RArm 에 같은 회전(자리 0, 돌림이 팔 전체)
	p.RUp = { 90, 0, 0, 0 }
	r = MM.Resolve(p)
	local s = math.sqrt(0.5)
	vnear({ r.RArmQ[4], r.RArmQ[5], r.RArmQ[6], r.RArmQ[7] }, { s, 0, 0, s }, "윗팔이 팔뚝을 같이 돌림")
	-- 길이 L 이면 윗팔 방향으로 L 만큼 떨어진다: 길이 0 · 0.3 · 0.6 · 1 (회전 0 이면 아래, x 90 이면 앞(-z))
	for _, L in { 0, 0.3, 0.6, Lu } do
		p.RUp = { 0, 0, 0, L }
		vnear(MM.Resolve(p).RArmQ, { 0, -L, 0, 0, 0, 0, 1 }, "길이 " .. L .. " 팔")
		p.RUp = { 90, 0, 0, L }
		r = MM.Resolve(p)
		p.RUp = { 90, 0, 0, 0 }
		local r0 = MM.Resolve(p)
		vnear({ r.RArmQ[1] - r0.RArmQ[1], r.RArmQ[2] - r0.RArmQ[2], r.RArmQ[3] - r0.RArmQ[3] }, { 0, 0, -L }, "길이 " .. L .. " 윗팔 앞")
	end
	-- 다리: 허벅지가 하나라도 있으면 두 다리 다 풀리고, 몸이 큰 허벅지 길이만큼 올라간다(길이 0 이면 안 올라감)
	local q = MM.Neutral()
	q.RThigh = { 0, 0, 0 }
	r = MM.Resolve(q)
	near(r.Root[2], 0, "길이 0 이면 몸 올림 0")
	vnear(r.RLegQ, { 0, 0, 0, 0, 0, 0, 1 }, "길이 0 오른 다리 = 옛 자리")
	for _, L in { 0.3, 0.6, Lt } do
		q.RThigh = { 0, 0, 0, L }
		r = MM.Resolve(q)
		near(r.Root[2], L, "허벅지만큼 몸 올림 " .. L)
		vnear(r.RLegQ, { 0, -L, 0, 0, 0, 0, 1 }, "오른 종아리 " .. L)
		vnear(r.LLegQ, { 0, 0, 0, 0, 0, 0, 1 }, "왼 종아리(없는 허벅지 = 길이 0)")
	end
	-- 두 길이가 다르면 큰 쪽만큼 올라간다. RootQ 가 있어도 같다
	q.RThigh, q.LThigh = { 0, 0, 0, 0.2 }, { 0, 0, 0, 0.8 }
	near(MM.Resolve(q).Root[2], 0.8, "큰 쪽만큼 올림")
	q.RootQ = { 0, 1, 0, 0, 0, 0, 1 }
	near(MM.Resolve(q).RootQ[2], 1.8, "RootQ 올림")
	-- 컴파일: 3칸·4칸이 섞여 적혀도 숨은 마디는 4칸, 키 사이(0.3 → 1)와 Smooth 에서 길이도 보간
	local lc = MM.Compile({
		Duration = 1,
		Keys = { { t = 0, RUp = { 0, 0, 0 }, RThigh = { 0, 0, 0 } }, { t = 1, e = "linear", RUp = { 0, 0, 0, 1 }, RThigh = { 0, 0, 0, 0.5 } } },
	})
	local half = MM.Sample(lc, 0.5)
	near(#half.RUp, 4, "숨은 마디 4칸")
	near(half.RUp[4], 0.5, "길이 보간")
	near(MM.Sample(lc, 0.3).RUp[4], 0.3, "길이 0.3")
	near(MM.Resolve(half).Root[2], 0.25, "보간한 허벅지 길이로 몸 올림")
	local sc = MM.Compile({
		Duration = 2,
		Loop = true,
		Smooth = true,
		Keys = { { t = 0, RUp = { 0, 0, 0, 0 } }, { t = 1, RUp = { 0, 0, 0, 1 } } },
	})
	near(MM.Sample(sc, 1).RUp[4], 1, "Smooth 길이 키")
	assert(MM.Sample(sc, 0.5).RUp[4] > 0 and MM.Sample(sc, 0.5).RUp[4] < 1, "Smooth 길이 사이")
	-- 되풀이 마지막 → 첫 키 이음새에서도 길이를 감지 않는다(190 같은 큰 길이도 그대로)
	local wc = MM.Compile({ Duration = 2, Loop = true, Keys = { { t = 0, RUp = { 0, 0, 0, 0 } }, { t = 1, e = "linear", RUp = { 0, 0, 0, 200 } } } })
	near(MM.Sample(wc, 1.5).RUp[4], 100, "이음새 길이 선형")
	-- 섞기: 옛 ↔ 새는 최종 자세로 이어진다(양 끝이 각자의 최종 자세, 몸 높이도 이어짐)
	local a = MM.Neutral()
	a.RArm = { 40, 0, 10 }
	local b = MM.Neutral()
	b.RUp, b.RArm, b.RThigh, b.RLeg = { 60, 0, 20, 0.6 }, { 50, 0, 0 }, { 70, 0, 0, Lt }, { -80, 0, 0 }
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
	-- 숨은 마디끼리도 최종 자세로 섞는다: 표기만 다른 같은 돌림(60 = 420)은 돌지 않고 자리는 가운데(2026-12-24)
	local b2 = table.clone(b)
	b2.RUp = { 420, 0, 20, 0.2 }
	local mid, r1, r2 = MM.Blend(b, b2, 0.5).RArmQ, MM.Resolve(b).RArmQ, MM.Resolve(b2).RArmQ
	sameQ(mid, { (r1[1] + r2[1]) / 2, (r1[2] + r2[2]) / 2, (r1[3] + r2[3]) / 2, r1[4], r1[5], r1[6], r1[7] }, "숨은 마디끼리 섞기: 한 바퀴 되감기 없음 · 자리 가운데")
	-- 옛 ↔ 새(길이 0.6 윗팔): 섞는 중간 팔 자리가 두 끝 사이 직선이다
	near(MM.Blend(a, b, 0.5).RArmQ[2], MM.Resolve(b).RArmQ[2] / 2, "옛 ↔ 새 섞기 자리")
end

print("MotionMath 검사 통과")
