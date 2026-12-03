window.Aero = window.Aero || {};
Aero.state = null;
Aero.aircraft = [];
Aero.selectedAircraftId = Number(localStorage.getItem('aerosim.aircraft')) || null;
Aero.settings = {units:'aviation',control_sensitivity:1,time_step:.01,simulation_speed:1,broadcast_rate:20,recording_interval:.1,show_forces:true};
Aero.wsConnected = false;

Aero.api = {
  async request(path, options={}) {
    const config = {...options, headers:{'Content-Type':'application/json',...(options.headers||{})}};
    if (config.body && typeof config.body !== 'string') config.body = JSON.stringify(config.body);
    const response = await fetch(path, config);
    if (!response.ok) {
      let detail = `${response.status} ${response.statusText}`;
      try { const data = await response.json(); detail = data.detail || detail; } catch (_) {}
      throw new Error(Array.isArray(detail) ? detail.map(x=>x.msg).join(', ') : detail);
    }
    const type = response.headers.get('content-type') || '';
    return type.includes('json') ? response.json() : response.text();
  },
  get(path){return this.request(path)},
  post(path,body={}){return this.request(path,{method:'POST',body})},
  put(path,body={}){return this.request(path,{method:'PUT',body})},
  delete(path){return this.request(path,{method:'DELETE'})},
  aircraft: {
    list(){return Aero.api.get('/api/aircraft')},
    get(id){return Aero.api.get(`/api/aircraft/${id}`)},
    create(data){return Aero.api.post('/api/aircraft',data)},
    update(id,data){return Aero.api.put(`/api/aircraft/${id}`,data)},
    duplicate(id){return Aero.api.post(`/api/aircraft/${id}/duplicate`)},
    restore(id){return Aero.api.post(`/api/aircraft/${id}/restore`)},
    remove(id){return Aero.api.delete(`/api/aircraft/${id}`)}
  }
};

Aero.toast = function(message, type='') {
  const el = document.createElement('div'); el.className = `toast ${type}`; el.textContent = message;
  document.getElementById('toasts').appendChild(el);
  setTimeout(()=>{el.style.opacity='0';el.style.transition='opacity .25s';setTimeout(()=>el.remove(),250)},4200);
};
Aero.icons = function(){ if(window.lucide) lucide.createIcons({attrs:{'stroke-width':1.6}}); };
Aero.fmt = (v,d=1)=>Number.isFinite(Number(v))?Number(v).toFixed(d):'—';
Aero.duration = function(seconds){
  seconds=Math.max(0,Number(seconds)||0); const m=Math.floor(seconds/60); const s=seconds-m*60;
  return `${String(m).padStart(2,'0')}:${s.toFixed(1).padStart(4,'0')}`;
};
Aero.units = {
  speed(v){return Aero.settings.units==='aviation'?[(v*1.94384449).toFixed(1),'kt']:[Number(v).toFixed(1),'m/s']},
  altitude(v){return Aero.settings.units==='aviation'?[(v*3.2808399).toFixed(0),'ft']:[Number(v).toFixed(1),'m']},
  distance(v){return Aero.settings.units==='aviation'?[(v/1852).toFixed(2),'NM']:[ (v/1000).toFixed(2),'km']},
  vertical(v){return Aero.settings.units==='aviation'?[(v*196.850394).toFixed(0),'fpm']:[Number(v).toFixed(1),'m/s']}
};
Aero.schematic = function(aircraft, large=false){
  const span=aircraft?.wingspan||10, area=aircraft?.wing_area||15;
  const chord=aircraft?.mean_chord||1.5, engines=aircraft?.engine_count||1;
  const jet=aircraft?.engine_type==='jet';
  let engineMarks='';
  for(let i=0;i<engines;i++){const x=engines===1?100:72+i*(56/Math.max(1,engines-1));engineMarks+=`<ellipse cx="${x}" cy="92" rx="${jet?7:5}" ry="${jet?15:10}" fill="#26343A" stroke="#65B9C7" stroke-width=".8"/>`}
  return `<svg viewBox="0 0 200 160" fill="none" aria-label="Aircraft planform schematic"><g stroke="#60747B" stroke-width=".6" opacity=".35"><path d="M0 20H200M0 60H200M0 100H200M0 140H200M20 0V160M60 0V160M100 0V160M140 0V160M180 0V160"/></g><g><path d="M100 10C96 22 95 44 95 70L27 104L27 114L94 96L91 129L72 141V148L100 140L128 148V141L109 129L106 96L173 114V104L105 70C105 44 104 22 100 10Z" fill="#2A373D" stroke="#8AA5AC" stroke-width="1"/><path d="M100 13V138M30 109L95 89M170 109L105 89" stroke="#65B9C7" stroke-width=".6" opacity=".65"/>${engineMarks}<circle cx="100" cy="83" r="2" fill="#D5A45D"/></g><g fill="#71858C" font-family="monospace" font-size="6"><text x="5" y="154">SPAN ${Aero.fmt(span,1)} m</text><text x="142" y="154">S ${Aero.fmt(area,1)} m²</text></g></svg>`;
};
Aero.selectedAircraft = function(){return Aero.aircraft.find(a=>a.id===Aero.selectedAircraftId)||Aero.aircraft[0]||null};
Aero.selectAircraft = async function(id, persist=true){
  Aero.selectedAircraftId=Number(id);
  if(persist) localStorage.setItem('aerosim.aircraft',id);
  const select=document.getElementById('aircraft-select'); if(select) select.value=id;
  document.dispatchEvent(new CustomEvent('aerosim:aircraft-selected'));
};
Aero.refreshAircraft = async function(){
  Aero.aircraft=await Aero.api.aircraft.list();
  if(!Aero.aircraft.some(a=>a.id===Aero.selectedAircraftId)) Aero.selectedAircraftId=Aero.aircraft[0]?.id||null;
  const select=document.getElementById('aircraft-select');
  select.innerHTML=Aero.aircraft.map(a=>`<option value="${a.id}">${a.name}</option>`).join('');
  if(Aero.selectedAircraftId) select.value=Aero.selectedAircraftId;
  document.dispatchEvent(new CustomEvent('aerosim:aircraft-loaded'));
  return Aero.aircraft;
};
Aero.startFlight = async function(aircraftId=Aero.selectedAircraftId){
  if(!aircraftId) throw new Error('Select an aircraft first');
  const env=Aero.environment?.values||undefined;
  const settings={time_step:Number(Aero.settings.time_step)||.01,speed:Number(Aero.settings.simulation_speed)||1,integrator:'rk4'};
  const state=await Aero.api.post('/api/simulation/start',{aircraft_id:aircraftId,environment:env,settings});
  Aero.replayActive=false;document.getElementById('sim-replay-bar')?.classList.add('hidden');Aero.Scene?.resetInterpolation();
  Aero.state=state; Aero.onState?.(state); Aero.showView('simulator'); Aero.toast('Simulation started · RK4 fixed-step engine','success');
  return state;
};
Aero.connect = function(){
  if(Aero.socket && [WebSocket.OPEN,WebSocket.CONNECTING].includes(Aero.socket.readyState)) return;
  const protocol=location.protocol==='https:'?'wss':'ws';
  const socket=new WebSocket(`${protocol}://${location.host}/ws/flight`)
  Aero.socket=socket;
  socket.onopen=()=>{Aero.wsConnected=true;document.querySelector('.system-dot')?.classList.add('ok')};
  socket.onmessage=(event)=>{const msg=JSON.parse(event.data);if(msg.type==='state'){Aero.state=msg.data;Aero.onState?.(msg.data)}else if(msg.type==='error')Aero.toast(msg.message,'error')};
  socket.onclose=()=>{Aero.wsConnected=false;setTimeout(()=>Aero.connect(),1500)};
  socket.onerror=()=>socket.close();
};
Aero.sendControls = function(values){
  if(Aero.socket?.readyState===WebSocket.OPEN) Aero.socket.send(JSON.stringify({type:'controls',data:values}));
  else Aero.api.post('/api/simulation/controls',values).catch(e=>Aero.toast(e.message,'error'));
};
Aero.download = function(url){const a=document.createElement('a');a.href=url;a.download='';document.body.appendChild(a);a.click();a.remove()};
Aero.chartTheme = function(){
  if(!window.Chart) return;
  Chart.defaults.color='#829198';Chart.defaults.borderColor='rgba(70,85,92,.35)';Chart.defaults.font.family="'IBM Plex Mono',Consolas,monospace";Chart.defaults.font.size=9;
  Chart.defaults.animation=false;Chart.defaults.elements.point.radius=0;Chart.defaults.elements.line.borderWidth=1.5;
};