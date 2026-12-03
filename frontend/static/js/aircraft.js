Aero.aircraftModule = (()=>{
  const esc=s=>String(s??'').replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
  const sections=[
    ['Identity','identity',[['name','Aircraft name','text'],['category','Category','text'],['description','Description','textarea']]],
    ['Mass & geometry','geometry',[['mass','Mass','kg'],['max_takeoff_mass','Max takeoff mass','kg'],['wing_area','Wing area','m²'],['wingspan','Wingspan','m'],['mean_chord','Mean chord','m'],['cg_percent_mac','CG location','% MAC'],['max_load_factor','Max load factor','g'],['min_load_factor','Min load factor','g']]],
    ['Aerodynamic model','aero',[['CL0','Zero-alpha lift CL0',''],['CL_alpha','Lift curve slope','/rad'],['CL_max','Maximum lift coefficient',''],['alpha_stall_deg','Critical angle of attack','deg'],['CD0','Parasite drag CD0',''],['oswald_efficiency','Oswald efficiency',''],['Cm_alpha','Pitch stiffness Cmα','/rad'],['Cm_elevator','Elevator power Cmδe','/rad'],['Cl_aileron','Aileron power Clδa','/rad'],['Cn_rudder','Rudder power Cnδr','/rad'],['dCL_flaps','Flap lift increment',''],['dCD_flaps','Flap drag increment','']]],
    ['Inertia tensor','inertia',[['ixx','Ixx · roll','kg m²'],['iyy','Iyy · pitch','kg m²'],['izz','Izz · yaw','kg m²'],['ixz','Ixz · product','kg m²']]],
    ['Propulsion & controls','engine',[['engine_type','Engine model','select:propeller,jet'],['engine_count','Engine count',''],['max_thrust','Maximum total thrust','N'],['fuel_capacity','Fuel capacity','kg'],['fuel_flow_max','Reference fuel flow','kg/s'],['engine_temp_max','Illustrative max temperature','°C'],['elevator_limit_deg','Elevator limit','deg'],['aileron_limit_deg','Aileron limit','deg'],['rudder_limit_deg','Rudder limit','deg']]],
    ['Initial flight condition','initial',[['initial_airspeed','Initial airspeed','m/s'],['initial_altitude','Initial altitude AGL','m'],['max_operating_speed','Max operating speed','m/s']]]
  ];
  let draft=null;
  function renderLibrary(){
    const list=document.getElementById('aircraft-list');if(!list)return;
    document.getElementById('library-count').textContent=`${Aero.aircraft.length} profiles`;
    list.innerHTML=`<table class="data-table"><thead><tr><th>Profile</th><th>Category</th><th class="number">Mass</th></tr></thead><tbody>${Aero.aircraft.map(a=>`<tr data-id="${a.id}" class="${a.id===Aero.selectedAircraftId?'selected':''}"><td>${esc(a.name)}${a.is_default?' <span class="badge" style="font-size:7px;padding:0 3px">Factory</span>':''}</td><td>${esc(a.category)}</td><td class="number">${Aero.fmt(a.mass,0)} kg</td></tr>`).join('')}</tbody></table>`;
    list.querySelectorAll('tbody tr').forEach(row=>row.onclick=()=>Aero.selectAircraft(Number(row.dataset.id)));
    renderDetail();
  }
  function stat(label,value,unit=''){return `<div class="spec-cell"><div class="metric-label">${label}</div><div class="metric-value">${value} <span class="metric-unit">${unit}</span></div></div>`}
  function renderDetail(){
    const a=Aero.selectedAircraft(),host=document.getElementById('aircraft-detail');if(!host)return;if(!a){host.innerHTML='<div class="panel empty">No aircraft profile selected</div>';return}
    const ar=a.wingspan**2/a.wing_area,stall=Math.sqrt(2*a.mass*9.80665/(1.225*a.wing_area*a.CL_max));
    host.innerHTML=`<div class="panel"><div class="panel-body"><div class="spec-hero"><div><div class="aircraft-category">${esc(a.category)} · ${a.is_default?'Factory profile':'Custom configuration'}</div><h2 style="font-size:21px;margin:5px 0">${esc(a.name)}</h2><p class="muted small">${esc(a.description)}</p></div><div style="width:170px">${Aero.schematic(a)}</div></div><div class="divider"></div><div class="spec-grid">
      ${stat('Mass',Aero.fmt(a.mass,0),'kg')}${stat('Wing area',Aero.fmt(a.wing_area,1),'m²')}${stat('Wingspan',Aero.fmt(a.wingspan,1),'m')}${stat('Aspect ratio',Aero.fmt(ar,2))}
      ${stat('Max thrust',Aero.fmt(a.max_thrust/1000,1),'kN')}${stat('Thrust / weight',Aero.fmt(a.max_thrust/(a.mass*9.80665),2))}${stat('Wing loading',Aero.fmt(a.mass/a.wing_area,1),'kg/m²')}${stat('Stall speed · SL',Aero.fmt(stall*1.94384,1),'kt')}
      ${stat('CL max',Aero.fmt(a.CL_max,2))}${stat('CD0',Aero.fmt(a.CD0,3))}${stat('Critical AoA',Aero.fmt(a.alpha_stall_deg,1),'°')}${stat('Engine',`${a.engine_count} × ${a.engine_type}`)}
      </div><div class="spec-sections"><div><h3 style="margin-bottom:7px">Moments of inertia</h3><div class="stat-row"><span>Ixx / Iyy / Izz</span><span>${a.inertia.ixx} / ${a.inertia.iyy} / ${a.inertia.izz}</span></div><div class="stat-row"><span>Ixz</span><span>${a.inertia.ixz} kg m²</span></div><div class="stat-row"><span>Center of gravity</span><span>${a.cg_percent_mac}% MAC</span></div></div><div><h3 style="margin-bottom:7px">Control limits</h3><div class="stat-row"><span>Elevator</span><span>±${a.elevator_limit_deg}°</span></div><div class="stat-row"><span>Aileron</span><span>±${a.aileron_limit_deg}°</span></div><div class="stat-row"><span>Rudder</span><span>±${a.rudder_limit_deg}°</span></div></div></div>
      <div class="section-actions" style="margin-top:14px"><button class="btn btn-primary" id="detail-fly"><i data-lucide="play"></i>Fly this aircraft</button><button class="btn" id="detail-edit"><i data-lucide="pencil-ruler"></i>Modify configuration</button>${a.is_default?'':'<button class="btn btn-danger" id="detail-delete"><i data-lucide="trash-2"></i>Delete</button>'}</div></div></div>`;
    document.getElementById('detail-fly').onclick=()=>Aero.startFlight(a.id);
    document.getElementById('detail-edit').onclick=()=>{loadDraft(a);Aero.showView('designer')};
    const del=document.getElementById('detail-delete');if(del)del.onclick=async()=>{if(confirm(`Delete ${a.name}?`)){await Aero.api.aircraft.remove(a.id);await Aero.refreshAircraft();Aero.toast('Aircraft deleted','success')}};
    Aero.icons();
  }
  function loadDraft(a){draft=JSON.parse(JSON.stringify(a||Aero.selectedAircraft()));renderDesigner()}
  function inputFor(key,def,value){
    const [label,unit]=def;const id=`field-${key}`;
    if(unit==='textarea')return `<div class="field full"><label>${label}</label><textarea class="input" data-key="${key}" rows="2">${esc(value)}</textarea></div>`;
    if(unit?.startsWith('select:')){const opts=unit.slice(7).split(',');return `<div class="field"><label>${label}</label><select class="input" data-key="${key}">${opts.map(o=>`<option ${o===value?'selected':''}>${o}</option>`).join('')}</select></div>`}
    if(unit==='text')return `<div class="field"><label>${label}</label><input class="input" data-key="${key}" value="${esc(value)}"></div>`;
    return `<div class="field"><label>${label}</label><div class="input-with-unit"><input class="input mono" type="number" step="any" data-key="${key}" value="${value??''}"><span class="unit">${unit||''}</span></div></div>`;
  }
  function renderDesigner(){
    const host=document.getElementById('designer-form');if(!host)return;if(!draft)draft=JSON.parse(JSON.stringify(Aero.selectedAircraft()));if(!draft)return;
    host.innerHTML=sections.map(([title,key,fields])=>`<div class="form-section"><h3>${title}</h3><div class="form-grid">${fields.map(([k,l,u])=>inputFor(k,[l,u],key==='inertia'?draft.inertia[k]:draft[k])).join('')}</div></div>`).join('');
    host.querySelectorAll('[data-key]').forEach(el=>el.addEventListener('input',()=>{readDraft();updateDerived()}));updateDerived();
  }
  function readDraft(){
    document.querySelectorAll('#designer-form [data-key]').forEach(el=>{const k=el.dataset.key;let v=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;if(sections.find(s=>s[1]==='inertia')[2].some(f=>f[0]===k))draft.inertia[k]=v;else draft[k]=v});return draft;
  }
  function updateDerived(){
    if(!draft)return;const ar=draft.wingspan**2/draft.wing_area,wl=draft.mass/draft.wing_area,tw=draft.max_thrust/(draft.mass*9.80665),vs=Math.sqrt(2*draft.mass*9.80665/(1.225*draft.wing_area*draft.CL_max));
    document.getElementById('design-canvas').innerHTML=Aero.schematic(draft);document.getElementById('derived-values').innerHTML=`<div><div class="metric-label">Aspect ratio</div><div class="metric-value" style="font-size:16px">${Aero.fmt(ar,2)}</div></div><div><div class="metric-label">Wing loading</div><div class="metric-value" style="font-size:16px">${Aero.fmt(wl,1)} <span class="metric-unit">kg/m²</span></div></div><div><div class="metric-label">Thrust / weight</div><div class="metric-value" style="font-size:16px">${Aero.fmt(tw,3)}</div></div><div><div class="metric-label">1-g stall · SL</div><div class="metric-value" style="font-size:16px">${Aero.fmt(vs*1.94384,1)} <span class="metric-unit">kt</span></div></div>`;
  }
  async function save(){
    readDraft();const clean={...draft};['id','is_default','created_at','updated_at','aspect_ratio'].forEach(k=>delete clean[k]);
    try{const saved=await Aero.api.aircraft.update(Aero.selectedAircraftId,clean);await Aero.refreshAircraft();Aero.selectAircraft(saved.id);loadDraft(saved);Aero.toast('Aircraft configuration saved','success')}catch(e){Aero.toast(e.message,'error')}
  }
  function init(){
    document.addEventListener('aerosim:aircraft-loaded',()=>{renderLibrary();if(!draft||!document.getElementById('view-designer').classList.contains('active'))loadDraft(Aero.selectedAircraft())});
    document.addEventListener('aerosim:aircraft-selected',()=>{renderLibrary();loadDraft(Aero.selectedAircraft())});
    document.getElementById('duplicate-aircraft').onclick=async()=>{try{const a=await Aero.api.aircraft.duplicate(Aero.selectedAircraftId);await Aero.refreshAircraft();await Aero.selectAircraft(a.id);Aero.toast('Profile duplicated','success')}catch(e){Aero.toast(e.message,'error')}};
    document.getElementById('restore-aircraft').onclick=async()=>{try{await Aero.api.aircraft.restore(Aero.selectedAircraftId);await Aero.refreshAircraft();loadDraft(Aero.selectedAircraft());Aero.toast('Factory parameters restored','success')}catch(e){Aero.toast(e.message,'error')}};
    document.getElementById('designer-save').onclick=save;document.getElementById('designer-reset').onclick=()=>loadDraft(Aero.selectedAircraft());
  }
  return {init,renderLibrary,renderDetail,loadDraft,renderDesigner,get draft(){return draft}};
})();