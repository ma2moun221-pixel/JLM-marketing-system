#!/bin/bash
set -e
# Usage: ./build_demo.sh   (run from this folder; needs ffmpeg)
LIB="$(cd "$(dirname "$0")" && pwd)"
SQ4K=$LIB/transitions/matte_square_slide_4K.mov
SCALE=$LIB/transitions/matte_scale_wipe_LQ.mov
LINES=$LIB/transitions/mograph_lines_17_LQ.mov
GLITCH=$LIB/transitions/glitch_rgb_LQ.mov
WORK=$(mktemp -d); cd "$WORK"
trap 'cp -f "$WORK/demo_transitions_9x16.mp4" "$LIB/previews/" 2>/dev/null; rm -rf "$WORK"' EXIT
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
ENC="-c:v libx264 -pix_fmt yuv420p -preset veryfast -crf 18 -r 30 -an"
# scenes: animated gradient + label, 8s each
i=0
for spec in "A:0x1b2a4a:0x3a7bd5" "B:0x4a1b1b:0xd5803a" "C:0x123d2b:0x3ad59a" "D:0x3b1b4a:0xa83ad5" "E:0x202020:0xd5c93a"; do
  IFS=: read L c0 c1 <<< "$spec"
  ffmpeg -v error -y -f lavfi -i "gradients=s=1080x1920:r=30:c0=$c0:c1=$c1:speed=0.02:d=8" \
    -vf "drawtext=fontfile=$F:text='SCENE $L':fontsize=150:fontcolor=white:x=(w-tw)/2:y=(h-th)/2:box=1:boxcolor=black@0.25:boxborderw=40" $ENC sc_$L.mp4
done
fit="scale=-2:1920:flags=lanczos,crop=1080:1920"
# matte reveal: A under, B revealed through matte alpha
matte () { # A B matte out dur
  ffmpeg -v error -y -i $1 -i $2 -i "$3" -filter_complex \
   "[2:v]$fit,format=yuva444p,alphaextract,format=gray[m];[1:v]trim=0:$5,setpts=PTS-STARTPTS[b];[b][m]alphamerge[bm];[0:v]trim=0:$5,setpts=PTS-STARTPTS[a];[a][bm]overlay=shortest=1,format=yuv420p" $ENC -t $5 $4
}
# overlay transition: A until cut, B after, asset on top
over () { # A B asset out cut dur
  ffmpeg -v error -y -i $1 -i $2 -i "$3" -filter_complex \
   "[0:v]trim=0:$5,setpts=PTS-STARTPTS[a];[1:v]trim=0:$(python3 -c "print($6-$5)"),setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[ab];[2:v]$fit,format=yuva420p[o];[ab][o]overlay=eof_action=pass,format=yuv420p" $ENC -t $6 $4
}
ffmpeg -v error -y -i sc_A.mp4 -t 1.5 $ENC s1.mp4
matte sc_A.mp4 sc_B.mp4 "$SQ4K" t1.mp4 2.6
ffmpeg -v error -y -ss 2.6 -i sc_B.mp4 -t 1.2 $ENC s2.mp4
matte sc_B.mp4 sc_C.mp4 "$SCALE" t2.mp4 2.033
ffmpeg -v error -y -ss 2.0 -i sc_C.mp4 -t 1.2 $ENC s3.mp4
over sc_C.mp4 sc_D.mp4 "$LINES" t3.mp4 1.4 2.93
ffmpeg -v error -y -ss 1.6 -i sc_D.mp4 -t 1.2 $ENC s4.mp4
over sc_D.mp4 sc_E.mp4 "$GLITCH" t4.mp4 0.2 0.9
ffmpeg -v error -y -ss 0.8 -i sc_E.mp4 -t 1.5 $ENC s5.mp4
printf "file '%s'\n" s1.mp4 t1.mp4 s2.mp4 t2.mp4 s3.mp4 t3.mp4 s4.mp4 t4.mp4 s5.mp4 > list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy demo_raw.mp4
# add labels naming each transition
ffmpeg -v error -y -i demo_raw.mp4 -vf "drawtext=fontfile=$F:fontsize=48:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=20:x=(w-tw)/2:y=h-260:text='1  Square Slide (4K)':enable='between(t,1.5,4.1)',drawtext=fontfile=$F:fontsize=48:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=20:x=(w-tw)/2:y=h-260:text='2  Scale Wipe (LQ)':enable='between(t,5.3,7.33)',drawtext=fontfile=$F:fontsize=48:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=20:x=(w-tw)/2:y=h-260:text='3  Mograph Lines 17 (LQ)':enable='between(t,8.53,11.46)',drawtext=fontfile=$F:fontsize=48:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=20:x=(w-tw)/2:y=h-260:text='4  Glitch RGB (LQ)':enable='between(t,12.66,13.56)'" $ENC demo_transitions_9x16.mp4
ffprobe -v error -show_entries format=duration,size -of compact=p=0 demo_transitions_9x16.mp4
