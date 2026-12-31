"use strict";
const $=s=>document.querySelector(s), id=location.hash.slice(1)||'loads', section=$("section"),footer=$("footer")
const topics={
 loads:["How much load does each foot carry?",[0,.80,2.40,3.60,5.20],"Left and right are the robot’s sides. Each trace samples the sum of normal forces under one foot."],
 balance:["When should the right foot leave the floor?",[0,1.60,2.80,3.60,6.40],"The two trials start from the same pose. Only the lateral centre of mass target changes."],
 route:["A change of heading at the third command",[0,4.96,16,18.96,22],"Heading is measured in the world frame. Speed commands are in the robot frame. The path uses half-second samples."],
 curb:["Where does the first contact occur?",[0,2.08,2.16,3.60,5.28],"Both runs use a 0.60 m/s forward command. Contact times come from 2 ms physics samples. Motion CSV contains 40 ms pose samples."],
 stairs:["What changes when ankle feedback is off?",[0,6.64,8.16,9.92,10,14.40],"The controller knows the stairs. Both feet must each support more than 30 N for at least 0.10 s per step. A shorter run holds its last frame."],
 high:["Three steps at two heights",[0,6.64,8.16,11.28,14.40],"Both the terrain and the landing plan change. Rise measures the vertical displacement of the pelvis."],
 starts:["How much does the start matter?",[0,6.56,6.64,8.16,14.40],"Positive offsets start closer to the stairs. All trials use 12 cm risers and ankle feedback. Check the first hit before judging the stop."],
 report:["One change, two outcomes",[0,6.64,9.92,10,14.40],"Download both silent movies and the comparison CSV. A replay holds the last available frame after a trial stops."]
}
const dir=x=>"/part06/"+x.topic+"/", put=(tag,root,label="",cl="")=>{let n=document.createElement(tag);n.textContent=label;n.className=cl;root.append(n);return n}
const btn=(root,label,fn)=>{let el=put("button",root,label);el.onclick=fn;return el}
function link(root,href,label){let el=put("a",root,label);el.href=href;el.download=href.split("/").pop()}
function draw(canvas,frames,index){
 const g=canvas.getContext("2d")
 g.clearRect(0,0,800,450)
 g.font="600 24px system-ui"
 const x=i=>70+692*i/(frames.length-1), y=f=>384-f*.91
 for (let a of [0,80,160,240,320]){
  g.fillStyle="#46617a";g.fillText(a,7,y(a)+8)
  g.fillStyle="#dfe9ee";g.fillRect(65,y(a),699,2)
 }
 for(let a of [0,2,4,6]){g.fillStyle="#36526c";g.fillText(a+" s",x(a/.08)-9,427)}
 for(let j of [0,1]){
  g.fillStyle=g.strokeStyle=["#067c67","#cf5d12"][j];g.fillText(j?"Right":"Left",260+j*176,43)
  g.beginPath();g.lineWidth=5
  frames.forEach((s,k)=>g.lineTo(x(k),y(Math.min(360,s[5+j]))));g.stroke()
 }
 g.fillStyle="#172f49";g.fillRect(x(index)-2,57,4,330)
}
function feet(canvas,m,index){
 const g=canvas.getContext("2d");g.clearRect(0,0,800,450)
 for(let j of [0,1]){
  const x0=210+j*380,col=j?"#b95313":"#076a62"
  g.fillStyle=col;g.font="bold 25px system-ui";g.fillText(j?"Right":"Left",x0-36,47)
  g.fillStyle="#eaf1f4";g.fillRect(x0-118,75,236,330)
  for(let [i,[x,y]] of m.pads[j].entries()){
   let u=x0-y*1780,v=278-x*1310,load=m.samples[index][j][i]
   g.fillStyle=load>0?col:"#98acba";g.beginPath();g.arc(u,v,12+Math.min(22,load*.17),0,2*Math.PI);g.fill()
   g.font="600 21px system-ui";g.fillStyle="#18384e";g.fillText(load.toFixed(1),u-20,v+53)
  }
 }
}
function path(canvas,frames,k){
 let g=canvas.getContext("2d");g.clearRect(0,0,280,162);g.fillStyle="#fcffffee";g.fillRect(0,0,280,162)
 const x=p=>19+p*22,y=p=>135-p*22
 g.beginPath();g.strokeStyle="#bccfd8";g.lineWidth=2;g.moveTo(14,133);g.lineTo(266,133);g.moveTo(19,6);g.lineTo(19,150);g.stroke()
 g.beginPath();g.strokeStyle="#047968";g.lineWidth=5
 for(let i=0;i<=k;i++)g.lineTo(x(frames[i][1]),y(frames[i][2]))
 g.stroke();g.fillStyle="#d6580c";g.beginPath();g.arc(x(frames[k][1]),y(frames[k][2]),8,0,Math.PI*2);g.fill()
 g.fillStyle="#153847";g.font="bold 17px system-ui";g.fillText("Y",3,22);g.fillText("X",257,155)
}
function replay(data){
 let handle,playing=false,pair=data.slice(0,2),frame=0,start=0
 function build(){
  section.replaceChildren();footer.replaceChildren()
  const cards=pair.map(r=>{
   let el=put("article",section),h=put("h2",el,r.label),status=put("span",h),im=put("img",el)
   im.alt=r.label
   let strip=put("div",el,"","loads"),cells=[put("span",strip),put("span",strip)],line=put("div",el,"","line")
   link(el,dir(r)+r.key+".csv","Motion CSV")
   link(el,dir(r)+r.key+".json","Results")
   if(id==="report")link(el,"/part06/report/"+r.key+".mp4","Save MP4")
   let map;if(id==="route"){map=put("canvas",el,"","map");map.width=280;map.height=162}return {status,im,cells,line,map}
  })
  let chart,pads=false
  if(id==="loads"){
   let right=put("article",section)
   put("h2",right,"Normal force on the floor (N)")
   chart=put("canvas",right);chart.width=800;chart.height=450
   put("div",right,"Hold from 3.40 to 3.90 s","line")
   put("div",right,"End means   "+pair[0].measure.last.join(" / ")+" N","line")
  }
  const last=Math.max(...pair.map(r=>r.frames.length))-1
  const play=btn(footer,"Play",()=>{if(playing){pause();return}if(frame===last)show(0);playing=true;play.textContent="Pause";start=performance.now()-frame*80;handle=requestAnimationFrame(tick)})
  play.id="play";let out=put("output",footer),bar=put("input",footer);bar.type="range";bar.min=0;bar.max=last;bar.setAttribute("aria-label","Time")
  bar.oninput=()=>{pause();show(+bar.value)}
  let side=put("aside",footer)
  function pause(){playing=false;cancelAnimationFrame(handle);play.textContent="Play"}
  function tick(t){if(!playing)return;let i=Math.max(0,Math.min(last,Math.floor((t-start)/80)));if(i!==frame)show(i);if(i>=last)pause();else handle=requestAnimationFrame(tick)}
  if(chart){btn(side,"Pads",()=>{pause();pads=true;show(frame)});btn(side,"Trace",()=>{pause();pads=false;show(frame)})}
  if(["curb","starts"].includes(id))for(let row of data.slice(1)){
   let title=id==="curb"?Math.round(row.measure.height_m*100)+" cm":Math.round(row.measure.offset_m*1000)+" mm"
   let b=btn(side,title,()=>{pause();pair=[data[0],row];build()})
   if(row===pair[1])b.className="active"
  }
  for(let t of topics[id][1])btn(side,t.toFixed(2)+" s",()=>{pause();show(Math.min(last,Math.round(t/.08)))})
  btn(side,"End",()=>{pause();show(last)})
  if(id==="report")link(footer,"/part06/report/comparison.csv","Comparison CSV")
  function show(n){
   frame=n;bar.value=n;let t=n*.08;out.textContent=t.toFixed(2)+" s"
   pair.forEach((r,i)=>{
    let k=Math.min(r.frames.length-1,n),s=r.frames[k],m=r.measure,c=cards[i],alarm=false
    let l="",a="",b="",u=""
    c.im.src=dir(r)+r.key+"-"+k+".jpg"
    if(["loads","balance"].includes(id)){
     u="Pelvis   "+s[1].toFixed(3)+" m";a="Left   "+s[5].toFixed(1)+" N";b="Right   "+s[6].toFixed(1)+" N"
     l="Right gap   "+(1000*s[4]).toFixed(1)+" mm    ·    Minimum pelvis   "+m.minimum+" m"
     if(chart){if(pads)feet(chart,m,k);else draw(chart,r.frames,k)}
    }else if(id==="route"){
     path(c.map,r.frames,k);u="Heading   "+s[4].toFixed(2)+"°"
     a="X   "+s[1].toFixed(2)+" m";b="Y   "+s[2].toFixed(2)+" m"
     l="Full path   "+m.travel_m+" m   ·   Landings   "+m.left+" L / "+m.right+" R"
    }else if(id==="curb"){
     u="X   "+s[1].toFixed(2)+" m";a="Pelvis   "+s[3].toFixed(2)+" m";b=m.stable?"Stable finish":"Failed finish"
     l=t<m.first_step_contact[0]?"No step contact yet":"First   "+m.first_step_contact[0]+" s    ·    "+m.first_step_contact[1]+"    ·    |nz| "+m.first_step_contact[2]
     alarm=t>=m.first_step_contact[0]&&!m.stable
    }else{
     let load=(j,label)=>{let v=s.slice(j,j+4),f=Math.max(...v);return label+"    "+(f>1?"level "+v.indexOf(f)+"   ·   "+f.toFixed(0)+" N":"—")}
     a=load(12,"L");b=load(16,"R");u="Rise   "+((k===r.frames.length-1?m.pelvis_rise_m:s[3]-r.frames[0][3])*100).toFixed(2)+" cm"
     let hit=Object.entries(m.bad_contacts)[0];alarm=!!hit&&t>=hit[1]
     l=alarm?"First hit   "+hit[1]+" s   ·   "+hit[0]:"No flagged contacts so far"
     if(n===last)l=m.passed?"PASS   ·   Final peak speed   "+m.final_peak_speed+" m/s":"FAIL   ·   "+(alarm?hit[0]+" at "+hit[1]+" s":"Check results")
    }
    c.status.textContent=u;c.cells[0].textContent=a;c.cells[1].textContent=b;c.line.textContent=l;c.line.className="line"+(alarm?" bad":"")
   })
  }
  show(0)
  for(let r of pair)r.frames.forEach((_,i)=>{let im=new Image();im.src=dir(r)+r.key+"-"+i+".jpg"})
 }
 build()
}
window.onhashchange=()=>location.reload()
if(topics[id]){
 document.body.id=id;$("h1").textContent=topics[id][0];$("p").textContent=topics[id][2];$('nav a[href="#'+id+'"]').className="on"
 fetch("/part06/"+id+"/data.json").then(r=>r.ok?r.json():null).then(data=>{if(data)replay(data);else section.textContent="Complete the corresponding run in the lab and refresh this page."})
}
