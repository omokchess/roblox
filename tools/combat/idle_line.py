# -*- coding: utf-8 -*-
"""idle_line.py — 여러 직업의 대기를 한 줄로 세워 플레이에서 찍는다(내 것과 사용자 모션을 나란히). (2026-12-25)
  python tools/combat/idle_line.py <폴더> <직업[:무기]> …      예: Berserker:WarOrder Berserker:WarRiot AzureBlade Quasar Duelist
각 직업을 게임 옆(전투 카메라)·앞 3/4·정면·뒤에서 찍어 z_view.jpg 한 장으로 묶는다."""
import base64, io, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw  # noqa: E402
from studio_run import Studio  # noqa: E402

out, who = sys.argv[1], [w.partition(":")[::2] for w in sys.argv[2:]]
os.makedirs(out, exist_ok=True)
Y, GAP = 900, 14
MAKE = """local P = game.Players.LocalPlayer
local ch = P.Character
local mod
for _, d in P.PlayerScripts:GetDescendants() do if d.Name == "CombatDirector" and d:IsA("ModuleScript") then mod = d end end
local D = require(mod)
local W = require(game.ReplicatedStorage:FindFirstChild("WeaponDefinitions", true))
local f = Instance.new("Folder") f.Name = "IdleLine" f.Parent = workspace
local fl = Instance.new("Part") fl.Anchored, fl.Size, fl.Position, fl.Color, fl.Material = true, Vector3.new(400, 1, 60), Vector3.new(0, %d - .5, 0), Color3.fromRGB(120, 118, 110), Enum.Material.Slate fl.Parent = f
ch.Archivable = true
local dir = D.new()
for i, w in {%s} do
	local c = ch:Clone()
	for _, s in c:GetDescendants() do if s:IsA("LuaSourceContainer") then s:Destroy() end end
	c.Name = "L" .. i c.Parent = f
	c.HumanoidRootPart.Anchored = true
	local home = CFrame.lookAt(Vector3.new(i * %d, %d + 3.4, 0), Vector3.new(i * %d + 1, %d + 3.4, 0))
	c:PivotTo(home)
	dir:AddHumanoid("L" .. i, c, w[1], home, if w[2] ~= "" then w[2] else W.ForClass(w[1]).Id)
	dir:SetHome("L" .. i, home, true)
end
_G.IdleDir = dir
return "ok" """ % (Y, ", ".join('{"%s", "%s"}' % (a, b) for a, b in who), GAP, Y, GAP, Y)
st = Studio()
shots = {}


def snap(i, off, look=(0, 2.9, 0)):
    x = (i + 1) * GAP
    for c in st.tool("screen_capture", capture_id="ScreenCapture_1", datamodel_type="Client", camera_position=[x + off[0], Y + off[1], off[2]], look_at_position=[x + look[0], Y + look[1], look[2]]):
        if c["type"] == "image":
            m = Image.open(io.BytesIO(base64.b64decode(c["data"]))).convert("RGB")
            w, h = m.size
            return m.crop((w // 2 - h // 2, 0, w // 2 + h // 2, h)).resize((420, 420))


try:
    st.tool("start_stop_play", is_start=True)
    try:
        time.sleep(9)
        print(st.run(MAKE, "Client")[:300])
        time.sleep(2)
        VIEW = [(0, 6.5, 8), (6, 4, 6), (8.5, 3.4, 0), (-6, 5, 5)]  # 게임 옆 위 · 앞 3/4 · 정면 · 뒤 3/4
        A = Image.new("RGB", (420 * len(VIEW), 420 * len(who)))
        for i, w in enumerate(who):
            for k, v in enumerate(VIEW):
                m = snap(i, v)
                A.paste(m, (k * 420, i * 420))
                ImageDraw.Draw(A).text((k * 420 + 8, i * 420 + 8), "%s %s" % w, fill=(255, 255, 0))
        A.save(os.path.join(out, "z_view.jpg"), quality=90)
        print("오류:", "\n".join(l for l in "".join(c.get("text", "") for c in st.tool("get_console_output")).splitlines() if "Combat" in l or "attempt" in l)[:900])
    finally:
        st.tool("start_stop_play", is_start=False)
finally:
    st.close()
