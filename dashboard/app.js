const $=id=>document.getElementById(id), mount=$('content'), period=$('period'), model=$('model')
const names=['LightGBM','Ridge','Local Poisson','Seven-day mean','Lag 7'],pages=['Overview','Devices','Models','Busy days']
const titles=['Network overview','Device explorer','Model performance','Busy day analysis']
const blue='#466bd5',green='#008e7b',orange='#db9026',gray='#b5c9dc'
const paths=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M4 21V4Q4 2 6 2H13Q15 2 15 4V21M2 21H17M7 6H12V11H7Z M15 13Q19 12 19 16T22 16V8L19 5','M3 20H21 M6 16V10M12 16V4M18 16V7','M3 17H21L19 14V10A7 7 0 0 0 5 10V14Z M10 20Q12 23 14 20','M13 2L4 14H11L10 22L20 9H13Z','M2 12H6L10 3L14 21L18 12H22','M3 19L10 12L14 15L21 5M15 5H21V11']
const icon=i=>'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="'+paths[i]+'"/></svg>'
const fmt=n=>n.toLocaleString('en-US',{maximumFractionDigits:0}),pct=n=>Number.isFinite(n)?(100*n).toFixed(1)+'%':'—'
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0),mean=(a,f)=>sum(a,f)/a.length,group=(a,f)=>Object.entries(Object.groupBy(a,f))
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const legend=(name,c)=>'<span><i style="background:'+c+'"></i>'+name+'</span>'
const head=(t,s='',l='')=>'<div class="flex"><div><h2>'+t+'</h2><p>'+s+'</p></div><div class="legend">'+l+'</div></div>'
const grid=(a,b,eq=false)=>'<div class="grid '+(eq?'equal':'')+'"><section>'+a+'</section><section>'+b+'</section></div>'
const table=(headers,rows)=>'<div class="scroll"><table><thead><tr>'+headers.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr class="'+(r[0]===names[m-3]?'highlight':'')+'">'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
function spark(a){
 if(!a?.length)return ''
 const min=Math.min(...a),range=Math.max(...a)-min||1
 const points=a.map((v,i)=>[i*96/(a.length-1||1)+2,30-26*(v-min)/range]).join(' ')
 return '<svg class="spark" viewBox="0 0 100 34"><polygon points="2,34 '+points+' 98,34" fill="#e7f7f4"/><polyline points="'+points+'" stroke="'+green+'" fill="none" stroke-width="2" stroke-linejoin="round"/></svg>'
}
const kpis=items=>'<div class="kpis">'+items.map(([title,num,note,i,s])=>'<article><div class="title">'+icon(i)+title+'</div><strong>'+num+'</strong>'+spark(s)+'<small>'+note+'</small></article>').join('')+'</div>'
let data,rows,all,m=3,tab=0,device='',day=0,threshold=3.1,exportRows=[]
function regression(a,j){
 const err=x=>x[j]-x[2],busy=a.filter(x=>x[2]>=4)
 return [mean(a,x=>Math.abs(err(x))),Math.sqrt(mean(a,x=>err(x)**2)),mean(a,err),Math.sqrt(mean(busy,x=>err(x)**2))]
}
function compare(a,short=false){
 const b=a.filter(x=>x.slice(3).every(Number.isFinite))
 const res=names.map((n,i)=>[n,...regression(b,i+3)]).sort((a,b)=>a[1]-b[1])
 return head('Model comparison',fmt(b.length)+' shared device-days · lower error is better')+table(['Method','MAE','RMSE',...short?[]:['Bias','Busy RMSE']],res.map(r=>[r[0],...r.slice(1,short?3:5).map(x=>Number.isFinite(x)?x.toFixed(3):'—')]))
}
function chart(target,ds,kind='time',height=225){
 const box=$(target),w=box.clientWidth,h=height,L=44,R=w-12,B=h-28,T=9
 const axis=(x,y,t,a='middle')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+a+'">'+t+'</text>'
 const line=(x,y,u,v,c,d='')=>'<line x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'" stroke="'+c+'" stroke-dasharray="'+d+'"/>'
 const pr=kind==='pr',bar=kind==='device'||kind==='hist',time=kind==='time'
 const vals=ds.flatMap(x=>x.slice(1,3)).filter(Number.isFinite)
 let lo=time?Math.max(0,Math.min(...vals)*.9):0,hi=pr?1:Math.max(...vals,kind==='device'?4:0,1)*1.06
 const raw=(hi-lo)/4,base=10**Math.floor(Math.log10(raw)),step=pr?.25:Math.max(1,Math.ceil(raw/base)*base)
 lo=Math.floor(lo/step)*step;hi=Math.ceil(hi/step)*step
 let html='<svg class="chart" role="img" aria-label="'+kind+' chart" width="100%" height="'+h+'">'
 const Y=v=>B-(v-lo)/(hi-lo)*(B-T),X=i=>L+(R-L)*(i+.5)/ds.length,dx=(R-L)/ds.length
 for(let v=lo;v<=hi+.0001;v+=step)html+=line(L,Y(v),R,Y(v),'#e5ecf3')+axis(L-8,Y(v)+4,pr?pct(v):fmt(v),'end')
 if(pr){
 const path=ds.map(([x,y])=>[L+x*(R-L),Y(y)]).join(' ')
 html+='<polyline points="'+path+'" stroke="'+green+'" stroke-width="3" fill="none"/>'
 for(let v=0;v<=1;v+=.25)html+=axis(L+(R-L)*v,B+20,pct(v))
 }else{
 const skip=Math.ceil(ds.length/Math.max(3,Math.floor(w/52)))
 ds.forEach(([d,a,b],i)=>{
 if(i%skip===0)html+=axis(X(i),B+20,d)
 if(a===null)html+='<rect x="'+(X(i)-dx*.5)+'" y="'+T+'" width="'+dx+'" height="'+(B-T)+'" fill="#eef2f7"/>'
 else if(bar)html+='<rect x="'+(X(i)-dx*.36)+'" y="'+Y(a)+'" width="'+dx*.72+'" height="'+(B-Y(a))+'" rx="2" fill="'+(kind==='hist'?green:blue)+'"/>'
 })
 if(kind==='device')html+=line(L,Y(4),R,Y(4),orange,'5 4')
 for(let j of bar?(kind==='device'?[2]:[]):[1,2]){
 let prev=false,d='',dots=''
 ds.forEach((row,i)=>{
 if(row[j]===null){prev=false;return}
 d+=(prev?'L':'M')+X(i)+' '+Y(row[j]);prev=true
 dots+='<circle cx="'+X(i)+'" cy="'+Y(row[j])+'" r="'+(bar?4:2.8)+'" fill="'+(j===1?blue:green)+'" stroke="white"/>'
 })
 html+='<path d="'+d+'" stroke="'+(j===1?blue:green)+'" fill="none" stroke-width="2.4" stroke-linejoin="round" '+(j===2?'stroke-dasharray="6 3"':'')+'/>'+dots
 }
 ds.forEach((row,i)=>{html+='<rect data-index="'+i+'" x="'+(X(i)-dx*.5)+'" y="0" width="'+dx+'" height="'+B+'" fill="transparent"/>'})
 }
 box.innerHTML=html+'</svg>'
 box.onpointermove=e=>{
 const r=ds[e.target.dataset.index],tip=$('tip');if(!r){tip.hidden=true;return}
 tip.textContent=r.at(-1);tip.hidden=false;tip.style.left=Math.min(e.clientX+12,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=Math.max(4,e.clientY-tip.offsetHeight-8)+'px'
 }
 box.onpointerleave=()=>$('tip').hidden=true
}
function trend(a,deviceMode=false){
 const by=Object.groupBy(a,x=>x[1]),series=[]
 for(let d=2;d<=(period.value==='October'?30:29);d++){
 const v=by[d],s=period.value.slice(0,3)+' '+d
 if(!v){series.push([d,null,null,s+' · No matched data']);continue}
 let act=sum(v,x=>x[2]),pred=sum(v,x=>x[m])
 series.push([d,act,pred,s+' · '+fmt(v.length)+' devices\nActual   '+fmt(act)+'\nForecast   '+pred.toFixed(2)])
 }
 chart('trend',series,deviceMode?'device':'time',232)
}
const key=()=>legend('Actual',blue)+legend('Forecast',green)
function overview(){
 const s=regression(rows,m),daily=group(rows,x=>x[1]).map(([,a])=>[a.length,sum(a,x=>x[2]),...regression(a,m)])
 const ranked=group(rows,x=>x[0]).map(([id,a])=>[id,sum(a,x=>x[2]),a.length]).sort((a,b)=>b[1]-a[1])
 let count=[0,0,0,0]
 rows.forEach(x=>count[x[2]===0?0:x[2]===1?1:x[2]<4?2:3]++)
 let offset=0,colors=[gray,blue,green,orange]
 let rings=count.map((n,i)=>{let from=offset;offset+=100*n/rows.length;return colors[i]+' '+from+'% '+offset+'%'}).join(',')
 mount.innerHTML=kpis([['Devices',fmt(ranked.length),'With matched forecasts',1],['Session starts',fmt(sum(rows,x=>x[2])),'Across selected days',4,daily.map(x=>x[1])],['MAE',s[0].toFixed(3),'Mean absolute error',5,daily.map(x=>x[2])],['RMSE',s[1].toFixed(3),'Root mean squared error',6,daily.map(x=>x[3])]])+
 grid(head('Daily charging sessions','Network totals · '+period.value+' 2026',key())+'<div id="trend"></div><p>Daily coverage ranges from '+fmt(Math.min(...daily.map(x=>x[0])))+' to '+fmt(Math.max(...daily.map(x=>x[0])))+' devices.</p>',
 head('Usage distribution','By sessions per device-day')+'<div class="donut" style="background:conic-gradient('+rings+')"><div class="hole"><b>'+fmt(rows.length)+'</b><small>device-days</small></div></div>'+count.map((n,i)=>'<div class="row">'+legend(['No starts','1 start','2–3 starts','4+ starts'][i],colors[i])+'<b>'+fmt(n)+'</b><small>'+pct(n/rows.length)+'</small></div>').join(''))+
 grid(head('Busiest devices','Total starts on matched days · select a device')+ranked.slice(0,6).map(([id,n,k])=>'<div class="row"><button class="link" data-device="'+esc(id)+'">'+esc(id)+'</button><div class="track"><div style="width:'+100*n/ranked[0][1]+'%"></div></div><b>'+n+'</b><small>'+k+' days</small></div>').join(''),compare(all,true),true)
 trend(rows)
 mount.querySelectorAll('[data-device]').forEach(b=>b.onclick=()=>{device=b.dataset.device;go(1)})
}
function devices(){
 const ids=[...new Set(rows.map(x=>x[0]))].sort()
 if(!ids.includes(device))device=ids[0]
 const a=rows.filter(x=>x[0]===device).sort((x,y)=>x[1]-y[1]);exportRows=a
 const r=a.find(x=>x[1]===day)||a.at(-1);day=r[1]
 const scores=names.map((name,i)=>[name,r[i+3],r[i+3]==null?null:Math.abs(r[i+3]-r[2])]).sort((x,y)=>(x[2]??Infinity)-(y[2]??Infinity))
 const alert=m===3&&period.value==='October'
 mount.innerHTML='<section class="flex"><label>Device ID<select id="device"></select></label><label>Forecast date<select id="day"></select></label><p>'+a.length+' matched days · '+fmt(sum(a,x=>x[2]))+' starts</p></section>'+
 kpis([['Forecast',r[m].toFixed(2),names[m-3],5],['Actual starts',r[2],r[2]>=4?'Busy day':'Below 4 starts',4],['Signed error',(r[m]-r[2]).toFixed(2),'Forecast − actual',6],alert?['Alert level',r[m]>=4?'High':r[m]>=3.1?'Elevated':'Normal','Cutoffs at 3.1 and 4',3]:['Device MAE',regression(a,m)[0].toFixed(3),'Selected month',2]])+
 '<section>'+head('Session history','Device '+esc(device)+' · '+period.value,key()+legend('4 starts',orange))+'<div id="trend"></div></section>'+
 grid(head('Weekday pattern','Mean actual starts across the selected month')+['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map((n,i)=>{
 let xs=a.filter(x=>(new Date(2026,period.value==='October'?9:8,x[1]).getDay()+6)%7===i)
 const v=mean(xs,x=>x[2]);return '<div class="row">'+n+'<div class="track"><div style="width:'+(100*(v||0)/Math.max(1,...a.map(x=>x[2])))+'%"></div></div>'+(xs.length?v.toFixed(2):'—')+'</div>'}).join(''),
 head('Forecasts for '+day+' '+period.value,'Sorted by absolute error')+table(['Method','Forecast','Absolute error'],scores.map(([n,v,e])=>[n,v?.toFixed(2)??'—',e?.toFixed(2)??'—'])),true)
 for(const id of ids)$('device').add(new Option(id,id,false,id===device))
 for(const x of a)$('day').add(new Option(x[1]+' '+period.value,x[1],false,x[1]===day))
 $('device').onchange=e=>{device=e.target.value;render()};$('day').onchange=e=>{day=+e.target.value;render()}
 trend(a,true)
}
function performance(){
 const a=all.filter(x=>x.slice(3).every(Number.isFinite));exportRows=a
 const s=regression(a,m),base=regression(a,6),bins=Array(13).fill(0)
 a.forEach(x=>bins[Math.max(0,Math.min(12,Math.round(x[m]-x[2])+6))]++)
 mount.innerHTML=kpis([['MAE',s[0].toFixed(3),pct(1-s[0]/base[0])+' gain vs 7-day mean',5],['RMSE',s[1].toFixed(3),'All shared rows',2],['Busy RMSE',s[3].toFixed(3),'Actual ≥ 4 starts',3],['Mean bias',s[2].toFixed(3),'Forecast − actual',6]])+
 '<section>'+compare(a)+'</section><section>'+head('Forecast errors · '+names[m-3],'Rounded to the nearest session. Negative values indicate underprediction. The outer bins include the tails.')+'<div id="hist"></div></section>'
 chart('hist',bins.map((n,i)=>[i===0?'≤−6':i===12?'≥6':i-6,n,null,fmt(n)+' device-days']),'hist')
}
function busy(){
 mount.innerHTML='<section>'+head('Alert threshold','A busy day has at least 4 actual starts. Adjust the forecast cutoff to explore the trade-off.')+'<label>Alert when forecast ≥ <b id="value"></b> sessions<input type="range" min="1" max="5" step=".1" id="slider" value="'+threshold+'"></label><p>Exploratory only · the October LightGBM validation cutoff was 3.1.</p></section><div class="kpis" id="stats" aria-live="polite"></div>'+
 grid(head('Confusion matrix','One decision per matched device-day')+'<div class="matrix" id="matrix"></div>',head('Precision vs recall','Vertical axis · precision &nbsp; / &nbsp; Horizontal axis · recall')+'<div id="pr"></div>',true)+'<section id="insight"></section>'
 const sorted=rows.slice().sort((a,b)=>b[m]-a[m]),busyN=rows.filter(x=>x[2]>=4).length
 let tp=0,curve=[]
 sorted.forEach((x,i)=>{tp+=Number(x[2]>=4);if(x[m]!==sorted[i+1]?.[m])curve.push([tp/busyN,tp/(i+1)])})
 chart('pr',curve,'pr',200)
 function update(){
 threshold=+$('slider').value;$('value').textContent=threshold.toFixed(1)
 const alerts=rows.filter(x=>x[m]>=threshold),hit=alerts.filter(x=>x[2]>=4).length
 const fp=alerts.length-hit,fn=busyN-hit,tn=rows.length-busyN-fp
 $('stats').innerHTML=kpis([['Precision',pct(hit/alerts.length),'Correct among alerts',2],['Recall',pct(hit/busyN),'Busy days detected',3],['F1 score',pct(2*hit/(busyN+alerts.length)),'Balanced score',5],['F2 score',pct(5*hit/(4*busyN+alerts.length)),'Prioritizes recall',6]]).replace(/^<div class="kpis">/,'').slice(0,-6)
 $('matrix').innerHTML=[hit,fp,fn,tn].map((n,i)=>'<div class="'+(i===1||i===2?'bad':'')+'">'+['Correct alerts','False alerts','Missed busy days','Correct non-alerts'][i]+'<b>'+fmt(n)+'</b></div>').join('')
 $('insight').innerHTML='<b>'+fmt(hit)+' of '+fmt(busyN)+' busy device-days detected</b><p>'+fmt(alerts.length)+' alerts in total, including '+fmt(fp)+' false alerts.</p>'
 const svg=$('pr').firstElementChild;svg.querySelector('circle')?.remove()
 if(alerts.length)svg.insertAdjacentHTML('beforeend','<circle cx="'+(44+(svg.clientWidth-56)*hit/busyN)+'" cy="'+(172-163*hit/alerts.length)+'" r="6" fill="'+orange+'" stroke="white" stroke-width="2"/>')
 }
 $('slider').oninput=update;update()
}
function render(){
 m=+model.value;all=data[period.value];rows=all.filter(x=>Number.isFinite(x[m]));exportRows=rows
 document.querySelector('h1').textContent=titles[tab]
 $('crumb').textContent='SCOTLAND   /   '+(period.value==='October'?'HOLDOUT':'RETROSPECTIVE')
 $('scope').innerHTML='<b>'+period.value+' 2026 &nbsp; · &nbsp; '+names[m-3]+'</b>'+(period.value==='October'?'Past-only 30 days · paired sample':'Monthly coverage · matched sample')
 document.querySelectorAll('nav button').forEach((b,i)=>{b.classList.toggle('active',tab===i);b.setAttribute('aria-pressed',tab===i)})
 ;[overview,devices,performance,busy][tab]()
}
function go(i){tab=i;render();window.scrollTo(0,0)}
async function start(){
 const stream=new Blob([Uint8Array.from(atob(packed),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'))
 data=await new Response(stream).json()
 for(let k of Object.keys(data).reverse())period.add(new Option(k+' 2026',k))
 names.forEach((n,i)=>model.add(new Option(n,i+3)))
 pages.forEach((name,i)=>{let b=document.createElement('button');b.innerHTML=icon(i)+name;b.onclick=()=>go(i);document.querySelector('nav').append(b)})
 model.onchange=period.onchange=()=>{threshold=period.value==='October'&&model.value==='3'?3.1:4;render()}
 $('download').onclick=()=>{
 const a=document.createElement('a')
 const csv=['device,date,actual,'+names.join(','),...exportRows.map(x=>[x[0],'2026-'+(period.value==='October'?'10':'09')+'-'+('0'+x[1]).slice(-2),...x.slice(2)].join(','))].join('\n')
 a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='ChargeCast-'+period.value+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 let timer;window.onresize=()=>{clearTimeout(timer);timer=setTimeout(render,200)}
 render()
}
start().catch(e=>{mount.textContent='Cannot load this preview. Open it in a current Chrome or Edge browser.';console.error(e)})
