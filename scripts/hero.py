"""Violet LED scan-in, built from a quantized silhouette and bitmap letters."""

from collections import defaultdict
from random import Random

from portrait import MATRIX, RAMP
from terminal import document, label, pixel_coords, reveal


def face(theme, mobile):
    rows = MATRIX.read_text(encoding="ascii").splitlines()
    if len(rows) != 118 or any(len(row) != 106 for row in rows):
        raise ValueError("Expected a 106 × 118 portrait matrix")
    rng = Random(72)
    groups = defaultdict(list)
    for y, row in enumerate(rows):
        for x, token in enumerate(row):
            if token == ".":
                continue
            phase = min(10, int(5 * y / len(rows) + 6 * rng.random()))
            tone = RAMP.index(token) - 1
            groups[phase, tone].append(f"M{x} {y}h.86v.86h-.86Z")
    ox, oy, pitch = (139, 24, 1.9) if mobile else (20, 20, 2.72)
    rendered = []
    for (phase, tone), commands in sorted(groups.items()):
        color = theme["portrait"][tone]
        path = f'<path fill="{color}" d="{"".join(commands)}"/>'
        rendered.append(reveal(path, .07 + phase * .105, .63))
    return f'<g transform="translate({ox} {oy}) scale({pitch})">{"".join(rendered)}</g>'


def wordmark(name, x, y, pitch):
    groups = defaultdict(list)
    rng = Random(13)
    for col, row in pixel_coords(name):
        stage = int(col / (len(name) * 6) * 7 + rng.random() * 4)
        color = rng.choices(["bright", "accent", "hot"], weights=(4, 6, 2))[0]
        groups[stage, color].append(f"M{col} {row}h.84v.84h-.84Z")
    letters = []
    for (stage, color), path in sorted(groups.items()):
        shape = f'<path fill="var(--{color})" d="{"".join(path)}"/>'
        letters.append(reveal(shape, .67 + .082 * stage, .59))
    return f'<g transform="translate({x} {y}) scale({pitch})">{"".join(letters)}</g>'


def hero(profile, mobile, theme):
    width, height = (480, 498) if mobile else (1000, 364)
    name = profile["mobile_name" if mobile else "desktop_name"]
    pitch = 10.6 if mobile else 10.4
    text_x = (width - (6 * len(name) - 1) * pitch) / 2 if mobile else 345
    top = 265 if mobile else 77
    x, anchor = (240, "middle") if mobile else (345, "start")
    first, second = profile["tagline"].split(" that ", 1)
    details = []
    if mobile:
        details.append(label(x, 369, profile["name"].upper(), 19, "text", anchor, True))
        details.append(label(x, 402, first, 18, "subtle", anchor))
        details.append(label(x, 426, "that " + second, 18, "subtle", anchor))
        details.append(label(x, 467, f'{profile["location"]}  /  {profile["wins"]}× Hackathon Winner',
                             17, "bright", anchor, True))
    else:
        details.append(label(x, 195, profile["name"].upper(), 24, "text", anchor, True))
        details.append(label(x, 237, first, 23))
        details.append(label(x, 266, "that " + second, 23))
        details.append(label(x, 321, profile["location"], 20, "subtle"))
        details.append(label(x + 212, 321, f'{profile["wins"]}× Hackathon Winner', 20, "bright", bold=True))
        details.append('<path d="M530 304v20" stroke="var(--border)" stroke-width="2"/>')
    marks = []
    rng = Random(44)
    for _ in range(63):
        cx, cy = rng.randrange(20, 450 if mobile else 316), rng.randrange(24, 245 if mobile else 334)
        size = rng.choice((2, 3, 4))
        marks.append(f'<rect x="{cx}" y="{cy}" width="{size}" height="{size}" fill="var(--mid)" opacity="{rng.uniform(.12, .55):.2f}"/>')
    center = 240 if mobile else 164
    body = [f'<ellipse cx="{center}" cy="{143 if mobile else 201}" rx="{185 if mobile else 199}" ry="185" fill="url(#aura)"/>',
            "".join(marks), face(theme, mobile)]
    if mobile:
        body.append(label(22, 38, "AI / IoT", 16, "accent", bold=True))
        body.append(label(458, 38, "PRODUCT", 15, "dim", "end"))
        body.append(label(458, 58, "ENGINEERING", 15, "dim", "end"))
    else:
        body.extend([label(x, 45, "AI / IoT / PRODUCT ENGINEERING", 18, "accent", bold=True),
                     label(963, 45, "@" + profile["username"], 17, "dim", "end")])
    body.append(wordmark(name, text_x, top, pitch))
    # A single low-amplitude pass across the lit word after the reveal.
    for column, char in enumerate(name):
        start = 2.6 + 1.45 * column / len(name)
        coords = "".join(f"M{x} {y}h.84v.84h-.84Z" for x, y in pixel_coords(char))
        body.append(
            f'<path class="ambient" transform="translate({text_x + column * pitch * 6:g} {top}) scale({pitch})" '
            f'd="{coords}" fill="var(--hot)" opacity="0"><animate attributeName="opacity" '
            f'values="0;.23;0" begin="{start:.3f}s" dur="1.6s" fill="freeze"/></path>'
        )
    body.append(reveal("".join(details), 1.47, .6))
    cx, cy = (330, 356) if mobile else (548, 178)
    body.append(reveal(f'<rect class="ambient" x="{cx}" y="{cy}" width="9" height="16" fill="var(--bright)">'
                       '<animate attributeName="opacity" values="1;1;.18;1;1" keyTimes="0;.42;.5;.58;1" '
                       'dur="4.8s" repeatCount="indefinite"/></rect>', 1.98, .5))
    defs = """<radialGradient id="aura">
      <stop stop-color="var(--mid)" stop-opacity=".26"/>
      <stop offset="1" stop-color="var(--mid)" stop-opacity="0"/>
    </radialGradient>"""
    return document(width, height, theme, profile["name"] + " · " + profile["tagline"], "\n".join(body), defs)
