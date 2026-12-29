const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const src = file => fs.readFileSync(path.resolve(__dirname, '..', file), 'utf8');
const {data, render, shared} = vm.runInNewContext(
  ['s5-renderer.js', 's51-data.js', 's51.js'].map(src).join('\n') +
  '\n;({data:S51Data,render:S51.markup,shared:S5Benchmarks})'
);
const count = (s,t) => s.split(t).length - 1;
const section = (html,id) => html.split(`data-benchmark="${id}"`)[1].split('</tr>')[0];
const cell = (html,id,m) => section(html,id).split(`data-model="${m}"`)[1].split('</td>')[0];
const langs = ['pt','en'];
const models = ['s51','low','luna','lunaLow','ds1214','dsLow','haiku','s5'];
const chartModels = ['low','s51','lunaLow','luna','dsLow','ds1214','haiku'];
test('S5.1 uses the S5 layout and has one static results table', () => {
  for(const lang of langs){
    const html=render(data,lang);
    assert(html.startsWith('<section class="s5-page" translate="no"><header><h1>S5.1</h1></header><s51-curves'));
    assert(html.includes('</s51-curves><section class="s5-benchmarks"'));
    assert.equal(count(html,'<table '),1);
    assert.equal(count(html,'data-benchmark='),16);
    assert.equal(count(html,'<th scope="col">'),9);
    assert.equal(count(html,'colspan="9"'),4);
    for(const name of ['s5-table-intro','s5-legend','s5-table-scroll','s5-notes','s5-downloads']){
      assert.equal(count(html,`class="${name}"`),1);
    }
    assert(!/<(select|input|progress|details)\b|data-s51-|s51-controls|s51-mode|s51-method|Comparar com|Notas e custos|Progresso|Compare with|Scores and costs<|Current run/.test(html));
    assert.equal(count(html, '<button '), 2);
    assert(html.indexOf('<model-scroll-controls') < html.indexOf('<table '));
    assert(html.includes(lang==='pt'?'Deslize para ver mais modelos':'Swipe to see more models'));
    assert(html.includes('Flash 1214 · max'));
    assert(!html.includes('1017') && !JSON.stringify(data.rows).includes('ds1017'));
    assert(!/undefined|NaN|Infinity|localhost|exp2190|slack\.com|\/Users\//i.test(html));
    assert(html.includes(lang==='pt'?'R$ 5,12':'US$ 0.92'));
    for(const m of models)assert.equal(count(html,`<td data-model="${m}"`),16);
  }
});
test('S5.1 leads with research and coding without changing the S5 groups',()=>{
  const original = JSON.stringify(shared.groups);
  for(const lang of langs){
    const html = render(data,lang);
    const groups = Array.from(html.matchAll(/<tbody>(.*?)<\/tbody>/gs), ([,body])=>[
      body.match(/scope="rowgroup" colspan="9">([^<]+)/)[1],
      Array.from(body.matchAll(/data-benchmark="([^"]+)"/g), ([,id])=>id)
    ]);
    assert.deepEqual(groups,[
      [lang==='pt'?'Pesquisa profunda':'Deep research',['draco','researchrubrics']],
      [lang==='pt'?'Programação':'Coding',['deepswe','swev','tb21']],
      [lang==='pt'?'Uso de ferramentas':'Tool use',['apex11','tau3']],
      ['PT-BR',Array.from(shared.groups[1][1])],
    ]);
    assert.equal(JSON.stringify(shared.groups),original);
  }
});
test('changing or removing progress cannot change released scores or their layout',()=>{
  const fixture=structuredClone(data);
  delete fixture.progress;
  for(const lang of langs)assert.equal(render(data,lang),render(fixture,lang));
});
test('brief descriptions use the S5 benchmark captions in each language',()=>{
  for(const lang of langs){
    const html=render(data,lang);
    const labels=Object.fromEntries(Array.from(html.matchAll(/<tr data-benchmark="([^"]+)"><th scope="row"><a [^>]+>[^<]+<\/a><span class="s5-benchmark-kind">([^<]+)<\/span>/g),m=>[m[1],m[2]]));
    assert.deepEqual(Object.keys(labels).sort(),Object.keys(data.rows).sort());
    assert.equal(labels.enem_vl,lang==='en'?'High school exam':'Prova do ensino médio');
    assert.equal(labels.swev,lang==='en'?'Resolving GitHub issues':'Resolução de issues no GitHub');
    assert.equal(labels.tb21,lang==='en'?'78 of 89 tasks':'78 de 89 tarefas');
    for(const label of Object.values(labels)) assert(label.trim().length>0);
    for(const [name,ids] of shared.groups){
      const heading=name==='Agentic English'?(lang==='pt'?'Uso de ferramentas':'Tool use'):name;
      assert(html.includes('>'+heading+'</th>'));
      for(const id of ids)assert(labels[id]);
    }
  }
});
test('every benchmark name links to a distinct official repository in both languages',()=>{
  const destinations = lang => Object.fromEntries(Object.keys(data.rows).map(id => {
    const header = section(render(data,lang),id).split('</th>')[0];
    const link = header.match(/<a class="s5-benchmark-link" href="([^"]+)" target="_blank" rel="noopener noreferrer" title="([^"]+)">([^<]+)<\/a>/);
    assert(link,id);
    assert.match(link[1],/^https:\/\/(github\.com|huggingface\.co\/datasets)\//);
    assert(link[2].includes(lang==='pt'?'nova aba':'new tab'));
    return [id,link[1]];
  }));
  const links=destinations('pt');
  assert.deepEqual(links,destinations('en'));
  assert.equal(new Set(Object.values(links)).size,16);
  assert.equal(links.bluex_v2,'https://github.com/TropicAI-Research/BLUEXv2');
});
test('each score has one decimal and each price keeps its cents in both languages',()=>{
  for(const lang of langs){
    const html=render(data,lang);
    const fmt=(v,n)=>v.toLocaleString(lang==='pt'?'pt-BR':'en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
    for(const [id,row] of Object.entries(data.rows)){
      for(const m of models){
        const value=row[m], markup=cell(html,id,m);
        if(!Number.isFinite(value?.score)){
          assert(markup.endsWith('>—'));
          assert(!markup.includes('data-cost'));
          continue;
        }
        const digits=1;
        assert(markup.includes(`<span class="s5-score" data-score>${value.approx?'≈ ':''}${fmt(value.score,digits)}</span>`));
        if(value.source){
          assert(markup.includes(value.source==='ms'?'Microsoft AI':'DeepSeek'));
          assert(!markup.includes('data-cost'));
        }else{
          const price=lang==='pt'?'R$ '+fmt(value.cost,2):'US$ '+fmt(value.cost/data.fx,2);
          assert(markup.includes(`data-cost>${price}</span>`));
        }
      }
    }
  }
});
test('BRoverbs shows only the revised score even with legacy input',()=>{
  const fixture=structuredClone(data);
  fixture.rows.broverbs.s51={score:97.93,cost:0.87,originalScore:91.02};
  for(const lang of langs){
    const row=section(render(fixture,lang),'broverbs');
    assert.equal(count(row,'data-score'),models.length);
    assert(row.includes(lang==='pt'?'97,9':'97.9'));
    assert(!/91[,.]02|Nota original|Original score|s51-score-detail/.test(row));
  }
});
test('all prices share the same styling, including ties and web cost details',()=>{
  const fixture=structuredClone(data);
  fixture.rows.tau3.s51.cost=fixture.rows.tau3.s5.cost;
  for(const lang of langs) for(const input of [data,fixture]){
    const html=render(input,lang);
    const prices=Array.from(html.matchAll(/<span class="([^"]+)"[^>]* data-cost>/g),match=>match[1]);
    assert(prices.length>0);
    assert(prices.every(css=>css==='s5-cost'));
    assert(!/lowest cost|menor custo|s5-lowest-cost/i.test(html));
  }
});
test('all eight profiles use the same 691 coding tasks and the full verifier scores',()=>{
  const expected={
    deepswe:[113,71,67,79,3,96,95,80,9],
    swev:[500,397,371,369,293,408,404,438,373],
    tb21:[78,60,56,61,35,70,68,62,44],
  };
  assert.equal(data.cacheShare,.90);
  for(const [id,[n,...solved]] of Object.entries(expected)){
    const row=data.rows[id];
    assert.equal(row.n,n);
    for(const [i,m] of models.entries()){
      assert(Math.abs(row[m].score-100*solved[i]/n)<1e-10);
      assert(row[m].cost>0 && Number.isFinite(row[m].cost));
      assert.deepEqual(Object.keys(row[m]).sort(),['cost','score']);
    }
  }
  assert.equal(data.rows.marca_public.luna.cost.toFixed(2),'308.05');
  assert.equal(data.rows.marca_public.haiku.cost.toFixed(2),'413.99');
  assert.equal(data.rows.tau3.haiku.cost.toFixed(2),'626.10');
  assert.equal(data.rows.swev.s51.cost.toFixed(2),'188.27');
  assert.equal(data.rows.tb21.s5.cost.toFixed(2),'176.74');
  for(const lang of langs) {
    const html=render(data,lang);
    assert(html.includes('90%'));
    assert(!html.includes('data-cost>≈'));
    assert(cell(html,'deepswe','s51').includes(lang==='pt'?'62,8':'62.8'));
  }
});
test('research uses verified API results, including the Haiku xhigh retests',()=>{
  for(const [b,n,retested,score,price] of [['draco',100,3,'73.47','6366.09'],['researchrubrics',101,2,'68.47','4801.55']]){
    const row=data.rows[b];
    assert(row.s51.viaApi);
    assert.equal(row.n,n);
    assert.equal(row.haiku.xhighRetests,retested);
    assert.equal(row.haiku.cost.toFixed(2),price);
    assert.equal(row.haiku.score.toFixed(2),score);
    for(const m of models){
      assert(Number.isFinite(row[m].score) && Number.isFinite(row[m].cost));
    }
    for(const m of Object.keys(data.progress.rows[b])){
      assert.equal(data.progress.rows[b][m].phase,'complete');
      assert.equal(data.progress.rows[b][m].cost,row[m].cost);
    }
  }
});
test('the S5.1 footer links to the methodology without repeating it in the table',()=>{
  const repo='https://github.com/maritaca-ai/observatorio-maritaca';
  const snapshot='main/comparisons/s5.1';
  for(const lang of langs){
    const html=render({...data,webPricing:{serperUsdPer1000:.3,marcaCreditsPerRead:3.05},
      researchUpdates:{researchrubrics:{haiku:29}},researchInformed:{researchrubrics:{haiku:6}}},lang);
    const label=lang==='pt'?'Metodologia e custos no GitHub':'Methodology and costs on GitHub';
    const url=repo+'/blob/'+snapshot+'/METODOLOGIA.md'+(lang==='en'?'#english':'');
    const link=`<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    assert(!html.includes(repo+'/tree/'+snapshot));
    assert(!/Código e reprodução|Code and reproduction/.test(html));
    const costNote=lang==='pt'?'Os custos incluem buscas e leituras de páginas.':'Costs include web searches and page reads.';
    const [intro, footer] = html.split('</table>');
    const weight=lang==='pt'?'Cada benchmark tem o mesmo peso':'Each benchmark has equal weight';
    for(const text of [weight, '90%', costNote]){
      assert(!intro.includes(text));
      assert(!curves.markup(lang==='en').includes(text));
      assert.equal(count(footer,text),1);
    }
    assert(!/cache|buscas|web searches|equal weight|mesmo peso/i.test(curves.markup(lang==='en')));
    assert.equal(count(html,repo),1);
    assert(footer.includes(link));
    assert(footer.indexOf(costNote)<footer.indexOf(link));
    assert(!/Serper Ultimate|com aviso|with notice|29\/101|ret[eê]st|100 chamadas|100 calls/i.test(html));
  }
});

const {curves} = vm.runInNewContext(
  ['s5-renderer.js','s51-data.js','s51.js','s51-curves.js'].map(src).join('\n')+
  '\n;({curves:S51Curves})'
);
test('archived Qwen results do not create an extra column or chart series',()=>{
  const fixture=structuredClone(data);
  for(const row of Object.values(fixture.rows))row.qwen38={score:50,cost:100};
  const view=vm.runInNewContext(
    ['s5-renderer.js','s51.js','s51-curves.js'].map(src).join('\n')+
    '\n;({curves:S51Curves,render:S51.markup})',{S51Data:fixture}
  );
  for(const lang of langs){
    const html=view.render(fixture,lang);
    assert.equal(count(html,'<th scope="col">'),9);
    assert(!/qwen|next flash/i.test(html));
    assert(!/qwen|curve-key/i.test(view.curves.markup(lang==='en')));
    for(const area of Object.keys(view.curves.groups)){
      assert.equal(view.curves.values(area,'avg',lang==='en').length,7);
    }
  }
});
test('four selectors and unweighted averages cover the 16 distinct benchmarks, including Tau 3 and APEX-Agents',()=>{
  const g=curves.groups;
  assert.deepEqual(Object.keys(g),['overall','research','coding','portuguese']);
  assert.deepEqual(Object.values(g).map(ids=>ids.length),[16,2,3,9]);
  assert.deepEqual(Array.from(g.overall),[...g.research,...g.coding,'apex11','tau3',...g.portuguese]);
  assert.deepEqual(Array.from(g.portuguese),Array.from(shared.groups[1][1]));
  assert.deepEqual(Array.from(g.overall).sort(),Object.keys(data.rows).sort());
  for(const en of [false,true]){
    const html=curves.markup(en);
    const options=Array.from(html.split('</select>')[0].matchAll(/<option value="([^"]+)"/g),m=>m[1]);
    const rows=Array.from(render(data,en?'en':'pt').matchAll(/data-benchmark="([^"]+)"/g),m=>m[1]);
    assert.deepEqual(options,['avg',...rows]);
    assert(html.includes('<option value="tb21">Terminal-Bench 2.1 (78/89)</option>'));
    assert(html.includes('<option value="tau3">Tau 3</option>'));
    assert.equal(count(html,'<option value="apex11">APEX-Agents v1.1</option>'),1);
    assert.equal(curves.values('overall','apex11',en).find(p=>p.id==='s51').score,data.rows.apex11.s51.score);
    assert(!html.includes('data-area="tau3"'));
    const description=en?'Multi-turn tool use':'Uso de ferramentas em vários turnos';
    assert(section(render(data,en?'en':'pt'),'tau3').includes(description));
    assert(section(render(data,en?'en':'pt'),'tau3').includes('>Tau 3<'));
    assert.deepEqual(Array.from(html.matchAll(/data-area="([^"]+)"/g),m=>m[1]),Object.keys(g));
    assert.equal(count(html,'<option value="tau3">'),1);
    assert.equal(curves.values('overall','tau3',en).find(p=>p.id==='s51').score,data.rows.tau3.s51.score);
    assert(!/<h3|curve-panel-head/.test(html));
    assert.deepEqual(Array.from(html.matchAll(/<option value="avg">([^<]+)<\/option>/g), m=>m[1]),en
      ? ['Average across all benchmarks (16)','Deep research average','Coding average','PT-BR average']
      : ['Média de todos os benchmarks (16)','Média de pesquisa profunda','Média de programação','Média em PT-BR']);
    assert.equal(count(html,'<select '),4);
    assert.equal(count(html,'<option '),34);
    assert(!/NaN|undefined|Infinity/.test(html));
  }
  for(const [area,rows] of Object.entries(g)){
    const points=curves.values(area,'avg',false);
    assert.equal(points.length,7);
    for(const [i,m] of chartModels.entries()){
      const cells=rows.map(id=>data.rows[id][m]);
      const cost=cells.reduce((sum,c)=>sum+c.cost,0)/rows.length;
      const score=cells.reduce((sum,c)=>sum+c.score,0)/rows.length;
      assert.equal(points[i].cost,cost);
      assert.equal(points[i].score,score);
      assert.equal(points[i].estimated,cells.some(c=>c.estimated));
      assert.equal(curves.values(area,'avg',true)[i].cost,cost/data.fx);
    }
  }
});
test('all chart points use the full results with no audit control or alternative mode',()=>{
  for (const en of [true,false]) {
    assert(!/audit|curve-help|trapaça|partial|parcial/i.test(curves.markup(en)));
    for(const [area,ids] of Object.entries(curves.groups)){
      for(const id of ['avg',...ids]){
        const points=curves.values(area,id,en);
        assert.deepEqual(Array.from(points,p=>p.name), ['S5.1 low','S5.1 xhigh','Luna 6 low','Luna 6 max','DeepSeek 1214 low','DeepSeek 1214 max','Haiku 5.5 max']);
        const {lo,hi,floor,ceil}=curves.scales(points);
        for(const p of points) assert(p.cost>lo && p.cost<hi && p.score>=floor && p.score<=ceil);
      }
    }
  }
  assert.equal(curves.values('coding','avg',false).find(p=>p.id==='s51').score.toFixed(2),'73.05');
});
test('full coding scores match chart prices and captions in both languages',()=>{
  for (const lang of langs) {
    const en=lang==='en',html=render(data,lang);
    const fmt=(x,n=2)=>x.toLocaleString(en?'en-US':'pt-BR',{minimumFractionDigits:n,maximumFractionDigits:n});
    for (const id of curves.groups.coding){
      const s5=cell(html,id,'s5'), result=data.rows[id].s5;
      assert(!/title=|role="tooltip"|<small/.test(s5));
      const price = en ? 'US$ ' + fmt(result.cost / data.fx) : 'R$ ' + fmt(result.cost);
      assert.equal(('<td'+s5).replace(/<[^>]+>/g, '').trim(), fmt(result.score,1) + price);
      const [header, values] = section(html,id).split('</th>');
      assert.equal(count(header, 'href='), 1);
      assert(!values.includes('href='));
      const points=curves.values('coding',id,en);
      for(const [index,m] of chartModels.entries()){
        const point=points[index],markup=cell(html,id,m);
        assert(markup.includes('data-score>'+fmt(point.score,1)+'</span>'));
        assert(markup.includes('data-cost>'+(en?'US$ ':'R$ ')+fmt(point.cost)+'</span>'));
        assert(markup.includes('class="s5-cost" data-cost'));
      }
    }
    assert(!/históricas de programação|retains earlier coding/.test(curves.markup(en)));
    assert.equal(section(html,'broverbs'),section(render(data,lang),'broverbs'));
  }
});

test('APEX-Agents uses mean scores and costs per 1,000 tasks, separate from the legacy S5 tab',()=>{
  const row=data.rows.apex11;
  assert.equal(row.n,240);
  assert(!shared.groups.flatMap(([,ids])=>ids).includes('apex11'));
  for (const [model,score] of Object.entries({luna:59,haiku:68.3,ds1214:83.1})) {
    assert.equal(row[model].score,score);
  }
  assert.equal(row.s5.score.toFixed(2),'59.83');
  assert.equal(row.s51.completed,row.n);
  assert.equal(row.s51.score.toFixed(2),'76.09');
  assert.equal((row.s51.cost/data.fx*240/1000).toFixed(2),'10.36');
  assert(!row.s51.estimated);
  assert.equal(curves.values('overall','apex11',false).find(p=>p.id==='s51').estimated,false);
  assert.equal((row.luna.cost/data.fx*240/1000).toFixed(2),'8.00');
  for(const lang of langs) {
    const html=render(data,lang);
    const [table,footer]=html.split('</table>');
    assert(footer.includes('Mercor'));
    assert(!/provisional|parcial/i.test(footer));
    assert(!table.includes('Mercor'));
    assert.equal(count(section(html,'apex11'),'data-cost'),8);
    const fixture=structuredClone(data);
    fixture.rows.apex11.s51.completed=239;
    assert(render(fixture,lang).split('</table>')[1].includes('239'));
    fixture.rows.apex11.s51.completed=240;
    assert(!/provisional|parcial/.test(render(fixture,lang).split('</table>')[1]));
  }
});

test('S5.1 matches the published evidence for all 16 scores and costs',()=>{
  const reference=require('../../comparisons/s5.1/results.json').results;
  assert.equal(Object.keys(reference).length,16);
  for (const [id, result] of Object.entries(reference)) {
    assert.equal(data.rows[id].s51.score,result.score,id);
    assert.equal(data.rows[id].s51.cost,result.brl_per_1000,id);
  }
});

test('S5 is an optional point for all averages and individual benchmarks', () => {
  for (const en of [false,true]) {
    const html = curves.markup(en);
    assert.equal(count(html,'role="switch"'),1);
    assert(!html.includes('checked'));
    for (const [group,keys] of Object.entries(curves.groups)) {
      for (const key of ['avg',...keys]) {
        const defaults = curves.values(group,key,en);
        const expanded = curves.values(group,key,en,true);
        assert(!defaults.some(p=>p.id==='s5'));
        assert.deepEqual(expanded.slice(0,-1),defaults);
        const point = expanded.at(-1);
        assert.equal(point.id,'s5');
        const selected = key==='avg' ? keys : [key];
        const mean = field=>selected.reduce((sum,id)=>sum+data.rows[id].s5[field],0)/selected.length;
        assert.equal(point.score,mean('score'));
        assert.equal(point.cost,mean('cost')/(en?data.fx:1));
      }
    }
  }
});
