"""전쟁광 모션(2026-12-24 3판 — 회사/지시/전쟁광_모션_2.md). 자세는 war3_poses.py, 잇는 길은 war_path.py, 여기는 박자·사건·검사.
  src/shared/Combat/Motions/Berserker.luau 를 통째로 만든다: Order(질서)·Riot(폭동) 두 묶음(CombatMotions.ByType.WarOrder·WarRiot).
핵심 자세를 부위마다 한 곡선으로 꿰뚫고(뚝뚝 끊기지 않게), 재생(채널 직선 보간)이 그 길에서 벗어나는 곳에만 중간 키를 넣는다.
키를 다듬는 기계(채널 되감기·숨은 마디 돌림)와 사용자 분포 잣대는 청의 검사 생성기(azure_gen.py)의 앞부분을 불러 쓴다.
쓰는 법: python tools/combat/design/war_gen.py [모션 이름 …]   (이름을 주면 그것만 짜 본다. 앞에 put 을 붙이면 그 모션과 거기 쓰인 자세만 파일에 갈아 끼운다 — 전체는 3분 반, 하나는 10초. 잣대를 벗어난 곳이 있으면 종료 코드 1)
"""
import json
import math
import re
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import war3_poses as V  # noqa: E402
import war_path  # noqa: E402
import war_poses as W  # noqa: E402
from azure_poses import add, dist, norm, scale, sub  # noqa: E402,F401
from war_path import Path  # noqa: E402

A, CLAY, BUST = W.A, W.CLAY, W.BUST
_src = open(os.path.join(HERE, "azure_gen.py"), encoding="utf-8").read()
_src = _src[: _src.index("head = '''--!strict")]  # 모션을 짓기 전까지 = 키 만드는 함수들
G = {"__name__": "azure_core", "__file__": os.path.join(HERE, "azure_gen.py")}
exec(compile(_src, "azure_gen.py(앞부분)", "exec"), G)
W.solve = V.solve = G["solve"]  # 자세 풀이 기억(칼 점마다 다시 풀지 않게)
war_path.__dict__.update(quat=G["_quat"], mat=G["_mat"], hang=G["_hang_arm"], to_orient=G["to_orient"], swing=G["_swing"], arm_low=G["_arm_low"], lift=G["lift"])
_lerp, _slerp6, r = G["_lerp"], G["_slerp6"], G["r"]
E = G["E"]
_ease0 = G["_ease"]
FLOOR = -2.96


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
AIR = {"Order.Drop": [(0, 0.12)], "Riot.Drop": [(0, 0.12)]}  # 몸째 떠 있는 사이(자리는 Dash 가 옮긴다) — 땅·발 미끄러짐을 안 본다
GROUND = {"Order.Held": -2.1, "Riot.Held": -2.1}  # 들려 있을 땐 땅이 그만큼 아래(HoldAt = 칸 위 2.2)


def _limits(P, t, strong, going=False):
    """틈·빈틈·기울기를 사용자 분포와 견준다(azure_gen 과 같은 자): 보통 ≤ 75%(빈틈은 95%), 센 박 ±0.15초와 다른 자세로 가는 사이 ≤ 95%"""
    user = A.USER[KIND[0]]
    hot = any(-0.15 <= t - s <= 0.15 for s in strong)
    struck = any(-0.15 <= t - s <= 0.15 for s in G["STRIKES"].get(CUR[0], ()))
    w = G["WORST"].setdefault(CUR[0], {})
    for k, v in A.measure(P).items():
        w[k, hot] = max(w.get((k, hot), 0), v)
        top = A.STRIKE_AIR if k == "ArmAir" and struck else user[k][2 if hot or going or k.endswith("Air") or k == "Leg" else 1]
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
            for k, bad, v in (("칼이 몸을 뚫음", st, st), ("두 칼이 엇갈려 뚫음", c, c), ("땅 아래", lo < -3.15, (round(W.low(Q, "W"), 2), round(W.low(Q, "O"), 2), A.body_low(Q))), ("손이 자루에서 뜸", off > 0.09, round(off, 2))):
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
KEYED = {}  # 모션마다 손으로 정한 키 [(t, 박)] · 길(Path)
G.update(_blend=_blend, _points=_points, saya_clip=lambda P: False, _check=lambda out, strong=(): (FULL.__setitem__(CUR[0], out), _check(out, strong)),
         _ease=lambda n, x: (1.0 if x >= 1 else 0.0) if n == "step" else _ease0(n, x), POSES=V.SPOTS, NOTES=V.SPOT_NOTES, KEYS=G["KEYS"] + ["WAt", "OAt"], ONLY=[])
PUT = sys.argv[1:2] == ["put"]
ONLY = sys.argv[1 + PUT:] if __name__ == "__main__" else []
BLOCKS = {}  # (모션, 들여쓰기) → (탭, 글). 막기는 반응과 스킬 두 벌이라 들여쓰기로 가른다
TOL = 0.09  # 재생이 길에서 이만큼(스터드) 넘게 벗어나면 키를 더 넣는다
STILL = []  # 얼어붙은 곳: 0.12초 동안 온몸이 0.012 도 안 움직임
EVEN = []  # 고른 박자: 손으로 정한 키 간격 셋이 잇달아 같다


def ev(t, k, **kw):
    """사건 한 줄"""
    def lit(v):
        return "true" if v is True else "false" if v is False else '"%s"' % v if isinstance(v, str) else "{ %s }" % ", ".join("%g" % x for x in v) if isinstance(v, (tuple, list)) else "%g" % v
    return "{ t = %s, k = \"%s\"%s }" % (r(t), k, "".join(", %s = %s" % (a, lit(v)) for a, v in kw.items()))


def head(group, name, kind, strikes):
    CUR[0], KIND[0], G["CURRENT"][0] = "%s.%s" % (group, name), kind, "%s.%s" % (group, name)
    G["STRIKES"][CUR[0]] = list(strikes)


def skip(group, name):
    return ONLY and name not in ONLY and "%s.%s" % (group, name) not in ONLY


def loop(group, name, comment, spec, extra="", indent=2):
    """도는 모션(대기·들림): 고른 키를 재생 쪽 Smooth 가 매끈하게 잇는다"""
    if skip(group, name):
        return ""
    head(group, name, "대기", ())
    spec = [(*k[:3], V.bend(k[2], k[3]), *k[4:]) for k in spec]
    text = G["motion"](CUR[0], comment, r(spec[-1][0]), spec, (), "\t\t\tLoop = true,\n\t\t\tSmooth = true,\n" + extra, indent)
    return text.replace("\t" * indent + CUR[0], "\t" * indent + name, 1)


def build(group, name, kind, comment, keys, events=(), extra="", strikes=(), indent=3, mounts=None, names=None, **path):
    """keys = [(시각, 자세 이름, 박[, 자세])] → 길 → 재생용 키 → 글"""
    if skip(group, name):
        return ""
    head(group, name, kind, strikes)
    n = CUR[0]
    keys = [(r(k[0]), k[1], k[2], V.bend(k[1], k[3]) if len(k) > 3 else V.SPOTS[k[1]]) for k in keys]
    gaps = [b[0] - a[0] for a, b in zip(keys, keys[1:])]
    for i in range(len(keys) - 1, 0, -1):  # 질서 대기를 드나드는 칼은 몸 옆으로 돈다
        (a, na), (b, nb) = keys[i - 1][:2], keys[i][:2]
        if (na == "ORDER") != (nb == "ORDER") and "OPASS" not in (na[:5], nb[:5]) and "OLAND" not in (na, nb):  # 내려놓임은 칼이 이미 대기 자리(뒤 땅)에 있다
            keys.insert(i, (r(a + (b - a) * (0.45 if na == "ORDER" else 0.55)), "OPASS", "[약]", V.SPOTS["OPASS"]))
    if name.startswith("Estocada"):
        path["fold"] = None  # 찌르기는 칼이 팔과 한 줄이다(규칙 W3 밖)
    p = Path([(k[0], k[3]) for k in keys], mounts, names, **path)
    KEYED[n] = (keys, p)
    if not name.startswith("Carnage") and any(max(g) - min(g) < 0.012 for g in zip(gaps, gaps[1:], gaps[2:])):
        EVEN.append("%s %s" % (n, [round(g, 3) for g in gaps]))
    cuts = {r(m[0]) for m in list(mounts or []) + list(names or [])}
    marks = sorted({(k[0], k[1], k[2]) for k in keys if k[0] not in cuts} | {(c, next((k[1] for k in keys if k[0] >= c - 1e-6), keys[-1][1]), "[약]") for c in cuts})
    out = []
    for t, name_, beat in marks:
        P = p(t) if t not in cuts else p(r(t - 0.001))
        if out:
            a, (t0, _e, _n, Pa, _b) = len(out), out[-1]
            taus, poses = [t0, r(t - 0.001) if t in cuts else t], [Pa, P]
            k = 0
            while k < len(taus) - 1:
                poses[k + 1] = G["unwrap"](poses[k + 1], poses[k])
                gap, m = taus[k + 1] - taus[k], round((taus[k] + taus[k + 1]) / 2, 4)
                off = max(G["_off"](p(taus[k] + gap * x), _blend(poses[k], poses[k + 1], x)) for x in (0.3, 0.5, 0.7)) if gap > 0.009 else 0
                if off > (TOL if gap > 0.03 else 0.16) * (2 if path.get("spin") and t > 1 else 1):  # 난무는 한 타가 0.07 ~ 0.15초라 더 성기게
                    taus.insert(k + 1, m)
                    poses.insert(k + 1, p(m))
                else:
                    k += 1
            out += [(x, "linear", name_, Q, beat) for x, Q in zip(taus[1:], poses[1:])]
        else:
            out.append((t, None, name_, P, beat))
        if t in cuts:
            out.append((t, "step", name_, G["unwrap"](p(t), out[-1][3]), beat))
    for again in range(4):
        out = [x[:3] + (P,) + x[4:] for x, P in zip(out, G["smooth_rolls"]([x[3] for x in out]))]
        more = []
        for a, b in zip(out, out[1:]):
            m = round((a[0] + b[0]) / 2, 4)
            if b[1] == "step":
                continue
            off = G["_off"](p(m), _blend(a[3], b[3], 0.5))
            if again < 3 and b[0] - a[0] > 0.007 and off > 0.2:
                more.append((m, "linear", b[2], G["unwrap"](p(m), a[3]), b[4]))
            elif again == 3 and off > 0.3:
                G["JUMPS"].append("%-14s %6.3f~%6.3f  %s  %.2f" % (n, a[0], b[0], b[2], off))
        if again < 3 and more:
            out = sorted(out + more, key=lambda x: (x[0], x[1] == "step"))
    if names:  # 여러 바퀴 돈 뒤: 칼 묶음이 바뀌는 순간(step) 골반 돌기를 0° 둘레로 되돌려 적는다(대기로 섞일 때 되감기지 않게)
        turn = 360 * round(out[-1][3]["Root"][4] / 360)
        out = [x[:3] + (dict(x[3], Root=(*x[3]["Root"][:4], x[3]["Root"][4] - turn, x[3]["Root"][5])),) + x[4:] if x[0] >= names[0][0] - 1e-6 else x for x in out]
    G["GOING"][:] = [(a[0] + 0.001, b[0] - 0.001) for a, b in zip(keys, keys[1:]) if a[1] != b[1]]
    FULL[n] = [x[:4] for x in out]
    _check(FULL[n], [k[0] for k in keys if "강" in k[2]])
    t = 0.12
    while t < keys[-1][0] - 0.05:
        if G["_off"](sample(n, t - 0.12), sample(n, t)) < 0.012:
            STILL.append("%s %.2f" % (n, t))
        t += 0.04
    lines, tab = [], "\t" * indent
    for t, e, name_, P, beat in out:
        base = V.SPOTS[name_]
        over = {k: P[k] for k in G["KEYS"] if G["f"](P[k]) != G["f"](base[k])}
        lines.append("%s\t\tK(%s, %s, %s%s),  -- %s" % (tab, r(t) if t == r(t) else t, "nil" if e is None else '"%s"' % e, name_, ", { %s }" % ", ".join("%s = %s" % (k, G["f"](v)) for k, v in over.items()) if over else "", beat))
    if "BlendOut" not in extra:
        extra += tab + "\tBlendOut = 0.3,\n"
    events = events if events == ["@"] else sorted(events, key=lambda e: float(e.split("t = ")[1].split(",")[0]))
    evs = "%s\tEvents = {\n%s\n%s\t},\n" % (tab, "\n".join(tab + "\t\t" + e + "," for e in events), tab) if events else ""
    BLOCKS[n, indent] = tab, "%s-- %s\n%s%s = {\n%s\tDuration = %s,\n%s%s\tKeys = {\n%s\n%s\t},\n%s%s},\n" % (tab, comment, tab, name, tab, r(out[-1][0]), extra, tab, "\n".join(lines), tab, evs, tab)
    return BLOCKS[n, indent][1]


def sample(name, t):
    """완성된 키 줄을 재생처럼 — 그 순간의 자세. name = "Order.Tajo" 처럼"""
    out = FULL[name]
    for (t0, _, _a, Pa), (t1, e, _b, Pb) in zip(out, out[1:]):
        if t < t1:
            return _blend(Pa, Pb, G["_ease"](e, max(0, t - t0) / (t1 - t0)))
    return out[-1][3]


def grouped(found):
    """같은 모션·같은 키 사이끼리 묶어 한 줄로"""
    groups = {}
    for x in found:
        p = x.split()
        groups.setdefault((p[0], p[2] if ">" in p[2] else " ".join(p[2:4])), []).append((p[1], " ".join(p[3:])))
    return ["%-18s %-20s %s~%s (%d) %s" % (a, b, v[0][0], v[-1][0], len(v), max((y for _, y in v), key=lambda y: (len(y), y))) for (a, b), v in groups.items()]


def breath(t):
    up, down = min(1, t / 1.5), min(1, max(0, (t - 1.75) / 1.4))
    return (math.cos(math.pi * down) - math.cos(math.pi * up)) / 2


# ── 대기·들림·내려놓임·맞음·막음·피함·가드·호흡 (상태마다) ─────────────────────────────────────
LONG = 4.25


def idle(riot):
    """숨 하나 4.25초: 들숨 1.5초 · 잠깐 멈춤 · 날숨 · 1.1초 가만히(사용자 대기처럼 멈추는 구간이 있다). 몸통·고개만 숨쉰다"""
    n, out = 17, []
    for i in range(n + 1):
        t = LONG * i / n
        k = breath(t)
        P = V.riot(k) if riot else V.order(k)
        beat = "[중]" if 0 < t <= 1.5 else "[약]"
        out.append((r(t), None if i == 0 else E, "RIOT" if riot else "ORDER", P, beat))
    return out


def common(riot):
    g = "Riot" if riot else "Order"
    base, fn, O = ("RIOT", V.riot, "R") if riot else ("ORDER", V.order, "O")
    out = [loop(g, "Idle", "대기: 팔꿈치를 접어 주먹을 얼굴 앞에 두고 버스터의 칼등을 오른 어깨에 걸쳤다(오른쪽 10도). 구부정하게 오른다리에 기대고 왼팔은 늘어뜨린다. 들숨[중] · 날숨과 멈춤[약]" if riot else
                "대기: 두 손으로 낮게 쥔 칼을 뒤로 늘어뜨려 칼끝을 땅에 놓았다. 들숨[중] · 날숨과 멈춤[약] — 칼은 가만히", idle(riot))]
    swing = lambda t: -math.cos(2 * math.pi * t / 4)  # noqa: E731
    out.append(loop(g, "Held", "들림: 버둥대지 않는다 — 칼 든 팔이 칼 무게로 늘어지고 칼끝은 땅을 가리킨다. 좌우로 천천히 시계추 — 왼[약] · 오른[중]", [
        (t, None if t == 0 else E, O + "LIFT", V.lifted(riot, swing(t), swing(t - 0.4)), "[중]" if t == 2 else "[약]") for t in (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4)]))
    back = [(0.78, base, "[중]", V.riot(0.2, 0.5)), (0.9, base, "[중]", V.riot(-1.4)), (1.12, base, "[약]")] if riot else [(1.05, base, "[중]")]
    out.append(build(g, "Drop", "반응", ("내려놓임 강약중: 칼끝이 먼저 땅에 닿아 받치고[강] · 그 칼을 짚고 무릎이 받아 가라앉은 뒤[약] · 칼을 어깨로 튕겨 툭 멘다[중]" if riot else "내려놓임 강약중: 칼끝을 뒤로 늘어뜨린 대기 자세 그대로 쿵 닿고[강] · 칼은 뒤 땅에 끌린 채 몸만 깊이 가라앉은 뒤[약] · 일어선다[중]"),
                     [(0, O + "LIFT", "[약]"), (0.1, O + "LAND", "[강]"), (0.4 if riot else 0.45, O + "LAND", "[약]", V.landed(riot, 1))] + back, [ev(0.09, "Fx", n="TipDust"), ev(0.14, "Fx", n="Touchdown")], "\t\t\tBlendIn = 0.03,\n", indent=2, lag=0.3))
    hit = [(0, base, "[약]"), (0.083, O + "HIT", "[강]", V.struck(riot, 0.8, 0.25)), (0.18, O + "HIT", "[중]"), (0.33, O + "HIT", "[약]", V.struck(riot, 1.05, 0.55))]
    hit += [(0.44, base, "[중]", V.riot(-0.9)), (0.8, base, "[약]")] if riot else [(0.5, "RISE", "[약]"), (0.78, base, "[중]")]
    out.append(build(g, "Hit", "반응", "피격 강중약" + ("중: 몸이 덜컥 밀리고[강] · 어깨의 칼이 들썩 떴다가[중] · 떨어지기 시작해[약] · 툭 다시 얹힌다[중]" if riot else ": 몸이 밀리고[강] · 칼끝이 뒤늦게 튕겨 올랐다가[중] · 두 손이 눌러 잡아[약] 다시 겨눈다[중]"),
                     hit, [ev(0.43, "Fx", n="Settle")] if riot else (), "\t\t\tBlendIn = 0.02,\n", indent=2))
    wall, name = (V.rguard, "RGUARD") if riot else (V.oguard, "OGUARD")
    how = "버스터를 문짝처럼 앞에 세우고 왼 팔뚝과 어깨로 받친다" if riot else "두 손을 이마 위로 들어 칼을 비스듬히 늘어뜨려 흘린다"
    back = lambda t: [(t - 0.32, "RGUARDM", "[약]"), (t - 0.17, base, "[중]", V.riot(0.2, 0.45)), (t - 0.07, base, "[중]", V.riot(-1.3)), (t + 0.12, base, "[약]")] if riot else [(t - 0.2, "RISE", "[약]"), (t, base, "[중]")]  # noqa: E731
    out.append(build(g, "Guard", "반응", "방어 강약중: " + how + "[강] · 밀리며 버티고[약] · 되돌린다[중]",
                     [(0, base, "[약]")] + ([(0.09, "RGUARDM", "[중]")] if riot else [(0.075, "OPASSG", "[중]")]) + [(0.15, name, "[강]"), (0.27, name, "[약]", wall(1)), (0.55, name, "[약]", wall(0.55))] + back(1.0), [ev(0.13, "Fx", n="Parry")], "\t\t\tBlendIn = 0.03,\n", indent=2))
    out.append(build(g, "Dodge", "반응", "회피 강약중: 왼쪽 뒤로 몸만 빠진다 — " + ("칼을 멘 채 상체를 젖혀 흘리고" if riot else "칼끝은 적을 떠나지 않고") + "[강] · 흘러 버티다[약] · 돌아온다[중]",
                     [(0, base, "[약]")] + ([] if riot else [(0.07, "RISE", "[중]")]) + [(0.12, O + "SLIP", "[강]"), (0.46, O + "SLIP", "[약]", V.slip(riot, 1))] + ([] if riot else [(0.66, "RISE", "[약]")]) + [(1.0, base, "[중]")], [ev(0.02, "Fx", n="Sidestep")], "\t\t\tBlendIn = 0.02,\n", indent=2))
    calm, cn = (V.rcalm, "RCALM") if riot else (V.ocalm, "OCALM")
    skills = [build(g, "Guard", "반응", "가드 중강약중: 낮게 자리를 잡고[중] · " + how + "[강] · 버티고[약] · 되돌린다[중]",
                    [(0, base, "[약]"), (0.12, base, "[중]", fn(-1.2))] + ([(0.23, "RGUARDM", "[중]")] if riot else [(0.21, "OPASSG", "[중]")]) + [(0.3, name, "[강]"), (0.48, name, "[약]", wall(1)), (0.92, name, "[약]", wall(0.55))] + back(1.4), [ev(0.29, "Fx", n="Parry"), ev(0.3, "Shake", a=0.15, d=0.12)]),
              build(g, "Meditate", "반응", "호흡 약중약: " + ("칼은 어깨에 둔 채 가슴을 열고 고개를 젖혀" if riot else "칼을 가슴 앞에 곧추세우고 고개를 숙였다가") + "[약] · 크게 들이쉬고[중] · 길게 내쉰 뒤[약] 대기로[약]",
                    [(0, base, "[약]")] + ([] if riot else [(0.29, "RISE", "[약]")]) + [(0.55, cn, "[약]"), (0.78, cn, "[약]", calm(-0.2 if riot else -0.45)), (1.45, cn, "[중]", calm(1)), (2.15, cn, "[약]", calm(0.1))] + ([] if riot else [(2.41, "RISE", "[약]")]) + [(2.7, base, "[약]")], [ev(0.9, "Fx", n="Breath")])]
    return "\n".join(out), skills


# ── 스킬(한 번 치는 것) ─────────────────────────────────────────
STAY = {"Tajo": 0.46, "Reves": 0.46, "Estocada": 0.52, "Slam": 0.5, "Upswing": 0.56, "CarnageSwap": 0.42, "Kaibyaku": 0.92}  # 친 순간 → Home 돌진


def strike(group, name, comment, pre, hit, after, gap, fx, links=None, extra_ev=(), dash=(0.36, 0.18), stop=0.06, shake=(0.25, 0.2), free=None, **path):
    """pre = 치기까지의 키(친 자세 포함) · after = 뒤의 키. dash = (떠나는 시각, 걸리는 시간): 그사이 두 발이 번갈아 뜬다"""
    st, home = STAY[name], 0.3
    evs = [ev(dash[0], "Dash", to="Target", gap=gap, d=dash[1], e="sineInOut", **(dict(ahead=True) if links else {})), ev(hit - 0.08, "Trail", on=True, slot="W"), ev(hit, "Hit", i=1, fx=fx), ev(hit + 0.01, "Stop", d=stop),
           ev(hit + 0.01, "Shake", a=shake[0], d=shake[1]), ev(hit + 0.14, "Trail", on=False, slot="W"), ev(hit + st, "Dash", to="Home", d=home, e="sineInOut"), *extra_ev]
    if free:
        evs.append(ev(hit + 0.18, "Link"))  # 이어 쓰는 다음 스킬은 칼이 가장 멀리 흐른 이 순간부터(그 자리에서)
        evs.append(ev(hit + free, "Free"))  # 여기부터 다음 스킬이 끼어들 수 있다(이어 쓰면 버팀에서 바로 이어진다)
    return build(group, name + ("Link" if links else ""), "스킬", comment, pre + after, evs, strikes=[hit], hops=([] if links else [(dash[0], dash[0] + dash[1], 0.26)]) + [(hit + st, hit + st + home, 0.26)], **path)


def order_skills():
    out = []
    h = 0.76
    out.append(strike("Order", "Tajo", "탈류 약중약강중약: 숨을 낮추고[약] · 오른발에 주저앉으며 칼을 어깨 뒤로 눕히고[중] · 숨을 멈춘 채 더 감긴다[약] · 앞발이 닿는 순간 허리째 터뜨려 왼 아래로[강] → 칼이 왼 허리 뒤까지 흘러 몸을 끌고 가고[중] 가라앉고[약] → 거둬 다시 겨눈다[약]",
                      [(0, "ORDER", "[약]"), (0.13, "ORDER", "[약]", V.order(-1.2)), (0.3, "RISE", "[약]"), (0.44, "TAJO0", "[중]"), (h - 0.11, "TAJO0", "[약]", V.tajo0(1)), (h - 0.06, "TAJOL", "[강]"), (h - 0.03, "TAJOM", "[강]"), (h, "TAJO", "[강]")], h,
                      [(h + 0.13, "TAJO", "[중]", V.tajo(1)), (h + 0.29, "TAJO", "[약]", V.tajo(0.7)), (h + STAY["Tajo"], "TAJO", "[약]", V.tajo(0.95)), (h + 0.72, "RISE", "[약]"), (h + 0.98, "ORDER", "[약]")], 5, "CutHit", dash=(0.42, 0.24), stop=0.08, shake=(0.32, 0.22), free=0.3))
    for link in (None, "Tajo"):
        h = 0.5 if link else 0.7
        start = [(0, "TAJO", "[약]", V.tajo(0.9)), (0.27, "REVES0", "[중]")] if link else [(0, "ORDER", "[약]"), (0.13, "ORDER", "[약]", V.order(-1.2)), (0.31, "RISE", "[약]"), (0.45, "REVES0", "[중]")]
        out.append(strike("Order", "Reves", ("헤베스(탈류에 이어): 왼 아래로 흐른 칼을 멈추지 않고 왼 뒤로 더 감아" if link else "헤베스 약중강중약: 칼을 왼 허리 뒤까지 감으며") + "[중] · 오른 위로 되돌려 긋고 왼손을 놓아 가슴이 열린다[강] → 칼끝이 어깨 뒤로 넘어가고[중] 가라앉고[약] → 다시 겨눈다[약]",
                          start + [(h - 0.11, "REVES0", "[약]", V.reves0(1)), (h - 0.06, "REVESL", "[강]"), (h - 0.03, "REVESM", "[강]"), (h, "REVES", "[강]")], h,
                          [(h + 0.13, "REVES", "[중]", V.reves(1)), (h + 0.29, "REVES", "[약]", V.reves(0.6)), (h + STAY["Reves"], "REVES", "[약]", V.reves(1)), (h + 0.7, "GATHER", "[약]"), (h + 0.85, "RISE", "[약]"), (h + 1.04, "ORDER", "[약]")], 5, "CutHit",
                          links=link, dash=(0.06, 0.18) if link else (0.34, 0.22), free=0.3))
    for link in (None, "Reves"):
        h = 0.66 if link else 0.82
        start = [(0, "REVES", "[약]", V.reves(0.95)), (0.07, "GATHER", "[약]"), (0.2, "RISE", "[약]"), (0.38, "ESTO0", "[중]")] if link else [(0, "ORDER", "[약]"), (0.14, "ORDER", "[약]", V.order(-1.2)), (0.33, "RISE", "[약]"), (0.5, "ESTO0", "[중]")]
        out.append(strike("Order", "Estocada", ("에스토카다(헤베스에 이어): 뒤로 넘어간 칼을 그대로 오른 가슴 앞에 접으며" if link else "에스토카다 약중약강약: 왼쪽으로 비껴 디뎌 칼을 가슴 앞에 접고") + "[중] · 숨을 멈춘다[약] · 뒷발 끝에서 칼끝까지 한 줄로 찌른다[강] → 꽂은 채 가라앉고[약] 팔이 풀리고[약] → 다시 겨눈다[약]",
                          start + [(h - 0.07, "ESTO0", "[약]", V.esto0(1)), (h, "ESTO", "[강]")], h, [(h + 0.2, "ESTO", "[약]", V.esto(1)), (h + STAY["Estocada"], "ESTO", "[약]", V.esto(0.45)), (h + 0.8, "RISE", "[약]"), (h + 1.06, "ORDER", "[약]")], 7, "ThrustHit",
                          links=link, dash=(0.08, 0.24) if link else (0.24, 0.24), stop=0.09, shake=(0.35, 0.25)))
    return out


def rest(t, a=0.55, b=0.34):
    """폭동으로 돌아오는 끝: 칼을 어깨 위로 들었다가[약] 툭 얹고[중] 숨[약]"""
    return [(t - b, "RIOT", "[약]", V.riot(0.3, a)), (t - b + 0.12, "RIOT", "[중]", V.riot(-1.6)), (t, "RIOT", "[약]")]


def riot_skills():
    out = []
    h = 1.24  # 버스터는 손보다 0.023초 늦다(war_path.LEAD × lag) → 몸이 닿는 키를 그만큼 당겨, 맞는 순간(h)에 칼이 땅에 닿아 있게 한다
    out.append(strike("Riot", "Slam", "내려찍기 약중약강: 칼을 어깨에서 튕겨[약] · 뒷무릎을 꿇고 앉으며 칼이 등 뒤로 처지고[중] · 더 눌러앉아 힘을 모은다[약] · 앞발을 밟고 솟아 머리 위로 뽑아 올려[중] · 다시 꿇으며 내리꽂는다[강] → 버티고[약] → 뽑아 어깨에 툭[약중약]",
                      [(0, "RIOT", "[약]"), (0.17, "RIOT", "[약]", V.riot(0.4, 0.75)), (0.46, "SLAMK", "[중]"), (h - 0.3, "SLAMK", "[약]", V.slamk(1)), (h - 0.13, "SLAM0", "[중]"), (h - 0.08, "SLAMM", "[강]"), (h - 0.03, "SLAM", "[강]")], h,
                      [(h + 0.15, "SLAM", "[중]", V.slam(1)), (h + STAY["Slam"], "SLAM", "[약]", V.slam(0.55)), (h + 0.82, "RGUARDM", "[약]")] + rest(h + 1.4), 6, "SlamHit", dash=(h - 0.32, 0.22), stop=0.09, shake=(0.5, 0.3), extra_ev=[ev(h + 1.18, "Fx", n="Settle")], lag=0.6))
    h = 0.96
    out.append(strike("Riot", "Upswing", "올려치기 약중약강중약: 무릎이 꺾였다가[약] · 칼을 오른 뒤 땅에 떨구고[중] · 긁으며 끌고 들어가[약] · 아래에서 머리 위로 쓸어 올린다[강] → 칼 무게에 가슴이 열리며 뒤꿈치가 뜨고[중] 버티고[약] → 어깨에 툭[중약]",
                      [(0, "RIOT", "[약]"), (0.13, "RIOT", "[약]", V.riot(-1.4)), (0.25, "OFF", "[약]"), (0.42, "UPSW0", "[중]"), (h - 0.12, "UPSW0", "[약]", V.upsw0(1)), (h - 0.065, "UPSWL", "[강]"), (h - 0.035, "UPSWM", "[강]"), (h, "UPSW", "[강]")], h,
                      [(h + 0.2, "UPSW", "[중]", V.upsw(1)), (h + STAY["Upswing"], "UPSW", "[약]", V.upsw(0.55))] + rest(h + 1.2), 5, "UpHit", dash=(0.52, 0.3), stop=0.07, shake=(0.4, 0.25),
                      extra_ev=[ev(0.41, "Fx", n="TipDust"), ev(0.52, "Fx", n="Drag", d=0.36), ev(h + 0.98, "Fx", n="Settle")]))
    out.append(kaibyaku())
    return out


def swap(riot):
    """스왑: 가볍게 긋고, 그 힘으로 든 칼을 제 어깨 너머로 던져 메면서 다른 칼을 뽑는다. 이 뒤 키는 바뀐 묶음의 W·O"""
    h = 0.46
    st = h + STAY["CarnageSwap"]
    g, a, b = ("Riot", "RIOT", "R") if riot else ("Order", "ORDER", "O")
    t = [h + 0.26, h + 0.41, h + 0.52]  # 쥠 · 뽑으며 거는 중 · 걸림
    k = [(0, a, "[약]"), (0.13, a, "[약]", V.riot(-1.4) if riot else V.order(-1.2)), (0.33, "SW%s0" % b, "[중]"), (h - 0.02, "SWRM" if riot else "SWO0", "[강]", None if riot else V.swom())]
    if riot:
        k[2:3] = [(0.22, "OFF", "[약]"), (0.34, "SWR0", "[중]"), (h - 0.055, "SWRL", "[강]")]
    if not riot:
        k.insert(2, (0.23, "SWOP", "[약]"))
    k[-1] = k[-1][:3] if k[-1][3] is None else k[-1]
    k += [(h + 0.05, "SW%s1" % b, "[강]"), (t[0], "SW%s2A" % b, "[중]"), (t[1], "SW%s2" % b, "[중]"), (t[2], "SW%s2B" % b, "[중]")]
    if riot:
        k.insert(-3, (h + 0.14, "SWR1B", "[중]"))
        k += [(h + 0.7, "SWR3", "[중]"), (h + 0.82, "RISE", "[약]"), (h + 1.05, "ORDER", "[약]")]
        k.insert(-3, (h + 0.6, "SWRP", "[약]"))
        mounts = [(t[0], {BUST: 1, CLAY: 2}), (t[2], {BUST: 3, CLAY: 2}), (h + 0.7, {BUST: 3, CLAY: 1})]
    else:
        k += [(h + 0.66, "SWO3", "[강]"), (h + 1.05, "RIOT", "[약]")]
        mounts = [(h + 0.1, {CLAY: 2, BUST: 3}), (t[0], {CLAY: 2, BUST: 1}), (t[2], {CLAY: 3, BUST: 1})]
    arms, new = ("WarOrder", CLAY) if riot else ("WarRiot", BUST)
    evs = [ev(0.22, "Dash", to="Target", gap=5, d=0.18, e="sineInOut"), ev(h - 0.08, "Trail", on=True, slot="W"), ev(h, "Hit", i=1, fx="CutHit"), ev(h + 0.01, "Stop", d=0.05), ev(h + 0.01, "Shake", a=0.18, d=0.15), ev(h + 0.12, "Trail", on=False, slot="W"),
           ev(t[0], "Fx", n="Scrape", d=0.2), ev(st, "Dash", to="Home", d=0.26, e="sineInOut"), ev(t[2], "Weapon", id=arms), ev(t[2] + 0.02, "Fx", n="Sling")] + ([] if riot else [ev(h + 0.66, "Fx", n="Settle")])
    return build(g, "CarnageSwap", "스킬", "스왑 약중강중약: " + ("어깨의 버스터를 떨궜다가[중] 한 손으로 걷어 올리고[강] · 그대로 오른 어깨 너머로 넘겨 메며 왼손이 츠바이핸더를 뽑아[중] · 두 손으로 겨눈다[약]" if riot else
                 "칼끝을 떨궜다가[중] 짧게 걷어 올리고[강] · 그 힘으로 왼 어깨 너머로 던져 메며 오른손이 버스터를 뽑아[중] · 어깨에 툭 얹는다[강약]"),
                 k, evs, strikes=[h], hops=[(0.22, 0.4, 0.25), (st, st + 0.26, 0.2)], mounts=mounts, names=[(t[2], new)])


def kaibyaku():
    h = 1.54
    k = [(0, "RIOT", "[약]"), (0.14, "RIOT", "[약]", V.riot(-1.5)), (0.22, "RIOT", "[중]", V.riot(0.2, 0.9)), (0.31, "KAIA", "[약]"), (0.42, "KAIB", "[중]"), (0.49, "KAI1", "[중]"), (0.62, "KAI1", "[약]", V.kai1(1)),
         (0.94, "KAI2", "[약]"), (1.08, "KAI2", "[약]", V.kai2(1)), (h - 0.08, "KAI3", "[약]", V.kai3(1)), (h - 0.03, "KAI4A", "[강]"), (h, "KAI4", "[강]"), (h + 0.05, "KAI4B", "[강]"),
         (h + 0.13, "KAI5", "[중]", V.kai5(0)), (h + 0.3, "KAI5", "[약]", V.kai5(1)), (h + 0.39, "KAI6", "[중]", V.kai6(0)), (h + 0.45, "KAI6", "[약]", V.kai6(0.6, 0.3)), (h + 0.53, "KAI6", "[중]", V.kai6(1)),
         (h + 0.9, "KAI6", "[약]", V.kai6(0.5)), (h + 1.13, "OFF", "[약]"), *rest(h + 1.72, 0.55, 0.38)]
    evs = [ev(0.48, "Fx", n="Thud"), ev(0.49, "Stop", d=0.05), ev(0.49, "Shake", a=0.35, d=0.2), ev(0.66, "Dash", to="Target", gap=5, d=0.27, e="sineInOut"), ev(0.66, "Fx", n="Drag", d=0.4), ev(1.08, "Fx", n="Strain", d=0.38),
           ev(1.1, "Shake", a=0.1, d=0.36), ev(h - 0.09, "Trail", on=True, slot="W"), ev(h, "Hit", i=1, fx="KaiHit"), ev(h + 0.01, "Stop", d=0.1), ev(h + 0.01, "Shake", a=0.8, d=0.4), ev(h + 0.16, "Trail", on=False, slot="W"),
           ev(h + 0.39, "Fx", n="TipDust"), ev(h + 0.4, "Shake", a=0.15, d=0.12), ev(h + 0.92, "Dash", to="Home", d=0.3, e="sineInOut"), ev(h + 1.5, "Fx", n="Settle")]
    return build("Riot", "Kaibyaku", "스킬", "천지개벽 약중약약강중약중: 무릎이 꺾였다가[약] · 어깨의 칼을 등 뒤로 쾅 내려놓고[중] · 그대로 끌고 들어가[약] · 칼끝을 땅에 둔 채 온몸으로 천천히 힘을 모으고[약] · 왼 뒤 낮은 데서 오른 앞 위로 화악(15도)[강] → 칼에 끌려 뒤로 넘어가고[중] 칼끝이 툭 튀어 멎고[약] → 어깨에 툭[중]",
                 k, evs, strikes=[h], hops=[(0.66, 0.93, 0.35), (h + 0.92, h + 1.22, 0.3)], shake=[(1.1, h - 0.08, 1.6)])


for _g in ("Order", "Riot"):
    AIR[_g + ".Held"] = [(-1, 9)]  # 손에 들려 떠 있다


# ── 난무 ─────────────────────────────────────────
GO = 1.22  # 돌진을 시작하는 때(뽑기 0 ~ 0.9 · 늘어뜨리고 고개를 듦 0.9 ~ 1.2)
HITS = [r(GO + sum(V.nanmu_gap(j) for j in range(1, i + 1))) for i in range(1, 20)]
TOP = r(HITS[-1] + 0.22)  # 떠오름이 멎는 때
DROP = r(TOP + 0.31)  # 떨어지기 시작(뜸 = 19타 → 여기 0.53, 그중 멎어 있는 사이 0.31)
CROSS = r(DROP + 0.09)
LEAVE = r(CROSS + 0.54)  # 뒤로 뛴다


def route():
    """몸이 지나가는 길 [(시각, 열, 줄)] — 칸 번호. 재생에서는 진짜 적 진영 범위에 맞춘다(CombatDirector 의 Path)"""
    return [(h, *V.NANMU[i][1]) for i, h in enumerate(HITS)] + [(TOP, 3.5, 0.0)]


def carnage(riot):
    g, a, b, e = ("Riot", "RIOT", "ORDER", "R") if riot else ("Order", "ORDER", "RIOT", "O")
    arms, new = ("WarOrder", CLAY) if riot else ("WarRiot", BUST)
    draw, dn = (V.ndraw, "NDRAW") if riot else (V.ndrawo, "NDRAWO")
    k = [(0, a, "[약]"), (0.13, a, "[약]", V.riot(-1.2) if riot else V.order(-1.2))] + [(0.24, "OFF", "[약]") if riot else (0.25, "RISE", "[약]")]
    k += [(0.38, dn, "[약]", draw(0.0)), (0.8, dn, "[중]", draw(1.65 if riot else 1.5, 1)), (0.93 if riot else 0.91, "NSWING" + e, "[중]"), (1.02, "NHANG", "[약]"), (1.17, "NHANG", "[약]", V.nhang(1)), (GO + 0.05, "NCOIL", "[중]")]
    ends = [r(h + 0.45 * V.nanmu_gap(i + 1)) for i, h in enumerate(HITS[:-1], 1)] + [r(HITS[-1] + 0.05)]
    for i, (h, z) in enumerate(zip(HITS, ends), 1):
        k += [(h, "N%dM" % i, "[중]"), (z, "N%dE" % i, "[중]")]
    k += [(TOP, "NPAUSE", "[약]"), (DROP, "NPAUSE", "[약]", V.npause(1)), (DROP + 0.05, "NXM", "[강]"), (CROSS, "NX", "[강]"), (CROSS + 0.17, "NX", "[약]", V.nx(1)), (LEAVE - 0.03, "NX", "[약]", V.nx(0.65)),
          (LEAVE + 0.2, "NBACK" + e, "[중]"), (LEAVE + 0.36, "NSTRAP" + e, "[중]"), (LEAVE + 0.47, "SW%s2B" % e, "[중]"), (LEAVE + 0.65, "SW%s3" % e, "[중]"), (LEAVE + 1.0, b, "[약]")]
    hook = r(LEAVE + 0.47)
    if riot:
        k.insert(-2, (LEAVE + 0.55, "SWRP", "[약]"))
        k.insert(-1, (LEAVE + 0.77, "RISE", "[약]"))
        k.insert(-6, (LEAVE + 0.26, "NBACKU", "[약]"))
        mounts = [(0.38, {BUST: 1, CLAY: 2}), (hook, {BUST: 3, CLAY: 2}), (r(LEAVE + 0.65), {BUST: 3, CLAY: 1})]
    else:
        mounts = [(0.2, {CLAY: 2, BUST: 3}), (0.38, {CLAY: 2, BUST: 1}), (hook, {CLAY: 3, BUST: 1})]
    AIR[g + ".Carnage"] = [(GO, CROSS - 0.01), (LEAVE - 0.03, LEAVE + 0.42)]
    slot = {"B": "W", "Z": "O"} if riot else {"B": "O", "Z": "W"}
    pts = " ".join("%g" % x for t, u, v in route() for x in (round(t - GO, 3), u, v))  # 글로 적는다: Eclipse 로 오갈 때(MotionImport) 표는 옮겨지지 않는다
    evs = [ev(0, "Fx", n="Cutscene", go=GO, top=TOP, drop=DROP, cross=CROSS, leave=LEAVE), ev(0.4, "Fx", n="Scrape", d=0.4, slot=slot["Z" if riot else "B"]), ev(1.03, "Fx", n="Unveil"), ev(GO, "Dash", to="Path", pts=pts), ev(GO + 0.02, "Fx", n="Launch"),
           ev(GO + 0.04, "Trail", on=True, slot="W"), ev(GO + 0.04, "Trail", on=True, slot="O")]
    text = build(g, "Carnage", "스킬", "난무(20타) 약중약중강약중: 고개를 숙인 채 등의 칼을 천천히 뽑아[약] 두 칼을 늘어뜨리고 고개를 든다[중·약] · 몸을 던져 적 진영을 누비며 열아홉 번(0.15 → 0.07초로 빨라진다)[중] · 한가운데 위로 떠서 멎었다가[약] · X 자로 떨어진다[강] → 버티고[약] → 뒤로 뛰며 든 칼을 메고[중] 바뀐 상태의 대기로[약]",
                 k, ["@"], "\t\t\t\tCutscene = true, -- 이 모션만 ctx.Shot(컷신 카메라)이 듣는다\n", strikes=[CROSS], mounts=mounts, names=[(hook, new)], spin=True, lag=0.25)
    if not text:
        return ""
    for i, h in enumerate(HITS, 1):
        kind = V.NANMU[i - 1][0]
        s = slot.get(kind, slot["B"])
        evs.append(ev(h, "Hit", i=i, fx="Flurry", slot=s, **({"both": True} if kind == "2" else {}), **dict(zip(("vx", "vy", "vz"), cut_dir(g + ".Carnage", s, h)))))
    for i in (4, 8, 12, 16):
        evs += [ev(HITS[i - 1] + 0.01, "Stop", d=0.025), ev(HITS[i - 1] + 0.01, "Shake", a=0.18, d=0.1)]
    evs += [ev(DROP - 0.12, "Fx", n="Glint"), ev(CROSS, "Hit", i=20, fx="CrossHit"), ev(CROSS + 0.01, "Stop", d=0.12), ev(CROSS + 0.01, "Shake", a=1.1, d=0.5), ev(CROSS + 0.16, "Trail", on=False, slot="W"), ev(CROSS + 0.16, "Trail", on=False, slot="O"),
            ev(LEAVE, "Dash", to="Home", d=0.42, arc=2.6, e="sineInOut"), ev(LEAVE + 0.06, "Fx", n="CutEnd"), ev(LEAVE + 0.42, "Fx", n="Touchdown"), ev(hook, "Weapon", id=arms), ev(hook + 0.02, "Fx", n="Sling")] + ([] if riot else [ev(LEAVE + 0.65, "Fx", n="Settle")])
    evs.sort(key=lambda e: float(e.split("t = ")[1].split(",")[0]))
    text = text.replace("\t\t\t\t\t@,", "\n".join("\t\t\t\t\t" + e + "," for e in evs))
    if text:
        BLOCKS[CUR[0], 3] = BLOCKS[CUR[0], 3][0], text
    return text


def cut_dir(name, slot, h):
    """그 타의 칼끝이 지나가는 방향(캐릭터 공간, 단위) — 베기 줄이 이 쪽으로 그어진다"""
    a, b = (W.wcf(sample(name, h + d), slot).pt((0, 5.2, 0)) for d in (-0.012, 0.012))
    return tuple(round(x, 2) for x in norm(sub(b, a)))


# ── 파일로 ─────────────────────────────────────────
def lasting(found, gap=0.02):
    """잇달아 짚인 것만 세어 1/30초(두 프레임)도 안 되는 스침은 뺀다 — 휘두르는 칼이 팔 곁을 지나는 한순간"""
    runs = []
    for x in found:
        n, t = x.split()[0], float(x.split()[1])
        if runs and runs[-1][0] == n and t - runs[-1][2] < gap:
            runs[-1][2] = t
            runs[-1][3].append(x)
        else:
            runs.append([n, t, t, [x]])
    return [x for _n, a, b, xs in runs if b - a > 0.034 for x in xs]


def jump_ok(x):
    """튐의 한도: 보통 0.3, 치는 사이(센 박 ±0.1초) 0.6, 난무의 열아홉 타(한 프레임에 칼끝이 3 ~ 5 스터드 간다) 1.2"""
    n, a, off = x.split()[0], float(x.split()[1].strip("~")), float(x.split()[-1])
    return off <= (1.2 if n.endswith(".Carnage") and GO < a < CROSS + 0.1 else 0.6 if any(-0.1 < a - h < 0.1 for h in G["STRIKES"].get(n, ())) else 0.3)


def limits_ok(x):
    """난무의 열아홉 타 사이와 떨어지는 순간은 사용자 센 박 한도(팔 2.17 · 다리 2.07)로 본다"""
    if re.match(r"\s*Riot\.(Idle|Dodge) .* Arm 1\.[0-6]", x):  # 칼등을 어깨에 걸치고 팔을 접어 든 대기(2026-12-24 사용자 그림)는 팔꿈치가 그만큼 내려간다
        return True
    return ".Carnage " in x and "밋밋" not in x and GO < float(x.split()[1]) < CROSS + 0.1 and float(x.split()[-3]) < 2.17


HEAD = '''--!strict
--[[
	전쟁광(ClassId Berserker) — 두 대검을 번갈아 드는 차분한 전투광. (2026-12-24 3판, 회사/지시/전쟁광_모션_2.md)

	질서 = 오른손 츠바이핸더(Claymore) + 등 버스터(이 표 그대로) · 폭동 = 오른손 버스터(Bloodsword) + 등 츠바이핸더(아래 Riot — CombatMotions.ByType.WarRiot).
	  질서: 두 손 가운데 겨눔. 칼끝만 천천히 작은 원을 그린다. 폭동: 버스터의 칼등을 오른 어깨에 걸친다 — 숨마다 같이 오르내린다.
	무게: 츠바이핸더 = 빠르고 손목에서 멎되 칼끝이 한 박 늦게 흐른다. 버스터 = 늦게 떠나고, 멎지 않고 몸을 끌고 간다.
	스킬: 탈류 → 헤베스 → 에스토카다는 이어 쓰면 앞 스킬의 버팀에서 바로 이어진다(Links).
	천지개벽 = 쾅 내려놓고 → 끌고 → 천천히 힘 → 왼 뒤 낮은 데서 오른 앞 위로 화악 → 뒤로 넘어감 → 툭.
	난무(Id Carnage) = 두 칼을 뽑아(오른손 버스터 · 왼손 츠바이핸더) 적 진영을 누비며 19타 + 공중에서 X. Cutscene = true 라 이 모션만 컷신 카메라가 듣는다. 몸의 길은 Dash to = "Path".
	스왑(Id CarnageSwap)·난무는 두 방향(질서 → 폭동 · 폭동 → 질서)이 있고 사건 Weapon 에서 무기 묶음이 바뀐다 — 그 뒤 키는 바뀐 묶음의 W·O 로 적혀 있다.
	W = 오른손 칼 · O = 등의 칼. WAt·OAt = 매단 곳(0 제자리, 1 오른손, 2 왼손, 3 몸통 — CombatRig.Apply).
	키가 촘촘한 것은 부위마다 다른 때에 떠나고 멎는 곡선을 옮겨 적은 것이다. 키 끝 주석이 그 박이다.
	이펙트는 Fx/Berserker. 자세는 tools/combat/design/war3_poses.py, 잇는 길은 war_path.py, 이 파일은 war_gen.py 가 만든다. 손으로 고치지 말 것.
]]
local Kit = require(script.Parent.Parent.MotionKit)
local K = Kit.K

'''
LINKS = {"Order": '\t\t-- 이어 쓰면 앞 스킬의 버팀에서 바로 이어지는 모션(CombatDirector.PlaySkill)\n\t\tLinks = { Reves = { After = "Tajo", Skill = "RevesLink" }, Estocada = { After = "Reves", Skill = "EstocadaLink" } },\n', "Riot": ""}


def main():
    texts = {}
    for riot in (False, True):
        g = "Riot" if riot else "Order"
        base, skills = common(riot)
        skills += (riot_skills() if riot else order_skills()) + [swap(riot), carnage(riot)]
        texts[g] = base + ("" if ONLY else LINKS[g]) + "\t\tSkills = {\n" + "\n".join(skills) + "\t\t},\n"
    for g in ("Order", "Riot"):
        if g + ".Carnage" in FULL:
            print("%s 난무 %.2f초 · 키 %d · 타격 %s · 20타 %.2f" % (g, FULL[g + ".Carnage"][-1][0], len(FULL[g + ".Carnage"]), HITS, CROSS))
    found = [(k, lasting(v) if "뚫" in k else v) for k, v in BADS.items()] + [("사용자 분포 밖", [x for x in G["BAD"] if not limits_ok(x)]), ("튀는 곳", [x for x in G["JUMPS"] if not jump_ok(x)])]
    for what, v in found:
        print(what + ":", "없음" if not v else "%d\n  " % len(v) + "\n  ".join(grouped(v)))
    for what, v in (("얼어붙은 버팀", STILL), ("고른 박자", EVEN)):
        print(what + ":", v or "없음")
    print("모션마다 길이 · 키 · 가장 큰 값(보통/센 박)")
    for n, w in G["WORST"].items():
        print("  %-20s %.2f초 %3d " % (n, FULL[n][-1][0], len(FULL[n])), "  ".join("%s %.2f/%.2f" % (k, w.get((k, False), 0), w.get((k, True), 0)) for k in ("Leg", "Arm", "LegAir", "ArmAir", "Lean")))
    fail = any(v for _, v in found) or STILL or EVEN
    if not ONLY:
        used = [n for n in V.SPOTS if any(", %s," % n in t or ", %s)" % n in t for t in texts.values())]
        lines = "\n".join("-- %s\nlocal %s = { %s }" % (V.SPOT_NOTES[n].split("\n")[0], n, ", ".join("%s = %s" % (k, G["f"](V.SPOTS[n][k])) for k in G["KEYS"])) for n in used)
        order = "\n".join(x[1:] if x.startswith("\t\t") else x for x in texts["Order"].split("\n"))
        pickle.dump(FULL, open(os.path.join(HERE, "..", "out", "war_full.pkl"), "wb"))  # 그림 도구(war_render.py)가 읽는다
        out = HEAD + lines + "\n\nreturn {\n" + order + "\t-- 폭동 묶음(CombatMotions.ByType.WarRiot)\n\tRiot = {\n" + texts["Riot"] + "\t},\n}\n"
        open(os.path.join(HERE, "..", "..", "..", "src", "shared", "Combat", "Motions", "Berserker.luau"), "w", encoding="utf-8", newline="\n").write(out)
        print("씀: Motions/Berserker.luau %d줄 %d KB" % (out.count("\n") + 1, len(out.encode()) // 1024), "" if not fail else "(잣대를 벗어난 곳 있음)")
    elif PUT:
        put()
    return 1 if fail else 0


def put():
    """짠 모션만 Berserker.luau 와 그림용 묶음에 갈아 끼운다"""
    path, pkl = os.path.join(HERE, "..", "..", "..", "src", "shared", "Combat", "Motions", "Berserker.luau"), os.path.join(HERE, "..", "out", "war_full.pkl")
    s = open(path, encoding="utf-8").read()
    for (n, _indent), (tab, text) in BLOCKS.items():
        g, name = n.split(".")
        if g == "Order":  # 질서 묶음은 한 칸 덜 들여 쓴다
            tab, text = tab[1:], "\n".join(x[1:] if x.startswith("\t\t") else x for x in text.split("\n"))
        a = s.index("\n%s%s = {\n" % (tab, name), 0 if g == "Order" else s.index("\n\tRiot = {\n"))
        a, b = s.rindex("\n", 0, a) + 1, s.index("\n%s},\n" % tab, a) + len(tab) + 4
        s = s[:a] + text + s[b:]
        for x in [x for x in V.SPOTS if ", %s," % x in text or ", %s)" % x in text]:
            line = "local %s = { %s }" % (x, ", ".join("%s = %s" % (k, G["f"](V.SPOTS[x][k])) for k in G["KEYS"]))
            s = re.sub(r"^local %s = .*$" % x, lambda m: line, s, flags=re.M) if "\nlocal %s = " % x in s else s.replace("\n\nreturn {\n", "\n-- %s\n%s\n\nreturn {\n" % (V.SPOT_NOTES[x].split("\n")[0], line), 1)
    open(path, "w", encoding="utf-8", newline="\n").write(s)
    full = pickle.load(open(pkl, "rb"))
    full.update(FULL)
    pickle.dump(full, open(pkl, "wb"))
    print("갈아 끼움:", *[n for n, _ in BLOCKS])


if __name__ == "__main__":
    sys.exit(main())
