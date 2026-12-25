--!strict
--[[
	WeaponDefinitions — 전투에서 드는 무기의 **모양·쥐는 법·종류**. (2026-09-28)

	사양 출처: `유저 아이디어(직업).md` 각 직업의 "사용 무기"
	  음악가 바이올린 · 결투사 레이피어 · 퀘이사 대검 · 펄서 오브 3개 · 월 필그림 석공용 못
	  월 메이슨 석공 망치 · 월 브레이커 곡괭이 모양 지팡이 · 연금술사 약병 · 광전사(문서 없음) 양손 도끼

	**다른 무기를 들어도 모션이 맞도록 하는 약속**
	  - 무기마다 `Type`(쥐는 방식의 종류)을 둔다. 모션은 무기 Id 가 아니라 이 종류에 맞춰 만든다.
	    같은 종류의 새 무기(예: 레이피어 → 세이버)는 표에 한 줄 더하면 모션을 그대로 쓴다.
	  - 무기 공간: 원점 = 손에 쥐는 점, +Y = 손잡이에서 끝(날·머리)으로 가는 방향, -Z = 날이 향하는 쪽.
	    손에 붙일 때 팔 끝(팔 공간 (0,-1,0))에서 X 로 -90° 돌려 붙인다 — 팔을 내리면 무기가 앞을 본다
	    (로블록스 기본 도구 쥐는 법과 같다).
	  - `Sockets.Tip`·`Sockets.Base` 는 궤적·이펙트가 나오는 점이다. 길이가 다른 무기도 이 두 점만
	    맞으면 궤적이 날 길이를 따라간다.
	  - 한 손/두 손/쌍수/떠 있음은 `Hold` 가 정한다. 두 손 무기는 오른손에 붙이고 왼손은 모션이 맞춘다.

	부품은 맵 양식(블록)대로 Part 로 짓는다: { 이름, 모양, 크기, 자리{x,y,z, rx,ry,rz(도)}, 색, 재질, 투명도?, 빛? }

	**블렌더 메시(2026-10-02 사용자: 무기는 블렌더로)**: models/weapons/build_weapons.py 가 이 Part 정의를 설계도로
	곡면·디테일 메시를 짓는다(치수·쥐는 점·소켓 그대로). 스튜디오에서 tools/WeaponMeshes.luau 가
	ReplicatedStorage.WeaponMeshes.<무기Id>.<Main|Off> 로 정리하면 CombatWeapons 가 그 메시를 쓰고, 묶음마다 Skins 의 색·재질을 입힌다.
	메시가 없으면(가져오기 실패 등) 지금처럼 Parts 로 짓는다.
]]

export type Part = {
	Name: string,
	Shape: "Block" | "Wedge" | "Ball" | "Cylinder",
	Size: { number },
	At: { number },
	Color: { number },
	Material: string,
	Transparency: number?,
}
-- 블렌더 메시 묶음 하나의 겉(models/weapons/build_weapons.py 의 묶음 이름과 같다)
export type Skin = { Color: { number }, Material: string, Transparency: number? }
export type Piece = {
	-- Back = 몸통(등)에 붙인다(모션 O 값이 몸통 공간 자리·회전 — 청의 검사 검집)
	Hand: "Right" | "Left" | "Float" | "Back",
	Parts: { Part },
	-- 블렌더 메시가 있을 때(ReplicatedStorage.WeaponMeshes.<무기Id>.<Main|Off>) 묶음마다 입힐 색·재질. 없으면 Parts 로 짓는다
	Skins: { [string]: Skin }?,
	-- 조각 전체를 무기 축(+Y) 둘레로 돌리는 각(도). 날 넓이를 X 로 그려 둔 정의를 날이 -Z(손가락 마디 쪽)를 보게 돌릴 때
	Turn: number?,
	Sockets: { [string]: { number } },
	-- 궤적 색(없으면 궤적 없음)
	Trail: { number }?,
	-- 팔에 붙은 채 모션의 W·O 값을 받지 않는다(팔 축 그대로 — 칼리스토 팔 검)
	Fixed: boolean?,
	-- 다른 무기의 Main 메시를 그대로 쓴다(WeaponMeshes.<Mesh>.Main — 전쟁광 두 대검). 없으면 제 Id 의 Main·Off
	Mesh: string?,
	-- 메시까지 통째로 줄이는 배율(연금술사의 작은 약병)
	Scale: number?,
	-- 쉴 때는 안 보인다 — 모션의 Hide on = false 로 꺼내 쓴다(연금술사가 가방에서 꺼내는 약병)
	Stowed: boolean?,
}
export type Weapon = {
	Id: string,
	Name: string,
	Type: string,
	Main: Piece,
	Off: Piece?,
	-- 몸에 늘 메고 있는 것(연금술사 약 가방). 몸통 공간, 모션 값은 받지 않는다
	Bag: Piece?,
	-- Float 무기(오브)의 개수·궤도. Points 가 있으면 쉴 때 둘레를 돌지 않고 그 자리(캐릭터 공간)에 떠 있다(일곱 별)
	-- 별자리(Points — 별자리 가운데 기준 자리)는 쉴 때 오른손 둘레에 떠서 손을 따라다닌다(돌지 않는다) · Sizes = 별마다 빛무리 크기 배율 ·
	-- Lines = 이을 별 짝(두 별이 다 켜지면)
	Orbit: {
		Count: number,
		Radius: number,
		Height: number,
		Speed: number,
		Points: { { number } }?,
		Sizes: { number }?,
		Lines: { { number } }?,
	}?,
}

local STEEL = { 196, 202, 212 }
local STEEL_DK = { 88, 92, 104 }
local GOLD = { 212, 170, 84 }
local WOOD = { 104, 70, 44 }
local WOOD_DK = { 62, 42, 28 }
local LEATHER = { 70, 42, 30 }
local IRON = { 92, 86, 82 }
local VARNISH = { 128, 58, 26 }
local SPRUCE = { 176, 96, 42 }
local MAPLE = { 150, 92, 50 }
local EBONY = { 28, 24, 22 }
local VOID = { 50, 48, 70 }

local function P(name: string, shape: any, size: { number }, at: { number }, color: { number }, material: string, transparency: number?): Part
	return { Name = name, Shape = shape, Size = size, At = at, Color = color, Material = material, Transparency = transparency }
end

local function S(color: { number }, material: string, transparency: number?): Skin
	return { Color = color, Material = material, Transparency = transparency }
end

-- 대태도(청의 검사)는 설계 치수(아래 Odachi 주석)에 이 배율을 곱한다 — 손잡이:날 비율을 지킨 채 크기만(2026-10-25 사용자)
local ODACHI = 1.3
local function PK(name: string, shape: any, size: { number }, at: { number }, color: { number }, material: string, transparency: number?): Part
	return P(name, shape, { size[1] * ODACHI, size[2] * ODACHI, size[3] * ODACHI }, { at[1] * ODACHI, at[2] * ODACHI, at[3] * ODACHI, at[4], at[5], at[6] }, color, material, transparency)
end
local function KV(v: { number }): { number }
	return { v[1] * ODACHI, v[2] * ODACHI, v[3] * ODACHI }
end

local weapons: { [string]: Weapon } = {
	-- 음악가: 왼손 바이올린(턱에 괴는 악기) + 오른손 활. (2026-09-30 다시 만듦)
	--   실제 비율(전체 59cm·몸통 35.5cm·아래/위 울림통 20.8/16.8cm·허리 11cm, 활 75cm)을 R6 몸에 맞게 줄였다
	--   (곧은 팔이 목을 쥐면서 바닥이 목에 닿으려면 바닥→쥔 점 1.55 스터드).
	--   원점 = 왼손이 쥐는 목, +Y = 스크롤 쪽, -Z = 윗판(줄) 쪽, +X = 연주자 왼쪽(턱받침 쪽).
	--   울림통은 원통을 눕혀 둥근 판으로(아래·위 울림통), 허리(C 바우트)는 상자.
	Violin = {
		Id = "Violin",
		Name = "바이올린",
		Type = "Bowed",
		Main = {
			Hand = "Right",
			Parts = {
				P("Stick", "Block", { 0.06, 2.95, 0.06 }, { 0, 1.17, 0, 0, 0, 0 }, { 118, 52, 28 }, "Wood"),
				P("Winding", "Block", { 0.075, 0.26, 0.075 }, { 0, 0.14, 0, 0, 0, 0 }, { 200, 200, 206 }, "Metal"),
				P("Frog", "Block", { 0.09, 0.3, 0.18 }, { 0, -0.12, -0.09, 0, 0, 0 }, { 28, 24, 22 }, "SmoothPlastic"),
				P("FrogEye", "Block", { 0.1, 0.06, 0.06 }, { 0, -0.12, -0.1, 0, 0, 0 }, { 236, 236, 226 }, "SmoothPlastic"),
				P("Button", "Block", { 0.08, 0.1, 0.08 }, { 0, -0.34, 0, 0, 0, 0 }, { 200, 200, 206 }, "Metal"),
				P("Head", "Block", { 0.07, 0.2, 0.16 }, { 0, 2.7, -0.07, 0, 0, 0 }, { 118, 52, 28 }, "Wood"),
				P("TipPlate", "Block", { 0.072, 0.04, 0.16 }, { 0, 2.61, -0.07, 0, 0, 0 }, { 240, 236, 222 }, "SmoothPlastic"),
				P("Hair", "Block", { 0.06, 2.62, 0.012 }, { 0, 1.33, -0.16, 0, 0, 0 }, { 236, 230, 214 }, "SmoothPlastic"),
			},
			Sockets = { Base = { 0, 0.1, -0.16 }, Tip = { 0, 2.6, -0.16 } },
			-- 블렌더 고급판(2026-12-16, models/weapons/hq_Violin.py) 묶음
			Skins = {
				ViolinBow = S({ 115, 49, 26 }, "Wood"),
				ViolinEbony = S({ 30, 25, 23 }, "SmoothPlastic"),
				ViolinSilver = S({ 214, 216, 222 }, "Metal"),
				ViolinHair = S({ 236, 230, 214 }, "SmoothPlastic"),
				ViolinPearl = S({ 240, 236, 226 }, "SmoothPlastic"),
			},
			Trail = { 255, 214, 120 },
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("LowerBout", "Cylinder", { 0.22, 0.78, 0.78 }, { 0, -1.16, 0, 0, 90, 0 }, VARNISH, "Wood"),
				P("Waist", "Block", { 0.44, 0.32, 0.22 }, { 0, -0.8, 0, 0, 0, 0 }, VARNISH, "Wood"),
				P("UpperBout", "Cylinder", { 0.22, 0.64, 0.64 }, { 0, -0.53, 0, 0, 90, 0 }, VARNISH, "Wood"),
				P("TopLower", "Cylinder", { 0.03, 0.72, 0.72 }, { 0, -1.16, -0.11, 0, 90, 0 }, SPRUCE, "Wood"),
				P("TopWaist", "Block", { 0.4, 0.32, 0.03 }, { 0, -0.8, -0.11, 0, 0, 0 }, SPRUCE, "Wood"),
				P("TopUpper", "Cylinder", { 0.03, 0.58, 0.58 }, { 0, -0.53, -0.11, 0, 90, 0 }, SPRUCE, "Wood"),
				P("FHoleL", "Block", { 0.035, 0.22, 0.02 }, { 0.15, -0.85, -0.125, 0, 0, 10 }, EBONY, "SmoothPlastic"),
				P("FHoleR", "Block", { 0.035, 0.22, 0.02 }, { -0.15, -0.85, -0.125, 0, 0, -10 }, EBONY, "SmoothPlastic"),
				P("Tailpiece", "Block", { 0.15, 0.34, 0.04 }, { 0, -1.3, -0.145, 0, 0, 0 }, EBONY, "SmoothPlastic"),
				P("Chinrest", "Block", { 0.3, 0.1, 0.12 }, { 0.13, -1.49, -0.16, 0, 0, 0 }, EBONY, "SmoothPlastic"),
				P("Bridge", "Block", { 0.24, 0.035, 0.1 }, { 0, -0.91, -0.175, 0, 0, 0 }, { 226, 200, 150 }, "Wood"),
				P("Fingerboard", "Block", { 0.12, 0.9, 0.05 }, { 0, -0.2, -0.15, 0, 0, 0 }, EBONY, "SmoothPlastic"),
				P("Neck", "Block", { 0.1, 0.48, 0.11 }, { 0, 0.0, -0.02, 0, 0, 0 }, MAPLE, "Wood"),
				P("Pegbox", "Block", { 0.11, 0.24, 0.12 }, { 0, 0.37, -0.02, 0, 0, 0 }, MAPLE, "Wood"),
				P("PegA", "Block", { 0.28, 0.035, 0.035 }, { 0, 0.32, 0, 0, 0, 0 }, EBONY, "SmoothPlastic"),
				P("PegB", "Block", { 0.28, 0.035, 0.035 }, { 0, 0.42, 0, 0, 0, 0 }, EBONY, "SmoothPlastic"),
				P("Scroll", "Cylinder", { 0.11, 0.16, 0.16 }, { 0, 0.53, -0.03, 0, 0, 0 }, MAPLE, "Wood"),
				P("Strings", "Block", { 0.07, 1.55, 0.012 }, { 0, -0.5, -0.19, 0, 0, 0 }, { 232, 226, 210 }, "Neon", 0.3),
			},
			Sockets = { Base = { 0, -0.85, -0.2 }, Tip = { 0, 0.53, -0.03 } },
			Skins = {
				ViolinTop = S({ 193, 112, 44 }, "Wood"),
				ViolinMaple = S({ 131, 58, 23 }, "Wood"),
				ViolinEbony = S({ 30, 25, 23 }, "SmoothPlastic"),
				ViolinBridge = S({ 228, 202, 152 }, "Wood"),
				ViolinString = S({ 226, 218, 200 }, "Neon", 0.3),
				ViolinSilver = S({ 214, 216, 222 }, "Metal"),
			},
		},
	},
	-- 결투사: 17세기 스웹트 힐트 레이피어(카포 페로 시대) — 가늘고 긴 찌르기 날, 십자 날밑, 너클 보우(-Z 쪽 = 칼날 쪽).
	-- 컵 가드(동그란 손 보호대)는 없앰(2026-10-02 사용자)
	Rapier = {
		Id = "Rapier",
		Name = "레이피어",
		Type = "Thrust1H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Blade", "Block", { 0.09, 3.62, 0.05 }, { 0, 2.45, 0, 0, 0, 0 }, STEEL, "Metal"),
				P("Fuller", "Block", { 0.03, 3.0, 0.06 }, { 0, 2.3, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("PointR", "Wedge", { 0.05, 0.34, 0.045 }, { 0.0225, 4.43, 0, 0, -90, 0 }, STEEL, "Metal"),
				P("PointL", "Wedge", { 0.05, 0.34, 0.045 }, { -0.0225, 4.43, 0, 0, 90, 0 }, STEEL, "Metal"),
				P("Ricasso", "Block", { 0.12, 0.3, 0.07 }, { 0, 0.62, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("Quillons", "Block", { 1.16, 0.08, 0.08 }, { 0, 0.44, 0, 0, 0, 0 }, GOLD, "Metal"),
				P("QuillonL", "Ball", { 0.14, 0.14, 0.14 }, { -0.6, 0.44, 0, 0, 0, 0 }, GOLD, "Metal"),
				P("QuillonR", "Ball", { 0.14, 0.14, 0.14 }, { 0.6, 0.44, 0, 0, 0, 0 }, GOLD, "Metal"),
				P("KnuckleBow", "Block", { 0.06, 0.92, 0.06 }, { 0, 0, -0.3, 0, 0, 0 }, GOLD, "Metal"),
				P("BowTop", "Block", { 0.06, 0.06, 0.3 }, { 0, 0.44, -0.15, 0, 0, 0 }, GOLD, "Metal"),
				P("BowBottom", "Block", { 0.06, 0.06, 0.3 }, { 0, -0.44, -0.15, 0, 0, 0 }, GOLD, "Metal"),
				P("Grip", "Block", { 0.17, 0.62, 0.17 }, { 0, 0.02, 0, 0, 45, 0 }, { 40, 34, 30 }, "Fabric"),
				P("WireA", "Block", { 0.19, 0.05, 0.19 }, { 0, 0.2, 0, 0, 45, 0 }, GOLD, "Metal"),
				P("WireB", "Block", { 0.19, 0.05, 0.19 }, { 0, -0.16, 0, 0, 45, 0 }, GOLD, "Metal"),
				P("Pommel", "Ball", { 0.3, 0.3, 0.3 }, { 0, -0.44, 0, 0, 0, 0 }, GOLD, "Metal"),
			},
			Sockets = { Base = { 0, 0.8, 0 }, Tip = { 0, 4.55, 0 } },
			-- 블렌더 고급판(2026-12-16, models/weapons/hq_Rapier.py) 묶음
			Skins = {
				RapierSteel = S({ 214, 220, 230 }, "Metal"),
				RapierBlued = S({ 48, 58, 88 }, "Metal"),
				RapierGold = S({ 216, 172, 84 }, "Metal"),
				RapierGrip = S({ 112, 26, 38 }, "Leather"),
				RapierWire = S({ 226, 230, 238 }, "Metal"),
				RapierRuby = S({ 196, 18, 40 }, "Neon"),
			},
			Trail = { 214, 236, 255 },
		},
	},
	-- 퀘이사: 별빛이 흐르는 검은 츠바이핸더(두 손). 2026-10-02: 날이 90° 꺾여 면이 손가락 마디 쪽을 보던 것(사용자: "검을 90도 꺾어서 잡고 있어")을
	-- Turn = 90 으로 바로잡음 — 날(넓이)·날밑이 Z 쪽으로, 앞날(-Z)이 손가락 마디 쪽
	-- 퀘이사: 별빛이 흐르는 검은 츠바이핸더(두 손) — 긴 손잡이·가운데 고리, 끝이 처진 큰 십자 가드,
	-- 가죽 감은 리카소와 그 위 패링 훅(파리어하켄), 가운데 보라 빛줄기
	Greatsword = {
		Id = "Greatsword",
		Name = "사건의 지평 대검",
		Type = "Great2H",
		Main = {
			Hand = "Right",
			Turn = 90,
			Parts = {
				P("Pommel", "Ball", { 0.5, 0.5, 0.5 }, { 0, -1.02, 0, 0, 0, 0 }, VOID, "Metal"),
				P("PommelCap", "Block", { 0.22, 0.16, 0.22 }, { 0, -1.3, 0, 0, 45, 0 }, VOID, "Metal"),
				P("Grip", "Block", { 0.3, 1.52, 0.3 }, { 0, -0.1, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("GripCollar", "Block", { 0.36, 0.14, 0.36 }, { 0, -0.28, 0, 0, 0, 0 }, VOID, "Metal"),
				P("Cross", "Block", { 2.1, 0.24, 0.3 }, { 0, 0.77, 0, 0, 0, 0 }, VOID, "Metal"),
				P("QuillonL", "Block", { 0.26, 0.4, 0.3 }, { -1.12, 0.62, 0, 0, 0, -24 }, VOID, "Metal"),
				P("QuillonR", "Block", { 0.26, 0.4, 0.3 }, { 1.12, 0.62, 0, 0, 0, 24 }, VOID, "Metal"),
				P("GuardGem", "Block", { 0.36, 0.36, 0.44 }, { 0, 0.77, 0, 0, 0, 45 }, { 170, 140, 255 }, "Neon"),
				P("Ricasso", "Block", { 0.44, 0.9, 0.24 }, { 0, 1.35, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("HookL", "Block", { 0.36, 0.12, 0.18 }, { -0.36, 1.86, 0, 0, 0, 30 }, VOID, "Metal"),
				P("HookR", "Block", { 0.36, 0.12, 0.18 }, { 0.36, 1.86, 0, 0, 0, -30 }, VOID, "Metal"),
				P("Blade", "Block", { 0.74, 4.3, 0.2 }, { 0, 4.05, 0, 0, 0, 0 }, { 34, 34, 52 }, "Metal"),
				P("Edge", "Block", { 0.9, 4.2, 0.1 }, { 0, 4.0, 0, 0, 0, 0 }, { 70, 74, 104 }, "Metal"),
				P("Core", "Block", { 0.14, 3.8, 0.24 }, { 0, 3.95, 0, 0, 0, 0 }, { 140, 110, 255 }, "Neon"),
				P("PointR", "Wedge", { 0.2, 0.7, 0.45 }, { 0.225, 6.55, 0, 0, -90, 0 }, { 70, 74, 104 }, "Metal"),
				P("PointL", "Wedge", { 0.2, 0.7, 0.45 }, { -0.225, 6.55, 0, 0, 90, 0 }, { 70, 74, 104 }, "Metal"),
			},
			Sockets = { Base = { 0, 2.0, 0 }, Tip = { 0, 6.8, 0 } },
			-- 블렌더 고급판(2026-12-16, models/weapons/hq_Greatsword.py) 묶음
			Skins = {
				GsVoid = S({ 46, 40, 66 }, "Metal"),
				GsBlade = S({ 24, 24, 38 }, "Metal"),
				GsEdge = S({ 150, 156, 200 }, "Metal"),
				GsLeather = S({ 58, 38, 56 }, "Leather"),
				GsCore = S({ 136, 92, 255 }, "Neon"),
				GsStar = S({ 200, 230, 255 }, "Neon"),
			},
			Trail = { 150, 120, 255 },
		},
	},
	-- 펄서: 손에 쥐지 않고 몸 둘레를 도는 오브 셋(유리 껍질 + 빛 핵 + 엇갈린 두 띠)
	Orbs = {
		Id = "Orbs",
		Name = "맥동 오브",
		Type = "Orbs",
		Main = {
			Hand = "Float",
			Parts = {
				P("Shell", "Ball", { 1.0, 1.0, 1.0 }, { 0, 0, 0, 0, 0, 0 }, { 110, 220, 255 }, "Glass", 0.35),
				P("Core", "Ball", { 0.52, 0.52, 0.52 }, { 0, 0, 0, 0, 0, 0 }, { 150, 240, 255 }, "Neon"),
				P("Band", "Block", { 1.18, 0.08, 0.08 }, { 0, 0, 0, 0, 0, 30 }, { 60, 110, 170 }, "Metal"),
				P("Band2", "Block", { 0.08, 0.08, 1.18 }, { 0, 0, 0, 30, 0, 0 }, { 60, 110, 170 }, "Metal"),
			},
			Sockets = { Base = { 0, 0, 0 }, Tip = { 0, 0, 0 } },
			-- 블렌더 고급판(2026-12-17, models/weapons/hq_Orbs.py) 묶음
			Skins = {
				OrbGlass = S({ 110, 220, 255 }, "Glass", 0.35),
				OrbCore = S({ 170, 245, 255 }, "Neon"),
				OrbNebula = S({ 96, 72, 236 }, "Neon", 0.45),
				OrbBand = S({ 48, 84, 150 }, "Metal"),
				OrbGilt = S({ 214, 176, 96 }, "Metal"),
				OrbStar = S({ 235, 250, 255 }, "Neon"),
			},
			Trail = { 110, 220, 255 },
		},
		Orbit = { Count = 3, Radius = 2.6, Height = 1.6, Speed = 1.1 },
	},
	-- 월 필그림: 두 손에 **거꾸로(얼음송곳 쥠)** 쥔 대장간 못 — 장미 머리(각진 머리)가 주먹 위, 네모 몸이 가늘어지며
	-- 새끼손가락 쪽으로 뾰족하게. 쥔 자리는 붉은 천으로 감고, 머리에 붉은 끈이 늘어진다(순례자의 표식)
	PilgrimNails = {
		Id = "PilgrimNails",
		Name = "순례자의 못",
		Type = "Spike",
		Main = {
			Hand = "Right",
			Parts = {
				P("Head", "Block", { 0.62, 0.16, 0.62 }, { 0, -0.38, 0, 0, 45, 0 }, { 70, 66, 62 }, "CorrodedMetal"),
				P("HeadTop", "Block", { 0.36, 0.1, 0.36 }, { 0, -0.48, 0, 0, 45, 0 }, { 84, 78, 72 }, "CorrodedMetal"),
				P("Wrap", "Block", { 0.34, 0.62, 0.34 }, { 0, 0, 0, 0, 0, 0 }, { 140, 36, 36 }, "Fabric"),
				P("Shaft", "Block", { 0.26, 1.5, 0.26 }, { 0, 1.05, 0, 0, 0, 0 }, IRON, "CorrodedMetal"),
				P("ShaftLow", "Block", { 0.19, 0.7, 0.19 }, { 0, 2.1, 0, 0, 0, 0 }, IRON, "CorrodedMetal"),
				P("PointR", "Wedge", { 0.19, 0.42, 0.095 }, { 0.0475, 2.66, 0, 0, -90, 0 }, IRON, "CorrodedMetal"),
				P("PointL", "Wedge", { 0.19, 0.42, 0.095 }, { -0.0475, 2.66, 0, 0, 90, 0 }, IRON, "CorrodedMetal"),
				P("Ribbon", "Block", { 0.05, 0.9, 0.18 }, { 0.2, 0.05, 0.1, 0, 0, -8 }, { 150, 40, 40 }, "Fabric"),
			},
			Sockets = { Base = { 0, 0.4, 0 }, Tip = { 0, 2.85, 0 } },
			-- 블렌더 고급판(2026-12-17, models/weapons/hq_PilgrimNails.py) 묶음
			Skins = {
				NailIron = S({ 84, 78, 74 }, "CorrodedMetal"),
				NailHead = S({ 60, 56, 54 }, "CorrodedMetal"),
				NailWorn = S({ 178, 172, 164 }, "Metal"),
				NailCloth = S({ 140, 36, 36 }, "Fabric"),
				NailCord = S({ 96, 72, 48 }, "Fabric"),
				NailTag = S({ 156, 118, 66 }, "Metal"),
			},
			Trail = { 255, 190, 150 },
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("Head", "Block", { 0.58, 0.15, 0.58 }, { 0, -0.36, 0, 0, 45, 0 }, { 70, 66, 62 }, "CorrodedMetal"),
				P("HeadTop", "Block", { 0.33, 0.09, 0.33 }, { 0, -0.46, 0, 0, 45, 0 }, { 84, 78, 72 }, "CorrodedMetal"),
				P("Wrap", "Block", { 0.32, 0.58, 0.32 }, { 0, 0, 0, 0, 0, 0 }, { 140, 36, 36 }, "Fabric"),
				P("Shaft", "Block", { 0.24, 1.3, 0.24 }, { 0, 0.95, 0, 0, 0, 0 }, IRON, "CorrodedMetal"),
				P("ShaftLow", "Block", { 0.18, 0.62, 0.18 }, { 0, 1.88, 0, 0, 0, 0 }, IRON, "CorrodedMetal"),
				P("PointR", "Wedge", { 0.18, 0.38, 0.09 }, { 0.045, 2.37, 0, 0, -90, 0 }, IRON, "CorrodedMetal"),
				P("PointL", "Wedge", { 0.18, 0.38, 0.09 }, { -0.045, 2.37, 0, 0, 90, 0 }, IRON, "CorrodedMetal"),
			},
			Sockets = { Base = { 0, 0.4, 0 }, Tip = { 0, 2.55, 0 } },
			Skins = {
				NailIron = S({ 84, 78, 74 }, "CorrodedMetal"),
				NailHead = S({ 60, 56, 54 }, "CorrodedMetal"),
				NailWorn = S({ 178, 172, 164 }, "Metal"),
				NailCloth = S({ 140, 36, 36 }, "Fabric"),
				NailCord = S({ 96, 72, 48 }, "Fabric"),
				NailTag = S({ 156, 118, 66 }, "Metal"),
			},
			Trail = { 255, 190, 150 },
		},
	},
	-- 월 메이슨: 오른손 석공 망치(짧은 자루 끝을 쥠, 네모 타격면 + 반대쪽 쐐기 날) + 왼손 정(버섯처럼 뭉개진 머리를
	-- 엄지 쪽 위로, 날은 새끼손가락 쪽 아래로 — 정은 가운데를 쥐고 머리를 망치로 친다)
	MasonHammer = {
		Id = "MasonHammer",
		Name = "석공 망치",
		Type = "Hammer1H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Grip", "Block", { 0.28, 0.7, 0.28 }, { 0, 0, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("Handle", "Block", { 0.22, 2.2, 0.22 }, { 0, 0.95, 0, 0, 0, 0 }, WOOD, "Wood"),
				P("Knob", "Block", { 0.3, 0.16, 0.3 }, { 0, -0.42, 0, 0, 0, 0 }, WOOD_DK, "Wood"),
				P("Band", "Block", { 0.3, 0.18, 0.3 }, { 0, 1.86, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("Head", "Block", { 0.56, 0.56, 1.3 }, { 0, 2.2, 0, 0, 0, 0 }, { 120, 118, 112 }, "Metal"),
				P("Face", "Block", { 0.66, 0.66, 0.16 }, { 0, 2.2, -0.72, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("PeenTop", "Wedge", { 0.56, 0.28, 0.5 }, { 0, 2.34, 0.9, 0, 180, 0 }, STEEL_DK, "Metal"),
				P("PeenLow", "Wedge", { 0.56, 0.28, 0.5 }, { 0, 2.06, 0.9, 180, 0, 0 }, STEEL_DK, "Metal"),
			},
			Sockets = { Base = { 0, 1.6, 0 }, Tip = { 0, 2.2, -0.8 } },
			-- 블렌더 고급판(2026-12-17, models/weapons/hq_MasonHammer.py) 묶음
			Skins = {
				MasonIron = S({ 84, 82, 80 }, "CorrodedMetal"),
				MasonEdge = S({ 200, 200, 196 }, "Metal"),
				MasonAsh = S({ 142, 106, 68 }, "Wood"),
				MasonLeather = S({ 86, 54, 36 }, "Leather"),
				MasonBrass = S({ 204, 166, 92 }, "Metal"),
			},
			Trail = { 230, 222, 200 },
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("Shaft", "Block", { 0.18, 1.3, 0.18 }, { 0, -0.05, 0, 0, 45, 0 }, STEEL, "Metal"),
				P("Grip", "Block", { 0.22, 0.4, 0.22 }, { 0, 0, 0, 0, 45, 0 }, LEATHER, "Fabric"),
				P("Cap", "Block", { 0.27, 0.14, 0.27 }, { 0, 0.64, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("Bit", "Wedge", { 0.2, 0.32, 0.2 }, { 0, -0.86, 0, 0, 0, 0 }, STEEL, "Metal"),
			},
			Sockets = { Base = { 0, 0, 0 }, Tip = { 0, -1.02, -0.1 } },
			Skins = {
				MasonSteel = S({ 150, 152, 158 }, "Metal"),
				MasonIron = S({ 84, 82, 80 }, "CorrodedMetal"),
				MasonEdge = S({ 200, 200, 196 }, "Metal"),
				MasonLeather = S({ 86, 54, 36 }, "Leather"),
				MasonBrass = S({ 204, 166, 92 }, "Metal"),
			},
		},
	},
	-- 월 브레이커: 곡괭이 머리를 단 쿼터스태프(두 손) — 앞 곡괭이 날(살짝 아래로 굽음) + 뒤 망치 면,
	-- 머리를 잡아 주는 쇠띠(랑겟), 끝의 쇠 물미, 손 자리마다 감은 가죽
	PickStaff = {
		Id = "PickStaff",
		Name = "허무는 곡괭이 지팡이",
		Type = "Polearm2H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Staff", "Block", { 0.28, 5.4, 0.28 }, { 0, 1.3, 0, 0, 0, 0 }, WOOD_DK, "Wood"),
				P("WrapA", "Block", { 0.34, 0.6, 0.34 }, { 0, 0.05, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("WrapB", "Block", { 0.34, 0.5, 0.34 }, { 0, 1.35, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("Binding", "Block", { 0.34, 0.24, 0.34 }, { 0, 3.3, 0, 0, 0, 0 }, { 150, 132, 96 }, "Fabric"),
				P("LangetF", "Block", { 0.06, 0.8, 0.32 }, { 0, 3.55, 0, 0, 0, 0 }, IRON, "Metal"),
				P("Socket", "Block", { 0.46, 0.56, 0.46 }, { 0, 4.0, 0, 0, 0, 0 }, IRON, "Metal"),
				P("PickF", "Block", { 0.26, 0.3, 1.2 }, { 0, 4.06, -0.78, -4, 0, 0 }, IRON, "Metal"),
				P("PickF2", "Block", { 0.22, 0.26, 0.7 }, { 0, 3.94, -1.66, -16, 0, 0 }, IRON, "Metal"),
				P("PickFTip", "Wedge", { 0.22, 0.26, 0.4 }, { 0, 3.8, -2.16, 164, 0, 0 }, STEEL, "Metal"),
				P("PickB", "Block", { 0.34, 0.34, 0.7 }, { 0, 4.02, 0.55, 0, 0, 0 }, IRON, "Metal"),
				P("PickBFace", "Block", { 0.42, 0.42, 0.12 }, { 0, 4.02, 0.94, 0, 0, 0 }, STEEL, "Metal"),
				P("Crystal", "Block", { 0.3, 0.46, 0.3 }, { 0, 4.5, 0, 0, 45, 0 }, { 255, 160, 90 }, "Neon"),
				P("Ferrule", "Block", { 0.34, 0.3, 0.34 }, { 0, -1.3, 0, 0, 0, 0 }, IRON, "Metal"),
				P("ButtSpike", "Wedge", { 0.24, 0.3, 0.24 }, { 0, -1.58, 0, 180, 0, 0 }, IRON, "Metal"),
			},
			Sockets = { Base = { 0, 3.6, 0 }, Tip = { 0, 3.8, -2.3 } },
			-- 블렌더 고급판(2026-12-17, models/weapons/hq_PickStaff.py) 묶음
			Skins = {
				PickWood = S({ 48, 34, 26 }, "Wood"),
				PickLeather = S({ 78, 48, 32 }, "Leather"),
				PickRope = S({ 156, 136, 98 }, "Fabric"),
				PickIron = S({ 70, 66, 64 }, "CorrodedMetal"),
				PickSteel = S({ 184, 186, 192 }, "Metal"),
				PickAmber = S({ 255, 150, 60 }, "Neon"),
			},
			Trail = { 255, 170, 100 },
		},
	},
	-- 연금술사: 오른손 둥근 플라스크(목에 노끈) + 왼손 원통 약병 — 던지면 새 병이 손에 다시 생긴다
	Flask = {
		Id = "Flask",
		Name = "연금 약병",
		Type = "Throwable",
		Main = {
			Hand = "Right",
			Parts = {
				-- 전투 카메라(멀리 옆에서 봄)에서 보이도록 실제보다 크게 만든다
				P("Glass", "Ball", { 0.96, 0.96, 0.96 }, { 0, 0.42, 0, 0, 0, 0 }, { 200, 236, 230 }, "Glass", 0.45),
				P("Liquid", "Ball", { 0.74, 0.74, 0.74 }, { 0, 0.36, 0, 0, 0, 0 }, { 120, 230, 110 }, "Neon", 0.1),
				P("Neck", "Cylinder", { 0.5, 0.3, 0.3 }, { 0, 1.05, 0, 0, 0, 90 }, { 200, 236, 230 }, "Glass", 0.4),
				P("Lip", "Cylinder", { 0.08, 0.38, 0.38 }, { 0, 1.3, 0, 0, 0, 90 }, { 200, 236, 230 }, "Glass", 0.3),
				P("Twine", "Cylinder", { 0.08, 0.34, 0.34 }, { 0, 0.94, 0, 0, 0, 90 }, { 176, 146, 96 }, "Fabric"),
				P("Cork", "Cylinder", { 0.22, 0.26, 0.26 }, { 0, 1.42, 0, 0, 0, 90 }, { 150, 110, 70 }, "Wood"),
			},
			Sockets = { Base = { 0, 0.42, 0 }, Tip = { 0, 1.42, 0 } },
			-- 블렌더 고급판(2026-12-16, models/weapons/hq_Flask.py) 묶음
			Skins = {
				FlaskGlass = S({ 200, 236, 230 }, "Glass", 0.45),
				FlaskPotion = S({ 120, 230, 110 }, "Neon", 0.1),
				FlaskCork = S({ 140, 102, 64 }, "Wood"),
				FlaskTwine = S({ 176, 146, 96 }, "Fabric"),
				FlaskBrass = S({ 206, 164, 80 }, "Metal"),
				FlaskLabel = S({ 226, 208, 168 }, "Fabric"),
			},
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("Glass", "Cylinder", { 0.8, 0.52, 0.52 }, { 0, 0.3, 0, 0, 0, 90 }, { 200, 236, 230 }, "Glass", 0.45),
				P("Liquid", "Cylinder", { 0.56, 0.42, 0.42 }, { 0, 0.2, 0, 0, 0, 90 }, { 255, 120, 60 }, "Neon", 0.1),
				P("Shoulder", "Cylinder", { 0.1, 0.4, 0.4 }, { 0, 0.74, 0, 0, 0, 90 }, { 200, 236, 230 }, "Glass", 0.4),
				P("Neck", "Cylinder", { 0.26, 0.24, 0.24 }, { 0, 0.88, 0, 0, 0, 90 }, { 200, 236, 230 }, "Glass", 0.4),
				P("Cork", "Cylinder", { 0.2, 0.22, 0.22 }, { 0, 1.08, 0, 0, 0, 90 }, { 150, 110, 70 }, "Wood"),
				P("Seal", "Cylinder", { 0.06, 0.3, 0.3 }, { 0, 1.0, 0, 0, 0, 90 }, { 150, 30, 30 }, "SmoothPlastic"),
			},
			Sockets = { Base = { 0, 0.3, 0 }, Tip = { 0, 1.08, 0 } },
			Skins = {
				FlaskGlass = S({ 200, 236, 230 }, "Glass", 0.45),
				VialPotion = S({ 255, 120, 60 }, "Neon", 0.1),
				FlaskCork = S({ 140, 102, 64 }, "Wood"),
				VialWax = S({ 150, 30, 30 }, "SmoothPlastic"),
				FlaskTwine = S({ 176, 146, 96 }, "Fabric"),
			},
		},
	},
	-- 광전사: 데인 액스 — 긴 자루, 얇고 넓은 초승달 날(아래로 긴 턱), 머리 쪽 쇠띠, 핏빛 룬.
	-- 두 손 사이를 벌려 쥔다(아래 손 = 자루 끝, 위 손 = 머리 쪽: 데인 액스 전사의 쥐는 법)
	Greataxe = {
		Id = "Greataxe",
		Name = "피의 양손 도끼",
		Type = "Axe2H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Haft", "Block", { 0.26, 4.9, 0.26 }, { 0, 1.35, 0, 0, 0, 0 }, WOOD_DK, "Wood"),
				P("GripLow", "Block", { 0.32, 0.8, 0.32 }, { 0, -0.2, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("GripHigh", "Block", { 0.32, 0.5, 0.32 }, { 0, 1.7, 0, 0, 0, 0 }, LEATHER, "Fabric"),
				P("ButtCap", "Block", { 0.34, 0.24, 0.34 }, { 0, -1.1, 0, 0, 45, 0 }, STEEL_DK, "Metal"),
				P("Langet", "Block", { 0.3, 0.7, 0.3 }, { 0, 2.95, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("Eye", "Block", { 0.36, 0.72, 0.46 }, { 0, 3.45, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("Neck", "Block", { 0.1, 0.7, 1.07 }, { 0, 3.45, -0.765, 0, 0, 0 }, STEEL, "Metal"),
				P("FlareTop", "Wedge", { 0.1, 0.65, 1.07 }, { 0, 4.125, -0.765, 0, 180, 0 }, STEEL, "Metal"),
				P("Beard", "Wedge", { 0.1, 0.9, 1.07 }, { 0, 2.65, -0.765, 180, 0, 0 }, STEEL, "Metal"),
				P("Edge", "Block", { 0.12, 2.25, 0.14 }, { 0, 3.325, -1.3, 0, 0, 0 }, { 226, 230, 236 }, "Metal"),
				P("Rune", "Block", { 0.14, 0.42, 0.42 }, { 0, 3.45, -0.8, 0, 0, 45 }, { 255, 50, 40 }, "Neon"),
				P("Poll", "Block", { 0.3, 0.44, 0.3 }, { 0, 3.45, 0.36, 0, 0, 0 }, STEEL_DK, "Metal"),
				P("Cap", "Wedge", { 0.24, 0.34, 0.24 }, { 0, 3.98, 0, 0, 0, 0 }, STEEL_DK, "Metal"),
			},
			Sockets = { Base = { 0, 2.3, -1.3 }, Tip = { 0, 4.4, -1.3 } },
			Skins = { Wood = S(WOOD_DK, "Wood"), Leather = S(LEATHER, "Fabric"), Steel = S(STEEL, "Metal"), Dark = S(STEEL_DK, "Metal"), Edge = S({ 226, 230, 236 }, "Metal"), Rune = S({ 255, 50, 40 }, "Neon") },
			Trail = { 255, 70, 50 },
		},
	},
	-- 광전사 새 무기(2026-12-16 사용자: "버서커 무기는 대검으로 다시 모델링"): 피의 참마대검 — 긴 두 손 자루(y -0.8 ~ 1.42, 핏빛 끈·쇠띠),
	-- 타원 코등이 y 1.5, 끝으로 넓어지는 외날(앞날 -Z, 두꺼운 등 +Z), 붉은 룬 피 홈. 데인 액스 모션(Axe2H — 오른손 y -0.15 ~ 1.15,
	-- 왼손 y -0.5)을 그대로 쓰도록 자루가 두 손 자리를 다 덮는다. 블렌더 models/weapons/hq_Bloodsword.py
	Bloodsword = {
		Id = "Bloodsword",
		Name = "피의 참마대검",
		Type = "Axe2H",
		Main = {
			Hand = "Right",
			-- 2026-12-18 사용자 "손잡이 부분은 1/4정도만 남게": 온 길이 6.45(y -1.15~5.3) 중 손잡이+자루끝 1.45
			Parts = {
				P("Grip", "Block", { 0.24, 1.22, 0.26 }, { 0, -0.31, 0, 0, 0, 0 }, { 112, 20, 22 }, "Fabric"),
				P("Pommel", "Block", { 0.34, 0.23, 0.42 }, { 0, -1.03, 0, 0, 0, 0 }, { 72, 68, 68 }, "Metal"),
				P("Guard", "Block", { 0.5, 0.2, 1.66 }, { 0, 0.4, -0.05, 0, 0, 0 }, { 72, 68, 68 }, "Metal"),
				P("Blade", "Block", { 0.16, 4.2, 1.12 }, { 0, 2.6, 0, 0, 0, 0 }, { 58, 54, 56 }, "Metal"),
				P("Edge", "Block", { 0.07, 4.6, 0.26 }, { 0, 2.8, -0.68, 2, 0, 0 }, { 200, 202, 208 }, "Metal"),
				P("Rune", "Block", { 0.18, 2.4, 0.08 }, { 0, 2.2, 0.22, 0, 0, 0 }, { 255, 46, 34 }, "Neon"),
			},
			Skins = {
				BloodSteel = S({ 58, 54, 56 }, "Metal"),
				WornEdge = S({ 200, 202, 208 }, "Metal"),
				BlackIron = S({ 72, 68, 68 }, "Metal"),
				DarkLeather = S({ 52, 34, 28 }, "Leather"),
				BloodCord = S({ 112, 20, 22 }, "Fabric"),
				BloodRune = S({ 255, 46, 34 }, "Neon"),
			},
			Sockets = { Base = { 0, 0.75, -0.07 }, Tip = { 0, 5.2, -0.5 } },
			Trail = { 255, 60, 45 },
		},
	},
	-- 전쟁광 '질서' 의 츠바이핸더 2판(2026-12-24, Id 는 Claymore 그대로): 버스터와 한 쌍(검은 쇠·이 빠진 날·룬) — 저쪽이 핏빛, 이쪽이 서리빛.
	-- 큰 십자 날밑(y -1.22)과 날 사이의 감은 손잡이를 쥔다(오른손 y 0 · 왼손 y -0.7), 그 아래 쇠 자루와 도끼날 자루끝(y -2.25),
	-- 가시 갈고리 작은 날밑(y 0.55), 날 0.5~6.1 이 y 2.6 에서 한 단 좁아진다. 블렌더 models/weapons/hq_Claymore.py
	Claymore = {
		Id = "Claymore",
		Name = "츠바이핸더",
		Type = "Great2H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Grip", "Block", { 0.24, 0.9, 0.24 }, { 0, -0.09, 0, 0, 0, 0 }, { 44, 44, 50 }, "Fabric"),
				P("Cross", "Block", { 0.2, 0.2, 2.26 }, { 0, -0.67, 0, 0, 0, 0 }, { 64, 66, 72 }, "Metal"),
				P("Shaft", "Block", { 0.24, 1.3, 0.24 }, { 0, -1.4, 0, 0, 0, 0 }, { 44, 44, 50 }, "Fabric"),
				P("Pommel", "Block", { 0.18, 0.2, 0.76 }, { 0, -2.12, 0, 0, 0, 0 }, { 206, 211, 218 }, "Metal"),
				P("Hook", "Block", { 0.16, 0.24, 1.36 }, { 0, 0.55, 0, 0, 0, 0 }, { 64, 66, 72 }, "Metal"),
				P("Blade", "Block", { 0.18, 1.95, 0.64 }, { 0, 1.6, 0, 0, 0, 0 }, { 78, 83, 93 }, "Metal"),
				P("Edge", "Block", { 0.06, 1.95, 0.82 }, { 0, 1.6, 0, 0, 0, 0 }, { 206, 211, 218 }, "Metal"),
				P("Blade2", "Block", { 0.14, 3.1, 0.44 }, { 0, 4.1, 0, 0, 0, 0 }, { 78, 83, 93 }, "Metal"),
				P("Edge2", "Block", { 0.05, 3.1, 0.6 }, { 0, 4.1, 0, 0, 0, 0 }, { 206, 211, 218 }, "Metal"),
				P("PointF", "Wedge", { 0.05, 0.46, 0.3 }, { 0, 5.87, -0.15, 0, 0, 0 }, { 206, 211, 218 }, "Metal"),
				P("PointB", "Wedge", { 0.05, 0.46, 0.3 }, { 0, 5.87, 0.15, 0, 180, 0 }, { 206, 211, 218 }, "Metal"),
				P("Rune", "Block", { 0.16, 2.6, 0.05 }, { 0, 4.05, 0, 0, 0, 0 }, { 150, 214, 240 }, "Neon"),
			},
			Skins = {
				ClayIron = S({ 64, 66, 72 }, "Metal"),
				ClayBlade = S({ 78, 83, 93 }, "Metal"),
				ClayEdge = S({ 206, 211, 218 }, "Metal"),
				ClayLeather = S({ 44, 44, 50 }, "Leather"),
				ClayCord = S({ 92, 108, 130 }, "Fabric"),
				ClayRune = S({ 150, 214, 240 }, "Neon"),
			},
			Sockets = { Base = { 0, 0.9, 0 }, Tip = { 0, 6.05, 0 } },
			Trail = { 206, 216, 228 },
		},
	},
	-- 퍼펫티어 무기(2026-12-16, 사양 "사용 무기: 실"): 실 꿴 큰 바늘 — 은 바늘 날(밑동 바늘귀에 실 세 바퀴), 날밑 = 마리오네트 조종 십자
	-- (짙은 나무·놋쇠 고리 여섯·라벤더 보석, 고리 사이 늘어진 실), 손잡이 = 실패, 폼멜 = 은 골무. 레이피어 치수 그대로라
	-- 모션은 퍼펫티어 전용(2026-12-26). 블렌더 models/weapons/hq_Needle.py
	Needle = {
		Id = "Needle",
		Name = "실 꿴 바늘",
		Type = "Thrust1H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Blade", "Cylinder", { 3.7, 0.08, 0.08 }, { 0, 2.7, 0, 0, 0, 90 }, { 222, 226, 234 }, "Metal"),
				P("Cross", "Block", { 1.3, 0.1, 0.1 }, { 0, 0.44, 0, 0, 0, 0 }, { 74, 52, 38 }, "Wood"),
				P("CrossZ", "Block", { 0.1, 0.1, 0.7 }, { 0, 0.44, 0, 0, 0, 0 }, { 74, 52, 38 }, "Wood"),
				P("Spool", "Cylinder", { 0.62, 0.2, 0.2 }, { 0, 0.02, 0, 0, 0, 90 }, { 216, 198, 240 }, "Fabric"),
				P("Thimble", "Ball", { 0.26, 0.26, 0.26 }, { 0, -0.44, 0, 0, 0, 0 }, { 222, 226, 234 }, "Metal"),
			},
			Skins = {
				Silver = S({ 222, 226, 234 }, "Metal"),
				DarkWood = S({ 74, 52, 38 }, "Wood"),
				Brass = S({ 206, 164, 80 }, "Metal"),
				Thread = S({ 216, 198, 240 }, "Fabric"),
				Gem = S({ 200, 180, 220 }, "Neon"),
			},
			Sockets = { Base = { 0, 0.8, 0 }, Tip = { 0, 4.55, 0 } },
			Trail = { 200, 180, 220 },
		},
	},
	-- 플로리스트 무기(2026-12-16, 사양 "사용 무기: 꽃다발"): 피로 물든 꽃다발 — 검붉은 장미·붓꽃·서향·털부처꽃, 핏방울 흐르는 상아 포장지,
	-- 검붉은 리본 손잡이 + 나비매듭. 왼손은 긴 줄기 붓꽃 한 송이. 모션은 플로리스트 전용(2026-12-26).
	-- 블렌더 models/weapons/hq_Bouquet.py
	Bouquet = {
		Id = "Bouquet",
		Name = "피로 물든 꽃다발",
		Type = "Throwable",
		Main = {
			Hand = "Right",
			Parts = {
				P("Stems", "Cylinder", { 0.9, 0.24, 0.24 }, { 0, -0.1, 0, 0, 0, 90 }, { 122, 14, 26 }, "Fabric"),
				P("Wrap", "Cylinder", { 0.7, 0.8, 0.8 }, { 0, 0.65, 0, 0, 0, 90 }, { 236, 226, 210 }, "Fabric"),
				P("Roses", "Ball", { 0.8, 0.6, 0.8 }, { 0, 1.05, 0, 0, 0, 0 }, { 122, 14, 26 }, "SmoothPlastic"),
				P("Iris", "Ball", { 0.4, 0.4, 0.4 }, { 0.2, 1.3, -0.1, 0, 0, 0 }, { 110, 52, 150 }, "SmoothPlastic"),
				P("Daphne", "Ball", { 0.34, 0.34, 0.34 }, { -0.22, 1.2, 0.1, 0, 0, 0 }, { 240, 150, 190 }, "SmoothPlastic"),
			},
			Skins = {
				Leaf = S({ 52, 86, 50 }, "SmoothPlastic"),
				Wrap = S({ 236, 226, 210 }, "Fabric"),
				Crimson = S({ 122, 14, 26 }, "SmoothPlastic"),
				Pink = S({ 240, 150, 190 }, "SmoothPlastic"),
				Violet = S({ 110, 52, 150 }, "SmoothPlastic"),
				Pollen = S({ 240, 196, 60 }, "SmoothPlastic"),
			},
			Sockets = { Base = { 0, 0.85, 0 }, Tip = { 0, 1.45, 0 } },
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("Stem", "Cylinder", { 1.1, 0.06, 0.06 }, { 0, 0.2, 0, 0, 0, 90 }, { 52, 86, 50 }, "SmoothPlastic"),
				P("Iris", "Ball", { 0.36, 0.36, 0.36 }, { 0, 0.95, 0, 0, 0, 0 }, { 110, 52, 150 }, "SmoothPlastic"),
			},
			Skins = {
				Leaf = S({ 52, 86, 50 }, "SmoothPlastic"),
				Crimson = S({ 122, 14, 26 }, "SmoothPlastic"),
				Violet = S({ 110, 52, 150 }, "SmoothPlastic"),
				Pollen = S({ 240, 196, 60 }, "SmoothPlastic"),
			},
			Sockets = { Base = { 0, 0.86, 0 }, Tip = { 0, 1.12, 0 } },
		},
	},
	-- 주인공 무기(2026-12-16 사용자: "주인공 무기는 대낫" → 12-17 "사신의 대낫같은 느낌으로" → "해골 빼" → 참고 사진 "모양만 참고해.
	-- 색깔이랑 이런 건 단색 위주로"): 사신의 대낫 3판 — 곧고 가는 쇠 자루, 머리 위로 솟았다가 앞으로 휘어 내려오는 큰 초승달 날
	-- (뿌리에 눈물 구멍 셋), 뒤로 말린 작은 갈고리, 목 톱니, 꼰 쇠 바구니 물미 + 원뿔 끝. 차가운 회청 강철 한 빛깔(명도 차이만).
	-- 쥐는 법은 월 브레이커 곡괭이 지팡이와 같다(Polearm2H). 모션은 주인공 전용(2026-12-26). 블렌더 models/weapons/hq_Scythe.py,
	-- 모양 참고 사진 models/weapons/ref/scythe_shape_ref.webp
	Scythe = {
		Id = "Scythe",
		Name = "사신의 대낫",
		Type = "Polearm2H",
		Main = {
			Hand = "Right",
			Parts = {
				P("Snath", "Block", { 0.16, 5.6, 0.16 }, { 0, 1.2, 0, 0, 0, 0 }, { 34, 36, 43 }, "Metal"),
				P("WrapA", "Block", { 0.2, 0.6, 0.2 }, { 0, 0.05, 0, 0, 0, 0 }, { 44, 46, 54 }, "Fabric"),
				P("WrapB", "Block", { 0.2, 0.5, 0.2 }, { 0, 1.35, 0, 0, 0, 0 }, { 44, 46, 54 }, "Fabric"),
				P("Head", "Block", { 0.1, 0.7, 0.9 }, { 0, 4.2, -0.15, 0, 0, 0 }, { 52, 56, 66 }, "Metal"),
				P("Blade", "Block", { 0.06, 0.4, 1.6 }, { 0, 4.25, -1.3, -14, 0, 0 }, { 52, 56, 66 }, "Metal"),
				P("BladeTip", "Wedge", { 0.06, 0.45, 0.9 }, { 0, 3.55, -2.45, 0, 180, -40 }, { 178, 186, 200 }, "Metal"),
				P("Hook", "Wedge", { 0.06, 0.5, 0.4 }, { 0, 3.8, 0.6, 0, 0, 0 }, { 52, 56, 66 }, "Metal"),
				P("Spike", "Block", { 0.12, 0.5, 0.12 }, { 0, -1.4, 0, 0, 0, 0 }, { 178, 186, 200 }, "Metal"),
			},
			Skins = {
				ReaperBlade = S({ 52, 56, 66 }, "Metal"),
				ReaperEdge = S({ 178, 186, 200 }, "Metal"),
				ReaperShaft = S({ 34, 36, 43 }, "Metal"),
				ReaperTrim = S({ 96, 102, 116 }, "Metal"),
				ReaperWrap = S({ 44, 46, 54 }, "Fabric"),
			},
			Sockets = { Base = { 0, 4.18, -0.89 }, Tip = { 0, 3.12, -2.92 } }, -- 2026-12-18 날 1.1배
			Trail = { 200, 210, 225 },
		},
	},
	--[[
		조율자(조건부 획득): 캐릭터 옆(뒤쪽)에 북두칠성 꼴로 떠서 천천히 도는 별 일곱. 손에 쥐지 않는다(Hand = Float).
		2026-10-25 사용자: "떠 있는 일곱 별" → 2026-10-30 사용자: "구 형태의 진짜 별들이 일단 국자 모양으로 캐릭터 옆에 놓여서 회전하고 있고,
		성위 한개당 그 스킬 패시브나 액티브 이름에 맞는 위치의 별이 활성화 … 활성화된 별이랑 이어질 수 있으면 잇고" →
		  · 이어서 사용자 참고 그림(검은 하늘의 파란 빛무리 북두칠성 — "별들 간격이 좁고 크기가 커서 뭔가 뭔가야") →
		    별 = 작은 흰 속점 + 카메라를 보는 파란 빛무리(겹친 동그라미 · 옅은 고리, CombatWeapons 의 BillboardGui) + 빛(PointLight).
		    가운데엔 아주 작은 Neon 공(Core)만. 블렌더 다섯 꼭지 별 메시는 쓰지 않는다.
		  · Orbit.Points = 별자리 가운데 기준 별 자리(캐릭터 공간 y 위 · z 뒤) — 참고 그림의 별 자리를 그대로 옮겼다.
		    이어서 사용자: "북두칠성은 캐릭터 주위를 공전하는거지, 회전하는 게 아니야. 키패드처럼 조작해서 공격할 수 있게 크기를 많이 줄이자" →
		    0.0022 스터드/px(폭 약 1.9 — 옛 5.7 의 1/3). 이어서 "공중에 뜬 상태에 별이 오른손 주위에 떠있어야 … 회전은 하면 안 돼" →
		    쉴 때 별자리째 오른손 둘레(손끝 0.5 위)에 떠서 손을 따라다닌다(공전·회전 없음, 천천히 떠오르내림만).
		    별자리 판은 늘 전투 카메라(오른쪽 옆)를 보는 YZ 판 그대로라 국자 꼴이 읽힌다.
		  · 순서 = BattleSkillEffects.STAR_SOURCES(메그레즈·메라크·알리오스·알카이드·미자르·페크다·두베) — [칠성]을 준 스킬·패시브와
		    이름이 같은 별이 켜진다(CombatWeapons:SetLit). Lines = 별자리 선(국자 네모 + 손잡이), 두 별이 다 켜지면 잇는다.
		  · Sizes = 실제 밝기(등급 1.8 ~ 3.3)에 따른 빛무리 크기.
	]]
	SevenStars = {
		Id = "SevenStars",
		Name = "북두의 일곱 별",
		Type = "Stars",
		Main = {
			Hand = "Float",
			Parts = {
				P("Core", "Ball", { 0.12, 0.12, 0.12 }, { 0, 0, 0, 0, 0, 0 }, { 240, 248, 255 }, "Neon"),
			},
			Sockets = { Base = { 0, 0, 0 }, Tip = { 0, 0, 0 } },
			Trail = { 255, 226, 140 },
		},
		Orbit = {
			Count = 7,
			Radius = 3,
			Height = 1.8,
			Speed = 0.35,
			Points = {
				{ 0, -0.103, -0.06 }, -- 메그레즈(국자와 손잡이가 만나는 별)
				{ 0, -0.882, -0.605 }, -- 메라크(국자 바닥 앞)
				{ 0, 0.377, 0.187 }, -- 알리오스(손잡이 첫 별)
				{ 0, 0.922, 0.979 }, -- 알카이드(손잡이 끝)
				{ 0, 0.691, 0.396 }, -- 미자르(손잡이 가운데)
				{ 0, -0.541, 0.05 }, -- 페크다(국자 바닥 뒤)
				{ 0, -0.464, -0.946 }, -- 두베(국자 입 앞)
			},
			Sizes = { 0.72, 0.86, 1, 0.96, 0.92, 0.86, 1 },
			-- 국자(두베-메라크-페크다-메그레즈-두베) + 손잡이(메그레즈-알리오스-미자르-알카이드)
			Lines = { { 7, 2 }, { 2, 6 }, { 6, 1 }, { 1, 7 }, { 1, 3 }, { 3, 5 }, { 5, 4 } },
		},
	},
	--[[
		청의 검사(조건부 획득): 자기 키만 한 대태도 + 왼손 검집. 발도술 — 칼은 대개 검집에 꽂혀 있다
		(모션 생성기 tools/combat/design/azure_gen.py 가 키마다 검집(O)과 칼(W)을 맞춰 겹친다).
		2026-10-25 사용자: "대태도처럼 보이진 않는데?" → 카타나 비율(날 3.6·폭 0.2·짧은 자루)을 대태도 비율로 키움:
		  전체 5.55(R6 키 5보다 조금 큼), 손잡이 −1.05~0.3(날의 약 1/3 — 사용자: "손잡이 비율을 조금 더 줄이자"), 코등이 반지름 0.3,
		  날 0.44~4.45(폭 0.27 → 0.22, 두께 0.065), 등(+Z) 쪽으로 깊게 휨(끝 0.34), 긴 칼끝(오키사키 4.05~4.45), 날등 쪽 홈(보히).
		  날이 향하는 쪽 -Z(약속 그대로), 날선은 밝은 띠.
		검집: 기준점 = 입 바로 아래, 입 −0.35 ~ 끝 3.78, 칼과 같은 휨 — 칼 쥔 점에서 0.79 위가 검집 기준점.
		이어서 "대태도가 좀 많이 작은 것 같은데 … 등에 매게 하고 크기를 더 키울까?" → 위 치수 전부 ×1.3(ODACHI, 비율은 그대로 —
		전체 약 7.2, R6 키의 1.45배), 검집은 몸통에 붙는다(Hand = "Back", 모션 O 값 = 몸통 공간 자리).
		2026-12-25 사용자: 등에 메면 다시 꽂을 수가 없다 → 왼 허리에 찬다(왼손이 입을 쥐고 끝은 뒤로 처진다).
	]]
	Odachi = {
		Id = "Odachi",
		Name = "푸른 대태도",
		Type = "Odachi",
		Main = {
			Hand = "Right",
			Parts = {
				PK("Tsuka", "Block", { 0.17, 1.3, 0.23 }, { 0, -0.37, 0, 0, 0, 0 }, { 30, 44, 92 }, "Fabric"),
				PK("Kashira", "Block", { 0.19, 0.09, 0.25 }, { 0, -1.06, 0, 0, 0, 0 }, { 176, 184, 204 }, "Metal"),
				PK("Fuchi", "Block", { 0.19, 0.08, 0.25 }, { 0, 0.31, 0, 0, 0, 0 }, { 176, 184, 204 }, "Metal"),
				PK("Tsuba", "Cylinder", { 0.07, 0.6, 0.6 }, { 0, 0.38, 0, 0, 0, 90 }, { 40, 46, 70 }, "Metal"),
				PK("Habaki", "Block", { 0.1, 0.14, 0.29 }, { 0, 0.49, 0, 0, 0, 0 }, { 176, 184, 204 }, "Metal"),
				PK("Blade1", "Block", { 0.065, 1.02, 0.27 }, { 0, 0.94, 0.005, 1.21, 0, 0 }, { 196, 204, 218 }, "Metal"),
				PK("Edge1", "Block", { 0.04, 1.02, 0.06 }, { 0, 0.94, -0.1, 1.21, 0, 0 }, { 214, 232, 255 }, "Metal"),
				PK("Blade2", "Block", { 0.065, 1.02, 0.255 }, { 0, 1.94, 0.048, 3.63, 0, 0 }, { 196, 204, 218 }, "Metal"),
				PK("Edge2", "Block", { 0.04, 1.02, 0.06 }, { 0, 1.94, -0.05, 3.63, 0, 0 }, { 214, 232, 255 }, "Metal"),
				PK("Blade3", "Block", { 0.065, 1.02, 0.24 }, { 0, 2.94, 0.132, 6.03, 0, 0 }, { 196, 204, 218 }, "Metal"),
				PK("Edge3", "Block", { 0.04, 1.02, 0.06 }, { 0, 2.94, 0.042, 6.03, 0, 0 }, { 214, 232, 255 }, "Metal"),
				PK("Blade4", "Block", { 0.065, 0.63, 0.22 }, { 0, 3.745, 0.231, 7.96, 0, 0 }, { 196, 204, 218 }, "Metal"),
				PK("Edge4", "Block", { 0.04, 0.63, 0.06 }, { 0, 3.745, 0.151, 7.96, 0, 0 }, { 214, 232, 255 }, "Metal"),
				PK("Kissaki", "Wedge", { 0.065, 0.42, 0.22 }, { 0, 4.25, 0.307, 9.15, 0, 0 }, { 214, 232, 255 }, "Metal"),
			},
			Sockets = { Base = KV({ 0, 1.0, 0 }), Tip = KV({ 0, 4.4, 0.33 }) },
			-- 블렌더 고급판(2026-12-16, models/weapons/hq_Odachi.py) 묶음
			Skins = {
				OdachiBlade = S({ 196, 204, 218 }, "Metal"),
				OdachiEdge = S({ 226, 238, 255 }, "Metal"),
				OdachiIron = S({ 40, 46, 70 }, "Metal"),
				OdachiFittings = S({ 176, 184, 204 }, "Metal"),
				OdachiWrap = S({ 30, 44, 92 }, "Fabric"),
				OdachiSame = S({ 226, 222, 208 }, "SmoothPlastic"),
			},
			Trail = { 140, 200, 255 },
		},
		Off = {
			Hand = "Back",
			Parts = {
				PK("Saya1", "Block", { 0.15, 1.08, 0.34 }, { 0, 0.175, 0.003, 0.42, 0, 0 }, { 34, 74, 168 }, "SmoothPlastic"),
				PK("Saya2", "Block", { 0.15, 1.08, 0.34 }, { 0, 1.225, 0.05, 2.96, 0, 0 }, { 34, 74, 168 }, "SmoothPlastic"),
				PK("Saya3", "Block", { 0.15, 1.08, 0.34 }, { 0, 2.275, 0.143, 5.49, 0, 0 }, { 34, 74, 168 }, "SmoothPlastic"),
				PK("Saya4", "Block", { 0.15, 1.01, 0.34 }, { 0, 3.29, 0.278, 7.9, 0, 0 }, { 34, 74, 168 }, "SmoothPlastic"),
				PK("Koiguchi", "Block", { 0.17, 0.09, 0.36 }, { 0, -0.33, 0, 0, 0, 0 }, { 176, 184, 204 }, "Metal"),
				PK("Kurikata", "Block", { 0.07, 0.14, 0.09 }, { 0.1, 0.34, 0.02, 0, 0, 0 }, { 176, 184, 204 }, "Metal"),
				PK("Sageo", "Block", { 0.05, 1.0, 0.07 }, { 0.11, 0.0, 0.06, 0, 0, -6 }, { 96, 176, 255 }, "Fabric"),
				PK("Kojiri", "Block", { 0.16, 0.14, 0.35 }, { 0, 3.74, 0.353, 8.99, 0, 0 }, { 176, 184, 204 }, "Metal"),
			},
			Sockets = { Base = KV({ 0, -0.35, 0 }), Tip = KV({ 0, 3.78, 0.36 }) },
			-- 검집은 검은 아바타와도 갈리게 밝은 청색(2026-10-25 전시장 확인 뒤 22,36,84 → 34,74,168)
			Skins = { OdachiSaya = S({ 34, 74, 168 }, "SmoothPlastic"), OdachiFittings = S({ 176, 184, 204 }, "Metal"), OdachiSageo = S({ 96, 176, 255 }, "Fabric") },
		},
	},
	--[[
		히든 보스 칼리스토의 의체(2026-10-31 사양: "손에서 칼날 나옴", 카메라는 손목에서). 직업 무기가 아니라 classWeapon 에 없다.
		무기 공간: 원점 = 팔 끝, -Z = 팔을 따라 손끝 너머(팔을 뻗으면 앞), +Y = 팔 앞면, +X = 그 팔의 바깥.
		  오른팔(W) 검: 2026-11-01 사용자 "의수 팔은 검을 끼고 있어야" — 오른팔이 블렌더 스팀펑크 의수(Combat/Callisto 옷)라
		       의수 손가락이 쥔 검(자루는 손 속) — 놋쇠 십자 가드 · 쇠 고리 · 별빛 보석 · 리카소 · 홈 · 푸른 날빛 · 끝. 찌르기·베기 모두 팔 선을 따라
		  왼손(O) 카메라: 손목 앞에 붙은 상자 + 렌즈(팔을 뻗으면 렌즈가 대상을 본다) + 플래시 — 왼팔은 재킷 소매 + 가죽 장갑
	]]
	CallistoArms = {
		Id = "CallistoArms",
		Name = "칼리스토 팔 검",
		Type = "Prosthesis",
		--[[
			2026-11-01 4판(사용자: "의수를 놓지 말고 그냥 팔을 검으로"): 소맷부리에서 날이 곧장 나온다. 모터 C0(팔 끝 · X -90°)에서 무기 -Z 가
			팔 축 아래로 이어지므로 Fixed(모션 W 값 무시)면 날이 늘 팔의 연장선. 블렌더 메시 = models/CallistoBlade.glb(build_callisto_outfit.py)
			→ WeaponMeshes.CallistoArms.Main(Blade 강철 · Fuller 푸른 혈조 · Collar 금 고리 · Edge 혈조의 별빛 일곱). 아래 Parts 는 메시가 없을 때.
			2026-11-07: 오른팔 전체가 말레니아식 금빛 의수(models/build_callisto_prosthetic.py)가 되어 그 주먹이 이 날의 슴베(팔 끝 위 0.25)를 쥔다 — 금 날밑 고리는 주먹 바로 아래. 날 기하는 그대로.
			날이 들고 나는 것(등장 컷신 시험 · 기술 동안만 나옴)은 Combat/Callisto.Blade.
		]]
		Main = {
			Hand = "Right",
			Fixed = true,
			Parts = {
				P("Collar", "Cylinder", { 0.12, 0.4, 0.4 }, { 0, 0, -0.1, 0, 90, 0 }, { 228, 186, 100 }, "Metal"),
				P("Blade", "Block", { 0.07, 0.28, 3.0 }, { 0, 0, -1.6, 0, 0, 0 }, { 208, 213, 222 }, "Metal"),
				P("Fuller", "Block", { 0.076, 0.06, 2.3 }, { 0, 0, -1.35, 0, 0, 0 }, { 42, 56, 96 }, "Metal"),
				P("Edge", "Block", { 0.08, 0.018, 1.8 }, { 0, 0, -1.25, 0, 0, 0 }, { 156, 200, 255 }, "Neon"),
				P("Point", "Block", { 0.05, 0.16, 0.3 }, { 0, 0, -3.22, 0, 0, 0 }, { 208, 213, 222 }, "Metal"),
			},
			Skins = {
				Blade = S({ 208, 213, 222 }, "Metal"),
				Fuller = S({ 42, 56, 96 }, "Metal"),
				Collar = S({ 228, 186, 100 }, "Metal"),
				Edge = S({ 156, 200, 255 }, "Neon"),
			},
			Sockets = { Base = { 0, 0, -0.3 }, Tip = { 0, 0, -3.3 } },
			Trail = { 150, 200, 255 },
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("Bracket", "Block", { 0.22, 0.3, 0.3 }, { 0, 0.32, 0.4, 0, 0, 0 }, { 70, 76, 92 }, "Metal"),
				P("Body", "Block", { 0.62, 0.42, 0.56 }, { 0, 0.6, 0.36, 0, 0, 0 }, { 40, 42, 52 }, "Metal"),
				P("Trim", "Block", { 0.64, 0.06, 0.58 }, { 0, 0.82, 0.36, 0, 0, 0 }, { 214, 178, 96 }, "Metal"),
				P("Barrel", "Cylinder", { 0.32, 0.34, 0.34 }, { 0, 0.6, -0.04, 0, 90, 0 }, { 26, 26, 32 }, "Metal"),
				P("Lens", "Cylinder", { 0.04, 0.26, 0.26 }, { 0, 0.6, -0.22, 0, 90, 0 }, { 150, 205, 255 }, "Neon"),
				P("Flash", "Block", { 0.16, 0.1, 0.12 }, { 0.2, 0.86, 0.2, 0, 0, 0 }, { 255, 250, 230 }, "Neon"),
			},
			Sockets = { Base = { 0, 0.6, 0.36 }, Tip = { 0, 0.6, -0.26 } },
		},
	},
	--[[
		칼리스토 2·3페이즈 무기: 북두칠성 망치(2026-11-01 블렌더판 — models/build_callisto_hammer.py → CallistoHammer.glb → WeaponMeshes).
		사용자: "망치 크기 더 키우고, 쥐고 있는 모션도 손봐야 — 의수마냥 손에 꽂아 놓은 느낌". 길이 4.4(자루 끝 -1.4 ~ 머리 위 3.2),
		머리 2.5 × 1.2 × 1.0. 두 손: 오른손 y 0(위 가죽) · 왼손 y -0.85(아래 가죽) — 자세는 tools/combat/design/callisto_hammer_gen.py.
		북두칠성: 자루 = 손잡이 별 셋(알카이드 자루 끝 → 미자르 + 작은 알코르 → 알리오스), 머리 = 국자 별 넷(양옆, 빛줄로 이음).
		무기 공간: 원점 = 오른손, +Y = 자루에서 머리 쪽, -Z = 앞 때리는 면. 아래 Parts 는 메시가 없을 때(같은 치수). 왼손목 카메라는 그대로 O.
	]]
	CallistoHammer = {
		Id = "CallistoHammer",
		Name = "북두칠성 망치",
		Type = "StarHammer",
		Main = {
			Hand = "Right",
			Parts = {
				P("Alkaid", "Ball", { 0.26, 0.26, 0.26 }, { 0, -1.4, 0, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("Pommel", "Block", { 0.36, 0.26, 0.36 }, { 0, -1.25, 0, 0, 45, 0 }, { 214, 178, 96 }, "Metal"),
				P("GripLow", "Block", { 0.27, 0.52, 0.27 }, { 0, -0.82, 0, 0, 45, 0 }, { 70, 46, 34 }, "Leather"),
				P("GripHigh", "Block", { 0.27, 0.62, 0.27 }, { 0, 0.01, 0, 0, 45, 0 }, { 70, 46, 34 }, "Leather"),
				P("Shaft", "Block", { 0.2, 3.3, 0.2 }, { 0, 0.47, 0, 0, 45, 0 }, { 44, 54, 96 }, "Metal"),
				P("RingMizar", "Block", { 0.32, 0.14, 0.32 }, { 0, 0.72, 0, 0, 45, 0 }, { 214, 178, 96 }, "Metal"),
				P("Mizar", "Ball", { 0.17, 0.17, 0.17 }, { 0, 0.72, -0.17, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("Alcor", "Ball", { 0.08, 0.08, 0.08 }, { 0.12, 0.86, -0.13, 0, 0, 0 }, { 230, 240, 255 }, "Neon"),
				P("RingAlioth", "Block", { 0.32, 0.14, 0.32 }, { 0, 1.62, 0, 0, 45, 0 }, { 214, 178, 96 }, "Metal"),
				P("Alioth", "Ball", { 0.18, 0.18, 0.18 }, { 0, 1.62, -0.17, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("Head", "Block", { 1.0, 1.2, 2.5 }, { 0, 2.6, 0, 0, 0, 0 }, { 44, 54, 96 }, "Metal"),
				P("FaceF", "Block", { 1.08, 1.28, 0.08 }, { 0, 2.6, -1.27, 0, 0, 0 }, { 214, 178, 96 }, "Metal"),
				P("FaceB", "Block", { 1.08, 1.28, 0.08 }, { 0, 2.6, 1.27, 0, 0, 0 }, { 214, 178, 96 }, "Metal"),
				P("BandF", "Block", { 1.06, 1.26, 0.07 }, { 0, 2.6, -1.02, 0, 0, 0 }, { 214, 178, 96 }, "Metal"),
				P("BandB", "Block", { 1.06, 1.26, 0.07 }, { 0, 2.6, 1.02, 0, 0, 0 }, { 214, 178, 96 }, "Metal"),
				-- 국자 별 넷(양 옆면) — 메그레즈(자루 쪽 아래) · 페크다(앞 아래) · 메라크(앞 위) · 두베(뒤 위)
				P("MegrezR", "Ball", { 0.17, 0.17, 0.17 }, { 0.51, 2.24, 0.68, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("PhecdaR", "Ball", { 0.17, 0.17, 0.17 }, { 0.51, 2.2, -0.8, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("MerakR", "Ball", { 0.17, 0.17, 0.17 }, { 0.51, 2.98, -0.95, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("DubheR", "Ball", { 0.19, 0.19, 0.19 }, { 0.51, 3.0, 0.74, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("MegrezL", "Ball", { 0.17, 0.17, 0.17 }, { -0.51, 2.24, 0.68, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("PhecdaL", "Ball", { 0.17, 0.17, 0.17 }, { -0.51, 2.2, -0.8, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("MerakL", "Ball", { 0.17, 0.17, 0.17 }, { -0.51, 2.98, -0.95, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("DubheL", "Ball", { 0.19, 0.19, 0.19 }, { -0.51, 3.0, 0.74, 0, 0, 0 }, { 210, 230, 255 }, "Neon"),
				P("LineBottomR", "Block", { 0.03, 0.04, 1.48 }, { 0.52, 2.22, -0.06, 0, 0, 0 }, { 150, 200, 255 }, "Neon"),
				P("LineTopR", "Block", { 0.03, 0.04, 1.69 }, { 0.52, 2.99, -0.1, 0, 0, 0 }, { 150, 200, 255 }, "Neon"),
				P("LineBottomL", "Block", { 0.03, 0.04, 1.48 }, { -0.52, 2.22, -0.06, 0, 0, 0 }, { 150, 200, 255 }, "Neon"),
				P("LineTopL", "Block", { 0.03, 0.04, 1.69 }, { -0.52, 2.99, -0.1, 0, 0, 0 }, { 150, 200, 255 }, "Neon"),
			},
			-- 블렌더 메시 묶음(CallistoHammer_Main_<묶음>)
			Skins = {
				BluedSteel = S({ 44, 54, 96 }, "Metal"),
				Gold = S({ 214, 178, 96 }, "Metal"),
				Leather = S({ 70, 46, 34 }, "Leather"),
				Glow = S({ 210, 230, 255 }, "Neon"),
				Lines = S({ 150, 200, 255 }, "Neon", 0.25),
			},
			Sockets = { Base = { 0, 2.6, 0 }, Tip = { 0, 2.6, -1.32 } },
			Trail = { 150, 200, 255 },
		},
		Off = {
			Hand = "Left",
			Parts = {
				P("Bracket", "Block", { 0.22, 0.3, 0.3 }, { 0, 0.32, 0.4, 0, 0, 0 }, { 70, 76, 92 }, "Metal"),
				P("Body", "Block", { 0.62, 0.42, 0.56 }, { 0, 0.6, 0.36, 0, 0, 0 }, { 40, 42, 52 }, "Metal"),
				P("Trim", "Block", { 0.64, 0.06, 0.58 }, { 0, 0.82, 0.36, 0, 0, 0 }, { 214, 178, 96 }, "Metal"),
				P("Barrel", "Cylinder", { 0.32, 0.34, 0.34 }, { 0, 0.6, -0.04, 0, 90, 0 }, { 26, 26, 32 }, "Metal"),
				P("Lens", "Cylinder", { 0.04, 0.26, 0.26 }, { 0, 0.6, -0.22, 0, 90, 0 }, { 150, 205, 255 }, "Neon"),
			},
			Sockets = { Base = { 0, 0.6, 0.36 }, Tip = { 0, 0.6, -0.26 } },
		},
	},
}

--[[
	전쟁광의 두 대검(2026-12-23, 회사/지시/전쟁광_모션_1.md): 질서 = 오른손 츠바이핸더 + 등 버스터, 폭동 = 오른손 버스터 + 등 츠바이핸더.
	등의 칼은 Hand = "Back"(O 값 = 몸통 공간). 종막 - 참살처럼 등의 칼을 뽑아 드는 모션은 자세의 OAt·WAt 로 매단 곳을 바꾼다
	(0 = 제자리, 1 = 오른손, 2 = 왼손, 3 = 몸통 — CombatRig.Apply).
]]
local function dual(id: string, name: string, hand: Weapon, back: Weapon): Weapon
	local main, off = table.clone(hand.Main), table.clone(back.Main)
	main.Mesh, off.Mesh, off.Hand = hand.Id, back.Id, "Back"
	-- 자취 색: 츠바이핸더 = 차가운 흰 회색 · 버스터 = 검붉음(지시서)
	for _, piece in { main, off } do
		piece.Trail = if piece.Mesh == "Bloodsword" then { 150, 20, 28 } else { 206, 216, 228 }
	end
	return { Id = id, Name = name, Type = id, Main = main, Off = off }
end
weapons.WarOrder = dual("WarOrder", "츠바이핸더", weapons.Claymore, weapons.Bloodsword)
weapons.WarRiot = dual("WarRiot", "버스터 소드", weapons.Bloodsword, weapons.Claymore)

--[[
	연금술사(2026-12-26 사용자: "가방같은 곳에 물약들을 넣어두고, 그걸 꺼내쓰는 모션 … 약병 크기가 많이 작아져야 함"):
	약병 둘을 절반 아래로 줄이고, 오른손 병은 쉴 때 가방 안(Stowed). 가방은 오른 허리(models/weapons/hq_Satchel.py, 몸통 공간).
]]
local function shrink(piece: Piece, k: number)
	piece.Scale = k
	for _, p in piece.Parts do
		for i = 1, 3 do
			p.Size[i] *= k
			p.At[i] *= k
		end
	end
	for _, v in piece.Sockets do
		for i = 1, 3 do
			v[i] *= k
		end
	end
end
shrink(weapons.Flask.Main, 0.46)
shrink(weapons.Flask.Off :: Piece, 0.52)
weapons.Flask.Main.Stowed = true
weapons.Flask.Bag = {
	Hand = "Back",
	Fixed = true,
	Mesh = "Satchel",
	Parts = {
		P("Body", "Block", { 0.46, 0.8, 1.0 }, { 1.27, -1.5, 0, 0, 0, 0 }, { 104, 66, 40 }, "Leather"),
		P("Flap", "Block", { 0.1, 0.55, 1.06 }, { 1.53, -1.42, 0, 0, 0, 0 }, { 84, 52, 32 }, "Leather"),
		P("Strap", "Block", { 0.22, 2.5, 0.06 }, { 0.1, 0.02, -0.54, 0, 0, 38 }, { 84, 52, 32 }, "Leather"),
		P("StrapBack", "Block", { 0.22, 2.5, 0.06 }, { 0.1, 0.02, 0.54, 0, 0, 38 }, { 84, 52, 32 }, "Leather"),
		P("Vial1", "Cylinder", { 0.3, 0.16, 0.16 }, { 1.2, -1.0, -0.28, 0, 0, 90 }, { 120, 230, 110 }, "Neon"),
		P("Vial2", "Cylinder", { 0.3, 0.16, 0.16 }, { 1.2, -1.0, 0.02, 0, 0, 90 }, { 255, 120, 60 }, "Neon"),
		P("Vial3", "Cylinder", { 0.3, 0.16, 0.16 }, { 1.2, -1.0, 0.3, 0, 0, 90 }, { 180, 110, 255 }, "Neon"),
	},
	Sockets = {},
	Skins = {
		Leather = S({ 104, 66, 40 }, "Leather"),
		GloveLeather = S({ 84, 52, 32 }, "Leather"),
		Brass = S({ 190, 150, 74 }, "Metal"),
		BagGlass = S({ 200, 236, 230 }, "Glass", 0.4),
		BagCork = S({ 140, 102, 64 }, "Wood"),
		BagGreen = S({ 120, 230, 110 }, "Neon", 0.1),
		BagOrange = S({ 255, 120, 60 }, "Neon", 0.1),
		BagPurple = S({ 180, 110, 255 }, "Neon", 0.1),
	},
}

-- 직업 → 기본 무기(탑에서는 이것을 자동으로 든다: 추가&수정.md `#### 탑 시스템`)
local classWeapon: { [string]: string } = {
	Musician = "Violin",
	Duelist = "Rapier",
	Quasar = "Greatsword",
	Pulsar = "Orbs",
	WallPilgrim = "PilgrimNails",
	WallMason = "MasonHammer",
	WallBreaker = "PickStaff",
	Alchemist = "Flask",
	Berserker = "WarOrder", -- 2026-12-24 두 대검(질서로 시작 — 폭동이면 ForState 가 WarRiot)
	Attuner = "SevenStars",
	AzureBlade = "Odachi",
	-- 플로리스트: 꽃다발(2026-12-16, 플라스크 치수)
	Florist = "Bouquet",
	-- 퍼펫티어: 실 꿴 바늘(2026-12-16, 레이피어 치수)
	Puppeteer = "Needle",
	-- 주인공(2026-12-16 사용자: "주인공 무기는 대낫")
	Protagonist = "Scythe",
}

local WeaponDefinitions = {}

function WeaponDefinitions.Get(id: string): Weapon?
	return weapons[id]
end

function WeaponDefinitions.ForClass(classId: string): Weapon
	return weapons[classWeapon[classId] or "Rapier"] or weapons.Rapier
end

-- 지금 상태에 드는 무기 Id. 전쟁광만 상태(스냅샷 Stacks 의 Riot = ClassResources.RIOT)에 따라 다르고, 나머지는 직업 무기 그대로
function WeaponDefinitions.ForState(classId: string, stacks: { [string]: number }?): string
	if classId == "Berserker" and stacks and (stacks.Riot or 0) > 0 then
		return "WarRiot"
	end
	return WeaponDefinitions.ForClass(classId).Id
end

function WeaponDefinitions.All(): { [string]: Weapon }
	return weapons
end

-- 이 직업의 모션이 만들어진 무기 종류(무기를 바꿔 들어도 이 종류면 직업 모션을 그대로 쓴다)
function WeaponDefinitions.ClassType(classId: string): string
	return WeaponDefinitions.ForClass(classId).Type
end

return WeaponDefinitions
