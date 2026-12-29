# usage: bg.py [seconds] [name ...]  -> out/bg_{night,dawn,violet}.mp4  (moving starry sky + ridges, loops not needed)
import numpy as np,subprocess,os
from PIL import Image,ImageDraw
from multiprocessing import Pool
import sys
W,H,FPS=1080,1920,30;T=int(sys.argv[1]) if len(sys.argv)>1 else 84
P={"night":([[6,12,34],[18,36,74],[62,74,110],[196,142,104]],[(92,80,102),(46,44,70),(14,18,38)],4),
"dawn":([[4,26,34],[10,58,66],[60,110,108],[226,186,128]],[(74,104,100),(30,62,66),(8,26,32)],21),
"violet":([[20,8,38],[48,24,78],[110,62,110],[232,150,120]],[(110,72,108),(58,36,74),(22,12,36)],33)}
def stars(n,seed):
    r=np.random.default_rng(seed);im=Image.new("L",(W*2,2400));d=ImageDraw.Draw(im)
    for _ in range(n):
        x,y,s=r.uniform(0,W*2),r.uniform(0,2300),r.uniform(.8,3);d.ellipse((x-s,y-s,x+s,y+s),fill=int(r.uniform(70,230)))
    a=np.asarray(im.resize((W,1200),Image.LANCZOS),np.float32)
    return (a*np.clip(1.15-np.arange(1200)/H*1.8,0,1)[:,None].astype(np.float32))[...,None]
def init(name):
    global sky,S,R
    pal,cols,seed=P[name];y=np.arange(H)/(H-1);c=np.array(pal,float)
    sky=np.stack([np.interp(y,[0,.45,.72,.9],c[:,k]) for k in range(3)],-1)[:,None].repeat(W,1)+np.random.default_rng(1).normal(0,1.3,(H,W,1))
    sky=sky.astype(np.float32);S=[stars(200,seed+i) for i in range(3)];R=[]
    for (base,amp),col,sp,i in zip(((1560,55),(1660,60),(1780,50)),cols,(18,42,85),range(3)):
        r=np.random.default_rng(seed*7+i);x=np.arange(W+100);h=sum(amp/k*np.sin(x*k*.0035+r.uniform(0,6.28)) for k in(1,2,3,5,8))
        R.append((np.clip(np.arange(1400,H)[:,None]-(base+h)[None],0,1).astype(np.float32)[...,None],np.array(col,np.float32),sp))
def frame(n):
    t=n/FPS;f=sky.copy()
    for k,s in enumerate(S):f[:1200]+=s*np.float32(.65+.35*np.sin(t*1.3+k*2.1))
    b=f[1400:]
    for m,col,sp in R:
        o=t/T*sp;i=int(o);q=np.float32(o-i);mm=m[:,i:i+W]*(1-q)+m[:,i+1:i+1+W]*q;b*=1-mm;b+=col*mm
    return np.clip(f,0,255).astype(np.uint8).tobytes()
if __name__=="__main__":
    for name in sys.argv[2:] or P:
        p=subprocess.Popen(f"ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {FPS} -i - -c:v libx264 -crf 12 -preset ultrafast -pix_fmt yuv420p out/tmpbg.mp4".split(),stdin=subprocess.PIPE)
        with Pool(2,init,(name,)) as pool:
            for x in pool.imap(frame,range(T*FPS),chunksize=8):p.stdin.write(x)
        p.stdin.close();assert p.wait()==0;os.rename("out/tmpbg.mp4",f"out/bg_{name}.mp4")
