"""전쟁광 모션(2026-12-24 — 회사/지시/전쟁광_모션_1.md). 자세·연타 표는 war_poses.py, 여기는 박자·사건·키 사이·검사.
  src/shared/Combat/Motions/Berserker.luau 를 통째로 만든다: Order(질서)·Riot(폭동) 두 묶음(CombatMotions.ByType.WarOrder·WarRiot).
키를 만드는 기계(중간 키 넣기·채널 되감기)는 청의 검사 생성기(azure_gen.py)의 앞부분을 그대로 불러 쓰고, 칼 잇는 법과 검사만 두 자루용으로 바꾼다.
쓰는 법: python tools/combat/design/war_gen.py [모션 이름 …]   (이름을 주면 그것만 짜 보고 파일은 안 쓴다. 잣대를 벗어난 곳이 있으면 종료 코드 1)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import war_poses as W  # noqa: E402
from azure_poses import add, dist, mix, mm, mv, norm, scale, sub, tr  # noqa: E402,F401

A = W.A
_src = open(os.path.join(HERE, "azure_gen.py"), encoding="utf-8").read()
_src = _src[: _src.index("head = '''--!strict")]  # 모션을 짓기 전까지 = 키 만드는 함수들
G = {"__name__": "azure_core", "__file__": os.path.join(HERE, "azure_gen.py")}
exec(compile(_src, "azure_gen.py(앞부분)", "exec"), G)
W.solve = G["solve"]  # 자세 풀이 기억(칼 점마다 다시 풀지 않게)
_rot, _lerp, _slerp6, r = G["_rot"], G["_lerp"], G["_slerp6"], G["r"]
E, STRIKE = G["E"], G["STRIKE"]
_ease0 = G["_ease"]
FLOOR = -2.96


def _same(Pa, Pb):
    return all(W.mount(Pa, s) == W.mount(Pb, s) for s in "WO")


def between(Pa, Pb, u):
    """두 자세 사이 진행도 u. 디딘 발은 못박고 옮기는 발은 든다. 손은 어깨에서 본 자리·방향을, 칼은 월드 방향을 잇고 쥔 손에 붙는다"""
    if not _same(Pa, Pb):
        return Pb if u >= 1 else Pa
    a, b = Pa["_"], Pb["_"]
    wa, wb = W.solve(Pa), W.solve(Pb)
    ra, rb = Pa["Root"], list(Pb["Root"])
    rb[4] = ra[4] + (rb[4] - ra[4] + 180) % 360 - 180  # 한 바퀴 돈 뒤에도 가까운 쪽으로
    Q = {"Root": tuple(_lerp(ra, rb, u)), "RThigh": (0, 0, 0, 0), "LThigh": (0, 0, 0, 0), "_": {"sword": a["sword"]}}
    y = ra[1] + G["lift"](Pa) + (rb[1] + G["lift"](Pb) - ra[1] - G["lift"](Pa)) * u
    Q["Root"] = (Q["Root"][0], y) + Q["Root"][2:]
    for k in ("Torso", "Head"):
        Q[k] = tuple(G["to_orient"](_rot(G["orient"](*Pa[k]).R, G["orient"](*Pb[k]).R, u)))
    for side in "RL":
        (xa, za, ha, Ra), (xb, zb, hb, Rb) = a[side + "L"], b[side + "L"]
        far = math.hypot(xb - xa, zb - za)
        m, hop = u, 0.0
        if far > 0.12 and ha < 0.05 and hb < 0.05:  # 두 키 사이에 한 걸음을 다 옮긴다: 떼고 → 옮기고 → 딛는다
            m = max(0.0, min(1.0, (u - 0.12) / 0.76))
            m = m * m * (3 - 2 * m)
            hop = min(0.4, 0.15 + 0.2 * far) * max(0.0, math.sin(math.pi * u)) ** 0.6
        rise = u
        if far > 0.12 and ha < 0.05 <= hb:  # 떼는 중: 먼저 들고 나아간다
            m, rise = u ** 1.5, u ** 0.5
        elif far > 0.12 and hb < 0.05 <= ha:  # 딛는 중: 먼저 닿을 자리로 가고 내린다
            m, rise = 1 - (1 - u) ** 1.5, 1 - (1 - u) ** 0.5
        A.put_leg(Q, side, _lerp((xa, za), (xb, zb), m), ha + (hb - ha) * rise + hop, _rot(Ra, Rb, u))
    Q["W"] = Q["O"] = (0, 0, 0, 0, 0, 0)
    if a.get("sunk") or b.get("sunk"):
        Q["_"]["sunk"] = True
    Q["WAt"], Q["OAt"] = Pa["WAt"], Pa["OAt"]
    T = W.solve(Q)["Torso"]
    for s in "WO":
        if W.mount(Pa, s) == 3:
            Q[s] = _slerp6(Pa[s], Pb[s], u)
    owner = {W.HAND_OF.get(W.mount(Pa, s)): s for s in "WO"}  # 그 손에 매달린 칼
    for side in sorted("RL", key=lambda x: x not in owner):  # 칼이 매달린 손 먼저, 거드는 손은 그 칼을 따라
        limb = side + "Arm"
        R = _rot(wa[limb].R, wb[limb].R, u)
        ea, eb = (mv(tr(w["Torso"].R), sub(w[limb].pt((0, 1, 0)), A.shoulder_pt(X, side))) for w, X in ((wa, Pa), (wb, Pb)))
        e = _lerp(ea, eb, u)
        room = dist(ea, (0, 0, 0)) * (1 - u) + dist(eb, (0, 0, 0)) * u + 0.25
        p = G["_hang_arm"](Q, side, e, R, room)
        ga, gb = a[side], b[side]
        slot = owner.get(side)
        goal = None
        if not slot and ga and gb and ga[0] == gb[0]:
            goal = W.wcf(Q, ga[0]).pt((0, ga[1] + (gb[1] - ga[1]) * u, 0))
        elif not slot and G["_arm_low"](p, R) < FLOOR:
            goal = (p[0], p[1] + FLOOR - G["_arm_low"](p, R), p[2])
        if goal:
            sh = A.shoulder_pt(Q, side)
            for _ in range(5):
                R = A.turn_to(R, norm(sub(goal, add(sh, mv(T.R, e)))))
                p = G["_hang_arm"](Q, side, e, R, room)
                e = mv(tr(T.R), add(mv(T.R, e), sub(goal, p)))
                n = dist(e, (0, 0, 0))
                e = scale(e, min(1, room / n)) if n > 1e-9 else e
            G["_hang_arm"](Q, side, e, R, room)
        if slot:
            gy = (ga[1] if ga else 0) + ((gb[1] if gb else 0) - (ga[1] if ga else 0)) * u
            Rw = _rot(W.wcf(Pa, slot).R, W.wcf(Pb, slot).R, u)
            floor = min(FLOOR, W.low(Pa, slot), W.low(Pb, slot))
            for _ in range(12):  # 칼끝이 땅을 스치면 손목으로 끝을 든다
                W.place(Q, slot, Rw, sub(p, mv(Rw, (0, gy, 0))))
                up = floor - W.low(Q, slot)
                if up < 0.01:
                    break
                d = mv(Rw, (0, 1, 0))
                Rw = mm(G["_swing"](d, norm((d[0], d[1] + up / 4 + 0.01, d[2]))), Rw)
        Q["_"][side] = (ga[0], ga[1] + (gb[1] - ga[1]) * u) if ga and gb and ga[0] == gb[0] else None
    return Q


def _blend(Pa, Pb, u):
    """재생과 같은 키 사이 자세(MotionMath.Sample)"""
    Q = {k: _lerp(Pa[k], Pb[k], u) for k in G["BODY"]}
    Q["W"], Q["O"] = _slerp6(Pa["W"], Pb["W"], u), _slerp6(Pa["O"], Pb["O"], u)
    X = Pb if u >= 1 else Pa
    a, b = Pa["_"], Pb["_"]
    grip = {s: (a[s][0], a[s][1] + (b[s][1] - a[s][1]) * u) if a.get(s) and b.get(s) and a[s][0] == b[s][0] else None for s in "RL"}
    Q["WAt"], Q["OAt"], Q["_"] = X["WAt"], X["OAt"], dict(grip, sword=X["_"]["sword"])
    return Q


def _points(P):
    w = W.solve(P)
    pts = [w[k].pt((0, h, 0)) for k in ("Torso", "Head", "RArm", "LArm", "RLeg", "LLeg") for h in (-1, 1)]
    for s in "WO":
        c = W.wcf(P, s)
        pts += [c.pt((0, h, 0)) for h in (0, 5.3)]
    return pts


BADS = {k: [] for k in ("칼이 몸을 뚫음", "두 칼이 엇갈려 뚫음", "땅 아래", "손이 자루에서 뜸", "발 미끄러짐")}


CUR = [""]  # 지금 짜는 모션(묶음.이름)
KIND = [""]  # 그 모션을 재는 잣대: 대기 · 반응 · 스킬
AIR = {"Order.Drop": [(0, 0.1)], "Riot.Drop": [(0, 0.1)]}  # 몸째 떠 있는 사이(자리는 Dash 가 옮긴다) — 땅·발 미끄러짐을 안 본다
GROUND = {"Order.Held": -2.1, "Riot.Held": -2.1}  # 들려 있을 땐 땅이 그만큼 아래(HoldAt = 칸 위 2.2)


def _limits(P, t, strong, going=False):
    """틈·빈틈·기울기를 사용자 분포와 견준다(azure_gen 과 같은 자): 보통 ≤ 75%(빈틈은 95%), 센 박 ±0.15초와 다른 자세로 가는 사이 ≤ 95%"""
    user = A.USER[KIND[0]]
    hot = any(-0.15 <= t - s <= 0.15 for s in strong)
    struck = any(-0.15 <= t - s <= 0.15 for s in G["STRIKES"].get(CUR[0], ()))
    w = G["WORST"].setdefault(CUR[0], {})
    for k, v in A.measure(P).items():
        w[k, hot] = max(w.get((k, hot), 0), v)
        top = A.STRIKE_AIR if k == "ArmAir" and struck else user[k][2 if hot or going or k.endswith("Air") else 1]
        if v > top + A.SLACK[k]:
            G["BAD"].append(f"{CUR[0]:14s} {t:6.3f} {'센 박' if hot else '보통'} {k} {v:.2f} > {top}")


def _check(out, strong=()):
    for (t0, _, a, Pa), (t1, e, b, Pb) in zip(out, out[1:]):
        G["_strikes"](Pb, t1)
        sunk = Pa["_"].get("sunk") or Pb["_"].get("sunk")  # 천지개벽: 일부러 땅에 박은 날
        n = max(1, math.ceil((t1 - t0) / 0.01 - 1e-6))
        was = None
        for j in range(n + 1):
            Q = _blend(Pa, Pb, G["_ease"](e, j / n))
            t = t0 + (t1 - t0) * j / n
            _limits(Q, t, strong, any(x < t < y for x, y in G["GOING"]))
            at = "%-14s %6.3f %s>%s " % (CUR[0], t, a, b)
            st = {"%s-%s" % k: v for k, v in W.stabs(Q).items() if v > 1}
            c, lo, off = W.clash(Q), min(9 if sunk else W.low(Q, "W"), W.low(Q, "O"), A.body_low(Q)) - GROUND.get(CUR[0], 0), W.off_grip(Q)
            air = any(x <= t <= y for x, y in AIR.get(CUR[0], ()))
            lo = 0 if air else lo
            for k, bad, v in (("칼이 몸을 뚫음", st, st), ("두 칼이 엇갈려 뚫음", c, c), ("땅 아래", lo < -3.15, (round(W.low(Q, "W"), 2), round(W.low(Q, "O"), 2), A.body_low(Q))), ("손이 자루에서 뜸", off > 0.05, round(off, 2))):
                if bad:
                    BADS[k].append(at + str(v))
            w = W.solve(Q)
            feet = [(w[k].pt((0, -1, 0)), w[k].R) for k in ("RLeg", "LLeg")]
            if was and not air:
                for (p, _r), (q, R), k in zip(was, feet, "RL"):
                    if math.hypot(p[0] - q[0], p[2] - q[2]) > 0.08 and q[1] + 3 - 0.5 * (abs(R[1][0]) + abs(R[1][2])) < 0.03:
                        BADS["발 미끄러짐"].append(at + k)
            was = feet


FULL = {}  # 모션마다 완성된 키 줄 [(t, 곡선, 이름, 자세)] — 그림이 쓴다
G.update(between=between, _blend=_blend, _points=_points, saya_clip=lambda P: W.off_grip(P) > 0.05 and all(abs(P.get(k, [0])[0] % 1) < 1e-6 for k in ("WAt", "OAt")),  # 쥔 손이 자루에서 뜨는 사이에도 키를 더 넣는다
          _check=lambda out, strong=(): (FULL.__setitem__(CUR[0], out), _check(out, strong)),
         _ease=lambda n, x: (1.0 if x >= 1 else 0.0) if n == "step" else _ease0(n, x), POSES=W.POSES, NOTES=W.NOTES, KEYS=G["KEYS"] + ["WAt", "OAt"], ONLY=[])
ONLY = sys.argv[1:] if __name__ == "__main__" else []
STAY = G["hold_time"] = {"Tajo": 0.4, "Reves": 0.42, "Estocada": 0.52, "Slam": 0.45, "Upswing": 0.5, "Kaibyaku": 0.6, "CarnageSwap": 0.35, "Carnage": 0.58}
P = W.POSES


def ev(t, k, **kw):
    """사건 한 줄"""
    def lit(v):
        return "true" if v is True else "false" if v is False else '"%s"' % v if isinstance(v, str) else "{ %s }" % ", ".join("%g" % x for x in v) if isinstance(v, (tuple, list)) else "%g" % v
    return "{ t = %s, k = \"%s\"%s }" % (r(t), k, "".join(", %s = %s" % (a, lit(v)) for a, v in kw.items()))


def make(group, name, kind, comment, spec, events=(), extra="", strikes=(), indent=3):
    """모션 하나 → 글. 사건은 시각 순서로"""
    CUR[0], KIND[0], G["CURRENT"][0] = "%s.%s" % (group, name), kind, "%s.%s" % (group, name)
    if ONLY and name not in ONLY and CUR[0] not in ONLY:
        return ""
    G["STRIKES"][CUR[0]] = list(strikes)
    events = sorted(events, key=lambda e: float(e.split("t = ")[1].split(",")[0]))
    text = G["motion"](CUR[0], comment, r(max(x[0] for x in spec)), spec, events, extra, indent)
    return text.replace("\t" * indent + CUR[0], "\t" * indent + name, 1)


def stay(name, fn, t, s):
    """후딜레이: 친 순간 t 부터 s 초 — 앞 1/3 은 무게가 실려 가라앉고, 뒤 2/3 은 힘이 빠지며 끌려온다"""
    return [(r(t + s / 3), "quadOut", name, fn(1), "[약]"), (r(t + s), E, name, fn(0.5, 1), "[약]")]


def breath(t, long, in_):
    t %= long
    return (1 - math.cos(math.pi * t / in_)) / 2 if t < in_ else (1 + math.cos(math.pi * (t - in_) / (long - in_))) / 2


# ── 대기·버릇·들림·내려놓임·맞음·막음·피함·가드·호흡 (상태마다) ─────────────────────────────────────
def common(riot):
    g = "Riot" if riot else "Order"
    base, fn = ("RIOT", W.riot) if riot else ("ORDER", W.order)
    O = "R" if riot else "O"
    long, in_ = (4.8, 1.9) if riot else (4.25, 1.9)
    out = [make(g, "Idle", "대기", "대기: " + W.NOTES[base].split(" — ")[1] + ". 숨 하나 — 들숨[중] · 날숨[약]", [
        (r(long * i / 10), None if i == 0 else E, base, fn(breath(long * i / 10, long, in_)), "[중]" if 0 < long * i / 10 <= in_ else "[약]") for i in range(11)],
        (), "\t\t\tLoop = true,\n\t\t\tSmooth = true,\n", indent=2)]
    if riot:
        fid = [(0, None, base), (0.16, E, "SHOULDER", "[강]"), (0.55, E, "SHOULDER", W.shoulder(0.12), "[약]"), (1.0, E, "SHOULDER", W.shoulder(1), "[중]"), (1.35, E, "SHOULDER", W.shoulder(0.9), "[약]"),
               (1.5, "quadIn", base, W.riot(-0.6), "[강]"), (1.75, "quadOut", base, W.riot(-0.3), "[약]"), (2.1, E, base, "[약]")]
        note, evs = "버릇 강약중강약: 버스터를 어깨에 툭 걸치고[강] · 멈칫[약] · 고개를 돌려 목을 푼다[중] · 버팀[약] · 날 끝을 땅에 툭 떨군다[강] · 숨[약]", [ev(1.49, "Fx", n="TipDust")]
    else:
        fid = [(0, None, base), (0.16, E, "SALUTE", W.salute(0), "[강]"), (0.55, E, "SALUTE", W.salute(0.15), "[약]"), (1.05, E, "SALUTE", "[중]"), (1.4, E, "SALUTE", W.salute(0.9), "[약]"),
               (1.52, "quadIn", base, W.order(-0.4), "[강]"), (1.72, "quadOut", base, W.order(-0.1), "[약]"), (2.05, E, base, "[약]")]
        note, evs = "버릇 강약중강약: 클레이모어를 얼굴 앞에 곧추세우고[강] · 멈칫[약] · 날 너머로 적을 본다[중] · 버팀[약] · 끊어 내리며 다시 겨눈다[강] · 숨[약]", [ev(0.5, "Fx", n="Glint")]
    text = make(g, "Fidget", "대기", note, fid, evs, "\t\t\t\tBlendIn = 0.2,\n\t\t\t\tBlendOut = 0.3,\n", (), 3)
    out.append("\t\tFidgets = {\n" + text.replace("\t\t\tFidget = {", "\t\t\t{", 1) + "\t\t},\n")
    swing = lambda t: -math.cos(2 * math.pi * t / 4)  # noqa: E731
    out.append(make(g, "Held", "대기", "들림: " + W.NOTES[O + "LIFT"].split(" — ")[1] + ". 좌우로 천천히 시계추 — 왼[약] · 오른[중]", [
        (t, None if t == 0 else E, O + "LIFT", W.lifted(riot, swing(t), swing(t - 0.4)), "[중]" if t == 2 else "[약]") for t in (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4)],
        (), "\t\t\tLoop = true,\n\t\t\tSmooth = true,\n", indent=2))
    out.append(make(g, "Drop", "반응", "내려놓임 강약중: " + W.NOTES[O + "LAND"].split(" — ")[1] + "[강] · 가라앉고[약] · 일어서 대기로[중]", [
        (0, None, O + "LIFT"), (0.1, "quadIn", O + "LAND", "[강]"), (0.45, E, O + "LAND", W.landed(riot, 1), "[약]"), (1.0, E, base, "[중]")],
        [ev(0.1, "Fx", n="Touchdown")] + ([ev(0.4, "Fx", n="TipDust")] if riot else []), "\t\t\tBlendIn = 0.03,\n", indent=2))
    out.append(make(g, "Hit", "반응", "피격 강약중: " + W.NOTES[O + "HIT"].split(" — ")[1] + "[강] · 팔다리가 뒤늦게 튕기고[중] · 밀리다[약] · 자세를 되잡는다[중]", [
        (0, None, base), (0.083, E, O + "HIT", W.struck(riot, 0.9, 0.1), "[강]"), (0.173, "quadOut", O + "HIT", W.struck(riot, 1.05, 1.1), "[중]"), (0.33, E, O + "HIT", W.struck(riot, 1.1, 0.85), "[약]"),
        (0.75, E, base, "[중]")], (), "\t\t\tBlendIn = 0.02,\n", indent=2))
    out.append(make(g, "Guard", "반응", "방어 강약중: " + W.NOTES[O + "WALL"].split(" — ")[1] + "[강] · 밀리며 버티고[약] · 되돌린다[중]", [
        (0, None, base), (0.14, E, O + "WALL", "[강]"), (0.26, "quadOut", O + "WALL", W.wall(riot, 1), "[약]"), (0.52, E, O + "WALL", W.wall(riot, 0.7), "[약]"), (1.0, E, base, "[중]")],
        [ev(0.13, "Fx", n="Parry")], "\t\t\tBlendIn = 0.03,\n", indent=2))
    out.append(make(g, "Dodge", "반응", "회피 강약중: " + W.NOTES[O + "SLIP"].split(" — ")[1] + "[강] · 흘러 버티고[약] · 되돌아온다[중]", [
        (0, None, base), (0.12, E, O + "SLIP", "[강]"), (0.44, "quadOut", O + "SLIP", W.slip(riot, 1), "[약]"), (1.0, E, base, "[중]")],
        [ev(0.02, "Fx", n="Sidestep")], "\t\t\tBlendIn = 0.02,\n", indent=2))
    skills = [make(g, "Guard", "반응", "가드 중강약중: 낮게 자리를 잡고[중] · " + W.NOTES[O + "WALL"].split(" — ")[1] + "[강] · 버티고[약] · 되돌린다[중]", [
        (0, None, base), (0.12, E, base, fn(-0.5), "[중]"), (0.27, E, O + "WALL", W.wall(riot, 0, 1), "[강]"), (0.42, "quadOut", O + "WALL", W.wall(riot, 1, 1), "[약]"), (0.86, E, O + "WALL", W.wall(riot, 0.7, 1), "[약]"),
        (1.35, E, base, "[중]")], [ev(0.26, "Fx", n="Parry"), ev(0.27, "Shake", a=0.15, d=0.12)]),
        make(g, "Meditate", "반응", "호흡 약중약: " + W.NOTES[O + "CALM"].split(" — ")[1] + "[약] · 크게 들이쉬고[중] · 길게 내쉰 뒤[약] 대기로[약]", [
        (0, None, base), (0.55, E, O + "CALM", W.calm(riot, 0.0), "[약]"), (0.75, E, O + "CALM", W.calm(riot, -0.1), "[약]"), (1.35, E, O + "CALM", W.calm(riot, 1), "[중]"), (2.05, E, O + "CALM", W.calm(riot, 0.1), "[약]"),
        (2.7, E, base, "[약]")], [ev(0.9, "Fx", n="Breath")])]
    return "\n".join(out), skills


# ── 스킬(한 번 치는 것) ─────────────────────────────────────────
def strike(group, name, comment, pre, hit, blow, after, gap, fx, slot="W", links=None, extra_ev=(), dash=0.2, stop=0.06, shake=(0.25, 0.2), free=None):
    """pre = 치기 전 키들(첫 키 = 대기) · hit = 친 순간 · blow = 치는 키들 · after = 뒤의 키들. 돌진은 치기 전 멈칫 안에 끝난다"""
    st = STAY[name]
    evs = [ev(0.05 if links else hit - STRIKE - dash, "Dash", to="Target", gap=gap, d=dash), ev(hit - STRIKE, "Trail", on=True, slot=slot), ev(hit, "Hit", i=1, fx=fx), ev(hit + 0.01, "Stop", d=stop),
           ev(hit + 0.01, "Shake", a=shake[0], d=shake[1]), ev(hit + 0.1, "Trail", on=False, slot=slot), ev(hit + st, "Dash", to="Home", d=0.3), *extra_ev]
    if free:
        evs.append(ev(hit + free, "Free"))  # 여기부터 다음 스킬이 끼어들 수 있다(이어 쓰면 버팀에서 바로 이어진다)
    return make(group, name if not links else name + "Link", "스킬", comment, pre + blow + after, evs, strikes=[hit])


def order_skills():
    out = []
    # 탈류(약한 스킬 — 작게)
    h = 0.62
    out.append(strike("Order", "Tajo", "탈류 약중강중약: 클레이모어를 오른 어깨 위로 세워 들고[약] · 무게를 실으며 다가가[중] · 왼 아래로 사선 한 번[강] → 가라앉고[약] 힘이 빠지고[약] → 다시 겨눈다[약]",
                      [(0, None, "ORDER"), (0.3, E, "TAJO0", "[약]"), (h - STRIKE, E, "TAJO0", W.tajo0(1), "[중]")], h, [(h, "quadOut", "TAJO", "[강]")],
                      stay("TAJO", W.tajo, h, STAY["Tajo"]) + [(r(h + STAY["Tajo"] + 0.45), E, "ORDER", "[약]")], 5, "CutHit", free=0.3))
    # 헤베스: 대기에서 / 탈류의 버팀에서(Link)
    for link in (None, "Tajo"):
        h = 0.5 if link else 0.68
        start = [(0, None, "TAJO", W.tajo(0.6, 0.6), "[약]"), (0.26, E, "REVES0", "[약]")] if link else [(0, None, "ORDER"), (0.34, E, "REVES0", "[약]")]
        out.append(strike("Order", "Reves", ("헤베스(탈류에 이어): 탈류로 흘러간 칼을 멈추지 않고 왼 허리 뒤로 감아[약]" if link else "헤베스 약중강중약: 클레이모어를 왼 허리 뒤로 감아[약]") + " · 등이 보일 만큼 틀었다가[중] · 오른 위로 되돌려 긋는다[강] → 버티고[약] 풀리고[약] → 다시 겨눈다[약]",
                          start + [(h - STRIKE, E, "REVES0", W.reves0(1), "[중]")], h, [(r(h - STRIKE * 0.5), "quadIn", "REVMID", "[강]"), (h, "quadOut", "REVES", "[강]")],
                          stay("REVES", W.reves, h, STAY["Reves"]) + [(r(h + STAY["Reves"] + 0.45), E, "ORDER", "[약]")], 5, "CutHit", links=link, free=0.32))
    # 에스토카다: 대기에서 / 헤베스의 버팀에서(Link)
    for link in (None, "Reves"):
        h = 0.72 if link else 0.86
        start = [(0, None, "REVES", W.reves(0.6, 0.6), "[약]"), (0.34, E, "ESTO0", "[중]")] if link else [(0, None, "ORDER"), (0.38, E, "ESTO0", "[중]")]
        out.append(strike("Order", "Estocada", ("에스토카다(헤베스에 이어): 오른 위로 뜬 칼을 그대로 가슴 앞에 접으며" if link else "에스토카다 중약강약: 왼쪽으로 한 발 돌아 두 손을 가슴 앞에 접고") + "[중] · 숨을 멈춘다[약] · 온몸을 실어 곧게 찌른다[강] → 꽂은 채 가라앉고[약] 풀리고[약] → 다시 겨눈다[약]",
                          start + [(h - STRIKE, E, "ESTO0", W.esto0(1), "[약]")], h, [(h, "quadOut", "ESTO", "[강]")],
                          stay("ESTO", W.esto, h, STAY["Estocada"]) + [(r(h + STAY["Estocada"] + 0.5), E, "ORDER", "[약]")], 7, "ThrustHit", links=link, stop=0.09, shake=(0.35, 0.25)))
    return out


def riot_skills():
    out = []
    h = 0.66
    out.append(strike("Riot", "Slam", "내려찍기 중약강약: 버스터를 오른 어깨에 걸머지고[중] · 뒤로 젖혀 무게를 싣다가[약] · 앞 땅에 그대로 떨어뜨린다[강] → 무릎이 받고[약] 풀리고[약] → 날 끝을 땅에 얹는다[약]",
                      [(0, None, "RIOT"), (0.32, E, "SLAM0", "[중]"), (h - STRIKE, E, "SLAM0", W.slam0(1), "[약]")], h, [(h, "quadOut", "SLAM", "[강]")],
                      stay("SLAM", W.slam, h, STAY["Slam"]) + [(r(h + STAY["Slam"] + 0.5), E, "RIOT", "[약]")], 6, "SlamHit", stop=0.09, shake=(0.5, 0.3)))
    h = 0.76
    out.append(strike("Riot", "Upswing", "올려치기 약중강중약: 낮게 웅크려 버스터를 오른 뒤 땅에 끌고[약] · 긁으며 다가가[중] · 아래에서 위로 쓸어 올린다[강] → 칼 무게에 몸이 끌려 돌고[중] 멎고[약] → 내린다[약]",
                      [(0, None, "RIOT"), (0.36, E, "UPSW0", "[약]"), (h - STRIKE, E, "UPSW0", W.upsw0(1), "[중]")], h, [(r(h - STRIKE * 0.55), "quadIn", "UPSWMID", "[강]"), (h, "quadOut", "UPSW", "[강]")],
                      [(r(h + 0.24), "quadOut", "UPSW", W.upsw(1), "[중]"), (r(h + STAY["Upswing"]), E, "UPSW", W.upsw(0.85), "[약]"), (r(h + STAY["Upswing"] + 0.55), E, "RIOT", "[약]")],
                      5, "UpHit", stop=0.07, shake=(0.4, 0.25), dash=0.26, extra_ev=[ev(h - STRIKE - 0.26, "Fx", n="Drag", d=0.3)]))
    # 천지개벽: 웅크림 → 도약 → 박아 넣음(타격) → 자루를 젖혀 → 땅을 뒤집음
    up, h = 0.56, 1.04
    AIR["Riot.Kaibyaku"] = [(up + 0.02, h)]
    lev, flip = r(h + 0.44), r(h + 0.72)
    s = r(flip + STAY["Kaibyaku"])
    out.append(make("Riot", "Kaibyaku", "스킬", "천지개벽 약중강중강약: 깊이 웅크려[약] · 뛰어올라 날 끝으로 땅을 겨누고[중] · 가파르게 박아 넣는다[강 — 타격] → 더 깊이 누르고[약] · 자루를 온몸으로 젖혀[중] · 땅을 들어 뒤집는다[강] → 젖혀진 채 버티고[약] 풀리고[약] → 날 끝을 땅에 얹는다[약]",
                    [(0, None, "RIOT"), (0.34, E, "KAI00", "[약]"), (up, E, "KAI00", W.kai00(1), "[약]"), (r(up + 0.1), "quadIn", "KAIARC", "[중]"), (r(up + 0.21), "quadOut", "KAI0", "[중]"), (r(h - STRIKE), E, "KAI0", W.kai0(1), "[약]"), (h, "quadIn", "KAI", "[강]"),
                     (r(h + 0.2), "quadOut", "KAI", W.kai(1), "[약]"), (r(lev - 0.12), "quadIn", "KAILEV", W.lever(-0.6), "[중]"), (lev, "quadOut", "KAILEV", "[중]"), (r(flip - STRIKE), E, "KAILEV", W.lever(1), "[중]"), (flip, "quadOut", "KAIUP", "[강]"),
                     (r(flip + 0.2), "quadOut", "KAIUP", W.upturn(1), "[약]"), (s, E, "KAIUP", W.upturn(0.6, 1), "[약]"), (r(s + 0.55), E, "RIOT", "[약]")],
                    [ev(up + 0.02, "Fx", n="Leap"), ev(up + 0.02, "Dash", to="Target", gap=4.2, d=r(h - up - 0.02), arc=3.2, e="sineInOut"), ev(h - STRIKE, "Trail", on=True, slot="W"), ev(h, "Hit", i=1, fx="PlungeHit"),
                     ev(h + 0.01, "Stop", d=0.1), ev(h + 0.01, "Shake", a=0.6, d=0.3), ev(h + 0.1, "Trail", on=False, slot="W"), ev(lev - 0.1, "Fx", n="GroundCreak", d=r(flip - lev + 0.1)),
                     ev(flip - 0.02, "Fx", n="GroundTurn"), ev(flip, "Stop", d=0.06), ev(flip, "Shake", a=0.9, d=0.45), ev(s, "Dash", to="Home", d=0.35)], strikes=[h, flip]))
    return out


# ── 약식 참살 · 종막 - 참살: 두 방향(든 칼 → 다른 칼) ─────────────────────────────────────────
def shifted(Q, z):
    """자세를 통째로 앞뒤 z 만큼"""
    Q = dict(Q, Root=(Q["Root"][0], Q["Root"][1], Q["Root"][2] + z) + tuple(Q["Root"][3:]), _=dict(Q["_"]))
    for side in "RL":
        x = Q["_"][side + "L"]
        Q["_"][side + "L"] = (x[0], x[1] + z) + tuple(x[2:])
    return Q


def seg(k, t, e, name, pose=None, beat="[약]"):
    k.append((r(t), e, name) + ((pose,) if pose else ()) + (beat,))


def direction(riot):
    """riot = 폭동에서 시작(버스터를 들고 있다) → (묶음, 시작 대기, 끝 대기 이름·자세(바뀐 뒤 묶음의 W·O), 바뀔 무기)"""
    W.MAIN[0] = W.BUST if riot else W.CLAY
    return ("Riot", "RIOT", "ORDER", "WarOrder") if riot else ("Order", "ORDER", "RIOT", "WarRiot")


def swap(riot):
    g, a, b, arms = direction(riot)
    h = 0.44
    s = r(h + STAY["CarnageSwap"])
    k = [(0, None, a)]
    seg(k, 0.36 - 0.02, E, "SWAP0", W.swap0(), "[중]")
    seg(k, 0.341, "step", "SWAP0", W.remount(W.swap0(), "O", 2))
    seg(k, h, E, "SWAP1", W.swap1(), "[강]")
    seg(k, h + 0.13, "quadOut", "SWAP1", W.swap1(1))
    seg(k, s, E, "SWAP1", W.swap1(0.6))
    seg(k, s + 0.12, "quadIn", "SWAP2", W.swap2(), "[중]")
    seg(k, s + 0.24, "linear", "STOW", W.stow(1, ("R", (0.4, -1.3)), ("L", W.LB), -0.2), "[중]")
    seg(k, s + 0.36, "quadOut", "SLING", W.sling(), "[강]")
    seg(k, s + 0.361, "step", "SLING", W.sling(hung=True))
    seg(k, s + 0.56, E, "TAKE", W.take())
    seg(k, s + 0.561, "step", b + "_IN", W.trade(W.take(right=True)))
    seg(k, s + 1.0, E, b)
    evs = [ev(0.1, "Fx", n="Scrape", d=0.3), ev(h - 0.28, "Dash", to="Target", gap=5, d=0.2), ev(h - STRIKE, "Trail", on=True, slot="W"), ev(h, "Hit", i=1, fx="CutHit"), ev(h + 0.01, "Stop", d=0.05),
           ev(h + 0.01, "Shake", a=0.18, d=0.15), ev(h + 0.1, "Trail", on=False, slot="W"), ev(s + 0.1, "Dash", to="Home", d=0.3), ev(s + 0.36, "Fx", n="Sling"), ev(s + 0.561, "Weapon", id=arms)]
    return make(g, "CarnageSwap", "스킬", "약식 참살 중강중강약: 든 칼을 가볍게 치켜들며 왼손은 벌써 등의 칼을 쥐고[중] · 왼 아래로 툭 긋는다[강] → 그 힘으로 왼 어깨 너머로 넘겨[중] 등에 걸고[강] · 뽑힌 칼을 오른손이 받아[약] 대기로[약]",
                k, evs, strikes=[h])


def carnage(riot):
    """약[숨·뽑기] → 중[八 자] → 연타(사이사이 작은 센 박, 0.12 → 0.05초로 빨라짐) → 멎음 → 강[20타] → 버팀[약] → 뒤로 뛰며 칼을 등에 걸고[중] → 바뀐 상태의 대기[약]"""
    g, a, b, arms = direction(riot)
    k = [(0, None, a, "[약]")]
    seg(k, 0.24, E, "BOW", W.bow())
    seg(k, 0.4, E, "BOW", W.bow(1))
    seg(k, 0.56, E, "REACH", W.draw())
    seg(k, 0.561, "step", "REACH", W.remount(W.draw(), "O", 2))
    seg(k, 0.8, "quadIn", "DRAW", W.draw(1.3, 1.0))
    seg(k, 0.91, "linear", "OVER", W.over(), "[중]")
    seg(k, 1.04, "quadOut", "BOTH", W.both(), "[중]")
    seg(k, 1.34, E, "BOTH", W.both(1))
    seg(k, 1.41, "quadIn", "GATHER", W.gather(), "[중]")
    seg(k, 1.48, "quadOut", "LAUNCH", W.launch(), "[중]")
    go = 1.55
    seg(k, go, E, "LAUNCH", W.launch(1), "[중]")
    t, hits = go, []
    for i, (dt, _name, hard, _m, _e) in enumerate(W.HITS, 1):
        hits.append(r(t + dt * W.MID))
        seg(k, hits[-1], "quadIn" if hard else "linear", "C%dM" % i, W.beat(i, 0), "[중]")
        seg(k, t + dt, "quadOut" if hard else "linear", "C%dE" % i, W.beat(i, 1), "[중]")
        t = r(t + dt)
    top = r(t + 0.12)
    still = r(top + 0.2)
    last = r(still + STRIKE)
    seg(k, t + 0.055, "quadIn", "RISE", W.rise())
    seg(k, top, "quadOut", "CROSS", W.cross())
    seg(k, still, E, "CROSS", W.cross(1))
    seg(k, still + STRIKE * 0.5, "quadIn", "XMID", W.xmid(), "[강]")
    seg(k, last, "quadOut", "XCUT", W.xcut(), "[강]")
    k += stay("XCUT", W.xcut, last, STAY["Carnage"])
    hits.append(r(still + STRIKE * 0.7))
    s, z = r(last + STAY["Carnage"]), W.z_at(19) - 0.8
    AIR[g + ".Carnage"] = [(s + 0.14, s + 0.46)]
    f, bk = ("L", W.LUNGE), ("R", W.DRAG)
    # 뒤로 훌쩍 뛰어 제자리로: 뜬 사이에 든 칼을 왼 어깨 너머로 넘겨 등에 건다
    def air(u, foot=0.0):
        z1 = z * (1 - u)
        return ("L", (-0.6, z1 - 0.6 + foot)), ("R", (0.6, z1 + 0.7 + foot)), z1
    seg(k, s + 0.05, "quadIn", "BRING1", W.bring(0, f, bk, z), "[중]")
    seg(k, s + 0.09, "linear", "BRING2", W.bring(1, f, bk, z), "[중]")
    seg(k, s + 0.14, "linear", "STOW", W.stow(0, f, bk, z), "[중]")
    f1, b1, z1 = air(0.35)
    seg(k, s + 0.25, "linear", "STOW", W.stow(1, f1, b1, z1, 0.7), "[중]")
    f1, b1, z1 = air(0.75)
    seg(k, s + 0.36, "linear", "SLING", W.sling(f1, b1, z1, up=0.6), "[중]")
    seg(k, s + 0.361, "step", "SLING", W.sling(f1, b1, z1, True, 0.6))
    fr, bl = ("R", (W.RS[0], W.RS[1])) if not riot else ("R", W.RF), ("L", W.LS if not riot else W.LB)
    seg(k, s + 0.46, "quadOut", "SLING", W.sling(fr, bl, 0.0, True), "[중]")
    seg(k, s + 0.62, E, "TAKE", W.take(fr, bl, 0.0))
    seg(k, s + 0.621, "step", b + "_IN", W.trade(W.take(fr, bl, 0.0, True)))
    seg(k, s + 0.95, E, b)
    turn = 0.0  # 한 바퀴 돈 뒤의 자세는 −360° 에 이어 적는다(되감기 방지). 칼을 바꿔 쥐는 순간(step) 0° 로 되돌린다
    for n, item in enumerate(k):
        Q = next((x for x in item if isinstance(x, dict)), None) or P[item[2]]
        if item[2] == b + "_IN":
            turn = 0.0
        turn += (Q["Root"][4] - turn + 180) % 360 - 180
        if abs(turn - Q["Root"][4]) > 1:
            Q = dict(Q, Root=(*Q["Root"][:4], turn, Q["Root"][5]))
            k[n] = tuple(x for x in item if not isinstance(x, dict)) + (Q,)
    HIT_TIMES[g] = hits
    evs = [ev(0.5, "Fx", n="Scrape", d=0.4), ev(1.04, "Fx", n="Unveil"), ev(1.44, "Dash", to="Target", gap=9, d=0.16, e="sineIn", ahead=True), ev(1.46, "Fx", n="Launch"), ev(go - 0.02, "Trail", on=True, slot="W"), ev(go - 0.02, "Trail", on=True, slot="O")]
    for i, h in enumerate(hits[:-1], 1):
        evs.append(ev(h, "Hit", i=i, fx="Flurry", slot=W.SLOT[i - 1], **dict(zip(("vx", "vy", "vz"), cut_dir(k, i, h)))))
    for i in (4, 8, 12, 16):
        evs += [ev(hits[i - 1] + 0.01, "Stop", d=0.03), ev(hits[i - 1] + 0.01, "Shake", a=0.22, d=0.1)]
    evs += [ev(still - 0.1, "Fx", n="Glint"), ev(hits[-1], "Hit", i=20, fx="CrossHit"), ev(hits[-1] + 0.01, "Stop", d=0.12), ev(hits[-1] + 0.01, "Shake", a=1.1, d=0.5), ev(last + 0.12, "Trail", on=False, slot="W"),
            ev(last + 0.12, "Trail", on=False, slot="O"), ev(s + 0.14, "Dash", to="Home", d=0.32, arc=2.2, e="sineInOut"), ev(s + 0.36, "Fx", n="Sling"), ev(s + 0.46, "Fx", n="Touchdown"), ev(s + 0.621, "Weapon", id=arms)]
    return make(g, "Carnage", "스킬", "종막 - 참살(20타): 고개를 숙여 숨을 내쉬고[약] 등의 칼을 천천히 뽑아[약] 두 대검을 八 자로 늘어뜨린다[중] · 몸을 던져[중] 열아홉 번 몰아친다(4·8·12·16타가 작은 센 박)[중] · 머리 위에서 엇걸고 멎었다가[약] · X 자로 내려 가른다[강] → 버티고[약] 풀리고[약] → 뒤로 뛰며 든 칼을 등에 걸고[중] 뽑은 칼을 오른손이 받아[약] 바뀐 상태의 대기로[약]",
                k, evs, strikes=[last])


def cut_dir(k, i, h):
    """i 번째 타의 칼끝이 지나가는 방향(캐릭터 공간, 단위) — 베기 줄이 이 쪽으로 그어진다"""
    slot = W.SLOT[i - 1]
    n = next(j for j, x in enumerate(k) if x[0] == h)
    tips = [W.wcf(next(x for x in k[j] if isinstance(x, dict)), slot).pt((0, 5.5, 0)) for j in (n - 1, n, n + 1)]
    return tuple(round(x, 2) for x in norm(add(norm(sub(tips[1], tips[0])), norm(sub(tips[2], tips[1])))))


HIT_TIMES = {}
for i in range(1, 20):
    for w in (0, 1):
        W.keep("C%d%s" % (i, "ME"[w]), "참살 %d타 %s" % (i, W.HITS[i - 1][1]), W.beat(i, w))
W.keep("RISE", "참살 — 19타의 벌린 두 칼을 머리 위로 거둬 올린다", W.rise())
W.keep("BRING1", "참살 — 뒤로 휘둘렀던 오른 칼을 옆으로 돌려 거둔다", W.bring(0, ("L", W.LUNGE), ("R", W.DRAG), W.z_at(19) - 0.8))
W.keep("BRING2", "참살 — 오른 칼이 앞을 지나 왼쪽으로 넘어간다", W.bring(1, ("L", W.LUNGE), ("R", W.DRAG), W.z_at(19) - 0.8))
W.keep("GATHER", "참살 — 앞으로 쏟아지며 두 칼을 옆으로 거둔다", W.gather())
W.keep("STOW", "참살 — 벤 힘으로 든 칼을 왼 어깨 위로 돌려 넘긴다", W.stow(0, ("L", W.LUNGE), ("R", W.DRAG), W.z_at(19) - 0.8))
W.keep("RIOT_IN", "버스터를 오른손이 받아 쥔 순간(폭동 묶음으로 적음)", W.trade(W.take(right=True)))
W.MAIN[0] = W.BUST
W.keep("ORDER_IN", "클레이모어를 오른손이 받아 쥔 순간(질서 묶음으로 적음)", W.trade(W.take(right=True)))
W.MAIN[0] = W.CLAY

LINKS = {"Order": '\t\t-- 이어 쓰면 앞 스킬의 버팀에서 바로 이어지는 모션(CombatDirector.PlaySkill)\n\t\tLinks = { Reves = { After = "Tajo", Skill = "RevesLink" }, Estocada = { After = "Reves", Skill = "EstocadaLink" } },\n', "Riot": ""}
TEXTS = {}
for riot in (False, True):
    base, skills = common(riot)
    skills += riot_skills() if riot else order_skills()
    skills += [swap(riot), carnage(riot)]
    TEXTS["Riot" if riot else "Order"] = base + ("" if ONLY else LINKS["Riot" if riot else "Order"]) + "\t\tSkills = {\n" + "\n".join(skills) + "\t\t},\n"
W.MAIN[0] = W.CLAY


def sample(name, t):
    """완성된 키 줄을 재생처럼 — 그 순간의 자세. name = "Order.Tajo" 처럼"""
    out = FULL[name]
    for (t0, _, _a, Pa), (t1, e, _b, Pb) in zip(out, out[1:]):
        if t < t1:
            return _blend(Pa, Pb, G["_ease"](e, max(0, t - t0) / (t1 - t0)))
    return out[-1][3]


def fast(x):
    """치는 사이(센 박 앞 0.09초)·연타: 칼끝이 0.005초에 1 스터드 넘게 간다 — 길에서 1 까지 벗어나도 시간으로는 한 프레임의 1/3 이 안 된다"""
    n, t = x.split()[0], float(x.split()[1].strip("~"))
    return ".Carnage" in n and "Swap" not in n and 1.36 < t < 3.9 or any(-0.09 < t - h < 0.01 for h in G["STRIKES"].get(n, ()))


JUMPS = [x for x in G["JUMPS"] if float(x.split()[-1]) > (1.0 if fast(x) else 0.3)]

HEAD = '''--!strict
--[[
	전쟁광(ClassId Berserker) — 두 대검을 번갈아 드는 차분한 전투광. (2026-12-24, 회사/지시/전쟁광_모션_1.md)

	질서 = 오른손 클레이모어 + 등 버스터(이 표 그대로) · 폭동 = 오른손 버스터 + 등 클레이모어(아래 Riot — CombatMotions.ByType.WarRiot).
	  질서: 데스트레사답게 옆으로 곧게 서서 칼끝으로 적을 잰다. 맞아도 피해도 칼끝은 적을 떠나지 않는다.
	  폭동: 힘 빼고 서서 날 끝을 땅에 얹는다. 들려도 맞아도 버둥대지 않는다.
	스킬: 탈류 → 헤베스 → 에스토카다는 이어 쓰면 앞 스킬의 버팀에서 바로 이어진다(Links). 천지개벽 = 도약 → 가파르게 박기(타격) → 자루를 젖혀 땅을 뒤집기.
	종막 - 참살 = 두 칼을 다 뽑아 20타(간격 0.12 → 0.05초), 뒤로 뛰며 칼을 바꿔 쥔다. 약식·진짜 모두 두 방향(질서 → 폭동 · 폭동 → 질서)이 있고
	  사건 Weapon 에서 무기 묶음이 바뀐다 — 그 뒤 키는 바뀐 묶음의 W·O 로 적혀 있다.
	W = 오른손 칼 · O = 등의 칼. WAt·OAt = 매단 곳(0 제자리, 1 오른손, 2 왼손, 3 몸통 — CombatRig.Apply).
	잣대: 틈·빈틈·기울기는 사용자 손 모션 분포(azure_poses.USER). 키 끝 주석이 그 박이다.
	이펙트는 Fx/Berserker. 자세는 tools/combat/design/war_poses.py, 이 파일은 war_gen.py 가 만든다. 손으로 고치지 말 것.
]]
local Kit = require(script.Parent.Parent.MotionKit)
local K = Kit.K

'''

def grouped(found):
    """같은 모션·같은 키 사이끼리 묶어 한 줄로"""
    groups = {}
    for x in found:
        p = x.split()
        groups.setdefault((p[0], p[2] if ">" in p[2] else " ".join(p[2:4])), []).append((p[1], " ".join(p[3:])))
    return ["%-18s %-20s %s~%s (%d) %s" % (a, b, v[0][0], v[-1][0], len(v), max((y for _, y in v), key=lambda y: (len(y), y))) for (a, b), v in groups.items()]


if __name__ == "__main__":
    for g, hits in HIT_TIMES.items():
        if g + ".Carnage" in FULL:
            print("%s 참살 %.2f초 · 키 %d · 타격 %s\n  간격 %s" % (g, FULL[g + ".Carnage"][-1][0], len(FULL[g + ".Carnage"]), hits, [round(b - a, 3) for a, b in zip(hits, hits[1:])]))
    for what, found in list(BADS.items()) + [("사용자 분포 밖", G["BAD"]), ("튀는 곳", JUMPS)]:
        print(what + ":", "없음" if not found else "%d\n  " % len(found) + "\n  ".join(grouped(found)))
    print("모션마다 가장 큰 값(보통/센 박)")
    for n, w in G["WORST"].items():
        print("  %-20s" % n, "  ".join("%s %.2f/%.2f" % (k, w.get((k, False), 0), w.get((k, True), 0)) for k in ("Leg", "Arm", "LegAir", "ArmAir", "Lean")))
    fail = any(BADS.values()) or G["BAD"] or JUMPS
    if not ONLY:
        used = [n for n in P if any(", %s" % n in t for t in TEXTS.values())]
        lines = "\n".join("-- %s\nlocal %s = { %s }" % (W.NOTES[n], n, ", ".join("%s = %s" % (k, G["f"](P[n][k])) for k in G["KEYS"])) for n in used)
        order = "\n".join(x[1:] if x.startswith("\t\t") else x for x in TEXTS["Order"].split("\n"))
        out = HEAD + lines + "\n\nreturn {\n" + order + "\t-- 폭동 묶음(CombatMotions.ByType.WarRiot)\n\tRiot = {\n" + TEXTS["Riot"] + "\t},\n}\n"
        open(os.path.join(HERE, "..", "..", "..", "src", "shared", "Combat", "Motions", "Berserker.luau"), "w", encoding="utf-8", newline="\n").write(out)
        print("씀: Motions/Berserker.luau %d줄" % (out.count("\n") + 1), "" if not fail else "(잣대를 벗어난 곳 있음)")
    sys.exit(1 if fail else 0)
