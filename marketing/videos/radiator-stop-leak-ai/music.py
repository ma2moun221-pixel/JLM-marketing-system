# Original score for the Radiator Stop Leak reel, synthesised in code (no credits, no licence issues).
# 120 BPM (2 s per bar) so the cuts at 6 / 12 / 24 s land on bar lines.
# Sections: 0-6 tension, 6-12 build, 12-16.5 riser into the seal hit, 16.5-24 full groove, 24-end resolve to a final chord.
# Usage: python3 music.py <out.wav> <duration_s> [seal_time_s]
import sys, numpy as np, wave
SR=44100
def note(n): return 440.0*2**((n-69)/12)  # midi -> Hz
def env_adsr(L,a=0.01,d=0.1,s=0.7,r=0.2):
    n=np.arange(L)/SR; e=np.ones(L)*s; A=int(a*SR); D=int(d*SR); R=int(r*SR)
    e[:A]=np.linspace(0,1,max(A,1))[:len(e[:A])]
    e[A:A+D]=np.linspace(1,s,max(D,1))[:len(e[A:A+D])]
    if R>0: e[-R:]*=np.linspace(1,0,R)
    return e
def osc_saw(f,L,det=0.0):
    t=np.arange(L)/SR; out=np.zeros(L)
    for dd in (-det,0,det):
        ph=(t*f*(1+dd))%1.0; out+=2*ph-1
    return out/3
def lowpass(x,cut):
    # one-pole low-pass, cut may be an array
    a=np.exp(-2*np.pi*np.asarray(cut)/SR)*np.ones(len(x)); y=np.zeros(len(x)); prev=0.0
    b=1-a
    for i in range(len(x)): prev=b[i]*x[i]+a[i]*prev; y[i]=prev
    return y
def reverb(x,secs=1.6,mix=0.25,seed=1):
    rng=np.random.default_rng(seed); L=int(secs*SR); ir=rng.standard_normal(L)*np.exp(-np.arange(L)/SR*4.0)
    ir/=np.sqrt((ir**2).sum()); n=len(x)+L; F=1<<(n-1).bit_length()
    w=np.fft.irfft(np.fft.rfft(x,F)*np.fft.rfft(ir,F),F)[:len(x)]
    return x*(1-mix)+w*mix
def main(out,dur,seal):
    N=int(dur*SR); L=np.zeros((N,2)); bar=2.0; beat=0.5; rng=np.random.default_rng(7)
    def put(sig,t,pan=0.0,g=1.0):
        s=int(t*SR); e=min(N,s+len(sig))
        if s>=N or e<=s: return
        L[s:e,0]+=sig[:e-s]*g*(1-pan)*0.5*2**0.5; L[s:e,1]+=sig[:e-s]*g*(1+pan)*0.5*2**0.5
    # chords (A minor): Am F C G ; resolve on C major add9 at the end
    prog=[[57,60,64],[53,57,60],[48,55,60,64],[55,59,62]]
    bass=[45,41,48,43]
    # ---- kick / hats / snare
    def kick():
        T=int(0.35*SR); t=np.arange(T)/SR; f=45+90*np.exp(-t*30)
        return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*9)
    def hat(open_=False):
        T=int((0.18 if open_ else 0.05)*SR); x=rng.standard_normal(T); x=x-lowpass(x,6000)
        return x*np.exp(-np.arange(T)/SR*(18 if open_ else 70))*0.35
    def snare():
        T=int(0.25*SR); t=np.arange(T)/SR; x=rng.standard_normal(T); x=x-lowpass(x,1500)
        return (x*0.5+np.sin(2*np.pi*190*t)*0.5)*np.exp(-t*16)
    def pluck(n,len_=0.35):
        T=int(len_*SR); s=osc_saw(note(n),T,0.003); s=lowpass(s,2600)*np.exp(-np.arange(T)/SR*7)
        return s
    def pad(ns,len_):
        T=int(len_*SR); s=sum(osc_saw(note(n),T,0.006) for n in ns)/len(ns)
        return lowpass(s,1100)*env_adsr(T,0.6,0.3,0.8,0.8)
    def sub(n,len_):
        T=int(len_*SR); t=np.arange(T)/SR; return np.sin(2*np.pi*note(n-12)*t)*env_adsr(T,0.01,0.1,0.8,0.08)
    t_end_groove=24.0
    nb=int(np.ceil(dur/bar))
    for b in range(nb):
        t0=b*bar; ch=prog[b%4]; bn=bass[b%4]
        if t0>=dur-0.01: break
        if t0<24:
            # pad everywhere until the end card (quiet in the intro)
            put(pad(ch,bar+0.6),t0,0,0.16 if t0<6 else 0.22)
        for k in range(4):
            tb=t0+k*beat
            if tb>=24: break
            if tb<6:                      # tension: heartbeat sub + soft ticks
                if k in (0,2): put(sub(bn,0.3),tb,0,0.35)
                put(hat(),tb+0.25,0.3,0.25)
            elif tb<12:                   # build: kick on 1&3, arpeggio
                if k in (0,2): put(kick(),tb,0,0.55)
                put(hat(),tb+0.25,0.3,0.35)
                for j,nn in enumerate([ch[0]+12,ch[1]+12,ch[2]+12,ch[1]+12]):
                    put(pluck(nn,0.25),tb+j*0.125,(-0.4,0.4)[j%2],0.10)
            elif tb<16.5:                 # riser section: 8th-note kicks thinning out before the hit
                if tb<seal-0.3: put(kick(),tb,0,0.45); put(kick(),tb+0.25,0,0.25)
                put(hat(),tb+0.125,0.3,0.25); put(hat(),tb+0.375,-0.3,0.25)
            else:                         # full groove
                put(kick(),tb,0,0.7 if k in (0,2) else 0.45)
                if k in (1,3): put(snare(),tb,0,0.30)
                put(hat(),tb+0.25,0.3,0.32); put(hat(True),tb+0.5-0.001,-0.3,0.08) if k==3 else None
                put(sub(bn,0.45),tb,0,0.5)
                mel=[ch[-1]+12,ch[1]+12,ch[0]+24,ch[1]+12]
                put(pluck(mel[k],0.4),tb,(-0.3,0.3)[k%2],0.14)
    # riser 12 s -> seal
    T=int((seal-12.0)*SR); x=rng.standard_normal(T); cut=np.linspace(300,9000,T)
    r=lowpass(x,cut)*np.linspace(0,1,T)**3*0.13; put(r,12.0,0,1.0)
    tone=np.sin(2*np.pi*np.cumsum(np.linspace(110,440,T))/SR)*np.linspace(0,1,T)**2*0.07; put(tone,12.0,0,1.0)
    # seal impact (musical): low boom + bright chord stab
    T=int(1.5*SR); t=np.arange(T)/SR
    boom=np.sin(2*np.pi*np.cumsum(40+60*np.exp(-t*12))/SR)*np.exp(-t*3)*0.8
    stab=sum(np.sin(2*np.pi*note(n)*t) for n in (69,72,76,81))/4*np.exp(-t*2.5)*0.25
    put(boom+stab,seal,0,1.0)
    # end card: resolve. sustained C add9 pad + soft pluck motif, final hit, ring to the last sample
    t24=24.0; rem=dur-t24
    put(pad([48,55,62,64,67],rem+0.2),t24,0,0.20)
    put(sub(36,rem),t24,0,0.22)
    for j,(nn,tt) in enumerate([(72,0.0),(76,0.5),(79,1.0),(84,1.5),(79,2.5),(76,3.0)]):
        if t24+tt<dur-0.6: put(pluck(nn,0.6),t24+tt,(-0.3,0.3)[j%2],0.14)
    T=int(min(2.5,rem)*SR); t=np.arange(T)/SR
    fin=(np.sin(2*np.pi*np.cumsum(45+70*np.exp(-t*20))/SR)*np.exp(-t*2.2)*0.7
         +sum(np.sin(2*np.pi*note(n)*t) for n in (60,64,67,72,74))/5*np.exp(-t*1.3)*0.3)
    put(fin,dur-T/SR,0,1.0)
    # mix
    L[:,0]=reverb(L[:,0],mix=0.22,seed=1); L[:,1]=reverb(L[:,1],mix=0.22,seed=2)
    L=np.tanh(L*1.2)/np.tanh(1.2)
    L/=np.abs(L).max()+1e-9; L*=0.89
    f=int(0.25*SR); L[-f:]*=np.linspace(1,0,f)[:,None]   # tiny click-free tail only
    pcm=(L*32767).astype('<i2')
    with wave.open(out,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
if __name__=='__main__':
    main(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else 15.17)
