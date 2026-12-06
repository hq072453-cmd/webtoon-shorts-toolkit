# webtoon-shorts-toolkit

Two command-line tools that turn webtoon / comic panels into platform-ready social formats:

| Script | What it makes | Why it exists |
| --- | --- | --- |
| `insta_4x5.py` | 1080×1350 (4:5) Instagram carousel frames | Vertical panels do not fit a feed post; cropping loses the art, plain padding looks cheap |
| `shorts_safe.py` | 1080×1920 Shorts / Reels / TikTok video | The app UI covers the top, bottom and right of the frame; a naive 9:16 scale hides the artwork behind captions and buttons |

Both are built to run a **daily series** end to end: a 10-panel episode becomes an
Instagram carousel and a Shorts video with two commands, no manual layout work and no
design review per episode.

![4:5 output](examples/preview_4x5.jpg)

---

## 1. `insta_4x5.py` — Instagram 4:5 frames

Takes panels of **any** aspect ratio and produces a 1080×1350 frame:

* **background** — the same panel, cover-cropped to the canvas, Gaussian-blurred,
  darkened and slightly desaturated, so the frame never has empty bars;
* **foreground** — the whole panel, fitted to the canvas height and centred, so
  **no artwork is cropped**;
* **separator** — a soft drop shadow and a 1px hairline so dark art stays distinct
  from a dark background.

```bash
python insta_4x5.py panels/ -o out/
python insta_4x5.py ep08/01.jpg ep08/02.jpg -o out/ --preview
python insta_4x5.py panels/ -o out/ --size 1080x1350 --blur 40 --brightness 0.45
```

```
01.jpg   1152x2048 -> 1080x1350  out/01_01.jpg
02.jpg   1152x2048 -> 1080x1350  out/02_02.jpg
03.jpg   1152x2048 -> 1080x1350  out/03_03.jpg
preview: out/preview_grid.jpg 1200x401
```

Options: `--size`, `--blur`, `--brightness`, `--saturation`, `--quality`,
`--fit-height`, `--preview`, `--preview-cols`, `--prefix`.
Folders are read in natural order (`2` before `10`), so a numbered panel folder
uploads to Instagram in the intended sequence.

## 2. `shorts_safe.py` — Shorts / Reels with a UI-safe area

The clip is **not** blown up and cropped. It is scaled to fit a safe box inside
1080×1920, and a blurred, darkened copy of the same frame fills the rest.
Audio passes through (`-map 0:a?`), phone rotation metadata is handled by ffmpeg,
and the result is H.264 / yuv420p / faststart — ready to upload.

```bash
python shorts_safe.py clips/ -o out/
python shorts_safe.py ep08.mp4 -o out/ --crf 18
python shorts_safe.py ep08.mp4 -o out/ --safe-bottom 400 --dry-run
```

Default safe box, measured against the current Shorts / Reels UI:

```
canvas      1080 x 1920
top           130 px    (back arrow / title)
bottom        360 px    (caption, audio row, progress bar)
left           80 px
right         196 px    (like / comment / share rail)
```

![safe area](examples/shorts_safe_area.jpg)

Anything that must stay visible — faces, speech bubbles, subtitles — should sit
inside the green box. The blurred margin absorbs the remaining space.

## Install

```bash
python3 -m pip install -r requirements.txt
```

* `insta_4x5.py` needs Pillow only.
* `shorts_safe.py` needs `ffmpeg` on `PATH`; if it is not installed,
  `imageio-ffmpeg`'s bundled binary is used instead.

Python 3.9+.

## Project structure

```
webtoon-shorts-toolkit/
├── insta_4x5.py          # 4:5 carousel converter (Pillow)
├── shorts_safe.py        # 1080x1920 safe-area converter (FFmpeg)
├── requirements.txt
├── LICENSE
└── examples/
    ├── preview_4x5.jpg       # three panels after conversion
    └── shorts_safe_area.jpg  # output frame with the safe box drawn on top
```

## Notes

* **Fonts** are not needed by these two scripts. The example art is generated
  procedurally, so the repo runs with no bundled assets.
* **Batching**: point a script at a folder and it processes every supported file
  (`jpg/png/webp/bmp/tif` or `mp4/mov/m4v/webm/mkv/avi`).
* **Speed**: the 4:5 pass is a few hundred milliseconds per panel; the video pass
  runs at roughly real time on a laptop CPU with `--preset veryfast`.
* **Tuning the look**: `--brightness`/`--saturation` control how loud the blurred
  background is. Lower values suit dark, moody art; higher values suit bright,
  colourful art.

## License

MIT — see [LICENSE](LICENSE).
