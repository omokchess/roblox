"""war_bend.TIGHT 고르기: 모션마다 자세 하나씩 세기를 바꿔 보며 칼이 몸·칼을 스침, 팔이 늘어남, 각 120도 넘김, 튐을 채점한다.
쓰는 법: python tools/combat/design/war_bend_pick.py Order.Carnage Riot.Kaibyaku …   → 고른 값을 찍는다(war_bend.TIGHT 에 옮겨 적는다)"""
import concurrent.futures as F
import contextlib
import io
import math
import sys

import war_bend as B

RAW, _bend = [], B.bend  # (접은 자세, 이름, 접기 전 자세)


def bend(name, P, report=None):
    q = _bend(name, P, report)
    RAW.append((q, name, P))
    return q


B.bend = bend
import war_gen as G  # noqa: E402

W, A = G.W, G.A
TRY = (0, 1, 2, 4, 8, 20)


class Got(Exception):
    pass


def grab(*a, **k):
    raise Got(a, k)


def args(motion):
    """모션이 Path 에 넘기는 것(키 다듬기 전에 멈춘다)"""
    real, G.Path = G.Path, grab
    G.ONLY[:] = [motion]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            G.main()
    except Got as e:
        return e.args
    finally:
        G.Path = real


def score(p, t0, t1):
    out, was, vel = 0.0, None, None
    t = max(t0, p.t[0])
    while t <= min(t1, p.t[-1] - 1e-4):
        Q = p(t)
        out += sum(v for v in W.stabs(Q).values() if v > 1) * 0.5 + W.clash(Q) * 0.7
        w = W.solve(Q)
        pts = []
        for s in "RL":
            L = w[s + "Arm"]
            h, e = L.pt((0, -1, 0)), L.pt((0, 1, 0))
            pts += [h, e]
            out += 3 * max(0, G.dist(e, A.shoulder_pt(Q, s)) - 2.1)
            g = Q["_"].get(s)
            if g and p.fold:
                d = G.W.mv(W.wcf(Q, g[0]).R, (0, 1, 0))
                c = sum((a - b) / 2 * x for a, b, x in zip(e, h, d))
                out += 0.15 * max(0, math.degrees(math.acos(max(-1, min(1, c)))) - 119)
        if was:
            v = [tuple(a - b for a, b in zip(x, y)) for x, y in zip(pts, was)]
            if vel:
                out += 2 * sum(max(0, G.dist(a, b) - 0.6) for a, b in zip(v, vel))
            vel = v
        was = pts
        t += 0.01
    return out


def pick(motion):
    a, k = args(motion)
    keys, src = list(a[0]), {id(q): (n, P) for q, n, P in RAW}
    make = lambda ks: G.Path(ks, *a[1:], **k)  # noqa: E731
    first, got = score(make(keys), 0, 9), {}
    for _ in range(2):
        seen = set()
        for i in range(len(keys)):
            n = src.get(id(keys[i][1]), (None,))[0]
            if not n or n in seen or n.startswith(B.SKIP):
                continue
            seen.add(n)
            mine = [j for j, x in enumerate(keys) if src.get(id(x[1]), (None,))[0] == n]
            t0, t1 = max(0, keys[mine[0]][0] - 0.12), keys[mine[-1]][0] + 0.12
            best = score(make(keys), t0, t1), got.get(n), keys
            if best[0] < 1:
                continue
            for v in TRY:
                B.TIGHT[n] = v
                for x in [x for x in B._BASE if x[0] == n]:
                    del B._BASE[x]
                spot = next((P for q, m, P in RAW if m == n), None)
                _bend(n, spot)  # 바탕 자세의 답이 먼저
                new = list(keys)
                for j in mine:
                    P = src[id(keys[j][1])][1]
                    q = _bend(n, P)
                    KEEP.append(q)
                    src[id(q)] = (n, P)
                    new[j] = (keys[j][0], q)
                x = score(make(new), t0, t1)
                if x < best[0] - 0.05:
                    best = x, v, new
            got[n], keys = best[1], best[2]
    return motion, first, score(make(keys), 0, 9), {n: v for n, v in got.items() if v is not None}


KEEP = []  # id 가 다시 쓰이지 않게 붙들어 둔다


if __name__ == "__main__":
    with F.ProcessPoolExecutor(9) as ex:
        for f in F.as_completed([ex.submit(pick, m) for m in sys.argv[1:]]):
            if f.exception():
                print(f.exception(), flush=True)
                continue
            m, a, b, got = f.result()
            print("%s 벌점 %.1f → %.1f  %s" % (m, a, b, got), flush=True)
