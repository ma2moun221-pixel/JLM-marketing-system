# JLM Radiator Stop Leak, 15s AI reel (Higgsfield clips + coded captions/end card).
# Usage: python3 build.py <dir with pipe.mp4 hero.mp4 bottle.png fonts logos> <out.mp4>
import sys, os, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D=sys.argv[1]; OUT=sys.argv[2]
W,H,FPS=1080,1920,30
SA,SB,SC=120,150,180; N=SA+SB+SC  # pipe 4s, hero 5s, end card 6s
YEL=(250,184,23); CH=(37,39,41); OW=(241,240,236); SIL=(192,196,199); RED=(229,72,77)
AR_B=os.path.join(D,'helveticaneueltarabic-bold.ttf'); AR_R=os.path.join(D,'helveticaneueltarabic-roman.ttf'); LAT=os.path.join(D,'AlbertSans.ttf')
def far(p,s): return ImageFont.truetype(p,s,layout_engine=ImageFont.Layout.RAQM)
def flat(p,s,wt=900):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f
def ease_out(t): t=min(max(t,0),1); return 1-(1-t)**3
def ease_inout(t): t=min(max(t,0),1); return t*t*(3-2*t)
def back(t):  # 0 -> 1.1 -> 1 overshoot
    t=min(max(t,0),1); c=2.2; return 1+(c+1)*(t-1)**3+c*(t-1)**2

def clip_frames(path,src_len,n):
    # use only the first src_len seconds, slowed to fill n frames (the AI clips drift off-message near their end)
    p=subprocess.Popen(['ffmpeg','-v','error','-i',path,'-vf',f'trim=0:{src_len},setpts={n/FPS/src_len:.4f}*(PTS-STARTPTS),fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}',
        '-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    fr=[]
    while len(fr)<n:
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        fr.append(np.frombuffer(b,np.uint8).reshape(H,W,3))
    p.kill()
    while len(fr)<n: fr.append(fr[-1])
    return fr

def zoom(img,z):
    if abs(z-1)<1e-3: return img
    w,h=int(W/z),int(H/z); x,y=(W-w)//2,(H-h)//2
    return img.crop((x,y,x+w,y+h)).resize((W,H),Image.BILINEAR)

# ---------- captions: runs of (text,colour) in reading order, laid right->left ----------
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

CAPS=[ # (start,end,runs)
 (6,58,[('تسريب',RED),('بالرادياتور؟',OW)]),
 (62,118,[('بيسكّر',OW),('الثقوب',YEL),('الصغيرة',YEL)]),
 (126,190,[('رادياتور',OW),('•',YEL),('برابيج',OW),('•',YEL),('تدفئة',OW),('•',YEL),('مضخة',OW)]),
 (196,268,[('وبينظّفها',OW),('من',OW),('الأكسدة',YEL)]),
]
CAP_IMG=[caption_img(r) for _,_,r in CAPS]
CAP_Y=1150
def draw_caption(fr,i):
    for (s,e,_),im in zip(CAPS,CAP_IMG):
        if s<=i<=e:
            k=i-s; sc=back(k/8); a=min(1,k/4, (e-i)/4)
            w,h=im.size; im2=im.resize((max(1,int(w*sc)),max(1,int(h*sc))),Image.BILINEAR)
            if a<1:
                al=im2.getchannel('A').point(lambda v:int(v*a)); im2.putalpha(al)
            fr.alpha_composite(im2,(int(W/2-im2.size[0]/2),int(CAP_Y-im2.size[1]/2)))

# ---------- end card ----------
def bg_card():
    c=Image.new('RGBA',(W,H),CH+(255,))
    g=Image.new('L',(W,H),0); ImageDraw.Draw(g).ellipse((W/2-520,370,W/2+520,1120),fill=120); g=g.filter(ImageFilter.GaussianBlur(170))
    c.paste(Image.new('RGBA',(W,H),YEL+(255,)),(0,0),g)
    # subtle gear-ish ring pattern
    rp=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(rp)
    for r in range(260,900,90): d.ellipse((W/2-r,735-r,W/2+r,735+r),outline=(255,255,255,10),width=2)
    c.alpha_composite(rp); return c
BG=bg_card()
bottle=Image.open(os.path.join(D,'bottle.png')).convert('RGBA'); bb=bottle.getbbox(); bottle=bottle.crop(bb)
BH_=610; bottle=bottle.resize((int(bottle.size[0]*BH_/bottle.size[1]),BH_),Image.LANCZOS)
bsh=Image.new('RGBA',(bottle.size[0]+200,bottle.size[1]+200)); bsh.paste((0,0,0,160),(100,100),bottle); bsh=bsh.filter(ImageFilter.GaussianBlur(30))
logo=Image.open(os.path.join(D,'logo_on_dark.png')).convert('RGBA'); lw=300; logo=logo.resize((lw,int(logo.size[1]*lw/logo.size[0])),Image.LANCZOS)

def text_layer(t,font,fill,shadow=True):
    b=font.getbbox(t); w,h=b[2]-b[0],b[3]-b[1]
    L=Image.new('RGBA',(w+40,h+40)); 
    if shadow:
        s=Image.new('RGBA',L.size); ImageDraw.Draw(s).text((20-b[0],24-b[1]),t,font=font,fill=(0,0,0,160)); L.alpha_composite(s.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(L).text((20-b[0],20-b[1]),t,font=font,fill=fill); return L
title=text_layer('RADIATOR STOP LEAK',flat(LAT,66),YEL)
sub=text_layer('يسدّ الثقوب الصغيرة وينعش اللبادات',far(AR_B,46),OW)
def tag_layer():
    f=far(AR_B,42); t='أضِفه لنظام التبريد'; b=f.getbbox(t); w,h=b[2]-b[0],b[3]-b[1]
    L=Image.new('RGBA',(w+80,h+40)); d=ImageDraw.Draw(L); d.rounded_rectangle((0,0,w+79,h+39),14,fill=YEL+(255,))
    d.text((40-b[0],20-b[1]),t,font=f,fill=CH); return L
tag=tag_layer()
cta=text_layer('اطلبها الآن من خلال',far(AR_B,42),OW)
def pill():
    f=flat(LAT,54,800); t='jlmstore.com'; b=f.getbbox(t); w,h=b[2]-b[0],b[3]-b[1]
    L=Image.new('RGBA',(w+110,h+48)); d=ImageDraw.Draw(L); d.rounded_rectangle((0,0,w+109,h+47),(h+48)//2,fill=YEL+(255,))
    d.text((55-b[0],24-b[1]),t,font=f,fill=CH); return L
pil=pill()
deliv=text_layer('مع توفر خدمة التوصيل',far(AR_R,38),SIL)
# (layer, centre-y, delay frames)
OFF=70
ELEMS=[(title,235+OFF,2),(sub,320+OFF,6),(tag,1015+OFF,14),(logo,1120+OFF,18),(cta,1240+OFF,22),(pil,1318+OFF,25),(deliv,1405+OFF,28)]

def end_card(k):
    fr=BG.copy()
    # bottle pop 0->110->100
    t=(k-0)/12; sc=back(t) if k>=0 else 0
    if sc>0.01:
        fl=1+0.012*math.sin(k/10)  # gentle float
        bw,bh=int(bottle.size[0]*sc),int(bottle.size[1]*sc)
        b2=bottle.resize((max(1,bw),max(1,bh)),Image.BILINEAR); s2=bsh.resize((max(1,int(bsh.size[0]*sc)),max(1,int(bsh.size[1]*sc))),Image.BILINEAR)
        cy=680+OFF+6*math.sin(k/9)
        fr.alpha_composite(s2,(int(W/2-s2.size[0]/2+10),int(cy-s2.size[1]/2+25)))
        fr.alpha_composite(b2,(int(W/2-bw/2),int(cy-bh/2)))
    for L,cy,dl in ELEMS:
        t=(k-dl)/10
        if t<=0: continue
        a=ease_out(t); dy=(1-a)*40
        im=L
        if a<1: im=L.copy(); im.putalpha(L.getchannel('A').point(lambda v:int(v*a)))
        fr.alpha_composite(im,(int(W/2-L.size[0]/2),int(cy-L.size[1]/2+dy)))
    return fr

def main():
    A=clip_frames(os.path.join(D,'pipe.mp4'),3.0,SA); B=clip_frames(os.path.join(D,'hero.mp4'),4.0,SB)
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',os.path.join(D,'_video.mp4')],stdin=subprocess.PIPE)
    for i in range(N):
        if i<SA:
            z=1+0.10*ease_inout(i/SA)            # push-in through the pipe
            if i>=SA-5: z+=0.06*((i-(SA-5))/5)**2   # whip-zoom out of the shot
            fr=zoom(Image.fromarray(A[i]),z).convert('RGBA')
        elif i<SA+SB:
            k=i-SA; z=1.08-0.08*ease_out(k/SB)
            fr=zoom(Image.fromarray(B[k]),z).convert('RGBA')
        else:
            fr=end_card(i-SA-SB)
        # yellow flash on cuts
        for cut in (SA,SA+SB):
            k=i-cut
            if 0<=k<6:
                a=int(200*(1-k/6)); fr.alpha_composite(Image.new('RGBA',(W,H),YEL+(a,)))
        draw_caption(fr,i)
        if i>=N-6:  # fade to black at the very end? keep hold: slight fade only last 4 frames
            pass
        enc.stdin.write(fr.convert('RGB').tobytes())
        if i%50==0: print('frame',i,flush=True)
    enc.stdin.close(); enc.wait()
    # audio: clip audio if present, else silent
    def has_a(p): return subprocess.run(['ffprobe','-v','error','-select_streams','a','-show_entries','stream=index','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip()!=''
    pa,pb=os.path.join(D,'pipe.mp4'),os.path.join(D,'hero.mp4')
    if has_a(pa) and has_a(pb):
        fc=('[1:a]atrim=0:3,asetpts=PTS-STARTPTS,atempo=0.75,aresample=48000,afade=t=out:st=3.8:d=0.2[a1];[2:a]atrim=0:4,asetpts=PTS-STARTPTS,atempo=0.8,aresample=48000,afade=t=in:d=0.1,afade=t=out:st=4.4:d=0.6[a2];'
            'anullsrc=r=48000:cl=stereo,atrim=0:6[a3];[a1][a2][a3]concat=n=3:v=0:a=1,loudnorm=I=-14:TP=-1.5[a]')
        cmd=['ffmpeg','-y','-v','error','-i',os.path.join(D,'_video.mp4'),'-i',pa,'-i',pb,'-filter_complex',fc,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-shortest',OUT]
    else:
        cmd=['ffmpeg','-y','-v','error','-i',os.path.join(D,'_video.mp4'),'-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-shortest',OUT]
    subprocess.run(cmd,check=True); print('done',OUT)

if __name__=='__main__':
    if len(sys.argv)>3 and sys.argv[3]=='stills':
        for k in (0,8,30,60): end_card(k).convert('RGB').save(os.path.join(D,f'_end{k}.jpg'),quality=85)
        for (s,e,_),im in zip(CAPS,CAP_IMG): im.save(os.path.join(D,f'_cap{s}.png'))
    else: main()
