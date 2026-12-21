# Client track #2 (jonasblakewood "product music", 120 BPM, 8 s phrases from 2.0 s) under the 26 s reel:
#  part A from 44.5 s: its breakdown (48.5-58) sits under pour + pipe, the drop at 58.0 s lands on the hero cut (13.5 s)
#  part B 31 bars later (offset +62 s): switch at 18.0 s, the track's own ending (128.5 s) arrives at 22.0 s and
#  fades out naturally by the last frame.
# Usage: python3 mix_track2.py <video.mp4> <track.mp3> <sfx.wav> <ambience.mp4> <out.mp4>
import sys, subprocess
v, trk, sfx, amb, out = sys.argv[1:6]
DUR = 26.0; OA = 44.5; OB = OA + 62.0; XT = 18.0
F = 'aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo'
fc = (f'[1:a]{F},atrim={OA}:{OA+XT+0.05},asetpts=PTS-STARTPTS[ma];'
      f'[1:a]{F},atrim={OB+XT}:{OB+DUR},asetpts=PTS-STARTPTS[mb];'
      f'[ma][mb]acrossfade=d=0.05:c1=tri:c2=tri,afade=t=in:d=0.3,afade=t=out:st={DUR-0.4}:d=0.4,volume=0.7,apad,atrim=0:{DUR}[m];'
      f'[2:a]{F}[s];[3:a]{F},atrim=0:3,asetpts=PTS-STARTPTS,lowpass=f=300,volume=0.25,afade=t=out:st=2.6:d=0.4,apad[a];'
      f'[m][s][a]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[o]')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', v, '-i', trk, '-i', sfx, '-i', amb, '-filter_complex', fc, '-map', '0:v', '-map', '[o]',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', str(DUR), out], check=True)
print('done', out)
