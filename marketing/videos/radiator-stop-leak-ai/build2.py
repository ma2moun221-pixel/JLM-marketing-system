# JLM Radiator Stop Leak, «من البقعة للحل» 24s AI reel, no CTA end card.
# Shots (Higgsfield, Grok Video 1.5 Lite): puddle.mp4, pour.mp4 (new) + pipe.mp4, hero.mp4 (first edit).
# Usage: python3 build2.py <dir with clips + JLM fonts> <out.mp4> [stills]
import sys, os, subprocess, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D=sys.argv[1]; OUT=sys.argv[2]
W,H,FPS=1080,1920,30
YEL=(250,184,23); CH=(37,39,41); OW=(241,240,236); SIL=(192,196,199); RED=(229,72,77)
AR_B=os.path.join(D,'helveticaneueltarabic-bold.ttf'); LAT=os.path.join(D,'AlbertSans.ttf')
# segment frame ranges
S1,S2,S3,S4,S5=(0,90),(90,270),(270,405),(405,630),(630,780); N=780  # S5 = JLM end card; opening cut to 3 s (client 2026-12-16)
SEAL=365  # frame where the seal flash lands (after ramp)
def far(p,s): return ImageFont.truetype(p,s,layout_engine=ImageFont.Layout.RAQM)
def flat(p,s,wt=900):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f
def clamp(t): return min(max(t,0),1)
def ease_out(t): t=clamp(t); return 1-(1-t)**3
def ease_in(t): t=clamp(t); return t**3
def ease_inout(t): t=clamp(t); return t*t*(3-2*t)
def back(t): t=clamp(t); c=2.2; return 1+(c+1)*(t-1)**3+c*(t-1)**2

class Stream:
    """decode [start,start+length]s (motion-interpolated when fps>30), cover-cropped to 1080x1920.
    get(idx) needs non-decreasing idx, so only one frame is held in memory."""
    def __init__(self,path,start,length,fps):
        vf=f'trim={start}:{start+length},setpts=PTS-STARTPTS,'
        vf+=(f'minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,' if fps>30 else f'fps={fps},')
        vf+=f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}'
        self.p=subprocess.Popen(['ffmpeg','-v','error','-i',path,'-vf',vf,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
        self.fps=fps; self.i=-1; self.cur=None
    def get(self,idx):
        while self.i<idx:
            b=self.p.stdout.read(W*H*3)
            if len(b)<W*H*3: break
            self.cur=np.frombuffer(b,np.uint8).reshape(H,W,3); self.i+=1
        return self.cur
    def at(self,t): return self.get(int(round(t*self.fps)))

def zoom(img,z,cx=0.5,cy=0.5):
    if abs(z-1)<1e-3: return img
    w,h=W/z,H/z; x=min(max(cx*W-w/2,0),W-w); y=min(max(cy*H-h/2,0),H-h)
    return img.resize((W,H),Image.BILINEAR,box=(x,y,x+w,y+h))

# ---------- captions ----------
def caption_img(runs,size=66):
    f=far(AR_B,size); gap=int(size*0.28)
    ws=[f.getbbox(t) for t,_ in runs]; widths=[b[2]-b[0] for b in ws]
    tw=sum(widths)+gap*(len(runs)-1); asc,desc=f.getmetrics(); th=asc+desc
    px,py=44,26; bw,bh=tw+2*px,th+2*py
    L=Image.new('RGBA',(bw+80,bh+80)); d=ImageDraw.Draw(L)
    sh=Image.new('RGBA',L.size); ImageDraw.Draw(sh).rounded_rectangle((40,48,40+bw,48+bh),30,fill=(0,0,0,140)); L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle((40,40,40+bw,40+bh),30,fill=CH+(215,),outline=SIL+(110,),width=2)
    top=min(b[1] for b in ws); bot=max(b[3] for b in ws); ty=40+py+(th-(bot-top))//2-top
    x=40+px+tw
    for (t,c),b,w in zip(runs,ws,widths):
        x-=w; d.text((x-b[0],ty),t,font=f,fill=c); x-=gap
    return L
Y1,Y2=1150,1400
CAPS=[ # start,end,y,runs
 (4,44,Y1,[('بقعة',RED),('مي',OW),('تحت',OW),('السيارة؟',OW)]),
 (46,88,Y1,[('ومي',OW),('الرادياتور',OW),('كل',OW),('يوم',OW),('بتنقص؟',RED)]),
 (100,172,1420,[('بدون',OW),('فك..',YEL)]),
 (178,264,1420,[('بس',OW),('أضِفه',YEL),('لنظام',OW),('التبريد',OW)]),
 (276,334,Y1,[('بيوصل',OW),('لمكان',OW),('التسريب',RED)]),
 (340,402,Y1,[('وبيسكّر',OW),('الثقوب',YEL),('الصغيرة',YEL)]),
 (415,490,Y2,[('رادياتور',OW),('•',YEL),('برابيج',OW),('•',YEL),('تدفئة',OW),('•',YEL),('مضخة',OW)]),
 (495,562,Y2,[('بينظّف',OW),('الأكسدة',YEL),('وبينعش',OW),('اللبادات',YEL)]),
]
CAP_IMG=[caption_img(r) for *_,r in CAPS]
def with_alpha(im,a):
    if a>=1: return im
    im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a))); return im
def draw_caption(fr,i):
    for (s,e,y,_),im in zip(CAPS,CAP_IMG):
        if s<=i<=e:
            k=i-s; sc=back(k/8); a=min(1,k/4,(e-i)/4)
            im2=im.resize((max(1,int(im.size[0]*sc)),max(1,int(im.size[1]*sc))),Image.BILINEAR)
            im2=with_alpha(im2,a); fr.alpha_composite(im2,(int(W/2-im2.size[0]/2),int(y-im2.size[1]/2)))

# ---------- closing title over the hero bottle (no CTA) ----------
def title_layer():
    f=flat(LAT,72); t='RADIATOR STOP LEAK'; b=f.getbbox(t); w,h=b[2]-b[0],b[3]-b[1]
    L=Image.new('RGBA',(w+80,h+120)); 
    s=Image.new('RGBA',L.size); ImageDraw.Draw(s).text((40-b[0],46-b[1]),t,font=f,fill=(0,0,0,200)); L.alpha_composite(s.filter(ImageFilter.GaussianBlur(12)))
    d=ImageDraw.Draw(L); d.text((40-b[0],40-b[1]),t,font=f,fill=YEL)
    d.rectangle((40+w//2-60,40+h+28,40+w//2+60,40+h+34),fill=YEL)  # small yellow rule
    return L
TITLE=title_layer(); TS=570
def draw_title(fr,i):
    if i<TS: return
    k=i-TS; sc=back(k/10); a=min(1,k/5)
    im=TITLE.resize((max(1,int(TITLE.size[0]*sc)),max(1,int(TITLE.size[1]*sc))),Image.BILINEAR)
    fr.alpha_composite(with_alpha(im,a),(int(W/2-im.size[0]/2),int(Y2-im.size[1]/2)))

def flash(fr,a):
    if a>0: fr.alpha_composite(Image.new('RGBA',(W,H),YEL+(int(255*min(a,1)),)))
def vignette():
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).ellipse((-250,-150,W+250,H+150),fill=255); m=m.filter(ImageFilter.GaussianBlur(220))
    v=Image.new('RGBA',(W,H),(0,0,0,150)); v.putalpha(Image.eval(m,lambda x:int((255-x)*0.55))); return v
VIG=vignette()

# ---------- JLM end card (from build.py) + yellow drop transition ----------
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build as E   # same <dir> argument: fonts, logo_on_dark.png, bottle.png
DROP0,DROP1,COVER,REVEAL=616,626,634,642
def drop_shape(r):
    L=Image.new('RGBA',(int(r*2.2)+4,int(r*3.2)+4)); d=ImageDraw.Draw(L); cx=L.size[0]/2; cy=L.size[1]-r*1.1
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=YEL+(255,)); d.polygon([(cx-r*0.92,cy-r*0.4),(cx,cy-r*2.9),(cx+r*0.92,cy-r*0.4)],fill=YEL+(255,))
    return L
DROP=drop_shape(60)
def drop_transition(fr,i):
    if DROP0<=i<DROP1:                      # drop falls to the centre
        t=ease_in((i-DROP0)/(DROP1-DROP0)); y=-300+(H*0.5+300)*t
        fr.alpha_composite(DROP,(int(W/2-DROP.size[0]/2),int(y-DROP.size[1])))
    elif DROP1<=i<COVER:                    # splash: yellow circle covers the frame
        t=ease_out((i-DROP1)/(COVER-DROP1)); r=60+t*1200
        L=Image.new('RGBA',(W,H)); ImageDraw.Draw(L).ellipse((W/2-r,H/2-r,W/2+r,H/2+r),fill=YEL+(255,)); fr.alpha_composite(L)
def end_frame(i):
    fr=E.end_card(i-COVER+2).convert('RGBA') if i>=COVER else None
    if fr is not None and i<REVEAL:
        flash(fr,1-ease_out((i-COVER)/(REVEAL-COVER)))
    return fr

# ---------- sound (synthesised SFX + clip ambience) ----------
SR=48000
def sfx_track():
    n=int(SR*N/FPS); a=np.zeros(n,np.float32); rng=np.random.default_rng(3)
    def add(sig,t):
        s=int(t*SR); e=min(n,s+len(sig)); a[s:e]+=sig[:e-s]
    def drip(f0=900):
        t=np.arange(int(SR*0.18))/SR; f=f0*np.exp(-t*9)+f0*0.6
        return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*28)*0.35).astype(np.float32)
    def whoosh(d=0.45,up=True):
        L=int(SR*d); x=rng.standard_normal(L).astype(np.float32)
        env=np.sin(np.linspace(0,np.pi,L))**2
        # crude band sweep: moving average with changing window
        out=np.zeros(L,np.float32); win=np.linspace(40,6,L) if up else np.linspace(6,40,L)
        cs=np.cumsum(np.concatenate([[0],x]))
        for j in range(L):
            w=int(win[j]); out[j]=(cs[j+1]-cs[max(0,j+1-w)])/w
        return out*env*0.9
    def hit():
        t=np.arange(int(SR*1.2))/SR
        body=np.sin(2*np.pi*55*t)*np.exp(-t*5)*0.6
        shimmer=rng.standard_normal(len(t)).astype(np.float32)*np.exp(-t*7)*0.08
        bell=np.sin(2*np.pi*1320*t)*np.exp(-t*4)*0.10
        return (body+shimmer+bell).astype(np.float32)
    for k,t in enumerate([1.0,2.67]): add(drip(850+60*k)*0.8,t)   # the two drops land in the Kling opening clip (assets/kling_drops.mp4, first 3 s)
    TR=0.3  # transition whooshes at 30 % (client request 2026-12-16)
    add(whoosh(0.5)*TR,S2[0]/FPS-0.25); add(whoosh(0.45)*TR,(S2[0]+105)/FPS-0.22); add(whoosh(0.55)*TR,S3[0]/FPS-0.3); add(whoosh(0.5,False)*TR,S4[0]/FPS-0.25)
    add(whoosh(0.9)*TR,S3[0]/FPS+0.4)        # liquid rush
    add(whoosh(0.4)*TR,DROP0/FPS); add(drip(520)*0.8,DROP1/FPS)   # yellow drop lands
    add(hit(),SEAL/FPS-0.02)                  # the seal
    add(hit()*0.5,TS/FPS)                     # title
    return a
def write_wav(path,a):
    a=np.clip(a,-1,1); st=np.stack([a,a],1); pcm=(st*32767).astype('<i2')
    with wave.open(path,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def main():
    P1=Stream(os.path.join(D,'puddle.mp4'),0,3.0,30)
    photo=os.path.join(D,'application.jpg')
    USE_PHOTO=os.path.exists(photo)   # official JLM pouring photo replaces the AI pour clip (AI bottle was distorted)
    if USE_PHOTO:
        ph=Image.open(photo).convert('RGB')
        bgp=ph.resize((H,H),Image.BICUBIC).crop(((H-W)//2,0,(H-W)//2+W,H)).filter(ImageFilter.GaussianBlur(40))
        bgp=Image.eval(bgp,lambda v:int(v*0.45))
        PS=1440  # photo is square 580px: show it 1440px tall (sides cropped), feathered into a blurred fill
        fgp=ph.resize((PS,PS),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,90,2))
        fmask=Image.new('L',(PS,PS),255); dm=ImageDraw.Draw(fmask)
        for j in range(140): a=int(255*j/140); dm.line((0,j,PS,j),fill=a); dm.line((0,PS-1-j,PS,PS-1-j),fill=a)
        # 3s Higgsfield clip animated from that photo (1:1), played at half speed with motion interpolation
        POUR3=os.path.join(D,'pour3.mp4')
        P2V=None
        if os.path.exists(POUR3):
            P2V=subprocess.Popen(['ffmpeg','-v','error','-i',POUR3,'-vf',f'trim=0:3,setpts=2*(PTS-STARTPTS),minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,scale={PS}:{PS}:flags=lanczos,unsharp=5:5:0.6',
                '-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    else:
        P2=Stream(os.path.join(D,'pour.mp4'),0,6.0,30)
    import code_shots as CS   # client's Gemini stills animated in code (tank interior + tube seal), 2026-12-21
    TANK=CS.Tank(os.path.join(D,'tank.webp')); TUBE=CS.Tube(os.path.join(D,'tube.webp'))
    PKP=os.path.join(D,'pour_kling.mp4')
    PK=Stream(PKP,1.0,3.5,30) if os.path.exists(PKP) else None
    POUR_N=105                # pour (official photo clip) 0..105, then the tank interior to the end of S2
    P4=Stream(os.path.join(D,'hero.mp4'),0,4.0,60)
    # pipe speed ramp: fast rush 0->2.2s in 55 frames, then slow-mo 2.2->3.0s over 80 frames (seal flash ~2.45s)
    n3=S3[1]-S3[0]; t3=[]
    for k in range(n3):
        if k<55: t3.append(2.2*ease_in(k/55)**0.6 if k else 0)
        else: t3.append(2.2+0.8*((k-55)/(n3-55)))
    n4=S4[1]-S4[0]
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',os.path.join(D,'_v2.mp4')],stdin=subprocess.PIPE)
    for i in range(N):
        if i<S1[1]:
            k=i; z=1.12-0.10*ease_out(k/20)+0.04*ease_inout((k-20)/70)   # punch-in hook settling, then slow push
            if k>=85: z+=0.08*((k-85)/5)**2
            fr=zoom(Image.fromarray(P1.get(k)),z,0.5,0.62)
        elif i<S2[1]:
            k=i-S2[0]
            if k>=POUR_N:
                fr=TANK.frame(k-POUR_N,S2[1]-S2[0]-POUR_N)
            elif PK is not None:      # client's Kling pour clip (Kling marks removed with delogo -> pour_kling.mp4)
                z=1.0+0.06*ease_inout(k/POUR_N)+(0.5*ease_in((k-(POUR_N-15))/15) if k>=POUR_N-15 else 0)
                fr=zoom(Image.fromarray(PK.get(k)),z,0.45,0.62)
            elif USE_PHOTO:
                if P2V is None:
                    z=1.0+0.10*ease_inout(k/180)
                    if k>=150: z+=1.2*ease_in((k-150)/30)      # dive into the filler neck
                else:  # the clip already pushes in; only a short dive at the end
                    z=1.0+(0.6*ease_in((k-(POUR_N-20))/20) if k>=POUR_N-20 else 0)
                fr=bgp.copy()
                if P2V is not None:
                    b=P2V.stdout.read(PS*PS*3)
                    if len(b)==PS*PS*3: fgp=Image.fromarray(np.frombuffer(b,np.uint8).reshape(PS,PS,3))
                sz=(int(PS*z),int(PS*z)); fz=fgp.resize(sz,Image.BILINEAR); mz=fmask.resize(sz,Image.BILINEAR)
                ax,ay=0.40,0.70                               # spout / radiator neck in the photo
                x=int(W/2-sz[0]*0.48-(z-1)/z*sz[0]*(ax-0.48)); y=int(H/2-sz[1]/2-(z-1)/z*sz[1]*(ay-0.5))
                fr.paste(fz,(x,y),mz)
            else:
                z=1.0+0.05*ease_inout(k/150)
                if k>=150: z+=0.9*ease_in((k-150)/30)          # dive into the golden stream
                fr=zoom(Image.fromarray(P2.get(k)),z,0.19,0.46)
        elif i<S3[1]:
            k=i-S3[0]
            fr=TUBE.frame(k,S3[1]-S3[0],SEAL-S3[0])
        elif i<COVER:
            k=min(i-S4[0],n4-1); z=1.10-0.10*ease_out(k/n4*1.6)
            fr=zoom(Image.fromarray(P4.at(4.0*k/(n4-1))),z)
        else:
            fr=None
        if fr is None:
            fr=end_frame(i)
            enc.stdin.write(fr.convert('RGB').tobytes()); continue
        fr=fr.convert('RGBA'); fr.alpha_composite(VIG)
        # transitions
        for cut,dur,amp in ((S2[0],5,0.55),(S2[0]+POUR_N,6,0.6),(S3[0],7,0.85),(S4[0],8,0.95)):
            k=i-cut
            if -2<=k<dur: flash(fr,amp*(1-max(k,0)/dur) if k>=0 else amp*0.5)
        k=i-SEAL
        if 0<=k<8: flash(fr,0.35*(1-k/8))
        draw_caption(fr,i); draw_title(fr,i); drop_transition(fr,i)
        enc.stdin.write(fr.convert('RGB').tobytes())
        if i%60==0: print('frame',i,flush=True)
    enc.stdin.close(); enc.wait()
    write_wav(os.path.join(D,'_sfx.wav'),sfx_track())
    mus=os.path.join(D,'_music.wav')
    subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'music.py'),mus,str(N/FPS),str(SEAL/FPS)],check=True)
    F='aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo'
    fc=(f'[1:a]{F},volume=0.8[m];[2:a]{F}[s];'
        f'[3:a]{F},atrim=0:3,asetpts=PTS-STARTPTS,volume=0.25,afade=t=out:st=2.6:d=0.4,apad[a];'
        f'[m][s][a]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[o]')
    subprocess.run(['ffmpeg','-y','-v','error','-i',os.path.join(D,'_v2.mp4'),'-i',mus,'-i',os.path.join(D,'_sfx.wav'),'-i',os.path.join(D,'puddle.mp4'),
        '-filter_complex',fc,'-map','0:v','-map','[o]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(N/FPS),OUT],check=True)
    print('done',OUT)

if __name__=='__main__':
    if len(sys.argv)>3 and sys.argv[3]=='stills':
        for j,im in enumerate(CAP_IMG): im.save(os.path.join(D,f'_c{j}.png'))
        fr=Image.new('RGBA',(W,H),(60,60,60,255)); draw_title(fr,TS+20); fr.convert('RGB').resize((540,960)).save(os.path.join(D,'_title.jpg'))
        write_wav(os.path.join(D,'_sfx.wav'),sfx_track())
    else: main()
