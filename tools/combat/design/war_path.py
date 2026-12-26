"""전쟁광 모션의 길(2026-12-24, 회사/지시/전쟁광_모션_2.md 2단계): 핵심 자세 몇 개 → 끊기지 않는 움직임 하나.

앞 판이 뚝뚝 끊긴 까닭은 키마다 온몸이 같이 섰다 같이 떠났기 때문이다. 여기서는
  · 부위마다(골반·몸통·머리·발·팔·칼) 값을 뽑아 자세들을 한 곡선(PCHIP — 지나치지 않는 매끈한 3차)으로 꿰뚫고 지나간다.
    서는 곳은 거의 같은 자세 둘을 이어 적은 곳뿐이다(버팀 = 조금씩 더 밀려 내려감)
  · 부위마다 곡선을 읽는 시각이 다르다: 골반이 먼저, 어깨, 손, 칼끝 순(LEAD). 버스터는 더 늦다 — 칼이 무거워 보이는 까닭
  · 칼은 매단 손에 붙고, 거드는 손은 그 칼의 자루를 따라간다. 땅에 끌리는 칼끝은 땅에 붙어 있다
시간은 손으로 정한다(물리 계산 없음).
"""
import math

import numpy as np

import war_poses as W
from azure_poses import add, dist, mix, mm, mv, norm, scale, sub, tr

A = W.A
CLAY, BUST = W.CLAY, W.BUST
FLOOR = -2.96
LEAD = {"root": 0.03, "T": 0.014, "H": 0.035, CLAY: -0.022, BUST: -0.038}  # 곡선을 읽는 시각의 차(초). + 먼저, − 늦게
HANDS = {1: "R", 2: "L"}


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Curve:
    """값 줄 하나(열마다 PCHIP). quat = 사원수(부호를 맞추고 읽을 때 길이를 1 로)"""

    def __init__(self, ts, vs, quat=False):
        v = np.array(vs, float)
        if quat:
            for i in range(1, len(v)):
                if v[i] @ v[i - 1] < 0:
                    v[i] = -v[i]
        self.t, self.v, self.quat = np.array(ts, float), v, quat
        h = np.diff(self.t)[:, None]
        d = np.diff(v, axis=0) / h
        m = np.zeros_like(v)
        if len(v) > 2:
            a, b, w1, w2 = d[:-1], d[1:], 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
            ok = a * b > 0
            m[1:-1][ok] = ((w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)))[ok]
        self.m = m

    def __call__(self, t):
        T = self.t
        t = min(max(t, T[0]), T[-1])
        i = min(int(np.searchsorted(T, t, "right")) - 1, len(T) - 2)
        h = T[i + 1] - T[i]
        x = (t - T[i]) / h
        a, b, p, q = self.v[i], self.v[i + 1], self.m[i] * h, self.m[i + 1] * h
        r = a + x * (p + x * (3 * (b - a) - 2 * p - q + x * (2 * (a - b) + p + q)))
        if self.quat:
            r = r / np.linalg.norm(r)
        return tuple(r.tolist())


def untwist(qs):
    """팔은 정사각 기둥이라 제 축으로 90도씩 돌려도 똑같이 보인다: 처음·끝은 그대로 두고, 사이 자세마다 넷 중 앞뒤와 비틀림이 가장 적은 쪽을 고른다
    (안 그러면 두 자세 사이에서 팔뚝이 180도까지 돌며 쥔 칼과 손이 크게 휘돈다)"""
    turn = [quat(A.ry(90 * k)) for k in range(4)]
    opts = [[np.array(quat(mm(mat(q), mat(t)))) for t in (turn if 0 < i < len(qs) - 1 else turn[:1])] for i, q in enumerate(qs)]
    cost, back = [0.0], []
    for a, b in zip(opts, opts[1:]):
        c = [[cost[i] + (1 - abs(float(x @ y))) for i, x in enumerate(a)] for y in b]
        back.append([min(range(len(row)), key=row.__getitem__) for row in c])
        cost = [min(row) for row in c]
    k, out = 0, []
    for o, bk in zip(reversed(opts), back[::-1] + [None]):
        out.append(tuple(o[k].tolist()))
        k = bk[k] if bk else 0
    return out[::-1]


quat = mat = hang = to_orient = swing = arm_low = lift = None  # war_gen 이 azure_gen 의 것을 넣어 준다


def slot_of(P, name):
    return "W" if P["_"]["sword"]["W"] == name else "O"


def grips(P):
    """손마다 (칼 이름, 쥔 자리)"""
    return {s: (P["_"]["sword"][P["_"][s][0]], P["_"][s][1]) if P["_"].get(s) else None for s in "RL"}


def read(P):
    """자세 → 부위 값"""
    w = W.solve(P)
    T, r = w["Torso"], P["Root"]
    v = {"root": (r[0], r[1] + lift(P), r[2]), "yaw": [r[4]], "T": quat(T.R), "H": quat(w["Head"].R)}
    for s in "RL":
        fx, fz, up, R = P["_"][s + "L"]
        v["f" + s], v["F" + s] = (fx, fz, up), quat(R)
        limb = w[s + "Arm"]
        v["e" + s] = mv(tr(T.R), sub(limb.pt((0, 1, 0)), A.shoulder_pt(P, s)))
        v["A" + s] = quat(limb.R)
    for n in (CLAY, BUST):
        c = W.wcf(P, slot_of(P, n))
        v[n] = quat(c.R)
        v[n + "at"] = mv(tr(T.R), sub(c.p, T.p))  # 등에 있을 때: 몸통에서 본 자리·돌림
        v[n + "on"] = quat(mm(tr(T.R), c.R))
    return v


class Path:
    """keys = [(시각, 자세)] · mounts = [(시각, {칼: 1 오른손 | 2 왼손 | 3 등})] — 그 시각부터. names = [(시각, 오른손 칸 W 의 칼)] — Weapon 사건으로 칸이 바뀐다
    hops = [(처음, 끝, 높이)] 두 발이 번갈아 떠서 미끄러지듯 옮겨 가는 사이(Dash 가 몸을 옮긴다)
    spin = 온몸이 여러 바퀴 돈다: 자세에 적힌 골반 돌기를 그대로 믿고, 모든 방향을 골반에서 본 것으로 잇는다
    shake = [(처음, 끝, 도)] 힘을 주어 떨리는 사이(끝으로 갈수록 커진다) · lag = 늦는 정도 배수"""

    def __init__(self, keys, mounts=None, names=None, hops=(), shake=(), lag=1.0, spin=False, fold=120):
        self.t = [k[0] for k in keys]
        self.P = [k[1] for k in keys]
        self.sig = [grips(P) for P in self.P]
        self.tips = [P["_"].get("tip", {}) for P in self.P]
        self.sunk = [bool(P["_"].get("sunk")) for P in self.P]
        self.low = [{n: W.low(P, slot_of(P, n)) for n in (CLAY, BUST)} for P in self.P]
        first = {n: W.mount(self.P[0], slot_of(self.P[0], n)) for n in (CLAY, BUST)}
        self.mounts = [(self.t[0], first)] + list(mounts or [])
        self.names = [(self.t[0], self.P[0]["_"]["sword"]["W"])] + list(names or [])
        self.hops, self.shake, self.lag, self.spin, self.fold = hops, shake, lag, spin, fold
        vals = [read(P) for P in self.P]
        for i in range(1, len(vals)):  # 골반 돌기는 가까운 쪽으로 이어 적는다
            a, b = vals[i - 1]["yaw"][0], vals[i]["yaw"][0]
            if not (spin and "turn" in self.P[i]["_"] and "turn" in self.P[i - 1]["_"]):
                vals[i]["yaw"] = [a + (b - a + 180) % 360 - 180]
        if spin:
            for v in vals:
                B = A.ry(-v["yaw"][0])
                for k in list(v):
                    if len(v[k]) == 4 and not k.endswith("on"):
                        v[k] = quat(mm(B, mat(v[k])))
                    elif k in ("fR", "fL"):
                        x = mv(B, (v[k][0], 0, v[k][1]))
                        v[k] = (x[0], x[2], v[k][2])
        for k in ("AR", "AL"):
            for v, q in zip(vals, untwist([v[k] for v in vals])):
                v[k] = q
        for n in (CLAY, BUST):  # 등에 있지 않은 자세의 '등 자리'는 가장 가까운 등 자세 것
            on = [i for i, P in enumerate(self.P) if W.mount(P, slot_of(P, n)) == 3 or self.near_back(n, self.t[i])]
            for i, v in enumerate(vals):
                if on and i not in on:
                    j = min(on, key=lambda k: abs(self.t[k] - self.t[i]))
                    v[n + "at"], v[n + "on"] = vals[j][n + "at"], vals[j][n + "on"]
        self.c = {k: Curve(self.t, [v[k] for v in vals], quat=len(vals[0][k]) == 4) for k in vals[0]}
        self.still = sorted([self.t[0], self.t[-1]] + [m[0] for m in self.mounts[1:]])

    def near_back(self, n, t):
        """등에서 막 뽑거나 막 거는 순간의 자세인가(손이 쥐었지만 칼은 아직 등 자리)"""
        return any(abs(t - m[0]) < 1e-6 and (a[1].get(n) == 3) != (m[1].get(n) == 3) for a, m in zip(self.mounts, self.mounts[1:]))

    def at(self, k, t):
        """부위 k 를 제 시각에 읽는다. 시작·끝·칼을 옮겨 다는 순간엔 시차가 사라진다"""
        d = LEAD.get(k, 0.0) * self.lag
        if d:
            d *= smooth(min(abs(t - x) for x in self.still) / 0.12)
        return t + d

    def mount(self, t):
        return next(m[1] for m in reversed(self.mounts) if t >= m[0] - 1e-9)

    def pole(self, i, s):
        """자세 i 에서 칼을 쥔 s 팔뚝이 향한 쪽(손 → 팔꿈치, 몸통 공간)"""
        P = self.P[i]
        if not self.sig[i][s]:
            return None
        w = W.solve(P)
        return mv(tr(w["Torso"].R), mv(w[s + "Arm"].R, (0, 1, 0)))

    def bend(self, Q, s, slot, at, i, u, strength, T):
        """s 팔을 칼 쪽으로 접는다. fold - 25 도부터 부드럽게 눌러 fold 도에 다가가고(넘는 순간 덜컥 멎지 않게), 거드는 팔은 팔꿈치가 어깨에서 2.1 넘게 떨어질 만큼은 접지 않는다"""
        main = HANDS.get(at)
        limb, blade = W.solve(Q)[s + "Arm"], W.wcf(Q, slot)
        up, d = mv(limb.R, (0, 1, 0)), mv(blade.R, (0, 1, 0))
        c = sum(x * y for x, y in zip(up, d))
        deg, soft = math.degrees(math.acos(max(-1, min(1, c)))), self.fold - 25
        if deg <= soft:
            return
        k = norm(sub(up, scale(d, c)))
        pa, pb = self.pole(i, s), self.pole(i + 1, s)  # 팔이 칼의 연장선을 지날 때 접는 쪽이 홱 뒤집히지 않게: 앞뒤 자세에서 접힌 쪽을 이어 쓴다
        pa, pb = (pb if pa is None else pa), (pa if pb is None else pb)  # 막 잡거나 놓는 손은 쥔 쪽 자세 것
        if pa is not None:
            v = mv(T.R, mix(pa, pb, smooth(u)))
            v = sub(v, scale(d, sum(x * y for x, y in zip(v, d))))
            far = dist(v, (0, 0, 0))
            if far > 0.05:
                k = norm(mix(k, scale(v, 1 / far), smooth((deg - soft) / 35) * smooth(far / 0.4)))
        want, h, sh = soft + 25 * (1 - math.exp((soft - deg) / 25)), limb.pt((0, -1, 0)), A.shoulder_pt(Q, s)
        room = max(2.6 if s == main else 2.1, dist(limb.pt((0, 1, 0)), sh))  # 칼이 매달린 손은 규칙이 먼저

        def folded(f):
            x = math.radians(deg + (want - deg) * f)
            v = norm(mix(up, add(scale(d, math.cos(x)), scale(k, math.sin(x))), min(1, f * 4)))
            return v, sub(add(h, scale(v, 2)), sh)

        lo, hi = 0.0, strength
        if dist(folded(hi)[1], (0, 0, 0)) > room:
            for _ in range(8):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if dist(folded(m)[1], (0, 0, 0)) <= room else (lo, m)
            hi = lo
        v, e = folded(hi)
        hang(Q, s, mv(tr(T.R), e), A.turn_to(limb.R, scale(v, -1)), 3)
        W.place(Q, slot, blade.R, blade.p, at)

    def turned(self, k, t):
        """부위 k 의 월드 회전(시각 t)"""
        R = mat(self.c[k](t))
        return mm(A.ry(self.c["yaw"](t)[0]), R) if self.spin else R

    def __call__(self, t):
        c = self.c
        i = min(max(0, int(np.searchsorted(self.t, t + 1e-9, "right")) - 1), len(self.t) - 2)
        u = min(1.0, max(0.0, (t - self.t[i]) / (self.t[i + 1] - self.t[i])))
        main = next(m[1] for m in reversed(self.names) if t >= m[0] - 1e-9)
        names = {"W": main, "O": BUST if main == CLAY else CLAY}
        hop = {"R": 0.0, "L": 0.0}
        rise = 0.0
        for a, b, h in self.hops:
            if a < t < b:
                x = (t - a) / (b - a)
                rise += 0.42 * h * math.sin(math.pi * x)
                hop["L"] += h * math.sin(math.pi * min(1, x / 0.86)) ** 0.7
                hop["R"] += h * math.sin(math.pi * max(0, (x - 0.14) / 0.86)) ** 0.7
        root, yaw = c["root"](self.at("root", t)), c["yaw"](self.at("root", t))[0]
        Q = {"Root": (root[0], root[1] + rise, root[2], 0, yaw, 0), "RThigh": (0, 0, 0, 0), "LThigh": (0, 0, 0, 0), "_": {"sword": names}}
        TR = self.turned("T", self.at("T", t))
        Q["Torso"] = tuple(to_orient(mm(tr(A.pelvis(yaw, 0)), TR)))
        Q["Head"] = tuple(to_orient(mm(tr(TR), self.turned("H", self.at("H", t)))))
        for s in "RL":
            f = c["f" + s](t)
            if self.spin:
                x = mv(A.ry(c["yaw"](t)[0]), (f[0], 0, f[1]))
                f = (x[0], x[2], f[2])
            a, b = self.P[i]["_"][s + "L"], self.P[i + 1]["_"][s + "L"]
            far, up = math.hypot(b[0] - a[0], b[1] - a[1]), max(0.0, f[2])
            if far > 0.1 and a[2] < 0.05 and b[2] < 0.05:  # 한 걸음: 떼고 → 옮기고 → 딛는다
                x = smooth((u - 0.1) / 0.8)
                f = (a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x)
                up = min(0.45, 0.14 + 0.2 * far) * math.sin(math.pi * u) ** 0.7
            elif far > 0.1 and (a[2] < 0.05) != (b[2] < 0.05):  # 떼는 중: 먼저 들고 나아간다 · 딛는 중: 먼저 닿을 자리로 가고 내린다
                x, up = (u ** 2, b[2] * u ** 0.35) if a[2] < 0.05 else (1 - (1 - u) ** 2, a[2] * (1 - u) ** 0.35)
                f = (a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x)
            elif far <= 0.1 and a[2] < 0.05 and b[2] < 0.05:
                f = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                up = 0.0
            A.put_leg(Q, s, f[:2], up + hop[s], self.turned("F" + s, t))
        Q["W"] = Q["O"] = (0, 0, 0, 0, 0, 0)
        Q["WAt"] = Q["OAt"] = (0,)
        at, held, T = self.mount(t), {}, W.solve(Q)["Torso"]
        slot = {v: k for k, v in names.items()}
        ga, gb = self.sig[i], self.sig[i + 1]
        for n, m in at.items():
            if m == 3:
                x = self.at("T", t)
                W.place(Q, slot[n], mm(T.R, mat(c[n + "on"](x))), T.pt(c[n + "at"](x)), 3)
            else:
                held[HANDS[m]] = n
        tremble = sum(k * smooth((t - a) / (b - a)) * smooth((b - t) / 0.05) * math.sin(t * 95) for a, b, k in self.shake if a < t < b)
        grab = {}  # 거드는 손이 자루에 붙은 정도
        for s in sorted("RL", key=lambda x: x not in held):  # 칼이 매달린 손 먼저, 거드는 손은 그 칼을 따라
            R, e = self.turned("A" + s, t), c["e" + s](t)
            n = held.get(s)
            room = 2.3
            p = hang(Q, s, e, R, room)
            goal, pull = None, 1.0
            if not n:
                a, b = ga[s], gb[s]
                if a and b and a[0] == b[0]:
                    n2, y = a[0], a[1] + (b[1] - a[1]) * u
                elif a and at[a[0]] != 3:  # 놓는 중: 처음엔 자루를 따라가다 떨어진다
                    n2, y, pull = a[0], a[1], 1 - smooth(u / 0.35)
                elif b and at[b[0]] != 3:  # 잡는 중
                    n2, y, pull = b[0], b[1], smooth((u - 0.65) / 0.35)
                else:
                    n2, pull = None, 0.0
                if pull > 0 and n2 and at[n2] in (1, 2, 3):
                    goal = mix(p, W.wcf(Q, slot[n2]).pt((0, y, 0)), pull)
                    if at[n2] != 3:
                        grab[s] = n2, pull
                elif arm_low(p, R) < FLOOR:
                    goal = (p[0], p[1] + FLOOR - arm_low(p, R), p[2])
            if goal:
                sh = A.shoulder_pt(Q, s)
                for _ in range(9):
                    R = A.turn_to(R, norm(sub(goal, add(sh, mv(T.R, e)))))
                    p = hang(Q, s, e, R, room)
                    e = mv(tr(T.R), add(mv(T.R, e), sub(goal, p)))
                    k = dist(e, (0, 0, 0))
                    e = scale(e, min(1, room / k)) if k > 1e-9 else e
                hang(Q, s, e, R, room)
            if n:
                a, b = ga[s], gb[s]
                ya, yb = (a[1] if a and a[0] == n else None), (b[1] if b and b[0] == n else None)
                y = (ya if yb is None else yb if ya is None else ya + (yb - ya) * u) or 0.0
                Rw = self.turned(n, self.at(n, t))
                if tremble:
                    Rw = mm(A.rx(tremble), Rw)
                ta, tb = self.tips[i].get(n), self.tips[i + 1].get(n)
                want = ta + (tb - ta) * u if ta is not None and tb is not None else None
                floor = -99 if self.sunk[i] or self.sunk[i + 1] else min(FLOOR, self.low[i][n], self.low[i + 1][n])
                for _ in range(14):  # 끌리는 칼끝은 땅에 붙이고, 아니면 땅을 스치지 않게 손목으로 끝을 든다
                    W.place(Q, slot[n], Rw, sub(p, mv(Rw, (0, y, 0))), 1 if s == "R" else 2)
                    lo = W.low(Q, slot[n])
                    off = want - lo if want is not None else max(0.0, floor - lo)
                    if abs(off) < 0.01:
                        break
                    d = mv(Rw, (0, 1, 0))
                    Rw = mm(swing(d, norm((d[0], d[1] + off / 5.0, d[2]))), Rw)
        for s in "RL":
            a, b = ga[s], gb[s]
            n, k = (held[s], 1.0) if s in held else grab.get(s, (None, 0.0))
            if n and k > 0 and self.fold:  # 규칙 W3: 팔꿈치-손-칼끝이 fold 도를 넘으면 손과 칼은 그대로 두고 팔뚝만 그만큼 접는다
                self.bend(Q, s, slot[n], at[n], i, u, k, T)
            n = held.get(s)
            if n:
                k = a if a and a[0] == n else b if b and b[0] == n else None
                y = 0.0 if k is None else (a[1] + (b[1] - a[1]) * u if a and b and a[0] == b[0] == n else k[1])
                Q["_"][s] = (slot[n], y)
            else:
                Q["_"][s] = (slot[a[0]], a[1] + (b[1] - a[1]) * u) if a and b and a[0] == b[0] and at[a[0]] != 3 else None
        Q["_"]["sunk"] = self.sunk[i] or self.sunk[i + 1]
        return Q
