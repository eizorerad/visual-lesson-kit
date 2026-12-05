"""Figures drawn in Python for a lesson made with Visual Lesson Kit.

Draw with matplotlib, seaborn, pandas, plotnine, plotly or Altair exactly as in a notebook; this module saves each
figure once per language and records it for the page:

    assets/figs/<scene>/<name>.<lang>.webp   one image per language: labels through tr(), numbers through num()
    assets/figs/<scene>/<name>.all.webp      one image for a figure without words or decimals (neutral=True)
    js/figs/<scene>.js                       the size of every image and the numbers shown beside it

A scene module figures/<scene>.py defines render(saver); figures/render.py (or render_scenes() in a notebook) calls
it. js/lib/figures.js places the images on the stage and shows the one for the page's language. The page computes
nothing: buttons switch between figures drawn here. Guide: guide/python-figures.md.
"""
from __future__ import annotations

import ast
import copy
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import zlib
from pathlib import Path

LANGS = ("ru", "en")
DPI = 180                  # image pixels per inch of figure: 1.8 image pixels per stage pixel keeps text sharp
STAGE_PPI = 100            # stage pixels per inch of figure: matplotlib's default figure.dpi, as in a notebook
SLOT = (8.0, 4.63)         # inches: the drawing area beside a text panel, 800 x 463 stage pixels
WIDE = (11.6, 4.63)        # inches: the whole drawing area, 1160 x 463 stage pixels
BUDGET_KB = 600            # one scene's images in all languages; check() reports scenes above it
DECIMAL = {"ru": ",", "en": "."}
THOUSANDS = {"ru": " ", "en": ","}               # thin space, as N.fmtInt on the page
D3_LOCALE = {"ru": "ru-RU", "en": "en-US"}             # Altair (Vega) number and date formats
PLOTLY_SEPARATORS = {"ru": ", ", "en": ".,"}      # plotly layout.separators: decimal mark, then thousands
SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*(?:/[A-Za-z0-9][A-Za-z0-9_-]*)*")
LIBRARY = Path(__file__).resolve().parent
_state = {"lang": LANGS[0]}


# ---------- language ----------
def lang() -> str:
    return _state["lang"]


def set_lang(code: str) -> None:
    if code not in LANGS:
        raise ValueError(f"unknown language {code!r}; expected one of {LANGS}")
    _state["lang"] = code


def tr(ru: str, en: str) -> str:
    """The text for the language being drawn."""
    return ru if _state["lang"] == "ru" else en


def num(x: float, digits: int = 2, plus: bool = False) -> str:
    """x with a fixed number of decimals: a decimal comma in Russian, a true minus sign (U+2212), no sign on a value
    that rounds to zero, and a plus sign on positive values when plus=True."""
    text = f"{abs(x):.{digits}f}".replace(".", DECIMAL[lang()])
    nonzero = any(c in "123456789" for c in text)
    sign = "−" if x < 0 and nonzero else "+" if plus and x > 0 and nonzero else ""
    return sign + text


def big(n: int) -> str:
    """An integer with its thousands grouped: 12 345 (thin space) in Russian, 12,345 in English."""
    return ("−" if n < 0 else "") + f"{abs(int(n)):,}".replace(",", THOUSANDS[lang()])


# ---------- matplotlib ----------
def notebook_style() -> None:
    """matplotlib's own defaults, as a fresh notebook draws: no theme, no seaborn style. render_scene() calls it
    before every scene, so a style set in one scene does not leak into the next."""
    import matplotlib.pyplot as plt

    plt.rcdefaults()


def figure(size=SLOT, **kw):
    """plt.subplots() at a lesson size: SLOT beside a text panel, WIDE across the stage, or any (width, height)."""
    import matplotlib.pyplot as plt

    return plt.subplots(figsize=size, **kw)


def _comma_formatter():
    from matplotlib.ticker import ScalarFormatter

    class CommaFormatter(ScalarFormatter):
        """matplotlib's own tick labels with a decimal comma ({,} inside mathtext, so no space follows it)."""

        def __call__(self, x, pos=None):
            return _comma(super().__call__(x, pos))

        def get_offset(self):
            return _comma(super().get_offset())

    return CommaFormatter


def _comma(text: str) -> str:
    return re.sub(r"(?<=\d)\.(?=\d)", "{,}" if "$" in text else ",", text)


def decimal_commas(fig) -> None:
    """Give every plain numeric axis of fig tick labels with a decimal comma: colour bars, twin, inset and secondary
    axes included. The formatter is copied, so the author's settings (scientific limits, offset, mathtext) stay."""
    from matplotlib.axis import Axis
    from matplotlib.ticker import ScalarFormatter

    comma = _comma_formatter()
    for axis in fig.findobj(Axis):
        for get, put in ((axis.get_major_formatter, axis.set_major_formatter),
                         (axis.get_minor_formatter, axis.set_minor_formatter)):
            old = get()
            if type(old) is ScalarFormatter:
                new = copy.copy(old)
                new.__class__ = comma
                put(new)


def _matplotlib_figure(obj, size):
    """The matplotlib Figure behind obj: a Figure, Axes, seaborn grid (FacetGrid, PairGrid, JointGrid), a
    seaborn.objects Plot (compiled here at size) or a plotnine ggplot; None for anything else."""
    try:
        from matplotlib.figure import Figure
    except ImportError:
        return None
    if isinstance(obj, Figure):
        return obj
    if isinstance(getattr(obj, "figure", None), Figure):
        return obj.figure
    module = type(obj).__module__
    if module.startswith("seaborn") and hasattr(obj, "on") and hasattr(obj, "plot"):
        fig = Figure(figsize=size)
        obj.on(fig).plot()
        return fig
    if module.startswith("plotnine") and hasattr(obj, "draw"):
        drawn = obj.draw()
        return drawn if isinstance(drawn, Figure) else None
    return None


def _from_matplotlib(fig, dpi, code):
    import matplotlib.pyplot as plt
    from matplotlib.text import Text

    if code == "ru":
        decimal_commas(fig)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=dpi)
    texts = [t.get_text() for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    plt.close(fig)
    return _open(buffer.getvalue()), texts


# ---------- other libraries ----------
def _from_plotly(obj, dpi, size, code):
    """plotly through Kaleido (pip install kaleido; it needs Chrome): the figure at the stage size, its numbers
    with the language's separators unless the figure sets its own."""
    import plotly.io as pio

    spec = obj.to_dict()
    layout = dict(spec.get("layout") or {})
    if code and "separators" not in layout:
        layout["separators"] = PLOTLY_SEPARATORS[code]
    width = layout.get("width") or round(size[0] * STAGE_PPI)
    height = layout.get("height") or round(size[1] * STAGE_PPI)
    data = pio.to_image({**spec, "layout": layout}, format="png", width=width, height=height, scale=dpi / STAGE_PPI)
    return _open(data)


def _from_altair(obj, dpi, code):
    """Altair through vl-convert (pip install vl-convert-python): numbers and dates in the language's locale; the
    renderer's locale returns to en-US afterwards."""
    import altair as alt

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "chart.png"
        locale = D3_LOCALE[code or "en"]
        alt.renderers.set_embed_options(format_locale=locale, time_format_locale=locale)
        try:
            obj.save(str(path), scale_factor=dpi / STAGE_PPI)
        finally:
            alt.renderers.set_embed_options(format_locale="en-US", time_format_locale="en-US")
        return _open(path.read_bytes())


def _open(data: bytes):
    from PIL import Image

    if data.lstrip()[:1] == b"<":
        raise TypeError("SVG is not a raster image: save the figure as PNG and pass that")
    image = Image.open(io.BytesIO(data))
    image.load()
    return image


def render_image(obj, *, dpi=DPI, size=SLOT, code=None):
    """(PIL image, texts) for a figure from any supported library; texts lists the visible text of a matplotlib
    figure (empty for others) for the language check. code: the figure's language, None for a neutral figure."""
    from PIL import Image

    if isinstance(obj, Image.Image):
        return obj.copy(), []
    if isinstance(obj, (bytes, bytearray, memoryview)):
        return _open(bytes(obj)), []
    if isinstance(obj, (str, Path)):
        return _open(Path(obj).read_bytes()), []
    fig = _matplotlib_figure(obj, size)
    if fig is not None:
        return _from_matplotlib(fig, dpi, code)
    module = type(obj).__module__.split(".")[0]
    if module == "plotly" and hasattr(obj, "to_dict"):
        return _from_plotly(obj, dpi, size, code), []
    if module == "altair" and hasattr(obj, "save"):
        return _from_altair(obj, dpi, code), []
    png = obj._repr_png_() if hasattr(obj, "_repr_png_") else None
    if png:
        return _open(png), []
    raise TypeError(f"cannot save {type(obj).__name__}: return a matplotlib Figure or Axes, a seaborn grid or Plot, "
                    "a plotnine ggplot, a plotly or Altair figure, a PIL image, PNG bytes or a path to a raster image")


def to_image(obj, *, dpi=DPI, size=SLOT, code=None):
    """A PIL image of the figure; see render_image()."""
    return render_image(obj, dpi=dpi, size=size, code=code)[0]


# ---------- language check ----------
DECIMAL_POINT = re.compile(r"\d\.\d")
DECIMAL_MARK = re.compile(r"\d[.,]\d")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
WORD = re.compile(r"[A-Za-zА-Яа-яЁё]{3,}")


def language_notes(texts, code):
    """Likely slips in a figure's text: a decimal point in Russian, Cyrillic in English, words or decimals in a
    figure saved once for every language (code None)."""
    notes = []
    for text in texts:
        if code == "ru" and DECIMAL_POINT.search(text):
            notes.append(f"decimal point in a Russian figure (use num()): {text!r}")
        elif code == "en" and CYRILLIC.search(text):
            notes.append(f"Cyrillic in an English figure (use tr()): {text!r}")
        elif code is None and (WORD.search(re.sub(r"\\[A-Za-z]+", "", text)) or DECIMAL_MARK.search(text)):
            notes.append(f"words or decimals in a neutral figure: {text!r}")
    return notes


# ---------- saving ----------
def _reseed(key: str) -> None:
    """The same random state before every draw() of one figure, so whatever draws from the global generators
    (seaborn's stripplot jitter, np.random in a scene) comes out the same in every language and on every run.
    seaborn's bootstrapped error bars use a generator of their own: pass seed= to barplot, pointplot, lineplot
    and regplot."""
    import random

    seed = zlib.crc32(key.encode("utf-8"))
    random.seed(seed)
    try:
        import numpy
    except ImportError:
        return
    numpy.random.seed(seed)


def _webp_available() -> bool:
    from PIL import features

    return bool(features.check("webp"))


def _flatten(image):
    """RGB unless the image really uses transparency (a figure saved with transparent=True). A 16-bit grey image is
    scaled to 8 bits first; converted directly it would come out white."""
    if image.mode.startswith("I;16") or image.mode == "I":
        image = image.convert("I").point(lambda v: v / 256).convert("L")
    if image.mode in ("RGBA", "LA", "PA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        if rgba.getchannel("A").getextrema()[0] < 255:
            return rgba
    return image.convert("RGB")


class Saver:
    """Saves one scene's figures under out (assets/figs/<scene>/ by default) and writes the scene's manifest."""

    def __init__(self, lesson_dir, scene: str, *, out=None, dpi: int = DPI, image_format: str = "webp"):
        if not SEGMENT.fullmatch(scene):
            raise ValueError(f"scene names use letters, digits, '-' and '_': {scene!r}")
        self.root = Path(lesson_dir)
        self.scene = scene
        self.out = Path(out) if out is not None else self.root / "assets" / "figs" / scene
        self.dpi = dpi
        self.ext = "webp" if image_format == "webp" and _webp_available() else "png"
        self.figs: dict[str, dict] = {}
        self.bytes = 0
        self.notes: list[str] = []

    def key(self, name: str) -> str:
        if not NAME.fullmatch(name):
            raise ValueError(f"figure names use letters, digits, '-', '_' and '/': {name!r}")
        return f"{self.scene}/{name}"

    def render(self, name: str, draw, *, neutral: bool = False, info: dict | None = None, size=SLOT) -> dict:
        """Call draw() once per language (once, when the figure is neutral) and save what it returns."""
        previous = lang()
        try:
            for code in LANGS[:1] if neutral else LANGS:
                set_lang(code)
                _reseed(self.key(name))
                self.save(draw(), name, neutral=neutral, info=info, size=size)
        finally:
            set_lang(previous)
        return self.figs[self.key(name)]

    def save(self, obj, name: str, *, neutral: bool = False, info: dict | None = None, size=SLOT) -> Path:
        """Save obj as <name>.<lang>.<ext> (<name>.all.<ext> when neutral); info, the numbers shown beside the
        figure, must be JSON-serialisable and is stored once per figure."""
        key, code = self.key(name), None if neutral else lang()
        image, texts = render_image(obj, dpi=self.dpi, size=size, code=code)
        image = _flatten(image)
        entry = self._entry(key, image.size, code, info)      # raises before anything is written
        self.notes.extend(f"{key}: {note}" for note in language_notes(texts, code))
        if image.mode == "RGBA" and (code or "all") in (LANGS[0], "all"):
            self.notes.append(f"{key}: transparent background; on a black stage its dark text disappears "
                              "(save without transparent=True, or use a white stage)")
        path = self.out / f"{name}.{code or 'all'}.{self.ext}"
        path.parent.mkdir(parents=True, exist_ok=True)
        if self.ext == "webp":
            image.save(path, format="WEBP", lossless=True, quality=80, method=4)
        else:
            image.save(path, format="PNG", optimize=True)
        self.bytes += path.stat().st_size
        self.figs[key] = entry
        return path

    def _entry(self, key, size, code, info):
        old = self.figs.get(key, {})
        if old and old.get("neutral", False) != (code is None):
            raise ValueError(f"{key} is saved both once for every language and per language")
        if old and (old["w"], old["h"]) != size:
            self.notes.append(f"{key}: {code} image is {size[0]}x{size[1]}, another language {old['w']}x{old['h']}")
        if info is not None:
            _js_json(info)                           # raises TypeError or ValueError for what the manifest cannot hold
        langs = [c for c in old.get("langs", []) if c != code] + [code]
        kind = {"neutral": True} if code is None else {"langs": langs}
        kept = {"info": info} if info is not None else {"info": old["info"]} if "info" in old else {}
        return {"w": size[0], "h": size[1], "dpi": self.dpi, "ext": self.ext, **kind, **kept}

    def manifest_text(self, data: dict | None = None) -> str:
        """The text of js/figs/<scene>.js; raises TypeError or ValueError for data the page cannot read (a numpy
        number, NaN), before anything is written."""
        figs, values = _js_json(self.figs), _js_json(data or {})
        return (f"/* Figures of scene {self.scene}: written by figures/render.py from figures/{self.scene}.py; do not edit.\n"
                f" * figs: size, languages and the numbers shown beside every image in assets/figs/{self.scene}/;\n"
                " * data: what render() returned. */\n"
                "(function (g) {\n"
                " const f = g.LESSON_FIGURES = g.LESSON_FIGURES || { figs: {}, data: {} };\n"
                f" Object.assign(f.figs, {figs});\n"
                f" f.data[{json.dumps(self.scene)}] = {values};\n"
                "})(window);\n")

    def write_manifest(self, data: dict | None = None) -> Path:
        """js/figs/<scene>.js: this scene's figures and data (what render() returned), merged into
        window.LESSON_FIGURES when the page loads. The file is replaced in one step."""
        text = self.manifest_text(data)
        path = self.root / "js" / "figs" / f"{self.scene}.js"
        path.parent.mkdir(parents=True, exist_ok=True)
        staged = path.with_name(f".{path.name}.tmp")
        staged.write_text(text, encoding="utf-8")
        os.replace(staged, path)
        return path


def _js_json(value) -> str:
    """JSON on one line, safe inside a script element."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False, sort_keys=True)
    for char, escaped in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), (" ", "\\u2028"), (" ", "\\u2029")):
        text = text.replace(char, escaped)
    return text


# ---------- scenes ----------
def lesson_root() -> Path:
    """The lesson folder: the parent of figures/, where this module lives."""
    return LIBRARY.parent


def _may_be_scene(path: Path) -> bool:
    """Whether a file may hold a scene: names starting with vlk_ or _, and render.py, belong to the kit or helpers."""
    stem = path.stem
    return path.is_file() and not stem.startswith(("vlk_", "_")) and stem != "render" and bool(SEGMENT.fullmatch(stem))


def scan_scenes(figures_dir=None, names=None) -> tuple[list[str], dict[str, str]]:
    """The modules of figures/ that define render(saver) at top level, found without importing them, and the files
    that cannot be read as Python, each with its error: (scenes, {name: error}). With names, only those files are
    read, in that order, so a half-written module elsewhere does not stop them; a name with no such module is in
    neither."""
    figures = Path(figures_dir or LIBRARY)
    if names is None:
        paths = sorted(figures.glob("*.py"))
    else:
        paths = [figures / f"{name}.py" for name in names if SEGMENT.fullmatch(name)]   # no ../ or folders
    scenes, broken = [], {}
    for path in paths:
        if not _may_be_scene(path):
            continue
        try:
            tree = ast.parse(path.read_bytes(), filename=path.name)
        except (OSError, SyntaxError, ValueError) as error:   # a syntax error, a stray null byte, an unreadable file
            broken[path.stem] = f"{type(error).__name__}: {error}"
            continue
        if any(isinstance(node, ast.FunctionDef) and node.name == "render" for node in tree.body):
            scenes.append(path.stem)
    return scenes, broken


def scene_modules(figures_dir=None) -> list[str]:
    """The scene modules of figures/ in name order; scan_scenes() also names the files it could not read."""
    return scan_scenes(figures_dir)[0]


def shadowing(figures_dir=None) -> list[str]:
    """Python files of figures/ named like a standard module (statistics.py, random.py, test.py). With figures/ on
    the import path such a file replaces that module for every library, and imports fail in confusing ways."""
    names = getattr(sys, "stdlib_module_names", frozenset())
    return sorted(path.name for path in Path(figures_dir or LIBRARY).glob("*.py") if path.stem in names)


def _load_scene(path: Path):
    """The scene module, compiled from its current source under a private name, so an edited scene is redrawn
    without restarting a notebook. Its cached bytecode is not used: Python trusts a .pyc whose source kept its size
    and modification second, which misses a quick edit."""
    spec = importlib.util.spec_from_file_location(f"vlk_scene_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module                # dataclasses and pickling look a module up by name
    exec(compile(path.read_bytes(), str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def _forget_helpers(figures: Path) -> None:
    """Drop the helper modules of figures/ from the import cache, and their cached bytecode, so the next import
    compiles their current code (see _load_scene)."""
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and not name.startswith(("vlk_", "__")) and Path(path).resolve().parent == figures:
            del sys.modules[name]                  # the kit's own modules and render.py (__main__) stay
    for source in figures.glob("*.py"):
        if source.stem.startswith("vlk_") or source.stem == "render":
            continue
        try:
            Path(importlib.util.cache_from_source(str(source))).unlink(missing_ok=True)
        except (NotImplementedError, OSError):     # no bytecode cache here, or a folder we may not write
            pass


def render_scene(scene: str, lesson_dir=None) -> Saver:
    """Draw one scene into a temporary folder, then replace assets/figs/<scene>/ and js/figs/<scene>.js. A scene
    that fails, or returns data the page cannot read, leaves its previous figures and manifest in place."""
    lesson = Path(lesson_dir or lesson_root()).resolve()
    figures = lesson / "figures"
    source = figures / f"{scene}.py"
    if not SEGMENT.fullmatch(scene) or not source.is_file():
        raise FileNotFoundError(f"no scene module figures/{scene}.py")
    clash = shadowing(figures)
    if clash:
        raise ValueError("rename " + ", ".join(f"figures/{name}" for name in clash)
                         + ": a file named like a Python standard module replaces it for every library")
    if str(figures) not in sys.path:
        sys.path.append(str(figures))             # scene modules import their helpers from figures/
    _forget_helpers(figures)
    notebook_style()                              # before the module runs, so a style it sets at the top stays
    module = _load_scene(source)
    dpi = getattr(module, "DPI", DPI)             # a scene may draw sharper: figures shown larger, a big screen
    if isinstance(dpi, bool) or not isinstance(dpi, (int, float)) or not 50 <= dpi <= 600:
        raise ValueError(f"figures/{scene}.py: DPI must be a number from 50 to 600, got {dpi!r}")
    with tempfile.TemporaryDirectory(dir=lesson, prefix=".figures-") as tmp:
        staging = Path(tmp)
        saver = Saver(lesson, scene, out=staging / "new", dpi=int(dpi))
        data = module.render(saver) or {}
        staged = staging / "manifest.js"
        staged.write_text(saver.manifest_text(data), encoding="utf-8")   # raises before the lesson changes
        target, old = lesson / "assets" / "figs" / scene, staging / "old"
        manifest = lesson / "js" / "figs" / f"{scene}.js"
        target.parent.mkdir(parents=True, exist_ok=True)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            target.rename(old)                    # set aside; removed with the temporary folder
        installed = False
        try:
            if saver.out.exists():
                saver.out.rename(target)
                installed = True
            os.replace(staged, manifest)
        except OSError:                           # the previous images go back beside the previous manifest
            if installed:
                target.rename(staging / "unused")
            if old.exists():
                old.rename(target)
            raise
        saver.out = target
    return saver


def render_scenes(scenes=None, lesson_dir=None) -> list[Saver]:
    """Draw the named scenes, or every scene module when none is named. Then a file of figures/ that cannot be read
    as Python stops the call before anything is drawn; name the scenes to draw the others meanwhile."""
    lesson = Path(lesson_dir or lesson_root())
    if not scenes:
        scenes, broken = scan_scenes(lesson / "figures")
        if broken:
            raise ValueError("; ".join(f"figures/{name}.py cannot be read: {error}" for name, error in broken.items()))
    return [render_scene(scene, lesson) for scene in scenes]


def summary(savers) -> list[str]:
    """One line per drawn scene, then the notes on it."""
    lines = []
    for saver in savers:
        lines.append(f"{saver.scene}: {len(saver.figs)} figures, {saver.bytes / 1024:.0f} KB")
        lines.extend(f"  note: {note}" for note in saver.notes)
    return lines
