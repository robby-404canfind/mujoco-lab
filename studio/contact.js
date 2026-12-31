"use strict";
const $=s=>document.querySelector(s);
const config={
 axis:["When does the joint settle?",["angle","target"],1,[0,.08,.224,.58,1],"Angle in radians. The shaded band spans 0.59 to 0.61 rad. The dashed line marks the target.",1],
 transfer:["Both grippers lifted the part. What happens next?",["z"],.16,[0,1.5,1.72,2.1,4.5],"Height in metres. L and R flag pad contacts. Table flags a separate contact with the work surface.",4.5],
 ramp:["Which friction value reaches the contact?",["downhill"],.8,[0,.2,.6,1],"Base travel downhill in metres. p is floor priority. A dash means no sampled foot contact.",1],
 gate:["May the gripper lift?",["left","right"],4,[0,2.5,2.6,2.8,3.6],"Touch in newtons. Teal is left, orange is right. The rule checks every 1 ms. Replay samples every 20 ms.",3.6]
};
const id=location.hash.slice(1) in config?location.hash.slice(1):"axis";
const [title,keys,upper,stops,hint,total]=config[id], base="/part03/"+id+"/";
$("h1").textContent=title;$("section").id=id;
$('a[href="#'+id+'"]').className="active";
window.addEventListener("hashchange",()=>location.reload());
const num=(x,k=2)=>Number(x).toFixed(k);
function values(r){
 switch(id){
  case "axis":return "q "+num(r.angle,4)+" rad　　 τ "+num(r.torque)+" N·m";
  case "transfer":return "L "+r.L_touch+"　 R "+r.R_touch+"　 Table "+r.table+"　  z "+num(r.z*1000,1)+" mm";
  case "ramp":return "μ "+(r.mu===""?"—":num(r.mu))+"　 Feet "+r.feet+"　 "+num(r.downhill*100)+" cm";
  case "gate":return "L "+num(r.left)+" N　 R "+num(r.right)+" N　 "+(r.permit?"LIFT OK":r.time_s>=2.8?"RETREAT":"WAIT")+"　 "+r.count;
 }
}
function graph(c,rows,r){
 const big=id==="axis",h=big?600:300;
 c.width=1080;c.height=h;
 const g=c.getContext("2d"),end=1008;
 const X=t=>92+916*t/total,Y=y=>h-52-(h-91)*y/upper;
 g.fillStyle="#edf5f6";g.fillRect(92,38,916,h-90);
 if(big){g.fillStyle="#94dcd0";g.fillRect(92,Y(.61),916,Y(.59)-Y(.61))}
 g.font="30px system-ui";g.fillStyle="#29465c";g.textAlign="right";
 for(let i=0;i<3;i++){let v=upper*i/2;g.fillText(num(v),82,Y(v)+10);g.fillRect(92,Y(v),916,1)}
 g.textAlign="center";for(let t of [0,total/2,total])g.fillText(t+" s",X(t),h-10);
 if(id==="gate"){g.fillStyle="#645970";g.fillRect(92,Y(1),916,2)}
 keys.forEach((key,j)=>{
  g.beginPath();g.strokeStyle=j?"#d46022":"#008472";g.lineWidth=6;
  g.setLineDash(key==="target"?[14,9]:[]);
  rows.forEach((a,i)=>{let x=X(a.time_s),y=Y(a[key]);if(i)g.lineTo(x,y);else g.moveTo(x,y)});
  g.stroke();
 });
 g.fillStyle="#182b45";g.fillRect(X(r.time_s)-2,29,4,h-71);
 g.beginPath();g.arc(X(r.time_s),Y(r[keys[0]]),10,0,Math.PI*2);g.fill();
}
async function init(){
 const resp=await fetch(base+"data.json");
 if(!resp.ok){$("section").textContent="Run python part03/lab.py "+id+" in the lab, then refresh."; $("footer").hidden=true;return}
 const trials=await resp.json(),input=$("input"),last=trials[0].rows.length-1;
 input.max=last;
 let frame=0,playing=false,origin=0;
 for(const t of trials){
  const el=document.createElement("article");$("section").append(el);
  for(const tag of ["h2",...(id==="axis"?[]:["img"]),"canvas","div","a"]){
   const item=document.createElement(tag);el.append(item);t[tag]=item
  }
  t.h2.textContent=t.label;
  t.a.textContent=t.result+"  ↓ CSV";t.a.href=base+t.case+".csv";t.a.download=t.case+".csv";
  if(t.img)t.img.alt=t.label;
 }
 function draw(j){
  frame=Math.max(0,Math.min(j,last));input.value=frame;
  $("output").textContent=num(total*frame/last,3)+" s";
  for(const t of trials){
   const r=t.rows[frame];t.div.textContent=values(r);graph(t.canvas,t.rows,r);
   if(t.img)t.img.src=base+t.case+"-"+Math.round(r.time_s*1000)+".jpg";
  }
 }
 function pause(){playing=false;$("#play").textContent="Play"}
 function tick(time){
  if(!playing)return;
  const target=Math.floor((time-origin)*last/(1000*total));
  if(target>frame)draw(target);
  if(frame>=last)pause();else requestAnimationFrame(tick)
 }
 $("#play").onclick=()=>{if(playing)return pause();if(frame===last)draw(0);playing=true;$("#play").textContent="Pause";origin=performance.now()-frame*1000*total/last;requestAnimationFrame(tick)};
 input.oninput=()=>{pause();draw(+input.value)};
 $("#next").onclick=()=>{pause();draw(frame+1)};
 $("#back").onclick=()=>{pause();draw(frame-1)};
 for(const t of stops){let b=document.createElement("button");b.textContent=t.toFixed(id==="axis"?3:2)+" s";b.onclick=()=>{pause();draw(Math.round(t*last/total))};$("aside").append(b)}
 $("p").textContent=hint;draw(0)
}
init();
