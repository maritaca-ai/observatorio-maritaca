"use strict";
const S51Curves = (() => {
  const research = ['draco', 'researchrubrics'];
  const coding = ['deepswe', 'swev', 'tb21'];
  const portuguese = S5Benchmarks.groups.find(([name]) => name === 'PT-BR')[1];
  const groups = {
    overall: [...research, ...coding, ...S51.agentic, ...portuguese],
    research, coding, portuguese
  };
  const choices = {overall:'avg', research:'avg', coding:'avg', portuguese:'avg'};

  function copy(en) {
    const t=(pt,english)=>en ? english : pt;
    const headings = {
      overall:t('Média de todos os benchmarks ('+groups.overall.length+')','Average across all benchmarks ('+groups.overall.length+')'),
      research:t('Média de pesquisa profunda','Deep research average'),
      coding:t('Média de programação','Coding average'),
      portuguese:t('Média em PT-BR','PT-BR average'),
    };
    const currency=t('R$','US$');
    const format=(v,d=2)=>v.toLocaleString(en?'en-US':'pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
    const price=p=>currency+' '+format(p.cost);
    const names={...S51.names, tb21:S51.names.tb21+" (78/89)"};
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
    return '<div class="curve-toolbar"><h2>'+t('Nota vs custo por modelo','Score vs cost by model')+'</h2>'+
      '<label class="s5-switch"><input type="checkbox" role="switch" autocomplete="off" />'+t('Mostrar S5','Show S5')+'</label></div>'+
      '<div class="curve-grid">'+panels+'</div>';
  }

const series=[
  ['low','S5.1 low','maritaca','#278248'], ['s51','S5.1 xhigh','maritaca','#278248'],
  ['lunaLow','Luna 6 low','openai','#414e4b'], ['luna','Luna 6 max','openai','#414e4b'],
  ['dsLow','DeepSeek 1214 low','deepseek','#3e5fc9'], ['ds1214','DeepSeek 1214 max','deepseek','#3e5fc9'],
  ['haiku','Haiku 5.5 max','anthropic','#b95632'],
  ['s5','S5','maritaca','#278248']
];
const clamp=(v,l,h)=>Math.max(l,Math.min(v,h));
function pointsFor(ids,lookup,fx,en,showS5=false) {
  const points=[];
  for(const [id,name,brand,color] of series) {
    if(id==='s5' && !showS5)continue;
    const cells=ids.map(k=>lookup(k,id));
    if(cells.some(c=>!Number.isFinite(c?.score)|| !Number.isFinite(c?.cost)||c.cost<=0))continue;
    const mean=key=>cells.reduce((sum,c)=>sum+c[key],0)/cells.length;
    points.push({id,name,brand,color,score:mean('score'),cost:mean('cost')/(en?fx:1),
      estimated:cells.some(c=>c.estimated)});
  }
  return points;
}
function scales(points,phone=false) {
  const scores=points.map(p=>p.score), costs=points.map(p=>Math.log10(p.cost));
  const min=Math.min(...scores), max=Math.max(...scores), span=Math.max(max-min,1.25);
  const step=[.25,.5,1,2,2.5,5,10,20].find(v=>v>=span/5.5)||20;
  const floor=Math.max(0,Math.floor((min-.09*span)/step)*step);
  const ceil=Math.min(100,Math.ceil((max+.18*span)/step)*step);
  const pad=Math.max(.12,(Math.max(...costs)-Math.min(...costs))*(phone ? .102 : .085));
  return {lo:10**(Math.min(...costs)-pad),hi:10**(Math.max(...costs)+pad),step,floor,ceil};
}
function plot(host,ids,lookup,fx,en,asset,showS5) {
  const W=Math.floor(host.clientWidth); if(W<160) return;
  const phone=W<475,mid=W<720, H=W<290?555:phone?485:mid?447:401;
  const L=phone?28:36,R=W-(phone?17:23),T=36,B=H-28;
  const lang=en?'en-US':'pt-BR',num=(v,d=2)=>v.toLocaleString(lang,{maximumFractionDigits:2,minimumFractionDigits:d});
  const unit=en?'US$ ':'R$ ';
  const pts=pointsFor(ids,lookup,fx,en,showS5).map(p=>({...p,
    model:p.name,name:mid?p.name.replace(' 1214',''):p.name,
    values:num(p.score)+' · '+unit+num(p.cost)}));
  if(!pts.length){host.replaceChildren();return}
  function add(parent,tag,attrs,txt){
    const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const k in attrs)el.setAttribute(k,attrs[k]);
    if(txt!=null)el.textContent=txt;
    parent?.append(el);return el;
  }
  const svg=add(null,'svg',{width:'100%',height:H,viewBox:[0,0,W,H].join(' '),role:'img',
    'aria-label':pts.map(p=>p.model+' · '+p.values).join(' / '),'data-count':ids.length});
  host.replaceChildren(svg);
  const line=(x1,y1,x2,y2,attrs={})=>add(svg,'line',{x1,y1,x2,y2,stroke:'#e0ebe5',...attrs});
  const text=(node,x,y,t,a='middle',size=12,ink='#536c62',weight=400)=>add(node,'text',{x,y,'font-size':size,'font-weight':weight,'text-anchor':a,fill:ink,'dominant-baseline':'central'},t);
  const {lo,hi,step,floor,ceil}=scales(pts,phone);
  const a=Math.log10(lo), b=Math.log10(hi);
  const X=c=>L+(R-L)*(Math.log10(c)-a)/(b-a), Y=s=>B-(B-T)*(s-floor)/(ceil-floor);
  text(svg,0,11,en?'Score (0–100)':'Nota (0–100)','start',phone?12:13);
  for(let n=floor;n<=ceil+.001;n+=step){
    line(L,Y(n),R,Y(n));text(svg,L-6,Y(n),num(n,0),'end',phone?11:12);
  }
  let last=-90;
  for(let n=Math.floor(a);n<=Math.ceil(b);n++)for(const f of (b-a<1.25?[1,1.5,2,3,4,5,7]:[1,2,5])){
    const k=f*10**n,x=X(k);
    if(x<L || x>R || x-last<(phone?47:61)) continue;
    last=x;line(x,T,x,B,{'stroke-dasharray':'2 4'});text(svg,x,B+17,num(k,0),'middle',phone?11:12);
  }
  for(const p of pts){p.x=X(p.cost);p.y=Y(p.score)}
  // Sample the connecting segments to discourage labels across family lines.
  const paths=[];
  for(const brand of ['maritaca','openai','deepseek']){
    const [p,q]=pts.filter(p=>p.brand===brand && p.id!=='s5');if(!q)continue;
    line(p.x,p.y,q.x,q.y,{stroke:p.color,'stroke-width':1.3,opacity:.77,'data-pair':brand});
    const n=Math.ceil(Math.hypot(q.x-p.x,q.y-p.y)/5)||1;
    for(let i=0;i<=n;i++)paths.push({x:p.x+(q.x-p.x)*i/n,y:p.y+(q.y-p.y)*i/n});
  }
  const leaders=add(svg,'g',{}), labels=[],fs=phone?(W<295?11.3:12.45):mid?12.8:15;
  for(const p of pts){
    const nearest=Math.min(...pts.filter(q=>q!==p).map(q=>Math.hypot(q.x-p.x,q.y-p.y)));
    p.size=Math.min((p.brand==='maritaca'?23:20)*(phone ? .84 : 1),nearest-2);
  }
  for(const p of pts){
    const g=add(svg,'g',{'data-label':p.id,'paint-order':'stroke',stroke:'#fff','stroke-width':3.5,'stroke-linejoin':'round'});
    const m=text(g,0,0,p.name,'middle',fs,p.brand==='maritaca'?'#237341':'#173b33',500);
    const v=text(g,0,0,p.values,'middle',fs-.5);
    const w=Math.ceil(Math.max(m.getComputedTextLength(),v.getComputedTextLength()))+4,h=2*fs+7;
    const opts=[],seen=new Set();
    function candidate(x,y){
      x=clamp(x,L+1,W-w-2);y=clamp(y,T-5,B-h+4);
      const key=Math.round(x)+' '+Math.round(y);
      if(seen.has(key))return;
      seen.add(key);
      const hit=(q,pad)=>q.x>x-pad&&q.x<x+w+pad&&q.y>y-pad&&q.y<y+h+pad;
      if(pts.some(q=>hit(q,Math.max(6,q.size/2)+3)))return;
      const dx=p.x-clamp(p.x,x,x+w),dy=p.y-clamp(p.y,y,y+h);
      const d=Math.hypot(dx,dy);
      const cost=d+Math.hypot(p.x-x-w/2,p.y-y-h/2)*.26+(paths.some(q=>hit(q,3))?46:0)
          +(d<17 && Math.abs(dx)<3 && Math.abs(dy)>10 ? -4:0)
          +(Math.abs(p.x-x-w/2)>.4*w && Math.abs(p.y-y-h/2)>h*.55 ? 6 : 0);
      opts.push({x,y,w,h,cost,d});
    }
    for(const d of [15,25,40,60,85,115,150,190,235,280,335,400]){
      for(const f of [-1,1]){
        for(const u of [0,.32,-.32,.6,-.6,1,-1]){
          candidate(p.x-w/2+u*w,p.y-h/2+f*(d+h/2));
          candidate(p.x-w/2+f*(w/2+d),p.y-h/2+u*h);
        }
      }
    }
    opts.sort((a,b)=>a.cost-b.cost);
    labels.push({p,g,m,v,opts});
  }
  const collides=(a,b)=>a.x<b.x+b.w+4&&b.x<a.x+a.w+4&&a.y<b.y+b.h+5&&b.y<a.y+a.h+5;
  // Keep the search bounded even when several models have nearly equal scores.
  let beam=[{boxes:[],cost:0}];
  for(const label of labels.sort((a,b)=>a.opts.length-b.opts.length)){
    const next=[];
    for(const state of beam){
      let count=0;
      for(const box of label.opts){
        if(state.boxes.some(b=>collides(box,b)))continue;
        next.push({boxes:[...state.boxes,box],cost:state.cost+box.cost+box.d**2/95});
        if(++count>=10)break;
      }
    }
    beam=next.sort((a,b)=>a.cost-b.cost).slice(0,60);
  }
  if(!beam.length){
    // At extreme zoom there may not be enough space for all labels.
    host.replaceChildren(...pts.map(p=>{
      const item=document.createElement('p');
      item.textContent=p.model+' · '+p.values;
      return item;
    }));
    return;
  }
  labels.forEach(({p,g,m,v},i)=>{
    const {x,y,w,h,d}=beam[0].boxes[i];
    g.setAttribute('transform','translate('+(x+w/2)+' '+(y+h/2)+')');
    m.setAttribute('y',-(fs+2)/2);v.setAttribute('y',(fs+2)/2);
    if(d>23||p.size<13||Math.abs(x+w/2-p.x)>.34*w){
      const ex=clamp(p.x,x+5,x+w-5),ey=clamp(p.y,y+1,y+h-1);
      add(leaders,'line',{x1:p.x,y1:p.y,x2:ex,y2:ey,stroke:p.color,opacity:.56,'stroke-width':.85});
    }
  });
  for(const p of pts){
    const g=add(svg,'g',{'data-series':p.id,transform:'translate('+p.x+' '+p.y+')'});
    add(g,'title',{},p.model+' · '+p.values);
    if(p.size<13){add(g,'circle',{r:4.1,fill:p.color,stroke:'white','stroke-width':1.1});continue}
    add(g,'circle',{r:p.size/2+1,fill:'white'});
    add(g,'image',{href:asset(p.brand),x:-p.size/2,y:-p.size/2,width:p.size,height:p.size});
  }
}

  function selectedIds(area,key) {
    if(key!=='avg')return [key];
    return groups[area];
  }
  function values(area,key,en,showS5=false){
    return pointsFor(selectedIds(area,key),(k,id)=>S51Data.rows[k][id],S51Data.fx,en,showS5);
  }
  function draw(host,area,key,en,showS5){
    const keys=selectedIds(area,key);
    plot(host,keys,(k,id)=>S51Data.rows[k][id],S51Data.fx,en,b=>b==='maritaca'?'assets/mark.svg':'assets/brands/'+b+'.svg',showS5);
  }
  if (typeof customElements !== 'undefined') {
    customElements.define('s51-curves',class extends HTMLElement {
      connectedCallback() {
        const en=this.lang==='en';
        this.innerHTML=markup(en);
        const toggle=this.querySelector('.s5-switch input');
        const panels=Array.from(this.querySelectorAll('.curve-panel'));
        const renderOne=panel=>{
          const area=panel.dataset.area;
          draw(panel.querySelector('.curve-plot'),area,choices[area],en,toggle.checked);
        };
        for(const panel of panels) {
          const select=panel.querySelector('select');
          if(!select) continue;
          select.value=choices[panel.dataset.area];
          select.onchange=()=>{choices[panel.dataset.area]=select.value;renderOne(panel)};
        }
        const redraw=()=>{if(this.isConnected)panels.forEach(renderOne)};
        toggle.onchange=redraw;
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
  return {groups,values,scales,markup};
})();
