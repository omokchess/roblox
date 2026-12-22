-- 수직굴 셋: 지형 바닷물·모래를 비운다
local T=workspace.Terrain
for _,b in {{-900,-3056,48,48},{-1285,-2375,28,28},{-1320,-2870,28,28}} do T:FillBlock(CFrame.new(b[1],-16,b[2]),Vector3.new(b[3]+4,48,b[4]+4),Enum.Material.Air) end
return "ok"
