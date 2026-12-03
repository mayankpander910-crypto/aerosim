Aero.Charts = (()=>{
  const registry={};
  function destroy(id){if(registry[id]){registry[id].destroy();delete registry[id]}}
  function line(id,datasets,xTitle='Time (s)',yTitle='',extra={}){
    destroy(id);const el=document.getElementById(id);if(!el)return null;
    registry[id]=new Chart(el,{type:'line',data:{datasets},options:{responsive:true,maintainAspectRatio:false,parsing:false,interaction:{mode:'nearest',intersect:false},scales:{x:{type:'linear',title:{display:true,text:xTitle}},y:{title:{display:!!yTitle,text:yTitle}}},plugins:{legend:{labels:{boxWidth:10,usePointStyle:true}}},...extra}});
    return registry[id];
  }
  function points(frames,fn){return frames.map(fn)}
  function clearPerformance(){['chart-perf-speed','chart-perf-altitude','chart-perf-aero','chart-perf-forces','chart-perf-track'].forEach(destroy)}
  return {line,destroy,points,registry,clearPerformance};
})();