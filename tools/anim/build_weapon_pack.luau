--!nocheck
--[[
	build_weapon_pack.luau — 애니메이션 플레이스에 넣을 무기 묶음(rbxm)을 만든다. (2026-12-18) Lune 전용.
	그 플레이스는 HTTP 요청이 꺼져 있어 로컬 서버에서 받는 대신 파일 하나로 넣는다. 쓰는 법은 AnimPlace_Weapons.luau 머리말.
	돌리기(프로젝트 뿌리에서): python tools/studio_sync.py && lune run tools/anim/build_weapon_pack.luau [직업Id…]
	뒤에 적은 직업(기본 Berserker)은 지금 게임 모션을 새로 넣어 RBX_ANIMSAVES 것을 바꾼다.
]]
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local process = require("@lune/process")

local G = require("./lune_game")()
G.run("tools/anim/AnimPlace_Content.luau", nil)
local store = G.game:GetService("ServerStorage").RBX_ANIMSAVES

local pack = roblox.Instance.new("Folder")
pack.Name = "AnimWeaponPack"
local function module(name, source)
	local m = roblox.Instance.new("ModuleScript")
	m.Name = name
	m.Source = source
	m.Parent = pack
end
module("WeaponDefinitions", fs.readFile("src/shared/Combat/WeaponDefinitions.luau"))
local meshes, n = fs.readFile("tools/WeaponMeshes.luau"):gsub("HS:PostAsync%([^,]+, (.+)%)%s*$", 'local report = %1\nprint("[무기 메시] " .. report)\nassert(ok, report)\nreturn true\n')
assert(n == 1, "WeaponMeshes 보고 줄이 바뀌었다")
module("WeaponMeshes", meshes)
module("Run", fs.readFile("tools/anim/AnimPlace_Weapons.luau"))

local motions = roblox.Instance.new("Folder")
motions.Name = "Motions"
motions.Parent = pack
for _, classId in if #process.args > 0 then process.args else { "Berserker" } do
	local folder = roblox.Instance.new("Folder")
	folder.Name = classId
	for _, seq in store[classId]:GetChildren() do
		seq.Parent = folder
	end
	folder.Parent = motions
	print(classId, "모션", #folder:GetChildren())
end
fs.writeFile("animation/AnimWeaponPack.rbxm", roblox.serializeModel({ pack }))
print("저장: animation/AnimWeaponPack.rbxm")
