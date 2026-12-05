/* qa/figures/check.cjs in Chromium: the shipped demo scene, wired into a lean lesson with placeholder images of the
 * recorded sizes, passes the check from the one-file export, and an image of the wrong size fails it. Drawing the
 * figures themselves is tested in tests/test_python_figures.py. */
const assert = require('node:assert/strict');
const { execFileSync, spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');
const zlib = require('node:zlib');

const create = path.resolve(__dirname, '../../create.py');
const modules = [path.resolve(__dirname, '../../node_modules'), process.env.NODE_PATH].filter(Boolean).join(path.delimiter);
const SIZE = { w: 1440, h: 833, dpi: 180, ext: 'png' };          // 8 × 4.63 inches at 180 dpi, as V.SLOT draws

// A plain RGB PNG of one colour.
function png(width, height, rgb = [255, 255, 255]) {
  const row = Buffer.alloc(1 + width * 3);
  for (let x = 0; x < width; x++) row.set(rgb, 1 + x * 3);
  const chunk = (type, data) => {
    const head = Buffer.alloc(4), body = Buffer.concat([Buffer.from(type, 'ascii'), data]), crc = Buffer.alloc(4);
    head.writeUInt32BE(data.length);
    crc.writeUInt32BE(zlib.crc32(body) >>> 0);
    return Buffer.concat([head, body, crc]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header[8] = 8;                                                // bit depth
  header[9] = 2;                                                // RGB
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', header),
    chunk('IDAT', zlib.deflateSync(Buffer.concat(Array.from({ length: height }, () => row)))), chunk('IEND', Buffer.alloc(0))]);
}

// The demo scene of figures/examples with the manifest render.py would write for it.
function demoLesson(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'python-figures-browser-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  execFileSync('python3', [create, dir, '--template', 'blank', '--lean'], { encoding: 'utf8' });
  const figs = { 'demo/cloud': { ...SIZE, neutral: true } };
  for (const [name, r, rho] of [['line', 0.95, 0.94], ['curve', 0.86, 0.99], ['outlier', 0.41, 0.83]]) {
    figs['demo/' + name] = { ...SIZE, langs: ['ru', 'en'], info: { r, rho } };
  }
  fs.mkdirSync(path.join(dir, 'assets/figs/demo'), { recursive: true });
  for (const [key, f] of Object.entries(figs)) {
    for (const code of f.neutral ? ['all'] : f.langs) {
      fs.writeFileSync(path.join(dir, 'assets/figs', key + '.' + code + '.png'), png(f.w, f.h));
    }
  }
  fs.mkdirSync(path.join(dir, 'js/figs'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'js/figs/demo.js'), '(function (g) {\n const f = g.LESSON_FIGURES = g.LESSON_FIGURES || { figs: {}, data: {} };\n'
    + ' Object.assign(f.figs, ' + JSON.stringify(figs) + ');\n f.data["demo"] = {"n":40,"seed":7};\n})(window);\n');
  fs.copyFileSync(path.join(dir, 'figures/examples/demo-scene.js'), path.join(dir, 'js/episodes/figures-demo.js'));
  const page = path.join(dir, 'index.html'), html = fs.readFileSync(page, 'utf8'), entry = '<script src="js/episodes/blank.js"></script>';
  assert.ok(html.includes(entry));
  fs.writeFileSync(page, html.replace(entry, entry + '\n    <script src="js/lib/figures.js"></script>\n    <script src="js/figs/demo.js"></script>'
    + '\n    <script src="js/episodes/figures-demo.js"></script>'));
  return dir;
}

function check(dir) {
  execFileSync('python3', [path.join(dir, 'build/bundle.py')], { cwd: dir, encoding: 'utf8' });
  return spawnSync(process.execPath, [path.join(dir, 'qa/figures/check.cjs'), 'dist/lesson.html'],
    { cwd: dir, encoding: 'utf8', env: { ...process.env, NODE_PATH: modules }, timeout: 120_000 });
}

test('the demo scene passes the figure check in the one-file export, and a wrong size fails it', t => {
  const dir = demoLesson(t);
  const clean = check(dir);
  assert.equal(clean.status, 0, clean.stdout + clean.stderr);
  assert.match(clean.stdout, /^4 figures decoded; \d+ frames in ru, en; 0 findings, 0 notes$/m);
  fs.writeFileSync(path.join(dir, 'assets/figs/demo/line.en.png'), png(1000, 500));
  const broken = check(dir);
  assert.equal(broken.status, 1, broken.stdout + broken.stderr);
  assert.match(broken.stdout, /finding: demo\/line \(en\): 1000x500, recorded 1440x833/);
});
