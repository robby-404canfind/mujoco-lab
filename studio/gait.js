"use strict";
const $=s=>document.querySelector(s),sec=$("section"),foot=$("footer"),note=$("p");
const topics={map:"Which foot changes support?",walk:"A diagonal trot on level ground",edge:"Can a level gait clear a 12 cm riser?",low:"Four feet on each level",pool:"Eight rollouts from generation 12",judge:"Both reach the top. Which run passes?",stress:"How sensitive is candidate 558?"};
const id=Object.hasOwn(topics,location.hash.slice(1))?location.hash.slice(1):"map",base="/part05/"+id+"/",names=["FL","FR","RL","RR"];
window.onhashchange=()=>location.reload();
$("h1").textContent=topics[id];sec.id=id;$('a[href="#'+id+'"]').className="on";
function add(tag,parent,text="",cls=""){const el=document.createElement(tag);parent.appendChild(el);el.textContent=text;el.className=cls;return el}
function btn(parent,text,fn){let b=add("button",parent,text);b.onclick=fn;return b}
function table(root,cols,rows){
 const t=add('table',root),head=add('tr',t);cols.forEach(x=>add("th",head,x));
 rows.forEach(r=>{let row=add("tr",t);r.forEach(x=>add("td",row,x,x==="Yes"?"ok":""))})
}
function download(root,file,name){let a=add('a',root,name+" ↓","download");a.href=base+file+".csv";a.download=file+".csv"}
function pool(data){
 table(sec,["Trial ID","Saved score","New score","Clearance (mm)"],data.rows.map(([n,s,f,h])=>[n,s.toFixed(5),f.toFixed(5),h.toFixed(2)]));
 add("strong",foot,"One worker   "+data.durations[0]+" s");add("strong",foot,"Four workers   "+data.durations[1]+" s");
 add("strong",foot,"Max state difference   "+data.delta);download(foot,"elite","Save eight");
 note.textContent="Best of all 672 saved scores   "+data.best+"     ·     Clearance bounds for a new search   "+data.bounds.map(x=>Math.round(x*1000)).join(" – ")+" mm";
}
const instructions={map:"Numbers below the picture are normal loads on horizontal surfaces. A dash means no qualifying support.",walk:"Curves show the requested lift. Solid bars indicate measured support. The time axis covers the first cycle.",low:"A foot counts once it carries more than 1 N on a horizontal surface. Each column is a different level.",edge:"Floor = 0. A dash means no support on a horizontal surface. The second plan changes the assumed height only.",judge:"The replay samples every 40 ms. The hits file records the first non-foot contact above 1 N for each body at 2 ms resolution.",stress:"Start tests use the original materials. Friction tests start at zero offset with terrain priority 2. Compare within each pair."}
function plot(canvas,frames,t){
 const g=canvas.getContext("2d");g.clearRect(0,0,800,420);g.font="bold 24px sans-serif";const x=m=>106+(m-480)*.96;
 for(let i=0;i<4;i++){
  const y=77+i*91;g.fillStyle="#17364b";g.fillText(names[i],25,y);
  g.fillStyle="#e7edf4";g.fillRect(106,y-49,644,54);
  g.fillStyle="#087c69";for(const [ms,s] of frames)if(ms>=480&&ms<=1120&&s[i]>=0)g.fillRect(x(ms),y+9,39,11);
  g.strokeStyle="#ce5611";g.lineWidth=4;g.beginPath();for(const [ms,,,z] of frames)if(ms>=480&&ms<=1120)g.lineTo(x(ms),y-z[i]*.72);g.stroke()
 }
 g.fillStyle="#27445b";for(let m of [480,640,800,960,1120])g.fillText((m/1000).toFixed(2),x(m)-20,408);
 if(t>=480&&t<=1120){g.fillStyle="#142d43";g.fillRect(x(t)-2,16,4,357)}
}
function replay(data,offset=0){
 sec.replaceChildren();foot.replaceChildren();note.textContent=instructions[id]
 const one=["map","walk","low"].includes(id),rows=one?[data[id==="walk"?1:0]]:data.slice(offset,offset+2);
 const cards=rows.map(row=>{
  let root=add("article",sec),head=add("h2",root,row.label),mark=add("span",head,"","badge"),im=add("img",root);im.alt=row.label;
  let strip=add("div",root,"","loads"),tiles=names.map(()=>add("span",strip)),ln=add("div",root,"","line");
  download(root,row.key,"Motion CSV");if(!one)download(root,row.key+"hits","First hits");
  return {im,mark,tiles,ln}
 });
 let canvas;
 if(one){
  let r=add("article",sec),m=rows[0].metrics;
  if(id==="map"){
   add("h2",r,"Actuator index by joint");
   table(r,["Leg","Hip","Thigh","Calf"],names.map((k,i)=>[k,i*3,i*3+1,i*3+2]));
   add("div",r,"Channel 2    ·    FL calf    ·    −0.20 rad","line");
   add("div",r,"Support threshold    > 1 N","line")
  }else if(id==="walk"){
   add("h2",r,"First cycle   ·   lift in orange, support in green");
   canvas=add("canvas",r);canvas.width=800;canvas.height=420;
   add("div",r,"Stride 0.85   ·   "+data[2].metrics.distance_m+" m     /     Stride 1.00   ·   "+m.distance_m+" m","line")
  }else{
   add("h2",r,"Support recorded during the full run");
   table(r,["Foot","Floor","1","2","3"],names.map(n=>[n,...m.support.map(a=>a.includes(n)?"Yes":"–")]));
   add("div",r,"Last 0.50 s     ·     "+m.top_samples+" / 250 on the landing","line");
   add("div",r,"Peak speed in this window     "+m.max_end_speed+" m/s","line")
  }
 }
 let count=0,timer=0,start=0,playing=false;
 let play=btn(foot,"Play",()=>{if(playing)return pause();if(count===last)count=0;playing=true;play.textContent="Pause";start=performance.now()-count*40;timer=requestAnimationFrame(tick)});
 let out=add("output",foot),bar=add("input",foot);bar.type="range";bar.min=0;bar.setAttribute("aria-label","Time");
 let side=add("aside",foot);
 if(id==="walk")btn(side,"In place",()=>{pause();rows[0]=data[0];reset()});
 if(id==="walk")btn(side,"Forward",()=>{pause();rows[0]=data[1];reset()});
 if(id==="stress")for(const [idx,title] of [[0,"Start"],[2,"Friction"]])btn(side,title,()=>{pause();replay(data,idx)});
 const times={map:[0,400,800,1600],walk:[0,640,880,1080],edge:[0,1360,1800,2800],low:[0,1520,2320,3000],judge:[0,1640,1680,2680],stress:[0,2680,2720,3400]};
 for (let t of times[id])btn(side,(t/1000).toFixed(2)+" s",()=>{pause();show(t/40)});
 btn(side,"End",()=>{pause();show(last)});
 let last;
 function pause(){playing=false;play.textContent="Play";cancelAnimationFrame(timer)}
 function tick(t){if(!playing)return;let n=Math.max(0,Math.min(last,Math.floor((t-start)/40)));if(n!==count)show(n);if(n>=last)pause();else timer=requestAnimationFrame(tick)}
 bar.oninput=()=>{pause();show(+bar.value)};
 function reset(){
  last=Math.max(...rows.map(x=>x.frames.length))-1;bar.max=last;
  if(id==="walk"){let a=$("article a");a.href=base+rows[0].key+".csv";a.download=rows[0].key+".csv";$("article h2").firstChild.textContent=rows[0].label}
  show(0);
  for(let r of rows)for(let f of r.frames){let im=new Image();im.src=base+r.key+"-"+f[0]+".jpg"}
 }
 function show(n){
  count=n;bar.value=n;out.textContent=(n*.04).toFixed(2)+" s";
  rows.forEach((r,i)=>{
   let a=cards[i],m=r.metrics,[t,s,loads,z,x,hits]=r.frames[Math.min(n,r.frames.length-1)];
   a.im.src=base+r.key+"-"+t+".jpg";
   a.mark.textContent="Travel   "+x.toFixed(3)+" m";
   a.tiles.forEach((el,j)=>{el.className=s[j]>=0?"on":"";el.textContent=names[j]+"   "+(s[j]===-1?"–":id==="map"?loads[j].toFixed(1)+" N":s[j])});
   a.ln.className="line"+(hits.length?" alarm":"");
   a.ln.textContent=id==="map"?"Support   "+s.filter(v=>v>=0).length+" / 4 feet":id==="walk"?"Returns   "+m.support_returns.join(" / ")+"     ·     Peak at rest "+m.max_end_speed.toFixed(5)+" m/s":id==="low"?"Target heights (mm)    "+z.join("   /   "):hits.length?"Hit    "+hits.join("  ·  "):"No non-foot hits so far";
   if(!one&&n===last)a.ln.textContent=(m.pass?"PASS":"FAIL")+"    ·    "+m.top_samples+" / 250    ·    "+(m.other_hits.join(" + ")||"No other hits")
   if(canvas)plot(canvas,r.frames,t)
  })
 }
 reset()
}
fetch(base+"data.json").then(r=>r.ok?r.json():null).then(data=>{
 if(!data){sec.textContent="Run python part05/lab.py "+id+" inside the lab and refresh.";return}
 if(id==="pool")pool(data);else replay(data)
})
