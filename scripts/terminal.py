"""Shared vector primitives for the terminal panels. All measurements are SVG units."""

from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MONO = "Consolas,'Liberation Mono','Courier New',monospace"
THEMES = json.loads((ROOT / "config/themes.json").read_text(encoding="utf-8"))
BRANDS = json.loads((ROOT / "scripts/brand-paths.json").read_text(encoding="utf-8"))

# Five bits per line, ordered top to bottom. Each bit is one square LED.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (15, 16, 16, 16, 16, 16, 15), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (15, 16, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (31, 4, 4, 4, 4, 4, 31), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 25, 21, 19, 19, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 10, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10), "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (30, 1, 1, 14, 16, 16, 31), "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 16, 30, 1, 1, 30),
    "6": (14, 16, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 1, 14),
    "×": (0, 17, 10, 4, 10, 17, 0), ".": (0, 0, 0, 0, 0, 6, 6),
    ",": (0, 0, 0, 0, 0, 4, 8), "%": (25, 25, 2, 4, 8, 19, 19),
    "-": (0, 0, 0, 31, 0, 0, 0), " ": (0,) * 7,
}


def ink(color):
    return color if color.startswith("#") else f"var(--{color})"


def label(x, y, value, size=18, color="text", anchor="start", bold=False):
    weight = ' font-weight="700"' if bold else ""
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{ink(color)}" '
            f'text-anchor="{anchor}"{weight}>{escape(str(value))}</text>')


def pixel_coords(value):
    for index, char in enumerate(str(value).upper()):
        for row, bits in enumerate(FONT[char]):
            for col in range(5):
                if bits & (16 >> col):
                    yield index * 6 + col, row


def pixels(x, y, value, pitch, color="accent"):
    path = "".join(f"M{col} {row}h.82v.82h-.82Z" for col, row in pixel_coords(value))
    return f'<path transform="translate({x:g} {y:g}) scale({pitch:g})" d="{path}" fill="{ink(color)}"/>'


def reveal(content, delay=0, duration=.6):
    # Native SVG animations leave their base content visible in a static renderer.
    return (f'<g>{content}<animate attributeName="opacity" values="0.03;0.03;1" '
            f'keyTimes="0;{max(delay, .001) / (delay + duration):.6f};1" '
            f'dur="{delay + duration:g}s" fill="freeze" calcMode="spline" '
            'keySplines="0 0 1 1;.2 .65 .3 1"/></g>')


def mark(name, x, y, size, color):
    brand = BRANDS[name]
    return (f'<path transform="translate({x:g} {y:g}) scale({size / brand["size"]:.7f})" '
            f'fill="{ink(color)}" d="{brand["path"]}"/>')


def document(width, height, theme, title, body, definitions="", bordered=True):
    variables = "".join(f"--{key}:{value};" for key, value in theme.items() if isinstance(value, str))
    frame = ""
    if bordered:
        frame = (f'<rect x=".7" y=".7" width="{width - 1.4:g}" height="{height - 1.4:g}" '
                 'rx="12" fill="var(--bg)" stroke="var(--border)" stroke-width="1.4"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
<title id="title">{escape(title)}</title>
<style>svg{{{variables}font-family:{MONO}}} @media(prefers-reduced-motion:reduce){{.ambient{{display:none}}}}</style>
<defs>{definitions}</defs>
{frame}
{body}
</svg>
"""


def panel(theme, mobile, section, command, rendered):
    width, left = (480, 22) if mobile else (1000, 32)
    body, height = rendered
    cursor = f'<rect x="{left}" y="25" width="11" height="11" fill="var(--bright)"/>'
    heading = label(left + 24, 38, section, 22, "text", bold=True)
    command_label = label(width - left, 37, command, 15 if mobile else 18, "dim", "end")
    rule = f'<path d="M{left} 56H{width - left}" stroke="var(--border)"/>'
    return document(width, 88 + height, theme, section + " — " + command,
                    f'{cursor}{heading}{command_label}{rule}\n<g transform="translate(0 68)">{body}</g>')
