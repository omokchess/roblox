# -*- coding: utf-8 -*-
"""stage.py — 전투 모션을 손으로 짜는 판(2026-12-26, 나머지 일곱 직업). 자세 도구 · 잇기 · 그림 · Luau 쓰기.

좌표 = 캐릭터 공간(x 오른쪽 · y 위 · z 뒤, 적은 −z, 발바닥 −3). R6 한 덩이 몸 그대로: 허리는 굽지 않고(Torso 0) 몸통째 기운다 — 사용자 모션과 같다.
자세 P = 이름 → (자리 3, 돌림 3×3)
  Root 몸통 가운데(HRP 공간) · Head 고개(몸통 공간, 자리 안 씀) · RArm/LArm 팔 덩이의 위 가운데 = 팔꿈치(몸통 공간)
  RLeg/LLeg 다리 덩이의 위 가운데 = 무릎(HRP 공간 — 몸이 움직여도 발이 땅에 붙는다) · W/O 무기(자리 = 손에서 미끄러뜨린 만큼(무기 축), 돌림 = 몸통 공간)
키 사이는 자리·쿼터니언을 에르미트 곡선으로 잇는다: 보통 키는 멈춰 닿고(사용자 이징과 같은 S자), thru 키는 지나간다.
채널마다 늦음(LAG)을 준다: 무기가 손보다, 고개가 몸보다 조금 늦게 따라온다.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
D = math.pi / 180
V = lambda *a: np.array(a, float)  # noqa: E731
CH = ("Root", "Head", "RArm", "LArm", "RLeg", "LLeg", "W", "O")
SHOULDER = {"RArm": V(1.5, 1, 0), "LArm": V(-1.5, 1, 0)}
UPPER = 1.5                                                                                    # 숨은 윗팔 길이(사용자 스킬 가운데값 1.2~1.6)
HIP = {"RLeg": V(.5, -1, 0), "LLeg": V(-.5, -1, 0)}
C0 = {"RArm": V(1, .5, 0), "LArm": V(-1, .5, 0), "RLeg": V(1, -1, 0), "LLeg": V(-1, -1, 0)}
C1 = {"RArm": V(-.5, .5, 0), "LArm": V(.5, .5, 0), "RLeg": V(.5, 1, 0), "LLeg": V(-.5, 1, 0)}
GRIP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # Angles(-90, 0, 0)


def rot(x=0, y=0, z=0):
    """fromOrientation(도) = Ry·Rx·Rz. x+ 뒤로 젖힘(팔은 앞으로 듦) · y+ 왼쪽으로 돌기 · z+ 왼쪽으로 기울기"""
    a, b, c = x * D, y * D, z * D
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def frame(y, front):
    """+Y = y, −Z 가 front 쪽에 가깝게"""
    y = unit(y)
    x = np.cross(np.array(front, float), y)
    if np.linalg.norm(x) < 1e-3:
        x = np.cross(V(.13, .2, -1), y)
    x = unit(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def quat(R):
    m = R
    t = np.trace(m)
    if t > 0:
        k = math.sqrt(t + 1) * 2
        return V((m[2, 1] - m[1, 2]) / k, (m[0, 2] - m[2, 0]) / k, (m[1, 0] - m[0, 1]) / k, k / 4)
    i = int(np.argmax(np.diag(m)))
    j, l = (i + 1) % 3, (i + 2) % 3
    k = math.sqrt(1 + m[i, i] - m[j, j] - m[l, l]) * 2
    q = np.zeros(4)
    q[i], q[j], q[l], q[3] = k / 4, (m[j, i] + m[i, j]) / k, (m[l, i] + m[i, l]) / k, (m[l, j] - m[j, l]) / k
    return q


def mat(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


# ================================================================ 자세
def copy(P, **over):
    Q = dict(P)
    Q.update(over)
    return Q


def body(P, x=None, y=None, z=None, lean=None, yaw=None, roll=None, look=None, style=True):
    """몸통을 놓는다. lean + = 앞으로 숙임 · yaw + = 왼쪽(화면 앞쪽) 보기 · roll + = 왼쪽 기울기. look = (위아래 + 위, 좌우 + 왼쪽[, 갸웃]) 적 쪽(−z)이 0 인 시선.
    팔·무기는 몸통에 붙어 따라오고 발은 땅에 남는다"""
    p, R = P["Root"]
    o = euler(R)
    q = V(p[0] if x is None else x, p[1] if y is None else y, p[2] if z is None else z)
    if style:                                                                                # 사용자 몸 쓰는 법: 힘을 모을 때도 젖히지 않고 앞으로 숙인다 · 몸을 옆으로 많이 틀지 않는다
        lean = 14 - (14 - lean) * .25 if lean is not None and lean < 14 else lean
        yaw = math.copysign(18 + (abs(yaw) - 18) * .35, yaw) if yaw is not None and 18 < abs(yaw) < 100 else yaw
    R2 = rot(o[0] if lean is None else -lean, o[1] if yaw is None else yaw, o[2] if roll is None else roll)
    Q = dict(P)
    head = R @ P["Head"][1]
    Q["Root"] = (q, R2)
    Q["Head"] = (V(0, 0, 0), R2.T @ (head if look is None else rot(look[0], look[1], look[2] if len(look) > 2 else 0)))
    return Q


def euler(R):
    """rot 의 거꾸로(도)"""
    x = math.asin(max(-1, min(1, -R[1, 2])))
    return x / D, math.atan2(R[0, 2], R[2, 2]) / D, math.atan2(R[1, 0], R[1, 1]) / D


def foot(P, side, x, z, tilt=0, out=0, up=0, turn=None, toe=0):
    """발바닥 가운데를 (x, up, z) 에. tilt = 정강이가 앞으로(무릎이 발보다 앞) 기운 각, out = 무릎이 오른쪽으로 기운 각, turn = 발끝 방향(몸 돌기와 같은 부호)"""
    y = euler(P["Root"][1])[1] if turn is None else turn
    R = rot(0, y, 0) @ rot(-tilt, 0, -out) if turn is not None or True else None
    base = V(x, -3 + up, z)
    low = min((R @ V(a, 0, c))[1] for a in (-.5, .5) for c in (-.5, .5))  # 기운 상자의 모서리가 땅에 닿게
    if up == 0:
        base = base + V(0, -low * (1 - toe), 0)
    Q = dict(P)
    Q[side + "Leg"] = (base + R @ V(0, 2, 0), R)
    return Q


def world(P, d):
    """몸통 공간 방향 ← 캐릭터 공간 방향"""
    return P["Root"][1].T @ np.array(d, float)


def arm(P, side, hand, elbow=(0, 0, 0), front=None, space="body", palm=0):
    """손을 hand 에. 팔 덩이 = 팔뚝(M3): 어깨 → 안 보이는 윗팔 → 팔꿈치 → 팔 덩이 → 손 (회사/모션_규칙.md A1~A4).
    팔꿈치는 아래로 처지고 조금 앞에 놓인다(사용자 스킬: 어깨에서 아래 1.1 · 앞 0.3). 늘어뜨린 팔만 어깨에 붙는다.
    space "body" = 몸통 공간(몸통 가운데 기준), "char" = 캐릭터 공간. elbow = 팔꿈치를 더 보내고 싶은 쪽(몸통 공간)"""
    k = side + "Arm"
    h = np.array(hand, float)
    if space == "char":
        h = P["Root"][1].T @ (h - P["Root"][0])
    s = SHOULDER[k]
    v = h - s
    d = max(float(np.linalg.norm(v)), .05)
    u = v / d
    hang = math.degrees(math.acos(max(-1, min(1, -u[1]))))                                   # 손이 어깨 바로 밑이면 0
    want = UPPER * min(1, max(0, (hang - 12) / 40)) ** .7                                     # 숨은 윗팔이 드러나는 길이
    t = min(1, max(0, (u[1] + .8) / .6))                                                      # 0 = 손이 아래 · 1 = 손이 앞이나 위
    if u[1] < 0:                                                                              # 손이 어깨 밑 가까이면 윗팔을 늘여 팔꿈치가 어깨 위로 솟지 않게
        want = max(want, min(1.9, math.sqrt(max(0, 4 - d * d - .4 * d))) * min(1, -u[1] * 3))
    upper = min(max(want, abs(d - 2) + .02), d + 2 - .02)
    if d - 2 > 1.9:                                                                           # 너무 멀면 손을 당긴다
        d, upper = 3.9, 1.9
        h = s + u * d
    along = (d * d + upper * upper - 4) / (2 * d)
    out = math.sqrt(max(0, upper * upper - along * along))
    side_ = 1 if side == "R" else -1
    pole = V((.25 - .37 * t) * side_, -1, .45 - .75 * t) + np.array(elbow, float) * V(.5, .25, .5)
    pole = pole + V(.7 * side_, 0, -.5) * min(1, max(0, (u[1] - .55) / .35))                  # 손이 머리 위면 팔꿈치는 바깥 앞(얼굴을 안 가로지른다)
    q = pole - u * (pole @ u)
    n = np.linalg.norm(q)
    if n < .3:                                                                                # 손이 어깨 바로 위면 팔꿈치는 앞, 바로 아래면 뒤
        a = V(.25 * side_, 0, 1 - 2 * t)
        q = q + (a - u * (a @ u)) * (.3 - n) / .3
    e = s + u * along + unit(q) * out
    up = unit(e - h)
    e = h + up * 2
    f = V(0, 0, -1) if front is None else np.array(front, float)
    R = frame(up, f) @ rot(0, palm, 0)
    Q = dict(P)
    Q[k] = (e, R)
    return Q


def hand(P, side):
    e, R = P[side + "Arm"]
    return e - R[:, 1] * 2


def handw(P, side):
    return P["Root"][0] + P["Root"][1] @ hand(P, side)


def hold(P, d, edge, slide=0, slot="W", space="char"):
    """무기: 날(+Y)이 d, 날이 향하는 쪽(−Z)이 edge. slide = 쥔 자리(무기 y)"""
    R = frame(world(P, d) if space == "char" else d, world(P, edge) if space == "char" else edge)
    Q = dict(P)
    Q[slot] = (V(0, -slide, 0), R)
    return Q


def wp(P, y=0.0, slot="W", x=0.0, z=0.0):
    """무기 위의 점(몸통 공간)"""
    h = hand(P, "R" if slot == "W" else "L")
    s, R = P[slot]
    return h + R @ (V(x, y, z) + s)


def wpw(P, y=0.0, slot="W", x=0.0, z=0.0):
    return P["Root"][0] + P["Root"][1] @ wp(P, y, slot, x, z)


def grab(P, y, elbow=(0, 0, 0), side="L", slot="W", front=None):
    """다른 손이 자루의 y 자리를 쥔다"""
    return copy(arm(P, side, wp(P, y, slot), elbow, front), _grab=(side, slot, y, tuple(elbow), front))


def free(P):
    Q = dict(P)
    Q.pop("_grab", None)
    return Q


def nudge(P, y=0, z=0, x=0, lean=0, yaw=0, roll=0, look=None, arms=0):
    """조금만 바꾼 자세(버팀 안에서 살아 있게). arms = 두 팔을 앞으로 드는 각"""
    o = euler(P["Root"][1])
    p = P["Root"][0]
    Q = body(P, p[0] + x, p[1] + y, p[2] + z, -o[0] + (lean * .5 if lean < 0 else lean), o[1] + yaw, o[2] + roll, style=False)
    if look:
        a = Q["Head"][1]
        Q["Head"] = (V(0, 0, 0), a @ rot(*look))
    if arms:
        for k in ("RArm", "LArm"):
            e, R = Q[k]
            T = rot(arms, 0, 0)
            Q[k] = (SHOULDER[k] + T @ (e - SHOULDER[k]), T @ R)
    return Q


def mix(A, B, u):
    """두 자세 사이(u 0~1)"""
    out = {k: v for k, v in (A if u < .5 else B).items() if k.startswith("_")}
    for k in CH:
        if k in A and k in B:
            qa, qb = quat(A[k][1]), quat(B[k][1])
            if qa @ qb < 0:
                qb = -qb
            out[k] = (A[k][0] * (1 - u) + B[k][0] * u, mat(qa * (1 - u) + qb * u))
    return out


def gaps(P):
    """팔꿈치 ↔ 어깨, 무릎 ↔ 엉덩이 틈"""
    g = {k: np.linalg.norm(P[k][0] - SHOULDER[k]) for k in ("RArm", "LArm")}
    p, R = P["Root"]
    g.update({k: np.linalg.norm(P[k][0] - (p + R @ HIP[k])) for k in ("RLeg", "LLeg")})
    return g


# ================================================================ 최종 채널 ↔ 자세
def from_raw(raw):
    """stance.json 한 줄(사용자 기본자세) → 자세"""
    g = lambda k: (V(*raw[k][:3]), np.array(raw[k][3:]).reshape(3, 3)) if k in raw else (V(0, 0, 0), np.eye(3))  # noqa: E731
    P = {"Root": g("Root"), "Head": (V(0, 0, 0), g("Head")[1])}
    p, R = P["Root"]
    for k in C0:
        t, r = g(k)
        top = C0[k] + t - r @ C1[k] + r @ V(0, 1, 0)
        P[k] = (top, r) if "Arm" in k else (p + R @ top, R @ r)
    for s, k in (("W", "RArm"), ("O", "LArm")):
        t, r = g(s)
        r2 = P[k][1] @ GRIP @ r
        P[s] = (r2.T @ (P[k][1] @ GRIP @ t), r2)
    return P


def to_channels(P):
    """자세 → 게임 채널 {이름: 값들}"""
    p, R = P["Root"]
    out = {"RootQ": (*p, *quat(R)), "HeadQ": tuple(quat(P["Head"][1]))}
    for k in C0:
        e, r = P[k]
        if "Leg" in k:
            e, r = R.T @ (e - p), R.T @ r
        j = e - r @ V(0, 1, 0) + r @ C1[k]
        out[k + "Q"] = (*(j - C0[k]), *quat(r))
    for s, k in (("W", "RArm"), ("O", "LArm")):
        if s in P:
            G = (P[k][1] @ GRIP).T
            out[s + "Q"] = (*(G @ (P[s][1] @ P[s][0])), *quat(G @ P[s][1]))
    return out


# ================================================================ 잇기
LAG = {"Root": 0, "RLeg": 0, "LLeg": 0, "RArm": .012, "LArm": .02, "Head": .03, "W": .03, "O": .03}


class Motion:
    """keys = [(초, 자세, 박 표시[, 선택])] 선택: "thru" = 멈추지 않고 지나감 · "snap" = 빠르게 들어와 뚝 멎음"""

    def __init__(self, name, keys, events=(), note="", loop=False, extra="", lag=1.0, smooth=False):
        self.name, self.note, self.loop, self.extra, self.lag = name, note, loop, extra, lag
        self.keys = [(k[0], k[1], k[2], k[3] if len(k) > 3 else "") for k in keys]
        if name not in ("Idle", "Held"):
            memo = {}
            self.keys = [(t, memo.setdefault(id(P), P if any(P is q for q in STANCE.values()) else column(P)), a, b) for t, P, a, b in self.keys]
            self.keys = plant(self.keys)
        self.events = sorted(events, key=lambda e: e[0])
        self.dash = [(e[0], e[2]["d"], e[2]["to"] == "Target") for e in self.events if e[1] == "Dash"] if name not in ("Idle", "Held") else []
        self.dur = self.keys[-1][0]
        self.slots = [k for k in CH if k in self.keys[0][1]]
        self.track = {}
        T = np.array([k[0] for k in self.keys])
        for c in self.slots:
            X = np.array([np.r_[k[1][c][0], quat(k[1][c][1])] for k in self.keys])
            for i in range(1, len(X)):
                if X[i, 3:] @ X[i - 1, 3:] < 0:
                    X[i, 3:] *= -1
            M = np.zeros_like(X)
            n = len(T)
            for i in range(n):
                if self.keys[i][3] == "thru" or (loop and smooth):
                    a, b = (i - 1, i + 1) if 0 < i < n - 1 else (n - 2, 1)
                    da = T[i] - T[a] if i else T[-1] - T[n - 2]
                    db = T[b] - T[i] if i < n - 1 else T[1] - T[0]
                    xa, xb = X[a], X[b].copy()
                    va, vb = (X[i] - xa) / da, (xb - X[i]) / db
                    M[i] = (va * db + vb * da) / (da + db)
                    lim = 2.2 * np.minimum(abs(va), abs(vb))                                  # 넘치지 않게(단조)
                    M[i] = np.where(va * vb > 0, np.clip(M[i], -lim, lim), 0)
            self.track[c] = (T, X, M)

    def at(self, t):
        P = {}
        for c in self.slots:
            T, X, M = self.track[c]
            lag = LAG[c] * self.lag
            u = t - lag * min(1, max(0, (self.dur - t) / .15)) if not self.loop else (t - lag) % self.dur
            u = min(max(u, 0), self.dur)
            i = min(max(int(np.searchsorted(T, u, "right")) - 1, 0), len(T) - 2)
            h = T[i + 1] - T[i]
            s = (u - T[i]) / h
            if self.keys[i + 1][3] == "snap" and not M[i].any():                              # 들어오는 곡선 quadIn(가속해서 부딪힘)
                x = X[i] + (X[i + 1] - X[i]) * s ** 2.2
            else:
                x = (2 * s ** 3 - 3 * s * s + 1) * X[i] + (s ** 3 - 2 * s * s + s) * h * M[i] + (3 * s * s - 2 * s ** 3) * X[i + 1] + (s ** 3 - s * s) * h * M[i + 1]
            P[c] = (x[:3], mat(x[3:]))
        # 두 손 무기: 두 키가 다 쥐고 있으면 사이에도 쥔다
        i = min(max(int(np.searchsorted(self.track["Root"][0], t, "right")) - 1, 0), len(self.keys) - 2)
        a, b = self.keys[i][1].get("_grab"), self.keys[i + 1][1].get("_grab")
        if a and b and a[:2] == b[:2]:
            s = (t - self.keys[i][0]) / (self.keys[i + 1][0] - self.keys[i][0])
            s = s * s * (3 - 2 * s)
            el = tuple(np.array(a[3]) * (1 - s) + np.array(b[3]) * s)
            P = arm(P, a[0], wp(P, a[2] * (1 - s) + b[2] * s, a[1]), el, a[4])
        if self.name not in ("Idle", "Held"):
            self.tread(P, t)
        if self.name != "Held":                                                                  # 발이 땅 밑으로 들어가지 않게
            for k in ("RLeg", "LLeg"):
                e, R = P[k]
                low = min((e + R @ V(x, -2, c))[1] for x in (-.5, .5) for c in (-.5, .5))
                if low < -3:
                    P[k] = (e + V(0, -3 - low, 0), R)
        return P

    def tread(self, P, t):
        """발: 축 다리(와 두 키에서 자리가 같은 발)는 땅에 못박고, 자리를 옮기는 발은 들어서 내딛는다. 칸을 옮기는 동안(Dash)은 두 발이 뜬 채 뒤로 끌린다"""
        T = self.track["Root"][0]
        i = min(max(int(np.searchsorted(T, t, "right")) - 1, 0), len(T) - 2)
        a, b = self.keys[i][1].get("_sole"), self.keys[i + 1][1].get("_sole")
        s = min(1, max(0, (t - T[i]) / (T[i + 1] - T[i])))
        fly = max([math.sin(math.pi * min(1, max(0, (t - t0) / d))) ** .7 * (1 if go else -.35) for t0, d, go in self.dash if t0 < t < t0 + d] or [0], key=abs)
        for k in ("RLeg", "LLeg"):
            e, R = P[k]
            f, up = e - 2 * R[:, 1], 0
            if a and b and k in a and k in b:
                far = math.hypot(*(b[k] - a[k]))
                if far < .02:
                    f[[0, 2]] = a[k]
                elif far > .3:                                                                # 내딛는 발
                    up = min(.42, .12 + .16 * far) * math.sin(math.pi * s) ** .8
            if up or (a and b and k in a and k in b):
                f = f + V(0, up, 0)
                P[k] = leg(e, f, R)
            if fly:
                e, R = P[k]
                R2 = rot(26 * fly * (1.15 if k == "RLeg" else .85), 0, 0).T @ R if fly > 0 else R
                P[k] = (e + V(0, .32 * abs(fly), 0), R2)

    def bake(self, fps=60):
        n = round(self.dur * fps)
        ts = sorted({round(i / fps, 4) for i in range(n + 1) if i / fps < self.dur} | {round(k[0], 4) for k in self.keys})
        rows, prev = [], None
        for t in ts:
            c = to_channels(self.at(t))
            if prev:
                for k, v in c.items():
                    if np.dot(v[-4:], prev[k][-4:]) < 0:
                        c[k] = (*v[:-4], *(-x for x in v[-4:]))
            rows.append((t, c))
            prev = c
        return reduce(rows)


def reduce(rows, ang=.7, pos=.01):
    """직선으로 이어도 어긋나지 않는 키를 뺀다(게임 보간과 같은 성분별 직선)"""
    names = list(rows[0][1])
    A = np.array([np.concatenate([r[1][k] for k in names]) for r in rows])
    T = np.array([r[0] for r in rows])
    sl, o = [], 0
    for k in names:
        n = len(rows[0][1][k])
        sl.append((o, o + n - 4, o + n))
        o += n
    tol = math.cos(ang * D / 2)

    def ok(a, b):
        w = ((T[a + 1:b] - T[a]) / (T[b] - T[a]))[:, None]
        L = A[a] * (1 - w) + A[b] * w
        X = A[a + 1:b]
        for p0, q0, q1 in sl:
            if q0 > p0 and abs(L[:, p0:q0] - X[:, p0:q0]).max() > pos:
                return False
            q = L[:, q0:q1] / np.linalg.norm(L[:, q0:q1], axis=1)[:, None]
            if abs((q * X[:, q0:q1]).sum(1)).min() < tol:
                return False
        return True
    out, a = [0], 0
    while a < len(rows) - 1:
        b = a + 1
        while b + 1 < len(rows) and ok(a, b + 1):
            b += 1
        out.append(b)
        a = b
    return [rows[i] for i in out]


# ================================================================ Luau
def num(x):
    s = ("%.4f" % x).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def lit(v):
    return "true" if v is True else "false" if v is False else '"%s"' % v if isinstance(v, str) else "{ %s }" % ", ".join(num(x) for x in v) if isinstance(v, (tuple, list)) else num(v)


def lua(m, tab="\t"):
    out = ["%s-- %s" % (tab, x) for x in m.note.split("\n") if x]
    out.append("%s%s = {" % (tab, m.name.split(".")[-1]))
    t1 = tab + "\t"
    out.append(t1 + "Duration = %s," % num(m.dur))
    if m.loop:
        out.append(t1 + "Loop = true,")
    out += [t1 + x + "," for x in m.extra.split(";") if x]
    marks = {round(k[0], 4): k[2] for k in m.keys}
    out.append(t1 + "Keys = {")
    for t, c in m.bake():
        e = "" if t == 0 else ' e = "linear",'
        out.append(t1 + "\t{ t = %s,%s Torso = { 0, 0, 0 }, %s }," % (num(t), e, ", ".join("%s = { %s }" % (k, ", ".join(num(x) for x in v)) for k, v in c.items())) + (" -- " + marks[t] if t in marks else ""))
    out.append(t1 + "},")
    if m.events:
        out.append(t1 + "Events = {")
        out += [t1 + "\t{ t = %s, k = \"%s\"%s }," % (num(e[0]), e[1], "".join(", %s = %s" % (a, lit(v)) for a, v in e[2].items())) for e in m.events]
        out.append(t1 + "},")
    out.append(tab + "},")
    return "\n".join(out)


def write(cls, head, motions, tail=""):
    """motions: 이름이 "Skills.X" 면 스킬. head = 파일 머리 주석"""
    top = [lua(m) for m in motions if not m.name.startswith("Skills.")]
    sk = [lua(m, "\t\t") for m in motions if m.name.startswith("Skills.")]
    s = "--!strict\n--[[\n%s\n]]\nreturn {\n\t-- 대기는 숨 하나로 돈다(버릇 없음 — 사용자 모션과 같다)\n\tFidgets = {},\n%s\n\tSkills = {\n%s\n\t},\n%s}\n" % (head.strip("\n"), "\n".join(top), "\n".join(sk), tail)
    path = os.path.join(ROOT, "src", "shared", "Combat", "Motions", cls + ".luau")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print("썼다", cls, "모션 %d · %d KB" % (len(motions), len(s) // 1024))


STANCE = {k: from_raw(v) for k, v in json.load(open(os.path.join(HERE, "stance.json"), encoding="utf-8")).items()}


# ================================================================ 여러 직업이 같이 쓰는 동작 틀(자세는 직업마다 손으로 준다)
def place(P, side, pt, at, d, edge, elbow=(0, 0, 0), front=None):
    """무기 위의 점 pt(무기 공간)가 캐릭터 공간 at 에 오게 쥔다(날 = d, 날이 향하는 쪽 = edge)"""
    slot = "W" if side == "R" else "O"
    R = frame(d, edge)
    P = arm(P, side, np.array(at, float) - R @ np.array(pt, float), elbow, front, "char")
    return copy(P, **{slot: (V(0, 0, 0), P["Root"][1].T @ R)})


def carry(P, Q, arms=True):
    """몸·다리는 P, 팔·무기는 Q 의 것(몸통 공간 그대로)"""
    return copy(P, **{k: Q[k] for k in ("RArm", "LArm", "W", "O") if k in Q})


def dangle(P, r, l, out=2):
    """들린 다리: 엉덩이에 매달려 r·l 도만큼(앞 +) 흔들린다"""
    p, R = P["Root"]
    Q = dict(P)
    for k, a, s in (("RLeg", r, 1), ("LLeg", l, -1)):
        T = R @ rot(a, 0, out * s)
        Q[k] = (p + R @ (HIP[k] + V(0, -.08, 0)), T)
    return Q


def slide(P, z, x=0):
    """온몸(발까지)을 옮긴다"""
    Q = dict(P)
    for k in ("Root", "RLeg", "LLeg"):
        Q[k] = (P[k][0] + V(x, 0, z), P[k][1])
    return Q


JOINT = {"RArm": V(1.0, .7, 0), "LArm": V(-1.0, .7, 0), "RLeg": V(.5, -.95, 0), "LLeg": V(-.5, -.95, 0)}


def joints(P):
    """어깨·엉덩이 자리에서 팔다리 덩이까지의 거리 — 이게 크면 어느 쪽에서 봐도 팔다리가 떨어져 보인다"""
    p, R = P["Root"]
    out = {}
    for k, j in JOINT.items():
        e, r = P[k]
        q = r.T @ ((p + R @ j if "Leg" in k else j) - e)                                      # 덩이 공간: 위 가운데가 원점, 아래로 2
        out[k] = float(np.linalg.norm(np.maximum(abs(q + V(0, 1, 0)) - (.5, 1, .5), 0)))
    return out


def column(P):
    """다리 규칙(2026-12-26 — 사용자 스킬 모션 400장을 재서):
    · 두 다리는 골반에 붙어 있다. 서 있으면 두 다리가 겹쳐 한 기둥이고, 발 자리를 지키려고 골반에서 떼지 않는다(떼면 R6 에서 두 기둥이 따로 선다)
    · 앞다리는 곧게, 뒷다리는 몸통이 숙은 만큼 뒤로 끌려 몸통과 한 줄이 된다(숙임 16 → 30도, 30 → 55도). 발이 무릎보다 앞으로 나가거나 옆으로 벌어지지 않는다
    · 무릎 꿇은 자세(정강이가 50도 넘게 누웠거나 몸이 1 넘게 가라앉음)는 적힌 자리를 지키되 벌어짐만 막는다. 뜬 발은 뜬 높이를 지킨다"""
    P = dict(P)
    p, R = P["Root"]
    back = 1 if abs((euler(R)[1] + 180) % 360 - 180) < 100 else -1                          # 등을 돌린 자세는 등 쪽이 뒤
    lean = math.degrees(math.asin(max(-1, min(1, -R[2, 1] * back))))                         # 적 쪽으로 숙인 각
    foot_ = {k: P[k][0] - 2 * P[k][1][:, 1] for k in ("RLeg", "LLeg")}
    rear = max(foot_, key=lambda k: foot_[k][2] * back)
    kneel = p[1] < -1 or any(-P[k][1][2, 1] * back > .77 for k in foot_)
    hips = {k: p + R @ HIP[k] for k in foot_}
    mid = (hips["RLeg"] + hips["LLeg"]) / 2
    for k in foot_:
        e, r = P[k]
        low = min((e + r @ V(x, -2, c))[1] for x in (-.5, .5) for c in (-.5, .5))
        f, d = foot_[k], -r[:, 1]
        z, x = max(d[2] * back, .02), min(max(d[0], -.07), .07)
        if not kneel:
            want = min(8 + 1.55 * max(lean, 0), 62) if k == rear else min(math.degrees(math.asin(min(1, z))), 6 if lean < 25 else 14)
            top = hips[k] + V(0, .1, 0)
            room = min(1, max(.3, (top[1] + 3 - max(low + 3, 0) - .25) / 2))                 # 엉덩이가 높으면 많이 못 눕는다
            z = math.sin(min(want, math.degrees(math.acos(room)) + 12) * D)
        d2 = unit((x, -math.sqrt(max(1e-4, 1 - z * z - x * x)), z * back))
        r2 = frame(-d2, -r[:, 2])
        if kneel:
            e = f - 2 * d2
            for _ in range(20):
                P[k] = (e, r2)
                if joints(P)[k] <= .3:
                    break
                q = r2.T @ (p + R @ JOINT[k] - e) + V(0, 1, 0)
                v = r2 @ (np.sign(q) * np.maximum(abs(q) - (.5, 1, .5), 0))
                e = e + V(v[0], 0, v[2]) * .5
        else:
            h = hips[k]
            e = V(h[0], h[1], mid[2] + (h[2] - mid[2]) * min(1, .3 / max(abs(h[2] - mid[2]), 1e-6)))  # 몸을 틀어도 두 무릎은 앞뒤 0.6 안
        now = min((e + r2 @ V(x, -2, c))[1] for x in (-.5, .5) for c in (-.5, .5))
        P[k] = (e + V(0, max(low - now, -.28) if not kneel else low - now, 0), r2)
    return P


def leg(top, sole, R):
    """무릎이 top 쪽, 발바닥 가운데가 sole 인 다리(비틀림은 R 그대로)"""
    u = unit(top - sole)
    y = R[:, 1]
    v, c = np.cross(y, u), float(y @ u)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return sole + 2 * u, (np.eye(3) + K + K @ K / (1 + max(c, -.99))) @ R


def plant(keys, gain=1.35):
    """축 다리(2026-12-26 사용자 "주축으로 삼는 다리를 하나 두고, 그 다리를 기준으로 움직이도록 … 앞뒤로 움직이는거"). 사용자 스킬을 재면 축 발은 0.04 도 안 미끄러지고 반대 발만 뒤 +3 ↔ 앞 −2 로 오간다.
    축 = 첫 자세의 앞다리(같으면 왼다리). 그 발은 처음 자리에 못박히고 몸은 그 발 위에서 앞뒤로 넘어간다: 모을 때 뒤로 실리고, 칠 때 축 다리가 뒤로 누우며 반대 발이 앞으로 나가 받친다.
    키에 _sole = {다리: 발바닥 가운데 (x, z)} 를 남겨 tread() 가 사이도 못박는다. 공중(두 발 다 뜸)이면 풀고 내려앉은 자리를 새 축으로 삼는다"""
    sole = lambda P, k: P[k][0] - 2 * P[k][1][:, 1]  # noqa: E731
    low = lambda P, k: min((P[k][0] + P[k][1] @ V(x, -2, c))[1] for x in (-.5, .5) for c in (-.5, .5)) + 3  # noqa: E731
    A = keys[0][1]
    ax = "RLeg" if sole(A, "RLeg")[2] < sole(A, "LLeg")[2] - .15 else "LLeg"
    ot = "LLeg" if ax == "RLeg" else "RLeg"
    pin, held, out, z0 = sole(A, ax), None, [], A["Root"][0][2]
    memo, fore = {}, False                                                                    # fore = 반대 발이 앞으로 나가 있다(버티는 동안 도로 오가지 않게 붙든다)
    for t, P, mark, how in keys:
        if min(low(P, ax), low(P, ot)) > .35:                                                 # 공중
            pin = held = None
            out.append((t, P, mark, how))
            continue
        if any(P is q for q in STANCE.values()):                                              # 사용자 기본자세는 그대로 두고 발 자리만 적는다
            if pin is None or np.hypot(*(sole(P, ax) - pin)[[0, 2]]) > .02:
                pin = sole(P, ax)
            held, fore = sole(P, ot), False
            out.append((t, copy(P, _sole={ax: pin[[0, 2]], ot: held[[0, 2]]}), mark, how))
            continue
        key = (id(P), None if pin is None else tuple(pin), None if held is None else tuple(held), fore, "[강]" in mark)
        if key in memo:
            Q, pin, held, fore = memo[key]
            out.append((t, Q, mark, how))
            continue
        Q = dict(P)
        p, R = Q["Root"][0].copy(), Q["Root"][1]
        if pin is None:                                                                       # 내려앉은 자리가 새 축
            pin = sole(P, ax)
        else:
            back = 1 if abs((euler(R)[1] + 180) % 360 - 180) < 100 else -1
            lean = math.degrees(math.asin(max(-1, min(1, -R[2, 1] * back))))
            kneel = p[1] < -1 and not fore                                                     # 이미 내딛은 채 가라앉는 것은 무릎 꿇기가 아니다
            hip = lambda k: p + R @ HIP[k]  # noqa: E731
            if kneel:                                                                         # 무릎 꿇음: 자세를 통째로 옮겨 축 발을 제자리에
                d = (pin - sole(P, ax)) * V(1, 0, 1)
                p += d
                Q[ax] = (P[ax][0] + d, P[ax][1])
                Q[ot] = (P[ot][0] + d, P[ot][1])
            else:
                p[2] = z0 + (p[2] - z0) * gain
                h = hip(ax)
                p[0] += (pin[0] - h[0]) * .85                                                 # 좌우로는 축 발 위에 선다 → 다리는 앞뒤로만 눕는다
                p[2] += min(max(h[2] - pin[2], -1.4), -.07) - (h[2] - pin[2])
                tilt = math.degrees(math.asin(min(1, max(-1, (pin[2] - hip(ax)[2]) / 2))))   # 축 다리가 뒤로 누운 각
                fore = tilt > (4 if fore else 13 if "[강]" in mark else 24)
                want = 5 if fore else min(10 + 1.5 * max(lean, 0), 58)                   # 몸이 축 앞으로 나갔으면 반대 발이 앞에서 받치고, 아니면 몸통과 한 줄로 뒤에 끌린다
                for a in (tilt, want):                                                        # 누운 다리가 땅에 닿을 만큼 몸을 낮춘다
                    top = 2 * math.cos(a * D) + .5 * abs(math.sin(a * D)) - 3
                    over = min(hip(ax)[1], hip(ot)[1]) - top - .12
                    if over > 0:
                        p[1] -= min(over, .55)
                Q[ax] = leg(hip(ax), V(pin[0], -3 + .5 * abs(math.sin(tilt * D)), pin[2]), P[ax][1])
                h = hip(ot)
                room = min(1, max(.4, (h[1] + 2.85) / 2))
                want = min(want, math.degrees(math.acos(room)) + 14)
                f = V(h[0] * .8 + (.5 if ot == "RLeg" else -.5) * .2, -3 + .5 * math.sin(want * D), h[2] + 2 * math.sin(want * D))
                if held is not None and np.hypot(*(f - held)[[0, 2]]) < .5:                   # 조금 옮길 바엔 디딘 채로 둔다
                    f[0], f[2] = held[0], held[2]
                if low(P, ot) > .35:                                                          # 일부러 든 발
                    f[1] += low(P, ot)
                Q[ot] = leg(h, f, P[ot][1])
            Q["Root"] = (p, R)
        held = sole(Q, ot)
        Q["_sole"] = {ax: pin[[0, 2]], ot: held[[0, 2]]}
        memo[key] = (Q, pin, held, fore)
        out.append((t, Q, mark, how))
    return out


def breath(B, up=.06, lean=-1.4, arms=4, **more):
    """대기 = 숨 하나(사용자 대기: 4.25초, 들숨 반 · 날숨 반, 고개는 가만히)"""
    return [(0, B, ""), (2.1, copy(nudge(B, y=up, lean=lean, arms=arms), **more), "[중] 들숨"), (4.25, B, "[약] 날숨")]


def sway(P, deg=6, dur=4.0):
    """들림 = 자세 하나가 뒷덜미를 축으로 통째로 흔들리는 시계추(사용자 들림: 팔다리·고개는 몸에 붙어 가만히)"""
    def tip(a):
        Q, T, c = dict(P), rot(0, 0, a), V(0, 1.6, 0)
        for k in ("Root", "RLeg", "LLeg"):
            Q[k] = (c + T @ (P[k][0] - c), T @ P[k][1])
        return Q
    L, Rr = tip(deg), tip(-deg)
    return [(0, L, ""), (dur / 2, Rr, "[중] 오른쪽"), (dur, L, "[약] 왼쪽")]


_PT = np.array([[x, y, z] for x in (-.5, 0, .5) for y in np.linspace(0, -2, 7) for z in (-.5, 0, .5)])


def space(P):
    """팔·다리 덩이와 몸통 덩이 사이에 눈에 보이는 빈틈(가장 가까운 두 점 사이). 겹치면 0"""
    p, R = P["Root"]
    out = {}
    for k in ("RArm", "LArm", "RLeg", "LLeg"):
        e, r = P[k]
        q = e + _PT @ r.T
        if "Leg" in k:
            q = (q - p) @ R
        out[k] = float(np.linalg.norm(np.maximum(abs(q) - (1, 1, .5), 0), axis=1).min())
    return out


def check(motions, limit=.5):
    """발이 땅 밑으로 · 팔다리가 몸에서 떨어져 보임 — 문제만 알린다"""
    bad = 0
    base = space(motions[0].at(0))
    for m in motions:
        low, worst = 9, {}
        for i in range(int(m.dur * 30) + 1):
            P = m.at(i / 30)
            for k in ("RLeg", "LLeg"):
                e, R = P[k]
                low = min(low, min((e + R @ V(a, -2, c))[1] for a in (-.5, .5) for c in (-.5, .5)))
            for k, g in space(P).items():
                if "Leg" in k and g > max(limit, base[k] + .15) and g > worst.get(k, (0, 0))[0]:
                    worst[k] = (round(g, 2), round(i / 30, 2))
        if low < -3.06 and m.name != "Held" or worst:
            bad += 1
            print("  ! %-22s 발 %.2f · 떨어짐 %s" % (m.name, low, " ".join("%s %.2f(%.2f초)" % (k, *v) for k, v in worst.items())))
    print("검사: 문제", bad)
