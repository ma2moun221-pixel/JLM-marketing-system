# JLM AIRCO Foam Cleaner — reel from «منظف روائح.mp4» (2026-12-16), 34 s, 1080×1920

Clean / Minimal + Kinetic hook + Fast-Paced punch-ins, made with Python/OpenCV/PIL (no After Effects).
Captions sit in the lower part of the screen (≈ 80 % height) as the user asked.

```bash
# needs a checkout of claude/video-editing-montage-skills-8ekh6e (shared edit_v3 / oct28 pieces):
export JLM_ROOT=/path/to/that/checkout
# the ProductionCrate transitions (branch claude/optimistic-ramanujan-nkfikj, media-library/productioncrate/transitions)
# go in assets/transitions/
python3 scripts/edit.py --src "src/منظف روائح.mp4" --out out/jlm_airco_foam_cleaner.mp4 --music launch.mp3
```

- Intro drop → hook «ريحة غريبة / بالسيارة؟» over the AC panel; Glitch RGB drives an RGB-split cut to the driver.
- Square-slide matte (car → presenter, product → banner), scale-wipe matte (presenter → foam in the vent).
- Karaoke captions, three icon pairs (clock → check, mould → AC fan, odour → foam spray), product tag.
- CTA end card over the blurred banner shot (logo, AIRCO Foam Cleaner, jlmstore.com pill, «تسوّق الآن», delivery).
- Voice untouched, ticks ≈ −40 dBFS, transition sounds at 30 %, music −21 dB + ducked, −14 LUFS.
Output: /mnt/project-files/jlm/videos/airco-foam-cleaner-dec16/ (project files).
