# -*- coding: utf-8 -*-
"""walk_play.py — 플레이로 들어가 정해 둔 길을 진짜로 걸어 본다(계단·다리·굴이 막히지 않았나).  python tools/walk_play.py 숲 [길 이름 …]
길 = (이름, [(p, q[, 높이]) …]) 설계 좌표. 첫 자리에 세우고 다음 자리마다 걸어가 6 스터드 안에 닿는지 본다"""
import json
import sys
import time

import continent
import green_plan as GP
from studio_run import Studio

WALKS = {"숲": [
    ("뿌리 길", [(388, 1510, 24), (388, 1303, 82), (212, 1302, 136), (212, 1370, 153), (238, 1370, 153), (240, 1476, 153), (275, 1482, 153)]),
    ("다리 여관-대장", [(275, 1486, 154), (275, 1746, 178), (256, 1752, 178), (256, 1852, 178), (338, 1856, 178)]),
    ("다리 대장-길드", [(338, 1856, 179), (487, 2024, 228), (590, 2024, 228)]),
    ("다리 길드-왕관", [(590, 2024, 229), (640, 1806, 258), (720, 1800, 258), (720, 1672, 258), (648, 1670, 258)]),
    ("다리 왕관-장터", [(648, 1672, 259), (648, 1396, 198), (560, 1390, 198), (548, 1336, 198)]),
    ("다리 장터-여관", [(548, 1336, 199), (360, 1390, 153)]),
    ("몸통 속", [(1462, 1255, 10), (1590, 1268, 11), (1650, 1268, 11), (1664, 1238, 11), (1712, 1238, 11), (1730, 1270, 11), (1780, 1270, 11), (1836, 1238, 11), (1890, 1238, 11), (1900, 1270, 11), (2290, 1270, 145), (2320, 1268, 147), (2320, 1240, 147), (2240, 1240, 147), (2000, 1255, 147)]),
    ("몸통 가로지르기", [(2125, 1400, 9), (2123, 1310, 10), (2123, 1255, 11), (2123, 1200, 10), (2125, 1130, 9)]),
    ("몸통 동쪽", [(2123, 1240, 11), (2180, 1254, 11), (2226, 1254, 11), (2300, 1240, 11), (2362, 1240, 11), (2390, 1268, 11), (2470, 1268, 11), (2560, 1255, 11)]),
    ("맥동", [(1200, 356, 29), (1200, 285, 13), (1070, 260, 13), (1070, 107, 13), (1096, 107, 13), (1240, 107, -35), (1280, 150, -35), (1200, 170, -35), (1110, 210, -35)]),
    ("도서관", [(1550, 2430, 29), (1520, 2470, 29), (1520, 2570, 29), (1466, 2573, 29), (1376, 2573, 59), (1374, 2807, 59), (1390, 2807, 59), (1390, 2794, 59), (1498, 2794, 89), (1498, 2807, 89), (1566, 2807, 89), (1566, 2590, 89)]),
    ("서문에서 하이우드", [(20, 1800, 23), (160, 1620, 23), (470, 1556, 23), (720, 1536, 23), (880, 1640, 23), (1100, 1600, 17)]),
    ("포구 길", [(2160, 1420, 9), (2160, 1660, 17), (2300, 1760, 17), (2500, 1800, 17), (2500, 1900, 31), (2500, 2220, 31), (2830, 2220, 31)]),
    ("솔르헨 길", [(1240, 1880, 17), (1500, 1880, 17), (1500, 2140, 17), (1550, 2300, 17), (1550, 2440, 29), (1780, 2470, 29), (1800, 2600, 29), (1800, 2900, 29)]),
], "설원": [(n, [(p, q, GP.ground(GP.SNOW, p, q)[0] + 1) for p, q in pts]) for n, _, pts in GP.SNOW["roads"]]}                   # 설원은 길 표 그대로 걷는다
CODE = """local P = game.Players.LocalPlayer local r, h = P.Character.HumanoidRootPart, P.Character.Humanoid
for _, g in P.PlayerGui:GetChildren() do if g:IsA("ScreenGui") then g.Enabled = false end end
local w = game:GetService("HttpService"):JSONDecode(%s)
r.CFrame = CFrame.new(w[1][1], w[1][2] + 3, w[1][3]) task.wait(1)
local rs = game:GetService("RunService")
for i = 2, #w do
	local g, t, best, still = Vector3.new(w[i][1], 0, w[i][3]), os.clock(), 1e9, 0
	while true do
		h.WalkSpeed = 60
		local d = g - Vector3.new(r.Position.X, 0, r.Position.Z)
		if d.Magnitude < 5 then break end
		h:Move(d.Unit) rs.RenderStepped:Wait()
		if d.Magnitude < best - 1 then best, still = d.Magnitude, os.clock() end
		if still > 0 and os.clock() - still > 2.5 or os.clock() - t > 90 then
			return string.format("X %%d번째로 가다 막힘 %%s (남은 %%.0f)", i, tostring(r.Position), d.Magnitude)
		end
	end
	if type(w[i][2]) == "number" and math.abs(r.Position.Y - w[i][2]) > 7 then return string.format("X %%d번째 높이 다름 %%s (바라던 %%.0f)", i, tostring(r.Position), w[i][2]) end
end
return "O " .. tostring(r.Position)"""

name, only = sys.argv[1], sys.argv[2:]
if name == "이음땅":                                                                          # 이어 주는 땅: 길 표 그대로, 지역에 닿는 끝은 40 더 들어가 본다
    import land_build
    R, ax, az = land_build.raster().r, 0, 0

    def reach(a, b):
        l = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
        p = (a[0] + (a[0] - b[0]) / l * 40, a[1] + (a[1] - b[1]) / l * 40, a[2] + 1)
        return [p] if R[int((p[0] + 4000) // 20), int((p[1] + 5000) // 20)] else []
    WALKS[name] = [(n, reach(p[0], p[1]) + [(x, z, y + 1) for x, z, y in p] + [(x, z, None) for x, z, _ in reach(p[-1], p[-2])]) for n, _, p in land_build.L.ROADS]
else:
    ax, az = {"평원": GP.PLAIN, "숲": GP.WOOD, "설원": GP.SNOW}[name]["at"]
    ax, az = ax + continent.OFF[name][0], az + continent.OFF[name][1]                         # 대륙 자리
st, bad = Studio(), 0
try:
    st.play()
    for n, pts in WALKS[name]:
        if only and n not in only:
            continue
        W = [(ax + p, y, az + q) for p, q, y in pts]
        st.run("game.Players:GetPlayers()[1].Character:PivotTo(CFrame.new(%f, %f, %f)) task.wait(2.5)" % (W[0][0], W[0][1] + 2, W[0][2]), "Server")
        t = time.time()
        r = st.run(CODE % ("[==[" + json.dumps(W) + "]==]"), "Client").strip()
        bad += r[0] != "O"
        print(n, r, "→ 설계도 좌표는 x - %d, z - %d" % (ax, az) if r[0] != "O" else "", "%.0f초" % (time.time() - t), flush=True)
finally:
    st.tool("start_stop_play", is_start=False)
    st.close()
sys.exit(bad > 0)
