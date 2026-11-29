--!nocheck
-- Snow_Obs_Replace_Undo.luau — 2026-11-29. Snow_Obs_Replace.luau 되돌리기. 보고: /obsreplace
-- 새 모델은 ServerStorage.Snow_Obs_Backup.Observatory_New_<시각> 으로, 새 틀은 Kit_<이름>_New_<시각> 으로 옮기고(지우지 않음)
-- 옛 모델·옛 틀을 제자리로 되돌린다.
local KIND = "Observatory"
local KIT_NAMES = { "Observatory", "Observatory_Dome", "Observatory_Scope", "Orrery_A", "Orrery_B", "Orrery_C", "Orrery_D" }
local SS = game:GetService("ServerStorage")
local HS = game:GetService("HttpService")
local report = {}
local ok, err = pcall(function()
	local bk = assert(SS:FindFirstChild("Snow_Obs_Backup"), "Snow_Obs_Backup 이 없다")
	local oldM = assert(bk:FindFirstChild(KIND .. "_Old"), "백업에 " .. KIND .. "_Old 가 없다")
	local ov = assert(bk:FindFirstChild("OrigParent_Model"), "OrigParent_Model 이 없다")
	local parent = assert(ov.Value, "옛 부모가 사라졌다")
	local origName = ov:GetAttribute("OrigName") or KIND
	local stamp = tostring(os.time())
	local cur = parent:FindFirstChild(origName)
	assert(cur and cur ~= oldM, "되돌릴 새 모델이 부모 아래에 없다")
	cur.Name = KIND .. "_New_" .. stamp
	cur.Parent = bk
	oldM.Name = origName
	oldM.Parent = parent
	ov:Destroy()
	report[#report + 1] = KIND .. ": 옛 모델을 " .. oldM:GetFullName() .. " 로 되돌림, 새 모델은 백업에 " .. cur.Name
	local kit = assert(SS:FindFirstChild("SnowKit"), "SnowKit 이 없다")
	for _, n in ipairs(KIT_NAMES) do
		local oldKit = bk:FindFirstChild("Kit_" .. n .. "_Old")
		if oldKit then
			local nk = kit:FindFirstChild(n)
			if nk then
				nk.Name = "Kit_" .. n .. "_New_" .. stamp
				nk.Parent = bk
			end
			oldKit.Name = n
			oldKit.Parent = kit
			report[#report + 1] = "틀: 옛 " .. n .. " 를 SnowKit 으로 되돌림"
		else
			report[#report + 1] = "틀 " .. n .. ": 옛 틀 백업이 없어 그대로(옛 틀이 원래 없었음)"
		end
	end
end)
if not ok then
	report[#report + 1] = "ERR " .. tostring(err)
end
local was = HS.HttpEnabled
HS.HttpEnabled = true
pcall(function()
	HS:PostAsync("http://127.0.0.1:34999/obsreplace", table.concat(report, "\n"))
end)
HS.HttpEnabled = was
print("obsreplace undo", ok)
