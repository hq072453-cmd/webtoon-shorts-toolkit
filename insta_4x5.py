#!/usr/bin/env python3
"""
webtoon-shorts-toolkit :: insta_4x5.py

Turn webtoon / comic panels of any aspect ratio into clean 1080x1350 (4:5)
Instagram carousel frames.

Layout
------
  background : the panel, cover-cropped to the canvas, blurred, darkened and
               slightly desaturated
  foreground : the whole panel, fitted to the canvas height and centred, so no
               artwork is ever cropped
  separator  : soft drop shadow plus a 1px hairline around the artwork

Usage
-----
  python insta_4x5.py panels/ -o out/
  python insta_4x5.py ep08/01.jpg ep08/02.jpg -o out/
  python insta_4x5.py panels/ -o out/ --preview

  # a taller panel that should fill the frame exactly:
  python insta_4x5.py panels/ -o out/ --fit-height 1.0 --blur 50

Options
-------
  -o, --out DIR        output folder (created if missing)
  --size WxH           canvas size, default 1080x1350
  --blur N             Gaussian blur radius for the background (default 36)
  --brightness F       background brightness multiplier (default 0.50)
  --saturation F       background saturation multiplier (default 0.75)
  --quality N          JPEG quality (default 93)
  --preview            also write preview_grid.jpg (contact sheet)
  --preview-cols N     columns in the contact sheet (default 4)
  --prefix STR         output filename prefix (default: source stem)
"""

import argparse
import os
import re
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SUPPORTED = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")


def natural_key(path):
    """Sort 1, 2, 10 instead of 1, 10, 2."""
    name = os.path.basename(path).lower()
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def collect_inputs(targets):
    """Expand folders into a sorted list of image files."""
    files = []
    for target in targets:
        if os.path.isdir(target):
            for name in sorted(os.listdir(target), key=natural_key):
                if name.lower().endswith(SUPPORTED):
                    files.append(os.path.join(target, name))
        elif os.path.isfile(target):
            files.append(target)
        else:
            raise SystemExit(f"input not found: {target}")
    if not files:
        raise SystemExit("no images found in the given inputs")
    return files


def cover_crop(img, width, height):
    """Resize so the image covers the box, then centre-crop to it."""
    iw, ih = img.size
    scale = max(width / iw, height / ih)
    resized = img.resize((max(width, round(iw * scale)), max(height, round(ih * scale))), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def compose(img, canvas, blur, brightness, saturation, fit_height):
    """Build one 4:5 frame from a single panel."""
    cw, ch = canvas
    rgb = img.convert("RGB")

    background = cover_crop(rgb, cw, ch)
    background = background.filter(ImageFilter.GaussianBlur(blur))
    background = ImageEnhance.Brightness(background).enhance(brightness)
    background = ImageEnhance.Color(background).enhance(saturation)

    # Fit the panel by height, keeping its aspect ratio (never crop the art).
    target_h = max(1, round(ch * fit_height))
    target_w = max(1, round(rgb.width * target_h / rgb.height))
    foreground = rgb.resize((target_w, target_h), Image.LANCZOS)

    x = (cw - target_w) // 2
    y = (ch - target_h) // 2

    # Soft shadow behind the artwork so it lifts off the blurred background.
    if target_w < cw or target_h < ch:
        shadow = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(shadow).rectangle(
            [x - 2, y, x + target_w + 2, y + target_h], fill=140
        )
        shadow = shadow.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.75))
        background = Image.composite(Image.new("RGB", (cw, ch), (0, 0, 0)), background, shadow)

    background.paste(foreground, (x, y))

    # Hairline border keeps dark artwork from bleeding into a dark background.
    draw = ImageDraw.Draw(background)
    if 0 < x < cw and 0 < y < ch:
        draw.rectangle([x - 1, y - 1, x + target_w, y + target_h], outline=(0, 0, 0), width=1)

    return background


def preview_grid(images, out_path, cols=4, cell_w=300):
    """Contact sheet of the generated frames, labelled by filename."""
    if not images:
        return None
    first = Image.open(images[0])
    cell_h = round(cell_w * first.height / first.width)
    label_h = 26
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * (cell_h + label_h)), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=16)
    except TypeError:  # Pillow < 10
        font = ImageFont.load_default()

    for index, path in enumerate(images):
        thumb = Image.open(path).convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
        col, row = index % cols, index // cols
        px, py = col * cell_w, row * (cell_h + label_h)
        sheet.paste(thumb, (px, py))
        draw.text((px + 6, py + cell_h + 5), os.path.basename(path), fill=(235, 235, 235), font=font)

    sheet.save(out_path, "JPEG", quality=92, optimize=True)
    return sheet.size


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert webtoon panels to 1080x1350 (4:5).")
    parser.add_argument("inputs", nargs="+", help="image files and/or folders")
    parser.add_argument("-o", "--out", required=True, help="output folder")
    parser.add_argument("--size", default="1080x1350", help="canvas size, WxH (default 1080x1350)")
    parser.add_argument("--blur", type=int, default=36)
    parser.add_argument("--brightness", type=float, default=0.50)
    parser.add_argument("--saturation", type=float, default=0.75)
    parser.add_argument("--quality", type=int, default=93)
    parser.add_argument("--fit-height", type=float, default=1.0,
                        help="fraction of the canvas height the panel fills (default 1.0)")
    parser.add_argument("--preview", action="store_true", help="write preview_grid.jpg")
    parser.add_argument("--preview-cols", type=int, default=4)
    parser.add_argument("--prefix", default=None, help="output filename prefix")
    args = parser.parse_args(argv)

    try:
        cw, ch = (int(v) for v in args.size.lower().split("x"))
    except ValueError:
        raise SystemExit("--size must look like 1080x1350")

    os.makedirs(args.out, exist_ok=True)
    sources = collect_inputs(args.inputs)
    written = []

    for index, src in enumerate(sources, 1):
        img = Image.open(src)
        frame = compose(img, (cw, ch), args.blur, args.brightness, args.saturation, args.fit_height)
        prefix = args.prefix or os.path.splitext(os.path.basename(src))[0]
        name = f"{index:02d}_{prefix}.jpg" if len(sources) > 1 else f"{prefix}.jpg"
        dst = os.path.join(args.out, name)
        frame.save(dst, "JPEG", quality=args.quality, optimize=True, subsampling=0)
        written.append(dst)
        print(f"{os.path.basename(src):40s} {img.size[0]}x{img.size[1]} -> {frame.size[0]}x{frame.size[1]}  {dst}")

    if args.preview:
        grid_path = os.path.join(args.out, "preview_grid.jpg")
        size = preview_grid(written, grid_path, cols=args.preview_cols)
        print(f"preview: {grid_path} {size[0]}x{size[1]}")

    print(f"done: {len(written)} frame(s) in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
