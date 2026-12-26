"""규칙 W3(2026-12-26 사용자: "칼 끝과 팔의 각도가 120도보다 커지면 안돼"): 팔꿈치-손-칼끝 각이 큰 자세를 가장 적게 바꿔 LIMIT 도 안으로 접는다.
먼저 팔꿈치만 옮기고(R6 팔 = 팔뚝이라 칼이 지나는 길은 그대로다), 그래도 억지스러우면 손과 칼을 조금 옮기고 칼을 조금 돌린다.
팔꿈치 자리는 모션_규칙 A1~A4 를 따른다. 버팀처럼 같은 자세의 변형은 바탕 자세의 답에서 시작해 이어진다(팔이 튀지 않게).
"""
import hashlib
import math
import os
import pickle

import numpy as np

import war_poses as W
from azure_poses import dist, mv, scale, sub, tr

A = W.A
LIMIT = 116
SKIP = ("ESTO",)  # 찌르기는 규칙 밖
TIGHT = dict(SWOP=20, SWO0=8, SWO1=0, SWR0=4, SWRL=2, UPSWL=0, UPSWM=0, UPSW=1, REVESL=8, REVESM=1, REVES=5, KAI1=0, KAI4A=1, KAI4=8, KAI4B=20, NHANG=20, NCOIL=1, N1M=1, N1E=1, N2M=0, N2E=0, N3M=0, N4M=2, N4E=20, N5M=0, N5E=0, N6M=8, N6E=1, N8M=0, N8E=1, N9M=0, N9E=8, N10M=1, N11M=4, N11E=0, N12M=0, N12E=0, N13M=0, N13E=0, N14M=1, N14E=8, N15M=2, N15E=1, N16M=1, N17M=0, N17E=4, N18E=20, N19M=4, NPAUSE=0, NXM=0, NDRAW=0, NSWINGR=0, NDRAWO=0, NSWINGO=8, N3E=20, KAIB=1, KAI5=1, KAI6=1)  # 자세마다 칼 길을 지키는 세기(1 = 손·칼도 옮긴다 · 크면 팔꿈치만 · 0 = 손대지 않고 재생 길(war_path.bend)에서만 접는다). war_bend_pick.py 가 칼이 몸을 안 스치는 값으로 골랐다
_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "war_bend.pkl")
_MEMO = pickle.load(open(_FILE, "rb")) if os.path.exists(_FILE) else {}
_BASE = {}


def _angle(P, s, slot):
    w = W.solve(P)[s + "Arm"]
    up, d = mv(w.R, (0, 1, 0)), mv(W.wcf(P, slot).R, (0, 1, 0))
    return math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(up, d))))))


def _rot(v):
    """돌림 벡터(줄마다) → 회전 행렬"""
    a = np.linalg.norm(v, axis=1)[:, None, None] + 1e-12
    x, y, z = v.T
    o = np.zeros(len(v))
    K = np.stack([o, -z, y, z, o, -x, -y, x, o], 1).reshape(-1, 3, 3) / a
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def _box(p, h):
    """점들이 상자에 든 깊이(밖이면 0)"""
    return np.maximum(0, (np.array(h) - abs(p)).min(-1))


def _solve(P, main, hands, start, tight=1):
    """hands = [(손, 칼에서 쥔 자리)] 첫째가 칼을 매단 손. 답 = (손 옮김 3 · 칼 돌림 3 · 손마다 팔꿈치 방향 3), 몸통 공간"""
    w = W.solve(P)
    T, H = w["Torso"], w["Head"]
    R, t = np.array(T.R), np.array(T.p)
    slot = P["_"][main][0]
    c = W.wcf(P, slot)
    B = R.T @ np.array(c.R)  # 칼(몸통 공간)
    s0 = W.SWORDS[P["_"]["sword"][slot]]
    L = s0["e"][-1][0]
    local = lambda q: R.T @ (np.array(q) - t)  # noqa: E731
    hand0 = [local(w[s + "Arm"].pt((0, -1, 0))) for s, _ in hands]
    u0 = [(local(w[s + "Arm"].pt((0, 1, 0))) - h) / 2 for (s, _), h in zip(hands, hand0)]
    sh = [np.array(A.SHOULDER[s + "Arm"]) for s, _ in hands]
    drag = P["_"].get("tip")
    HR, hp = R.T @ np.array(H.R), local(H.p)
    rows, ends = W.OUTLINE[P["_"]["sword"][slot]]
    blade = np.array([q for r in rows for q in r[::2]] + ends)  # 칼 윤곽(무기 공간)
    far = np.array([q[1] >= 0.9 for q in blade])
    free = [k for k in W.BOX if k[1:] != "Arm" or k[0] not in "".join(s for s, _ in hands)]
    parts = [(R.T @ np.array(w[k].R), local(w[k].p), W.BOX[k], k[1:] == "Arm") for k in free]
    other = "O" if slot == "W" else "W"
    oc = W.wcf(P, other)
    orow, oend = W.OUTLINE[P["_"]["sword"][other]]
    OB = np.array([local(oc.pt(q)) for q in orow[1] + oend[:1]])  # 다른 칼의 가운데 줄
    low0 = W.low(P, slot)
    zero = np.concatenate([np.zeros(6)] + u0)

    def cost(X):
        M = _rot(X[:, 3:6]) @ B
        d = M[:, :, 1]
        out = tight * (1.6 * np.linalg.norm(X[:, :3], axis=1) + 2.2 * np.linalg.norm(X[:, 3:6], axis=1))
        base = hand0[0] + X[:, :3]
        for i, (s, y) in enumerate(hands):
            h = base + d * (y - hands[0][1])
            u = X[:, 6 + 3 * i: 9 + 3 * i]
            u = u / (np.linalg.norm(u, axis=1)[:, None] + 1e-9)
            q = h + 2 * u - sh[i]
            n = np.linalg.norm(q, axis=1)
            ang = np.degrees(np.arccos(np.clip((u * d).sum(1), -1, 1)))
            out += 0.6 * np.maximum(0, ang - LIMIT) + 0.45 * np.degrees(np.arccos(np.clip(u @ u0[i], -1, 1))) / 60
            dy = -u[:, 1]
            lim = np.where(dy > 0.2, -0.5, np.where(dy > -0.5, -0.3, 0.2))
            bad = np.maximum(0, q[:, 1] - lim)
            out += 5 * np.where(dy > -0.5, np.minimum(bad, np.maximum(0, q[:, 2] + 0.8)), bad)
            out += 5 * np.maximum(0, n - 1.45) ** 2 + 2.5 * np.maximum(0, 0.5 - n) + 3 * np.maximum(0, (-q[:, 0] if s == "R" else q[:, 0]) - 0.7)
            ax = h[:, None] + 2 * u[:, None] * np.linspace(0, 1, 6)[None, :, None]  # 팔뚝의 가운데 줄
            air = np.linalg.norm(np.maximum(0, abs(ax) - (1, 1, 0.5)), axis=2).min(1) - 0.5
            out += 7 * np.maximum(0, air - 0.3)  # 팔이 몸에서 떨어져 떠 보이지 않게
            near = np.linalg.norm(ax[:, :, None] - OB[None, None], axis=3).min((1, 2))
            out += 5 * np.maximum(0, 0.65 - near)  # 등에 멘(다른) 칼이 팔을 뚫지 않게
            for f in (0, 0.3, 0.6, 1):
                p = h + 2 * u * f
                out += 4 * _box(p, (1.35, 1.2, 0.85)) + 4 * _box((p - hp) @ HR, (1.0, 1.0, 1.0))
        o = base - d * hands[0][1]
        pts = o[:, None] + np.einsum("nij,kj->nki", M, blade)
        for Rk, pk, hk, arm_ in parts:
            inb = _box((pts - pk) @ Rk, tuple(v + 0.1 for v in hk))
            out += 5 * (inb * far if arm_ else inb).max(1) + 0.6 * (inb * far if arm_ else inb).sum(1)
        q = np.einsum("nji,nkj->nki", M, OB - o[:, None])  # 다른 칼을 이 칼 공간에서
        out += 4 * np.maximum(0, np.minimum(0.3 - abs(q[..., 0]), np.minimum(0.75 - abs(q[..., 2]), np.minimum(q[..., 1] - s0["low"], L - q[..., 1])))).max(1)
        ty = (pts @ R[1]).min(1) + t[1]
        out += 8 * abs(ty - low0) if drag else 5 * np.maximum(0, min(-2.93, low0) - ty)
        return out

    rng = np.random.default_rng(7)
    n = len(zero)
    if start is None:  # 바탕 자세: 팔꿈치 방향을 넓게 뿌려 고른다
        X = np.tile(zero, (9000, 1))
        X[:, :3] += rng.normal(0, 0.35, (9000, 3)) * (np.arange(9000)[:, None] % 2)
        X[:, 3:6] += rng.normal(0, 0.18, (9000, 3)) * (np.arange(9000)[:, None] % 2)
        X[:, 6:] = rng.normal(0, 1, (9000, n - 6))
        X[:, 6:] /= np.linalg.norm(X[:, 6:].reshape(9000, -1, 3), axis=2).repeat(3, 1)
        m, sig = X[cost(X).argmin()], 0.3
    else:
        m, sig = zero + start, 0.12
    while sig > 0.002:
        X = m + rng.normal(0, sig, (500, n))
        X[0] = m
        X[:, 6:] /= np.linalg.norm(X[:, 6:].reshape(500, -1, 3), axis=2).repeat(3, 1)
        k = cost(X)
        best = X[k.argsort()[:12]].mean(0)
        m = best if cost(best[None])[0] < k[0] else X[k.argmin()]
        sig *= 0.8
    return m, m - zero, float(cost(m[None])[0])


def bend(name, P, report=None):
    """→ 고친 자세(고칠 것이 없으면 그대로)"""
    tight = TIGHT.get(name, 3 if name[0] == "N" else 1)
    if name.startswith(SKIP) or not tight:
        return P
    groups = {}
    for s in "RL":
        g = P["_"].get(s)
        if g and W.mount(P, g[0]) in (1, 2, 3):
            groups.setdefault(g[0], []).append((s, g[1]))
    for slot, hands in groups.items():
        if max(_angle(P, s, slot) for s, _ in hands) <= LIMIT + 1:
            continue
        at = W.mount(P, slot)
        if at == 3:
            continue  # 등에서 뽑는 중: 칼은 끈에 매여 있다
        hands.sort(key=lambda h: h[0] != {1: "R", 2: "L"}[at])
        main = hands[0][0]
        T = W.solve(P)["Torso"]
        key = hashlib.md5(repr((7, tight, LIMIT, name, slot, hands, [P[k] for k in sorted(P) if k != "_"], [round(float(x), 4) for x in _BASE.get((name, slot), [])])).encode()).hexdigest()
        if key not in _MEMO:
            _MEMO[key] = _solve(P, main, hands, _BASE.get((name, slot)), tight)
            tmp = "%s.%d" % (_FILE, os.getpid())  # 여러 개가 함께 돌아도 깨지지 않게
            pickle.dump(_MEMO, open(tmp, "wb"))
            try:
                os.replace(tmp, _FILE)
            except OSError:
                os.remove(tmp)
        x, delta, left = _MEMO[key]
        _BASE.setdefault((name, slot), delta)
        if report is not None:
            report.append("%-9s %s 손 %.2f 칼 %2.0f도 남은 값 %.1f" % (name, slot, np.linalg.norm(x[:3]), math.degrees(np.linalg.norm(x[3:6])), left))
        c = W.wcf(P, slot)
        R = np.array(T.R)
        M = R @ _rot(np.array([x[3:6]]))[0] @ R.T @ np.array(c.R)
        h0 = np.array(W.solve(P)[main + "Arm"].pt((0, -1, 0))) + R @ x[:3]
        P = dict(P, _=dict(P["_"]))
        for i, (s, y) in enumerate(hands):
            h = h0 + M[:, 1] * (y - hands[0][1])
            k = tuple((h + 2 * (R @ x[6 + 3 * i: 9 + 3 * i])).tolist())
            sh = A.shoulder_pt(P, s)
            A.arm(P, s, at=tuple(h.tolist()), g=dist(k, sh), elbow=mv(tr(T.R), sub(k, sh)), front=W.plain)
        rows = tuple(tuple(r) for r in M.tolist())
        W.place(P, slot, rows, sub(A.hand(P, main), scale(mv(rows, (0, 1, 0)), hands[0][1])), at)
    return P
