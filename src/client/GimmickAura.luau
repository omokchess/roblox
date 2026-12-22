--!strict
--[[
	GimmickAura — 기믹이 켜진 아군을 한눈에 세 보이게 한다.
	2026-12-22 사용자: "기믹 발동중에 눈에 딱 봐도 강해보이도록 보이는 효과를 넣어야 할듯."
	켜짐 = shared/GimmickState.Active(그 직업의 강한 순간 — 별 7·핵융합, flos 14·만개, 음표 가득, 병 3, 질량 600·차징, 공명 3, 참살 준비…).
	보임 = 몸 윤곽선(Highlight) + 몸 둘레에서 오르는 불티(ParticleEmitter). 색은 직업 색. 꺼지면 바로 치운다.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GimmickState = require(ReplicatedStorage.Shared.GimmickState)

type Stacks = { [string]: number }

-- 직업 색(켜짐 조건은 shared/GimmickState — 서버가 같은 조건에 피해를 얹는다)
local COLOR: { [string]: Color3 } = {
	Attuner = Color3.fromRGB(255, 206, 110),
	Florist = Color3.fromRGB(255, 150, 196),
	Musician = Color3.fromRGB(150, 220, 255),
	Alchemist = Color3.fromRGB(150, 235, 120),
	Quasar = Color3.fromRGB(170, 150, 255),
	Pulsar = Color3.fromRGB(120, 200, 255),
	Puppeteer = Color3.fromRGB(230, 120, 255),
	WallBreaker = Color3.fromRGB(255, 150, 80),
	WallMason = Color3.fromRGB(230, 200, 150),
	Berserker = Color3.fromRGB(255, 70, 50),
}

local GimmickAura = {}

-- model 에 기믹 빛을 켜거나 끈다. classId·stacks 는 스냅샷의 그 유닛 것
function GimmickAura.Apply(model: Model?, classId: string?, stacks: Stacks?)
	if not model then
		return
	end
	local on = GimmickState.Active(classId, stacks)
	local color = classId and COLOR[classId] or Color3.new(1, 1, 1)
	local glow = model:FindFirstChild("GimmickGlow") :: Highlight?
	local root = model.PrimaryPart or model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local sparks = root and root:FindFirstChild("GimmickSparks") :: ParticleEmitter?
	if not on then
		if glow then
			glow:Destroy()
		end
		if sparks then
			sparks:Destroy()
		end
		return
	end
	if not glow then
		glow = Instance.new("Highlight")
		local h = glow :: Highlight
		h.Name = "GimmickGlow"
		h.FillTransparency = 0.7
		h.OutlineTransparency = 0
		h.DepthMode = Enum.HighlightDepthMode.Occluded
		h.Parent = model
	end
	(glow :: Highlight).OutlineColor = color;
	(glow :: Highlight).FillColor = color
	if root and not sparks then
		local e = Instance.new("ParticleEmitter")
		e.Name = "GimmickSparks"
		e.LightEmission = 1
		e.Rate = 22
		e.Lifetime = NumberRange.new(0.6, 1.1)
		e.Speed = NumberRange.new(2, 4.5)
		e.SpreadAngle = Vector2.new(25, 25)
		e.EmissionDirection = Enum.NormalId.Top
		e.Acceleration = Vector3.new(0, 3, 0)
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) })
		e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) })
		e.Shape = Enum.ParticleEmitterShape.Cylinder
		e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
		e.Parent = root
		sparks = e
	end
	if sparks then
		sparks.Color = ColorSequence.new(color)
	end
end

return GimmickAura
