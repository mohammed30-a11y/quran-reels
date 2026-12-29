import json,sys,subprocess,numpy as np
from fontTools.ttLib import TTFont
from PIL import Image,ImageDraw,ImageFont,ImageFilter
for s,d in(("dl/fontsource-amiri-quran-6.0.0/package/files/amiri-quran-arabic-400-normal.woff2","q.ttf"),("dl/fontsource-amiri-6.0.0/package/files/amiri-arabic-400-normal.woff2","a.ttf")):
    f=TTFont(s);f.flavor=None;f.save(d)
W,H,FPS=1080,1920,30
# usage: reel.py test|full SURAH FROM TO out.mp4
SU,A,B,OUT=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
J=json.load(open(f"dl/quran-json-3.1.2/package/dist/chapters/{SU}.json"));V=[v for v in J["verses"] if A<=v["id"]<=B]
import os,re
os.makedirs("raw",exist_ok=True);WAV=[];dur=[]
for v in V:
    k=f"{SU:03d}{v['id']:03d}";m=f"raw/{k}.mp3";w=f"raw/{k}.wav"
    if not os.path.exists(m):subprocess.check_call(["curl","-sf","-m","120","-o",m,f"https://everyayah.com/data/Abdul_Basit_Mujawwad_128kbps/{k}.mp3"])
    d=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",m]))
    e=subprocess.run(["ffmpeg","-v","info","-i",m,"-af","silencedetect=n=-38dB:d=0.4","-f","null","-"],capture_output=True,text=True).stderr
    a=0;z=d;ss=[float(x) for x in re.findall(r"silence_start: ([-\d.]+)",e)];se=[float(x) for x in re.findall(r"silence_end: ([-\d.]+)",e)]
    if ss and ss[0]<.4 and se:a=max(0,se[0]-.5)
    if len(ss)and len(se)==len(ss) and se[-1]>d-.15 and ss[-1]>1:z=min(d,ss[-1]+.5)
    subprocess.check_call(["ffmpeg","-y","-v","error","-ss",str(a),"-to",str(z),"-i",m,"-af","afade=t=in:d=0.08","-ar","44100","-ac","2",w])
    WAV.append(w);dur.append(z-a)
n_=len(V)
LEAD,TAIL=.3,1.6
st=[LEAD+sum(dur[:i]) for i in range(n_)];T=st[-1]+dur[-1]+TAIL;N=int(T*FPS)
rng=np.random.default_rng(7)
# sky
y=np.linspace(0,1,H)[:,None]
c=np.array([[6,12,34],[18,36,74],[62,74,110],[196,142,104]],float);p=[0,.45,.72,.9]
sky=np.stack([np.interp(y,p,c[:,k]) for k in range(3)],-1).repeat(W,1)
sky+=rng.normal(0,1.3,(H,W,1))
def stars(n,seed):
    r=np.random.default_rng(seed);im=Image.new("L",(W*2,H*2));d=ImageDraw.Draw(im)
    for _ in range(n):
        x,yy=r.uniform(0,W*2),r.uniform(0,H*1.25);s=r.uniform(.8,3);d.ellipse((x-s,yy-s,x+s,yy+s),fill=int(r.uniform(70,230)))
    a=np.asarray(im.resize((W,H),Image.LANCZOS),float)/255
    return (a*np.clip(1.15-np.linspace(0,1.8,H),0,1)[:,None])[...,None]
S=[stars(200,1),stars(200,2),stars(200,3)]
# ridges, wider than frame, drift
def ridge(base,amp,col,seed):
    r=np.random.default_rng(seed);x=np.arange(W+160);h=sum(amp/k*np.sin(x*k*.0035+r.uniform(0,6.28)) for k in(1,2,3,5,8))
    m=np.clip(np.arange(H)[:,None]-(base+h)[None],0,1)
    return m[...,None],np.array(col,float)
R=[(ridge(1560,55,(92,80,102),4),18),(ridge(1660,60,(46,44,70),9),42),(ridge(1780,50,(14,18,38),12),85)]
def text(verse,num,size=104):
    f=ImageFont.truetype("q.ttf",size,layout_engine=ImageFont.Layout.RAQM)
    words=verse.split();words[-1]+="\u00a0\u06dd"+"".join(chr(0x660+int(c)) for c in str(num))
    lines=[];cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if cur and f.getlength(t,direction="rtl",language="ar")>800:lines.append(cur);cur=w
        else:cur=t
    lines.append(cur);lh=int(size*2.07)
    if lh*len(lines)>900:return text(verse,num,size-6)
    im=Image.new("L",(W,1000));d=ImageDraw.Draw(im);y0=500-lh*(len(lines)-1)/2
    for i,l in enumerate(lines):d.text((W/2,y0+i*lh),l,font=f,fill=255,anchor="mm",direction="rtl",language="ar")
    return im
def layer(im):
    sh=np.asarray(im.filter(ImageFilter.GaussianBlur(16)),float)/255
    return np.asarray(im,float)[...,None]/255,np.clip(sh*1.1,0,.6)[...,None]
TX=[layer(text(v["text"],v["id"])) for v in V];Y0=530
hd=Image.new("L",(W,220));d=ImageDraw.Draw(hd)
d.text((W/2,70),"سورة "+J["name"],font=ImageFont.truetype("a.ttf",60),fill=235,anchor="mm",direction="rtl",language="ar")
d.text((W/2,155),"القارئ عبد الباسط عبد الصمد",font=ImageFont.truetype("a.ttf",38),fill=170,anchor="mm",direction="rtl",language="ar")
HD=np.asarray(hd,float)[...,None]/255
sm=lambda x:(lambda z:z*z*(3-2*z))(min(1,max(0,x)))
def frame(n):
    t=n/FPS;f=sky.copy()
    for k,s in enumerate(S):f+=s*255*(.65+.35*np.sin(t*1.3+k*2.1))
    for (m,col),sp in R:
        o=t/T*sp;i=int(o);q=o-i;mm=m[:,i:i+W]*(1-q)+m[:,i+1:i+1+W]*q
        f=f*(1-mm)+col*mm
    f[300:520]=f[300:520]*(1-HD)+np.array([240,214,160.])*HD
    for i,(a,s) in enumerate(TX):
        e=st[i]+dur[i]+(.6 if i==n_-1 else 0);k=sm((t-st[i]+.15)/.45)*sm((e-.15-t)/.35)
        if k>0:
            r=f[Y0:Y0+1000];r=r*(1-s*k);f[Y0:Y0+1000]=r*(1-a*k)+np.array([255,250,238.])*a*k
    return np.clip(f*sm(t/.5)*sm((T-t)/.7),0,255).astype(np.uint8)
sky=sky.astype(np.float32);S=[x.astype(np.float32) for x in S];R=[((m.astype(np.float32),c),sp) for (m,c),sp in R]
if sys.argv[1]=="test":
    fs=[Image.fromarray(frame(int((st[i]+dur[i]/2)*FPS))).resize((540,960)) for i in range(min(8,n_))]
    o=Image.new("RGB",(2160,1920));[o.paste(x,((i%4)*540,i//4*960)) for i,x in enumerate(fs)];o.save("out/test.png");print(T)
else:
    inp=sum([["-i",w] for w in WAV],[])
    fc="".join(f"[{i}:a]" for i in range(1,n_+1))+f"concat=n={n_}:v=0:a=1,adelay={int(LEAD*1000)}:all=1,apad,atrim=0:{N/FPS}[a]"
    p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-",*inp,"-filter_complex",fc,"-map","0:v","-map","[a]","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","44100","-movflags","+faststart","out/tmp.mp4"],stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool() as P:
        for x in P.imap(frame,range(N),chunksize=4):p.stdin.write(x.tobytes())
    p.stdin.close();assert p.wait()==0
    os.rename("out/tmp.mp4",OUT)
