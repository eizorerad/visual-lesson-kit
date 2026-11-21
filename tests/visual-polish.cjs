const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {JSDOM}=require('jsdom');
const base=process.env.LESSON_TEST_DIR||path.join(__dirname,'..','starter');
function fixture(t,files){const d=new JSDOM('<body><svg></svg></body>',{runScripts:'outside-only'});t.after(()=>d.window.close());for(const f of files)d.window.eval(fs.readFileSync(path.join(base,f),'utf8'));return d.window;}

test('an arrow keeps its endpoints but paints the shaft only up to the base of the head, with a flat cap',t=>{
 const w=fixture(t,['js/lib/dom.js','js/film.js']),svg=w.document.querySelector('svg');
 for(const width of [2,4,9]){
  const a=w.F.arrow(svg,'#fff',width);a.set(10,20,110,20);
  assert.equal(a.shaft.getAttribute('stroke-linecap'),'butt');
  assert.equal(+a.shaft.getAttribute('x2'),110);assert.equal(+a.shaft.getAttribute('y2'),20);
  const [drawn,gap]=a.shaft.getAttribute('stroke-dasharray').split(' ').map(Number),head=Math.max(14,width*3);
  assert(Math.abs(drawn-(100-head+1))<1e-6,'the painted shaft ends one pixel inside the head');assert(gap>100,'no second dash is painted');
  assert(head*.46*2>width,'the head is wider than the shaft');
  const xs=a.head.getAttribute('d').match(/-?\d+(\.\d+)?/g).map(Number).filter((_,i)=>i%2===0);
  assert.equal(Math.max(...xs),110,'nothing of the head lies past the tip');
 }
 const zero=w.F.arrow(svg,'#fff',4);zero.set(5,5,5,5);
 assert.equal(zero.shaft.getAttribute('stroke-dasharray'),'');assert(!/NaN|Infinity/.test(zero.head.getAttribute('d')));
});

test('a frame has square corners, a hairline by default and at most a 2 px stroke',t=>{
 const w=fixture(t,['js/lib/dom.js','js/film.js']),svg=w.document.querySelector('svg');w.C={dim:'#555'};
 const plain=w.F.frame(svg,{x:10,y:20,width:300,height:120});
 assert.equal(plain.getAttribute('rx'),'0');assert.equal(plain.getAttribute('stroke-width'),'1');assert.equal(plain.getAttribute('stroke'),'#555');assert.equal(plain.getAttribute('fill'),'none');
 const heavy=w.F.frame(svg,{x:0,y:0,width:10,height:10},{rx:12,'stroke-width':3.5,stroke:'#abc'});
 assert.equal(heavy.getAttribute('rx'),'0');assert.equal(heavy.getAttribute('stroke-width'),'2');assert.equal(heavy.getAttribute('stroke'),'#abc');
 assert.throws(()=>w.F.frame(svg,{x:0,y:0,width:NaN,height:1}),{name:'TypeError'});
});

test('recap validates its points and captions before it builds a stage',t=>{
 const w=fixture(t,['js/lib/dom.js','js/film.js']);
 assert.throws(()=>w.F.recap({}, {points:[],captions:[]}),{name:'RangeError'});
 assert.throws(()=>w.F.recap({}, {points:[['a','b'],['c','d'],['e','f'],['g','h']],captions:[]}),{name:'RangeError'});
 assert.throws(()=>w.F.recap({}, {points:[['a','b']],captions:['only one']}),{name:'RangeError'});
});

test('a label spot avoids the edges, the other nodes and labels placed earlier',t=>{
 const w=fixture(t,['js/lib/dom.js','js/layout.js']);
 const points=[[100,100],[200,100],[100,200]],edges=[[0,1],[0,2]],taken=[];
 const p=w.L.spot(points,edges,0,30,taken);
 const off=(a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],u=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)));return Math.hypot(p[0]-a[0]-u*dx,p[1]-a[1]-u*dy);};
 assert(edges.every(e=>off(points[e[0]],points[e[1]])>29.9),'the label keeps its full radius from both edges');
 assert(!(p[0]>100&&p[1]>100),'the label is not placed between the two edges');
 assert.equal(taken.length,1);assert.deepEqual(Array.from(taken[0]),Array.from(p));
 const q=w.L.spot(points,edges,0,30,taken);
 assert(Math.hypot(p[0]-q[0],p[1]-q[1])>12,'a second label keeps clear of the first');
 const boxed=w.L.spot(points,edges,0,30,[],{x:100,y:100,width:200,height:200});
 assert(boxed[0]>=100&&boxed[1]>=100,'bounds are respected');
 assert.throws(()=>w.L.spot(points,edges,7,30),{name:'TypeError'});assert.throws(()=>w.L.spot(points,edges,0,0),{name:'TypeError'});
 assert.throws(()=>w.L.spot(points,edges,0,30,[],{x:900,y:900,width:1,height:1}),{name:'RangeError'});
});

test('controls and panels of the shared styles have square corners',()=>{
 for(const [file,selectors] of [['css/lesson.css',['.lesson-buttons button,.evidence-button','.evidence-close']],['css/film.css',['.film-scene .lesson-buttons button']]]){
  const css=fs.readFileSync(path.join(base,file),'utf8');
  for(const selector of selectors){const at=css.indexOf(selector);assert(at>=0,selector);const rule=css.slice(at,css.indexOf('}',at));assert(/border-radius:\s*0\b/.test(rule),file+' '+selector);}
 }
});
