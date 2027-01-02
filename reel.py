# usage: reel.py SURAH FROM TO BG out.mp4 [basmala] [--test]
import json,sys,subprocess,os,re,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,FPS=1080,1920,30;Y0,TH=530,1000
SU,A,B,BG,OUT=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5];TEST="--test" in sys.argv
_L=json.load(open("backgrounds/layout.json")).get(BG,{});Y0=_L.get("text_center",1030)-TH//2;TMAX=_L.get("text_max",930)
ch=lambda n:json.load(open(f"dl/quran-json-3.1.2/package/dist/chapters/{n}.json"))
J=ch(SU);V=[(SU,v["id"],v["text"]) for v in J["verses"] if A<=v["id"]<=B]
FIX={0x657:0x8f0,0x65e:0x8f1,0x656:0x8f2} # dataset's legacy open-tanween codes -> Unicode ones the font draws
from fontTools.ttLib import TTFont
V=[(a,b,t.translate(FIX)) for a,b,t in V]
if "basmala" in sys.argv:V=[(1,0,ch(1)["verses"][0]["text"])]+V
_c=TTFont("q.ttf").getBestCmap();assert all(ord(x) in _c for _,_,t in V for x in t if x!=" "),"glyph missing"
ar=lambda n:"".join(chr(0x660+int(c)) for c in str(n))
WAV=[];dur=[]
for q,(s,i,_) in enumerate(V):
    k=f"{s:03d}{max(i,1):03d}";m=f"raw/{k}.mp3";w=f"raw/{k}_{q}_{os.getpid()}.wav"
    if not os.path.exists(m):subprocess.check_call(["curl","-sf","-m","120","-o",m,f"https://everyayah.com/data/Abdul_Basit_Mujawwad_128kbps/{k}.mp3"])
    d=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",m]))
    e=subprocess.run(["ffmpeg","-v","info","-i",m,"-af","silencedetect=n=-38dB:d=0.4","-f","null","-"],capture_output=True,text=True).stderr
    a,z=0,d;ss=[float(x) for x in re.findall(r"silence_start: ([-\d.]+)",e)];se=[float(x) for x in re.findall(r"silence_end: ([-\d.]+)",e)]
    if ss and ss[0]<.4 and se:a=max(0,se[0]-(.2 if q==0 else .5))
    if ss and len(se)==len(ss) and se[-1]>d-.15 and ss[-1]>1:z=min(d,ss[-1]+.5)
    subprocess.check_call(["ffmpeg","-y","-v","error","-ss",str(a),"-to",str(z),"-i",m,"-af","afade=t=in:d=0.05","-ar","44100","-ac","2",w]);WAV.append(w);dur.append(z-a)
n=len(V);st=[sum(dur[:i]) for i in range(n)];T=sum(dur)+.8;N=int(T*FPS)
kw=dict(direction="rtl",language="ar")
def text(t,num,size=104):
    f=ImageFont.truetype("q.ttf",size,layout_engine=ImageFont.Layout.RAQM);ws=t.split()
    if num:ws[-1]+="\u00a0\u06dd"+ar(num)
    L=[];c=""
    for w in ws:
        x=(c+" "+w).strip()
        if c and f.getlength(x,**kw)>820:L.append(c);c=w
        else:c=x
    L.append(c);lh=int(size*2.07)
    if lh*len(L)>TMAX:return text(t,num,size-6)
    im=Image.new("L",(W,TH));d=ImageDraw.Draw(im)
    for i,l in enumerate(L):d.text((W/2,TH/2-lh*(len(L)-1)/2+i*lh),l,font=f,fill=255,anchor="mm",**kw)
    return im
def layer(im):
    sh=np.asarray(im.filter(ImageFilter.GaussianBlur(16)),np.float32)/255
    return np.asarray(im,np.float32)[...,None]/255,np.clip(sh*1.1,0,.6)[...,None]
TX=[layer(text(t,i)) for _,i,t in V]
hd=Image.new("L",(W,220));d=ImageDraw.Draw(hd)
rng="الآية "+ar(A) if A==B else f"الآيات {ar(A)} إلى {ar(B)}"
d.text((W/2,65),"سورة "+J["name"],font=ImageFont.truetype("a.ttf",64),fill=245,anchor="mm",**kw)
d.text((W/2,155),f"{rng}    عبد الباسط عبد الصمد",font=ImageFont.truetype("a.ttf",40),fill=205,anchor="mm",**kw)
HD=np.asarray(hd,np.float32)[...,None]/255;GOLD=np.array([244,220,168],np.float32);CR=np.array([255,250,238],np.float32)
sm=lambda x:(lambda z:z*z*(3-2*z))(min(1,max(0,x)))
def draw(f,t):
    f[300:520]=(f[300:520]*(1-HD)+GOLD*HD).astype(np.uint8)
    for i,(a,s) in enumerate(TX):
        e=st[i]+dur[i]+(2 if i==n-1 else 0);k=(1 if i==0 else sm((t-st[i]+.15)/.45))*sm((e-.15-t)/.35)
        if k>0:
            r=f[Y0:Y0+TH].astype(np.float32)*(1-s*k);f[Y0:Y0+TH]=(r*(1-a*k)+CR*a*k).astype(np.uint8)
    return f
if TEST:
    ims=[]
    for i in range(n):
        t=st[i]+dur[i]/2;b=subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",f"out/bg_{BG}.mp4","-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"])
        ims.append(Image.fromarray(draw(np.frombuffer(b,np.uint8).reshape(H,W,3).copy(),t)).resize((432,768)))
    o=Image.new("RGB",(432*n,768));[o.paste(x,(432*i,0)) for i,x in enumerate(ims)];o.save(OUT);print(OUT,round(T,1))
else:
    bgd=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f"out/bg_{BG}.mp4"]))
    assert N<=bgd*FPS,"background too short: rerun bg.py with more seconds"
    r=subprocess.Popen(["ffmpeg","-v","error","-i",f"out/bg_{BG}.mp4","-frames:v",str(N),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    fc="".join(f"[{i}:a]" for i in range(1,n+1))+f"concat=n={n}:v=0:a=1,apad,atrim=0:{N/FPS}[a]"
    tmp=OUT[:-4]+".tmp.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-",*sum([["-i",w] for w in WAV],[]),"-filter_complex",fc,"-map","0:v","-map","[a]","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",tmp],stdin=subprocess.PIPE)
    for i in range(N):p.stdin.write(draw(np.frombuffer(r.stdout.read(W*H*3),np.uint8).reshape(H,W,3).copy(),i/FPS).tobytes())
    p.stdin.close();assert p.wait()==0;os.rename(tmp,OUT);print(OUT,round(T,1))
for w in WAV:os.remove(w)
