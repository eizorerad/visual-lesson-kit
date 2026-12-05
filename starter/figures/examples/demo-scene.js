/* Illustrative example with simulated data: a scene whose pictures are the matplotlib and seaborn figures of
 * figures/examples/demo.py. To try it, copy this file to js/episodes/figures-demo.js and demo.py to
 * figures/demo.py, run python3 figures/render.py demo, and load these three scripts in index.html after
 * js/patterns.js and before js/player.js:
 *   <script src="js/lib/figures.js"></script>
 *   <script src="js/figs/demo.js"></script>
 *   <script src="js/episodes/figures-demo.js"></script>
 * The scene computes nothing: buttons switch between figures drawn in Python, and the numbers beside them come
 * from js/figs/demo.js. Guide: guide/python-figures.md. */
(function () {
'use strict';
const id = 'figures-demo', title = 'Пирсон и Спирмен на одних точках', chapter = 'Рисунки из Python';
const source = 'Учебный пример · смоделированные данные';
const STATES = [
 { key: 'demo/line', label: ['Прямая', 'Line'] },
 { key: 'demo/curve', label: ['Кривая', 'Curve'] },
 { key: 'demo/outlier', label: ['Выброс', 'Outlier'] }
];
// A language switch re-translates text but does not repaint the scene, so every number is registered in both forms.
const tr = (ru, en) => { D.i18n.pack('en', { strings: { [ru]: en } }); return ru; };
const both = x => [N.fmt(x, 2).replace('.', ','), N.fmt(x, 2)];
D.i18n.pack('en', {
 strings: { [title]: 'Pearson and Spearman on the same points', [source]: 'Illustrative example · simulated data' },
 patterns: [{ match: /^(\d+) · Рисунки из Python$/, replace: '$1 · Figures from Python' }],
 notes: { [id]: [
  F.note('Forty simulated points. The picture is a matplotlib figure without words, so one image serves both languages.'),
  F.note('Left, seaborn draws the least-squares line; right, the same points as ranks. Pearson\'s r measures how close the points lie to a straight line, Spearman\'s ρ how close their ranks do.'),
  F.note('A monotone curve keeps ρ near 1 while r drops; one outlier moves r far more than ρ. Every figure was drawn in advance in both languages.')
 ] }
});

D.deck.register({
 id, title, chapter,
 notes: [
  F.note('Сорок смоделированных точек. Рисунок из matplotlib без слов, поэтому одно изображение служит обоим языкам.'),
  F.note('Слева seaborn проводит прямую наименьших квадратов, справа те же точки в рангах. r Пирсона показывает, насколько точки близки к прямой, ρ Спирмена — насколько к ней близки их ранги.'),
  F.note('Монотонная кривая оставляет ρ около 1, а r снижается; один выброс сдвигает r гораздо сильнее, чем ρ. Все рисунки нарисованы заранее на обоих языках.')
 ],
 build(ctx) {
  const v = F.stage(ctx, title, '', source);
  const fig = FIG.figure(v.svg, { key: 'demo/cloud', ...FIG.natural('demo/cloud', 60, 147), label: ['Облако из сорока точек', 'A cloud of forty points'] });
  const numbers = L.textBox(v.svg, { id: 'figures-demo.numbers', x: 880, y: 170, width: 340, height: 250, text: '', size: 24, align: 'left', valign: 'top' });
  numbers.el.style.visibility = 'hidden';       // an empty box neither shows nor counts in the layout audit
  function show(i) {
   const { r, rho } = fig.set(STATES[i].key), [rRu, rEn] = both(r), [pRu, pEn] = both(rho), n = FIG.data('demo').n;
   numbers.el.style.visibility = '';
   numbers.setText(tr('r Пирсона: ' + rRu + '\nρ Спирмена: ' + pRu + '\nточек: ' + n, 'Pearson\'s r: ' + rEn + '\nSpearman\'s ρ: ' + pEn + '\npoints: ' + n));
   [...buttons.children].forEach((b, k) => { b.classList.toggle('is-on', k === i); b.setAttribute('aria-pressed', String(k === i)); });
  }
  const buttons = T.buttons(v.root, STATES.map(s => tr(...s.label)), show, 880, 470);
  buttons.style.maxWidth = '332px';
  L.contract(buttons, { id: 'figures-demo.buttons', box: { x: 874, y: 464, width: 346, height: 120 }, space: v.root, measure: 'content' });
  // Hidden buttons must not catch clicks: opacity alone leaves them active.
  const reveal = on => { F.opacity(buttons, on ? 1 : 0); buttons.style.visibility = on ? '' : 'hidden'; };
  reveal(false);
  v.caption(tr('Насколько тесно связаны x и y?', 'How closely are x and y related?'));
  ctx.step(() => { show(0); v.caption(tr('На прямой оба коэффициента близки к 1.', 'On a straight line both coefficients are close to 1.')); });
  ctx.step(() => { reveal(true); v.caption(tr('Выберите кривую или выброс и сравните r и ρ.', 'Choose the curve or the outlier and compare r and ρ.')); });
  return v.root;
 }
});
})();
