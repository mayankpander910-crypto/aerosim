Aero.Instruments = (()=>{
  const C={bg:'#10171B',face:'#151E23',ring:'#4A5A60',text:'#DCE5E8',dim:'#718289',cyan:'#65B9C7',amber:'#D5A45D',red:'#D46C65',green:'#78A98B'};
  const rad=d=>d*Math.PI/180;
  function ctx(id){const c=document.getElementById(id);return c?[c,c.getContext('2d'),c.width,c.height]:[null,null,0,0]}
  function base(g,w,h){
    g.clearRect(0,0,w,h);g.fillStyle=C.bg;g.fillRect(0,0,w,h);
    const x=w/2,y=h/2+2,r=Math.min(w,h)*.41;
    g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fillStyle=C.face;g.fill();g.lineWidth=2;g.strokeStyle=C.ring;g.stroke();
    return [x,y,r];
  }
  function text(g,str,x,y,size=12,color=C.text,align='center'){
    g.fillStyle=color;g.font=`${size}px "IBM Plex Mono",Consolas,monospace`;g.textAlign=align;g.textBaseline='middle';g.fillText(str,x,y);
  }
  function arc(g,x,y,r,a0,a1,color,width=2){
    g.beginPath();g.arc(x,y,r,rad(a0),rad(a1));g.strokeStyle=color;g.lineWidth=width;g.stroke();
  }
  function needle(g,x,y,r,angle,color=C.text,length=.78){
    g.save();g.translate(x,y);g.rotate(rad(angle));g.beginPath();g.moveTo(-5,3);g.lineTo(0,-r*length);g.lineTo(5,3);g.closePath();g.fillStyle=color;g.fill();g.restore();
    g.beginPath();g.arc(x,y,3,0,Math.PI*2);g.fillStyle='#A7B4B9';g.fill();
  }
  function ticks(g,x,y,r,max,step,start=135,end=405,formatter=null){
    for(let v=0;v<=max+1e-6;v+=step){const a=rad(start+(end-start)*v/max);const major=Math.abs(v/step-Math.round(v/step))<1e-6;
      g.beginPath();g.moveTo(x+Math.cos(a)*r*.82,y+Math.sin(a)*r*.82);g.lineTo(x+Math.cos(a)*r*.93,y+Math.sin(a)*r*.93);g.strokeStyle=major?'#9AA9AE':'#526168';g.lineWidth=major?1.2:.7;g.stroke();
      if(formatter&&major){const tx=x+Math.cos(a)*r*.66,ty=y+Math.sin(a)*r*.66;text(g,formatter(v),tx,ty,7,'#93A3A9');}
    }
  }
  function airspeed(s){
    const [c,g,w,h]=ctx('inst-asi');if(!g)return;const [x,y,r]=base(g,w,h);
    const av=Aero.settings.units==='aviation';const value=s?(s.airspeed||0)*(av?1.94384:1):0;
    const vmo=(s?.aircraft?.max_operating_speed||100)*(av?1.94384:1);const max=Math.ceil(vmo/50)*50;
    ticks(g,x,y,r,max,max/10,135,405,v=>v.toFixed(0));arc(g,x,y,r*.96,135,135+270*Math.min(value/max,.9),C.red,2);
    const angle=135+270*Math.min(value/max,1);needle(g,x,y,r,angle);
    text(g,value.toFixed(0),x,y+r*.39,13,C.text);text(g,av?'KNOTS':'m/s',x,y+r*.59,7,C.dim);
  }
  function attitude(s){
    const [c,g,w,h]=ctx('inst-ai');if(!g)return;const x=w/2,y=h/2+2,r=Math.min(w,h)*.41;
    g.clearRect(0,0,w,h);g.fillStyle=C.bg;g.fillRect(0,0,w,h);g.save();g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.clip();
    const roll=rad(s?.attitude?.roll||0),pitch=s?.attitude?.pitch||0;
    g.translate(x,y);g.rotate(-roll);const pp=Math.max(-35,Math.min(35,pitch))*r/35;
    g.fillStyle='#315A70';g.fillRect(-r*2,-r*2,r*4,r*2+pp);g.fillStyle='#66553D';g.fillRect(-r*2,pp,r*4,r*2);
    g.strokeStyle='#D5DDDF';g.lineWidth=1.2;g.beginPath();g.moveTo(-r*2,pp);g.lineTo(r*2,pp);g.stroke();
    g.font='7px monospace';g.fillStyle='#D7E1E5';g.textAlign='center';
    for(let p=-30;p<=30;p+=10){if(p===0)continue;const yy=pp-p*r/35;g.beginPath();g.moveTo(-14,yy);g.lineTo(14,yy);g.strokeStyle='#D7E1E5';g.lineWidth=.7;g.stroke();g.fillText(`${Math.abs(p)}`,24,yy+2)}
    g.restore();g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.strokeStyle=C.ring;g.lineWidth=2;g.stroke();
    g.strokeStyle=C.amber;g.lineWidth=2;g.beginPath();g.moveTo(x-27,y);g.lineTo(x-8,y);g.lineTo(x,y+5);g.lineTo(x+8,y);g.lineTo(x+27,y);g.stroke();
    for(let a=-60;a<=60;a+=30){const an=rad(a-90);g.beginPath();g.moveTo(x+Math.cos(an)*r*.87,y+Math.sin(an)*r*.87);g.lineTo(x+Math.cos(an)*r*.95,y+Math.sin(an)*r*.95);g.strokeStyle='#C4D0D5';g.lineWidth=1;g.stroke()}
    text(g,`${(s?.attitude?.pitch||0).toFixed(1)}°`,x,y+r*.69,8,C.text);
  }
  function altimeter(s){
    const [c,g,w,h]=ctx('inst-alt');if(!g)return;const [x,y,r]=base(g,w,h);const av=Aero.settings.units==='aviation';
    const alt=(s?.position?.altitude||0)*(av?3.28084:1);const max=av?10000:3000;const step=av?1000:500;
    ticks(g,x,y,r,max,step,135,405,v=>v/1000>=1?`${v/1000}k`:v);
    const hundreds=((alt%max)+max)%max;needle(g,x,y,r,135+270*hundreds/max,C.text);
    text(g,alt.toFixed(0),x,y+r*.4,12);text(g,av?'FEET':'METERS',x,y+r*.6,7,C.dim);
  }
  function vsi(s){
    const [c,g,w,h]=ctx('inst-vsi');if(!g)return;const [x,y,r]=base(g,w,h);const av=Aero.settings.units==='aviation';
    const raw=(s?.vertical_speed||0)*(av?196.8504:1);const max=av?2000:10;const val=Math.max(-max,Math.min(max,raw));
    for(const v of [-max,-max/2,0,max/2,max]){const a=rad(180-(v/max)*120);text(g,Math.abs(v/ (av?1000:1)).toFixed(av?0:0),x+Math.cos(a)*r*.67,y+Math.sin(a)*r*.67,7,C.dim)}
    arc(g,x,y,r*.9,60,300,'#33444B',1);needle(g,x,y,r,180-(val/max)*120,val>max*.8?C.amber:C.text);
    text(g,raw.toFixed(0),x,y+r*.42,11);text(g,av?'FT/MIN':'m/s',x,y+r*.61,7,C.dim);
  }
  function heading(s){
    const [c,g,w,h]=ctx('inst-hsi');if(!g)return;const [x,y,r]=base(g,w,h);const hdg=s?.heading||0;
    g.save();g.translate(x,y);g.rotate(-rad(hdg));const names={0:'N',90:'E',180:'S',270:'W'};
    for(let d=0;d<360;d+=15){const a=rad(d-90);g.save();g.rotate(rad(d));g.beginPath();g.moveTo(0,-r*.85);g.lineTo(0,-r*(d%45===0?.72:.79));g.strokeStyle=d%45===0?'#BCC9CD':'#63747A';g.lineWidth=d%45===0?1.2:.7;g.stroke();g.restore();
      if(d%90===0)text(g,names[d],Math.cos(a)*r*.58,Math.sin(a)*r*.58,9,d===0?C.amber:C.text)}
    g.restore();g.beginPath();g.moveTo(x,y-r*.8);g.lineTo(x-4,y-r*.66);g.lineTo(x+4,y-r*.66);g.fillStyle=C.amber;g.fill();
    text(g,`${hdg.toFixed(0).padStart(3,'0')}°`,x,y+4,13);text(g,'MAG · SIM',x,y+r*.35,7,C.dim);
  }
  function turn(s){
    const [c,g,w,h]=ctx('inst-turn');if(!g)return;g.clearRect(0,0,w,h);g.fillStyle=C.bg;g.fillRect(0,0,w,h);
    const yawRate=(s?.angular_velocity?.r||0)*180/Math.PI;const throttle=(s?.controls?.throttle||0)*100;
    text(g,'TURN RATE',w/2,17,8,C.dim);text(g,`${yawRate>=0?'+':''}${yawRate.toFixed(1)}°/s`,w/2,36,12,Math.abs(yawRate)>6?C.amber:C.text);
    const x=20,y=59,ww=w-40;g.fillStyle='#253238';g.fillRect(x,y,ww,5);g.fillStyle=C.cyan;g.fillRect(x+ww/2,y,Math.max(-1,Math.min(1,yawRate/6))*ww/2,5);g.fillStyle='#A8B7BC';g.fillRect(x+ww/2-1,y-3,2,11);
    text(g,'THROTTLE',w/2,89,8,C.dim);g.fillStyle='#253238';g.fillRect(20,105,w-40,10);g.fillStyle=C.amber;g.fillRect(20,105,(w-40)*throttle/100,10);g.strokeStyle='#46565C';g.strokeRect(20,105,w-40,10);text(g,`${throttle.toFixed(0)}%`,w/2,132,12);
  }
  function update(s){if(!s)return;
    const asiLabel=document.getElementById('label-asi'),altLabel=document.getElementById('label-alt');
    if(asiLabel)asiLabel.textContent=`Airspeed · ${Aero.settings.units==='aviation'?'kt':'m/s'}`;
    if(altLabel)altLabel.textContent=`Altitude · ${Aero.settings.units==='aviation'?'ft':'m'}`;
    airspeed(s);attitude(s);altimeter(s);vsi(s);heading(s);turn(s)
  }
  return {update};
})();