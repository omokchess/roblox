# -*- coding: utf-8 -*-
"""study.py <사용자 dump.json> <내 dump.json> — 몸·다리 쓰는 버릇을 나란히 잰다(dump.luau 로 뽑은 것). 2026-12-26"""
import json,sys,numpy as np
sys.path.insert(0,".")
import stage as S
D=180/np.pi
def pose(r):
    raw={}
    for k,v in r.items():
        if k=="Torso" or v is None: continue
        v=[0,0,0]+v if len(v)==4 else v
        raw[k]=[*v[:3],*S.mat(np.array(v[3:])).reshape(-1)]
    return S.from_raw(raw)
def feat(P):
    p,R=P["Root"]; o=S.euler(R)
    f={"lean":-o[0],"yaw":o[1],"roll":o[2],"y":p[1]}
    for k in("RLeg","LLeg"):
        e,r=P[k]; q=R.T@(e-p)-S.HIP[k]; d=-r[:,1]
        f[k+"x"],f[k+"y"],f[k+"z"]=q
        f[k+"t"]=np.arcsin(np.clip(d[2],-1,1))*D; f[k+"o"]=np.arcsin(np.clip(d[0],-1,1))*D
        dl=R.T@d; f[k+"bt"]=np.arctan2(dl[2],-dl[1])*D; f[k+"bo"]=np.arctan2(dl[0],-dl[1])*D
        f[k+"foot"]=(e+2*d)[2]
    f["tops"]=abs((P["RLeg"][0]-P["LLeg"][0])[2]); f["feet"]=abs(f["RLegfoot"]-f["LLegfoot"])
    return f
if __name__=="__main__":
  for file,pre in ((sys.argv[1],"Authored/"),(sys.argv[2],"")):
    d=json.load(open(file)); F=[]
    for c in d:
        if pre and not c.startswith(pre): continue
        for m,rows in d[c].items():
            if m.startswith("Skills.") and "Guard" not in m and "Meditate" not in m:
                F+= [feat(pose(r)) for r in rows[::3]]
    print(file[-12:],len(F))
    A={k:np.array([f[k] for f in F]) for k in F[0]}
    pr=lambda n,v:print("  %-34s"%n," ".join("%6.2f"%x for x in np.percentile(v,[5,25,50,75,95])))
    mir=lambda k:np.r_[A["RLeg"+k],A["LLeg"+k]]
    pr("몸 돌기",A["yaw"]); pr("몸 숙임",A["lean"]); pr("몸 높이",A["y"]); pr("몸 옆기울기",A["roll"])
    for k,n in (("x","무릎-골반 옆(몸통 공간)"),("y","무릎-골반 위아래"),("z","무릎-골반 앞뒤"),("t","정강이 뒤로(월드)"),("o","정강이 옆(월드)"),("bt","정강이 뒤로(몸통 기준)"),("bo","정강이 옆(몸통 기준)")): pr(n,mir(k))
    pr("두 무릎 앞뒤 거리",A["tops"]); pr("두 발 앞뒤 거리",A["feet"])
    lo=np.minimum(A["RLegt"],A["LLegt"]); hi=np.maximum(A["RLegt"],A["LLegt"]); pr("덜 누운 다리",lo); pr("더 누운 다리",hi)
    for a,b in((-60,-8),(-8,8),(8,25),(25,90)):
        m=(A["lean"]>=a)&(A["lean"]<b)
        if m.sum(): print("   숙임 %d~%d (%d%%): 덜 %.0f/%.0f/%.0f 더 %.0f/%.0f/%.0f 몸통기준 %.0f/%.0f 두무릎 %.2f 돌기 %.0f"%(a,b,100*m.mean(),*np.percentile(lo[m],[10,50,90]),*np.percentile(hi[m],[10,50,90]),np.median(np.minimum(A["RLegbt"],A["LLegbt"])[m]),np.median(np.maximum(A["RLegbt"],A["LLegbt"])[m]),np.median(A["tops"][m]),np.median(A["yaw"][m])))
