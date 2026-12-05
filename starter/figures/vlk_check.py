"""Checks and notebook views for the figures that vlk_figures.py saved.

check() reads every js/figs/<scene>.js and reports what would break or bloat the page: a missing image, an image
whose size differs from its record, a figure missing a language, a file no manifest names, a scene above its size
budget, a manifest the page does not load. show() and gallery() display saved figures in a notebook at the size
they have on the stage.
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import vlk_figures as V

FIGS_LINE = re.compile(r"^ Object\.assign\(f\.figs, (.*)\);$", re.M)
DATA_LINE = re.compile(r'^ f\.data\[("(?:[^"\\]|\\.)*")\] = (.*);$', re.M)
SCRIPT = re.compile(r'<script\b[^>]*\bsrc="([^"]+)"')


def read_manifest(path) -> tuple[dict, dict]:
    """(figs, data) recorded in one js/figs/<scene>.js."""
    text = Path(path).read_text(encoding="utf-8")
    figs, data = FIGS_LINE.search(text), DATA_LINE.search(text)
    if not figs or not data:
        raise ValueError(f"{path}: not a manifest written by figures/render.py")
    return json.loads(figs.group(1)), json.loads(data.group(2))


def manifests(lesson_dir=None) -> dict[str, tuple[dict, dict]]:
    """Every scene's (figs, data), by scene name."""
    folder = Path(lesson_dir or V.lesson_root()) / "js" / "figs"
    return {path.stem: read_manifest(path) for path in sorted(folder.glob("*.js"))}


def files_of(key: str, entry: dict) -> list[str]:
    """The image files of one figure, relative to assets/figs/."""
    codes = ["all"] if entry.get("neutral") else entry.get("langs", [])
    return [f"{key}.{code}.{entry.get('ext', 'webp')}" for code in codes]


def _image_problems(root: Path, key: str, entry: dict) -> list[str]:
    from PIL import Image

    problems = []
    if not entry.get("neutral") and sorted(entry.get("langs", [])) != sorted(V.LANGS):
        problems.append(f"{key}: drawn in {entry.get('langs')}, the lesson has {list(V.LANGS)}")
    for rel in files_of(key, entry):
        path = root / rel
        if not path.is_file():
            problems.append(f"{key}: missing assets/figs/{rel}")
            continue
        with Image.open(path) as image:
            if image.size != (entry["w"], entry["h"]):
                problems.append(f"{key}: assets/figs/{rel} is {image.size[0]}x{image.size[1]}, "
                                f"recorded {entry['w']}x{entry['h']}")
    return problems


def _page_problems(lesson: Path, scenes, page: str) -> list[str]:
    path = lesson / page
    if not path.is_file():
        return [f"no {page} to check"]
    loaded = set(SCRIPT.findall(path.read_text(encoding="utf-8")))
    wanted = ["js/lib/figures.js"] + [f"js/figs/{scene}.js" for scene in scenes]
    return [f"{page} does not load {src}" for src in wanted if src not in loaded]


def check(lesson_dir=None, budget_kb: float = V.BUDGET_KB, page: str = "index.html") -> list[str]:
    """Problems with the saved figures; an empty list means the page has everything it names."""
    lesson = Path(lesson_dir or V.lesson_root())
    root = lesson / "assets" / "figs"
    found = manifests(lesson)
    problems, named = [], set()
    problems.extend(f"figures/{name} is named like a Python standard module, which breaks imports: rename it"
                    for name in V.shadowing(lesson / "figures"))
    for scene, (figs, _) in found.items():
        size = 0
        for key, entry in figs.items():
            if key.split("/")[0] != scene:
                problems.append(f"{key}: recorded in js/figs/{scene}.js")
            problems.extend(_image_problems(root, key, entry))
            for rel in files_of(key, entry):
                named.add(rel)
                size += (root / rel).stat().st_size if (root / rel).is_file() else 0
        if size > budget_kb * 1024:
            problems.append(f"{scene}: {size / 1024:.0f} KB of images, above the budget of {budget_kb:.0f} KB")
        if not (lesson / "figures" / f"{scene}.py").is_file():
            problems.append(f"js/figs/{scene}.js has no figures/{scene}.py to redraw it")
    stray = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.is_dir() else []
    problems.extend(f"assets/figs/{rel} is in no manifest (left from an earlier drawing?)" for rel in stray if rel not in named)
    if found:
        problems.extend(_page_problems(lesson, found, page))
    return problems


# ---------- notebook views ----------
def show(key: str, code: str | None = None, lesson_dir=None):
    """A saved figure for a notebook, as large as on the stage at its natural size (100 px per inch)."""
    from IPython.display import Image as Picture
    from PIL import Image

    scene = key.split("/")[0]
    figs, _ = manifests(lesson_dir).get(scene, ({}, {}))
    if key not in figs:
        raise KeyError(f"no figure {key}; draw it first")
    entry = figs[key]
    variant = "all" if entry.get("neutral") else code or entry["langs"][0]
    path = Path(lesson_dir or V.lesson_root()) / "assets" / "figs" / f"{key}.{variant}.{entry.get('ext', 'webp')}"
    buffer = io.BytesIO()
    with Image.open(path) as image:
        image.save(buffer, format="PNG")         # every notebook front end shows PNG
    width = round(entry["w"] * V.STAGE_PPI / entry.get("dpi", V.DPI))
    return Picture(data=buffer.getvalue(), format="png", width=width)


def gallery(scene: str | None = None, code: str | None = None, lesson_dir=None) -> None:
    """Display every saved figure (of one scene, when named) with its key."""
    from IPython.display import display

    for name, (figs, _) in manifests(lesson_dir).items():
        if scene in (None, name):
            for key in figs:
                print(key)
                display(show(key, code, lesson_dir))
