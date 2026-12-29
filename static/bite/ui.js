const paths = {
 box:'M12 2 3 7v10l9 5 9-5V7L12 2ZM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
 truck:'M2 17V5h12v12H8m-5 0H2m12-9h4l4 5v4h-2m-6 0h2M8 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0m13 0a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
 bars:'M4 3v18h17M9 16v-5m5 5V5m5 11V8',
 book:'M5 20V5q0-2 3-2h11v14H8q-6 0-2 4h13M9 8h6m-6 4h4',
 leaf:'M20 3C16 7 3 2 4 14c0 8 19 11 16-11ZM3 22l12-12',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 exit:'M9 3H3v18h6M9 12h12m-5-5 5 5-5 5',
 plus:'M12 4v16M4 12h16',check:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M7 12l3 3 7-7',
 alert:'M12 3 2 21h20L12 3ZM12 10v4m0 3v.1',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6',
 clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
 dish:'M2 18h20M4 15a8 8 0 0 1 16 0ZM12 7V4',
 download:'M12 3v12m-5-5 5 5 5-5M3 16v5h18v-5'
};
document.querySelectorAll('[data-icon]').forEach(el=>{
 el.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[el.dataset.icon]+'"/></svg>';
});
const ring=document.querySelector('.ring');
if(ring){
 const total=Number(ring.dataset.total);
 if(total){
  const percent=Math.round(100*ring.dataset.healthy/total)+'%';
  ring.style.setProperty('--level',percent);
  ring.querySelector('strong').textContent=percent;
 }else ring.style.background='#eee';
 const foods={'bread slices':'🍞',butter:'🧈','coffee powder':'☕',cucumber:'🥒',flour:'🌾',milk:'🥛',oil:'🫗',poha:'🍚',potato:'🥔',sugar:'🧂','tea powder':'🍵'};
 const rows=[...document.querySelectorAll('[data-stock]')];
 rows.forEach(row=>{
  row.dataset.name=row.querySelector('.name').textContent.trim().toLowerCase();
  row.querySelector('.food').textContent=foods[row.dataset.name]||'📦';
 });
 const input=document.querySelector('input[type=search]');
 const buttons=document.querySelectorAll('[data-filter]');
 let filter='all';
 function update(){
  rows.forEach(row=>row.hidden=(filter!=='all'&&row.dataset.stock!==filter)||!row.dataset.name.includes(input.value.trim().toLowerCase()));
  document.querySelector('#empty').hidden=!rows.length||rows.some(row=>!row.hidden);
 }
 input.addEventListener('input',update);
 buttons.forEach(btn=>btn.onclick=()=>{
  filter=btn.dataset.filter;
  buttons.forEach(b=>b.setAttribute('aria-pressed',b===btn));
  update();
 });
}
