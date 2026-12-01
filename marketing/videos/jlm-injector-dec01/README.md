# JLM Injector Cleaner — reel (WhatsApp clip 2026-11-18 11.40.52), 24.8 s, 1080×1920

Usual JLM look: Clean / Minimal + Kinetic hook, made with Python/OpenCV/PIL (no After Effects).

```bash
python3 scripts/cut.py src/raw.mp4 build/cut.mov          # jump-cut: silent gaps 3.5–5.0 s and 12.9–14.0 s removed
python3 scripts/edit.py --src build/cut.mov --out out/jlm_injector_cleaner.mp4 [--music track.mp3] [--stills 1,5]
```

- Intro: yellow JLM drop falls on charcoal, ripple opens the picture.
- Hook: «يكفي!» slam + shake → «الوقود غالي» → «ليش تخلّي سيارتك / تصرف أكثر؟», fuel → gauge icon pair.
- «هذا هو البخاخ» chip on the injector close-up; karaoke captions; 5 linked icon pairs (new icons: mist, gauge_hi, cart, chat).
- Product shot: push-in on the can + «JLM Injector Cleaner» tag.
- The source's black end screen (spoken CTA) is replaced by an animated CTA card: logo, product name,
  «اطلب المنتج الآن / من خلال الموقع الإلكتروني», www.jlmstore.com pill, «تسوّق الآن» button tapped by a cursor,
  delivery row with truck, «أو تواصل معنا مباشرة». Hold 1.5 s.
- Audio: voice untouched, ≈ −40 dBFS ticks, placeholder 118 BPM bed ducked under the voice (or `--music`), −14 LUFS.
