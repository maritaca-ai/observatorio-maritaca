"use strict";
const S51Curves = (() => {
  const models = ['s51', 'luna', 'haiku', 'ds1214'];
  const labels = ['S5.1', 'Luna 6', 'Haiku 5.5', 'DeepSeek 1214'];
  const series = models.map(key => 'var(--curve-' + key + ')');
  const brands = {
    s51:    {company:'Maritaca AI', file:'mark.svg'},
    luna:   {company:'OpenAI',      file:'brands/openai.svg'},
    haiku:  {company:'Anthropic',   file:'brands/anthropic.svg'},
    ds1214: {company:'DeepSeek',    file:'brands/deepseek.svg'},
  };
  const research = ['draco', 'researchrubrics'];
  const coding = ['deepswe', 'swev', 'tb21'];
  const portuguese = S5Benchmarks.groups.find(([name]) => name === 'PT-BR')[1];
  const groups = {
    overall: [...research, ...coding, ...S51.agentic, ...portuguese],
    research, coding, portuguese
  };
  const mean = numbers => numbers.reduce((sum,n) => sum+n, 0) / numbers.length;
  const choices = {overall:'avg', research:'avg', coding:'avg', portuguese:'avg'};

  function values(area, key, en) {
    const ids = key === 'avg' ? groups[area] : [key];
    const rows = S51Data.rows;
    return models.map((model, i) => {
      const cells = ids.map(id => rows[id][model]);
      if (cells.some(c => !Number.isFinite(c?.score) || !Number.isFinite(c?.cost))) return null;
      const score = mean(cells.map(c => c.score));
      const cost = mean(cells.map(c => c.cost)) / (en ? S51Data.fx : 1);
      const toolMean = k => mean(cells.map(c => c.web?.[k] ?? 0)) / (en ? S51Data.fx : 1);
      const search = toolMean('search'), read = toolMean('read');
      return {i, name:labels[i], cost, score, search, read, estimated:cells.some(c => c.estimated)};
    }).filter(Boolean);
  }

  function frontier(points) {
    const best = [];
    for (const p of points.slice().sort((a,b) => a.cost-b.cost || b.score-a.score)) {
      if (!best.length || p.score > best.at(-1).score) best.push(p);
    }
    return best;
  }

  function scales(points) {
    const costs = points.map(p => p.cost), scores = points.map(p => p.score);
    const min = Math.min(...costs), max = Math.max(...costs);
    const pad = Math.max(1.38, (max/min)**0.135);
    const low = Math.min(...scores), high = Math.max(...scores);
    const span = Math.max(high-low, 1.5);
    const step = [0.5,1,2,2.5,5,10,20].find(n => n >= span/4);
    let floor = Math.max(0, Math.floor((low - .24*span)/step)*step);
    const ceil = Math.min(100, Math.ceil((high + .24*span)/step)*step);
    floor = Math.max(0, Math.min(floor,ceil - 5*step));
    return {lo:min/pad, hi:max*pad, floor, ceil, step};
  }

  function tickValues(lo,hi,width) {
    const ticks = [];
    const factors = hi/lo > 15 ? [1,2,5] : [1,1.5,2,3,4,5,7];
    for (let power=Math.floor(Math.log10(lo));power<=Math.ceil(Math.log10(hi));power++) {
      for (const m of factors) {
        const value=Number((m*10**power).toPrecision(5));
        if(value < lo || value > hi) continue;
        if(!ticks.length || Math.log(value/ticks.at(-1))/Math.log(hi/lo)*width >= 48) ticks.push(value);
      }
    }
    return ticks;
  }

  function copy(en) {
    const t=(pt,english)=>en ? english : pt;
    const headings = {
      overall:t('Média dos '+groups.overall.length+' benchmarks','Average of '+groups.overall.length+' benchmarks'),
      research:t('Média de pesquisa profunda','Deep research average'),
      coding:t('Média de programação','Coding average'),
      portuguese:t('Média em PT-BR','PT-BR average'),
    };
    const currency=t('R$','US$');
    const format=(v,d=2)=>v.toLocaleString(en?'en-US':'pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
    const price=p=>currency+' '+format(p.cost);
    const names={...S51.names, tb21:S51.names.tb21+" (77/89)"};
    return {t,headings,currency,format,price,names};
  }

  function markup(en) {
    const {t,headings,currency,names}=copy(en);
    const panels=Object.entries(groups).map(([area,ids])=>{
      const options=ids.map(id=>'<option value="'+id+'">'+names[id]+'</option>').join('');
      const label=t('Selecionar benchmark','Select benchmark')+' · '+headings[area];
      return '<section class="curve-panel" data-area="'+area+'">'+
        '<div class="curve-choice"><select aria-label="'+label+'">'+
          '<option value="avg">'+headings[area]+'</option>'+options+'</select></div>'+
        '<div class="curve-plot" aria-live="polite"></div>'+
        '<p class="curve-axis">'+currency+t(' por mil tarefas · escala logarítmica',' per 1,000 tasks · log scale')+'</p></section>';
    }).join('');
    return '<div class="curve-toolbar"><h2>'+t('Nota vs custo por modelo','Score vs cost by model')+'</h2></div>'+
      '<div class="curve-grid">'+panels+'</div>';
  }

  const ns='http://www.w3.org/2000/svg';
  function add(node,tag,attrs,words){
    const child=document.createElementNS(ns,tag);
    for(const [key,value] of Object.entries(attrs))child.setAttribute(key,String(value));
    if(words!==undefined)child.textContent=words;
    node.append(child);
    return child;
  }
  // Place direct labels together, avoiding markers, guide lines and one another.
  const hit=(a,b,g=0)=>a.x<b.x+b.w+g&&a.x+a.w+g>b.x&&a.y<b.y+b.h+g&&a.y+a.h+g>b.y;
  const clamp=(n,l,h)=>Math.max(l,Math.min(h,n));
  // Keep the frontier at the exact data coordinates. Only separate the artwork
  // for near-ties, e.g. the two equal scores on ENEM-VL on a small screen.
  function positionBrands(points,narrow) {
    return points.map(p=>{
      const others=points.filter(q=>q!==p);
      const distance=q=>Math.hypot(p.x-q.x,p.y-q.y);
      const near=others.sort((a,b)=>distance(a)-distance(b))[0];
      const d=near?distance(near):Infinity;
      const size=clamp(Math.floor(d)-3,14,narrow?16:18);
      const offset=Math.max(0,(size+3-d)/2);
      if (!offset) return {...p,size};
      const dx=d ? (p.x-near.x)/d : (p.i<near.i?-1:1);
      const dy=d ? (p.y-near.y)/d : 0;
      return {...p,size,x:p.x+offset*dx,y:p.y+offset*dy};
    });
  }
  function place(points,bounds,lines,narrow){
    const boxes=points.map(p=>({x:p.x-p.size/2,y:p.y-p.size/2,w:p.size,h:p.size}));
    const choices=points.map(p=>{
      const w=p.tw+6,h=narrow?32:36;
      const out=[];
      for(const gap of [p.size/2+4,25,44,62,87,112]){
        for(const [dx,dy] of [[1,0],[-1,0],[0,-1],[0,1],[1,-1],[-1,-1],[1,1],[-1,1]]){
          const x=clamp(p.x+dx*(gap+w/2)-w/2,bounds.left,bounds.right-w);
          const y=clamp(p.y+dy*(gap+h/2)-h/2,bounds.top,bounds.bottom-h);
          const q={x,y,w,h};
          if(boxes.some(b=>hit(q,b,2)))continue;
          const tx=clamp(p.x,x+1,x+w-1),ty=clamp(p.y,y+1,y+h-1);
          const dist=Math.hypot(tx-p.x,ty-p.y);
          const crossed=lines.filter(line=>hit(q,line,1)).length;
          const off=Math.hypot(p.x-x-w/2,p.y-y-h/2);
          let penalty=dist+off*.27+crossed*30+(dy===0?0:2)+(dx*dy?3:0);
          if(dx===0&&dy===-1&&p.i===3)penalty-=3;
          if(!out.some(o=>Math.abs(o.x-x)<1&&Math.abs(o.y-y)<1))out.push({...q,tx,ty,dist,penalty});
        }
      }
      return out.sort((a,b)=>a.penalty-b.penalty);
    });
    const order=points.map((_,i)=>i).sort((i,j)=>choices[i].length-choices[j].length);
    let best=null,score=Infinity;
    const chosen=[];
    function search(level,sum){
      if(level===order.length){score=sum;best=chosen.slice();return}
      const i=order[level];
      for(const q of choices[i]){
        if(sum+q.penalty>=score)break;
        if(chosen.some(b=>b&&hit(b,q,4)))continue;
        chosen[i]=q;search(level+1,sum+q.penalty);chosen[i]=null;
      }
    }
    search(0,0);
    return best;
  }

  function draw(host,area,key,en) {
    const W=Math.floor(host.getBoundingClientRect().width);
    if (!W) return;
    const narrow=W<450;
    const {t,headings,format,price,names}=copy(en);
    const pts=values(area,key,en);
    const {lo,hi,floor,ceil,step}=scales(pts);
    const L=step%1?39:29,R=W-19,T=26,B=W>800?304:narrow?284:257,H=B+28;
    const X=v=>L+Math.log(v/lo)/Math.log(hi/lo)*(R-L),Y=v=>B-(v-floor)/(ceil-floor)*(B-T);
    const detail=p=>p.name+' · '+format(p.score)+t(' pontos · ',' points · ')+price(p)+t(' por mil tarefas',' per 1,000 tasks')+
      (p.search+p.read ? ' (tokens '+price({cost:p.cost-p.search-p.read})+t(', buscas ',', searches ')+price({cost:p.search})+t(', leituras ',', reads ')+price({cost:p.read})+')' : '');
    const fig=document.createElementNS(ns,'svg');
    fig.setAttribute('width',W);fig.setAttribute('height',H);
    fig.setAttribute('role','img');
    const title=key==='avg' ? headings[area] : names[key];
    fig.setAttribute('aria-label',title+'. '+pts.map(detail).join('. '));
    const grid=add(fig,'g',{'pointer-events':'none',class:'curve-ticks'});
    add(grid,'text',{x:1,y:12},t('Nota (0–100)','Score (0–100)'));
    for(let v=floor;v<=ceil;v+=step){
      const y=Y(v);
      add(grid,'line',{x1:L,x2:R,y1:y,y2:y,stroke:'var(--line)',opacity:v===floor?1:.7});
      add(grid,'text',{x:L-7,y:y+4,'text-anchor':'end'},format(v,Number.isInteger(v)?0:1));
    }
    for(const tick of tickValues(lo,hi,R-L)){
      const x=X(tick), word=tick.toLocaleString(en?'en-US':'pt-BR',{maximumFractionDigits:4});
      add(grid,'line',{x1:x,x2:x,y1:T,y2:B,stroke:'var(--line)','stroke-dasharray':'2 4',opacity:.7});
      add(grid,'text',{x:Math.min(x,W-word.length*3.9-2),y:B+20,'text-anchor':'middle'},word);
    }
    const markerFont=narrow?12:13,priceFont=narrow?12:12.5;
    const ctx=document.createElement('canvas').getContext('2d');
    const family=getComputedStyle(host).fontFamily;
    for(const p of pts){
      p.x=X(p.cost);p.y=Y(p.score);
      p.label=(W<360&&p.i===3?'DS 1214':p.name)+' · '+format(p.score);
      p.price=price(p);
      ctx.font='500 '+markerFont+'px '+family;
      p.tw=ctx.measureText(p.label).width;
      ctx.font='400 '+priceFont+'px '+family;
      p.tw=Math.ceil(Math.max(p.tw,ctx.measureText(p.price).width));
    }
    const best=frontier(pts);
    const lines=[];
    for(let i=0;i<best.length;i++){
      const a=best[i],b=best[i+1];
      lines.push({x:a.x,y:a.y,w:(b?b.x:R)-a.x,h:0});
      if(b)lines.push({x:b.x,y:b.y,w:0,h:a.y-b.y});
    }
    const guide=add(fig,'g',{stroke:'var(--muted)','stroke-width':1.6,'stroke-dasharray':'5 4',opacity:.85,'pointer-events':'none'});
    const marks=positionBrands(pts,narrow);
    let boxes=place(marks,{left:L+1,right:W-1,top:15,bottom:B-1},lines,narrow);
    if(!boxes){
      marks.forEach(p=>{p.label=(p.i===3?'DS 1214':p.name)+' · '+format(p.score,1);p.tw=Math.min(p.tw,111)});
      boxes=place(marks,{left:L,right:W-1,top:14,bottom:B},lines,narrow);
    }
    if(!boxes){
      // Compact fallback at extreme zoom. Keep all figures in a text key below the points.
      host.replaceChildren(...pts.map(p=>{
        const item=document.createElement('p');item.textContent=detail(p);return item;
      }));
      return;
    }
    const masks=boxes.concat(marks.map(p=>({x:p.x-p.size/2,y:p.y-p.size/2,w:p.size,h:p.size})));
    for(const line of lines){
      const horizontal=line.w>0;
      const start=horizontal?line.x:line.y;
      const end=start+line.w+line.h;
      let spans=[[start,end]];
      for(const box of masks){
        if(!hit(box,line,1))continue;
        const a=(horizontal?box.x:box.y)-1,b=a+(horizontal?box.w:box.h)+2;
        spans=spans.flatMap(([l,r])=>[[l,Math.min(r,a)],[Math.max(l,b),r]].filter(([v,w])=>w>v));
      }
      for(const [l,r] of spans)add(guide,'line',horizontal?{x1:l,y1:line.y,x2:r,y2:line.y}:{x1:line.x,y1:l,x2:line.x,y2:r});
    }
    const textLayer=add(fig,'g',{'pointer-events':'none'});
    for(const [index,p] of marks.entries()){
      const box=boxes[index],x=box.x+box.w/2;
      if(box.dist>19){
        add(textLayer,'line',{x1:p.x,y1:p.y,x2:box.tx,y2:box.ty,stroke:series[p.i],opacity:.74,'stroke-width':1.2});
      }
      const g=add(textLayer,'g',{'text-anchor':'middle',fill:'var(--deep)','data-label':models[p.i]});
      add(g,'text',{x,y:box.y+markerFont+1,'font-size':markerFont,'font-weight':500},p.label);
      add(g,'text',{x,y:box.y+box.h-4,'font-size':priceFont,'font-weight':400,fill:'var(--muted)'},p.price);
    }
    for(const p of marks){
      const model=models[p.i],brand=brands[model];
      const mark=add(fig,'g',{transform:'translate('+p.x+' '+p.y+')','data-series':model});
      add(mark,'title',{},brand.company+' · '+detail(p));
      add(mark,'image',{href:'assets/'+brand.file,x:-p.size/2,y:-p.size/2,
        width:p.size,height:p.size,'aria-hidden':'true'});
    }
    host.replaceChildren(fig);
  }

  if (typeof customElements !== 'undefined') {
    customElements.define('s51-curves',class extends HTMLElement {
      connectedCallback() {
        const en=this.lang==='en';
        this.innerHTML=markup(en);
        const panels=Array.from(this.querySelectorAll('.curve-panel'));
        const renderOne=panel=>{
          const area=panel.dataset.area;
          draw(panel.querySelector('.curve-plot'),area,choices[area],en);
        };
        for(const panel of panels) {
          const select=panel.querySelector('select');
          if(!select) continue;
          select.value=choices[panel.dataset.area];
          select.onchange=()=>{choices[panel.dataset.area]=select.value;renderOne(panel)};
        }
        const redraw=()=>{if(this.isConnected)panels.forEach(renderOne)};
        this.observer=new ResizeObserver(entries=>{
          for(const entry of entries){
            const width=Math.floor(entry.contentRect.width);
            if(entry.target.lastWidth===width)continue;
            entry.target.lastWidth=width;
            renderOne(entry.target.closest('.curve-panel'));
          }
        });
        for(const panel of panels)this.observer.observe(panel.querySelector('.curve-plot'));
        redraw();
        document.fonts.ready.then(redraw);
      }
      disconnectedCallback(){this.observer.disconnect()}
    });
  }
  return {groups,values,frontier,scales,tickValues,markup};
})();
