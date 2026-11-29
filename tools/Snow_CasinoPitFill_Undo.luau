--!nocheck
-- Snow_CasinoPitFill_Undo.luau — 2026-11-29. Snow_CasinoPitFill.luau 되돌리기. 보고: /casinopit
-- 메우려고 더한 상자(속성 CasinoPitFill, 백업 폴더의 Made 목록)만 지운다. 옛 부품은 건드린 적이 없다.
local SS = game:GetService("ServerStorage")
local HS = game:GetService("HttpService")
local report = {}
local ok, err = pcall(function()
	local bk = assert(SS:FindFirstChild("Snow_CasinoPit_Backup"), "Snow_CasinoPit_Backup 이 없다")
	local n = 0
	for _, ov in ipairs(bk:GetChildren()) do
		if ov:IsA("ObjectValue") and ov.Value and ov.Value:GetAttribute("CasinoPitFill") then
			ov.Value:Destroy() -- 우리가 만든 상자
			n += 1
		end
	end
	bk:Destroy()
	report[#report + 1] = "되돌림: 메운 상자 " .. n .. " 개 지움"
end)
if not ok then
	report[#report + 1] = "ERR " .. tostring(err)
end
local was = HS.HttpEnabled
HS.HttpEnabled = true
pcall(function()
	HS:PostAsync("http://127.0.0.1:34999/casinopit", table.concat(report, "\n"))
end)
HS.HttpEnabled = was
print("casinopit undo", ok)
