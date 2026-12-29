'use strict';

// The acquisition view uses original source, independent of attribution settings.
const byId = id => document.getElementById(id);
const dollars = cents => cents === null ? '—' : money(cents);
const percent = n => n === null ? '—' : n.toFixed(1) + '%';

function selectSource(index) {
  const row = acquisition[index];
  byId('source').selectedIndex = index;
  for (const button of byId('sources').children) {
    button.setAttribute('aria-pressed', Number(button.value) === index);
  }
  byId('metrics').innerHTML = [
    ['Won revenue', money(row.revenue), row.wins + ' customers'],
    ['Lead conversion', percent(row.conversion), row.wins + ' of ' + row.leads + ' leads'],
    ['Acquisition cost', dollars(row.cac), 'per new customer'],
    ['Campaign spend', dollars(row.spend), row.channel]
  ].map(([label,value,note]) =>
    `<div><span>${label}</span><strong>${value}</strong><small>${note}</small></div>`).join('');

  byId('funnel').innerHTML = [
    ['Leads', row.leads], ['Qualified', row.qualified],
    ['Opportunities', row.deals], ['Customers', row.wins]
  ].map(([label,count]) => {
    const share = row.leads ? 100 * count / row.leads : null;
    return `<div class="stage"><div class="entry"><b>${label}</b>
      <span class="mono">${count} <small>${percent(share)}</small></span></div>
      <div class="track"><i style="width:${share ?? 0}%"></i></div></div>`;
  }).join('');
  byId('insight').textContent = row.spend === null
    ? 'No original campaign was recorded. This revenue still counts toward the total.'
    : !row.wins ? `This source spent ${money(row.spend)} without a win. Cost per customer is undefined.`
    : row.spend === 0 ? 'No campaign spend was recorded. Labor and overhead are excluded.'
    : `${money(row.spend)} in spend ÷ ${row.wins} ${row.wins === 1 ? 'win' : 'wins'} = ${money(row.cac)} per customer. Labor and overhead are excluded.`;
}

acquisition.forEach((row, index) => {
  byId('source').add(new Option(row.channel, index));
  const button = document.createElement('button');
  button.className = 'origin';
  button.value = index;
  button.innerHTML = `<span>${row.channel}</span><span>${row.wins}</span>
    <span>${dollars(row.cac)}</span><span>${money(row.revenue)}</span>`;
  button.setAttribute('aria-label', `${row.channel}, ${row.wins} wins, cost per win ${dollars(row.cac)}, revenue ${money(row.revenue)}`);
  button.onclick = () => {
    selectSource(index);
    if (matchMedia('(max-width:900px)').matches) byId('metrics').scrollIntoView();
  };
  byId('sources').append(button);
});
byId('source').onchange = e => selectSource(e.target.selectedIndex);
selectSource(0);

let step = 0;
function replay() {
  const active = runs[step];
  const blocked = active.status === 'Blocked';
  byId('advance').textContent = ['Simulate bad batch', 'Retry corrected batch', 'Reset replay'][step];
  byId('timeline').innerHTML = runs.slice(0,step+1).map(run =>
    `<li><span class="mono">${run.time}</span><div>
      <b class="${run.status === 'Blocked' ? 'warn' : 'good'}">${run.status}</b>
      <p>${run.status === 'Blocked' ? 'Deal D02 has an unqualified lead. Write blocked.' : run.detail}</p>
    </div></li>`).join('');
  byId('receipt').textContent = `${active.status} · ${blocked ? 'Kept 08:00' : active.time} report · ${money(acquisition[0].revenue)} won`;
  byId('checks').innerHTML = checks.map(check => {
    const failed = blocked && active.detail.startsWith(check.label + ' (');
    return `<div class="entry"><span>${check.label}</span>
      ${failed ? '<b class="warn">1 issue</b>' :
        blocked && check === checks.at(-1) ? '<small>Skipped</small>' : '<b class="good">Pass</b>'}</div>`;
  }).join('');
}
byId('advance').onclick = () => { step = (step + 1) % runs.length; replay(); };
replay();

const views = document.querySelectorAll('nav button');
for (const link of views) link.onclick = () => {
  for (const button of views) {
    button.setAttribute('aria-pressed', link === button);
    byId(button.getAttribute('aria-controls')).hidden = link !== button;
  }
};
