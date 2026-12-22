--!strict
-- tools/card_art/pack_sheets.py 가 만든다(손으로 고치지 않는다). 탑 능력 카드 그림의 시트와 칸 자리(px), 칸 크기는 340x256.
local CardArtSheets: { [string]: { Sheet: string, X: number, Y: number } } = {
	["Alchemist_C_AmpleMeasure"] = { Sheet = "Pilot_1", X = 0, Y = 0 },
	["Attuner_E_Oracle"] = { Sheet = "Pilot_1", X = 340, Y = 0 },
	["AzureBlade_C_Whet"] = { Sheet = "Pilot_1", X = 680, Y = 0 },
	["Duelist_R_Bloodletting"] = { Sheet = "Pilot_1", X = 0, Y = 256 },
	["Florist_C_Dandelion"] = { Sheet = "Pilot_1", X = 340, Y = 256 },
	["Musician_E_Resonance"] = { Sheet = "Pilot_1", X = 680, Y = 256 },
	["Pulsar_R_Arc"] = { Sheet = "Pilot_1", X = 0, Y = 512 },
	["Puppeteer_R_SpinningNight"] = { Sheet = "Pilot_1", X = 340, Y = 512 },
	["WallMason_E_Cathedral"] = { Sheet = "Pilot_1", X = 680, Y = 512 },
}

return CardArtSheets
