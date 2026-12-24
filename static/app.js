const root=document.documentElement, signed=document.body.classList.contains('signed');
let chart;
function palette(mode){
  root.dataset.bsTheme=mode;
  const button=document.querySelector('#theme button');
  button.innerHTML=mode==='dark'?'<i data-lucide="sun"></i>':'<i data-lucide="moon"></i>';
  if(window.lucide) lucide.createIcons();
  if(chart){
    chart.options.plugins.legend.labels.color=getComputedStyle(root).getPropertyValue('--ink');
    chart.update('none');
  }
}
palette(signed?root.dataset.bsTheme:(localStorage.getItem('sv-public')==='dark'?'dark':'light'));
document.getElementById('theme').onsubmit=async function(e){
  e.preventDefault();
  const before=root.dataset.bsTheme, mode=before==='light'?'dark':'light';
  palette(mode);
  if(!signed){localStorage.setItem('sv-public',mode);return;}
  const data=new FormData(this);
  data.set('theme',mode);
  this.querySelector('button').disabled=true;
  try{
    const response=await fetch(this.action,{method:'POST',body:data});
    if(response.status!==204) throw Error();
  }catch{
    palette(before);
    document.getElementById('feedback').textContent='Could not save theme. Please sign in again.';
  }finally{this.querySelector('button').disabled=false;}
};
const menu=document.querySelector('.menu');
if(menu){
  menu.onclick=()=>menu.setAttribute('aria-expanded',document.body.classList.toggle('open'));
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('open'))menu.click()});
  document.querySelectorAll('aside a').forEach(a=>{
    if(a.getAttribute('href')===location.pathname+(location.search.includes('state=loans')?'?state=loans':''))a.setAttribute('aria-current','page');
  });
}
const state=document.querySelector('select[name=state]');
if(state)state.value=new URLSearchParams(location.search).get('state')||'';
if(document.querySelector('#chart')){
 const [labels,values]=JSON.parse(document.getElementById('chart-data').textContent);
 if(values.some(v=>v>0)){
  chart=new Chart(document.getElementById('chart'),{type:'doughnut',data:{labels,datasets:[{data:values,backgroundColor:['#2462fa','#ffb544','#19b490','#a78bfa'],borderWidth:0,spacing:3}]},options:{animation:false,responsive:true,maintainAspectRatio:false,cutout:'73%',plugins:{legend:{position:'right',labels:{usePointStyle:true,pointStyle:'circle',boxWidth:8,padding:16,color:getComputedStyle(root).getPropertyValue('--ink')}}}}});
 }else document.querySelector('#chart').parentElement.textContent='No activity to chart yet.';
}
const calculator=document.querySelector('#calculator');
if(calculator){
 const amount=document.getElementById('amount'), months=document.getElementById('months');
 const format=c=>String(Math.floor(c/100))+'.'+String(c%100).padStart(2,'0')+' SVC';
 function estimate(){
   const n=Number(months.value);
   document.getElementById('term').textContent=n+' installment'+(n===1?'':'s')+' every 30 days';
   const ok=amount.value&&amount.validity.valid;
   const [whole,fraction='']=amount.value.split('.');
   const cents=Number(whole)*100+Number(fraction.padEnd(2,'0')), regular=Math.floor(cents/n);
   document.getElementById('value').textContent=ok?format(regular):'Check amount';
   document.getElementById('last').textContent=ok?'Final payment · '+format(cents-regular*(n-1)):'Enter 100 to 50,000 with at most two decimals.';
 }
 calculator.oninput=estimate;estimate();
}
