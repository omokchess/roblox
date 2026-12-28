# -*- coding: utf-8 -*-
"""abyss_scan.py — 심연에 베낄 것을 스튜디오에서 읽는다(2026-12-29 3판: "완벽하게 똑같이 복사하고, 건물 안에 인테리어만 안 하는거야").
밖에서 보이는 부품 전부(4 칸 이상) → abyss_out/parts.npz · 밖에서 보이는 틀(집 · 나무 · 소품, 5 칸 이상)의 이름과 자리 → 스튜디오에 폴더 목록으로 남기지 않고 abyss_flip.py 가 같은 규칙(HEAD)으로 다시 고른다.
집 안(BuildingDoor 의 방 상자 속) · 땅속(어느 쪽으로도 하늘이 안 보이는 것)은 뺀다.
  python tools/abyss_scan.py [세기 | 틀 | 받기]"""
import base64
import os

import numpy as np

from studio_run import Studio

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "abyss_out")
HEAD = """
local roots = { workspace.Schneereich }
for _, c in workspace.Surface:GetChildren() do if c.Name ~= "심연" then table.insert(roots, c) end end
local P = RaycastParams.new() P.FilterType, P.FilterDescendantsInstances, P.IgnoreWater = Enum.RaycastFilterType.Include, roots, true
local D = { Vector3.yAxis }
for i = 0, 5 do local a = i * math.pi / 3 + .2 table.insert(D, Vector3.new(math.cos(a), .75, math.sin(a)).Unit) end
local last = os.clock()
local function rest() if os.clock() - last > .3 then task.wait() last = os.clock() end end
local ROOM = {}
for _, d in game.CollectionService:GetTagged("BuildingDoor") do
	local s, c = d:GetAttribute("RoomSize"), d:GetAttribute("RoomCF")
	if s and typeof(c) == "CFrame" then table.insert(ROOM, { c, s / 2 + Vector3.one * .6, (s / 2).Magnitude }) end
end
local function indoor(cf, size)          -- 통째로 어느 방 안에 드나
	local p = cf.Position
	for _, r in ROOM do
		if (r[1].Position - p).Magnitude < r[3] + 2 then
			local q = r[1]:ToObjectSpace(cf)
			local h = size / 2
			local e = (q.RightVector * h.X):Abs() + (q.UpVector * h.Y):Abs() + (q.LookVector * h.Z):Abs()
			local d = q.Position:Abs() + e - r[2]
			if d.X < 0 and d.Y < 0 and d.Z < 0 then return true end
		end
	end
end
local function sky(o, d)                 -- 안 보이는 막이는 지나쳐서 하늘까지
	for _ = 1, 8 do
		local r = workspace:Raycast(o, d * 1400, P)
		if not r then return true end
		if r.Instance.Transparency < .5 then return false end
		o = r.Position + d * .1
	end
	return false
end
local function seen(cf, s)
	local e = (cf.RightVector * s.X):Abs() + (cf.UpVector * s.Y):Abs() + (cf.LookVector * s.Z):Abs()
	local c, t = cf.Position, e.Y / 2 + .3
	for i, q in { Vector3.zero, Vector3.new(.45, 0, .45), Vector3.new(-.45, 0, .45), Vector3.new(.45, 0, -.45), Vector3.new(-.45, 0, -.45) } do
		if sky(c + Vector3.new(q.X * e.X, t, q.Z * e.Z), Vector3.yAxis) then return true end
	end
	for i = 2, 7 do
		local d = D[i]
		if sky(c + Vector3.new(math.sign(d.X) * (e.X / 2 + .3), e.Y * .3, d.Z * e.Z * .45), d) or sky(c + Vector3.new(d.X * e.X * .45, e.Y * .3, math.sign(d.Z) * (e.Z / 2 + .3)), d) then return true end
	end
	return false
end
local LOW = -230                         -- 이보다 깊은 것(지하 던전 · 수렁)은 겉이 아니다
"""
PARTS = HEAD + """
local rows, mats, mid = {}, {}, {}
local all, skip = 0, { small = 0, clear = 0, low = 0, room = 0, hidden = 0 }
local KIND = { Block = 0, Cylinder = 1, Ball = 2, Wedge = 3, CornerWedge = 4 }
local buf = buffer.create(48 * 900000)
local n = 0
for _, root in roots do for _, p in root:QueryDescendants("BasePart") do
	if p:IsA("MeshPart") then continue end
	all += 1
	rest()
	local s, cf = p.Size, p.CFrame
	if p.Transparency >= .6 then skip.clear += 1 continue end
	if math.max(s.X, s.Y, s.Z) < 4 then skip.small += 1 continue end
	if cf.Y < LOW then skip.low += 1 continue end
	if indoor(cf, s) then skip.room += 1 continue end
	local hid = not seen(cf, s)        -- 숨은 부품도 싣는다: 다른 부품의 가려진 면을 지우는 데 쓴다
	if hid then skip.hidden += 1 end
	local k = if p:IsA("WedgePart") then 3 elseif p:IsA("CornerWedgePart") then 4 elseif p:IsA("Part") then KIND[p.Shape.Name] or 0 else 0
	local m = p.Material.Name
	if not mid[m] then table.insert(mats, m) mid[m] = #mats - 1 end
	local ax, th = cf:ToAxisAngle()
	local o = n * 48
	for i, v in { s.X, s.Y, s.Z, cf.X, cf.Y, cf.Z, ax.X, ax.Y, ax.Z, th } do buffer.writef32(buf, o + i * 4 - 4, v) end
	local c = p.Color
	buffer.writeu8(buf, o + 40, c.R * 255 + .5) buffer.writeu8(buf, o + 41, c.G * 255 + .5) buffer.writeu8(buf, o + 42, c.B * 255 + .5)
	buffer.writeu8(buf, o + 43, mid[m]) buffer.writeu8(buf, o + 44, k) buffer.writeu8(buf, o + 45, if hid then 1 else 0)
	n += 1
end end
_G.ABY, _G.ABYN = buf, n
_G.ABYR = string.format("%d %d %s %s", all, n, table.concat(mats, ","), game.HttpService:JSONEncode(skip))
return _G.ABYR
"""
MODELS = HEAD + """
local o, all, hid, room = {}, 0, 0, 0
for _, root in roots do for _, m in root:QueryDescendants("Model") do
	rest()
	if not m:FindFirstChildWhichIsA("MeshPart") then continue end
	all += 1
	local cf, s = m:GetBoundingBox()
	if cf.Y < LOW or math.max(s.X, s.Y, s.Z) < 5 then continue end
	if indoor(cf, s) then room += 1 continue end
	if not seen(cf, s) then hid += 1 continue end
	o[m.Name] = (o[m.Name] or 0) + 1
end end
local t, n, mp = {}, 0, 0
for k, v in o do table.insert(t, k .. ":" .. v) n += v end
table.sort(t)
return all .. " 보임 " .. n .. " 방 " .. room .. " 숨음 " .. hid .. " | " .. table.concat(t, " ")
"""
ROW = np.dtype([("s", "<f4", 3), ("p", "<f4", 3), ("ax", "<f4", 3), ("th", "<f4"), ("c", "u1", 3), ("m", "u1"), ("k", "u1"), ("hid", "u1"), ("_", "u1", 2)])

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    st = Studio()
    try:
        if "틀" in sys.argv:
            print(st.run(MODELS))
        else:
            r = st.run("return _G.ABYR" if "받기" in sys.argv else PARTS).strip().strip('"')        # 받기 = 방금 훑은 것을 다시 훑지 않고 받기만
            print(r)
            n, mats, step = int(r.split()[1]), r.split()[2].split(","), 1500                    # 답 하나는 글자 10만까지
            if "세기" not in sys.argv:
                raw = b"".join(base64.b64decode(st.run("local b = buffer.create(%d) buffer.copy(b, 0, _G.ABY, %d, %d) return buffer.tostring(game:GetService('EncodingService'):Base64Encode(b))" % (k * 48, i * 48, k * 48)).strip().strip('"')) for i in range(0, n, step) for k in (min(step, n - i),))
                a = np.frombuffer(raw, ROW)
                assert len(a) == n
                os.makedirs(OUT, exist_ok=True)
                np.savez(os.path.join(OUT, "parts.npz"), a=a, mats=np.array(mats))
    finally:
        st.close()
