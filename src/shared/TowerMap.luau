--!strict
--[[
	TowerMap — 씨앗 하나로 탑 50층 지도를 만든다(순수 로직). 2026-12-19, 사양: 회사/탑_로그라이크_사양.md 4절.

	7층이 한 테마(TowerDefinitions.THEMES)이고 50층은 탑의 성역 보스 하나뿐이다(사용자 2026-12-19).
	지도 = 층마다 방 목록 { Lane = 1~3, Kind }. 테마마다 첫 층 전투 · 4번째 보물 · 6번째 쉼터 · 7번째 보스는 정해져 있고 나머지는 섞는다.
	다음 층으로는 옆으로 한 줄까지만 옮겨 간다. 두 길이 엇갈리는 곳은 한쪽을 막는다(Shut, 사용자 2026-12-19). 같은 씨앗이면 늘 같은 지도라 저장은 씨앗만 한다.
]]

export type RoomKind = "Battle" | "Elite" | "Boss" | "Rest" | "Shop" | "Event" | "Treasure"
-- Shut = 이 방에서 못 가는 다음 층 줄
export type Room = { Lane: number, Kind: RoomKind, Shut: { number }? }
export type Map = { { Room } }

local TowerMap = {}

TowerMap.FLOORS = 50
TowerMap.ACT = 7
TowerMap.LANES = 3
TowerMap.NAMES = {
	Battle = "전투", Elite = "정예", Boss = "보스", Rest = "쉼터", Shop = "상점", Event = "사건", Treasure = "보물",
} :: { [string]: string }

local FIXED: { [number]: RoomKind } = { [1] = "Battle", [4] = "Treasure", [6] = "Rest", [7] = "Boss" }
local WEIGHTS: { { any } } = { { "Battle", 42 }, { "Event", 24 }, { "Elite", 14 }, { "Shop", 10 }, { "Rest", 10 } }
-- 이어진 길에서 두 번 잇달아 나오지 않는 방
local NO_REPEAT: { [string]: boolean } = { Elite = true, Shop = true, Rest = true }

local function linked(a: Room, b: Room): boolean
	return math.abs(a.Lane - b.Lane) <= 1
end

-- first = 첫 테마(2층부터 정예를 만나지 않게)
local function makeAct(random: Random, first: boolean): Map
	local act: Map = {}
	for step = 1, TowerMap.ACT do
		local rooms: { Room } = {}
		-- 두 방인 층은 줄 하나를 비운다. 남은 두 줄은 어느 줄에서든 닿는다(옆으로 한 줄)
		local empty = if random:NextNumber() < 0.4 then random:NextInteger(1, TowerMap.LANES) else 0
		for lane = 1, TowerMap.LANES do
			if step == TowerMap.ACT then
				if lane == 2 then
					table.insert(rooms, { Lane = lane, Kind = "Boss" })
				end
			elseif lane ~= empty then
				local room: Room = { Lane = lane, Kind = FIXED[step] or "Battle" }
				if not FIXED[step] then
					-- 같은 층에서는 다른 종류끼리(고를 거리가 있게)
					local pool, total = {}, 0
					for _, entry in WEIGHTS do
						local kind = entry[1] :: RoomKind
						local ok = not (kind == "Elite" and first and step < 3) and not (kind == "Rest" and step == 5)
						for _, other in rooms do
							ok = ok and other.Kind ~= kind
						end
						for _, before in act[step - 1] do
							ok = ok and not (NO_REPEAT[kind] and before.Kind == kind and linked(before, room))
						end
						if ok then
							table.insert(pool, entry)
							total += entry[2]
						end
					end
					local at = random:NextNumber() * total
					for _, entry in pool do
						at -= entry[2]
						if at < 0 then
							room.Kind = entry[1]
							break
						end
					end
				end
				table.insert(rooms, room)
			end
		end
		act[step] = rooms
	end
	return act
end

local function count(act: Map, kind: RoomKind): number
	local n = 0
	for _, rooms in act do
		for _, room in rooms do
			n += if room.Kind == kind then 1 else 0
		end
	end
	return n
end

-- 나란한 두 줄이 두 층 모두 차 있으면 빗금 둘이 X 로 엇갈린다 → 하나만 남긴다. 곧게 오르는 길은 늘 남으니 막다른 방은 안 생긴다
local function uncross(map: Map, random: Random)
	for floor = 1, #map - 1 do
		for lane = 1, TowerMap.LANES - 1 do
			local left, right = TowerMap.Room(map, floor, lane), TowerMap.Room(map, floor, lane + 1)
			if left and right and TowerMap.Room(map, floor + 1, lane) and TowerMap.Room(map, floor + 1, lane + 1) then
				local from, to = left, lane + 1
				if random:NextNumber() < 0.5 then
					from, to = right, lane
				end
				from.Shut = from.Shut or {}
				table.insert(from.Shut :: { number }, to)
			end
		end
	end
end

function TowerMap.Generate(seed: number): Map
	local random = Random.new(seed)
	local map: Map = {}
	while #map < TowerMap.FLOORS - 1 do
		-- 테마마다 상점·정예가 적어도 하나. 안 나오면 그 테마만 다시
		local act
		repeat
			act = makeAct(random, #map == 0)
		until count(act, "Shop") > 0 and count(act, "Elite") > 0
		table.move(act, 1, #act, #map + 1, map)
	end
	map[TowerMap.FLOORS] = { { Lane = 2, Kind = "Boss" } }
	uncross(map, random)
	return map
end

function TowerMap.Room(map: Map, floor: number, lane: number): Room?
	for _, room in map[floor] or {} do
		if room.Lane == lane then
			return room
		end
	end
	return nil
end

-- floor 층 lane 줄에서 다음 층의 어느 방으로 갈 수 있나(0층이면 1층 전부)
function TowerMap.Next(map: Map, floor: number, lane: number?): { Room }
	local out = {}
	local here = if lane then TowerMap.Room(map, floor, lane) else nil
	for _, room in map[floor + 1] or {} do
		local shut = here ~= nil and here.Shut ~= nil and table.find(here.Shut, room.Lane) ~= nil
		if floor == 0 or lane == nil or math.abs(room.Lane - lane) <= 1 and not shut then
			table.insert(out, room)
		end
	end
	return out
end

return TowerMap
