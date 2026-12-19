--!strict

local Constants = {
	REMOTE_FOLDER = "PorcelainRemotes",
	REMOTES = {
		-- 광장에 세워졌다는 신호. 카메라를 되돌리는 데 쓴다.
		PlazaState = "PlazaState",
		-- 모션 에디터 리모트(SaveMotion·RequestMotion·MotionSaved·RequestInventory·InventoryState·EquipMotion)는
		-- 2026-09-29 에디터와 함께 뺐다. 저장된 모션 팩은 프로필(Account.Packs)에 그대로 남는다.
		--[[
			격자 전투 (추가&수정.md `#### 전투 시스템`). 판정은 전부 서버(`BattleService`·`GridBattle`)가 한다.
			  BattleAction / BattleState  입장·디버그
			  GridAction / GridState      전투 한 판(이동·스킬·회피 → 스냅샷)
			  TowerAction / TowerState    탑 등반(`TowerService`): 방·보상·장비 → 등반 전체 + 가진 장비
		]]
		BattleAction = "BattleAction",
		BattleState = "BattleState",
		GridAction = "GridAction",
		GridState = "GridState",
		TowerAction = "TowerAction",
		TowerState = "TowerState",
		-- 남의 전투를 보여 주는 요약(BattleService._publishSpectate → BattleSpectator)
		BattleSpectate = "BattleSpectate",
		-- 설원 굴 광차 타기: 서버 → "Ride"(레일 점들) / 클라이언트 → "Done" (MineCartService · MineCartClient)
		MineCart = "MineCart",
		-- 사람마다 열리는 문(DoorService → DoorView) · 용암에 닿았을 때 붉은 번쩍임(LavaService → LavaFlash)
		OwnDoor = "OwnDoor",
		LavaHit = "LavaHit",
	},
	MAX_MOTION_FRAMES = 300,
	MAX_MOTION_DURATION = 30,
}

return table.freeze(Constants)
