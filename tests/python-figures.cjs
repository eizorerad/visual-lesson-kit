/* Figures drawn in Python: every project carries the tools, FIG shows the image for the page's language without a
 * repaint, and the one-file export carries the images. The drawing itself is tested in test_python_figures.py. */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { JSDOM } = require('jsdom');

// The format figures/render.py writes: one image per language for t/a, one for every language for t/b.
const MANIFEST = `(function (g) {
 const f = g.LESSON_FIGURES = g.LESSON_FIGURES || { figs: {}, data: {} };
 Object.assign(f.figs, {"t/a":{"dpi":180,"ext":"webp","h":500,"info":{"r":0.5},"langs":["ru","en"],"w":1000},"t/b":{"dpi":180,"ext":"png","h":360,"neutral":true,"w":1800}});
 f.data["t"] = {"n":40};
})(window);
`;
const TOOLS = ['js/lib/figures.js', 'figures/vlk_figures.py', 'figures/vlk_check.py', 'figures/render.py', 'figures/figures.ipynb',
  'figures/examples/demo.py', 'figures/examples/demo-scene.js', 'qa/figures/check.cjs', 'guide/python-figures.md'];

function lesson(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'python-figures-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  execFileSync('python3', [path.resolve(__dirname, '../create.py'), dir, '--template', 'blank', '--lean'], { encoding: 'utf8' });
  return dir;
}

// Add the runtime and the manifest to the page, as the guide asks the author to do.
function wire(dir) {
  fs.mkdirSync(path.join(dir, 'js/figs'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'js/figs/t.js'), MANIFEST);
  const page = path.join(dir, 'index.html'), html = fs.readFileSync(page, 'utf8');
  const entry = '<script src="js/episodes/blank.js"></script>';
  assert.ok(html.includes(entry));
  fs.writeFileSync(page, html.replace(entry, '<script src="js/lib/figures.js"></script>\n    <script src="js/figs/t.js"></script>\n    ' + entry));
}

async function open(t, dir) {
  const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8');
  const { window: w } = new JSDOM(html, { runScripts: 'outside-only', pretendToBeVisual: true, url: 'http://localhost/?lang=ru' });
  t.after(() => w.close());
  await new Promise(resolve => w.document.addEventListener('DOMContentLoaded', resolve, { once: true }));
  for (const script of w.document.querySelectorAll('script[src]')) w.eval(fs.readFileSync(path.join(dir, script.getAttribute('src')), 'utf8'));
  return w;
}

const shown = (w, el) => w.getComputedStyle(el).display !== 'none';
const plain = value => JSON.parse(JSON.stringify(value));   // objects of the page's realm, compared as data
const stageOf = w => w.D.deck.root().querySelector('svg.film-viz');

test('every project carries the Python figure tools, and no page loads them until the author does', t => {
  const dir = lesson(t);
  for (const rel of TOOLS) assert.ok(fs.existsSync(path.join(dir, rel)), rel);
  assert.ok(!fs.readFileSync(path.join(dir, 'index.html'), 'utf8').includes('figures.js'), 'existing pages and exports stay as they were');
  const notebook = JSON.parse(fs.readFileSync(path.join(dir, 'figures/figures.ipynb'), 'utf8'));
  assert.equal(notebook.nbformat, 4);
  assert.ok(notebook.cells.every(cell => cell.cell_type !== 'code' || cell.outputs.length === 0), 'the notebook ships without outputs');
});

test('FIG.figure shows the image for the page language and follows a language switch without a repaint', async t => {
  const dir = lesson(t);
  wire(dir);
  const w = await open(t, dir), stage = stageOf(w);
  const fig = w.FIG.figure(stage, { key: 't/a', x: 60, y: 147, width: 800, height: 400, label: ['Рисунок из блокнота', 'A notebook figure'], id: 'demo' });
  assert.equal(fig.root.getAttribute('role'), 'img');
  assert.equal(fig.root.getAttribute('aria-label'), 'Рисунок из блокнота');
  assert.equal(fig.root.dataset.figure, 'demo');
  const images = () => [...fig.root.querySelectorAll('image.vlk-fig')];
  assert.deepEqual(images().map(im => [im.dataset.lang, im.getAttribute('href')]),
    [['ru', 'assets/figs/t/a.ru.webp'], ['en', 'assets/figs/t/a.en.webp']]);
  assert.deepEqual(['x', 'y', 'width', 'height', 'preserveAspectRatio'].map(a => images()[0].getAttribute(a)), ['60', '147', '800', '400', 'xMidYMid meet']);
  assert.ok(images().every(im => im.getAttribute('aria-hidden') === 'true'), 'the group, not each image, is described');
  assert.deepEqual(images().map(im => shown(w, im)), [true, false]);
  w.document.documentElement.lang = 'de';
  assert.deepEqual(images().map(im => shown(w, im)), [true, false], 'a language without its own image shows the first one');
  w.document.documentElement.lang = 'ru';
  w.D.i18n.setLang('en');
  assert.equal(w.document.documentElement.lang, 'en');
  assert.deepEqual(images().map(im => shown(w, im)), [false, true], 'the switch needs no repaint');
  assert.equal(fig.root.getAttribute('aria-label'), 'A notebook figure');
  assert.deepEqual(plain(fig.info()), { r: 0.5 });
  assert.equal(w.document.querySelectorAll('#vlk-figures-style').length, 1);
});

test('set() swaps between per-language and neutral figures and returns the numbers stored beside them', async t => {
  const dir = lesson(t);
  wire(dir);
  const w = await open(t, dir), stage = stageOf(w);
  const fig = w.FIG.figure(stage, { key: 't/a' });
  assert.deepEqual(plain(fig.box()), plain(w.FIG.AREA), 'the drawing area by default');
  assert.deepEqual(plain(fig.set('t/b')), {});
  const images = [...fig.root.querySelectorAll('image.vlk-fig')];
  assert.deepEqual(images.map(im => [im.dataset.lang, im.getAttribute('href')]), [['all', 'assets/figs/t/b.all.png']]);
  assert.ok(shown(w, images[0]));
  assert.equal(fig.key(), 't/b');
  assert.equal(fig.root.dataset.key, 't/b');
  assert.deepEqual(plain(fig.set('t/a')), { r: 0.5 });
  assert.equal(fig.root.querySelectorAll('image.vlk-fig').length, 2);
  assert.throws(() => fig.set('t/missing'), /figures\/render\.py t and load js\/figs\/t\.js/);
  assert.throws(() => fig.set('../t/a'), { name: 'TypeError' });   // errors of the page's realm
  assert.throws(() => w.FIG.figure(stage, { key: 't/a', width: -1 }), { name: 'RangeError' });
  assert.throws(() => w.FIG.figure(null, { key: 't/a' }), { name: 'TypeError' });
});

test('readers hand out copies, and a figure without a label is hidden from screen readers', async t => {
  const dir = lesson(t);
  wire(dir);
  const w = await open(t, dir), fig = w.FIG.figure(stageOf(w), { key: 't/a' });
  assert.equal(fig.root.getAttribute('aria-hidden'), 'true');
  assert.equal(fig.root.getAttribute('role'), null);
  fig.info().r = 9;
  w.FIG.info('t/a').r = 9;
  fig.set('t/a').r = 9;
  w.FIG.data('t').n = 0;
  assert.equal(w.FIG.info('t/a').r, 0.5, 'changing what a reader returned does not change the manifest');
  assert.equal(w.FIG.data('t').n, 40);
});

test('FIG reads sizes and data: fit, natural, data and the asset map of the one-file export', async t => {
  const dir = lesson(t);
  wire(dir);
  const w = await open(t, dir), FIG = w.FIG;
  assert.deepEqual(plain(FIG.fit('t/b', { x: 0, y: 0, width: 900, height: 900 })), { x: 0, y: 360, width: 900, height: 180 });
  const natural = FIG.natural('t/a', 10, 20);
  assert.equal(natural.width.toFixed(3), (1000 * 100 / 180).toFixed(3));
  assert.equal(natural.height.toFixed(3), (500 * 100 / 180).toFixed(3));
  assert.deepEqual(plain(FIG.data('t')), { n: 40 });
  assert.throws(() => FIG.data('other'), /js\/figs\/other\.js/);
  assert.deepEqual(plain(FIG.keys()), ['t/a', 't/b']);
  assert.ok(FIG.has('t/a') && !FIG.has('t/c'));
  w.LESSON_ASSETS = { 'figs/t/a.ru.webp': 'data:image/webp;base64,UklGRg==' };
  const fig = FIG.figure(stageOf(w), { key: 't/a' });
  assert.equal(fig.root.querySelector('image[data-lang="ru"]').getAttribute('href'), 'data:image/webp;base64,UklGRg==');
});

test('the one-file export carries the runtime, the manifest and every image', t => {
  const dir = lesson(t);
  wire(dir);
  for (const name of ['a.ru.webp', 'a.en.webp', 'b.all.png']) {
    fs.mkdirSync(path.join(dir, 'assets/figs/t'), { recursive: true });
    fs.writeFileSync(path.join(dir, 'assets/figs/t', name), Buffer.from('placeholder ' + name));
  }
  execFileSync('python3', [path.join(dir, 'build/bundle.py')], { cwd: dir, encoding: 'utf8' });
  const bundle = fs.readFileSync(path.join(dir, 'dist/lesson.html'), 'utf8');
  assert.ok(!bundle.includes('<script src='), 'every script is inlined');
  assert.ok(bundle.includes('/* js/lib/figures.js */') || bundle.includes('g.FIG = {'), 'the runtime is inlined');
  for (const key of ['figs/t/a.ru.webp', 'figs/t/a.en.webp', 'figs/t/b.all.png']) assert.ok(bundle.includes(JSON.stringify(key)), key);
});
