# -*- coding: utf-8 -*-
"""rules.py <dump.json> [앞글자] [-v] — 모션 규칙 검사기(회사/모션_규칙.md 의 표를 그대로 잰다). dump.json 은 dump.luau 로 뽑는다.
기준값은 사용자가 Eclipse 로 짠 다섯 직업에서 나왔다: 규칙마다 '어긴 프레임 몫'의 한도를 사용자 모션 열에 아홉이 지키는 자리에 두었다. 끝값 = 어긴 (모션·규칙) 수.
  python rules.py --self dump_사용자.json   사용자 모션이 규칙마다 80% 넘게 지키는지(기준값이 틀어지지 않았나) 본다"""
import json
import sys

import numpy as np
import stage as S
from slide import slide, splay, soles
from study import pose

DEG = 180 / np.pi


def elbow(P, side):
    """팔뚝의 위 끝(팔꿈치)이 어깨에서 떨어진 자리(바깥 · 위 · 뒤), 팔뚝 방향(팔꿈치 → 손). 몸통 공간"""
    e, R = P[side + "Arm"]
    s = 1 if side == "R" else -1
    q, d = e - S.SHOULDER[side + "Arm"], -R[:, 1]
    return np.array([q[0] * s, q[1], q[2]]), np.array([d[0] * s, d[1], d[2]])


def arms(P):
    return [elbow(P, s) for s in "RL"]


def lean(P):
    return -S.euler(P["Root"][1])[0]


def speed(Ps):
    """몸통·두 손·두 발의 평균 빠르기(1/30초)"""
    T = np.array([[P["Root"][0], *(P["Root"][0] + P["Root"][1] @ S.hand(P, s) for s in "RL"), *(f for f, _ in soles(P))] for P in Ps])
    return np.linalg.norm(np.diff(T, axis=0), axis=2).mean(1) * 30


def wrist(Ps, n=4):
    """무기가 가장 빨리 도는 0.13초 동안 무기 · 팔뚝(덜 도는 팔 말고 오른팔)이 돈 각"""
    turn = lambda V_: np.degrees(np.arccos(np.clip((V_[1:] * V_[:-1]).sum(1), -1, 1)))  # noqa: E731
    w = turn(np.array([P["Root"][1] @ P["W"][1][:, 1] for P in Ps]))
    f = turn(np.array([P["Root"][1] @ P["RArm"][1][:, 1] for P in Ps]))
    i = max(range(len(w) - n + 1), key=lambda i: w[i:i + n].sum())
    return w[i:i + n].sum(), f[i:i + n].sum()


SPIN = ("Throw", "Daphne", "ProtagonistStrike", "TearDown")   # 그림으로 확인한 예외: 병이 손을 떠남 · 꽃을 흔듦 · 몸이 통째로 도는 낫 · 한 손 풍차


def grip(P):
    """팔꿈치 - 손 - 칼끝 각(180 = 팔과 칼이 일자)"""
    return float(np.degrees(np.arccos(np.clip(P["RArm"][1][:, 1] @ P["W"][1][:, 1], -1, 1))))


THRUST = ("Estocada", "EstocadaLink")


def ground(P):
    return min(v for _, v in soles(P)) < -2.6


# 규칙: 번호 · 이름 · 프레임마다 어겼나(한 자세) · 어긴 몫의 한도. 몫은 그 규칙이 걸리는 자세 가운데서 센다(None = 안 걸림)
def _any(xs):
    xs = [x for x in xs if x is not None]
    return any(xs) if xs else None


FRAME = [
    ("A1", "팔뚝이 위를 향하면 팔꿈치는 어깨보다 0.4 넘게 처지거나 0.7 넘게 앞으로 나온다", lambda P: _any((q[1] > -.4 and q[2] > -.7) if d[1] > .2 else None for q, d in arms(P)), .5),
    ("A2", "팔뚝이 수평이면 팔꿈치는 어깨보다 0.2 넘게 처지거나 0.7 넘게 앞으로 나온다", lambda P: _any((q[1] > -.2 and q[2] > -.7) if -.5 < d[1] <= .2 else None for q, d in arms(P)), .5),
    ("A3", "팔뚝이 늘어지면 팔꿈치는 어깨 위로 안 올라간다", lambda P: _any(q[1] > .3 if d[1] <= -.5 else None for q, d in arms(P)), .15),
    ("A4", "팔 덩이를 어깨에 꽂아 휘두르지 않는다", lambda P: any(np.linalg.norm(q) < .35 and d[1] > -.87 for q, d in arms(P)), .2),
    ("L1", "두 정강이는 같은 쪽으로 눕는다(∧ 금지)", lambda P: (splay(P)[0] > 4 or splay(P)[1] > 8) if ground(P) else None, .25),
    ("B1", "몸통을 뒤로 젖히지 않는다", lambda P: lean(P) < -8, .15),
]


def whole(name, Ps, dash):
    """모션 하나를 통째로 보는 규칙 → [(번호, 어겼나, 잰 값)]"""
    z = [P["Root"][0][2] for P in Ps]
    foot = slide(Ps)[0]
    out = [] if dash or z[0] - min(z) > 1.8 else [("L2", foot > .5, "버팀발 %.2f" % foot)]              # 몸째 앞으로 뛰어드는 찌르기는 축 발도 간다
    if name.startswith("Skills.") and name[7:] not in ("Guard", "Meditate"):
        s = speed(Ps)
        k = int(s.argmax())
        w = k
        while w and s[w - 1] > s[k] * .12:
            w -= 1
        r = w / min(len(Ps), k + 8)                                                            # 친 뒤 0.25초까지만 센다: 그 뒤 버팀은 사용자 모션엔 재생기(RECOVER)가 붙인다
        out.append(("T1", r < .5, "모음 %d%%" % (100 * r)))
        if all("W" in P for P in Ps) and len(Ps) > 5:
            w, f = wrist(Ps)
            if w > 120 and name[7:] not in SPIN:
                out.append(("W1", f / w < .25, "무기 %.0f도에 팔뚝 %.0f도" % (w, f)))
    if name == "Idle":
        n = np.array([S.euler(P["Root"][1] @ P["Head"][1]) for P in Ps])
        out.append(("T2", not 3.9 <= len(Ps) / 30 <= 4.7 or np.ptp(n[:, 0]) > 9, "%.2f초 고개 %.0f도" % (len(Ps) / 30, np.ptp(n[:, 0]))))
    return out


NAME = dict([(a, b) for a, b, _, _ in FRAME], L2="축 발은 안 미끄러진다(몸째 뛰어드는 것은 뺌)", T1="스킬은 절반 넘게 모으는 데 쓴다", W1="크게 휘두를 때 팔뚝도 무기 회전의 1/4 넘게 돈다(무기만 손목에서 꺾지 않는다)", T2="대기는 숨 하나(4~4.5초), 고개는 가만히", W3="큰 칼: 팔꿈치-손-칼끝이 120도를 안 넘는다(찌르기 뺌)")


def check(name, Ps, dash=False):
    """→ [(번호, 어겼나, 잰 값)]"""
    if name.startswith("Field") or name in ("Held", "Death"):
        return []
    out = []
    for no, _, f, lim in FRAME:
        v = [x for x in map(f, Ps) if x is not None]
        if len(v) > 2:
            r = float(np.mean(v))
            out.append((no, r > lim and sum(v) > 2, "%d%%" % (100 * r)))
    return out + whole(name, Ps, dash)


def table(sets, verbose=False):
    """sets = [(직업, 모션, 자세들, dash)] → 규칙마다 지킨 모션 몫을 적고, 어긴 곳을 적는다"""
    n, bad, lines = {}, {}, []
    for c, m, Ps, dash in sets:
        r = check(m, Ps, dash)
        if c.startswith("Berserker") and not m.endswith(THRUST):
            g = [grip(P) for P in Ps if "W" in P]
            r.append(("W3", sum(x > 121 for x in g) > 2, "%.0f도" % max(g)))
        for no, b, _ in r:
            n[no] = n.get(no, 0) + 1
            bad[no] = bad.get(no, 0) + b
        if any(b for _, b, _ in r):
            lines.append("  %-12s %-20s %s" % (c, m, " · ".join("%s(%s)" % (no, v) for no, b, v in r if b)))
    for no in NAME:
        if no in n:
            print("%s %3d%% 지킴 (%d/%d)  %s" % (no, 100 - 100 * bad[no] / n[no], n[no] - bad[no], n[no], NAME[no]))
    if verbose and lines:
        print("\n".join(lines))
    return {no: 1 - bad[no] / n[no] for no in n}, sum(bad.values())


def load(path, pre=""):
    d = json.load(open(path))
    out = []
    for c in d:
        if c.startswith(pre):
            for m, rows in sorted(d[c].items()):
                Ps = [pose(r) for r in rows]
                Ps = [P for P in Ps if max(abs(P[k][0]).max() for k in ("RArm", "LArm")) < 6]    # 던진 팔은 뺀다
                far = max(abs(P["Root"][0]).max() for P in Ps) > 6 if Ps else False
                if len(Ps) > 4:
                    out.append((c.split("/")[-1], m, Ps, far))
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    if "--self" in sys.argv:
        ok, _ = table(load(a[0], "Authored/"), True)
        low = {k: round(v, 2) for k, v in ok.items() if v < .8}
        print("기준값", "틀어짐 %s" % low if low else "맞음: 규칙마다 사용자 모션의 80% 넘게 지킨다")
        sys.exit(bool(low))
    sys.exit(min(table(load(*a), "-v" in sys.argv)[1], 99))
