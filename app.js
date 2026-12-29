'use strict';

const el = id => document.getElementById(id);
const usd = new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'});
const money = cents => usd.format(cents/100);
let model='Linear', channel='Email', deal='D02';
const data = () => results[model+'-'+el('window').value];

function drawPath(){
  const path=data().paths.filter(p=>p.deal===deal);
  if (!path.length) {
    el('path').textContent='No won deals in this cohort.';
    return;
  }
  el('path').innerHTML = `<p class="small space">${money(path[0].cents)} won on ${path[0].closed.slice(0,10)}</p>` +
    path.map(p=>`<div class="entry"><b>${p.campaign} <small>${p.happened?.slice(5,10) || 'No touch'}</small></b>
    <span class="mono ${p.credit?'gold':'muted'}">${money(p.credit)}</span></div>`).join('');
}
function render(){
  const {rows,paths,revenue,wins,spend} = data();
  const max=Math.max(...rows.map(r=>r.revenue),1);
  for(const b of el('models').children) b.setAttribute('aria-pressed',b.textContent===model);
  el('headline').textContent=money(revenue)+' won';
  el('summary').textContent=`${wins} deals  ·  ${money(spend)} spend  ·  ${spend?(revenue/spend).toFixed(2)+'×':'—'} return on spend`;
  const diff=revenue-rows.reduce((n,r)=>n+r.revenue,0);
  el('check').textContent=diff===0?'✓ All revenue accounted for':'Difference '+money(diff);
  el('bars').innerHTML=rows.map(r=>`<button class="row" aria-current="${channel===r.channel}" data-channel="${r.channel}">
      <b>${r.channel}</b><span class="mono">${money(r.revenue)}</span>
      <strong>${r.roas===null?'—':r.roas.toFixed(2)+'×'}</strong>
      <span class="track"><i style="width:${100*r.revenue/max}%"></i></span>
    </button>`).join('');
  const row=rows.find(r=>r.channel===channel);
  const deals=[...new Set(paths.filter(p=>p.campaign===channel && p.credit).map(p=>p.deal))];
  el('breakdown').innerHTML=`<div class="entry"><b class="gold">${channel}</b><output>${money(row.revenue)}</output></div>
    <p>${money(row.spend)} spend · ${row.wins} credited deals</p>`;
  if(!deals.length && wins) el('breakdown').innerHTML+='<p>No credit here. Explore all won deals below.</p>';
  const options=deals.length ? deals : [...new Set(paths.map(p=>p.deal))];
  if(!options.includes(deal)) deal=options[0];
  el('deal').innerHTML=options.map(id=>`<option>${id}</option>`).join('');
  el('deal').disabled=!options.length;
  el('deal').value=deal;
  drawPath();
}
el('models').onclick=e=>{if(e.target.matches('button')){model=e.target.textContent;render();}};
el('window').onchange=render;
el('deal').onchange=e=>{deal=e.target.value;drawPath();};
el('bars').onclick=e=>{
  const b=e.target.closest('button');
  if (!b) return;
  channel=b.dataset.channel;
  render();
  el('bars').querySelector('[aria-current=true]').focus({preventScroll:true});
  if(matchMedia('(max-width:900px)').matches) el('breakdown').scrollIntoView({block:'start'});
};
render();
