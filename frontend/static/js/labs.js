Aero.EnvironmentLab = (()=>{
  const defaults={wind_speed:0,wind_direction:0,temperature_c:15,pressure_hpa:1013.25,density_kg_m3:null,turbulence:0,visibility:20,ground_elevation:0,gusts:false};
  const fields=[['wind_speed','Wind speed','m/s',0,100],['wind_direction','Wind from · clockwise N','deg',0,359],['temperature_c','Air temperature','°C',-70,60],['pressure_hpa','Sea-level pressure','hPa',500,1100],['density_kg_m3','Density override · blank = ISA','kg/m³',.2,2],['turbulence','Turbulence intensity','m/s',0,10],['visibility','Visibility','km',.1,200],['ground_elevation','Ground elevation','m',-500,5000]];
  Aero.environment={values:{...defaults}};
  function render(){
    const host=document.getElementById('environment-form');if(!host)return;const v=Aero.environment.values;
    host.innerHTML=`<div class="form-grid">${fields.map(([k,l,u,min,max])=>`<div class="field"><label>${l}</label><div class="input-with-unit"><input class="input mono" type="number" step="any" min="${min}" max="${max}" data-env="${k}" value="${v[k]??''}"><span class="unit">${u}</span></div></div>`).join('')}</div><label class="checkbox" style="margin-top:12px"><input type="checkbox" data-env="gusts" ${v.gusts?'checked':''}> Enable discrete wind gusts</label><div class="notice" style="margin-top:13px">Density is calculated from pressure and temperature when the override is blank. Turbulence is a deterministic smooth disturbance, not a certified Dryden/von Kármán model.</div>`;
    host.querySelectorAll('[data-env]').forEach(el=>el.addEventListener('input',()=>{read();update()}));update();
  }
  function read(){document.querySelectorAll('[data-env]').forEach(el=>{const k=el.dataset.env;Aero.environment.values[k]=el.type==='checkbox'?el.checked:(el.value===''?null:Number(el.value))});return Aero.environment.values}
  function atmosphere(alt=Aero.state?.position?.altitude||Aero.selectedAircraft()?.initial_altitude||0){const v=Aero.environment.values,h=Math.max(-500,Math.min(20000,alt));const tk=Math.max(180,288.15-.0065*h+v.temperature_c);const p=v.pressure_hpa*100*Math.pow(Math.max(.05,1-.0065*h/288.15),5.25588);const rho=v.density_kg_m3||p/(287.05287*tk);return {temperature_k:tk,pressure_hpa:p/100,density:rho,speed_of_sound:Math.sqrt(1.4*287.05287*tk)}}
  function update(){
    const v=Aero.environment.values,a=atmosphere();const host=document.getElementById('atmosphere-readouts');if(!host)return;
    const items=[['Air density',Aero.fmt(a.density,3),'kg/m³'],['Temperature',Aero.fmt(a.temperature_k-273.15,1),'°C'],['Static pressure',Aero.fmt(a.pressure_hpa,1),'hPa'],['Speed of sound',Aero.fmt(a.speed_of_sound,1),'m/s']];
    host.innerHTML=items.map(([l,n,u])=>`<div class="metric-card"><div class="metric-label">${l}</div><div class="metric-value" style="font-size:17px">${n}</div><div class="metric-unit">${u}</div></div>`).join('');
    document.getElementById('wind-description').textContent=v.wind_speed?`${v.wind_speed} m/s from ${v.wind_direction}°`:'Calm';drawWind();Aero.renderEnvironmentSummary?.();
  }
  function drawWind(){const c=document.getElementById('wind-canvas');if(!c)return;const g=c.getContext('2d'),w=c.width,h=c.height,x=w/2,y=h/2,r=105;g.clearRect(0,0,w,h);g.fillStyle='#12191D';g.fillRect(0,0,w,h);g.strokeStyle='#334249';g.lineWidth=1;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.stroke();g.beginPath();g.arc(x,y,r*.65,0,Math.PI*2);g.stroke();g.font='11px monospace';g.fillStyle='#82949B';g.textAlign='center';['N','E','S','W'].forEach((d,i)=>{const a=i*Math.PI/2-Math.PI/2;g.fillText(d,x+Math.cos(a)*(r+20),y+Math.sin(a)*(r+20)+4)});for(let d=0;d<360;d+=15){const a=(d-90)*Math.PI/180;g.beginPath();g.moveTo(x+Math.cos(a)*(r-5),y+Math.sin(a)*(r-5));g.lineTo(x+Math.cos(a)*r,y+Math.sin(a)*r);g.strokeStyle='#415159';g.stroke()}
    const v=Aero.environment.values,from=(v.wind_direction-90)*Math.PI/180,to=from+Math.PI,len=45+Math.min(70,v.wind_speed*2);g.strokeStyle='#65B9C7';g.fillStyle='#65B9C7';g.lineWidth=2;g.beginPath();g.moveTo(x+Math.cos(from)*30,y+Math.sin(from)*30);g.lineTo(x+Math.cos(from)*len,y+Math.sin(from)*len);g.stroke();const ex=x+Math.cos(to)*len,ey=y+Math.sin(to)*len;g.beginPath();g.moveTo(ex,ey);g.lineTo(ex-10*Math.cos(to-.5),ey-10*Math.sin(to-.5));g.lineTo(ex-10*Math.cos(to+.5),ey-10*Math.sin(to+.5));g.fill();g.fillStyle='#929DA3';g.font='10px monospace';g.fillText('AIRCRAFT',x,y+r+45);g.fillStyle='#DCE5E8';g.beginPath();g.arc(x,y,4,0,Math.PI*2);g.fill();
  }
  async function apply(){read();try{if(Aero.state?.started){const s=await Aero.api.put('/api/simulation/environment',Aero.environment.values);Aero.state=s;Aero.onState?.(s)}Aero.toast('Environmental conditions applied','success')}catch(e){Aero.toast(e.message,'error')}}
  function init(){document.getElementById('env-standard').onclick=()=>{Aero.environment.values={...defaults};render()};document.getElementById('env-apply').onclick=apply;render()}
  return {init,render,read,atmosphere};
})();

Aero.AeroLab = (()=>{
  let values={alpha:4,speed:60,area:16.2,density:1.225,mass:1150,clManual:1,cdManual:.04,manual:false,aircraftA:null,aircraftB:null};
  let charts={},envelopeCache={};
  function aircraftA(){return Aero.aircraft.find(a=>a.id===values.aircraftA)||Aero.selectedAircraft()||Aero.aircraft[0]}
  function aircraftB(){return Aero.aircraft.find(a=>a.id===values.aircraftB)||Aero.aircraft[1]||aircraftA()}
  function cl(alpha,p){const ar=p.wingspan**2/p.wing_area,k=p.induced_drag_k||1/(Math.PI*ar*p.oswald_efficiency);const stall=p.alpha_stall_deg*Math.PI/180,a=alpha*Math.PI/180,sg=a>=0?1:-1,aa=Math.abs(a);let c;if(aa<=stall)c=p.CL0*sg+p.CL_alpha*a;else{const cls=p.CL0*sg+p.CL_alpha*stall*sg,span=Math.max(.12,Math.PI/2-stall),decay=Math.max(.22,1-1.25*(aa-stall)/span),plate=2*Math.sin(aa)**2*Math.cos(aa);c=sg*Math.max(0,.72*cls*decay+.28*plate)}return {cl:Math.max(-p.CL_max*1.25,Math.min(p.CL_max*1.25,c)),k,stalled:aa>stall}}
  function renderControls(){
    const host=document.getElementById('aero-controls');if(!host)return;if(!values.aircraftA)values.aircraftA=Aero.selectedAircraftId;if(!values.aircraftB)values.aircraftB=Aero.aircraft.find(a=>a.id!==values.aircraftA)?.id||values.aircraftA;
    const a=aircraftA();
    if(!values.loaded){values.area=a.wing_area;values.mass=a.mass;values.speed=a.initial_airspeed;values.loaded=true}
    host.innerHTML=`<div class="field" style="margin-bottom:9px"><label>Aircraft A</label><select class="input" id="aero-aircraft-a">${Aero.aircraft.map(x=>`<option value="${x.id}" ${x.id===values.aircraftA?'selected':''}>${x.name}</option>`).join('')}</select></div><div class="field compare-only hidden" style="margin-bottom:9px"><label>Aircraft B</label><select class="input" id="aero-aircraft-b">${Aero.aircraft.map(x=>`<option value="${x.id}" ${x.id===values.aircraftB?'selected':''}>${x.name}</option>`).join('')}</select></div><div class="form-grid">
      ${[['alpha','Angle of attack','°',-12,40,.1],['speed','Airspeed','m/s',0,250,.5],['area','Wing area','m²',1,300,.1],['density','Air density','kg/m³',.2,2,.005],['mass','Aircraft mass','kg',20,200000,10],['clManual','Manual CL','',-2,3,.01],['cdManual','Manual CD','',0,1,.001]].map(([k,l,u,min,max,step])=>`<div class="field"><label>${l}</label><div class="input-with-unit"><input class="input mono" type="number" data-aero="${k}" value="${values[k]}" min="${min}" max="${max}" step="${step}"><span class="unit">${u}</span></div></div>`).join('')}</div><label class="checkbox" style="margin-top:10px"><input type="checkbox" id="aero-manual" ${values.manual?'checked':''}> Manual CL / CD override</label><div class="notice" style="margin-top:11px">Attached-flow CL is linear until ${a.alpha_stall_deg}°. Above stall the model blends a decaying post-stall term and is not a prediction of a specific aircraft.</div>`;
    host.querySelectorAll('[data-aero]').forEach(el=>el.addEventListener('input',()=>{values[el.dataset.aero]=Number(el.value);update()}));document.getElementById('aero-manual').onchange=e=>{values.manual=e.target.checked;update()};
    document.getElementById('aero-aircraft-a').onchange=e=>{values.aircraftA=Number(e.target.value);const p=aircraftA();values.area=p.wing_area;values.mass=p.mass;renderControls();update()};
    document.getElementById('aero-aircraft-b').onchange=e=>{values.aircraftB=Number(e.target.value);update()};
  }
  function calc(p=aircraftA(),alpha=values.alpha,speed=values.speed,area=values.area,density=values.density,mass=values.mass){const q=.5*density*speed**2,base=cl(alpha,p),CL=values.manual?values.clManual:base.cl,CD=values.manual?values.cdManual:p.CD0+base.k*CL**2;return {q,CL,CD,lift:q*area*CL,drag:q*area*CD,ld:CD?CL/CD:0,stalled:base.stalled,stallSpeed:Math.sqrt(2*mass*9.80665/(Math.max(.2,density)*area*p.CL_max)),weight:mass*9.80665}}
  function chartData(p){
    const area=p.id===aircraftA().id?values.area:p.wing_area;
    const alphas=Array.from({length:93},(_,i)=>-12+i*.56);
    const rows=alphas.map(a=>{const c=cl(a,p),CL=c.cl,CD=p.CD0+c.k*CL**2,q=.5*values.density*values.speed**2;return{alpha:a,cl:CL,cd:CD,lift:q*area*CL/1000,drag:q*area*CD/1000}});
    const speeds=Array.from({length:80},(_,i)=>5+i*(Math.max(100,(p.max_operating_speed||150))/79));
    const ld=speeds.map(v=>{const c=cl(values.alpha,p),CL=c.cl,CD=p.CD0+c.k*CL**2;return{x:v*1.94384,y:CD?CL/CD:0}});
    const speedLift=speeds.map(v=>{const c=cl(values.alpha,p),CL=c.cl,CD=p.CD0+c.k*CL**2,q=.5*values.density*v**2;return{x:v*1.94384,lift:q*area*CL/1000,drag:q*area*CD/1000,q:q/1000}});
    return{rows,ld,speedLift}
  }
  function makeChart(id,config){if(charts[id])charts[id].destroy();charts[id]=new Chart(document.getElementById(id),config)}
  function updateCharts(){
    const a=aircraftA(),b=aircraftB(),da=chartData(a),db=chartData(b),compare=document.getElementById('aero-compare-enabled')?.checked;
    makeChart('chart-aero-alpha',{type:'line',data:{datasets:[{label:`${a.name} · Lift kN`,data:da.rows.map(r=>({x:r.alpha,y:r.lift})),borderColor:'#65B9C7'},{label:`${a.name} · Drag kN`,data:da.rows.map(r=>({x:r.alpha,y:r.drag})),borderColor:'#D5A45D'},...(compare?[{label:`${b.name} · Lift kN`,data:db.rows.map(r=>({x:r.alpha,y:r.lift})),borderColor:'#65B9C7',borderDash:[5,4]},{label:`${b.name} · Drag kN`,data:db.rows.map(r=>({x:r.alpha,y:r.drag})),borderColor:'#D5A45D',borderDash:[5,4]}]:[])]},options:chartOptions('Angle of attack (°)','Force (kN)')});
    makeChart('chart-aero-speed',{type:'line',data:{datasets:[{label:a.name,data:da.ld,borderColor:'#65B9C7'},...(compare?[{label:b.name,data:db.ld,borderColor:'#D5A45D',borderDash:[5,4]}]:[])]},options:chartOptions('Airspeed (kt)','Lift / drag')});
  }
  function chartOptions(x,y){return{responsive:true,maintainAspectRatio:false,parsing:false,scales:{x:{type:'linear',title:{display:true,text:x}},y:{title:{display:true,text:y}}},plugins:{legend:{labels:{boxWidth:12,usePointStyle:true}}}}}
  function updateResults(){
    const r=calc(),host=document.getElementById('aero-results');if(!host)return;const thrust=aircraftA().max_thrust*(Aero.state?.controls?.throttle??.55),ax=(thrust-r.drag)/values.mass,ay=(r.lift-r.weight)/values.mass;
    host.innerHTML=`<div class="stat-row"><span>Dynamic pressure</span><span>${Aero.fmt(r.q/1000,3)} kPa</span></div><div class="stat-row"><span>Lift coefficient CL</span><span>${Aero.fmt(r.CL,4)}</span></div><div class="stat-row"><span>Drag coefficient CD</span><span>${Aero.fmt(r.CD,4)}</span></div><div class="stat-row"><span>Lift</span><span>${Aero.fmt(r.lift/1000,3)} kN</span></div><div class="stat-row"><span>Drag</span><span>${Aero.fmt(r.drag/1000,3)} kN</span></div><div class="stat-row"><span>Lift / drag</span><span>${Aero.fmt(r.ld,2)}</span></div><div class="stat-row"><span>1-g stall speed</span><span>${Aero.fmt(r.stallSpeed*1.94384,1)} kt</span></div><div class="stat-row"><span>Resultant acceleration</span><span>${Aero.fmt(Math.hypot(ax,ay),3)} m/s²</span></div><div style="margin-top:10px"><span class="badge ${r.stalled?'critical':''}">${r.stalled?'Post-stall approximation':'Attached-flow region'}</span></div>`;
    drawForces(r,thrust);
  }
  function drawForces(r,thrust){const c=document.getElementById('force-diagram');if(!c)return;const g=c.getContext('2d'),w=c.width,h=c.height;g.clearRect(0,0,w,h);g.fillStyle='#131A1E';g.fillRect(0,0,w,h);const x=w*.48,y=h*.48,scale=Math.min(90,45000/Math.max(r.weight,1));g.strokeStyle='#2B3A40';g.setLineDash([4,4]);g.beginPath();g.moveTo(30,y);g.lineTo(w-20,y);g.moveTo(x,20);g.lineTo(x,h-20);g.stroke();g.setLineDash([]);
    function arrow(dx,dy,color,label){const mag=Math.hypot(dx,dy);if(mag<1)return;const len=Math.min(105,Math.max(18,mag*scale)),ex=x+dx/mag*len,ey=y-dy/mag*len;g.strokeStyle=color;g.fillStyle=color;g.lineWidth=2;g.beginPath();g.moveTo(x,y);g.lineTo(ex,ey);g.stroke();const an=Math.atan2(ey-y,ex-x);g.beginPath();g.moveTo(ex,ey);g.lineTo(ex-8*Math.cos(an-.45),ey-8*Math.sin(an-.45));g.lineTo(ex-8*Math.cos(an+.45),ey-8*Math.sin(an+.45));g.fill();g.font='10px monospace';g.fillText(label,ex+7,ey-5)}
    arrow(0,r.lift,'#65B9C7',`L ${Aero.fmt(r.lift/1000,1)} kN`);arrow(-r.drag,0,'#D5A45D','D');arrow(thrust,0,'#D46C65','T');arrow(0,-r.weight,'#929DA3',`W ${Aero.fmt(r.weight/1000,1)} kN`);arrow(thrust-r.drag,r.lift-r.weight,'#E8ECEE','R');g.fillStyle='#65747A';g.font='9px monospace';g.fillText('RELATIVE WIND  →',20,h-15);
  }
  async function updateEnvelope(){
    const p=aircraftA();if(!p)return;
    try{
      if(!envelopeCache[p.id])envelopeCache[p.id]=await Aero.api.get(`/api/aircraft/${p.id}/envelope`);
      const env=envelopeCache[p.id],toKt=v=>v*1.94384;
      const stall=env.curve.map(r=>({x:toKt(r.stall_speed),y:r.altitude}));
      const accelerated=env.curve.map(r=>({x:toKt(r.stall_speed_load_factor),y:r.altitude}));
      const maxAlt=Math.max(...env.curve.map(r=>r.altitude));
      const datasets=[
        {label:'1-g stall boundary',data:stall,borderColor:'#D5A45D',backgroundColor:'rgba(213,164,93,.08)',fill:true},
        {label:`${Aero.fmt(env.max_load_factor,1)}-g stall boundary`,data:accelerated,borderColor:'#D46C65',borderDash:[5,4]},
        {label:'Max operating speed',data:[{x:toKt(env.max_operating_speed),y:0},{x:toKt(env.max_operating_speed),y:maxAlt}],borderColor:'#929DA3',borderDash:[3,3]}
      ];
      if(Aero.state?.started&&Aero.state.aircraft?.id===p.id)datasets.push({label:'Current state',data:[{x:toKt(Aero.state.airspeed),y:Aero.state.position.altitude}],borderColor:'#65B9C7',backgroundColor:'#65B9C7',pointRadius:4,showLine:false});
      makeChart('chart-envelope',{type:'line',data:{datasets},options:{...chartOptions('Airspeed (kt)','Altitude (m)'),plugins:{legend:{labels:{boxWidth:10}},tooltip:{callbacks:{}}}}});
    }catch(e){console.warn('Envelope',e)}
  }
  function update(){updateResults();updateCharts();updateEnvelope()}
  function init(){document.getElementById('aero-compare-enabled').onchange=()=>{document.querySelectorAll('.compare-only').forEach(e=>e.classList.toggle('hidden',!document.getElementById('aero-compare-enabled').checked));update()};document.getElementById('aero-reset').onclick=()=>{const a=Aero.selectedAircraft();values={...values,alpha:4,speed:a.initial_airspeed,area:a.wing_area,density:1.225,mass:a.mass,manual:false};renderControls();update()};renderControls();update()}
  return {init,renderControls,update};
})();

Aero.ExperimentLab = (()=>{
  const templates=[
    {name:'Effect of wing area on lift',kind:'wing_area',parameter:'wing_area',desc:'20% wing-area increase, identical mass and initial state.'},
    {name:'Effect of aircraft mass on acceleration',kind:'mass',parameter:'mass',desc:'Compare baseline mass with a 20% heavier configuration.'},
    {name:'Effect of wind on ground speed',kind:'wind_speed',parameter:'wind_speed',a:0,b:15,desc:'Zero wind versus 15 m/s headwind from north.'},
    {name:'Effect of angle of attack on lift',kind:'angle_of_attack',parameter:'angle_of_attack',a:2,b:10,desc:'Consistent speed and attitude initialization at two AoA values.'},
    {name:'Effect of drag on performance',kind:'CD0',parameter:'CD0',desc:'Baseline parasite drag versus a 50% increase.'},
    {name:'Effect of throttle on acceleration',kind:'throttle',parameter:'throttle',a:.45,b:.85,desc:'Two fixed throttle settings with the same aircraft.'},
    {name:'Compare two aircraft configurations',kind:'compare',parameter:null,desc:'Run two different library profiles from their own trim states.'},
    {name:'Compare atmospheric conditions',kind:'density_kg_m3',parameter:'density_kg_m3',a:1.225,b:.9,desc:'Sea-level density versus a lower-density atmosphere.'}
  ];
  let selected=0,lastResult=null,chart=null;
  function render(){
    const host=document.getElementById('experiment-templates');host.innerHTML=templates.map((t,i)=>`<div class="experiment-template ${i===selected?'selected':''}" data-template="${i}"><h4>${String(i+1).padStart(2,'0')} · ${t.name}</h4><p>${t.desc}</p></div>`).join('')+'<div class="panel-header" style="margin-top:8px"><div class="panel-title">Saved runs</div></div><div id="saved-experiments"></div>';host.querySelectorAll('[data-template]').forEach(el=>el.onclick=()=>{selected=Number(el.dataset.template);render()});renderConfig();loadSaved();
  }
  function defaultsFor(t){const a=Aero.selectedAircraft();if(t.a!==undefined)return[t.a,t.b];switch(t.kind){case'wing_area':return[a.wing_area,a.wing_area*1.2];case'mass':return[a.mass,a.mass*1.2];case'CD0':return[a.CD0,a.CD0*1.5];default:return[0,1]}}
  function renderConfig(){
    const t=templates[selected],a=Aero.selectedAircraft(),pair=defaultsFor(t),va=pair[0],vb=pair[1];
    const optionsA=Aero.aircraft.map(x=>`<option value="${x.id}" ${x.id===a.id?'selected':''}>${x.name}</option>`).join('');
    const secondId=Aero.aircraft[1]?.id||a.id;
    const optionsB=Aero.aircraft.map(x=>`<option value="${x.id}" ${x.id===secondId?'selected':''}>${x.name}</option>`).join('');
    const abFields=t.parameter?`<div class="field"><label>A · ${t.parameter}</label><input class="input mono" id="exp-value-a" type="number" step="any" value="${va}"></div><div class="field"><label>B · ${t.parameter}</label><input class="input mono" id="exp-value-b" type="number" step="any" value="${vb}"></div>`:'<div></div><div></div>';
    document.getElementById('experiment-title').textContent=t.name;
    document.getElementById('experiment-output').innerHTML='';
    document.getElementById('experiment-config').innerHTML=`<div class="form-grid" style="grid-template-columns:repeat(3,1fr)">
      <div class="field"><label>Experiment name</label><input class="input" id="exp-name" value="${t.name}"></div>
      <div class="field"><label>Aircraft A</label><select class="input" id="exp-aircraft-a">${optionsA}</select></div>
      <div class="field"><label>Aircraft B ${t.kind==='compare'?'':'(same profile)'}</label><select class="input" id="exp-aircraft-b" ${t.kind==='compare'?'':'disabled'}>${optionsB}</select></div>
      ${abFields}<div class="field"><label>Duration · seconds</label><input class="input mono" id="exp-duration" type="number" min="1" max="180" value="20"></div>
      </div><div class="notice" style="margin-top:11px">Each variant is integrated independently with RK4 at 0.02 s. Comparison mode uses each aircraft's own initialized trim state. No visual interpolation is used as experiment data.</div>`;
  }
  async function run(){const t=templates[selected],a=Aero.selectedAircraft();const body={name:document.getElementById('exp-name').value,kind:t.kind,aircraft_id:Number(document.getElementById('exp-aircraft-a').value),compare_aircraft_id:t.kind==='compare'?Number(document.getElementById('exp-aircraft-b').value):null,parameter:t.parameter,value_a:t.parameter?Number(document.getElementById('exp-value-a').value):null,value_b:t.parameter?Number(document.getElementById('exp-value-b').value):null,duration:Number(document.getElementById('exp-duration').value),environment:Aero.environment.values,controls:{throttle:.65,elevator:0,aileron:0,rudder:0,flaps:0,gear:false,brakes:0},save:true};const btn=document.getElementById('run-experiment');btn.disabled=true;btn.textContent='Integrating…';try{const result=await Aero.api.post('/api/experiments/run',body);lastResult=result.result;renderResults(result.result);loadSaved();Aero.toast('Experiment completed and saved','success')}catch(e){Aero.toast(e.message,'error')}finally{btn.disabled=false;btn.innerHTML='<i data-lucide="play"></i>Run A/B test';Aero.icons()}}
  function summaryRows(s){
    return [
      ['Final airspeed',s.final_airspeed,s.final_airspeed,'m/s'],
      ['Final altitude',s.final_altitude,s.final_altitude,'m'],
      ['Mean acceleration',s.mean_acceleration,s.mean_acceleration,'m/s²'],
      ['Initial lift',s.initial_lift/1000,s.initial_lift/1000,'kN'],
      ['Distance',s.distance/1000,s.distance/1000,'km']
    ];
  }
  function renderResults(r){
    const host=document.getElementById('experiment-output');
    const labels=['Final airspeed','Final altitude','Mean acceleration','Initial lift','Distance'];
    const keys=['final_airspeed','final_altitude','mean_acceleration','initial_lift','distance'];
    const divisors=[1,1,1,1000,1000],units=['m/s','m','m/s²','kN','km'];
    host.innerHTML=`<div class="summary-grid">${labels.map((label,i)=>`<div class="metric-card"><div class="metric-label">${label} · A → B</div><div class="metric-value" style="font-size:14px">${Aero.fmt(r.a.summary[keys[i]]/divisors[i],2)} → ${Aero.fmt(r.b.summary[keys[i]]/divisors[i],2)} <span class="metric-unit">${units[i]}</span></div></div>`).join('')}</div>
      <div class="panel" style="margin-top:10px"><div class="panel-header"><div class="panel-title">A/B telemetry comparison</div></div><div class="chart-wrap" style="height:260px"><canvas id="chart-experiment"></canvas></div></div>
      <div class="notice" style="margin-top:10px">Δ final airspeed (B−A): ${Aero.fmt(r.comparison.delta_final_airspeed,3)} m/s · Δ final altitude: ${Aero.fmt(r.comparison.delta_final_altitude,3)} m · Δ distance: ${Aero.fmt(r.comparison.delta_distance,2)} m.</div>`;
    if(chart)chart.destroy();
    chart=new Chart(document.getElementById('chart-experiment'),{
      type:'line',
      data:{datasets:[
        {label:'A · airspeed',data:r.a.samples.map(s=>({x:s.time,y:s.airspeed})),borderColor:'#65B9C7'},
        {label:'B · airspeed',data:r.b.samples.map(s=>({x:s.time,y:s.airspeed})),borderColor:'#D5A45D'},
        {label:'A · altitude',data:r.a.samples.map(s=>({x:s.time,y:s.altitude})),borderColor:'#65B9C7',borderDash:[4,3],yAxisID:'y1'},
        {label:'B · altitude',data:r.b.samples.map(s=>({x:s.time,y:s.altitude})),borderColor:'#D5A45D',borderDash:[4,3],yAxisID:'y1'}
      ]},
      options:{responsive:true,maintainAspectRatio:false,parsing:false,
        scales:{x:{type:'linear',title:{display:true,text:'Time (s)'}},y:{title:{display:true,text:'Airspeed (m/s)'}},y1:{position:'right',title:{display:true,text:'Altitude (m)'},grid:{drawOnChartArea:false}}},
        plugins:{legend:{labels:{boxWidth:10}}}}
    });
  }
  async function loadSaved(){const host=document.getElementById('saved-experiments');if(!host)return;try{const rows=await Aero.api.get('/api/experiments');host.innerHTML=rows.length?rows.slice(0,8).map(r=>`<div class="experiment-template" data-saved="${r.id}"><h4>${r.name}</h4><p>${r.kind} · ${new Date(r.created_at).toLocaleString()}</p></div>`).join(''):'<div class="empty" style="padding:12px">No saved experiments</div>';host.querySelectorAll('[data-saved]').forEach(el=>el.onclick=()=>{const row=rows.find(r=>r.id===Number(el.dataset.saved));if(row?.results?.a){lastResult=row.results;renderResults(row.results);document.getElementById('experiment-title').textContent=row.name}})}catch(e){host.innerHTML='<div class="empty">Unable to load experiments</div>'}}
  function init(){document.getElementById('run-experiment').onclick=run;render()}
  return {init,render,renderResults};
})();
