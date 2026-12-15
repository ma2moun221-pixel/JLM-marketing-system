# ProductionCrate asset library

Free editing assets from [ProductionCrate / FootageCrate](https://www.productioncrate.com/), kept here so they can be reused across JLM and UMT videos.

- `transitions/`: the asset files (ProRes 4444 with alpha).
- `index.csv`: one row per asset: source link, resolution, duration, how to apply it, cut point, best use, whether an HD re-download is needed, license note, and download date.
- `previews/demo_transitions_9x16.mp4`: a 9:16 test of every transition between placeholder scenes.
- `build_demo.sh`: rebuilds the preview with ffmpeg (`./build_demo.sh`).

## How the assets are applied
- `matte_reveal`: the next clip shows through the asset's alpha; the asset's own colour is not shown. Fully covered at the end.
- `overlay`: the asset plays on top; the cut to the next clip happens at `cut_point_s`, when the asset covers the frame.
- 16:9 assets are fitted to 9:16 by scaling to 1920 px high and cropping the centre.

## Rules
- Only assets downloaded with the free plan (no "Pro" star). The site FAQ (checked 2026-12-15) says Free and Pro licenses both allow commercial use, including social media. Read the Terms of Use before paid ads.
- The free plan has a download limit. Download **HD** only: LQ (480×270) is too small for Reels, and 4K files are large.
- Do not place effects over or around the servFaces logo or packaging.
- Add a row to `index.csv` for every new asset.
