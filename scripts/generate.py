"""Build the public profile offline, or fetch and validate a new public snapshot."""

import argparse
from datetime import date
from html import escape
import json
import os
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree

import charts
from hero import hero
import sections
from terminal import ROOT, THEMES, document, label, panel
import violet_data

PROFILE = json.loads((ROOT / "config/profile.json").read_text(encoding="utf-8"))
COPY = json.loads((ROOT / "config/sections.json").read_text(encoding="utf-8"))
PROJECTS = json.loads((ROOT / "config/projects.json").read_text(encoding="utf-8"))
ANIMATION = re.compile(r"<animate\b[^>]*/>")


def picture(slug, alt, link=None, width=1000):
    """Prefer a still first, then select the palette and narrow layout."""
    sources = []
    animated = not slug.startswith(("contact-", "connect", "projects", "now"))
    sizes = ("mobile", "desktop") if width == 1000 else ("desktop",)
    for still in ((True, False) if animated else (False,)):
        for palette in ("light", "dark"):
            for size in sizes:
                path = f"assets/{palette}/{slug}"
                if size == "mobile":
                    path += "-mobile"
                if still:
                    path += "-static"
                path += ".svg"
                media = []
                if still:
                    media.append("(prefers-reduced-motion: reduce)")
                if palette == "light":
                    media.append("(prefers-color-scheme: light)")
                if size == "mobile":
                    media.append("(max-width: 740px)")
                if media:
                    sources.append(f'  <source media="{" and ".join(media)}" srcset="{path}">')
                else:
                    sources.append(f'  <img src="{path}" width="{width}" alt="{escape(alt, quote=True)}">')
    markup = "<picture>\n" + "\n".join(sources) + "\n</picture>"
    if link:
        return f'<a href="{escape(link, quote=True)}">{markup}</a>'
    return f"<p>\n{markup}\n</p>"


def details(title, lines):
    return f"<details>\n<summary>{title}</summary>\n\n" + "\n".join(lines) + "\n\n</details>"


def project_links(pair):
    lines = []
    for item in pair:
        entry = f'**[{item["name"]}](https://github.com/{item["repo"]})**'
        if "demo" in item:
            entry += f' · [{item["action"]}]({item["demo"]})'
        lines.append(entry)
    return "<br>\n".join(lines)


def readme(data):
    start = date.fromisoformat(data["days"][0][0])
    end = date.fromisoformat(data["days"][-1][0])
    dates = f"{start:%d %b %Y} – {end:%d %b %Y} UTC"
    bio = (f'{PROFILE["name"]} · {PROFILE["location"]} · {PROFILE["wins"]}× Hackathon Winner. '
           f'{PROFILE["tagline"]}')
    about = f'{PROFILE["degree"]}, {PROFILE["institution"]}.'
    activity = (f'{data["contributions"]} contributions · {data["current_streak"]}-day current streak · '
                f'{data["longest_streak"]}-day longest streak')
    stats = (f'{data["commits"]} commits · {data["pull_requests"]} pull requests · '
             f'{data["issues"]} issues · {data["repositories"]} public repositories at refresh')
    composition = " · ".join(f"{name} {share:.1f}%" for name, share in data["languages"])
    content = [
        "<!-- Generated from config/ and data/ by scripts/generate.py. See DESIGN.md. -->",
        picture("hero", bio),
        picture("about", "About — git log --graph. " + about),
        picture("milestones", f'Milestones — {PROFILE["wins"]} hackathon wins, including the Hackatly hardware award.'),
        picture("stack", "Stack — AI and data, web and apps, embedded hardware, storage and tools."),
        details("Profile and stack as text", [
            bio, "", about, "",
            "I’m interested in research, entrepreneurship and product engineering across embedded hardware, IoT and applied AI.", "",
            *[f"- **{when}** · {value}" for when, value in COPY["timeline"]], "",
            *[f"- **{title}** · {caption}" for title, caption in COPY["awards"]], "",
            *[f'- **{title}** · {", ".join(name for name, _ in items)}' for title, items in COPY["stack"]],
            "", "**Current focus**", "",
            *[f"- {value}" for _, value in PROFILE["focus"]],
        ]),
        picture("stats", f"GitHub activity · {dates}. {stats}."),
        picture("languages", "Language share by public source bytes. " + composition),
        picture("activity", f"Daily public contributions · {dates}. {activity}."),
        details("Activity as text and how it’s counted", [
            f"**{dates}**", "", activity, "", stats, "", composition, "",
            "[Public calendar](https://github.com/Devadathan69?tab=overview#js-contribution-activity-description)"
            " · [Daily data](data/public-stats.json) · [Calculation details](DESIGN.md#github-data)",
        ]),
    ]
    for i in range(0, len(PROJECTS), 2):
        pair = PROJECTS[i:i+2]
        alt = " ".join(item["name"] + " · " + item["description"] + " " + item["stack"] for item in pair)
        content.extend([picture(f"projects-{i // 2 + 1}", alt), project_links(pair)])
    content.extend([
        details("Project notes and credits", [
            *[f'- **{item["name"]}** · {item["description"]} {item["stack"]}.' for item in PROJECTS],
            "", "I built the [3D planning workspace and access checks](https://github.com/Devadathan69/passage#contributors) "
            "for PASSAGE and worked on MaatriWatch’s hardware and backend. "
            "Our [MozhiMuthal prototype](https://github.com/mathew1046/MozhiMuthal) took second place at Inclucode 2026.",
        ]),
        picture("now", "Now — " + " · ".join(text for _, text in PROFILE["focus"])),
        picture("connect", "Connect — ping dathan. Have an idea? I’d love to hear it."),
        '<p align="center">\n' + "\n".join(
            picture("contact-" + icon, title, url, 132) for title, url, icon in PROFILE["links"]
        ) + "\n</p>",
        picture("closing", "Always building. Always learning. Updated " + data["refreshed_at"]),
    ])
    return "\n\n".join(content) + "\n"


def artwork(data, theme, mobile):
    yield "hero", hero(PROFILE, mobile, theme)
    yield "about", panel(theme, mobile, "about", "git log --graph", sections.timeline(COPY["timeline"], mobile))
    yield "milestones", panel(theme, mobile, "milestones", "achievement log",
                              sections.milestones(PROFILE["wins"], COPY["awards"], mobile))
    yield "stack", panel(theme, mobile, "stack", "ls ~/skills", sections.stack(COPY["stack"], mobile))
    for title, command, chart in (
        ("stats", "git activity --summary", charts.stats),
        ("languages", "repository composition", charts.languages),
        ("activity", "git contribution --year", charts.activity),
    ):
        yield title, panel(theme, mobile, title, command, chart(data, mobile, theme))
    for i in range(0, len(PROJECTS), 2):
        cards = sections.project_cards(PROJECTS[i:i+2], mobile)
        if i == 0:
            graphic = panel(theme, mobile, "projects", "gh repo list", cards)
        else:
            graphic = document(480 if mobile else 1000, cards[1] + 36, theme, "Projects",
                               f'<g transform="translate(0 18)">{cards[0]}</g>')
        yield f"projects-{i // 2 + 1}", graphic
    yield "now", panel(theme, mobile, "now", "current processes", sections.focus(PROFILE["focus"], mobile))
    yield "connect", panel(theme, mobile, "connect", "ping dathan",
                           (label(22 if mobile else 32, 21, "Have an idea? I’d love to hear it.", 18, "subtle"), 27))
    yield "closing", sections.footer(data, mobile, theme)


def validate_svg(markup):
    root = ElementTree.fromstring(markup)
    if root.tag != "{http://www.w3.org/2000/svg}svg" or "viewBox" not in root.attrib:
        raise ValueError("Invalid SVG root")
    for element in root.iter():
        if element.tag.split("}")[-1] in {"script", "foreignObject", "image", "a"}:
            raise ValueError("Only self-contained SVG artwork is supported")
        if any(key.startswith("on") or key.endswith("href") for key in element.attrib):
            raise ValueError("External references and handlers are forbidden")
        if "keyTimes" in element.attrib:
            times = [float(v) for v in element.get("keyTimes").split(";")]
            if times != sorted(times) or times[0] != 0 or times[-1] != 1:
                raise ValueError("Invalid animation timing")


def build(data):
    violet_data.validate_stats(data)
    files = {ROOT / "README.md": readme(data), violet_data.SNAPSHOT: violet_data.stats_text(data)}
    for palette, theme in THEMES.items():
        folder = ROOT / "assets" / palette
        for mobile in (False, True):
            for slug, animation in artwork(data, theme, mobile):
                filename = slug + ("-mobile" if mobile else "")
                files[folder / f"{filename}.svg"] = animation
                if ANIMATION.search(animation):
                    files[folder / f"{filename}-static.svg"] = ANIMATION.sub("", animation)
        for name, _, brand in PROFILE["links"]:
            files[folder / f"contact-{brand}.svg"] = sections.contact(name, brand, theme)
    for path, content in files.items():
        if path.suffix == ".svg":
            validate_svg(content)
    references = {ROOT / path for path in re.findall(r'(?:src|srcset)="([^"]+)"', files[ROOT / "README.md"])}
    if references != {path for path in files if path.suffix == ".svg"}:
        raise ValueError("README image references do not match generated assets")
    return files


def write_outputs(files, check):
    changed = {path: text for path, text in files.items()
               if not path.exists() or path.read_text(encoding="utf-8") != text}
    if check and changed:
        raise ValueError("Outdated output: " + ", ".join(str(path.relative_to(ROOT)) for path in changed))
    # Validate everything first. Write on the same filesystem and restore replaced
    # files if publishing any member of this snapshot fails partway through.
    with tempfile.TemporaryDirectory(dir=ROOT) as staging:
        backups = {}
        for index, (path, text) in enumerate(changed.items()):
            (Path(staging) / str(index)).write_text(text, encoding="utf-8", newline="\n")
        try:
            for index, path in enumerate(changed):
                path.parent.mkdir(parents=True, exist_ok=True)
                old = path.read_bytes() if path.exists() else None
                os.replace(Path(staging) / str(index), path)
                backups[path] = old
        except OSError:
            for path, old in backups.items():
                if old is None:
                    path.unlink()
                else:
                    path.write_bytes(old)
            raise
    return len(changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--refresh", action="store_true", help="fetch a new public snapshot")
    action.add_argument("--check", action="store_true", help="verify committed output offline")
    action.add_argument("--probe", action="store_true", help="test the API and build in memory only")
    args = parser.parse_args()
    data = violet_data.fetch_stats() if args.refresh or args.probe else violet_data.read_stats()
    files = build(data)
    changed = 0 if args.probe else write_outputs(files, args.check)
    print(f'Validated {len(files) - 2} SVGs through {data["days"][-1][0]} UTC. {changed} files changed.')


if __name__ == "__main__":
    main()
