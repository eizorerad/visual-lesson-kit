/* Figures drawn in Python (matplotlib, seaborn, pandas, plotly, Altair …) and placed on the stage as images.
 * figures/render.py saves every figure once per language, or once when it has no words, under assets/figs/ and
 * writes js/figs/<scene>.js, which adds the size of each image and the numbers shown beside it to
 * window.LESSON_FIGURES. FIG.figure() puts one SVG <image> per language into a group; style rules show the one
 * for the page's language (the figure's first language stands in for a language it was not drawn in), so a
 * language switch needs no repaint. Buttons switch between figures drawn in advance with set(key): the page
 * computes nothing. Values read from the manifest are copies. Guide: guide/python-figures.md. */
(function (g) {
'use strict';

const AREA = { x: 60, y: 147, width: 1160, height: 463 };   // the stage's drawing area
const STAGE_PPI = 100;                                        // stage pixels per inch of figure, as in a notebook
const LANG = /^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$/;
const NAME = /^[A-Za-z0-9][\w-]*(?:\/[A-Za-z0-9][\w-]*)+$/;

const manifest = () => g.LESSON_FIGURES || { figs: {}, data: {} };
const has = key => Object.prototype.hasOwnProperty.call(manifest().figs, key);
// The manifest holds plain JSON; a scene gets its own copy, so changing it cannot spoil the next visit.
const copy = value => JSON.parse(JSON.stringify(value));

function entry(key) {
 if (typeof key !== 'string' || !NAME.test(key)) throw new TypeError('A figure key looks like "scene/name", got ' + JSON.stringify(key));
 if (!has(key)) {
  const scene = key.split('/')[0];
  throw new Error('No figure "' + key + '": draw it with python3 figures/render.py ' + scene + ' and load js/figs/' + scene + '.js');
 }
 return manifest().figs[key];
}
const variants = f => (f.neutral ? ['all'] : f.langs);
const info = key => copy(entry(key).info || {});

function data(scene) {
 const all = manifest().data;
 if (!Object.prototype.hasOwnProperty.call(all, scene)) throw new Error('No figure data for scene "' + scene + '": load js/figs/' + scene + '.js');
 return copy(all[scene]);
}

/* Two rules per language, added when a figure first needs it. An image drawn for another language stays hidden.
 * The figure's first image (the lesson's source language) carries data-others, the figure's other languages: it
 * hides only on those, so a page in a language the figure was not drawn in still shows one image. */
const styled = new Set();
function style(code) {
 if (styled.has(code)) return;
 if (!LANG.test(code)) throw new RangeError('Unexpected figure language ' + JSON.stringify(code));
 let sheet = document.getElementById('vlk-figures-style');
 if (!sheet) {
  sheet = document.createElement('style');
  sheet.id = 'vlk-figures-style';
  document.head.appendChild(sheet);
 }
 sheet.textContent += 'html:not([lang="' + code + '"]) image.vlk-fig[data-lang="' + code + '"]:not([data-others]){display:none}\n'
  + 'html[lang="' + code + '"] image.vlk-fig[data-others~="' + code + '"]{display:none}\n';
 styled.add(code);
}

// The largest box with the figure's proportions inside box (the drawing area by default), centred.
function fit(key, box) {
 const f = entry(key), b = box || AREA, scale = Math.min(b.width / f.w, b.height / f.h);
 const width = f.w * scale, height = f.h * scale;
 return { x: b.x + (b.width - width) / 2, y: b.y + (b.height - height) / 2, width, height };
}
// The box in which the figure appears as large as in a notebook at 100 %: one inch of figure is 100 stage pixels.
function natural(key, x, y) {
 const f = entry(key), k = STAGE_PPI / (f.dpi || 180);
 return { x, y, width: f.w * k, height: f.h * k };
}

function checkBox(x, y, width, height) {
 [x, y, width, height].forEach(v => { if (!Number.isFinite(v)) throw new TypeError('FIG.figure: x, y, width and height must be numbers'); });
 if (width <= 0 || height <= 0) throw new RangeError('FIG.figure: width and height must be positive');
}

function labelled(root, label) {
 if (!label) { root.setAttribute('aria-hidden', 'true'); return; }   // no description: hidden from screen readers
 root.setAttribute('role', 'img');
 const [source, english] = Array.isArray(label) ? label : [label];
 if (english) D.i18n.pack('en', { strings: { [source]: english } });
 root.setAttribute('aria-label', source);
}

/* FIG.figure(parent, {key, x, y, width, height, label, id}) → {root, set, key, info, box}
 * label: the figure's description for screen readers, in the lesson's source language, or [ru, en]. Without it
 * the figure is hidden from screen readers, as a decoration. */
function figure(parent, options) {
 const { key, x = AREA.x, y = AREA.y, width = AREA.width, height = AREA.height, label, id } = options || {};
 if (!parent || typeof parent.append !== 'function') throw new TypeError('FIG.figure needs a parent SVG element');
 checkBox(x, y, width, height);
 const root = D.dom.s('g.vlk-figure', { dataset: id ? { figure: id } : {} });
 labelled(root, label);
 parent.append(root);
 let images = [], codes = '', current = null;
 function place(f) {
  const wanted = variants(f);
  if (wanted.join() === codes) return;
  images.forEach(im => im.remove());
  images = wanted.map((code, i) => {
   if (code !== 'all') style(code);
   const dataset = i === 0 && code !== 'all' ? { lang: code, others: wanted.slice(1).join(' ') } : { lang: code };
   const im = D.dom.s('image.vlk-fig', { x, y, width, height, preserveAspectRatio: 'xMidYMid meet', 'aria-hidden': 'true', dataset });
   root.append(im);
   return im;
  });
  codes = wanted.join();
 }
 function set(next) {
  const f = entry(next);
  if (next !== current) {
   place(f);
   variants(f).forEach((code, i) => images[i].setAttribute('href', D.assets.url('figs/' + next + '.' + code + '.' + (f.ext || 'webp'))));
   current = next;
   root.dataset.key = next;
  }
  return copy(f.info || {});
 }
 if (key !== undefined) set(key);
 return { root, set, key: () => current, info: k => info(k === undefined ? current : k), box: () => ({ x, y, width, height }) };
}

g.FIG = { figure, info, data, fit, natural, has, entry, keys: () => Object.keys(manifest().figs), AREA };
})(window);
