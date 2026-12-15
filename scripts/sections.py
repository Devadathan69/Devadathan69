"""Profile panels. Text and project links are also available in the README."""

from textwrap import wrap

from terminal import document, label, mark, pixels, reveal


def timeline(entries, mobile):
    left = 28 if mobile else 40
    cursor = 18
    parts = []
    for index, (stamp, event) in enumerate(entries):
        lines = wrap(event, 29 if mobile else 65)
        height = 37 + (len(lines) - 1) * 23
        if index < len(entries) - 1:
            line = f'<path d="M{left} {cursor}v{height}" stroke="var(--mid)" stroke-width="2"/>'
            parts.append(reveal(line, .15 + .15 * index))
        color = "hot" if not index else "bright"
        node = (f'<rect x="{left - 5}" y="{cursor - 5}" width="10" height="10" fill="var(--{color})"/>'
                f'<rect x="{left - 9}" y="{cursor - 9}" width="18" height="18" fill="none" '
                f'stroke="var(--{color})" stroke-opacity="{.48 if not index else .16}"/>')
        entry = node + label(left + 24, cursor + 6, stamp, 16 if mobile else 18, color, bold=True)
        for j, phrase in enumerate(lines):
            entry += label(left + (138 if mobile else 195), cursor + 6 + j * 23, phrase,
                           16 if mobile else 19, "text" if not index else "subtle")
        parts.append(reveal(entry, .07 + .15 * index))
        cursor += height
    return "".join(parts), cursor - 11


def milestones(wins, awards, mobile):
    count_x, top = (181, 5) if mobile else (75, 41)
    pitch = 7 if mobile else 8
    result = [reveal(pixels(count_x, top, f"{wins}×", pitch, "bright"), .08, .95),
              label(240 if mobile else 144, top + pitch * 7 + 27, "HACKATHON WINNER", 17, "text", "middle", True)]
    if not mobile:
        result.append('<path d="M280 7v153" stroke="var(--border)" stroke-width="1.5"/>')
    for index, (title, caption) in enumerate(awards):
        row, col = divmod(index, 1 if mobile else 2)
        x = 22 if mobile else 311 + 337 * col
        y = 95 + row * 63 if mobile else row * 85
        part = (f'<rect x="{x}" y="{y}" width="{436 if mobile else 320}" height="{55 if mobile else 75}" '
                'rx="6" fill="var(--surface)" stroke="var(--border)"/>')
        part += label(x + 15, y + (22 if mobile else 28), title, 18, "hot", bold=True)
        part += label(x + 15, y + (43 if mobile else 55), caption, 17, "subtle")
        result.append(reveal(part, .15 + index * .12))
    return "".join(result), 342 if mobile else 165


def stack(groups, mobile):
    parts = []
    top = 4
    for group_index, (category, items) in enumerate(groups):
        if mobile:
            parts.append(label(22, top + 15, category.upper(), 16, "bright", bold=True))
            top += 26
        else:
            parts.append(label(33, top + 35, category.upper(), 17, "bright", bold=True))
        columns = len(items)
        if mobile:
            columns = 3 if len(items) == 6 else min(4, len(items))
        left, usable = (21, 438) if mobile else (199, 767)
        for index, (name, brand) in enumerate(items):
            row, column = divmod(index, columns)
            cx = left + (column + .5) * usable / columns
            y = top + row * 65
            icon = mark(brand, cx - 13, y + 2, 26, "hot")
            text = label(cx, y + 51, name, 16 if mobile else 17, "subtle", "middle")
            parts.append(reveal(icon + text, .12 * group_index + index * .055, .48))
        top += 65 * ((len(items) + columns - 1) // columns)
        if group_index < len(groups) - 1:
            parts.append(f'<path d="M{22 if mobile else 32} {top}h{436 if mobile else 936}" stroke="var(--border)"/>')
            top += 14 if mobile else 12
    return "".join(parts), top - 4


def project_cards(pair, mobile):
    parts = []
    for index, item in enumerate(pair):
        x, y, width = (21, 155 * index + 1, 438) if mobile else (32 + index * 477, 1, 459)
        parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="142" rx="8" '
                     'fill="var(--surface)" stroke="var(--border)"/>')
        parts.append(label(x + 17, y + 29, item["name"], 23, "hot", bold=True))
        parts.append(label(x + width - 17, y + 27, item["category"], 15, "bright", "end"))
        lines = wrap(item["description"], 39 if mobile else 41)
        if len(lines) > 3:
            raise ValueError(f'Project copy too long for {item["name"]}')
        for j, line in enumerate(lines):
            parts.append(label(x + 17, y + 57 + j * 21, line, 17, "text"))
        parts.append(label(x + 17, y + 125, item["stack"], 16, "subtle"))
    return "".join(parts), 300 if mobile else 144


def focus(entries, mobile):
    parts = []
    y = 24
    for status, message in entries:
        lines = wrap(message, 32 if mobile else 64)
        parts.append(label(22 if mobile else 32, y, f"[{status}]", 17, "bright", bold=True))
        for index, line in enumerate(lines):
            parts.append(label(122 if mobile else 186, y + 23 * index, line, 17 if mobile else 20))
        y += 36 + 23 * (len(lines) - 1)
    return "".join(parts), y - 18


def contact(name, brand, theme):
    if brand == "email":
        icon = '<path d="M13 16h19v14H13zM13 16l9.5 8 9.5-8" fill="none" stroke="var(--bright)" stroke-width="1.8"/>'
    elif brand == "site":
        icon = ('<g fill="none" stroke="var(--bright)" stroke-width="1.5"><circle cx="22" cy="23" r="9"/>'
                '<ellipse cx="22" cy="23" rx="4" ry="9"/><path d="M13 23H31"/></g>')
    else:
        icon = mark(brand, 13, 14, 18, "bright")
    return document(132, 52, theme, name,
                    '<rect x=".7" y="3.7" width="130.6" height="44.6" rx="8" fill="var(--surface)" '
                    'stroke="var(--border)" stroke-width="1.4"/>'
                    + '<g transform="translate(0 3)">' + icon
                    + label(42, 29, name, 16, "text", bold=True) + '</g>', bordered=False)


def footer(data, mobile, theme):
    width, height = (480, 144) if mobile else (1000, 118)
    left = 22 if mobile else 32
    step = (width - left * 2) / (44 if mobile else 92)
    timestamp = data["refreshed_at"][:16].replace("T", " ") + " UTC"
    parts = [label(left, 39, "Always building. Always learning.", 19 if mobile else 21, "hot", bold=True)]
    if not mobile:
        parts.append(label(width - left, 39, "SYSTEM ONLINE", 16, "bright", "end"))
    for index in range(44 if mobile else 92):
        x = left + step * index
        part = f'<rect x="{x:.2f}" y="58" width="7.8" height="7.8" fill="var(--mid)"/>'
        parts.append(reveal(part, index * step / width * 2.1, .4))
    parts.append(label(left, 98, "Updated " + timestamp, 16, "subtle"))
    if mobile:
        parts.append(label(left, 123, "SYSTEM ONLINE", 15, "bright"))
    return document(width, height, theme, "Always building. Always learning.", "".join(parts))
