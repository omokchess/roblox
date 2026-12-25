# -*- coding: utf-8 -*-
"""chain_play.py — 진짜 파티 카드 전투에서 스킬을 연달아 써 자리·총 피해가 끊기지 않는지 잰다. (2026-12-25)
  python tools/combat/chain_play.py [카드 칸 "1,2,3"] [직업 Berserker] [찍을 폴더]
패가 맞게 나올 때까지 싸움을 다시 연다. 매 프레임 몸 자리(첫 자리에서 잰 거리)와 총 피해 글을 적는다."""
import base64, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio_run import Studio  # noqa: E402

slots, cls = (sys.argv[1:2] or ["1,2,3"])[0], (sys.argv[2:3] or ["Berserker"])[0]
out = (sys.argv[3:4] or [None])[0]
# Studio 의 실행 도구는 명령이 끝나면 캠을 시작할 때 상태로 되돌린다(전투 캠이 풀려 캐릭터를 따라다닌다) — 그래서 바로 끝내고 뒤에서 돈다
START = """_G.ChainLog = {}
task.spawn(function()
local RS = game:GetService("ReplicatedStorage")
local action, grid = RS:FindFirstChild("BattleAction", true), RS:FindFirstChild("GridAction", true)
local state = RS:FindFirstChild("GridState", true)
local want, last = {%s}, nil
local con = state.OnClientEvent:Connect(function(s) last = s end)
local units = { { ClassId = "%s", X = 3, Y = 1, Cards = {} } }
for i, id in { "Pulsar", "WallPilgrim", "Musician", "Quasar" } do
	if #units < 4 and id ~= units[1].ClassId then table.insert(units, { ClassId = id, X = 4, Y = #units, Cards = {} }) end
end
local tries, keys = 0, nil
repeat
	tries += 1
	last = nil
	action:FireServer({ Kind = "StartParty", Party = { Units = units }, Config = { Enemies = { "Slime", "Slime", "Slime" }, Cells = { { 1, 1 }, { 1, 2 }, { 1, 3 } }, HealthScale = 50, PowerScale = 0 } })
	local t = os.clock()
	repeat task.wait() until (last and last.Party and last.Party.Cards) or os.clock() - t > 2
	local c = last and last.Party and last.Party.Cards
	if c then
		keys = {}
		for i, slot in want do
			for _, card in c.Hand do if card.Unit == "player" and card.Slot == slot then keys[i] = card.Key break end end
			if not keys[i] then keys = nil break end
		end
	end
	task.wait(.15)
until keys or tries >= 25
con:Disconnect()
if not keys then table.insert(_G.ChainLog, "패가 안 나옴 " .. tries) return end
task.wait(1)
for _, k in keys do grid:FireServer({ Kind = "PlayCard", Key = k }) task.wait(.2) end
local P = game.Players.LocalPlayer
local root = P.Character.HumanoidRootPart
local gui
for _, d in P.PlayerGui:GetDescendants() do if d.Name == "DamageTotal" then gui = d end end
local log, home, t0, prev = _G.ChainLog, root.Position, os.clock(), ""
local eye = workspace.CurrentCamera.CFrame.Position
table.insert(log, "시작할 때 캠 " .. workspace.CurrentCamera.CameraType.Name .. " · 연 횟수 " .. tries)
local seen = 0
state.OnClientEvent:Connect(function(s)
	if not s then return end
	for _, ev in s.Events or {} do
		if ev.Seq > seen then
			seen = ev.Seq
			local hits = {}
			for _, list in ev.Hits or {} do for _, h in list do table.insert(hits, h.Id .. ":" .. tostring(h.Damage)) end end
			table.insert(log, string.format("%%.2f 사건 %%s %%s %%s [%%s]", os.clock() - t0, ev.Kind, tostring(ev.Actor), tostring(ev.SkillId), table.concat(hits, ",")))
		end
	end
	if s.Party and s.Party.Cards then
		local names = {}
		for _, x in s.Party.Cards.Actions do table.insert(names, tostring(x.SkillId)) end
		table.insert(log, string.format("%%.2f 넣은 것 %%s", os.clock() - t0, table.concat(names, ",")))
	end
end)
workspace.CurrentCamera:GetPropertyChangedSignal("CameraType"):Connect(function() table.insert(log, string.format("%%.2f 캠 → %%s", os.clock() - t0, workspace.CurrentCamera.CameraType.Name)) end)
grid:FireServer({ Kind = "BeginTurn" })
local c2
c2 = game:GetService("RunService").Heartbeat:Connect(function()
	local t = os.clock() - t0
	if t > 7 then c2:Disconnect() table.insert(log, "끝") return end
	if not gui then for _, d in P.PlayerGui:GetDescendants() do if d.Name == "DamageTotal" then gui = d end end end
	local text = "-"
	if gui and gui.Visible then
		local bits = {}
		for _, d in gui.Words:GetChildren() do if d:IsA("TextLabel") then table.insert(bits, d.Text) end end
		text = table.concat(bits, "/")
	end
	-- 전투 캠은 고정이다: 풀렸거나(Scriptable 아님) 움직였으면 적는다
	local cam = workspace.CurrentCamera
	local cams = if cam.CameraType ~= Enum.CameraType.Scriptable then "캠 풀림 " .. cam.CameraType.Name elseif (cam.CFrame.Position - eye).Magnitude > 1 then "캠 움직임" else "캠 고정"
	local line = string.format("%%.1f | %%s | %%s", (root.Position - home).Magnitude, text, cams)
	if line ~= prev then prev = line table.insert(log, string.format("%%.2f | ", t) .. line) end
end)
end)
return 1""" % (slots, cls)
st = Studio()
try:
    st.tool("start_stop_play", is_start=True)
    try:
        time.sleep(9)
        print(st.run(START, "Client")[:300])
        t0, n = time.time(), 0
        while time.time() - t0 < 20:
            if out:
                os.makedirs(out, exist_ok=True)
                for c in st.tool("screen_capture", capture_id="ScreenCapture_1", datamodel_type="Client"):
                    if c["type"] == "image":
                        n += 1
                        open(os.path.join(out, "%02d_%.1f.png" % (n, time.time() - t0)), "wb").write(base64.b64decode(c["data"]))
            else:
                time.sleep(20)
        print(st.run("return table.concat(_G.ChainLog, '\\n')", "Client"))
        log = "".join(c.get("text", "") for c in st.tool("get_console_output"))
        print("\n".join(l for l in log.splitlines() if "attempt" in l or "오류" in l)[:900] or "오류 없음")
    finally:
        st.tool("start_stop_play", is_start=False)
finally:
    st.close()
