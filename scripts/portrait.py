"""Sample the private 3:4 portrait locally. Only the quantized matrix is distributable."""

import argparse
from pathlib import Path

from terminal import ROOT

MATRIX = ROOT / "data/portrait.txt"
RAMP = ".123456789ABCDE"
# Silhouette traced against a 576 x 768 reference. Cut the hair with a local
# luminance threshold inside a slightly generous polygon to retain loose curls.
OUTLINE = (
    (175, 217), (183, 200), (194, 188), (202, 177), (220, 169), (233, 154),
    (252, 150), (264, 141), (283, 143), (301, 139), (322, 145), (338, 154),
    (358, 163), (368, 176), (380, 180), (391, 202), (396, 222), (404, 253),
    (401, 271), (391, 284), (400, 290), (404, 303), (403, 323), (398, 341),
    (390, 350), (378, 355), (375, 375), (376, 405), (388, 427), (401, 453),
    (434, 468), (469, 485), (496, 499), (518, 522), (535, 569), (68, 569),
    (89, 527), (101, 511), (126, 490), (147, 478), (180, 472), (224, 460),
    (245, 439), (244, 430), (222, 408), (210, 383), (203, 377), (200, 364),
    (197, 347), (189, 339), (181, 309), (192, 299), (180, 281), (175, 251),
)


def sample(path):
    from PIL import Image, ImageDraw, ImageFilter, ImageOps

    with Image.open(path) as original:
        source = ImageOps.exif_transpose(original).convert("L")
    if abs(source.width / source.height - .75) > .01:
        raise ValueError("The silhouette is calibrated to the supplied 3:4 headshot")
    source = source.resize((1152, 1536), Image.Resampling.LANCZOS)
    mask = Image.new("L", source.size)
    ImageDraw.Draw(mask).polygon([(x * 2, y * 2) for x, y in OUTLINE], fill=255)
    bounds = (224, 266, 936, 1058)
    grid = (106, 118)
    gray = source.crop(bounds).resize(grid, Image.Resampling.LANCZOS)
    mask = mask.crop(bounds).resize(grid, Image.Resampling.LANCZOS)
    average = gray.filter(ImageFilter.GaussianBlur(4.5))
    rows = []
    for y in range(gray.height):
        row = []
        for x in range(gray.width):
            tone = gray.getpixel((x, y))
            near_hair = y < 21 or (y < 47 and (x < 24 or x > 79))
            if mask.getpixel((x, y)) < 111 or (near_hair and tone > 161):
                row.append(".")
                continue
            # A local contrast pass keeps dark hair detail and glasses distinct.
            level = (tone / 242) ** .73 * 12.9 + (tone - average.getpixel((x, y))) / 28
            if y > 91:
                level *= 1 - (y - 91) / 65
            row.append(RAMP[min(14, max(1, round(level)))])
        rows.append("".join(row))
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="private 72.jpg or equivalent supplied PNG")
    args = parser.parse_args()
    MATRIX.write_text(sample(args.source), encoding="ascii", newline="\n")
