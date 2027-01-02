# usage: bgphoto.py NAME [seconds]  : backgrounds/NAME.jpg (1080x1920) -> out/bg_NAME.mp4
# Gentle motion: twinkling stars in the sky, and ripples below the waterline given in backgrounds/layout.json
import json,os,subprocess,sys,numpy as np
from PIL import Image,ImageDraw
from multiprocessing import Pool
W,H,FPS=1080,1920,30;NAME=sys.argv[1];T=int(sys.argv[2]) if len(sys.argv)>2 else 84
L=json.load(open("backgrounds/layout.json"))[NAME];SKY,WATER=L["sky_end"],L.get("water")
def init():
    global B,S,X
    B=np.asarray(Image.open(f"backgrounds/{NAME}.jpg").convert("RGB"),np.float32);S=[];X=np.arange(W)
    for k in range(3):
        r=np.random.default_rng(50+k);im=Image.new("L",(W*2,SKY*2));d=ImageDraw.Draw(im)
        for _ in range(130):
            x,y,s=r.uniform(0,W*2),r.uniform(0,SKY*2*.97),r.uniform(.8,2.8);d.ellipse((x-s,y-s,x+s,y+s),fill=int(r.uniform(60,210)))
        a=np.asarray(im.resize((W,SKY),Image.LANCZOS),np.float32);S.append((a*np.linspace(1,.35,SKY,dtype=np.float32)[:,None])[...,None])
def frame(n):
    t=n/FPS;f=B.copy()
    for k,s in enumerate(S):f[:SKY]+=s*np.float32(.55+.45*np.sin(t*1.3+k*2.1))
    if WATER:
        y=np.arange(H-WATER);amp=np.minimum(y/60,1)*3.2
        dx=amp*(np.sin(y*.16-t*1.9)+.5*np.sin(y*.071+t*1.1))
        i=np.floor(dx).astype(int);q=(dx-i).astype(np.float32)[:,None,None];w=B[WATER:];r=y[:,None]
        f[WATER:]=w[r,np.clip(X+i[:,None],0,W-1)]*(1-q)+w[r,np.clip(X+i[:,None]+1,0,W-1)]*q
    return np.clip(f,0,255).astype(np.uint8).tobytes()
if __name__=="__main__":
    os.makedirs("out",exist_ok=True);tmp=f"out/tmp_{NAME}.mp4"
    p=subprocess.Popen(f"ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {FPS} -i - -c:v libx264 -crf 12 -preset ultrafast -pix_fmt yuv420p {tmp}".split(),stdin=subprocess.PIPE)
    with Pool(None,init) as pool:
        for x in pool.imap(frame,range(T*FPS),chunksize=8):p.stdin.write(x)
    p.stdin.close();assert p.wait()==0;os.rename(tmp,f"out/bg_{NAME}.mp4")
