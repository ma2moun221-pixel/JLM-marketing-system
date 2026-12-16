# Re-mix the reel's audio with JLM's official music under the SFX.
# Usage: python3 mix_music.py <video.mp4> <music.wav> <sfx.wav> <ambience.mp4> <out.mp4>
import sys, subprocess
v,mus,sfx,amb,out=sys.argv[1:6]
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v],capture_output=True,text=True).stdout)
md=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',mus],capture_output=True,text=True).stdout)
F='aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo'
fc=(f'[1:a]{F},atrim=0:{dur},volume=0.55,afade=t=in:d=0.15,afade=t=out:st={min(md,dur)-1.2:.2f}:d=1.2,apad[m];'
    f'[2:a]{F},volume=1.0[s];'
    f'[3:a]{F},atrim=0:6,asetpts=PTS-STARTPTS,volume=0.25,afade=t=out:st=5.6:d=0.4,apad[a];'
    f'[m][s][a]amix=inputs=3:normalize=0:duration=first,atrim=0:{dur},loudnorm=I=-14:TP=-1.5[o]')
subprocess.run(['ffmpeg','-y','-v','error','-i',v,'-i',mus,'-i',sfx,'-i',amb,'-filter_complex',fc,'-map','0:v','-map','[o]',
    '-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{dur}',out],check=True)
print('done',out)
