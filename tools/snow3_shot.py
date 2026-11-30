# -*- coding: utf-8 -*-
"""snow3_shot.py — 스튜디오 편집 카메라를 1인칭 자리에 놓는다(비평가용 사진). 2026-11-30 총괄.

python tools/snow3_shot.py B <건물> lx lz yaw [pitch] [시작높이]
    건물 기준 (lx, lz) 에서 바닥을 찾아(피벗 y + 시작높이(기본 6) 에서 아래로, 충돌하는 부품만) 눈높이 4.5 에 놓고
    건물 기준 yaw(0 = 건물 앞 -Z, 90 = 건물 왼쪽) 를 본다. pitch 는 도(위 +).
python tools/snow3_shot.py W ex ey ez tx ty tz        월드 좌표 그대로
python tools/snow3_shot.py free                       카메라를 Fixed 로 되돌림
카메라는 다음 부름까지 그대로 둔다(120초 뒤 저절로 Fixed). 보고 /shotack 이 오면 돌아온다.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECV = os.environ.get("RECV_DIR", r"C:\Users\hhksh\AppData\Local\Temp\claude\b0147d3e513e77ed\4742eaf9-dfe8-480f-bb11-850642c4485c\scratchpad\recv")
JOB = os.path.join(ROOT, "tools", "swamp", "_shot.luau")

LUA = r'''
local HS = game:GetService("HttpService")
local cam = workspace.CurrentCamera
local MODE, A = %s, { %s }
local town = workspace.Schneereich["마을"]
local function findB(name)
	local b = town.Town3["건물"]:FindFirstChild(name)
	if b then return b end
	for _, d in ipairs(town:GetChildren()) do
		local m = d:FindFirstChild(name)
		if m and m:IsA("Model") then return m end
	end
end
local function floorAt(p, depth)
	local rp = RaycastParams.new()
	rp.FilterType = Enum.RaycastFilterType.Exclude
	local ex = {}
	for _ = 1, 30 do
		rp.FilterDescendantsInstances = ex
		local h = workspace:Raycast(p, Vector3.new(0, -depth, 0), rp)
		if not h then return nil end
		if h.Instance.CanCollide then return h.Position.Y end
		table.insert(ex, h.Instance)
	end
end
local msg
if MODE == "free" then
	_G.ShotToken = nil
	cam.CameraType = Enum.CameraType.Fixed
	msg = "free"
else
	local eye, look
	if MODE == "W" then
		eye, look = Vector3.new(A[1], A[2], A[3]), Vector3.new(A[4], A[5], A[6])
	elseif MODE == "C" then
		-- 가구 가까이: 그 층 바닥에 선 충돌 상자(높이 1.5~7, 긴 변 14 이하) 중 k 번째로 큰 것을 건물 가운데 쪽 3 스터드에서 본다
		local b = assert(findB(A[1]), "건물 없음 " .. tostring(A[1]))
		local pv = b:GetPivot()
		local cp = pv * CFrame.new(A[3] or 0, A[5] or 6, A[4] or 0)
		local fy0 = floorAt(cp.Position, 40) or pv.Y
		local cands = {}
		for _, p in ipairs(b:FindFirstChild("충돌", true):GetChildren()) do
			if p:IsA("BasePart") and p.Name == "Coll" then
				local s, bot = p.Size, p.Position.Y - p.Size.Y / 2
				if s.Y >= 1.5 and s.Y <= 7 and math.max(s.X, s.Z) <= 14 and math.abs(bot - fy0) < 1.5 then
					table.insert(cands, p)
				end
			end
		end
		table.sort(cands, function(a, c)
			return a.Size.X * a.Size.Y * a.Size.Z > c.Size.X * c.Size.Y * c.Size.Z
		end)
		local p = assert(cands[A[2]], "가구 후보 " .. #cands .. " 개뿐")
		local c = p.Position
		local toC = Vector3.new(cp.X - c.X, 0, cp.Z - c.Z)
		local dir = toC.Magnitude > 0.1 and toC.Unit or Vector3.new(0, 0, 1)
		local ext = math.abs(p.CFrame.RightVector:Dot(dir)) * p.Size.X / 2 + math.abs(p.CFrame.LookVector:Dot(dir)) * p.Size.Z / 2
		local base = c + dir * (ext + 3)
		local fy = floorAt(Vector3.new(base.X, fy0 + 6, base.Z), 20) or fy0
		eye, look = Vector3.new(base.X, fy + 4.5, base.Z), c
		msg = string.format("가구 %%d/%%d 크기 (%%.1f, %%.1f, %%.1f)", A[2], #cands, p.Size.X, p.Size.Y, p.Size.Z)
	else
		local pv
		if MODE == "G" then -- 월드 (x, z) 에서 땅 찾기: G x z yaw pitch [시작높이] (yaw 0 = 북)
			pv = CFrame.new(A[1], 60, A[2])
			A = { "", 0, 0, A[3], A[4], A[5] or 30 }
		else
			pv = assert(findB(A[1]), "건물 없음 " .. tostring(A[1])):GetPivot()
		end
		local pos = pv * CFrame.new(A[2], A[6] or 6, A[3])
		local fy = floorAt(pos.Position, 40) or pv.Y
		eye = Vector3.new(pos.X, fy + 4.5, pos.Z)
		local _, ry = pv:ToOrientation()
		local dir = CFrame.fromOrientation(math.rad(A[5] or 0), ry + math.rad(A[4]), 0).LookVector
		look = eye + dir * 10
		msg = string.format("floor %%.2f", fy)
	end
	cam.CameraType = Enum.CameraType.Scriptable
	cam.FieldOfView = 70
	cam.CFrame = CFrame.lookAt(eye, look)
	local token = os.clock()
	_G.ShotToken = token
	task.delay(120, function()
		if _G.ShotToken == token then cam.CameraType = Enum.CameraType.Fixed end
	end)
	msg = string.format("eye (%%.1f, %%.1f, %%.1f) %%s", eye.X, eye.Y, eye.Z, msg or "")
end
HS:PostAsync("http://127.0.0.1:34999/shotack", msg)
'''


def main(argv):
    if argv[0].startswith("@"):  # @이름 = 사진 이름표(찍은 순서 기록 — 나중에 스크린샷 파일과 시각으로 짝짓는다)
        with open(os.path.join(RECV, "shotlog.txt"), "a", encoding="utf-8") as f:
            f.write("%.3f %s\n" % (time.time(), argv[0][1:]))
        argv = argv[1:]
    mode = argv[0]
    if mode in ("B", "C"):
        args = ['"%s"' % argv[1]] + argv[2:]
    elif mode == "W":
        args = argv[1:7]
    elif mode == "G":
        args = argv[1:]
    else:
        args = []
    with open(JOB, "w", encoding="utf-8", newline="\n") as f:
        f.write(LUA % ('"%s"' % mode, ", ".join(args)))
    ack = os.path.join(RECV, "shotack.txt")
    if os.path.exists(ack):
        os.remove(ack)
    subprocess.run(["bash", os.path.join(ROOT, "tools", "job.sh"), JOB], check=True, capture_output=True)
    for _ in range(80):
        if os.path.exists(ack):
            time.sleep(0.4)  # 렌더 한 박자
            print(open(ack, encoding="utf-8").read())
            return
        time.sleep(0.25)
    err = os.path.join(RECV, "jobs_err.txt")
    print("응답 없음", open(err, encoding="utf-8").read()[-300:] if os.path.exists(err) else "")


if __name__ == "__main__":
    main(sys.argv[1:])
