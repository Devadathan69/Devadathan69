"""Render public GitHub measurements as small, independently animated LED panels."""

from calendar import month_abbr
from collections import Counter
from datetime import date, timedelta
from math import floor

from terminal import label, pixels, reveal


def dimensions(mobile):
    """Return the left inset and usable width inside a terminal panel."""
    return (22, 436) if mobile else (32, 936)


def period(days):
    first = date.fromisoformat(days[0][0])
    last = date.fromisoformat(days[-1][0])
    return f"{first:%d %b %Y} – {last:%d %b %Y} UTC"


def squares(x, y, columns, rows, pitch, color):
    """A single path for a rectangular group of square LEDs."""
    path = "".join(f"M{col} {row}h.8v.8h-.8Z" for col in range(columns) for row in range(rows))
    return (f'<path transform="translate({x:.2f} {y:.2f}) scale({pitch:.3f})" '
            f'fill="{color}" d="{path}"/>')


def counters(items, mobile, theme):
    left, width = dimensions(mobile)
    cols = 2 if mobile and len(items) == 4 else len(items)
    step = width / cols
    parts = []
    for index, (name, number) in enumerate(items):
        row, col = divmod(index, cols)
        center = left + (col + .5) * step
        top = 5 + (74 * row)
        display = str(number)
        glyph_width = 6 * len(display) - 1
        pitch = min(4.3 if mobile else 5.2, (step - 16) / glyph_width)
        x = center - glyph_width * pitch / 2
        value = pixels(x, top, display, pitch, "hot" if col == 0 else "accent")
        parts.append(reveal(value, .08 * index))
        parts.append(label(center, top + (53 if mobile else 61), name,
                           16 if mobile else 19, "subtle", "middle"))
        if col:
            x = left + col * step
            parts.append(f'<path d="M{x:g} {top}v{54 if mobile else 62}" stroke="{theme["border"]}"/>')
    return "".join(parts)


def stats(data, mobile, theme):
    days = data["days"]
    left, width = dimensions(mobile)
    metrics = (
        ("Commits", data["commits"]),
        ("Pull requests", data["pull_requests"]),
        ("Issues", data["issues"]),
        ("Public repos now", data["repositories"]),
    )
    parts = [counters(metrics, mobile, theme)]
    parts.append(label(left, 166 if mobile else 100, "Contributions by month", 18, "text", bold=True))
    if mobile:
        parts.append(label(left, 190, period(days), 16, "subtle"))
    else:
        parts.append(label(left + width, 100, period(days), 17, "subtle", "end"))

    # First and last months include only the dates in the reported window.
    totals = Counter()
    for stamp, count, _ in days:
        totals[stamp[:7]] += count
    peak = max(totals.values()) or 1
    step = width / len(totals)
    pitch, columns = (7, 3) if mobile else (7, 6)
    baseline = 296 if mobile else 202
    for index, (month, count) in enumerate(totals.items()):
        center = left + (index + .5) * step
        x = center - (columns - .2) * pitch / 2
        parts.append(squares(x, baseline - 10 * pitch, columns, 10, pitch, theme["off"]))
        # Light a fraction of the top row when a month falls between full rows.
        lit = max(1, floor(10 * columns * count / peak + .5)) if count else 0
        for level, first in enumerate(range(0, lit, columns)):
            n = min(columns, lit - first)
            color = theme["bright"] if first + n == lit else theme["mid"]
            stripe = squares(x, baseline - (level + 1) * pitch, n, 1, pitch, color)
            parts.append(reveal(stripe, .08 + .04 * index + .055 * level, .36))
        parts.append(label(center, baseline - 79, count, 16 if mobile else 17, "text", "middle"))
        parts.append(label(center, baseline + 19, month_abbr[int(month[5:])],
                           15 if mobile else 17, "subtle", "middle"))
    return "".join(parts), baseline + 23


def languages(data, mobile, theme):
    left, width = dimensions(mobile)
    shares = data["languages"]
    colors = [theme["hot"], theme["levels"][3], theme["low"],
              theme["bright"], theme["mid"], theme["levels"][2]]
    parts = [label(left, 21, "Public source bytes", 18, "text", bold=True),
             label(left + width, 21, "Excludes forks", 16, "subtle", "end")]
    pitch = width / 100
    # Round cumulative boundaries, avoiding an unfilled or overfilled last segment.
    boundary, cumulative = 0, 0
    for index, (_, share) in enumerate(shares):
        cumulative += round(share * 10)
        end = (cumulative + 5) // 10
        for column in range(boundary, end, 4):
            strip = squares(left + column * pitch, 38, min(4, end - column),
                            7 if mobile else 5, pitch, colors[index])
            parts.append(reveal(strip, .009 * column, .42))
        boundary = end

    columns = 2 if mobile else 3
    step = width / columns
    first_y = 103 if mobile else 120
    for index, (name, share) in enumerate(shares):
        row, column = divmod(index, columns)
        x = left + column * step
        y = first_y + 35 * row
        size = min(17 if mobile else 19, (step - 98) / (.62 * len(name)))
        key = squares(x, y - 12, 1, 1, 15, colors[index])
        key += label(x + 21, y, name, size)
        key += label(x + step - (10 if mobile else 24), y, f"{share:.1f}%",
                     17 if mobile else 19, "subtle", "end")
        parts.append(reveal(key, .22 + .1 * index))
    return "".join(parts), first_y + 35 * ((len(shares) - 1) // columns) + 6


def activity(data, mobile, theme):
    days = data["days"]
    left, width = dimensions(mobile)
    metrics = (
        ("Contributions", data["contributions"]),
        ("Current streak", f'{data["current_streak"]}D'),
        ("Longest streak", f'{data["longest_streak"]}D'),
    )
    parts = [counters(metrics, mobile, theme)]
    first = date.fromisoformat(days[0][0])
    first_sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    span = (date.fromisoformat(days[-1][0]) - first_sunday).days // 7 + 1
    columns = (span + 1) // 2 if mobile else span
    margin = 38 if mobile else 48
    pitch = (width - margin) / columns
    row_step = 14 if mobile else 15
    top = 92 if mobile else 101
    band_height = 128
    bands = 2 if mobile else 1
    for band in range(bands):
        y = top + band * band_height
        for row, weekday in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            parts.append(label(left, y + row * row_step + 11, weekday, 16, "subtle"))
    # Center each caption over the weeks it actually occupies in this band.
    months = {}
    for index, (stamp, count, level) in enumerate(days):
        day = date.fromisoformat(stamp)
        week, row = divmod((day - first_sunday).days, 7)
        band, col = divmod(week, columns)
        x = left + margin + col * pitch
        y = top + band * band_height
        months.setdefault((band, stamp[:7]), []).append(x + pitch / 2)
        size = row_step - 2
        cell = (f'<rect x="{x:.1f}" y="{y + row * row_step}" width="{size}" height="{size}" '
                f'rx="1.3" fill="{theme["levels"][level]}"><title>{stamp} · {count}</title></rect>')
        parts.append(reveal(cell, 1.6 * index / len(days), .42) if count else cell)

    # A partial month can share its only week with a neighbour. Move its
    # caption left when needed to keep three-character headings distinct.
    right_limit = [left + width - 16] * bands
    for (band, month), xs in reversed(months.items()):
        if len(xs) < 5:
            continue
        center = min((xs[0] + xs[-1]) / 2, right_limit[band])
        right_limit[band] = center - 34
        parts.append(label(center, top + band * band_height - 9, month_abbr[int(month[5:])],
                           16, "subtle", "middle"))

    baseline = top + (bands - 1) * band_height + 7 * row_step + 24
    parts.append(label(left, baseline, period(days), 16, "subtle"))
    key_x = left + width - 118
    parts.append(label(key_x - 9, baseline, "Less", 15, "subtle", "end"))
    for index, color in enumerate(theme["levels"]):
        parts.append(squares(key_x + 15 * index, baseline - 11, 1, 1, 14, color))
    parts.append(label(left + width, baseline, "More", 15, "subtle", "end"))
    return "".join(parts), baseline + 5
