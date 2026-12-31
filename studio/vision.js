"use strict";
const $=s=>document.querySelector(s),section=$("section"),footer=$("footer");
const pages={view:"When is the shuttle ready for a photograph?",mask:"Which pixels belong to the part?",ik:"Can the arm reach the target?",pick:"From a photograph to a transfer",compare:"Does the camera help when the part moves?",final:"The same target, two different decisions"};
const id=Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):"view",base="/part04/"+id+"/";
window.onhashchange=()=>location.reload();
$("h1").textContent=pages[id];section.id=id;$('a[href="#'+id+'"]').className="on";
function add(tag,parent,text="",cls=""){
 const el=document.createElement(tag);parent.append(el);el.textContent=text;el.className=cls;return el
}
function card(title,media="img"){
 const root=add("article",section),heading=add("h2",root,title);
 const label=add("span",heading,"","badge"),img=add(media,root);
 if(media==="img")img.alt=title;
 return {root,label,img,line:add("div",root,"","line")}
}
function link(root,url,name){
 const a=add("a",root,name,root===footer?"download":"");a.href=base+url;a.download=url
}
function button(name,fn,parent=footer){const b=add("button",parent,name);b.onclick=fn;return b}
function table(parent,headers,rows){
 let t=add("table",parent),head=add("tr",t);
 headers.forEach(v=>add("th",head,v));
 for(const row of rows){
  const tr=add("tr",t);
  for(const v of row)add("td",tr,v,["PASS","Reach"].includes(v)?"ok":["FAIL","Reject"].includes(v)?"no":"");
 }
}
function compare(rows){
 table(section,["Aiming","Shift (mm)","Final error (mm)","Last 0.2 s max (mm)","Result"],rows.map(([m,s,e,w,r])=>[m==="fixed"?"Fixed":"Camera",s>0?"+"+s:s,e.toFixed(3),w.toFixed(3),r]));
 for(const m of ["fixed","camera"]){
  const a=rows.filter(r=>r[0]===m);add("strong",footer,(m==="fixed"?"Fixed":"Camera")+"   "+a.filter(r=>r[4]==="PASS").length+" / "+a.length+"　　 ")
 }
 link(footer,"cases.csv","Save table ↓");
 $("p").textContent="Each trial starts from rest. A pass requires a permitted lift, sustained contact during transport, accurate placement and full release."
}
function masks(rows){
 let panels=rows.map((r,i)=>{
  const a=card(i?"Empty frame":"Loaded shuttle");a.label.textContent=r.count+" pixels";
  a.line.textContent=r.pixel?"Centre  ("+r.pixel.map(x=>x.toFixed(2)).join(", ")+") px":"No target   ·   PARK";
  link(a.root,r.name+"mask.png","Save mask ↓");return a
 });
 function set(mode){
  panels.forEach((a,i)=>a.img.src=(mode===0?"/part04/view/":base)+rows[i].name+(mode===1?"mask":"")+".png")
 }
 ["Original","Binary mask","Centre"].forEach((x,i)=>button(x,()=>set(i)));set(2);
 $("p").textContent="The white pixels pass all three channel tests. Fewer than 100 pixels returns None."
}
function ik(rows){
 const a=card("Top view","canvas"),c=a.img;c.width=900;c.height=506;
 const g=c.getContext("2d"),ox=370,oy=230,scale=704;
 const x=v=>ox+scale*v,y=v=>oy-scale*v;
 function draw(i){
  const r=rows[i],u=r.xy[0]+.26,v=r.xy[1];
  g.fillStyle="#15344b";g.fillRect(0,0,900,506);
  function point(X,Y,size,col){g.beginPath();g.arc(X,Y,size,0,Math.PI*2);g.fillStyle=col;g.fill()}
  function line(X,Y,A,B,col,w){g.strokeStyle=col;g.lineWidth=w;g.beginPath();g.moveTo(X,Y);g.lineTo(A,B);g.stroke()}
  point(ox,oy,scale*.45,"#25546c");point(ox,oy,scale*.05,"#102737");
  line(0,oy,900,oy,"#78a2b1",2);line(ox,0,ox,506,"#78a2b1",2);
  g.font="28px system-ui";g.fillStyle="#d6ebf5";g.fillText("+X",833,216);g.fillText("+Y",383,34);
  if(r.angles){
   let s=r.angles[0],X=x(.25*Math.cos(s)),Y=y(.25*Math.sin(s));
   line(ox,oy,X,Y,"#c5e4ef",32);line(X,Y,x(u),y(v),"#5be6c8",28);point(X,Y,19,"white")
  }
  point(ox,oy,15,"#cef3f3");point(x(u),y(v),15,"#ff9f50");
  g.fillStyle="white";g.fillText("Shoulder",ox-145,oy-32);g.fillText(r.name,x(u)-42,y(v)+43)
  a.label.textContent="r = "+(Math.hypot(u,v)*1000).toFixed(1)+" mm";
  a.line.textContent=r.angles?"Joint angles   "+r.angles.map(k=>k.toFixed(4)).join("  /  ")+" rad":"Rejected   ·   "+(i===3?"elbow limit":"outside reach")
 }
 const side=add("article",section);add("h2",side,"Targets in the bench frame");
 table(side,["Point","X (mm)","Y (mm)","Plan"],rows.map(r=>[r.name,...r.xy.map(v=>(v*1000).toFixed(2)),r.angles?"Reach":"Reject"]));
 add("div",side,"Forward error   "+rows[0].residual.toFixed(6)+" mm","line");
 rows.forEach((r,i)=>button(r.name,()=>draw(i)));draw(0);
 $("p").textContent="The orange dot marks the target. The shaded ring shows the geometric reach of the two links. Joint limits further restrict this branch."
}
function playback(rows){
 const view=id==="view",pick=id==="pick";
 const cards=rows.map((r,i)=>{
  const a=card(view?"Station view":r.label);
  link(a.root,r.key+".csv",view?"Shuttle position and velocity ↓":r.result+"   ·   CSV ↓");
  if(!view)link(footer,r.key+"touch.csv",(i?"Weak":"Normal")+" touch log ↓");
  return a
 });
 let shot=null;
 if(view){
  shot=card("Inspection camera");shot.img.src=base+"inspection.png";shot.label.textContent="1.120 s";
  shot.line.textContent="960 × 540 px    ·    Vertical field of view 38°";
  link(shot.root,"inspection.png","Save inspection.png ↓")
 }
 if(pick){
  const side=add("article",section);add("h2",side,"Pick sequence");
  table(side,["Time (s)","Command"],[["1.12","Capture"],["1.16","Approach"],["2.02","Lower"],["2.49","Close"],["2.80","Lift if permitted"],["3.51","Transfer"],["5.51","Release"]]);
 }
 const extra=Array.from(footer.children);footer.replaceChildren();
 const last=rows[0].frames.length-1;
 let k=0,playing=false,start=0;
 const play=button("Play",()=>{if(playing){pause();return}
  if(k===last)show(0);playing=true;play.textContent="Pause";start=performance.now()-k*40;requestAnimationFrame(tick)
 });play.id="play";
 function pause(){playing=false;play.textContent="Play"}
 function tick(t){if(!playing)return;let j=Math.floor((t-start)/40);if(j>k)show(j);
  if(k===last)pause();else requestAnimationFrame(tick)}
 const clock=add("output",footer),bar=add("input",footer);bar.type="range";bar.min=0;bar.max=last;bar.setAttribute("aria-label","Time");
 bar.oninput=()=>{pause();show(+bar.value)};
 let aside=add("aside",footer);
 for(const t of view?[0,.52,1,1.12]:[0,1.12,2.72,2.80,3.44,5.52,6.48])button(t.toFixed(2)+" s",()=>{pause();show(Math.round(t*25))},aside);
 function show(j){
  k=Math.min(j,last);clock.textContent=(k*.04).toFixed(2)+" s";bar.value=k;
  rows.forEach((r,i)=>{
   const [t,l,b,z,x,phase]=r.frames[k],a=cards[i];a.img.src=base+r.key+"-"+t+".jpg";
   a.label.textContent=view?"Feed   "+x.toFixed(2)+" mm":t<1120?"Feed":t<2020?"Approach":t<2490?"Lower":t<2800?(r.permit&&t>=r.permit?"Permitted":"Close"):phase==="retreat"?(t<3200?"Open":"Retreat"):t<3510?"Lift":t<4950?"Carry":t<5510?"Lower":t<5820?"Open":"Withdraw";
   a.line.textContent=view?"Part height   "+z.toFixed(1)+" mm":"L   "+l.toFixed(2)+" N　　 R   "+b.toFixed(2)+" N　　 z   "+z.toFixed(1)+" mm"
  })
 }
 show(view?last:0);
 const info=$("p");
 if(view)info.textContent="The feed command ends at 1.02 s. The photograph on the right stays fixed while the station replays.";
 else{extra.forEach(a=>info.append(a,document.createTextNode("　")));info.append("  Replay 40 ms   /   Touch log 1 ms")}
 let cache=[];
 for(const r of rows)for(const [t] of r.frames){let pic=new Image();pic.src=base+r.key+"-"+t+".jpg";cache.push(pic)}
}
fetch(base+"data.json").then(r=>r.ok?r.json():null).then(data=>{
 if(!data||!data.length){section.textContent="Run python part04/lab.py "+id+" in your lab and refresh.";return}
 if(data.some(r=>r.action==="park")){section.textContent="No valid target. Arm parked. Check your image and solver.";return}
 ;({ik,mask:masks,compare}[id]||playback)(data)
});
