#!/usr/bin/env python3
"""Draw the lesson's figures in Python and record them for the page.

    python3 figures/render.py [scene ...]     draw the named scenes, or every scene module in figures/
    python3 figures/render.py --check         check the saved figures without drawing anything

A scene module figures/<scene>.py defines render(saver); its images go to assets/figs/<scene>/ (the old ones are
replaced only when the scene draws without an error) and its manifest to js/figs/<scene>.js. A scene that fails, or
a file that cannot be read as Python, is reported and the others are still drawn; the exit code is then 1. The
figures need matplotlib and Pillow, plus whatever the scene draws with (seaborn, pandas, plotly with kaleido,
Altair with vl-convert-python). Guide: guide/python-figures.md.
"""
import argparse
import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Python puts this folder first on the import path, where a file named like a standard module (statistics.py) would
# replace that module for every library. Look here last; vlk_figures refuses such names with a clear message.
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != HERE] + [str(HERE)]
os.environ.setdefault("MPLBACKEND", "Agg")         # draw without a window

import vlk_check as C  # noqa: E402
import vlk_figures as V  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenes", nargs="*", help="scene modules to draw (default: all of them)")
    parser.add_argument("--check", action="store_true", help="check saved figures and the page; draw nothing")
    parser.add_argument("--budget-kb", type=float, default=V.BUDGET_KB, help="largest size of one scene's images")
    args = parser.parse_args(argv)
    lesson, failed = HERE.parent, []
    if not args.check:
        # Only the named files are read, so a half-written module elsewhere stops nothing; unreadable ones fail alone.
        scenes, broken = V.scan_scenes(HERE, args.scenes or None)
        unknown = [s for s in args.scenes if s not in scenes and s not in broken]
        if unknown:
            known = V.scene_modules(HERE)
            parser.error(f"no scene module defines render(saver): {', '.join(unknown)}; scenes: {', '.join(known) or 'none'}")
        clash = V.shadowing(HERE)
        if clash:
            parser.error(f"rename {', '.join('figures/' + name for name in clash)}: a file named like a Python "
                         "standard module replaces it for every library")
        for name, error in broken.items():
            print(f"figures/{name}.py cannot be read: {error}", file=sys.stderr)
            print(f"{name}: not drawn; its previous figures are kept", file=sys.stderr)
            failed.append(name)
        savers = []
        for scene in scenes:
            try:
                savers.append(V.render_scene(scene, lesson))
            except Exception:                      # one broken scene must not stop the others
                traceback.print_exc()
                print(f"{scene}: not drawn; its previous figures are kept", file=sys.stderr)
                failed.append(scene)
        for line in V.summary(savers):
            print(line)
    problems = C.check(lesson, args.budget_kb)
    sys.stdout.flush()                             # the summary first, then the problems on stderr
    for problem in problems:
        print(f"problem: {problem}", file=sys.stderr)
    if not args.check:
        return 1 if failed else 0                  # drawn; the problems above say what the page still lacks
    if not problems:
        print(f"{sum(len(figs) for figs, _ in C.manifests(lesson).values())} figures checked, no problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
