# Violet Terminal

The hero uses a 106 × 118 luminance map sampled from Devadathan’s photograph. It lights the portrait in seeded groups, then resolves the 5 × 7 name and the supporting lines. The finished image holds while the cursor blinks slowly. The desktop display reads DEVADATHAN, and the narrow version reads DATHAN.

## Rebuild

Run these commands from the repository root with Python 3.11 or newer. Building from the committed public snapshot and the derived portrait uses only the standard library.

```sh
python -B scripts/generate.py
python -B scripts/generate.py --check
python -B -m unittest discover -s tests
```

Edit the identity, links and focus in [profile.json](config/profile.json). Edit project copy in [projects.json](config/projects.json), the timeline and toolkit in [sections.json](config/sections.json), and the palettes in [themes.json](config/themes.json). Rebuild after editing. The generator owns README.md and both theme folders.

### Private portrait input

Only the derived, 14-tone matrix in [data/portrait.txt](data/portrait.txt) is needed to build. The original 3:4 photo stays outside this repository. To resample it, install the optional dependency and point the following command at the private source. The supplied PNG works directly. The silhouette coordinates are specific to this photograph.

```sh
python -m pip install -r requirements.txt
python -B scripts/portrait.py /private/path/to/72.jpg
python -B scripts/generate.py
```

### Motion and fallbacks

GitHub’s [responsive image markup](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github#adding-an-image-to-suit-your-visitors) selects the palette and layout. The compact SVGs use two bands for activity, a stacked portrait, and wider labels. Each animation has an explicit still selected by the reduced-motion media query. SVG renderers that omit animation display the fully lit base layer. The expandable text sections provide plain text and links. Each contact and project link uses a regular HTML or Markdown anchor.

## GitHub data

The profile uses GitHub CLI for authenticated [GraphQL contribution data](https://docs.github.com/en/graphql/reference) and a REST check of the public repository count. The snapshot includes 365 consecutive UTC dates through the refresh date, including the current partial day. The first and last month can be partial. All bars use the same monthly peak, rounded to the nearest pixel with a minimum of one lit pixel for a nonzero month. The exact totals appear above the columns.

Commit, pull request, and issue counts are contribution events under GitHub’s counting rules. The calendar can also include other activity. Each tile uses the date and intensity GitHub returned. Streaks count consecutive active dates inside this window. An unfinished, empty final day keeps yesterday’s run alive. A completed empty day ends a run.

The repository count includes public forks. Language shares sum GitHub’s Linguist byte counts across public, non-fork repositories owned by the account, excluding archived or disabled projects and this profile. Linguist applies its generated and vendored file detection. Repository-specific classification errors can still influence the result. Five languages appear individually and the rest form Other. The legend uses largest-remainder rounding to tenths of a percent. The 100 LED columns use cumulative rounded boundaries. The shares describe source composition.

### Refresh

```sh
gh auth status
python -B scripts/generate.py --probe
python -B scripts/generate.py --refresh
```

The probe verifies a live response in memory. Refresh validates the data and all SVGs before replacing files. Private or restricted activity, incomplete pages, rate limits and API errors stop the update. The snapshot timestamp records the last successful material change. Repeated identical responses reuse it. The daily workflow also accepts manual runs on the default branch. GitHub supplies the token. Only the publishing job receives repository write access. A bot commits changed assets, the corresponding data and the generated README together.

## Attribution

The technology marks come from [Simple Icons 16.37.0](https://github.com/simple-icons/simple-icons/tree/16.37.0/icons) and [Devicon v2.18.0](https://github.com/devicons/devicon/tree/v2.18.0/icons). See the included [CC0](docs/licenses/simple-icons-CC0.md) and [MIT](docs/licenses/devicon-MIT.txt) notices. The [Git logo](https://git-scm.com/community/logos) by Jason Long is licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The paths are scaled and recolored for legibility. ESP32 uses the Espressif mark and TensorFlow Lite uses the TensorFlow mark.

Timeline dates refer to public repository history or event dates. The hackathon total is supplied by Devadathan. The Hackatly title is the organizer’s [hardware category](https://iedc-tly.github.io/Hackatly4.0/). The Kothamangalam local lead role is from the 2026 NASA Space Apps event listing. See [MozhiMuthal](https://github.com/mathew1046/MozhiMuthal), [EarlyEcho](https://github.com/ProjectEarlyEcho/EarlyEchoApp) and [Koottu field readiness notes](https://github.com/Devadathan69/Koottu/blob/main/docs/FIELD_READINESS.md) for project context.
