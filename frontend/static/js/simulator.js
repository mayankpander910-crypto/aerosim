Aero.Scene = (()=>{
  let renderer,scene,camera,aircraftGroup,propGroup,grid,runway,initialized=false;
  let current=null,previous=null,lastReceive=0,cameraMode='chase',lastAircraftKey='';
  let orbit={yaw:.65,pitch:.28,distance:30},dragging=false,lastX=0,lastY=0,fpsFrames=0,fpsTime=0;
  let arrows={};
  const worldPos=new THREE.Vector3(),worldQuat=new THREE.Quaternion();
  const BINV=new THREE.Matrix4().makeBasis(new THREE.Vector3(0,0,-1),new THREE.Vector3(1,0,0),new THREE.Vector3(0,-1,0)).invert();
  // Columns above are local->body? Explicitly use the known body->local rotation inverse.
  BINV.copy(new THREE.Matrix4().set(0,1,0,0, 0,0,-1,0, -1,0,0,0, 0,0,0,1).invert());

  function init(){
    if(initialized)return;const host=document.getElementById('viewport');if(!host||!window.THREE)return;
    renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    renderer.outputEncoding=THREE.sRGBEncoding;renderer.domElement.className='gl';renderer.domElement.style.position='absolute';renderer.domElement.style.inset='0';renderer.domElement.style.zIndex='0';host.prepend(renderer.domElement);
    scene=new THREE.Scene();scene.background=new THREE.Color(0x8CA8B3);scene.fog=new THREE.Fog(0x8CA8B3,700,6500);
    camera=new THREE.PerspectiveCamera(52,1,.1,20000);camera.position.set(0,8,20);
    scene.add(new THREE.HemisphereLight(0xDCEBF0,0x485044,1.05));const sun=new THREE.DirectionalLight(0xFFF3DB,1.25);sun.position.set(-300,600,200);scene.add(sun);
    const ground=new THREE.Mesh(new THREE.PlaneGeometry(20000,20000),new THREE.MeshStandardMaterial({color:0x505A4D,roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.y=-.05;scene.add(ground);
    grid=new THREE.GridHelper(4000,200,0x778078,0x626C61);grid.material.opacity=.42;grid.material.transparent=true;scene.add(grid);
    runway=new THREE.Group();const rw=new THREE.Mesh(new THREE.PlaneGeometry(24,900),new THREE.MeshStandardMaterial({color:0x343A3B,roughness:1}));rw.rotation.x=-Math.PI/2;rw.position.y=.01;runway.add(rw);
    for(let z=-390;z<=390;z+=60){const stripe=new THREE.Mesh(new THREE.PlaneGeometry(.5,24),new THREE.MeshBasicMaterial({color:0xD8D7C8}));stripe.rotation.x=-Math.PI/2;stripe.position.set(0,.025,z);runway.add(stripe)}
    scene.add(runway);
    const colors={lift:0x65B9C7,drag:0xD5A45D,thrust:0xD46C65,weight:0x929DA3};
    Object.entries(colors).forEach(([k,c])=>{const a=new THREE.ArrowHelper(new THREE.Vector3(0,1,0),new THREE.Vector3(),10,c,3,1.7);scene.add(a);arrows[k]=a});
    host.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;lastY=e.clientY;host.setPointerCapture(e.pointerId)});
    host.addEventListener('pointermove',e=>{if(!dragging)return;const dx=e.clientX-lastX,dy=e.clientY-lastY;lastX=e.clientX;lastY=e.clientY;orbit.yaw-=dx*.006;orbit.pitch=Math.max(-.15,Math.min(1.35,orbit.pitch+dy*.005))});
    host.addEventListener('pointerup',()=>dragging=false);host.addEventListener('pointercancel',()=>dragging=false);
    host.addEventListener('wheel',e=>{e.preventDefault();orbit.distance=Math.max(8,Math.min(350,orbit.distance*(1+Math.sign(e.deltaY)*.08)))},{passive:false});
    document.getElementById('camera-bar').addEventListener('click',e=>{const b=e.target.closest('[data-camera]');if(b)setCamera(b.dataset.camera)});
    new ResizeObserver(resize).observe(host);resize();initialized=true;requestAnimationFrame(render);
  }
  function resize(){if(!renderer)return;const host=document.getElementById('viewport');const w=host.clientWidth,h=host.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}
  function buildAircraft(p){
    if(aircraftGroup){scene.remove(aircraftGroup);aircraftGroup.traverse(o=>{o.geometry?.dispose();if(o.material){(Array.isArray(o.material)?o.material:[o.material]).forEach(m=>m.dispose())}})}
    const span=p.wingspan||10,length=span*.58,r=length*.047;
    aircraftGroup=new THREE.Group();const mat=new THREE.MeshStandardMaterial({color:0xB8C4C7,metalness:.58,roughness:.4});const dark=new THREE.MeshStandardMaterial({color:0x26343A,metalness:.45,roughness:.48});const accent=new THREE.MeshStandardMaterial({color:0x3E7782,metalness:.4,roughness:.5});
    const fus=new THREE.Mesh(new THREE.CylinderGeometry(r*.76,r,length,16),mat);fus.rotation.x=-Math.PI/2;aircraftGroup.add(fus);
    const nose=new THREE.Mesh(new THREE.ConeGeometry(r*.77,length*.17,16),mat);nose.rotation.x=-Math.PI/2;nose.position.z=-length*.585;aircraftGroup.add(nose);
    const cockpit=new THREE.Mesh(new THREE.SphereGeometry(r*1.02,12,8,0,Math.PI*2,0,Math.PI*.5),new THREE.MeshStandardMaterial({color:0x182C35,metalness:.65,roughness:.2}));cockpit.scale.set(1,.65,1.45);cockpit.position.set(0,r*.65,-length*.29);aircraftGroup.add(cockpit);
    const wing=new THREE.Mesh(new THREE.BoxGeometry(span,.075,p.mean_chord||span*.13),mat);wing.position.set(0,-.05,-length*.03);aircraftGroup.add(wing);
    const winglets=new THREE.Mesh(new THREE.BoxGeometry(span*1.01,.12,(p.mean_chord||1)*.24),accent);winglets.position.set(0,-.01,-length*.03);aircraftGroup.add(winglets);
    const tail=new THREE.Mesh(new THREE.BoxGeometry(span*.33,.06,length*.09),mat);tail.position.set(0,r*.2,length*.36);aircraftGroup.add(tail);
    const fin=new THREE.Mesh(new THREE.BoxGeometry(.07,length*.19,length*.14),accent);fin.position.set(0,length*.105,length*.34);aircraftGroup.add(fin);
    propGroup=new THREE.Group();
    if(p.engine_type==='propeller'){
      const count=p.engine_count||1;
      for(let i=0;i<count;i++){
        const x=count===1?0:(i===0?-span*.16:span*.16);const prop=new THREE.Group();
        const hub=new THREE.Mesh(new THREE.SphereGeometry(r*.42,8,6),dark);prop.add(hub);
        const blade1=new THREE.Mesh(new THREE.BoxGeometry(.12,length*.23,.05),dark);prop.add(blade1);const blade2=blade1.clone();blade2.rotation.z=Math.PI/2;prop.add(blade2);
        prop.position.set(x,count===1?0:-.2,-length*.505-(count>1?length*.08:0));propGroup.add(prop);
      }
    }else{
      const count=p.engine_count||2;
      for(let i=0;i<count;i++){const x=count===1?0:(i-(count-1)/2)*span*.22;const eng=new THREE.Mesh(new THREE.CylinderGeometry(r*.5,r*.58,length*.24,12),dark);eng.rotation.x=-Math.PI/2;eng.position.set(x,-r*.65,length*.04);aircraftGroup.add(eng);
        const intake=new THREE.Mesh(new THREE.CircleGeometry(r*.39,12),new THREE.MeshBasicMaterial({color:0x11191C}));intake.position.set(x,-r*.65,-length*.081);aircraftGroup.add(intake)}
    }
    aircraftGroup.add(propGroup);scene.add(aircraftGroup);orbit.distance=Math.max(18,span*1.7);lastAircraftKey=`${p.id}-${p.name}-${span}`;
  }
  function nedMap(v){return new THREE.Vector3(v.y,-v.z,-v.x)}
  function orientationMatrix(q){
    const R=[1-2*(q[2]*q[2]+q[3]*q[3]),2*(q[1]*q[2]+q[3]*q[0]),2*(q[1]*q[3]-q[2]*q[0]),
      2*(q[1]*q[2]-q[3]*q[0]),1-2*(q[1]*q[1]+q[3]*q[3]),2*(q[2]*q[3]+q[1]*q[0]),
      2*(q[1]*q[3]+q[2]*q[0]),2*(q[2]*q[3]-q[1]*q[0]),1-2*(q[1]*q[1]+q[2]*q[2])];
    const bodyX=nedMap({x:R[0],y:R[3],z:R[6]}),bodyY=nedMap({x:R[1],y:R[4],z:R[7]}),bodyZ=nedMap({x:R[2],y:R[5],z:R[8]});
    const W=new THREE.Matrix4().makeBasis(bodyX,bodyY,bodyZ);return new THREE.Matrix4().multiplyMatrices(W,BINV);
  }
  function pushState(s,replay=false){
    if(!initialized)init();if(!s)return;if(Aero.replayActive&&!replay)return;
    if(s.aircraft&&(s.aircraft.id||s.aircraft.name)){const key=`${s.aircraft.id}-${s.aircraft.name}-${s.aircraft.wingspan}`;if(key!==lastAircraftKey)buildAircraft(s.aircraft)}
    previous=(current&&current.position)?{...current}:s;current=s;lastReceive=performance.now();
  }
  function interpolated(){
    if(!current)return null;if(!previous||current===previous||!previous.position||!current.position||!previous.attitude||!current.attitude)return current;
    const t=Math.min(1,(performance.now()-lastReceive)/55);
    const a=previous,b=current;const lerp=(x,y)=>x+(y-x)*t;
    const qa=a.quaternion||[1,0,0,0],qb=b.quaternion||[1,0,0,0];let q=qa.map((v,i)=>lerp(v,qb[i]));const n=Math.hypot(...q)||1;q=q.map(v=>v/n);
    return {...b,quaternion:q,position:{north:lerp(a.position.north,b.position.north),east:lerp(a.position.east,b.position.east),altitude:lerp(a.position.altitude,b.position.altitude)},heading:lerp(a.heading||0,b.heading||0),attitude:{roll:lerp(a.attitude.roll,b.attitude.roll),pitch:lerp(a.attitude.pitch,b.attitude.pitch),yaw:lerp(a.attitude.yaw,b.attitude.yaw)}};
  }
  function updateArrows(s,M){
    const mass=s.aircraft?.mass||1000,weight=mass*9.80665,scale=Math.max(8,(s.aircraft?.wingspan||10)*1.1);
    const bodyDirs={lift:new THREE.Vector3(0,0,-(s.lift||0)),drag:new THREE.Vector3(-(s.drag||0),0,0),thrust:new THREE.Vector3(s.thrust||0,0,0)};
    Object.entries(bodyDirs).forEach(([key,v])=>{const force=v.length();const dir=v.clone().normalize().applyMatrix4(new THREE.Matrix4().multiplyMatrices(M,new THREE.Matrix4().set(0,1,0,0,0,0,-1,0,-1,0,0,0,0,0,0,1))).normalize();const a=arrows[key];a.position.copy(worldPos);a.setDirection(dir);a.setLength(Math.max(1,Math.min(scale*1.7,force/weight*scale)),scale*.18,scale*.1);a.visible=Aero.settings.show_forces!==false&&force>1});
    const w=arrows.weight;w.position.copy(worldPos);w.setDirection(new THREE.Vector3(0,-1,0));w.setLength(scale,scale*.18,scale*.1);w.visible=Aero.settings.show_forces!==false;
  }
  function updateCamera(s,dt){
    const span=s.aircraft?.wingspan||10,target=worldPos.clone();const q=worldQuat;
    if(cameraMode==='chase'){
      const offset=new THREE.Vector3(0,span*.15,span*.52).applyQuaternion(q);const desired=target.clone().add(offset);camera.position.lerp(desired,1-Math.pow(.002,dt));
      const forward=new THREE.Vector3(0,0,-1).applyQuaternion(q);camera.lookAt(target.clone().add(forward.multiplyScalar(span*.15)));
    }else if(cameraMode==='side'){
      const desired=target.clone().add(new THREE.Vector3(span*1.3,span*.24,0));camera.position.lerp(desired,1-Math.pow(.01,dt));camera.lookAt(target);
    }else if(cameraMode==='top'){
      const desired=target.clone().add(new THREE.Vector3(0,span*1.6,.01));camera.position.lerp(desired,1-Math.pow(.01,dt));camera.lookAt(target);
    }else{
      const dist=cameraMode==='external'?Math.max(orbit.distance,span*1.4):orbit.distance;
      const offset=new THREE.Vector3(Math.sin(orbit.yaw)*Math.cos(orbit.pitch),Math.sin(orbit.pitch),Math.cos(orbit.yaw)*Math.cos(orbit.pitch)).multiplyScalar(dist);
      if(cameraMode==='external')offset.applyQuaternion(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),new THREE.Euler().setFromQuaternion(q,'YXZ').y));
      const desired=target.clone().add(offset);camera.position.lerp(desired,1-Math.pow(.005,dt));camera.lookAt(target);
    }
  }
  let previousFrame=performance.now();
  function render(now){
    requestAnimationFrame(render);if(!renderer)return;const dt=Math.min(.1,(now-previousFrame)/1000);previousFrame=now;
    const s=interpolated();
    if(s&&aircraftGroup){
      const ground=s.environment?.ground_elevation||0;worldPos.set(s.position.east,(s.position.altitude-ground),-s.position.north);aircraftGroup.position.copy(worldPos);
      const M=orientationMatrix(s.quaternion||[1,0,0,0]);worldQuat.setFromRotationMatrix(M);aircraftGroup.quaternion.copy(worldQuat);
      grid.position.x=Math.round(worldPos.x/100)*100;grid.position.z=Math.round(worldPos.z/100)*100;
      if(propGroup)propGroup.children.forEach(p=>p.rotation.z-=dt*(3+(s.controls?.throttle||0)*35));
      updateArrows(s,M);updateCamera(s,dt);
      const label=document.getElementById('viewport-state');if(label)label.textContent=`${s.aircraft?.name?.toUpperCase()||'AIRCRAFT'} · ${s.running?'RUNNING':'PAUSED'} · T+${Aero.duration(s.time)}`;
      const warning=document.getElementById('viewport-warning');if(warning){const text=s.last_error||(s.warnings?.length?s.warnings.join(' · '):'');warning.textContent=text;warning.style.display=text?'block':'none'}
    }else{camera.position.x=Math.sin(now*.00005)*30;camera.position.y=15;camera.position.z=Math.cos(now*.00005)*30;camera.lookAt(0,0,0)}
    renderer.render(scene,camera);fpsFrames++;if(now-fpsTime>700){const fps=Math.round(fpsFrames*1000/(now-fpsTime));const el=document.getElementById('viewport-fps');if(el)el.textContent=`${fps} FPS`;fpsFrames=0;fpsTime=now}
  }
  function setCamera(mode){cameraMode=mode;document.querySelectorAll('[data-camera]').forEach(b=>b.classList.toggle('active',b.dataset.camera===mode))}
  function show(){init();setTimeout(resize,30)}
  function resetInterpolation(){previous=null;current=null}
  return {init,show,pushState,setCamera,resetInterpolation};
})();