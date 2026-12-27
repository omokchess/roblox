# -*- coding: utf-8 -*-
"""sanc_tower.py — 새 탑 꼭대기에서 도는 것: 푸른 코어 · 부서진 돌고리 셋 · 벽 조각 열넷(2026-12-28). 탑 몸통은 sanc_dress.tower 가 놓는다.

  python tools/sanc_tower.py      Surface.탑의성역3.탑빛 을 새로 세운다(geo_studio push 와 상관없이 남는다). 틀을 새로 가져왔으면 push 보다 먼저 돌린다(먼 거리 정밀도를 틀에 건다). 코어는 옛 성역 보관분에서 베낀다"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio_run  # noqa: E402

# (틀, 도는 반지름, 도는 빠르기, 처음 각, 기울기, 제자리 돌기). 값이 모두 + 라 잔해는 다 한쪽으로 돌고, 코어만 거꾸로 돈다(2026-12-28 사용자)
ORBIT = [("Ring_A", 0, 0, 0, .5, .16), ("Ring_B", 0, 0, 0, -.62, .11), ("Ring_C", 0, 0, 0, .3, .07), ("Swirl", 0, 0, 0, 0, .05),
         ("Chunk_A", 26, .11, .3, .5, .12), ("Chunk_B", 30, .10, 1.9, .5, .15), ("Chunk_C", 27, .12, 3.6, .5, .10), ("Chunk_B", 33, .10, 5.0, .5, .14),
         ("Chunk_A", 88, .06, .4, .22, .05), ("Chunk_C", 94, .055, 1.3, .22, .06), ("Chunk_B", 84, .062, 2.2, .22, .08), ("Chunk_A", 98, .052, 3.3, .22, .05), ("Chunk_C", 90, .06, 4.1, .22, .06), ("Chunk_B", 96, .055, 5.3, .22, .07),
         ("Chunk_C", 62, .08, .9, -.6, .07), ("Chunk_A", 65, .075, 2.6, -.6, .06), ("Chunk_B", 63, .08, 4.4, -.6, .08)]
SPIN = """-- 탑 꼭대기: 귀퉁이로 선 코어와, 그 둘레를 거꾸로 도는 잔해. 플레이 때만 돈다 (tools/sanc_tower.py 가 넣었다)
local root = script.Parent
local core, shell, orbit = root:WaitForChild("Core"), root:WaitForChild("CoreShell"), root:WaitForChild("Orbit")
local at, stand = CFrame.new(core.Position), core.CFrame.Rotation
local list = {}
for _, p in orbit:GetChildren() do
	list[#list + 1] = { p, p:GetAttribute("R"), p:GetAttribute("S"), p:GetAttribute("P"), p:GetAttribute("T"), p:GetAttribute("SP") }
end
game:GetService("RunService").Heartbeat:Connect(function()
	local t = workspace:GetServerTimeNow() % 100000
	core.CFrame = at * CFrame.Angles(0, t * .5, 0) * stand
	shell.CFrame = at * CFrame.Angles(0, t * .3, 0) * stand
	for _, e in list do
		local p, r, s, a, tilt, w = table.unpack(e)
		if r == 0 then                                               -- 고리 · 잔돌 소용돌이: 기운 채로 제 둘레를 돈다
			p:PivotTo(at * CFrame.Angles(0, -t * w * .4, 0) * CFrame.Angles(tilt, 0, 0) * CFrame.Angles(0, -t * w, 0))
		else
			a += t * s
			p:PivotTo(at * CFrame.new(CFrame.Angles(tilt, 0, 0) * Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)) * CFrame.Angles(t * w * .3, -t * w, 0))
		end
	end
end)
"""
CODE = """
local SS, top = game:GetService("ServerStorage"), workspace.Surface["탑의성역3"]
local old = SS["탑의성역_옛것_20261228"]["Ruins2_탑의성역"].Tower
if top:FindFirstChild("탑빛") then top["탑빛"]:Destroy() end
local f = Instance.new("Folder") f.Name = "탑빛"
local at = CFrame.new(415.5, 728, -1482.5)            -- models/sanc_tower_kit.py 의 CORE
for _, m in SS.RomanKit:GetChildren() do                             -- 멀리서도 모양이 뭉개지지 않게(탑만)
	if m.Name:sub(1, 5) == "V_Tw_" then for _, p in m:GetDescendants() do if p:IsA("MeshPart") then p.RenderFidelity = Enum.RenderFidelity.Precise end end end
end
for _, n in { "Core", "CoreShell" } do local c = old[n]:Clone() c.Size *= 1.3 c.CFrame = at * CFrame.fromAxisAngle(Vector3.new(-1, 0, 1).Unit, math.acos(1 / math.sqrt(3))) c.Parent = f end
for _, l in f.Core:GetDescendants() do if l:IsA("Light") then l.Range, l.Brightness = 60, 2.6 end end
local o = Instance.new("Folder") o.Name = "Orbit" o.Parent = f
for i, r in game:GetService("HttpService"):JSONDecode(%s) do
	local src = SS.RomanKit["V_Tw_" .. r[1]]
	local m = Instance.new("Model") m.Name = r[1] .. i
	for _, p in src:GetDescendants() do if p:IsA("BasePart") and p.Transparency < 1 then local q = p:Clone() q.Anchored, q.CanCollide, q.CanQuery, q.CanTouch = true, false, false, false q.Parent = m end end
	m.WorldPivot = src:GetPivot()                                    -- 고리는 틀의 원점(고리 가운데)으로 돈다
	for k, v in { R = r[2], S = r[3], P = r[4], T = r[5], SP = r[6] } do m:SetAttribute(k, v) end
	local a = r[4]
	m:PivotTo(CFrame.new(at.Position + CFrame.Angles(r[5], 0, 0) * Vector3.new(math.cos(a) * r[2], 0, math.sin(a) * r[2])) * (r[2] == 0 and CFrame.Angles(r[5], 0, 0) or CFrame.Angles(i * .9, i * 1.7, i * .4)))
	m.Parent = o
end
local s = Instance.new("Script") s.Name = "Spin" s.Source = %s s.Parent = f
f.Parent = top
local lo, hi = o:FindFirstChild("Ring_C3"):GetBoundingBox()
return #o:GetChildren() .. " 조각 · 고리 가운데 " .. tostring(lo.Position) .. " · 크기 " .. tostring(hi)
"""
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    st = studio_run.Studio()
    try:
        print(st.run(CODE % (studio_run.quote(json.dumps(ORBIT)), studio_run.quote(SPIN))))
        print(st.run("local m=game.ServerStorage.RomanKit['V_Tw_Ring_A'] return m.ClassName..' '..tostring(m:GetPivot())"))
    finally:
        st.close()
