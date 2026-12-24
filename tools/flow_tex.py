# 흐르는 무늬 넷(사방으로 이어짐): 물 떨어짐 · 물 표면 · 용암 떨어짐 · 용암 표면
import numpy as np
from PIL import Image
N=512; R=np.random.default_rng(7)
fy,fx=np.meshgrid(np.fft.fftfreq(N)*N,np.fft.fftfreq(N)*N,indexing="ij")
def noise(sx,sy,p=1.0):           # sx, sy = 가로·세로로 도는 물결 수의 폭 → 주기 잡음(가장자리 이어짐)
    k=np.exp(-(fx/sx)**2-(fy/sy)**2); k[0,0]=0
    a=np.fft.ifft2(np.fft.fft2(R.standard_normal((N,N)))*k).real
    return (a-a.mean())/a.std()
def warp(a,dx,dy):
    y,x=np.mgrid[0:N,0:N]; x=(x+dx); y=(y+dy); x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); u=x-x0; v=y-y0
    g=lambda i,j:a[(y0+j)%N,(x0+i)%N]
    return (g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v
ss=lambda a,lo,hi:(lambda t:t*t*(3-2*t))(np.clip((a-lo)/(hi-lo),0,1))
def cells(n,sy=1.0):              # 보로노이 가장자리까지 거리(주기)
    k=round(n**.5); n=k*k; P=np.array([((i+.5+(R.random()-.5)*.8)*N/k,(j+.5+(R.random()-.5)*.8)*N/k) for i in range(k) for j in range(k)]); y,x=np.mgrid[0:N,0:N]; D=np.full((n,N,N),0.0)
    for i,(px,py) in enumerate(P):
        dx=np.abs(x-px); dx=np.minimum(dx,N-dx); dy=np.abs(y-py); dy=np.minimum(dy,N-dy); D[i]=np.hypot(dx,dy*sy)
    D.sort(0); return D[1]-D[0]
def save(n,rgb,a):
    rgb=np.broadcast_to(np.asarray(rgb,float),(N,N,3)) if np.ndim(rgb)==1 else rgb
    Image.fromarray(np.dstack([np.clip(rgb,0,255),np.clip(a,0,1)*255]).astype("uint8"),"RGBA").save(f"C:/claude/up/flow/{n}.png")
import os; os.makedirs("C:/claude/up/flow",exist_ok=True)
w=noise(3,3)*7
s=ss(warp(noise(46,3),w,0),.35,1.6)*.75+ss(warp(noise(90,7),w,0),1.0,2.2)*.6
drop=ss(warp(noise(60,16),w,0),1.9,2.6)*.9
save("flow_a",(255,255,255),.10+np.maximum(s*(.55+.45*ss(noise(6,5),-1,1)),drop)*.9)
c=warp(cells(46),noise(6,6)*9,noise(6,6)*9); c2=warp(cells(80),noise(9,9)*6,noise(9,9)*6)
save("flow_b",(255,255,255),np.maximum((1-ss(c,0,9))*.8,(1-ss(c2,0,5))*.4)*(.25+.75*ss(noise(5,5),-.9,.9)))
q=noise(5,5)*16
f=warp(cells(60,.42),q,noise(4,4)*14); m=ss(warp(noise(18,3.2),q*.6,0),-.25,.75)
crust=ss(f,3,13)*m; hot=ss(warp(noise(60,8),q*.5,0),.2,1.6)
rgb=np.array([46,14,8.])[None,None]*(1-hot[...,None]*.6)+np.array([190,52,12.])[None,None]*hot[...,None]*.6
save("flow_c",rgb,crust*(.92-.3*hot))
f=warp(cells(44),noise(7,7)*12,noise(7,7)*12); m=ss(noise(4,4),-.5,.6); hot=ss(noise(26,26),.4,1.8)
rgb=np.array([42,14,9.])[None,None]*(1-hot[...,None]*.5)+np.array([170,46,12.])[None,None]*hot[...,None]*.5
save("flow_d",rgb,ss(f,5,16)*m*.93)
S=Image.new("RGB",(2080,1040))
for i,(n,bg) in enumerate((("a",(74,124,118)),("b",(74,124,118)),("c",(255,106,34)),("d",(255,106,34)))):
    t=Image.open(f"C:/claude/up/flow/flow_{n}.png"); b=Image.new("RGBA",(1024,1024),bg+(255,))
    for x in (0,512):
        for y in (0,512): b.alpha_composite(t,(x,y))
    S.paste(b.convert("RGB").resize((512,512)),(i*520,0)); S.paste(b.convert("RGB").crop((256,256,768,768)),(i*520,520))
S.save(r"C:\claude\up\flow_sheet.jpg",quality=88)
