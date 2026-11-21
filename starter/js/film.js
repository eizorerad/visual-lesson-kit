/* A continuous, state-painted visual vocabulary. Coordinates are stage units. */
(function(g){
'use strict';
const s=D.dom.s,h=D.dom.h;
// Writes compare against the element's current value: identical frames and
// unchanged actors then cause no DOM mutation, style invalidation or observer work.
function put(el,name,value){const next=String(value);if(el.getAttribute(name)!==next)el.setAttribute(name,next);return el;}
function opacity(el,a){
 const value=String(Math.max(0,Math.min(1,a))),events=a>.01?'':'none';
 if(el.style.opacity!==value)el.style.opacity=value;
 if(el.style.pointerEvents!==events)el.style.pointerEvents=events;
 if(el instanceof HTMLElement){const inert=a<.99;if(el.inert!==inert)el.inert=inert;}
 return el;
}
function label(parent,x,y,value,size=26,color=C.white,anchor='middle'){
 const el=T.text(x,y,value,size,color,anchor);parent.append(el);return el;
}
function line(parent,x1,y1,x2,y2,color=C.grey,width=2,dash=''){
 const el=s('line',{x1,y1,x2,y2,stroke:color,'stroke-width':width,'stroke-linecap':'round','stroke-dasharray':dash});parent.append(el);return el;
}
function seg(el,x1,y1,x2,y2,width){put(el,'x1',x1);put(el,'y1',y1);put(el,'x2',x2);put(el,'y2',y2);if(width!==undefined)put(el,'stroke-width',width);}
function dot(parent,x,y,r=6,color=C.gold){const el=s('circle',{cx:x,cy:y,r,fill:color});parent.append(el);return el;}
function pos(el,x,y){put(el,'cx',x);put(el,'cy',y);}
function at(el,x,y){put(el,'transform',`translate(${x} ${y})`);}
/* The shaft keeps the requested endpoints as attributes but is painted only up to the base of the head,
   with a flat cap: no round blob shows past the tip, whatever the stroke width. */
function arrow(parent,color=C.gold,width=4){
 const q=s('g'),shaft=line(q,0,0,0,0,color,width),head=s('path',{fill:color});shaft.setAttribute('stroke-linecap','butt');q.append(head);parent.append(q);
 return {g:q,shaft,head,set(x1,y1,x2,y2){seg(shaft,x1,y1,x2,y2);const len=Math.hypot(x2-x1,y2-y1),a=Math.atan2(y2-y1,x2-x1),l=Math.min(Math.max(14,width*3),len/2),w=l*.46;shaft.setAttribute('stroke-dasharray',len>0?`${Math.max(0,len-l+Math.min(1,l)).toFixed(2)} ${(len+1).toFixed(2)}`:'');head.setAttribute('d',`M${x2},${y2} L${x2-l*Math.cos(a)+w*Math.sin(a)},${y2-l*Math.sin(a)-w*Math.cos(a)} L${x2-l*Math.cos(a)-w*Math.sin(a)},${y2-l*Math.sin(a)+w*Math.cos(a)} Z`);}};
}
/* A frame with square corners: a hairline by default and never heavier than 2 px. */
function frame(parent,box,attrs={}){
 if(!box||![box.x,box.y,box.width,box.height].every(Number.isFinite))throw new TypeError('frame box must contain finite x, y, width and height');
 const look=Object.assign({x:box.x,y:box.y,width:box.width,height:box.height,fill:'none',stroke:C.dim,'stroke-width':1},attrs,{rx:0});
 if(+look['stroke-width']>2)look['stroke-width']=2;
 const el=s('rect',look);parent.append(el);return el;
}
function path(parent,points,color=C.gold,width=3){const el=s('path',{d:points.map((p,i)=>(i?'L':'M')+p.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':width,'stroke-linejoin':'round','stroke-linecap':'round'});parent.append(el);return el;}
function stage(ctx,title=(g.LESSON||{}).title||'Интерактивный урок',kicker=(g.LESSON||{}).kicker||'',source=((g.LESSON||{}).source||{}).label||'Учебная схема · данные иллюстративные'){
 const root=h('section.scene.film-scene',{'aria-label':title});const svg=s('svg.film-viz',{viewBox:'0 0 1280 720',width:1280,height:720,role:'img','aria-label':title});root.append(svg);
 const chapterText=String(kicker).replace(/^\d+(?:\s*\/\s*\d+)?\s*[·]\s*/,''),count=D.deck.count?D.deck.count():null;
 const eyebrow=h('div.film-kicker',{hidden:true},Number.isInteger(ctx.index)&&count?(ctx.index+1)+' / '+count+' · '+chapterText:chapterText),heading=h('h1.film-title',{},title),cap=h('div.film-caption'),src=h('div.film-source',{hidden:true},source);root.append(eyebrow,heading,cap,src);
 if(g.L){
  g.L.contract(heading,{id:'stage.title',box:{x:60,y:44,width:1160,height:100},space:root,measure:'content'});
  g.L.contract(cap,{id:'stage.caption',box:{x:90,y:620,width:1100,height:70},space:root,measure:'content'});
  g.L.watch(root,ctx);
 }
 return {root,svg,heading,cap,src,caption(v){cap.innerHTML=v;},title(v){heading.innerHTML=v;},label:(...a)=>label(svg,...a)};
}
// A step can contain ordered phases without creating or replacing actors.
function phase(t,start=0,end=1){
 if(![t,start,end].every(Number.isFinite)||end<=start)throw new RangeError('phase requires finite progress and an increasing interval');
 const q=Math.max(0,Math.min(1,(t-start)/(end-start)));
 return q===0||q===1?q:q*q*(3-2*q);
}
const strokeSources=new WeakMap();
function revealStroke(el,t){
 if(!Number.isFinite(t)||!el||typeof el.setAttribute!=='function')throw new TypeError('revealStroke needs an SVG stroke and finite progress');
 const q=Math.max(0,Math.min(1,t));
 if(!strokeSources.has(el))strokeSources.set(el,['pathLength','stroke-dasharray','stroke-dashoffset'].map(k=>[k,el.getAttribute(k)]));
 if(q===1){strokeSources.get(el).forEach(([k,value])=>value===null?el.removeAttribute(k):el.setAttribute(k,value));}
 else{el.setAttribute('pathLength',1);el.setAttribute('stroke-dasharray','1 1');el.setAttribute('stroke-dashoffset',1-q);}
 opacity(el,q===0?0:1);return el;
}
function growArrow(a,x1,y1,x2,y2,t){
 if(![x1,y1,x2,y2,t].every(Number.isFinite))throw new TypeError('growArrow coordinates and progress must be finite');
 const q=Math.max(0,Math.min(1,t));a.set(x1,y1,x1+(x2-x1)*q,y1+(y2-y1)*q);opacity(a.g,q===0?0:1);return a;
}
function tween(state,patch,paint,duration=1700){const initial={};Object.keys(patch).forEach(k=>initial[k]=state[k]);return A.run(t=>{Object.keys(patch).forEach(k=>state[k]=initial[k]+(patch[k]-initial[k])*t);paint();},{duration});}
/* A local interaction supersedes only this controller's frames/completion.
   The shared scheduler may still drain an invalidated (now inert) tween. */
function driver(state,paint){
 if(!state||typeof state!=='object'||Array.isArray(state)||typeof paint!=='function')throw new TypeError('driver needs a numeric state object and paint function');
 const fields=Object.keys(state);
 if(fields.some(k=>!Number.isFinite(state[k])))throw new TypeError('driver state must be finite numbers');
 let version=0,disposed=false,pending=null;
 function patchKeys(patch){
  if(disposed)throw new Error('driver is disposed');
  if(!patch||typeof patch!=='object'||Array.isArray(patch))throw new TypeError('driver patch must be an object');
  const keys=Object.keys(patch);
  if(keys.some(k=>!fields.includes(k)||!Number.isFinite(patch[k])||!Number.isFinite(state[k])))throw new TypeError('driver patch must name existing finite numeric fields');
  return keys;
 }
 function cancel(){version++;if(pending){const previous=pending;pending=null;previous.resolve({completed:false});}}
 function set(patch){const keys=patchKeys(patch);cancel();keys.forEach(k=>state[k]=patch[k]);paint();}
 function to(patch,options={}){
  const keys=patchKeys(patch);
  if(!options||typeof options!=='object')throw new TypeError('driver options must be an object');
  const duration=options.duration===undefined?1700:options.duration,after=options.after,ease=options.ease;
  if(!Number.isFinite(duration)||duration<0)throw new TypeError('duration must be finite and nonnegative');
  if(after!==undefined&&typeof after!=='function')throw new TypeError('after must be a function');
  if(ease!==undefined&&typeof ease!=='function'&&!['linear','smooth','in','out','thereAndBack'].includes(ease))throw new TypeError('ease must name an easing curve or be a function');
  const initial={},target={};keys.forEach(k=>{initial[k]=state[k];target[k]=patch[k];});
  cancel();const id=version;
  return new Promise((resolve,reject)=>{
   pending={resolve};
   A.run(t=>{
    if(disposed||id!==version)return;
    // An unchanged field must not drift by floating-point rounding: cached camera
    // geometry and anchored labels rely on an actually stationary view.
    try{keys.forEach(k=>state[k]=t===1||initial[k]===target[k]?target[k]:(1-t)*initial[k]+t*target[k]);paint();}
    catch(error){if(id===version){version++;pending=null;}reject(error);}
   },{duration,...(ease===undefined?{}:{ease})}).then(()=>{
    if(disposed||id!==version)return;
    pending=null;
    try{if(after)after();resolve({completed:true});}catch(error){reject(error);}
   },error=>{if(id===version){pending=null;reject(error);}});
  });
 }
 function dispose(){if(!disposed){cancel();disposed=true;}}
 return {set,to,cancel,dispose};
}
function step(ctx,v,state,patch,paint,caption,duration=1700){ctx.step(()=>{if(caption!==undefined)v.caption(caption);return tween(state,patch,paint,duration);});}
function group(parent){const el=s('g');parent.append(el);return el;}
function image(parent,file,x,y,w,height,alt){const el=s('image',{href:D.assets.url(file),x,y,width:w,height,preserveAspectRatio:'xMidYMid meet',role:'img','aria-label':alt});parent.append(el);return el;}
function cell(parent,x,y,r=30,color=C.gold,id=''){
 const q=s('g',{'data-cell-id':id});const membrane=s('path',{d:`M ${r},0 C ${r},${.61*r} ${.45*r},${1.04*r} 0,${r} C ${-.64*r},${.96*r} ${-1.02*r},${.46*r} ${-r},0 C ${-.98*r},${-.59*r} ${-.46*r},${-1.06*r} 0,${-r} C ${.58*r},${-.98*r} ${1.03*r},${-.52*r} ${r},0 Z`,fill:color,'fill-opacity':.055,stroke:color,'stroke-width':2});q.append(membrane);const nucleus=s('ellipse',{cx:-r*.12,cy:r*.1,rx:r*.27,ry:r*.22,fill:color,'fill-opacity':.14,stroke:color,'stroke-opacity':.5});q.append(nucleus);parent.append(q);at(q,x,y);return {g:q,membrane,nucleus};
}
function grid(parent,ox,oy,k,xmin=-1,xmax=3,ymin=-3,ymax=1){const q=group(parent);for(let x=xmin;x<=xmax;x++)line(q,ox+k*x,oy-k*ymin,ox+k*x,oy-k*ymax,x===0?'var(--color-muted)':'var(--color-bg)',x===0?1.7:1);for(let y=ymin;y<=ymax;y++)line(q,ox+k*xmin,oy-k*y,ox+k*xmax,oy-k*y,y===0?'var(--color-muted)':'var(--color-bg)',y===0?1.7:1);return q;}
function note(html,anchor='',url){return T.note(html,anchor,url);}
/* A recap scene for a figure or a result: how to read it, one to three numbered takeaways revealed one per step,
   and what they mean. def: {title,kicker,source,chartTitle,read,readLabel,points:[[head,body],…],meaning,meaningLabel,
   captions:[points+2],chart(svg,box)->paint(k)}. Texts are source strings; translate them with D.i18n.pack. */
function recap(ctx,def){
 const n=def&&Array.isArray(def.points)?def.points.length:0;
 if(n<1||n>3)throw new RangeError('recap takes one to three points');
 if(!Array.isArray(def.captions)||def.captions.length!==n+2)throw new RangeError('recap needs one caption per state: points + 2');
 const v=stage(ctx,def.title,def.kicker,def.source),svg=v.svg,state={k:0},L=g.L,since=(k,at)=>Math.max(0,Math.min(1,(k-at)*2+1));
 const flat=el=>{el.setAttribute('stroke-linecap','butt');return el;},bold=el=>{el.setAttribute('font-weight',600);return el;};
 if(def.chartTitle)L.textBox(svg,{x:60,y:148,width:570,height:34,text:def.chartTitle,size:17,color:C.gold,weight:600,align:'left',padding:2});
 const paintChart=typeof def.chart==='function'?def.chart(svg,{x:60,y:190,width:560,height:348}):null;
 flat(line(svg,651,154,651,242,C.gold,3));bold(label(svg,668,166,def.readLabel||'Как читать',17,C.gold,'start'));
 L.textBox(svg,{x:662,y:180,width:554,height:60,text:def.read,size:16.5,align:'left',valign:'top',padding:4});
 const cards=def.points.map((p,i)=>{const q=group(svg),y=256+i*96;line(q,650,y-4,1220,y-4,C.dim,1);bold(label(q,668,y+26,String(i+1),30,C.gold));bold(label(q,698,y+25,p[0],21,C.white,'start'));L.textBox(q,{x:696,y:y+38,width:516,height:50,text:p[1],size:16,color:C.grey,align:'left',valign:'top',padding:1});return q;});
 const strip=group(svg);flat(line(strip,60,546,1220,546,C.gold,2));bold(label(strip,62,577,def.meaningLabel||'Что это значит',18,C.gold,'start'));
 L.textBox(strip,{x:240,y:547,width:972,height:60,text:def.meaning,size:18,align:'left',padding:3});
 function paint(){if(paintChart)paintChart(state.k);cards.forEach((q,i)=>opacity(q,since(state.k,i+1)));opacity(strip,since(state.k,n+1));}
 paint();v.caption(def.captions[0]);
 for(let k=1;k<=n+1;k++)step(ctx,v,state,{k},paint,def.captions[k],1200);
 return v.root;
}
g.F={phase,revealStroke,growArrow,stage,label,line,seg,dot,pos,at,put,arrow,frame,recap,path,group,opacity,tween,step,driver,image,cell,grid,note,lerp:(a,b,t)=>a+(b-a)*t,clamp:t=>Math.max(0,Math.min(1,t))};
})(window);
