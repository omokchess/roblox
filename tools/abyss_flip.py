# -*- coding: utf-8 -*-
"""abyss_flip.py — 심연 전경(2026-12-28): 스튜디오의 진짜 대륙을 그대로 위아래로 뒤집어 관측실 창밖에 매단다 → Surface.심연
사용자: "대륙 전체를 뒤집어서 역전시켜놓은 듯한 형태" · "대륙화 시킨 다음에 뒤집어서 색감 어둡게 한 다음에 하자". x · z 는 그대로, 높이만 y → TOP - y.
창에서 보이는 것만 만든다: 작아서 안 보이는 것(ANG 보다 작게 보임)과 앞에 가린 것은 뺀다. 먼 땅은 밑판(CELL)이 받친다.
  python tools/abyss_flip.py        대륙을 고친 뒤 다시 돌리면 새 모습으로 바뀐다(1분쯤). 어둠 상자 · 고리 신전은 mire_abyss.py(늪지대3/심연)"""
import sys

import mire_abyss as A
from studio_run import Studio

CODE = """
local TOP, EYE, ANG, CELL, SOUTH = %f, { Vector3.new(712, %f, 2146), Vector3.new(625, %f, 2146), Vector3.new(799, %f, 2146) }, .006, 80, 2150
local roots = { workspace.Schneereich }
for _, c in workspace.Surface:GetChildren() do if c.Name ~= "심연" then table.insert(roots, c) end end
local old = workspace.Surface:FindFirstChild("심연") if old then old:Destroy() end
local top = Instance.new("Folder") top.Name = "심연"
local last = os.clock()
local function rest() if os.clock() - last > .2 then task.wait() last = os.clock() end end
local V = Color3.fromRGB(58, 44, 92)
local function dark(c, neon)
	local h, s, v = c:ToHSV()
	if neon then return Color3.fromHSV(.74, .55, math.clamp(v, .5, .95)) end                      -- 등불 · 용암 · 수정은 모두 보랏빛으로
	return Color3.fromHSV(h, s * .85, v * .8):Lerp(V, .3)
end
local n, m = 0, nil
local function put(p)
	if n %% 4000 == 0 then m = Instance.new("Model") m.Name, m.ModelStreamingMode, m.Parent = "대륙", Enum.ModelStreamingMode.Persistent, top end
	n += 1
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow, p.Locked = true, false, false, false, false, true
	p.Parent = m
end
local P = RaycastParams.new() P.FilterType, P.FilterDescendantsInstances, P.IgnoreWater = Enum.RaycastFilterType.Include, roots, true
-- 1. 창에서 한눈에 들어오는 크기인 것
local cand = {}
for _, root in roots do
	for _, p in root:QueryDescendants("BasePart") do
		local s, c = p.Size, p.Position
		if p.Transparency < .9 and c.Z < SOUTH and c.Y + s.Y / 2 > .5 and p.Name ~= "밑바위" then
			local big = math.max(s.X, s.Y, s.Z)
			local mid = s.X + s.Y + s.Z - big - math.min(s.X, s.Y, s.Z)
			if mid / math.max(60, (c - EYE[1]).Magnitude - big / 2) > ANG then table.insert(cand, p) end
		end
	end
end
-- 2. 앞에 가려 한 점도 안 보이는 것은 뺀다
local AT = { Vector3.new(0, 0, 0) }
for _, x in { -.9, .9 } do for _, y in { -.9, .9 } do for _, z in { -.9, .9 } do table.insert(AT, Vector3.new(x, y, z)) end end end
for _, a in { Vector3.xAxis, Vector3.yAxis, Vector3.zAxis } do table.insert(AT, a * .98) table.insert(AT, a * -.98) end
local function seen(p)
	if not p.CanQuery then return true end
	local h, cf = p.Size / 2, p.CFrame
	for _, a in AT do
		local w = cf * (h * a)
		if w.Y > 0 then
			for _, e in EYE do
				local r = workspace:Raycast(e, (w - e) * 1.02, P)
				if not r or r.Instance == p or (r.Position - e).Magnitude > (w - e).Magnitude - 2 then return true end
			end
		end
	end
	return false
end
local flipM = CFrame.Angles(math.pi, 0, 0)
for _, p in cand do
	rest()
	if seen(p) then
		local q
		local x, y, z, a, b, c, d, e, f, g, h, i = p.CFrame:GetComponents()
		if p:IsA("MeshPart") then
			q = p:Clone()
			for _, k in q:GetChildren() do k:Destroy() end
			for _, t in q:GetTags() do q:RemoveTag(t) end
			for k in q:GetAttributes() do q:SetAttribute(k, nil) end
			q.CFrame = CFrame.new(x, TOP - y, z) * flipM * p.CFrame.Rotation                          -- 메시는 거울상이 안 되니 반 바퀴 뒤집는다
		else
			q = Instance.new("Part")
			q.Shape, q.Size, q.Material, q.Transparency = p.Shape, p.Size, p.Material, p.Transparency
			q.TopSurface, q.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
			q.CFrame = CFrame.new(x, TOP - y, z, a, -b, c, -d, e, -f, g, -h, i)
		end
		q.Name, q.Color, q.MaterialVariant = "심연 " .. p.Name, dark(p.Color, p.Material == Enum.Material.Neon), p.MaterialVariant
		put(q)
	end
end
local parts = n
-- 3. 먼 땅의 밑판: 작은 땅 조각을 뺀 구멍으로 바다가 비치지 않게
local function ground(x, z)
	local at = Vector3.new(x, 1100, z)
	for _ = 1, 16 do
		local r = workspace:Raycast(at, Vector3.new(0, -1600, 0), P)
		if not r then return end
		if r.Normal.Y > .7 and r.Instance.Size.X > 12 and r.Instance.Size.Z > 12 and r.Position.Y < 140 then return r.Position.Y, r.Instance end
		at = r.Position - Vector3.new(0, .3, 0)
	end
end
for z = -5000, SOUTH - CELL, CELL do
	local run
	local function flush()
		if run then
			local q = Instance.new("Part")
			q.Size = Vector3.new(run.b - run.a, 24, CELL)
			q.CFrame = CFrame.new((run.a + run.b) / 2, TOP - run.y + 12, z + CELL / 2)
			q.Name, q.Color, q.Material = "심연 밑판", run.c, Enum.Material.Slate
			put(q)
			run = nil
		end
	end
	for x = -4000, 4000 - CELL, CELL do
		rest()
		local lo, who, hit, deep = 1e9, nil, 0, false
		for _, d in { { .1, .1 }, { .9, .1 }, { .5, .5 }, { .1, .9 }, { .9, .9 } } do
			local y, i = ground(x + CELL * d[1], z + CELL * d[2])
			if y and y < -20 then y = 6 deep = true end                                             -- 협곡 · 구덩이: 속이 안 보이는 어두운 바닥으로
			if y and y > 1 then hit += 1 if y < lo then lo, who = y, i end end
		end
		if hit == 5 then
			local y, c = math.floor(lo / 4) * 4 - 1.5, dark(who.Color)
			if deep then c = c:Lerp(Color3.new(0, 0, 0), .5) end
			if run and run.y == y and run.c == c then run.b = x + CELL else flush() run = { a = x, b = x + CELL, y = y, c = c } end
		else
			flush()
		end
	end
	flush()
end
top.Parent = workspace.Surface
return string.format("볼 만한 것 %%d → 보이는 것 %%d · 밑판 %%d", #cand, parts, n - parts)
"""

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    st, eye = Studio(), A.TOP + 2288
    try:
        print(st.run(CODE % (A.TOP, eye, eye, eye)))
    finally:
        st.close()
