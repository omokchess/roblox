# -*- coding: utf-8 -*-
"""
ability/glassware.py — 연금술사 카드의 유리 기구(플로리스트 화병·덮개도 쓴다). (2026-12-23)
유리 = 카메라 쪽 앞벽을 걷어 낸 뒷벽만 남겨 속이 들여다보이게 하고(윤곽만, 빗금 없음), 찍은 뒤 번들거림 획을 얹는다.
look() 으로 카메라를 정한 뒤에 부른다(앞벽을 고를 때 el·az 를 쓴다).

  glass(name, prof, m, R, at)       병 하나(prof = (반지름, 높이) 손 좌표)       clear()  유리 재질
  liquid(name, prof, lv, m, ...)    병 속의 액: 장면 높이 lv 까지. 기울어진 병에서도 윗면은 수평
  lip(name, r, z, m, R, at)         아가리의 도톰한 테                             plug(...) 코르크 마개
  glint(O, prof, R, at, spec)       번들거림 획. spec = [(반지름 몫 -1~1, z0, z1, 굵기)]
  flask_main(R, at, k)              게임 플라스크 1:1(무기)
"""
import numpy as np
from gear import px, stroke, whole
from lib import OPT, grid, grid_faces, lathe, mat, mesh, spline, tube, unit
from props import A

I3 = np.eye(3)


def view():
    e, a = np.radians(OPT["el"]), np.radians(OPT["az"])
    return A(np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))


def clear(name="Clear", line=1.0):
    return mat(name, 1.0, 0.9, hatch=False, crease=False, line=line)


def dense(prof, n=260, soft=26):
    p = np.asarray(prof, np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    u = np.linspace(0, s[-1], n)
    q = np.stack([np.interp(u, s, p[:, k]) for k in (0, 1)], -1)
    for _ in range(soft):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return q


def glass(name, prof, m, R=I3, at=(0, 0, 0), n=200, soft=26):
    R, at = np.asarray(R, np.float64), np.asarray(at, np.float64)
    q = dense(prof, soft=soft)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.stack([q[:, :1] * np.cos(a), q[:, :1] * np.sin(a), np.repeat(q[:, 1:], n, 1)], -1) @ R.T + at
    F = grid_faces(len(q), n, True)
    t = P.reshape(-1, 3)[F]
    N = unit(np.cross(t[:, 2] - t[:, 0], t[:, 3] - t[:, 1]))
    if q[:, 1].argmax() < q[:, 1].argmin():      # 줄은 아래에서 위로 적는다
        N = -N
    return mesh(name, P, F[N @ view() < 0], m)


def lip(name, r, z, m, R=I3, at=(0, 0, 0), th=0.05):
    a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    return tube(name, np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1) @ np.asarray(R).T + np.asarray(at), th, m, closed=True, n=16)


def liquid(name, prof, lv, m, R=I3, at=(0, 0, 0), inset=0.05, top=None, n=200):
    """lv 는 장면 높이. 곧게 선 병이면 top 재질로 윗면을 따로 깐다"""
    R, at = np.asarray(R, np.float64), np.asarray(at, np.float64)
    q = dense(prof)
    q[:, 0] = np.maximum(q[:, 0] - inset, 0.002)
    q[:, 1] = np.maximum(q[:, 1], q[:, 1].min() + inset)
    if top is not None:
        k = q[q[:, 1] < lv - at[2]]
        r = np.interp(lv - at[2], q[:, 1], q[:, 0])
        lathe(name, np.vstack([k, [(r, lv - at[2])]]), m, n=n, at=at)
        return lathe(name + "Top", [(r, lv - at[2]), (0.001, lv - at[2])], top, n=n, at=at)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.stack([q[:, :1] * np.cos(a), q[:, :1] * np.sin(a), np.repeat(q[:, 1:], n, 1)], -1) @ R.T + at
    P[..., 2] = np.minimum(P[..., 2], lv)
    return grid(name, P, m, cu=True, hd="u")


def plug(name, r, z0, h, m, R=I3, at=(0, 0, 0)):
    return lathe(name, [(0.001, z0), (r * 0.92, z0), (r * 1.04, z0 + h * 0.9), (r * 0.95, z0 + h), (0.001, z0 + h)], m, n=60, at=at, R=R)


def glint(O, prof, spec, R=I3, at=(0, 0, 0)):
    R, at = np.asarray(R, np.float64), np.asarray(at, np.float64)
    q = dense(prof)
    ax = R[:, 2]
    v = unit(view() - ax * (view() @ ax))
    s = np.cross(v, ax)                          # 화면 왼쪽 → 오른쪽
    s = s if s @ A(np.cos(np.radians(OPT["az"])), np.sin(np.radians(OPT["az"])), 0) >= 0 else -s
    for m, z0, z1, w in spec:
        k = q[(q[:, 1] >= z0) & (q[:, 1] <= z1)]
        if len(k) > 3:
            stroke(O, px(at + k[:, 1:] * ax + k[:, :1] * (m * s + np.sqrt(max(0, 1 - m * m)) * v)), [1, w, w, 1])


def flask_main(R, at, k=1.0, name="Fk", potion=0.16):
    """연금술사의 게임 플라스크 그대로. z -0.07(바닥) → 1.57(마개)"""
    ax = np.asarray(R)[:, 2]
    m = lambda n, *a, **kw: mat(name + n, *a, **dict(dict(axis=ax, sep=0.8), **kw))
    M = dict(FlaskGlass=m("Glass", 0.95, 0.15, sep=1.1, crease=False), FlaskPotion=m("Potion", potion, 0.2, 0.1, sep=0.85, crease=False), FlaskCork=m("Cork", 0.52, 0.9),
             FlaskTwine=m("Twine", 0.36, 0.8, sep=0.7, line=0.7, red=True), FlaskBrass=m("Brass", 0.86, 0.3, 0.5, line=0.8), FlaskLabel=m("Label", 0.95, 0.9, line=0.7))
    return whole("Flask_Main", M, R, at=at, k=k, name=name, keep=lambda V, p: V[:, 2] > 0.80 if p == "FlaskGlass" else np.ones(len(V), bool))
