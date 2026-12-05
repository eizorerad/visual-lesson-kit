"""Figures drawn in Python: language helpers, scene discovery, manifests, checks and the drawing itself.

Tests that save images need Pillow; tests that draw need matplotlib as well. Without them those tests are skipped
(the CI job "python-figures" installs them). Other libraries are replaced by small stand-ins that record what the
adapters ask of them.
"""
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / 'starter' / 'figures'
sys.path.insert(0, str(FIGURES))
import vlk_check as C  # noqa: E402
import vlk_figures as V  # noqa: E402

HAS_PIL = importlib.util.find_spec('PIL') is not None
HAS_MPL = HAS_PIL and importlib.util.find_spec('matplotlib') is not None
if HAS_MPL:
    os.environ.setdefault('MPLBACKEND', 'Agg')


def png(width=4, height=3, mode='RGB', color=(255, 255, 255)):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new(mode, (width, height), color).save(buffer, format='PNG')
    return buffer.getvalue()


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(V.set_lang, 'ru')

    def test_numbers_follow_the_language(self):
        V.set_lang('ru')
        self.assertEqual(V.num(0.5), '0,50')
        self.assertEqual(V.num(-1.26, 1), '\u22121,3')
        self.assertEqual(V.num(-0.004), '0,00', 'a value that rounds to zero has no sign')
        self.assertEqual(V.num(0.3, plus=True), '+0,30')
        self.assertEqual(V.big(12345), '12\u2009345')
        self.assertEqual(V.tr('да', 'yes'), 'да')
        V.set_lang('en')
        self.assertEqual(V.num(0.5), '0.50')
        self.assertEqual(V.big(-1000), '\u22121,000')
        self.assertEqual(V.tr('да', 'yes'), 'yes')
        with self.assertRaises(ValueError):
            V.set_lang('de')

    def test_comma_inside_mathtext_takes_no_space(self):
        self.assertEqual(V._comma('0.5'), '0,5')
        self.assertEqual(V._comma('$\\mathdefault{0.5}$'), '$\\mathdefault{0{,}5}$')
        self.assertEqual(V._comma('v1.x'), 'v1.x')

    def test_language_notes_name_the_usual_slips(self):
        self.assertEqual(len(V.language_notes(['r = 0.5'], 'ru')), 1)
        self.assertEqual(V.language_notes(['r = 0,5', 'ISO-8601'], 'ru'), [])
        self.assertEqual(len(V.language_notes(['время, с'], 'en')), 1)
        self.assertEqual(V.language_notes(['G', 'H', '12', '$\\mathdefault{10^{2}}$'], None), [])
        self.assertEqual(len(V.language_notes(['ось', '0.5'], None)), 2)


class NamesAndScenesTests(unittest.TestCase):
    def test_names_stay_inside_the_scene_folder(self):
        saver = V.Saver('.', 's01', image_format='png')
        self.assertEqual(saver.key('step/1'), 's01/step/1')
        for bad in ('../x', 'a.b', '/abs', 'a//b', ''):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                saver.key(bad)
        with self.assertRaises(ValueError):
            V.Saver('.', '../s01', image_format='png')

    def test_scene_modules_are_found_without_importing_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {'s01.py': 'def render(saver):\n    pass\n',
                     'helper.py': 'VALUE = 1\n',
                     'nested.py': 'class A:\n    def render(self, saver):\n        pass\n',
                     'vlk_extra.py': 'def render(saver):\n    pass\n',
                     '_private.py': 'def render(saver):\n    pass\n',
                     'render.py': 'def render(saver):\n    pass\n',
                     'side_effect.py': 'raise SystemExit("imported")\ndef render(saver):\n    pass\n'}
            for name, text in files.items():
                Path(tmp, name).write_text(text)
            self.assertEqual(V.scene_modules(tmp), ['s01', 'side_effect'])

    def test_a_file_that_is_not_python_is_named_and_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 's01.py').write_text('def render(saver):\n    pass\n')
            Path(tmp, 's02.py').write_text('def render(saver)\n    pass\n')
            Path(tmp, 's03.py').write_bytes(b'def render(saver):\n    pass\n\x00\n')
            scenes, broken = V.scan_scenes(tmp)
            self.assertEqual(scenes, ['s01'])
            self.assertEqual(sorted(broken), ['s02', 's03'])
            self.assertIn('line 1', broken['s02'])
            self.assertEqual(V.scene_modules(tmp), ['s01'])
            self.assertEqual(V.scan_scenes(tmp, ['s01']), (['s01'], {}), 'only the named files are read')
            self.assertEqual(set(V.scan_scenes(tmp, ['s02', 'nothing'])[1]), {'s02'})


class ManifestTests(unittest.TestCase):
    def test_manifest_round_trip_and_script_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            saver = V.Saver(tmp, 'demo', image_format='png')
            saver.figs = {'demo/a': {'w': 10, 'h': 5, 'dpi': 180, 'ext': 'png', 'langs': ['ru', 'en'], 'info': {'r': 0.5}}}
            path = saver.write_manifest({'note': '</script><b>', 'n': 3})
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('</script>', text)
            self.assertIn('g.LESSON_FIGURES = g.LESSON_FIGURES ||', text)
            figs, data = C.read_manifest(path)
            self.assertEqual(figs, saver.figs)
            self.assertEqual(data, {'note': '</script><b>', 'n': 3})

    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_the_page_reads_the_manifest_python_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            saver = V.Saver(tmp, 'demo', image_format='png')
            saver.figs = {'demo/a': {'w': 10, 'h': 5, 'dpi': 180, 'ext': 'png', 'langs': ['ru', 'en'], 'info': {'r': 0.5}},
                          'demo/b': {'w': 4, 'h': 4, 'dpi': 180, 'ext': 'png', 'neutral': True}}
            data = {'note': '</script>\u2028&', 'n': 3}
            path = saver.write_manifest(data)
            script = 'global.window = global; require(process.argv[1]); process.stdout.write(JSON.stringify(window.LESSON_FIGURES));'
            out = subprocess.run(['node', '-e', script, str(path)], capture_output=True, text=True, check=True).stdout
            self.assertEqual(json.loads(out), {'figs': saver.figs, 'data': {'demo': data}})
            self.assertEqual(list(Path(tmp).glob('js/figs/.*')), [], 'the manifest is replaced in one step')


@unittest.skipUnless(HAS_PIL, 'needs Pillow')
class SaverTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(V.set_lang, 'ru')
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_one_image_per_language_or_one_for_all(self):
        from PIL import Image

        saver = V.Saver(self.tmp, 'demo')
        entry = saver.render('a', lambda: Image.new('RGB', (30, 20), 'white'), info={'r': 0.25})
        self.assertEqual(entry['langs'], ['ru', 'en'])
        self.assertEqual((entry['w'], entry['h'], entry['info']), (30, 20, {'r': 0.25}))
        saver.render('b', lambda: png(8, 6), neutral=True)
        self.assertTrue(saver.figs['demo/b']['neutral'])
        names = sorted(p.name for p in (self.tmp / 'assets/figs/demo').iterdir())
        self.assertEqual(names, [f'a.en.{saver.ext}', f'a.ru.{saver.ext}', f'b.all.{saver.ext}'])
        self.assertEqual(V.lang(), 'ru', 'render() restores the language')
        with self.assertRaises(ValueError):
            saver.render('b', lambda: png(8, 6))
        with self.assertRaises(ValueError):
            saver.render('c', lambda: png(), info={'x': float('nan')})
        with self.assertRaises(TypeError):
            saver.render('d', lambda: png(), info={'x': object()})
        with self.assertRaises(TypeError):
            saver.render('e', lambda: png(), info={1: 'one', 'two': 2})    # keys the manifest cannot sort
        self.assertFalse(any(p.name.startswith(('c.', 'd.', 'e.')) for p in (self.tmp / 'assets/figs/demo').iterdir()),
                         'a figure whose numbers the page cannot read is not written')

    def test_transparent_and_16_bit_images(self):
        from PIL import Image

        saver = V.Saver(self.tmp, 'demo', image_format='png')
        saver.render('t', lambda: Image.new('RGBA', (4, 4), (0, 0, 0, 0)))
        self.assertEqual(len([n for n in saver.notes if 'transparent background' in n]), 1, 'one note, not one per language')
        self.assertEqual(V._flatten(Image.new('I;16', (4, 4), 32768)).getpixel((0, 0)), (128, 128, 128))

    def test_accepted_inputs_and_transparency(self):
        from PIL import Image

        class Displayable:
            def _repr_png_(self):
                return png(5, 5)

        path = self.tmp / 'figure.png'
        path.write_bytes(png(7, 3))
        self.assertEqual(V.to_image(path).size, (7, 3))
        self.assertEqual(V.to_image(str(path)).size, (7, 3))
        self.assertEqual(V.to_image(png(6, 2)).size, (6, 2))
        self.assertEqual(V.to_image(Displayable()).size, (5, 5))
        with self.assertRaises(TypeError):
            V.to_image(b'<svg xmlns="http://www.w3.org/2000/svg"/>')
        with self.assertRaises(TypeError):
            V.to_image(object())
        clear = Image.new('RGBA', (2, 2), (255, 255, 255, 255))
        self.assertEqual(V._flatten(clear).mode, 'RGB')
        clear.putpixel((0, 0), (0, 0, 0, 0))
        self.assertEqual(V._flatten(clear).mode, 'RGBA')

    def test_plotly_and_altair_figures_are_saved_at_the_lesson_size(self):
        calls = {}

        def to_image(spec, format, width, height, scale):
            calls['plotly'] = (spec, format, width, height, scale)
            return png(round(width * scale), round(height * scale))

        plotly, plotly_io = types.ModuleType('plotly'), types.ModuleType('plotly.io')
        plotly_io.to_image, plotly.io = to_image, plotly_io
        layout = {'title': {'text': 't'}}
        Figure = type('Figure', (), {'__module__': 'plotly.graph_objs._figure', 'to_dict': lambda self: {'data': [], 'layout': layout}})
        options = []

        class Chart:
            __module__ = 'altair.vegalite.v5.api'

            def save(self, fp, scale_factor):
                calls['altair'] = scale_factor
                Path(fp).write_bytes(png(10, 4))

        altair = types.ModuleType('altair')
        altair.renderers = types.SimpleNamespace(set_embed_options=lambda **kw: options.append(kw))
        with mock.patch.dict(sys.modules, {'plotly': plotly, 'plotly.io': plotly_io, 'altair': altair}):
            image = V.to_image(Figure(), size=V.SLOT, code='ru')
            spec, fmt, width, height, scale = calls['plotly']
            self.assertEqual((fmt, width, height, scale, image.size), ('png', 800, 463, 1.8, (1440, 833)))
            self.assertEqual(spec['layout']['separators'], ',\u2009')
            self.assertNotIn('separators', layout, "the author's figure is not changed")
            V.to_image(Figure(), code='en')
            self.assertEqual(calls['plotly'][0]['layout']['separators'], '.,')
            self.assertEqual(V.to_image(Chart(), code='ru').size, (10, 4))
            self.assertEqual(calls['altair'], 1.8)
            self.assertEqual([o['format_locale'] for o in options], ['ru-RU', 'en-US'], 'the locale returns to en-US')


def lesson_with_figures(tmp: Path) -> Path:
    """A minimal lesson folder: the figure tools, a page that loads the manifest and nothing else."""
    lesson = tmp / 'lesson'
    shutil.copytree(FIGURES, lesson / 'figures', ignore=shutil.ignore_patterns('__pycache__', 'examples', '*.ipynb'))
    (lesson / 'index.html').write_text('<script src="js/lib/figures.js"></script>\n<script src="js/figs/s1.js"></script>\n')
    return lesson


@unittest.skipUnless(HAS_PIL, 'needs Pillow')
class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.lesson = lesson_with_figures(self.tmp)
        (self.lesson / 'figures/s1.py').write_text('def render(saver):\n    pass\n')
        saver = V.Saver(self.lesson, 's1')
        saver.render('a', lambda: png(30, 20))
        saver.render('b', lambda: png(10, 10), neutral=True)
        saver.write_manifest({})
        self.root = self.lesson / 'assets/figs/s1'
        self.ext = saver.ext

    def test_a_complete_lesson_has_no_problems(self):
        self.assertEqual(C.check(self.lesson), [])

    def test_each_problem_is_named(self):
        (self.root / f'a.en.{self.ext}').unlink()
        (self.root / 'old.ru.webp').write_bytes(png())
        (self.root / f'b.all.{self.ext}').write_bytes(png(3, 3))
        (self.lesson / 'index.html').write_text('<script src="js/figs/s1.js"></script>')
        (self.lesson / 'figures/s1.py').unlink()
        text = '\n'.join(C.check(self.lesson, budget_kb=0.001))
        for expected in ('missing assets/figs/s1/a.en', 'old.ru.webp is in no manifest', 'is 3x3, recorded 10x10',
                         'above the budget', 'has no figures/s1.py', 'does not load js/lib/figures.js'):
            self.assertIn(expected, text)


@unittest.skipUnless(HAS_MPL, 'needs matplotlib and Pillow')
class MatplotlibTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(V.set_lang, 'ru')

    def test_russian_axes_get_decimal_commas(self):
        V.notebook_style()
        fig, ax = V.figure((3, 2))
        ax.plot([0, 0.5, 1], [0, 0.25, 1])
        image, texts = V.render_image(fig, dpi=50, code='ru')
        self.assertEqual(image.size, (150, 100))
        self.assertTrue(any(',' in t for t in texts), texts)
        self.assertEqual(V.language_notes(texts, 'ru'), [])

    def test_a_seaborn_objects_plot_is_drawn_at_the_requested_size(self):
        class Plot:                                   # the part of seaborn.objects.Plot the adapter uses
            __module__ = 'seaborn._core.plot'

            def on(self, target):
                self.target = target
                return self

            def plot(self):
                self.target.add_subplot().plot([0, 1], [1, 0])
                return self

        image, _ = V.render_image(Plot(), dpi=40, size=(5, 2), code='en')
        self.assertEqual(image.size, (200, 80))

    def test_decimal_commas_keep_tick_settings_and_reach_every_axis(self):
        import matplotlib.pyplot as plt

        V.notebook_style()
        fig, ax = V.figure((4, 3))
        ax.plot([5000, 35000], [0.5, 2.5])
        ax.ticklabel_format(axis='x', style='sci', scilimits=(0, 0))
        inset = ax.inset_axes([0.6, 0.6, 0.3, 0.3])
        inset.plot([0, 1], [0, 0.5])
        twin = ax.twinx()
        twin.plot([5000, 35000], [0.1, 0.3])
        V.decimal_commas(fig)
        fig.canvas.draw()
        labels = lambda axis: [t.get_text() for t in axis.get_ticklabels()]
        self.assertTrue(any(',' in s for s in labels(ax.xaxis)) and ax.xaxis.get_offset_text().get_text(),
                        'scientific ticks keep their limits and offset: ' + repr(labels(ax.xaxis)))
        for axis in (inset.yaxis, twin.yaxis):
            self.assertTrue(any(',' in s for s in labels(axis)), labels(axis))
        plt.close(fig)

    def test_every_language_draws_with_the_same_random_state(self):
        import numpy as np

        def jitter():
            fig, ax = V.figure((2, 2))
            ax.scatter(np.random.rand(30), np.random.rand(30))
            ax.set_axis_off()
            return fig

        with tempfile.TemporaryDirectory() as tmp:
            V.Saver(tmp, 's').render('j', jitter)
            first, second = (p.read_bytes() for p in sorted((Path(tmp) / 'assets/figs/s').iterdir()))
            self.assertEqual(first, second, 'the Russian and English images show the same points')

    def run_render(self, lesson, *args):
        env = {**os.environ, 'MPLBACKEND': 'Agg'}
        return subprocess.run([sys.executable, str(lesson / 'figures/render.py'), *args], capture_output=True, text=True, env=env)

    def test_render_check_determinism_and_a_failing_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            scene = lesson / 'figures/s1.py'
            scene.write_text(
                'import vlk_figures as V\nfrom vlk_figures import num, tr\n\n'
                'def line(k):\n    fig, ax = V.figure((3, 2))\n    ax.plot([0, 1], [0, k])\n'
                '    ax.set_title(tr("наклон ", "slope ") + num(k))\n    return fig\n\n'
                'def cloud():\n    fig, ax = V.figure((2, 2))\n    ax.scatter([0, 1, 2], [2, 0, 1])\n    ax.set_axis_off()\n    return fig\n\n'
                'def render(saver):\n    saver.render("a", lambda: line(0.5), info={"k": 0.5})\n'
                '    saver.render("b", cloud, neutral=True)\n    return {"n": 3}\n')
            first = self.run_render(lesson)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn('s1: 2 figures', first.stdout)
            self.assertNotIn('note:', first.stdout)
            checked = self.run_render(lesson, '--check')
            self.assertEqual(checked.returncode, 0, checked.stderr)
            figs, data = C.read_manifest(lesson / 'js/figs/s1.js')
            self.assertEqual(data, {'n': 3})
            self.assertEqual(figs['s1/a']['info'], {'k': 0.5})
            digest = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (lesson / 'assets/figs/s1').iterdir()}
            before = digest()
            self.assertEqual(self.run_render(lesson, 's1').returncode, 0)
            self.assertEqual(digest(), before, 'drawing twice gives the same bytes')
            scene.write_text(scene.read_text().replace('    saver.render("b", cloud, neutral=True)\n', '    raise RuntimeError("broken")\n'))
            failed = self.run_render(lesson)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn('broken', failed.stderr)
            self.assertEqual(digest(), before, 'a failing scene keeps its previous figures')
            self.assertEqual(list(lesson.glob('.figures-*')), [], 'no temporary folder is left behind')
            unknown = self.run_render(lesson, 's9')
            self.assertEqual(unknown.returncode, 2)

    def test_data_the_page_cannot_read_keeps_the_previous_figures(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            scene = lesson / 'figures/s1.py'
            scene.write_text('import numpy as np\nimport vlk_figures as V\n\nN = 3\n\n'
                             'def dot():\n    fig, ax = V.figure((2, 2))\n    ax.plot([0, 1], [0, 1])\n    return fig\n\n'
                             'def render(saver):\n    saver.render("a", dot)\n    return {"n": N}\n')
            self.assertEqual(self.run_render(lesson).returncode, 0)
            manifest = (lesson / 'js/figs/s1.js').read_text()
            images = {p.name: p.read_bytes() for p in (lesson / 'assets/figs/s1').iterdir()}
            scene.write_text(scene.read_text().replace('N = 3', 'N = np.int64(3)'))
            failed = self.run_render(lesson)
            self.assertEqual(failed.returncode, 1)
            self.assertIn('int64', failed.stderr)
            self.assertEqual((lesson / 'js/figs/s1.js').read_text(), manifest)
            self.assertEqual({p.name: p.read_bytes() for p in (lesson / 'assets/figs/s1').iterdir()}, images)
            self.assertEqual(list(lesson.glob('.figures-*')), [], 'no temporary folder is left behind')

    def test_a_style_at_the_top_of_a_scene_stays_in_that_scene_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            body = 'import matplotlib\n{top}\n\ndef render(saver):\n    return {{"lw": matplotlib.rcParams["lines.linewidth"]}}\n'
            (lesson / 'figures/s1.py').write_text(body.format(top='matplotlib.rcParams["lines.linewidth"] = 7'))
            (lesson / 'figures/s2.py').write_text(body.format(top=''))
            result = self.run_render(lesson)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s1.js')[1], {'lw': 7})
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s2.js')[1], {'lw': 1.5})

    def test_a_scene_may_set_its_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            (lesson / 'figures/s1.py').write_text(
                'import vlk_figures as V\n\nDPI = 90\n\n'
                'def blank():\n    fig, ax = V.figure((2, 1))\n    ax.set_axis_off()\n    return fig\n\n'
                'def render(saver):\n    saver.render("a", blank, neutral=True)\n')
            result = self.run_render(lesson)
            self.assertEqual(result.returncode, 0, result.stderr)
            entry = C.read_manifest(lesson / 'js/figs/s1.js')[0]['s1/a']
            self.assertEqual((entry['w'], entry['h'], entry['dpi']), (180, 90, 90))
            (lesson / 'figures/s1.py').write_text((lesson / 'figures/s1.py').read_text().replace('DPI = 90', 'DPI = "high"'))
            refused = self.run_render(lesson)
            self.assertEqual(refused.returncode, 1)
            self.assertIn('DPI must be a number', refused.stderr)

    def test_one_failing_scene_does_not_stop_the_others(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            (lesson / 'figures/s1.py').write_text('def render(saver):\n    raise RuntimeError("broken")\n')
            (lesson / 'figures/s2.py').write_text('def render(saver):\n    return {"ok": True}\n')
            result = self.run_render(lesson)
            self.assertEqual(result.returncode, 1)
            self.assertIn('s1: not drawn', result.stderr)
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s2.js')[1], {'ok': True})

    def test_a_file_that_cannot_be_parsed_stops_only_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            (lesson / 'figures/s1.py').write_text('def render(saver):\n    return {"ok": 1}\n')
            (lesson / 'figures/s2.py').write_text('def render(saver)\n    return {}\n')
            named = self.run_render(lesson, 's1')
            self.assertEqual(named.returncode, 0, named.stderr)
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s1.js')[1], {'ok': 1})
            (lesson / 'js/figs/s1.js').unlink()
            every = self.run_render(lesson)
            self.assertEqual(every.returncode, 1, every.stderr)
            self.assertIn('figures/s2.py cannot be read', every.stderr)
            self.assertIn('s2: not drawn', every.stderr)
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s1.js')[1], {'ok': 1}, 'the healthy scene is drawn')
            self.assertEqual(self.run_render(lesson, 's2').returncode, 1)
            with self.assertRaisesRegex(ValueError, 'figures/s2.py'):
                V.render_scenes(lesson_dir=lesson)

    def in_process(self, lesson: Path) -> None:
        """Undo what drawing in this process leaves behind: the lesson's figures/ on the import path, its modules."""
        figures = str((lesson / 'figures').resolve())
        self.addCleanup(lambda: sys.path.remove(figures) if figures in sys.path else None)
        for name in ('helper', 'vlk_scene_s1'):
            self.addCleanup(sys.modules.pop, name, None)

    def test_an_edited_scene_and_helper_are_read_from_their_source(self):
        import py_compile
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            self.in_process(lesson)
            helper, scene = lesson / 'figures/helper.py', lesson / 'figures/s1.py'
            helper.write_text('VALUE = 1\n')
            scene.write_text('import helper\n\nSTEP = 1\n\ndef render(saver):\n    return {"step": STEP, "value": helper.VALUE}\n')
            V.render_scene('s1', lesson)
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s1.js')[1], {'step': 1, 'value': 1})
            for path, old, new in ((helper, 'VALUE = 1', 'VALUE = 2'), (scene, 'STEP = 1', 'STEP = 2')):
                py_compile.compile(str(path), cfile=importlib.util.cache_from_source(str(path)), doraise=True,
                                   invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
                stat = path.stat()
                path.write_text(path.read_text().replace(old, new))          # the same size
                os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))       # and time: the cached bytecode looks current
            V.render_scene('s1', lesson)
            self.assertEqual(C.read_manifest(lesson / 'js/figs/s1.js')[1], {'step': 2, 'value': 2})

    def test_a_manifest_that_cannot_be_replaced_keeps_the_previous_figures(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            self.in_process(lesson)
            scene = lesson / 'figures/s1.py'
            scene.write_text('import vlk_figures as V\n\nK = 1\n\n'
                             'def line():\n    fig, ax = V.figure((2, 1))\n    ax.plot([0, 1], [0, K])\n    return fig\n\n'
                             'def render(saver):\n    saver.render("a", line, neutral=True)\n    return {"k": K}\n')
            V.render_scene('s1', lesson)
            manifest, folder = lesson / 'js/figs/s1.js', lesson / 'assets/figs/s1'
            before = manifest.read_text()
            images = {p.name: p.read_bytes() for p in folder.iterdir()}
            scene.write_text(scene.read_text().replace('K = 1', 'K = 3'))
            replace = os.replace

            def refuse_manifest(src, dst, *args, **kwargs):
                if str(dst).endswith(os.path.join('js', 'figs', 's1.js')):
                    raise PermissionError('read-only')
                return replace(src, dst, *args, **kwargs)

            with mock.patch('os.replace', refuse_manifest), self.assertRaises(PermissionError):
                V.render_scene('s1', lesson)
            self.assertEqual(manifest.read_text(), before)
            self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, images, 'the previous images are back')
            self.assertEqual(list(lesson.glob('.figures-*')), [], 'no temporary folder is left behind')

    def test_a_module_named_like_a_standard_module_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            (lesson / 'figures/statistics.py').write_text('def render(saver):\n    return {}\n')
            result = self.run_render(lesson)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('figures/statistics.py', result.stderr)
            self.assertIn('figures/statistics.py is named like a Python standard module', '\n'.join(C.check(lesson)))

    @unittest.skipUnless(importlib.util.find_spec('seaborn'), 'needs seaborn')
    def test_the_shipped_example_draws_and_checks_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            lesson = lesson_with_figures(Path(tmp))
            shutil.copy(FIGURES / 'examples/demo.py', lesson / 'figures/demo.py')
            (lesson / 'index.html').write_text('<script src="js/lib/figures.js"></script>\n<script src="js/figs/demo.js"></script>\n')
            result = self.run_render(lesson, 'demo')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('note:', result.stdout)
            self.assertNotIn('problem:', result.stderr)
            figs, data = C.read_manifest(lesson / 'js/figs/demo.js')
            self.assertEqual(sorted(figs), ['demo/cloud', 'demo/curve', 'demo/line', 'demo/outlier'])
            self.assertEqual(data, {'n': 40, 'seed': 7})
            curve = figs['demo/curve']['info']
            self.assertGreater(curve['rho'], curve['r'], 'a monotone curve keeps Spearman above Pearson')


if __name__ == '__main__':
    unittest.main()
