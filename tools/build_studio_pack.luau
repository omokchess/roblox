--!nocheck
--[[
	build_studio_pack.luau — 본게임 플레이스에 넣을 묶음(rbxm)을 만든다. (2026-12-19) Lune 전용.
	Studio 가 커맨드 바의 127.0.0.1 요청을 막아("Request to private/reserved IP addresses is not allowed")
	StudioSync.luau(로컬 서버) 대신 파일 하나로 넣는다.
	돌리기(프로젝트 뿌리에서):
	  1) Studio 파일 > 사본 다운로드 → backup/<이름>.rbxl   (바꾸기 전 백업이자 견줄 자료)
	  2) python tools/studio_sync.py && lune run tools/build_studio_pack.luau backup/<이름>.rbxl
	  3) 만들어진 animation/AnimWeaponPack.rbxm 을 Studio 에 "파일에서 삽입"(Workspace 로 들어간다)
	  4) 커맨드 바 기록에서: require(workspace.AnimWeaponPack.Run)
	넣는 것: 사본과 다른 스크립트만(통째로 갈아 끼운다 — Source 를 쓰지 않으므로 권한이 필요 없다), sync_remove.json 이 지울 이름,
	         animation/WeaponMeshes.rbxm 의 무기 메시, studio_only/PlayerService.
	사본의 스크립트가 git 이력에 없는 판이면(Studio 에서 직접 고친 것) 멈춘다. 그때는 저장소로 먼저 가져올 것.
]]
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local copy = assert(process.args[1], "사본 .rbxl 경로를 적을 것")
local place = roblox.deserializePlace(fs.readFile(copy))
local function lf(s)
	return (s:gsub("\r\n", "\n"))
end
local function at(path)
	local node = place:GetService(path[1])
	for i = 2, #path do
		node = node and node:FindFirstChild(path[i])
	end
	return node
end
local function inHistory(file, src)
	for hash in process.exec("git", { "log", "--format=%h", "--", file }).stdout:gmatch("%S+") do
		if lf(process.exec("git", { "show", hash .. ":" .. file }).stdout) == src then
			return true
		end
	end
	return false
end

local pack = roblox.Instance.new("Folder")
pack.Name = "AnimWeaponPack" -- 커맨드 바 기록에 남은 줄을 그대로 쓰려고 이름을 같게 둔다
local items = roblox.Instance.new("Folder")
items.Name = "Items"
items.Parent = pack

local list = serde.decode("json", fs.readFile("tools/sync.json"))
table.insert(list, { file = "tools/studio_only/PlayerService.luau", path = { "ServerScriptService", "PlayerService" }, class = "Script" })
local n, same = 0, 0
for _, it in list do
	local src = lf(fs.readFile(it.file))
	local old = at(it.path)
	if old and lf(old.Source) == src then
		same += 1
		continue
	end
	assert(not old or inHistory(it.file, lf(old.Source)), "Studio 에서 직접 고친 판이다: " .. it.file)
	n += 1
	local holder = roblox.Instance.new("Folder")
	holder.Name = string.format("%03d", n) -- 목록 차례 = 부모 먼저
	holder:SetAttribute("Path", table.concat(it.path, "/"))
	local script = roblox.Instance.new(it.class)
	script.Name = it.path[#it.path]
	script.Source = src
	if it.class ~= "ModuleScript" then
		script.Disabled = true -- Workspace 에 들어온 채로 돌지 않게. 제자리에 놓을 때 켠다
	end
	script.Parent = holder
	holder.Parent = items
	print(old and "바꿈" or "새로", table.concat(it.path, "/"))
end
pack:SetAttribute("Count", n)

local gone = {}
for _, path in serde.decode("json", fs.readFile("tools/sync_remove.json")) do
	if at(path) then
		table.insert(gone, table.concat(path, "/"))
	end
end
pack:SetAttribute("Remove", table.concat(gone, "\n"))

local meshes = roblox.deserializeModel(fs.readFile("animation/WeaponMeshes.rbxm"))[1]
meshes.Parent = pack

local run = roblox.Instance.new("ModuleScript")
run.Name = "Run"
run.Source = fs.readFile("tools/StudioPackRun.luau")
run.Parent = pack

fs.writeFile("animation/AnimWeaponPack.rbxm", roblox.serializeModel({ pack }))
print(string.format("스크립트 %d(같음 %d), 지울 것 %d, 무기 %d → animation/AnimWeaponPack.rbxm", n, same, #gone, #meshes:GetChildren()))
