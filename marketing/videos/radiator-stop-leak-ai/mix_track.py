# Put the client-supplied track (product-launch, 115 BPM) under the reel so it runs to the very end:
#  part A = track 33.60 s ->  (breakdown, then its drop at 50.10 s lands on the hero cut at 16.5 s)
#  part B = the track's own ending, 30 bars later, so the last hit + tail finish exactly at 29.0 s.
# Usage: python3 mix_track.py <video_noaudio_or_any.mp4> <track.mp3> <sfx.wav> <ambience.mp4> <out.mp4>
import sys, subprocess
v,trk,sfx,amb,out=sys.argv[1:6]
DUR=29.0; OA=33.60; BAR=2.0875; OB=OA+30*BAR   # 96.225
XT=round(50.10+3*BAR-OA,3)                       # switch on a bar line at video 22.76 s
F='aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo'
fc=(f'[1:a]{F},atrim={OA}:{OA+XT+0.05},asetpts=PTS-STARTPTS[ma];'
    f'[1:a]{F},atrim={OB+XT}:{OB+DUR},asetpts=PTS-STARTPTS[mb];'
    f'[ma][mb]acrossfade=d=0.05:c1=tri:c2=tri,volume=0.7,apad,atrim=0:{DUR}[m];'
    f'[2:a]{F}[s];[3:a]{F},atrim=0:6,asetpts=PTS-STARTPTS,lowpass=f=300,volume=0.25,afade=t=out:st=5.6:d=0.4,apad[a];'
    f'[m][s][a]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[o]')
subprocess.run(['ffmpeg','-y','-v','error','-i',v,'-i',trk,'-i',sfx,'-i',amb,'-filter_complex',fc,'-map','0:v','-map','[o]',
    '-c:v','copy','-c:a','aac','-b:a','192k','-t',str(DUR),out],check=True)
print('done',out)
