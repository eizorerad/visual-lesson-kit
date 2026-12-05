#!/usr/bin/env node
'use strict';
/* Check the figures drawn in Python (figures/, guide/python-figures.md) in a real browser.
 *
 *   node qa/figures/check.cjs [http://127.0.0.1:8000/index.html | dist/lesson.html] [--lang ru,en]
 *
 * 1. Every figure in window.LESSON_FIGURES decodes in every variant at the size its manifest records.
 * 2. At every step of every scene, in every language, each figure on the stage shows exactly one image, the one
 *    for that language (or the one for all languages), inside the drawing area x 60–1220, y 147–610.
 * 3. A lesson opened from a file (the one-file export) loads no image from outside itself.
 * Findings make the exit code 1. Notes (a box whose proportions leave empty margins, a figure shown larger
 * than its pixels) are worth a look but pass. Figures reached only by clicking are covered by check 1.
 * Requires Playwright and an installed browser (PLAYWRIGHT_CHANNEL=chrome selects Google Chrome). */
const path = require('node:path');
const { pathToFileURL } = require('node:url');
let pw; try { pw = require('playwright'); } catch { pw = require(process.env.PLAYWRIGHT_MODULE || 'playwright'); }
const root = path.resolve(__dirname, '../..');

function parse(argv) {
 const options = { target: 'dist/lesson.html', languages: ['ru', 'en'] };
 for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--lang') options.languages = String(argv[++i] || '').split(',').map(s => s.trim()).filter(Boolean);
  else if (argv[i].startsWith('--')) throw new Error('Unknown option ' + argv[i]);
  else options.target = argv[i];
 }
 if (!options.languages.length) throw new Error('--lang needs at least one language code');
 const web = /^https?:\/\//.test(options.target);
 return { ...options, web, url: web ? options.target : pathToFileURL(path.resolve(root, options.target)).href };
}

async function launch() {
 const channel = process.env.PLAYWRIGHT_CHANNEL, configuration = { headless: true, ...(channel ? { channel } : {}) };
 try { return await pw.chromium.launch(configuration); }
 catch (error) { if (channel || !/Executable doesn't exist at/i.test(error.message)) throw error; return pw.chromium.launch({ ...configuration, channel: 'chrome' }); }
}

// In the page: decode every variant of every figure and compare its size with the manifest.
async function decodeAll() {
 const out = [], figs = (window.LESSON_FIGURES || { figs: {} }).figs;
 for (const [key, f] of Object.entries(figs)) {
  for (const code of f.neutral ? ['all'] : f.langs) {
   const img = new Image(); img.src = D.assets.url('figs/' + key + '.' + code + '.' + (f.ext || 'webp'));
   try { await img.decode(); } catch { out.push(key + ' (' + code + '): the image does not decode'); continue; }
   if (img.naturalWidth !== f.w || img.naturalHeight !== f.h) out.push(key + ' (' + code + '): ' + img.naturalWidth + 'x' + img.naturalHeight + ', recorded ' + f.w + 'x' + f.h);
  }
 }
 return { count: Object.keys(figs).length, findings: out };
}

// In the page: every figure group on the current frame.
function inspectStage() {
 const AREA = { x0: 60, y0: 147, x1: 1220, y1: 610 }, eps = .5, findings = [], notes = [];
 const shown = el => { for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.display === 'none' || s.visibility === 'hidden') return false; } return true; };
 for (const group of document.querySelectorAll('#frame g.vlk-figure')) {
  const key = group.dataset.key; if (!key || !shown(group)) continue;
  const visible = [...group.querySelectorAll('image.vlk-fig')].filter(im => getComputedStyle(im).display !== 'none');
  if (visible.length !== 1) { findings.push(key + ': ' + visible.length + ' images shown at once'); continue; }
  const im = visible[0], code = im.dataset.lang, f = FIG.entry(key);
  if (code !== 'all' && code !== document.documentElement.lang) findings.push(key + ': shows the ' + code + ' image on a ' + document.documentElement.lang + ' page');
  const [x, y, w, h] = ['x', 'y', 'width', 'height'].map(a => +im.getAttribute(a));
  if (x < AREA.x0 - eps || y < AREA.y0 - eps || x + w > AREA.x1 + eps || y + h > AREA.y1 + eps) findings.push(key + ': box ' + [x, y, w, h].join(',') + ' leaves the drawing area');
  const used = Math.min(w / f.w, h / f.h), margin = 1 - (f.w * used * f.h * used) / (w * h);
  if (margin > .02) notes.push(key + ': ' + Math.round(margin * 100) + '% of its box is empty margin (FIG.fit or FIG.natural give a box of the same shape)');
  const screen = im.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  if (screen.width * dpr > f.w * 1.05) notes.push(key + ': shown ' + (screen.width * dpr / f.w).toFixed(2) + '× larger than its pixels; draw it at a higher dpi');
 }
 return { findings, notes };
}

async function walk(page, lang) {
 await page.evaluate(code => D.i18n.setLang(code), lang);
 const findings = new Set(), notes = new Set(), scenes = await page.evaluate(() => D.deck.count());
 let frames = 0;
 for (let k = 0; k < scenes; k++) {
  const steps = await page.evaluate(i => { D.deck.show(i, 0); return D.deck.current().steps; }, k);
  for (let s = 0; s <= steps; s++) {
   await page.evaluate(([i, st]) => { D.deck.show(i, st); }, [k, s]);
   await page.waitForFunction(() => { const c = D.deck.current(); return !c || !c.busy; }, null, { timeout: 15000 });
   const r = await page.evaluate(inspectStage);
   r.findings.forEach(t => findings.add('scene ' + (k + 1) + ', step ' + s + ', ' + lang + ': ' + t));
   r.notes.forEach(t => notes.add(lang + ': ' + t));
   frames++;
  }
 }
 return { frames, findings: [...findings], notes: [...notes] };
}

async function main() {
 const options = parse(process.argv.slice(2)), browser = await launch(), outside = [];
 try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  page.on('pageerror', error => outside.push('page error: ' + error.message));
  page.on('request', request => { const u = request.url(); if (!options.web && !/^(data|blob|file):/.test(u)) outside.push('request outside the file: ' + u); else if (!options.web && u.startsWith('file:') && u !== options.url) outside.push('file read outside the lesson: ' + u); });
  await page.goto(options.url, { waitUntil: 'load' });
  await page.waitForFunction(() => window.D && D.deck && D.deck.count() > 0, null, { timeout: 15000 });
  if (!await page.evaluate(() => !!window.FIG)) throw new Error('The page does not load js/lib/figures.js');
  const decoded = await page.evaluate(decodeAll), findings = [...decoded.findings], notes = [];
  let frames = 0;
  for (const lang of options.languages) { const r = await walk(page, lang); frames += r.frames; findings.push(...r.findings); notes.push(...r.notes); }
  findings.push(...outside);
  console.log(decoded.count + ' figures decoded; ' + frames + ' frames in ' + options.languages.join(', ') + '; ' + findings.length + ' findings, ' + notes.length + ' notes');
  findings.forEach(t => console.log('finding: ' + t));
  notes.forEach(t => console.log('note: ' + t));
  process.exitCode = findings.length ? 1 : 0;
 } finally { await browser.close(); }
}

main().catch(error => { console.error(error.message); process.exit(2); });
