# -*- coding: utf-8 -*-
"""
duelist_field_gen.py — 결투사 **필드** 모션 한 벌 생성기(2026-12-13, 회사/필드_전투돌입_사양.md).

자세값의 출처다. 손으로 Luau 를 고치지 말고 여기를 고쳐 다시 뽑는다:
  python tools/combat/design/duelist_field_gen.py      → src/shared/Combat/FieldMotions/Duelist.luau
  python tools/combat/design/duelist_field_check.py    → 발 땅 붙음·칼 관통·한 바퀴·관절 ≥ 4·박자 점검

팔다리 모델 = MotionMath 머리 주석(숨은 윗팔·허벅지 RUp·LUp·RThigh·LThigh {x,y,z,길이}).
  평소(대기·걷기·앉기)는 길이 0(붙음), 센 박(콤보·착지)·뛰기 박에서만 늘린다(권장 최대 1.0).
  팔 방향은 윗팔(RUp)에 넣고 팔뚝(RArm)은 팔꿈치 굽힘만 — 찌르기 = 같은 줄로 윗팔 길이만 늘이면 팔이 칼 선을 따라 쏘아진다.
  다리 방향은 허벅지(RThigh), 무릎 굽힘은 종아리(RLeg X-: 종아리가 뒤로 접힘).
걷기·뛰기 키 시각은 **발이 안 미끄러지게 계산**한다: 디딘 발의 땅 닿은 점이 기준 속도(Speed)로 뒤로 가도록
  자세(손으로 고른 각)마다 그 점의 z 를 재어 시각 = 이동 거리 / 속도.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMBAT = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(COMBAT))
sys.path.insert(0, COMBAT)
import posecalc as pc  # noqa: E402

OUT = os.path.join(ROOT, "src", "shared", "Combat", "FieldMotions", "Duelist.luau")
GROUND = -3.0
ENEMY = (0, 0.4, -9)  # 대기 겨눔(전투 대기와 같은 적 가슴)
WALK_SPEED = 5.0  # 걷기 기준 속도(스터드/초) — 스틱을 덜 민 느린 이동
RUN_SPEED = 16.0  # 뛰기 = 보통 이동(FieldSpeed 16)
CH = ["Root", "Torso", "Head", "RUp", "RArm", "LUp", "LArm", "RThigh", "RLeg", "LThigh", "LLeg", "W"]
POCKET = [14, -6, 10]  # 왼손 주머니(전투 대기와 같은 각)
W_LINE = [0, 0, 0, -90, 30, 0]  # 칼 = 팔 연장선, 손목 30° 돌림(전투 대기 그대로)


# ── 자세 도구 ─────────────────────────
def pose(**kw):
    P = {"Root": [0.0] * 6, "Torso": [0, 0, 0], "Head": [0, 0, 0], "RUp": [0, 0, 0, 0], "RArm": [0, 0, 0],
         "LUp": [0, 0, 0, 0], "LArm": list(POCKET), "RThigh": [0, 0, 0, 0], "RLeg": [0, 0, 0],
         "LThigh": [0, 0, 0, 0], "LLeg": [0, 0, 0], "W": list(W_LINE)}
    for k, v in kw.items():
        P[k] = [float(x) for x in v]
    return P


def cp(P, **kw):
    Q = {k: list(v) for k, v in P.items()}
    for k, v in kw.items():
        Q[k] = [float(x) for x in v]
    return Q


def corners(P, leg):
    w = pc.solve(P)[leg]
    return [w.pt((x, -1, z)) for x in (-0.5, 0.5) for z in (-0.5, 0.5)] + [w.pt((x, 1, z)) for x in (-0.5, 0.5) for z in (-0.5, 0.5)]


def foot_low(P, leg):
    return min(c[1] for c in corners(P, leg))


def contact_z(P, leg):
    """디딘 발바닥 가운데의 (z, x) — 미끄럼 계산용. 상자 발은 뒤꿈치 모서리 → 바닥 → 발끝 모서리로 구르므로
    닿은 모서리 대신 바닥 가운데를 잰다(구르는 동안 가운데가 속도대로 뒤로 가면 닿은 모서리도 거의 제자리)"""
    p = pc.solve(P)[leg].pt((0, -1, 0))
    return p[2], p[0]


def plant(P, *legs):
    """legs 중 가장 낮은 발의 가장 낮은 모서리가 땅(y -3)에 닿게 Root y 를 옮긴다"""
    P["Root"][1] += GROUND - min(foot_low(P, g) for g in legs)
    return P


def bisect(f, a, b, n=40):
    fa = f(a)
    for _ in range(n):
        m = (a + b) / 2
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def reach_ground(P, leg, span=40):
    """leg 를 땅에 닿게: 허벅지 X 를, 안 되면 무릎(종아리 X)을 지금 값 근처(±span°)에서 바꿔 가장 낮은 모서리를 땅에
    (두 발 디딤). 못 찾으면 그대로 두고 틈을 돌려준다"""
    for key in ("RThigh" if leg == "RLeg" else "LThigh", leg):
        x0 = P[key][0]

        def f(x):
            P[key][0] = x
            return foot_low(P, leg) - GROUND

        for d in range(0, span):
            for s in (1, -1):
                a, b = x0 + s * d, x0 + s * (d + 1)
                if (f(a) > 0) != (f(b) > 0):
                    P[key][0] = round(bisect(f, a, b), 2)
                    return 0.0
        P[key][0] = x0
    return foot_low(P, leg) - GROUND


def feet2(P, first=None):
    """두 발 디딤: first(없으면 낮은 발)를 땅에 놓고 다른 발의 허벅지(안 되면 무릎)를 돌려 마저 디딘다"""
    if first:
        plant(P, first)
        other = "LLeg" if first == "RLeg" else "RLeg"
    else:
        plant(P, "RLeg", "LLeg")
        other = "RLeg" if foot_low(P, "RLeg") > foot_low(P, "LLeg") else "LLeg"
    gap = reach_ground(P, other)
    assert abs(gap) < 0.06, ("두 발이 다 안 닿는다", other, gap)
    return P


def fit(P, key, idxs, cost, step=8.0):
    """P[key] 의 idxs 칸을 좌표 하강으로 cost 최소로(posecalc.reach 와 같은 방식)"""
    best = cost(P)
    while step > 0.02:
        moved = False
        for i in idxs:
            for s in (step, -step):
                P[key][i] += s
                c = cost(P)
                if c < best - 1e-12:
                    best, moved = c, True
                else:
                    P[key][i] -= s
        if not moved:
            step /= 2
    return best


def axis_cost(side, target):
    arm = "RArm" if side == "R" else "LArm"

    def cost(P):
        w = pc.solve(P)[arm]
        d = pc.norm(pc.sub(w.pt((0, -1, 0)), w.pt((0, 1, 0))))
        return pc.dist(d, pc.norm(pc.sub(target, w.pt((0, 0, 0))))) ** 2
    return cost


def aim_up(P, side, target):
    """윗팔(RUp x·y)을 돌려 팔뚝 축이 target 을 향하게(팔뚝 굽힘은 그대로)"""
    fit(P, "RUp" if side == "R" else "LUp", (0, 1), axis_cost(side, target))
    return P


def aim_fore(P, side, target):
    """팔뚝(RArm x·y, 윗팔에 대한 상대)을 돌려 팔뚝 축이 target 을 향하게 — 손을 당긴 채 칼끝만 적에게"""
    fit(P, "RArm" if side == "R" else "LArm", (0, 1), axis_cost(side, target))
    return P


def near_w(w, ref):
    """같은 회전의 두 오일러 표기 중 ref 에 가까운 것(키 사이가 짧은 길로 돈다 — MotionKit.NearWeapon)"""
    def wrap(a, r):
        return a + 360 * round((r - a) / 360)
    best = None
    for x, y, z in ((w[3], w[4], w[5]), (w[3] + 180, 180 - w[4], w[5] + 180)):
        c = (wrap(x, ref[3]), wrap(y, ref[4]), wrap(z, ref[5]))
        d = sum(abs(a - b) for a, b in zip(c, ref[3:]))
        if best is None or d < best[0]:
            best = (d, c)
    return [w[0], w[1], w[2]] + [round(v, 1) for v in best[1]]


def aim_w(P, d, ref=None):
    """칼날 축을 d(캐릭터 공간 방향)로. 날이 향하는 쪽은 지금 W 의 날 쪽을 따른다(손목이 엉뚱하게 비틀리지 않게)"""
    cf = pc.weapon_cf(P, "W")
    edge = pc.mv(cf.R, (0, 0, -1))
    w = list(pc.aim(P, "W", pc.frame(d, edge)))
    P["W"] = near_w(w, ref or P["W"])
    return P


def blade(P, n=12):
    return [pc.wpoint(P, "W", (0, 0.7 + (4.55 - 0.7) * i / (n - 1), 0)) for i in range(n)]


def mirror_leg(v):
    return [v[0], -v[1], -v[2]] + list(v[3:])


# ── 기본 자세: "너가 나를 이길 수 있을 것 같아?" (전투 대기 EG 를 새 팔다리로) ─────────────────────────
def stance(dy_torso=0.0, dz_root=0.0, larm=None, head=None, rleg=18, lleg=-10, torso=(12, -6, 0), w=None, root_y=62):
    P = pose(Root=[0, 0, dz_root, 0, root_y, 0], Torso=[torso[0] + dy_torso, torso[1], torso[2]], Head=head or [-4, -54, 4],
             RUp=[80, -45, 0, 0], RArm=[0, 0, 0], LArm=larm or POCKET,
             RThigh=[rleg, -38, 10, 0], RLeg=[-4, 0, 0], LThigh=[lleg, 0, -12, 0], LLeg=[-3, 0, 0], W=w or W_LINE)
    aim_up(P, "R", ENEMY)
    return feet2(P)


FEG = stance()


def fmt(v, name):
    def num(x, i):
        pos = (name in ("Root", "W") and i < 3) or ((name in ("RUp", "LUp", "RThigh", "LThigh")) and i == 3)
        r = round(x, 3 if pos else 1)
        if r == 0:
            r = 0
        return "%g" % r
    return "{ " + ", ".join(num(x, i) for i, x in enumerate(v)) + " }"


def key_line(t, e, P, beat, note, chans=CH, indent="\t\t\t"):
    es = ', e = "%s"' % e if e else ""
    body = ", ".join("%s = %s" % (c, fmt(P[c], c)) for c in chans)
    return "%s{ t = %g%s, %s }, -- [%s] %s" % (indent, round(t, 3), es, body, beat, note)




# ════════════════ 모션 ════════════════
# 키 = (t, 곡선, 자세, 박, 설명). 박 = 그 키로 가는 박의 세기(M1). 되풀이는 Smooth(키에서 멈추지 않는 곡선)라 곡선을 안 적는다.

def idle():
    """대기: 전투 대기(EG)의 숨을 새 팔다리로 — 들숨[강]·멈춤[약]·뒷발로 무게[중]·앞발로 되돌아 턱을 내리며 칼끝 까딱[강]·가라앉음[약]"""
    spec = [
        (0.0, dict(torso=(10, -6, -1), head=[-3, -53, 3], larm=[12, -6, 9], w=[0, 0, 0, -89.5, 30, -1]), "약", "날숨 끝, 가라앉음"),
        (0.9, dict(torso=(15, -6, 1), head=[-6, -54, 5], larm=[16, -6, 11], w=[0, 0, 0, -88, 30, 2]), "강", "들숨 끝: 가슴 펴고 턱을 듦"),
        (1.4, dict(torso=(13.5, -7.5, 0), head=[-4.5, -55.5, 3.5], larm=[14, -6, 9.5], dz_root=0.03, w=[0, 0, 0, -89.5, 30, 0]), "약", "숨 멈춤 — 살짝 풀림"),
        (2.2, dict(torso=(11.5, -7, -0.5), head=[-4, -55, 3.5], larm=[13, -6, 9.5], dz_root=0.04, rleg=16, lleg=-8, w=[0, 0, 0, -90.5, 30, 0]), "중", "내쉬며 뒷발로 무게"),
        (2.85, dict(torso=(10.5, -5, -1), head=[-2, -52.5, 3], larm=[12.5, -6, 9], dz_root=-0.03, rleg=20, lleg=-12, w=[0, 0, 0, -84, 30, -0.5]), "강", "앞발로 되돌아 턱을 내려 봄, 칼끝 까딱"),
    ]
    keys = [(t, None, stance(**kw), b, n) for t, kw, b, n in spec]
    return dict(Duration=3.6, Loop=True, Smooth=True, keys=keys)


def locomotion(spec, speed, half, arms, upper, flight=None):
    """걷기·뛰기 한 주기. spec = 첫 반(오른발 디딤)의 키: (이름, 박, 디딤?, 디딘 다리(θ,y,κ,길이), 든 다리(θ,y,κ,길이), 몸 deltas)
    둘째 반은 다리·골반·몸통 돌림을 좌우로 뒤집는다. arms(half, i) → (RUp, RArm, W 방향, LArm, LUp).
    시각: 첫 반의 디딘(오른)발 땅 닿은 점 z 가 speed 로 뒤로 가게 — 디딤 키는 계산, 뜬 키는 frac(반 주기에 대한 몫)."""
    poses = []
    for h in (0, 1):
        s = 1 if h == 0 else -1
        for i, (name, beat, planted, st, sw, up) in enumerate(spec):
            R = (st, sw) if h == 0 else (sw, st)
            rt, rl = [R[0][0], R[0][1] * s, 0, R[0][3]], [R[0][2], 0, 0]
            lt, ll = [R[1][0], -R[1][1] * s if h == 0 else R[1][1], 0, R[1][3]], [R[1][2], 0, 0]
            # 발끝 바깥(오른 허벅지 Y-, 왼 Y+): 디딘·든 다리 모두 같은 몫
            rt[1], lt[1] = -abs(R[0][1]), abs(R[1][1])
            ry = up["yaw"] * s
            ty = upper["ty"] - 1.6 * ry
            tz = up.get("tz", 0) * s
            P = pose(Root=[up.get("x", 0) * s, 0, up.get("z", 0), up.get("rx", 0), ry, 0],
                     Torso=[upper["tx"] + up.get("dtx", 0), ty, tz],
                     Head=[upper["hx"] - up.get("dtx", 0), -(ry + ty) + upper.get("hy", 0), -tz],
                     RThigh=rt, RLeg=rl, LThigh=lt, LLeg=ll)
            rup, rarm, wdir, larm, lup = arms(h, i)
            P["RUp"], P["RArm"], P["LArm"], P["LUp"] = [float(x) for x in rup], [float(x) for x in rarm], [float(x) for x in larm], [float(x) for x in lup]
            stand = "RLeg" if h == 0 else "LLeg"
            if planted == 2:  # 두 발 디딤(디딤 순간): 뒷발 발끝도 땅에
                feet2(P)
            elif planted:
                plant(P, stand)
                P["Root"][1] += up.get("lift", 0)  # 발끝이 막 떠나는 키(디딤 시각 계산은 그대로)
            poses.append([name, beat, planted, P, up])
    # 뜬 키(planted 0): 앞뒤 디딘 키 높이 + 뜀 높이
    for i, (name, beat, planted, P, up) in enumerate(poses):
        if not planted:
            a, b = poses[i - 1][3], poses[(i + 1) % len(poses)][3]
            P["Root"][1] = max(a["Root"][1], b["Root"][1]) + up.get("rise", 0)
    # 둘째 반의 오른발 디딤 자리는 첫 반 왼발 것을 뒤집은 것 → 첫 반만 재면 된다
    n = len(spec)
    z = [contact_z(poses[i][3], "RLeg")[0] for i in range(n)]
    zl0 = contact_z(poses[0][3], "LLeg")[0]
    half_t = (zl0 - z[0]) / speed if flight is None else flight["half"]
    times = []
    for i, (name, beat, planted, st, sw, up) in enumerate(spec):
        if planted:
            times.append((z[i] - z[0]) / speed)
        else:
            times.append(up["frac"] * half_t)
    keys = []
    for i, (name, beat, planted, P, up) in enumerate(poses):
        t = times[i % n] + (half_t if i >= n else 0)
        side = "오른발" if i < n else "왼발"
        keys.append((t, None, P, beat, name.replace("@", side)))
    # 칼날: 키마다 방향을 다시 겨눈다(앞 키 W 에서 이어서 — 손목이 안 비틀리게)
    ref = list(W_LINE)
    for i, (t, e, P, beat, note) in enumerate(keys):
        aim_w(P, arms(0 if i < n else 1, i % n)[2], ref)
        ref = P["W"]
    return keys, 2 * half_t, z, times


def walk():
    """걷기(기준 5 스터드/초): 꼿꼿한 상체·턱 들고, 왼손 주머니, 칼은 낮게 앞 아래로(로우 라인 — 언제든 찌를 수 있게).
    다리는 길이 0(붙음): 보이는 다리 = 종아리라 엉덩이 관절이 무릎 노릇 — 디딜 땐 거의 곧게, 떼면 종아리가 뒤로 차오른다."""
    # (이름, 박, 디딤(2=두 발), 디딘 다리(θ, 발끝 바깥, 무릎, 길이), 든 다리, 골반·몸)
    spec = [
        # 두 발 디딤은 보이는 종아리 각이 앞뒤 같아야 둘 다 땅에 닿는다(길이 0 = 곧은 막대 다리) → ±28°
        ("@ 디딤", "강", 2, (32, 4, -4, 0), (-6, 4, -22, 0), dict(yaw=6, x=0.0, tz=-1.0, dtx=0)),
        ("내려앉음 — 뒷발 종아리가 뒤로 차오름", "약", 1, (20, 4, -8, 0), (-4, 4, -52, 0), dict(yaw=4, x=0.05, tz=-1.5, dtx=1)),
        ("지나감 — 종아리 가장 높이", "중", 1, (4, 4, -4, 0), (10, 4, -76, 0), dict(yaw=0, x=0.08, tz=-1.2, dtx=0)),
        ("밀어 올림 — 뒤꿈치 듦", "강", 1, (-8, 4, -6, 0), (42, 4, -74, 0), dict(yaw=-3, x=0.06, tz=-0.6, dtx=-0.5)),
        ("뻗음 — 앞발 내밂", "약", 1, (-12, 4, -10, 0), (42, 4, -8, 0), dict(yaw=-5, x=0.02, tz=0, dtx=0)),
    ]
    swing = [[7, 10, 14, 18, 21], [21, 18, 14, 10, 7]]  # 칼 팔: 오른다리가 앞이면 뒤로(반대 흔들기, 작게)
    tipdown = [[0.36, 0.4, 0.36, 0.33, 0.35], [0.35, 0.39, 0.36, 0.34, 0.35]]
    pocket = [[14, 15, 14, 13, 14], [14, 15, 14, 13, 14]]

    def arms(h, i):
        return ([swing[h][i], -6, 10, 0], [8, 0, 0], pc.norm((0.18, -tipdown[h][i], -1)), [pocket[h][i], -6, 10], [0, 0, 0, 0])

    keys, dur, z, times = locomotion(spec, WALK_SPEED, None, arms, dict(tx=5, ty=8, hx=3))
    return dict(Duration=round(dur, 3), Loop=True, Smooth=True, Speed=WALK_SPEED, keys=keys), z, times


def run():
    """뛰기(16 스터드/초 = 보통 이동): 상체는 꼿꼿하게 조금만 숙이고 턱은 든 채, 왼손은 주머니 그대로(여유).
    칼은 뒤로 끌며(칼끝 뒤 아래 바깥 — 다리에 안 걸리게). 뛰기 박(박차기·뜀)에 허벅지 0.55~0.6·윗팔 0.25 늘어나 떨어진다."""
    spec = [
        ("@ 디딤", "강", 1, (34, 4, -12, 0.3), (-12, 4, -100, 0.45), dict(yaw=7, x=0.0, tz=-1.0, dtx=0)),
        ("내려앉음 — 무릎에 받음", "약", 1, (6, 4, -26, 0.25), (40, 4, -118, 0.45), dict(yaw=3, x=0.05, tz=-1.5, dtx=1.5)),
        ("박차기 — 뒷다리 쭉, 발끝이 땅을 떠남, 앞 무릎 높이", "중", 1, (-30, 4, -12, 0.55), (72, 4, -84, 0.6), dict(yaw=-4, x=0.04, tz=-0.5, dtx=-1, lift=0.12)),
        ("뜀 — 종아리가 뒤로 차오르고 앞발 뻗음(가장 크게 떨어짐)", "강", 0, (-28, 4, -60, 0.6), (56, 4, -28, 0.55), dict(yaw=-6, x=0.0, tz=0, dtx=-0.5, rise=0.22, frac=0.84)),
    ]
    swing = [[-40, -32, -22, -16], [-16, -22, -32, -40]]
    stretch = [[0.1, 0.08, 0.2, 0.25], [0.1, 0.08, 0.2, 0.25]]

    def arms(h, i):
        return ([swing[h][i], -4, 18, stretch[h][i]], [22, 0, 0], pc.norm((0.32, -0.3, 1)), [14 + (1 if i == 1 else 0), -6, 10], [0, 0, 0, 0])

    keys, dur, z, times = locomotion(spec, RUN_SPEED, None, arms, dict(tx=-4, ty=6, hx=10), flight=dict(half=0.3))
    return dict(Duration=round(dur, 3), Loop=True, Smooth=True, Speed=RUN_SPEED, keys=keys), z, times


def air(P, d=None):
    """공중·자유 자세: 칼날 방향만 맞춘다"""
    if d is not None:
        aim_w(P, pc.norm(d), W_LINE)
    return P


def jump():
    """뛰어오름(Humanoid Jumping 순간 — 로블록스 점프는 누르자마자 떠서 미리 웅크릴 틈이 없다):
    박참[강] 두 다리를 쭉 펴 0.4 늘림(뛰기 박) → 무릎을 당겨 모음[중] → 풀려 떨어짐 자세로[약]"""
    k0 = pose(Root=[0, 0, 0, 0, 20, 0], Torso=[6, 4, 0], Head=[6, -24, 0], RUp=[60, -10, 30, 0.2], RArm=[10, 0, 0],
              RThigh=[-6, -4, 0, 0.4], RLeg=[-6, 0, 0], LThigh=[-12, 4, 0, 0.4], LLeg=[-8, 0, 0])
    plant(k0, "RLeg", "LLeg")
    air(k0, (0.3, 0.35, -1))
    k1 = pose(Root=[0, k0["Root"][1] + 0.35, 0, 0, 16, 0], Torso=[-4, 4, 0], Head=[12, -20, 0], RUp=[70, -10, 60, 0.25], RArm=[14, 0, 0],
              RThigh=[58, -4, 0, 0.45], RLeg=[-96, 0, 0], LThigh=[38, 4, 0, 0.4], LLeg=[-84, 0, 0])
    air(k1, (0.6, 0.1, -1))
    k2 = fall_pose(0)
    return dict(Duration=0.32, BlendIn=0.04, BlendOut=0.12, keys=[
        (0, None, k0, "강", "박참: 두 다리 쭉(허벅지 0.4 — 땅을 밀어냄), 칼 팔이 따라 솟음"),
        (0.13, "cubicOut", k1, "중", "무릎을 당겨 모음 — 종아리가 뒤로 접히고 칼 팔은 옆으로 균형"),
        (0.32, "sineInOut", k2, "약", "풀림 — 떨어짐 자세로"),
    ])


FALL = [  # (Root y, 오른 허벅지 θ·무릎, 왼 허벅지 θ·무릎, 윗팔 X·Z, 몸통 X)
    (0.3, (30, -50), (8, -28), (80, 50), 2),
    (0.35, (40, -62), (2, -20), (86, 54), 0),
    (0.32, (26, -44), (12, -32), (80, 50), 2),
    (0.3, (14, -30), (30, -48), (74, 46), 3),
    (0.33, (10, -26), (36, -56), (76, 48), 2),
]


def fall_pose(i):
    y, r, l, a, tx = FALL[i]
    P = pose(Root=[0, y, 0, 0, 14, 0], Torso=[tx, 4, 0], Head=[8, -18, 0], RUp=[a[0], -10, a[1], 0.15], RArm=[18, 0, 0],
             LArm=[20, -6, 16], RThigh=[r[0], -4, 0, 0.2], RLeg=[r[1], 0, 0], LThigh=[l[0], 4, 0, 0.2], LLeg=[l[1], 0, 0])
    return air(P, (0.5, 0.25, -1))


def fall():
    """떨어짐(되풀이): 다리는 살짝 굽혀 번갈아 젓고(허벅지 0.2), 칼 팔은 옆 앞으로 뻗어 균형, 왼손은 주머니 — 품위는 지킨다"""
    notes = [("약", "떠 있음"), ("강", "오른 무릎 당김, 칼 팔 들림"), ("약", "풀림"), ("중", "왼 무릎 당김"), ("강", "왼 무릎 가장 높이")]
    ts = [0, 0.24, 0.38, 0.6, 0.74]
    return dict(Duration=0.9, Loop=True, Smooth=True, keys=[(ts[i], None, fall_pose(i), *notes[i]) for i in range(5)])


def land():
    """착지: 받음[강] 두 발을 앞뒤로 벌려 낮게 받음(허벅지 0.3 과장 — R6 다리는 종아리 한 덩이라 쪼그리면 곧게 선 것처럼 보여
    벌림으로 낮춘다) → 가라앉음[약] → 일어섬[중] → 대기[약]. 몸통은 숙여도 턱은 끝까지 든다"""
    def crouch(ry, r, lft, L, torso, head, rup, d, larm=POCKET):
        P = pose(Root=[0, 0, 0, 0, ry, 0], Torso=torso, Head=head, RUp=rup, RArm=[16, 0, 0], LArm=larm,
                 RThigh=[r[0], -24, 8, L], RLeg=[r[1], 0, 0], LThigh=[lft[0], 2, -10, L], LLeg=[lft[1], 0, 0])
        feet2(P, "RLeg")
        return air(P, d)
    k0 = crouch(40, (40, -12), (-34, -10), 0.3, [-16, 0, 0], [24, -36, 0], [34, -10, 44, 0.15], (0.55, -0.25, -1))
    k1 = crouch(43, (46, -18), (-38, -12), 0.32, [-20, 1, 0], [27, -38, 0], [28, -12, 48, 0.15], (0.55, -0.3, -1), [16, -4, 12])
    k2 = crouch(54, (28, -6), (-20, -6), 0.08, [4, -4, 0], [4, -50, 2], [62, -32, 14, 0.05], (0.2, -0.05, -1))
    return dict(Duration=0.55, BlendIn=0.02, BlendOut=0.2, keys=[
        (0, None, k0, "강", "받음: 앞뒤로 벌려 낮게, 칼 팔은 관성으로 아래 바깥"),
        (0.09, "quadOut", k1, "약", "가라앉음 — 무릎에 더 실림"),
        (0.26, "sineOut", k2, "중", "일어섬 — 몸을 틀며 칼을 겨눔으로"),
        (0.55, "cubicInOut", FEG, "약", "대기"),
    ])


def sit():
    """앉기(광산 수레·비행선 의자, 되풀이): 등을 기대 비스듬히, 다리는 앞으로(길이 0 — R6 앉기), 오른다리를 조금 들어 바깥으로.
    칼은 무릎 위에 가로로 눕혀 오른손을 칼자루에 얹고(세우면 얼굴 앞을 지난다) 왼손은 주머니, 턱 들고 내려다봄.
    숨 = 강약중강약, 숨마다 오른발이 까딱"""
    def s(tx, hx, hy, foot, sway, larm, y=0.0):
        P = pose(Root=[0, y, 0, 0, 0, 0], Torso=[tx, -4, 0], Head=[hx, hy, 2], RUp=[40, 0, 6, 0], RArm=[0, 0, 0], LArm=larm,
                 RThigh=[82 + foot, -10, 0, 0], RLeg=[-foot, 0, 0], LThigh=[90, 6, 0, 0], LLeg=[0, 0, 0])
        aim_up(P, "R", pc.solve(P)["Torso"].pt((1.0, -0.9, -1.6)))  # 손 = 오른 무릎 위
        return air(P, (-1, -0.04 + sway, -0.3))
    spec = [
        (0.0, s(14, -8, -10, 0, 0, [8, -6, 10]), "약", "날숨 끝"),
        (1.0, s(17, -10, -12, 4, 0.02, [10, -6, 11], 0.03), "강", "들숨: 가슴 펴고 턱을 더 듦, 오른발 까딱"),
        (1.5, s(15.5, -8.5, -10, 2, 0.01, [9, -6, 10]), "약", "숨 멈춤"),
        (2.4, s(12.5, -6, -6, -2, -0.02, [7, -6, 9]), "중", "내쉼, 고개를 조금 돌림"),
        (3.1, s(12, -3, -8, 3, 0.04, [5, -5, 9]), "강", "턱을 내렸다 '흥', 발 까딱"),
    ]
    return dict(Duration=4.0, Loop=True, Smooth=True, BlendIn=0.3, BlendOut=0.3, keys=[(t, None, P, b, n) for t, P, b, n in spec])


def cock(P, rup, rarm, target=ENEMY):
    """준비: 윗팔·팔뚝을 정해(손을 당겨 내리고 팔꿈치가 보이게) 칼날만 손목으로 target 에 다시 겨눈다
    (R6 팔뚝이 2 로 길어 팔뚝째 적을 겨누면 손이 가슴 앞에 남는다 — 전투 COCK 처럼 팔은 내리고 칼끝만 적에게)"""
    P["RUp"], P["RArm"] = [float(x) for x in rup], [float(x) for x in rarm]
    return aim_w(P, pc.norm(pc.sub(target, pc.hand(P, "R"))), W_LINE)


def thrust(P, length, target=ENEMY):
    """윗팔·팔뚝을 한 줄로 target 에 겨누고 윗팔 길이를 늘린다 = 팔이 칼 선을 따라 쏘아짐"""
    P["RArm"] = [0, 0, 0]
    P["RUp"][3] = length
    P["W"] = list(W_LINE)
    aim_up(P, "R", target)
    return P


def lunge(rt, rk, lt, lk, L, z, ry, torso, head, larm=None):
    P = pose(Root=[0, 0, z, 0, ry, 0], Torso=torso, Head=head, LArm=larm or POCKET, RUp=[80, -45, 0, 0],
             RThigh=[rt, -30, 10, L], RLeg=[rk, 0, 0], LThigh=[lt, 0, -12, L], LLeg=[lk, 0, 0])
    return feet2(P, "RLeg")  # 앞발을 놓고 뒷다리로 맞춘다


def combo():
    """필드 평타 3단(부가 효과 없음, 맞으면 전투 돌입). 박자 약 → 중 → 강(M1), 3타도 필살(검 끝을 쏘아라)보다 작게(M4).
    칼은 늘 손에 있어 뽑기 없음. 화면 흔들림·섬광 없음 — 이펙트는 칼 궤적(Trail)만."""
    # 1타(약): 무게를 뒷발로 살짝 빼며 손을 당겼다가(칼끝은 적에) 앞발 구르며 짧게 찌름(윗팔 0.22)
    a1 = stance(dz_root=0.18, torso=(14, -7, 0), rleg=14, lleg=-12, head=[-6, -55, 4])
    cock(a1, [40, -40, 6, 0.12], [24, 0, 0])
    b1 = thrust(stance(dz_root=-0.28, torso=(6, -6, 0), rleg=26, lleg=-14, head=[2, -52, 2]), 0.22)
    c1 = thrust(stance(dz_root=-0.34, torso=(8, -6, 0), rleg=24, lleg=-12, head=[0, -52, 2]), 0.18)
    hit1 = dict(Duration=0.5, BlendIn=0.05, BlendOut=0.18, Window=(0.26, 0.5), Cancel=0.36, keys=[
        (0, None, FEG, "약", "겨눔"),
        (0.16, "cubicOut", a1, "중", "당김 — 무게를 뒷발로, 손을 당기고 칼끝은 적에"),
        (0.24, "expoOut", b1, "강", "찌름 — 앞발 구르며 팔이 칼 선을 따라 쏘아짐(윗팔 0.22)"),
        (0.33, "sineOut", c1, "중", "무게를 앞발로 받음"),
        (0.5, "cubicInOut", FEG, "약", "겨눔으로"),
    ], events=['{ t = 0.24, k = "Hit", i = 1 }'])
    # 2타(중): 칼끝을 아래로 감아(카바치오네) 안쪽 선으로 옮겨 당겼다가 반 런지로 찌름(윗팔 0.36·허벅지 0.25)
    a2 = stance(root_y=68, torso=(12, -4, 0), head=[-5, -58, 4])
    aim_up(a2, "R", (0.5, -2.4, -6))
    b2 = stance(root_y=74, dz_root=0.22, torso=(14, -2, 0), rleg=12, lleg=-14, head=[-6, -60, 4])
    cock(b2, [30, -20, -10, 0.2], [40, 0, 0], (-1.6, 0.6, -9))
    c2 = thrust(lunge(60, -62, -26, -4, 0.25, -0.46, 58, [-4, -6, 0], [8, -48, 2]), 0.36)
    d2 = thrust(lunge(62, -65, -28, -4, 0.25, -0.52, 57, [-6, -6, 0], [10, -47, 2]), 0.32)
    r2 = lunge(36, -30, -18, -6, 0.05, -0.22, 60, [6, -6, 0], [-2, -52, 3])  # 앞발을 끌어 돌아옴(디딤 — 보간이 땅을 안 파게)
    cock(r2, [70, -46, 0, 0], [6, 0, 0])
    hit2 = dict(Duration=0.7, BlendIn=0.04, BlendOut=0.2, Window=(0.33, 0.7), Cancel=0.52, keys=[
        (0, None, FEG, "약", "겨눔"),
        (0.08, "cubicOut", a2, "약", "칼끝을 아래로 감음(카바치오네)"),
        (0.2, "sineInOut", b2, "중", "안쪽 선으로 감아 당김 — 몸을 더 틀고 뒷발에 무게"),
        (0.3, "expoOut", c2, "강", "반 런지 찌름(윗팔 0.36, 허벅지 0.25)"),
        (0.42, "sineOut", d2, "중", "무게가 앞으로 쏠림"),
        (0.55, "sineInOut", r2, "약", "앞발을 끌어 돌아옴"),
        (0.7, "cubicInOut", FEG, "약", "겨눔으로"),
    ], events=['{ t = 0.18, k = "Trail", on = true }', '{ t = 0.3, k = "Hit", i = 2 }', '{ t = 0.46, k = "Trail", on = false }'])
    # 3타(강): 유일한 큰 준비 — 손을 오른 허리로 당기고 몸을 감아 뒷무릎에 무게를 다 싣고 버팀 → 깊은 런지(보타 룽가),
    # 팔·칼·뒷다리가 한 줄(윗팔 0.55·허벅지 0.5, 타격 정지 0.06) → 버팀 → 되돌아오며 칼끝을 튕겨 올림('흥') → 겨눔
    a3 = lunge(30, -10, -20, -20, 0, 0.38, 56, [10, -14, 0], [-8, -48, 4])
    cock(a3, [-20, -10, 18, 0.3], [62, 0, 0])
    b3 = lunge(32, -12, -22, -22, 0, 0.44, 54, [11, -16, 0.5], [-9, -46, 4])
    cock(b3, [-24, -10, 20, 0.32], [64, 0, 0])
    # 앞 허벅지는 거의 수평·종아리는 거의 수직(무릎이 발목 바로 위 — 엔진 시안 limb_stretch 의 깊은 런지), 뒷다리는 쭉.
    # R6 종아리가 길어(2) 골반은 선 키와 비슷하다 — 깊이는 다리 벌림·몸통 숙임·앞으로 나간 Root 로 보인다
    c3 = thrust(lunge(84, -90, -40, -2, 0.5, -0.66, 40, [-20, -6, 0], [18, -32, 0], larm=[-12, 0, 8]), 0.55)
    d3 = thrust(lunge(86, -93, -42, -2, 0.5, -0.72, 40, [-22, -6, 0], [20, -31, 0], larm=[-14, 0, 8]), 0.5)
    # 내딛음: 앞발이 떠서 나감(뒷발만 디딤) — 준비→런지 사이 보간이 앞발로 땅을 파지 않게
    s3 = cp(b3, Root=[0, b3["Root"][1] + 0.12, 0.05, 0, 48, 0], Torso=[2, -10, 0], Head=[4, -40, 2],
            RThigh=[70, -30, 10, 0.3], RLeg=[-60, 0, 0], LThigh=[-30, 0, -12, 0.3], LLeg=[-6, 0, 0])
    plant(s3, "LLeg")
    s3 = thrust(s3, 0.3)
    r3 = lunge(58, -56, -30, -4, 0.2, -0.45, 46, [-6, -6, 0], [6, -44, 2])  # 앞발을 끌어 돌아옴
    cock(r3, [72, -46, 0, 0.05], [6, 0, 0])
    e3 = stance(dz_root=-0.06, torso=(13, -6, 0), head=[-8, -54, 5])
    e3["RUp"][3] = 0.1
    aim_w(e3, pc.norm((0.15, 0.55, -1)), W_LINE)
    hit3 = dict(Duration=1.05, BlendIn=0.04, BlendOut=0.22, Window=None, Cancel=0.8, keys=[
        (0, None, FEG, "약", "겨눔"),
        (0.18, "cubicOut", a3, "중", "모음 — 손을 오른 허리로, 몸을 감고 뒷무릎에 무게(칼끝은 적에)"),
        (0.3, "sineInOut", b3, "약", "더 감아 버팀(준비 0.3초)"),
        (0.335, "quadIn", s3, "중", "내딛음 — 뒷발로 밀며 앞발이 떠서 나감"),
        (0.38, "expoOut", c3, "강", "런지 — 팔·칼·뒷다리 한 줄(윗팔 0.55, 허벅지 0.5)"),
        (0.55, "linear", d3, "중", "끝 자세 버팀, 무게가 앞으로 쏠림"),
        (0.66, "sineInOut", r3, "약", "앞발을 끌어 돌아옴"),
        (0.78, "cubicInOut", e3, "약", "되돌아오며 칼끝을 튕겨 올림 — 턱을 들고 '흥'"),
        (1.05, "cubicInOut", FEG, "약", "겨눔으로"),
    ], events=['{ t = 0.3, k = "Trail", on = true }', '{ t = 0.38, k = "Hit", i = 3 }', '{ t = 0.39, k = "Stop", d = 0.06 }',
               '{ t = 0.62, k = "Trail", on = false }'])
    return [hit1, hit2, hit3]


FID = ["Torso", "Head", "RUp", "RArm", "W"]


def fidgets():
    """버릇 — 물리네: 손목을 풀어 칼을 한 바퀴 돌려 받아 쥐고 칼끝을 까딱('흥'). 덮는 관절: 몸통·머리·오른팔·칼(왼손 주머니·다리는 대기 그대로)"""
    def k(torso, head, up_x, bend, w):
        P = stance(torso=torso, head=head)
        P["RUp"][0] -= up_x
        P["RArm"] = [bend, 0, 0]
        P["W"] = [0, 0, 0] + list(w)
        return P
    spec = [
        (0, None, k((12, -6, 0), [-4, -54, 4], 0, 0, (-90, 30, 0)), "약", "겨눔"),
        (0.3, "cubicOut", k((14, -4, 0), [-8, -50, 6], -18, 10, (-70, 30, -40)), "중", "손목을 풀며 팔을 들고 턱을 듦"),
        (0.48, "quadIn", k((15, -8, 1), [-6, -52, 5], -22, 6, (-300, 30, -45)), "강", "물리네 — 칼이 손목 바깥에서 한 바퀴(일부러 도는 키)"),
        (0.62, "quadOut", k((13, -6, 0), [-5, -54, 4], -6, 0, (-450, 30, -10)), "약", "받아 쥠"),
        (0.95, "backOut", k((10, -7, -1), [-2, -56, 2], -2, -3, (-442, 30, 0)), "중", "칼끝 까딱 '흥'"),
        (1.7, "cubicInOut", k((12, -6, 0), [-4, -54, 4], 0, 0, (-450, 30, 0)), "약", "겨눔"),
    ]
    return [dict(Duration=1.7, BlendIn=0.25, BlendOut=0.4, keys=spec, chans=FID)]


# ════════════════ Luau 쓰기 ════════════════
HEADER = '''--!strict
--[[
	결투사 — **필드** 모션(2026-12-13, 회사/필드_전투돌입_사양.md · 보고 회사/모션_리워크/Duelist_필드.md).
	생성기가 쓴 파일이다 — 손으로 고치지 말고 tools/combat/design/duelist_field_gen.py 를 고쳐 다시 뽑는다
	(점검: tools/combat/design/duelist_field_check.py).

	성격: 카포 페로 레이피어 결투사. "너가 나를 이길 수 있을 것 같아?" — 오른손 겨눔·왼손 주머니·턱 들고 내려다봄.
	      걷고 뛸 때도 상체는 꼿꼿, 턱은 들고, 왼손은 주머니에서 안 뺀다(여유). 칼은 늘 손에 있다(아래 Carry).
	참고(M2): 카포 페로 『Gran Simulacro』(1610) 런지·카바치오네(칼끝을 아래로 감아 반대 선으로)·아펠(앞발 구르기)·물리네(손목 돌리기).

	━━ 자료 모양(필드 애니메이터가 이대로 읽는다) ━━
	모션 하나 = 전투 모션과 같은 키 모양(MotionMath 머리 주석: Duration·Loop·Smooth·BlendIn·BlendOut·Keys·Events).
	팔다리는 숨은 윗팔·허벅지 모델(RUp·LUp·RThigh·LThigh {x,y,z,길이} + RArm·LArm·RLeg·LLeg = 팔꿈치·무릎 아래).
	  평소(Idle·Walk·Sit) 길이 0 = 옛 R6 모습, 뛰기 박·콤보 센 박·착지에서만 늘어나 떨어진다(과장).
	{
	  Carry   = { Mode = "Hand" }   무기를 평소 어떻게 지니나. "Hand" = 늘 손(W 모터 그대로, 뽑기·넣기 없음).
	                                  (다른 직업이 몸에 찰 때 쓸 모양: { Mode = "Body", Part = "Torso", At = {x,y,z,rx,ry,rz} } +
	                                   콤보 1타 사건 { k = "Draw" }·마지막 사건 { k = "Sheathe" } — 결투사는 안 씀)
	  Stance  = 자세 표            기본 자세(버릇이 안 덮는 관절의 바탕, 미리보기용)
	  Idle    = 모션(Loop)          멈춰 있을 때
	  Walk    = 모션(Loop) + Speed  느린 이동(스틱을 덜 밈). Speed = 기준 속도(스터드/초): 이 속도로 재생하면 디딘 발이 안 미끄러진다
	  Run     = 모션(Loop) + Speed  보통 이동(16). 재생 빠르기 = 실제 속도 / Speed
	  Jump    = 모션                Humanoid Jumping 순간 한 번(끝나면 바탕 Fall 로 섞여 감)
	  Fall    = 모션(Loop)          공중(Freefall)
	  Land    = 모션                Landed 순간 한 번(끝 자세 = Stance)
	  Sit     = 모션(Loop)          Seat 에 앉음(광산 수레·비행선 의자). HumanoidRootPart 는 Seat 가 둔 그대로(Root 0)
	  Combo   = { 1타, 2타, 3타 }   필드 평타. 각 타 = 모션 +
	              Events  { t, k = "Hit", i = 몇 번째 } 타격 시각(서버 판정 → 맞으면 전투 돌입) · { k = "Trail", on } 칼 궤적 ·
	                      { k = "Stop", d } 타격 정지(애니메이터 dt 를 d 초 0 — 3타만)
	              Window  { 열림, 닫힘 }  다음 타 입력 창(초). 열림 전에 누른 것은 맡아 뒀다가 열림 시각(정박)에 다음 타를 낸다.
	                      닫힘까지 입력이 없으면 콤보 끝. 3타는 nil(콤보 마지막)
	              Cancel  이동 입력으로 끊어도 되는 시각(그 전엔 이동을 받지 않는다)
	              Duration = 대기로 돌아가는 시각(그 뒤 BlendOut 동안 바탕으로 섞임). 콤보가 끝나면 다음 입력은 다시 1타
	  Fidgets = { 모션, … }         Idle 중 가끔(불규칙 간격) — 적힌 관절만 덮는다(CombatAnimator:Fidget 과 같다)
	}
	키마다 [약]/[중]/[강] = 그 키로 가는 박의 세기(M1). 걷기·뛰기 키 시각은 생성기가 발이 안 미끄러지게 계산한 값이다.
]]
'''


def motion_text(name, m, indent="\t"):
    t = indent
    out = ["%s%s = {" % (t, name) if name else "%s{" % t]
    for f in ("Duration", "Loop", "Smooth", "Speed", "BlendIn", "BlendOut"):
        if f in m:
            v = m[f]
            out.append("%s\t%s = %s," % (t, f, ("true" if v else "false") if isinstance(v, bool) else "%g" % v))
    if "Window" in m and m["Window"]:
        out.append("%s\tWindow = { %g, %g }," % (t, *m["Window"]))
    if "Cancel" in m:
        out.append("%s\tCancel = %g," % (t, m["Cancel"]))
    out.append("%s\tKeys = {" % t)
    for (tt, e, P, beat, note) in m["keys"]:
        out.append(key_line(tt, e, P, beat, note, m.get("chans", CH), t + "\t\t"))
    out.append("%s\t}," % t)
    if m.get("events"):
        out.append("%s\tEvents = {" % t)
        for ev in m["events"]:
            out.append("%s\t\t%s," % (t, ev))
        out.append("%s\t}," % t)
    out.append("%s}," % t)
    return "\n".join(out)


def build():
    w, _, _ = walk()
    r, _, _ = run()
    parts = [HEADER, "return {"]
    parts.append('\t-- 칼은 늘 손에(결투사 정체성 = 칼끝으로 겨누고 있는 사람). 뽑기·넣기 없음 — 보고서 "무기 방식"')
    parts.append('\tCarry = { Mode = "Hand" },')
    parts.append("\tStance = { %s }," % ", ".join("%s = %s" % (c, fmt(FEG[c], c)) for c in CH))
    for name, doc, m in (
        ("Idle", "대기 — 전투 대기의 숨(강약중강약)에 칼끝 까딱, 길이 0", idle()),
        ("Walk", "걷기(기준 %g) — 낮은 칼(로우 라인)·꼿꼿·턱·주머니, 디딤 ±28° 종아리, 뗀 종아리가 뒤로 차오름. 길이 0" % WALK_SPEED, w),
        ("Run", "뛰기(기준 %g) — 칼을 뒤로 끌고 주머니 손 그대로, 박차기·뜀에서 허벅지 0.55~0.6·윗팔 0.25 떨어짐" % RUN_SPEED, r),
        ("Jump", "뛰어오름 — 박참[강] → 무릎 모음[중] → 풀림[약]", jump()),
        ("Fall", "떨어짐(되풀이) — 다리 번갈아 젓기, 칼 팔로 균형", fall()),
        ("Land", "착지 — 받음[강] 앞뒤로 벌려 낮게(허벅지 0.3) → 가라앉음 → 일어섬 → 대기", land()),
        ("Sit", "앉기(되풀이) — 기대앉아 칼을 무릎 위에 가로로, 숨 강약중강약·오른발 까딱", sit()),
    ):
        parts.append("\n\t-- %s" % doc)
        parts.append(motion_text(name, m))
    parts.append("\n\t-- 필드 평타 3단: 약(짧은 찌르기, 윗팔 0.22) → 중(카바치오네 반 런지 0.36·0.25) → 강(깊은 런지 0.55·0.5, 타격 정지).\n"
                 "\t-- 크기 = 전투 스킬 아래(삼단 찌르기 끝 0.75 < 필살 1.0, M4). 부가 효과 없음, 이펙트는 칼 궤적만")
    parts.append("\tCombo = {")
    for i, m in enumerate(combo()):
        parts.append("\t\t-- %d타" % (i + 1))
        parts.append(motion_text(None, m, "\t\t"))
    parts.append("\t},")
    parts.append("\n\t-- 버릇: 물리네(칼을 손목으로 한 바퀴) 뒤 칼끝 까딱 '흥' — 몸통·머리·오른팔·칼만 덮는다")
    parts.append("\tFidgets = {")
    for m in fidgets():
        parts.append(motion_text(None, m, "\t\t"))
    parts.append("\t},")
    parts.append("}")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    text = build()
    open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print("썼다", OUT, len(text.splitlines()), "줄")
